"""Claude Code and Codex subscription usage for the Mac monitor.

Limits come from the same sources the official clients use: the Claude OAuth
usage endpoint (token read from the macOS Keychain, kept in memory only) and the
``rate_limits`` snapshots Codex writes into its local session logs. Daily token
totals are counted incrementally from local transcripts.
"""
import datetime
import json
import logging
from pathlib import Path
import subprocess
import threading
import time
import urllib.error
import urllib.request

LOG = logging.getLogger('monitor.usage')
CLAUDE_PROJECTS = Path.home() / '.claude' / 'projects'
CODEX_SESSIONS = Path.home() / '.codex' / 'sessions'
CLAUDE_USAGE_URL = 'https://api.anthropic.com/api/oauth/usage'
CLAUDE_POLL = 90            # seconds between usage API calls
CLAUDE_BACKOFF = 300        # after 429 or network failure
CODEX_LOOKBACK = 7 * 86400  # newest rate_limits snapshot may be days old
TAIL_BYTES = 512 * 1024


def local_midnight(now=None):
    day = datetime.datetime.fromtimestamp(now or time.time()).date()
    return datetime.datetime.combine(day, datetime.time()).timestamp()


def parse_time(value):
    """ISO-8601 (with Z or offset) to epoch seconds; None when unparseable."""
    if not value:
        return None
    try:
        return datetime.datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp()
    except (TypeError, ValueError):
        return None


def read_new_lines(path, state):
    """Return complete lines appended since the last call, tracking a byte offset."""
    size = path.stat().st_size
    if size < state.get('offset', 0):
        state.clear()  # truncated or replaced
    with path.open('rb') as handle:
        handle.seek(state.get('offset', 0))
        chunk = handle.read()
    end = chunk.rfind(b'\n') + 1
    state['offset'] = state.get('offset', 0) + end
    return chunk[:end].decode('utf-8', 'replace').splitlines()


def recent_files(root, since):
    if not root.exists():
        return []
    files = []
    for path in root.rglob('*.jsonl'):
        try:
            if path.stat().st_mtime >= since:
                files.append(path)
        except OSError:
            continue
    return files


class ClaudeTokens:
    """Today's Claude Code tokens; streamed messages repeat usage, so dedupe by id."""

    def __init__(self):
        self.day = None
        self.files = {}
        self.seen = set()
        self.total = self.output = self.messages = 0

    def scan(self, now=None):
        midnight = local_midnight(now)
        if self.day != midnight:
            self.__init__()
            self.day = midnight
        for path in recent_files(CLAUDE_PROJECTS, midnight):
            try:
                lines = read_new_lines(path, self.files.setdefault(path, {}))
            except OSError:
                continue
            for line in lines:
                self.add(line, midnight)
        return dict(tokens=self.total, output=self.output, messages=self.messages)

    def add(self, line, midnight):
        if '"usage"' not in line:
            return
        try:
            entry = json.loads(line)
        except ValueError:
            return
        message = entry.get('message') if isinstance(entry, dict) else None
        if not isinstance(message, dict) or not isinstance(message.get('usage'), dict):
            return
        stamp = parse_time(entry.get('timestamp'))
        if stamp is None or stamp < midnight:
            return
        key = (message.get('id'), entry.get('requestId'))
        if key[0] and key in self.seen:
            return
        self.seen.add(key)
        usage = message['usage']
        output = usage.get('output_tokens') or 0
        self.total += sum(usage.get(k) or 0 for k in (
            'input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')) + output
        self.output += output
        self.messages += 1


class ClaudeLimits:
    """Polls the OAuth usage endpoint; never logs or exports the token."""

    def __init__(self):
        self.token = None
        self.plan = None
        self.next_poll = 0
        self.data = None
        self.error = None

    def credentials(self):
        raw = subprocess.check_output(
            ['/usr/bin/security', 'find-generic-password', '-s', 'Claude Code-credentials', '-w'],
            text=True, timeout=5, stderr=subprocess.DEVNULL)
        oauth = json.loads(raw).get('claudeAiOauth') or {}
        if not oauth.get('accessToken'):
            raise RuntimeError('Keychain 中没有 Claude OAuth 令牌')
        self.token = oauth['accessToken']
        self.plan = (oauth.get('subscriptionType') or '').capitalize() or None

    def poll(self, now=None):
        now = now or time.time()
        if now < self.next_poll:
            return
        self.next_poll = now + CLAUDE_POLL
        try:
            if not self.token:
                self.credentials()
            request = urllib.request.Request(CLAUDE_USAGE_URL, headers={
                'Authorization': 'Bearer ' + self.token,
                'anthropic-beta': 'oauth-2025-04-20',
                'User-Agent': 'mac-monitor/1.0'})
            with urllib.request.urlopen(request, timeout=8) as response:
                body = json.loads(response.read().decode())
            self.data = dict(five_hour=window(body.get('five_hour'), 300),
                             seven_day=window(body.get('seven_day'), 10080),
                             updated=now)
            self.error = None
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                # Claude Code refreshes the token itself; re-read Keychain next round.
                self.token = None
                self.error = '令牌过期，等待 Claude Code 刷新'
            else:
                self.next_poll = now + CLAUDE_BACKOFF
                self.error = 'Claude 接口 HTTP %s' % exc.code
            LOG.warning('Claude usage: %s', self.error)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            self.next_poll = now + CLAUDE_BACKOFF
            self.error = 'Claude 用量暂不可用'
            LOG.warning('Claude usage unavailable: %s', type(exc).__name__)

    def snapshot(self):
        result = dict(plan=self.plan, error=self.error)
        result.update(self.data or {})
        return result


def window(raw, minutes):
    if not isinstance(raw, dict) or raw.get('utilization') is None:
        return None
    return dict(percent=max(0.0, min(100.0, float(raw['utilization']))),
                resets_at=parse_time(raw.get('resets_at')), window_minutes=minutes)


class CodexUsage:
    """Latest Codex rate_limits snapshot plus today's token delta per session."""

    def __init__(self):
        self.day = None
        self.files = {}
        self.limits = None

    def scan(self, now=None):
        now = now or time.time()
        midnight = local_midnight(now)
        if self.day != midnight:
            self.files = {}
            self.day = midnight
        if self.limits is None:
            self.seed_limits(now)
        for path in recent_files(CODEX_SESSIONS, midnight):
            state = self.files.setdefault(path, {})
            try:
                lines = read_new_lines(path, state)
            except OSError:
                continue
            for line in lines:
                self.add(line, state, midnight)
        tokens = sum(s.get('last', 0) - s.get('base', 0) for s in self.files.values())
        output = sum(s.get('last_out', 0) - s.get('base_out', 0) for s in self.files.values())
        result = dict(today=dict(tokens=max(0, tokens), output=max(0, output)))
        result.update(self.current_limits(now))
        return result

    def add(self, line, state, midnight):
        if '"token_count"' not in line:
            return
        try:
            entry = json.loads(line)
            payload = entry.get('payload') or {}
            stamp = parse_time(entry.get('timestamp'))
        except (ValueError, AttributeError):
            return
        if payload.get('type') != 'token_count' or stamp is None:
            return
        self.take_limits(payload.get('rate_limits'), stamp)
        total = ((payload.get('info') or {}).get('total_token_usage') or {})
        tokens, output = total.get('total_tokens'), total.get('output_tokens')
        if tokens is None:
            return
        # Session totals are cumulative: today's share is last minus pre-midnight value.
        if stamp < midnight:
            state['base'], state['base_out'] = tokens, output or 0
        state['last'], state['last_out'] = tokens, output or 0

    def take_limits(self, limits, stamp):
        if not isinstance(limits, dict) or limits.get('limit_id') not in (None, 'codex'):
            return
        if self.limits and self.limits['updated'] > stamp:
            return
        self.limits = dict(updated=stamp, plan=limits.get('plan_type'),
                           primary=codex_window(limits.get('primary')),
                           secondary=codex_window(limits.get('secondary')))

    def seed_limits(self, now):
        """Find the newest snapshot even when Codex has not run today."""
        files = sorted(recent_files(CODEX_SESSIONS, now - CODEX_LOOKBACK),
                       key=lambda p: p.stat().st_mtime, reverse=True)
        for path in files[:5]:
            try:
                with path.open('rb') as handle:
                    handle.seek(max(0, path.stat().st_size - TAIL_BYTES))
                    lines = handle.read().decode('utf-8', 'replace').splitlines()
            except OSError:
                continue
            for line in lines:
                if '"rate_limits"' in line:
                    try:
                        entry = json.loads(line)
                    except ValueError:
                        continue
                    self.take_limits((entry.get('payload') or {}).get('rate_limits'),
                                     parse_time(entry.get('timestamp')) or 0)
            if self.limits:
                return

    def current_limits(self, now):
        if not self.limits:
            return dict(error='没有找到 Codex 用量记录')
        result = dict(self.limits)
        for key in ('primary', 'secondary'):
            # A window that has rolled over since the last snapshot is back to zero.
            item = result.get(key)
            if item and item['resets_at'] and item['resets_at'] <= now:
                result[key] = dict(item, percent=0.0, resets_at=None, reset=True)
        return result


def codex_window(raw):
    if not isinstance(raw, dict) or raw.get('used_percent') is None:
        return None
    return dict(percent=max(0.0, min(100.0, float(raw['used_percent']))),
                resets_at=raw.get('resets_at'), window_minutes=raw.get('window_minutes'))


class UsageCollector:
    """Background refresher so slow disk/API work never delays the 3 s metrics loop."""

    def __init__(self, interval=30):
        self.interval = interval
        self.lock = threading.Lock()
        self.claude_limits = ClaudeLimits()
        self.claude_tokens = ClaudeTokens()
        self.codex = CodexUsage()
        self.data = None

    def snapshot(self):
        with self.lock:
            return self.data

    def refresh(self):
        now = time.time()
        claude, codex = {}, {}
        try:
            self.claude_limits.poll(now)
            claude = self.claude_limits.snapshot()
            claude['today'] = self.claude_tokens.scan(now)
        except Exception:  # keep the thread alive; the page shows the error
            LOG.exception('Claude 用量采集失败')
            claude['error'] = 'Claude 用量采集失败'
        try:
            codex = self.codex.scan(now)
        except Exception:
            LOG.exception('Codex 用量采集失败')
            codex['error'] = 'Codex 用量采集失败'
        with self.lock:
            self.data = dict(claude=claude, codex=codex, collected=now)

    def run(self, stop):
        while not stop.is_set():
            self.refresh()
            stop.wait(self.interval)

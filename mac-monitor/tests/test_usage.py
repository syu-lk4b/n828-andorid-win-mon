import datetime
import json

import pytest

import usage

NOW = datetime.datetime(2026, 10, 21, 12, 0).timestamp()


def iso(hour, day=21):
    local = datetime.datetime(2026, 10, day, hour, 0).astimezone()
    return local.isoformat()


def write_lines(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as handle:
        for entry in entries:
            handle.write(json.dumps(entry) + '\n')


@pytest.fixture
def homes(tmp_path, monkeypatch):
    monkeypatch.setattr(usage, 'CLAUDE_PROJECTS', tmp_path / 'claude')
    monkeypatch.setattr(usage, 'CODEX_SESSIONS', tmp_path / 'codex')
    return tmp_path


def claude_message(msg_id, hour, output=10, day=21):
    return dict(timestamp=iso(hour, day), requestId='req-' + msg_id,
                message=dict(id=msg_id, usage=dict(input_tokens=1, cache_read_input_tokens=100,
                                                   cache_creation_input_tokens=5, output_tokens=output)))


def codex_count(hour, total, output, day=21, percent=40.0, resets_at=NOW + 3600, limit_id='codex'):
    return dict(timestamp=iso(hour, day), type='event_msg', payload=dict(
        type='token_count',
        info=dict(total_token_usage=dict(total_tokens=total, output_tokens=output)),
        rate_limits=dict(limit_id=limit_id, plan_type='plus',
                         primary=dict(used_percent=percent, window_minutes=300, resets_at=resets_at),
                         secondary=dict(used_percent=10.0, window_minutes=10080, resets_at=NOW + 86400))))


def test_claude_tokens_dedupes_streamed_messages_and_skips_yesterday(homes):
    path = homes / 'claude' / 'project' / 'session.jsonl'
    write_lines(path, [claude_message('a', 9), claude_message('a', 9),
                       claude_message('old', 23, day=20), {'type': 'user'}])
    counter = usage.ClaudeTokens()
    assert counter.scan(NOW) == dict(tokens=116, output=10, messages=1)
    # Incremental: only the appended line is read on the next scan.
    write_lines(path, [claude_message('b', 10, output=4)])
    assert counter.scan(NOW) == dict(tokens=226, output=14, messages=2)


def test_claude_tokens_ignores_partial_trailing_line(homes):
    path = homes / 'claude' / 'p' / 's.jsonl'
    write_lines(path, [claude_message('a', 9)])
    with path.open('a') as handle:
        handle.write('{"timestamp": "partial')
    assert usage.ClaudeTokens().scan(NOW)['messages'] == 1


def test_codex_today_counts_only_post_midnight_delta(homes):
    path = homes / 'codex' / '2026' / '10' / '20' / 'rollout.jsonl'
    write_lines(path, [codex_count(23, 1000, 50, day=20), codex_count(9, 1600, 80),
                       codex_count(10, 2000, 90, percent=55.0)])
    result = usage.CodexUsage().scan(NOW)
    assert result['today'] == dict(tokens=1000, output=40)
    assert result['plan'] == 'plus'
    assert result['primary']['percent'] == 55.0
    assert result['secondary']['window_minutes'] == 10080


def test_codex_window_reads_zero_after_reset(homes):
    path = homes / 'codex' / '2026' / '10' / '21' / 'rollout.jsonl'
    write_lines(path, [codex_count(9, 100, 1, percent=97.0, resets_at=NOW - 60)])
    primary = usage.CodexUsage().scan(NOW)['primary']
    assert primary['percent'] == 0.0 and primary['reset'] is True


def test_codex_ignores_other_limit_buckets(homes):
    path = homes / 'codex' / '2026' / '10' / '21' / 'rollout.jsonl'
    write_lines(path, [codex_count(9, 100, 1, percent=20.0),
                       codex_count(10, 100, 1, percent=99.0, limit_id='premium')])
    assert usage.CodexUsage().scan(NOW)['primary']['percent'] == 20.0


def test_codex_without_logs_reports_error(homes):
    assert usage.CodexUsage().scan(NOW)['error']


def test_claude_window_clamps_and_parses_reset():
    item = usage.window(dict(utilization=120, resets_at='2026-10-21T06:20:00+00:00'), 300)
    assert item['percent'] == 100.0
    assert item['resets_at'] == datetime.datetime(2026, 10, 21, 6, 20,
                                                  tzinfo=datetime.timezone.utc).timestamp()
    assert usage.window(None, 300) is None

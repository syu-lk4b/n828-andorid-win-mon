#!/usr/bin/env python3
"""A local Mac monitor with an optional Android 4.2 USB display."""
import argparse
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import signal
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psutil

from usage import UsageCollector

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / '.runtime'
PAGE = ROOT / 'web' / 'index.html'
LOG = logging.getLogger('monitor')


def command(args, timeout=3):
    return subprocess.check_output(args, text=True, timeout=timeout).strip()


def memory_stats(vm_text, total):
    """Separate app/wired/compressed memory from reclaimable file cache."""
    page_size = int(re.search(r'page size of (\d+) bytes', vm_text).group(1))
    pages = {k: int(v) for k, v in re.findall(r'^([^:\n]+):\s+(\d+)\.', vm_text, re.M)}
    app = max(0, pages['Anonymous pages'] - pages['Pages purgeable']) * page_size
    wired = pages['Pages wired down'] * page_size
    compressed = pages['Pages occupied by compressor'] * page_size
    used = app + wired + compressed
    return dict(total=total, used=used, percent=min(100, 100 * used / total),
                app=app, wired=wired, compressed=compressed)


def page_build():
    """Page bytes stamped with their content version so open tabs can reload themselves."""
    raw = PAGE.read_bytes()
    version = hashlib.sha256(raw).hexdigest()[:10]
    return raw.replace(b'__PAGE_VERSION__', version.encode()), version


def gpu_stats(text):
    match = re.search(r'"Device Utilization %"\s*=\s*([\d.]+)', text)
    # Missing counters are unknown, not a fictitious idle GPU.
    return float(match.group(1)) if match else None


class Collector:
    def __init__(self, usage=None):
        self.usage = usage
        self.lock = threading.Lock()
        self.data = None
        self.previous_network = None
        self.model = command(['sysctl', '-n', 'machdep.cpu.brand_string'])
        self.cores = psutil.cpu_count()
        self.total_memory = psutil.virtual_memory().total
        self.boot = psutil.boot_time()
        psutil.cpu_percent(percpu=True)

    def snapshot(self):
        with self.lock:
            return dict(self.data) if self.data else None

    def collect(self):
        errors = []
        cores = psutil.cpu_percent(percpu=True)
        mem = None
        try:
            mem = memory_stats(command(['vm_stat']), self.total_memory)
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, AttributeError):
            errors.append('内存详情暂不可用')
        pressure = None
        try:
            pressure = int(command(['sysctl', '-n', 'kern.memorystatus_vm_pressure_level']))
        except (OSError, subprocess.SubprocessError, ValueError):
            errors.append('内存压力暂不可用')
        gpu = None
        try:
            gpu = gpu_stats(command(['ioreg', '-r', '-c', 'IOAccelerator', '-l', '-w0']))
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
        if gpu is None:
            errors.append('GPU 计数器暂不可用')
        counters = psutil.net_io_counters(pernic=True)
        active = psutil.net_if_stats()
        physical = [v for k, v in counters.items()
                    if k.startswith('en') and k in active and active[k].isup]
        received, sent = sum(v.bytes_recv for v in physical), sum(v.bytes_sent for v in physical)
        now = time.monotonic()
        download = upload = 0
        if self.previous_network:
            then, old_received, old_sent = self.previous_network
            download = max(0, received - old_received) / (now - then)
            upload = max(0, sent - old_sent) / (now - then)
        self.previous_network = (now, received, sent)
        try:
            page_version = page_build()[1]
        except OSError:
            page_version = None
        disk = psutil.disk_usage('/System/Volumes/Data' if Path('/System/Volumes/Data').exists() else '/')
        sample = dict(timestamp=time.time(), model=self.model, cores=self.cores,
                      cpu=sum(cores) / len(cores), cpu_cores=cores, gpu=gpu,
                      memory=mem, pressure=pressure, swap=psutil.swap_memory().used,
                      disk_total=disk.total, disk_free=disk.free,
                      download=download, upload=upload, load=os.getloadavg()[0],
                      uptime=time.time() - self.boot, errors=errors,
                      ai=self.usage.snapshot() if self.usage else None,
                      page_version=page_version)
        with self.lock:
            self.data = sample
        return sample


class Phone:
    def __init__(self, adb, orientation='auto'):
        self.adb = adb
        self.orientation = orientation
        self.page_name = 'index.html'
        self.page_version = None
        self.serial = None
        self.prepared = False
        self.last_warning = 0

    def run(self, *args, timeout=8):
        prefix = [self.adb] + (['-s', self.serial] if self.serial else [])
        return subprocess.check_output(prefix + list(args), stderr=subprocess.STDOUT,
                                       timeout=timeout, text=True).strip()

    def connect(self):
        devices = [line.split()[0] for line in self.run('devices').splitlines()[1:]
                   if len(line.split()) >= 2 and line.split()[1] == 'device']
        if self.serial:
            return self.serial in devices
        if len(devices) != 1:
            raise RuntimeError('USB 模式需要连接且授权一台 Android 手机')
        self.serial = devices[0]
        return True

    def prepare(self):
        self.run('shell', 'mkdir -p /sdcard/mac-monitor')
        self.push_page()
        settings_file = RUNTIME / 'phone-settings.json'
        if not settings_file.exists():
            original = self.run('shell', 'settings get global stay_on_while_plugged_in')
            auto_rotation = self.run('shell', 'settings get system accelerometer_rotation')
            rotation = self.run('shell', 'settings get system user_rotation')
            settings_file.write_text(json.dumps(dict(serial=self.serial, stay_on=original,
                                                    accelerometer_rotation=auto_rotation,
                                                    user_rotation=rotation)))
        self.run('shell', 'settings put global stay_on_while_plugged_in 3')
        if self.orientation == 'auto':
            self.run('shell', 'settings put system accelerometer_rotation 1')
        else:
            self.run('shell', 'settings put system accelerometer_rotation 0')
            rotation = {'landscape': '1', 'landscape-flipped': '3', 'portrait': '0'}[self.orientation]
            self.run('shell', 'settings put system user_rotation ' + rotation)
        self.prepared = True

    def push_page(self):
        body, version = page_build()
        built = RUNTIME / 'index-built.html'
        built.write_bytes(body)
        self.page_name = 'index-' + version + '.html'
        self.run('push', str(built), '/sdcard/mac-monitor/' + self.page_name)
        self.run('push', str(built), '/sdcard/mac-monitor/index.html')
        self.page_version = version

    def sync(self, path):
        try:
            if not self.connect():
                raise RuntimeError('手机已断开')
            if not self.prepared:
                self.prepare()
            elif page_build()[1] != self.page_version:
                # Push before the data file announces the new version to the open page.
                self.push_page()
            self.run('push', str(path), '/sdcard/mac-monitor/mac-monitor-data.js.tmp')
            self.run('shell', 'mv /sdcard/mac-monitor/mac-monitor-data.js.tmp /sdcard/mac-monitor/mac-monitor-data.js')
        except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
            if time.monotonic() - self.last_warning > 30:
                LOG.warning('USB 同步暂不可用：%s', str(exc).splitlines()[0])
                self.last_warning = time.monotonic()

    def open(self):
        power = self.run('shell', 'dumpsys power')
        if 'mWakefulness=Asleep' in power:
            self.run('shell', 'input keyevent 26')
        self.run('shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d',
                 'file:///sdcard/mac-monitor/' + self.page_name, '-t', 'text/html',
                 '-n', 'com.android.browser/.BrowserActivity')

    def restore(self):
        path = RUNTIME / 'phone-settings.json'
        if not path.exists():
            return
        settings = json.loads(path.read_text())
        if settings['serial'] != self.serial:
            return
        value = settings['stay_on']
        if value not in ('0', '1', '2', '3', '4', '5', '6', '7'):
            value = '0'
        self.run('shell', 'settings put global stay_on_while_plugged_in ' + value)
        for key in ('user_rotation', 'accelerometer_rotation'):
            original = settings.get(key)
            if original in ('0', '1', '2', '3'):
                self.run('shell', 'settings put system ' + key + ' ' + original)
            elif original == 'null':
                self.run('shell', 'settings delete system ' + key)
        path.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--interval', type=float, default=3)
    parser.add_argument('--usb', action='store_true')
    parser.add_argument('--open-phone', action='store_true')
    parser.add_argument('--orientation', choices=('auto', 'landscape', 'landscape-flipped', 'portrait'), default='auto')
    parser.add_argument('--adb', default=str(Path.home() / 'Library/Caches/homeauto/platform-tools/adb'))
    parser.add_argument('--restore-phone', action='store_true')
    parser.add_argument('--no-ai-usage', action='store_true',
                        help='不采集 Claude Code / Codex 用量')
    args = parser.parse_args()
    if args.interval < 1:
        parser.error('--interval 必须至少为 1 秒')
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
    RUNTIME.mkdir(exist_ok=True)
    phone = Phone(args.adb, args.orientation) if args.usb or args.restore_phone else None
    if args.restore_phone:
        phone.connect()
        phone.restore()
        return
    stop = threading.Event()
    usage = None if args.no_ai_usage else UsageCollector()
    if usage:
        threading.Thread(target=usage.run, args=(stop,), daemon=True).start()
    collector = Collector(usage)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            route = self.path.split('?', 1)[0]
            if route in ('/', '/index.html'):
                body, mime = page_build()[0], 'text/html; charset=utf-8'
            elif route in ('/api/metrics', '/mac-monitor-data.js'):
                sample = collector.snapshot()
                body = json.dumps(sample, ensure_ascii=False)
                if route.endswith('.js'):
                    body, mime = 'receiveMetrics(' + body + ');', 'application/javascript; charset=utf-8'
                else:
                    mime = 'application/json; charset=utf-8'
                body = body.encode()
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    (RUNTIME / 'monitor.pid').write_text(str(os.getpid()))
    LOG.info('Mac 监控：http://%s:%s', args.host, args.port)
    opened = False
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    try:
        # CPU percentages need a real interval after priming psutil.
        stop.wait(1)
        while not stop.is_set():
            started = time.monotonic()
            try:
                sample = collector.collect()
                body = 'receiveMetrics(' + json.dumps(sample, ensure_ascii=False) + ');'
                temporary = RUNTIME / 'mac-monitor-data.js.tmp'
                temporary.write_text(body)
                destination = RUNTIME / 'mac-monitor-data.js'
                temporary.replace(destination)
                if phone:
                    phone.sync(destination)
                    if args.open_phone and phone.prepared and not opened:
                        phone.open()
                        opened = True
                        LOG.info('手机监控页已打开，USB 每 %s 秒更新', args.interval)
            except (OSError, subprocess.SubprocessError, ValueError, RuntimeError):
                LOG.exception('本轮采集失败，页面会标记数据过期')
            stop.wait(max(0, args.interval - (time.monotonic() - started)))
    finally:
        if phone:
            try:
                phone.restore()
            except (OSError, subprocess.SubprocessError):
                LOG.warning('恢复手机常亮设置失败；重连后运行 --restore-phone')
        server.shutdown()
        (RUNTIME / 'monitor.pid').unlink(missing_ok=True)


if __name__ == '__main__':
    main()

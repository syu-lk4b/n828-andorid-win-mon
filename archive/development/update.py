from pathlib import Path
p=Path('outputs/phone-panel/server.py')
s=p.read_text(encoding='utf-8-sig').replace("ADB=pathlib.Path(os.environ.get('LOCALAPPDATA',''))/'Programs/SideQuest/resources/app.asar.unpacked/build/platform-tools/adb.exe'", "ADB=ROOT/'tools/platform-tools/adb.exe'")
s=s.replace("devices=[l.split()[0] for l in run('devices').splitlines() if '\\tdevice' in l]", "run('start-server');time.sleep(2)\n        devices=[l.split()[0] for l in run('devices').splitlines() if '\\tdevice' in l]")
p.write_text(s,encoding='utf-8')

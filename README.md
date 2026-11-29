# Android Windows Monitor

**Give an old Android phone a second life as a Windows performance dashboard and RGB console.**

[中文文档](README.zh-CN.md) · [Security model](SECURITY.md) · [Setup guide](docs/SETUP.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)

A small Windows/Python service and a buildless web interface. No Android APK, cloud account, npm build, or pip dependencies. Portrait and landscape layouts, light/dark themes, and legacy Android WebKit support are included.

## Real phone screenshots

These are actual captures from an AMOI N828 running Android 4.2.1, not design mockups. They show the validated test machine; hardware labels in the application are now detected at runtime.

| Performance · light | RGB console · light |
| --- | --- |
| <img src="docs/screenshots/monitor-light.png" width="270" alt="Portrait CPU, GPU, RAM and sensor dashboard on the phone"> | <img src="docs/screenshots/lighting-light.png" width="270" alt="Portrait RGB effects and color controls on the phone"> |

<details><summary>Dark theme</summary>

<img src="docs/screenshots/monitor-dark.png" width="270" alt="Dark portrait performance dashboard">

</details>

## What it does

- CPU and RAM utilization, system disk usage, and 60-sample load history; refreshes every 2 seconds.
- NVIDIA GPU load, temperature, VRAM and power via the installed NVIDIA driver. Other GPUs do not currently have a telemetry provider.
- Optional motherboard/case/GPU RGB through compatible iGC.Lite vendor libraries: static, breathing, rainbow, color cycle, flicker, tune, lightning, starry night, pulse and off.
- Automatic application of color, brightness and speed changes, with short input debouncing.
- Large portrait controls, side-by-side landscape panels, light/dark switching, and USB-powered screen keep-awake.
- Optional Windows sign-in startup, restricted to a single detected phone IP.

## Compatibility and prerequisites

| Component | Requirement / tested scope |
| --- | --- |
| PC | Windows 10/11; actual validation on the author's Windows machine |
| Python | 3.10 or newer, installed separately; standard library only |
| ADB | Google's Windows SDK Platform-Tools, installed separately or extracted to tools/platform-tools/ |
| Phone | USB debugging authorized; phone and PC on the same trusted LAN |
| Tested phone | AMOI N828, Android 4.2.1, stock browser |
| GPU metrics | NVIDIA driver with nvidia-smi; CPU/RAM monitoring does not require an NVIDIA GPU |
| RGB | Optional, compatible installed iGC.Lite; tested on one motherboard and one graphics card, not a universal RGB driver |

Download [Python](https://www.python.org/downloads/windows/) and [Google Platform-Tools](https://developer.android.com/tools/releases/platform-tools) from their official sources. Review third-party terms yourself. Setup discovers installations; it does not silently download software, accept licenses, or install kernel drivers. See [third-party notices](THIRD_PARTY_NOTICES.md).

## One-command configuration

Open PowerShell in the extracted project folder. For monitoring only:

~~~powershell
.\Setup.cmd -Start
~~~

To enable compatible iGC lighting and Windows sign-in startup:

~~~powershell
.\Setup.cmd -EnableRgb -Autostart -Start
~~~

The command detects Python, ADB and iGC, writes private local configuration, and starts the dashboard. USB debugging authorization is performed on the phone. A Windows administrator prompt is required for firewall changes, startup-task installation, and RGB mode. Monitor-only startup uses limited privileges; RGB startup requires highest privileges.

If dependencies are in nonstandard locations:

~~~powershell
.\Setup.cmd -PythonPath "D:\Python312\python.exe" -AdbPath "D:\Android\platform-tools\adb.exe" -IgcPath "D:\Apps\iGC.Lite" -EnableRgb -Start
~~~

To return to monitor-only mode, run Setup with -DisableRgb. Reconfigure startup with -Autostart after changing the privilege mode. Do not run setup from an elevated terminal for normal monitor-only use. Full parameter details are in [SETUP.md](docs/SETUP.md).

## Daily use

| Command | Action |
| --- | --- |
| Start.cmd | Start/reuse the local service and open the phone page |
| Connect.cmd | Reopen the current page and enable USB keep-awake |
| Doctor.cmd | Check dependencies, ADB and service health |
| Stop.cmd | Stop this project, remove its firewall rule, reopen installed iGC if present |
| Enable-Autostart.cmd | Install/update the current user's sign-in task |
| Disable-Autostart.cmd | Remove that task |
| Export-Source.cmd | Create a clean source ZIP using a public-file allowlist |

The startup task is AMOI-PC-Panel. It waits 20 seconds after sign-in, then up to about 10 minutes for the phone. Closing the launch window does not stop the service. Do not run iGC and this controller concurrently.

## How it connects

~~~text
Android browser -- HTTP + session header token --> Windows Python service
USB / ADB       -- open page, power keep-awake --> Phone
Windows service -- local JSON messages ---------> optional iGC RGB worker
~~~

Android 4.2 lacks ADB reverse, so this implementation uses LAN transport. USB alone is not the data path. A strong per-run credential is carried in the URL fragment and API header; fragments are not sent in HTTP requests. APIs also validate client IP, Host, Origin, JSON type/size, field ranges and write frequency.

## Security limits

This is a trusted home-LAN utility, not an Internet-facing server. HTTP is not encrypted. A compromised network or legacy phone can expose the session credential and allow reading metrics or sending RGB commands. Do not port-forward it or use it on public/untrusted Wi-Fi.

RGB mode elevates the HTTP service and vendor worker. An elevated sign-in task executes local project scripts; anyone who can modify that folder can modify what it runs. Prefer monitor-only mode, keep the project in a private local folder, and do not share/sync writable code with untrusted users. The desktop OneDrive location used during development is not a hardened installation location.

Private configuration, tokens, logs and historical backups live under .local/ and are ignored by Git. Do not upload your working folder as-is. Use Export-Source.cmd and inspect the resulting ZIP. See the [security audit and residual risks](docs/SECURITY-AUDIT.md).

## Layout

~~~text
app/                 Web interface and Python service
scripts/             Setup, lifecycle, firewall, tasks, RGB worker, source export
tests/               Local HTTP security regression tests
config/              Public configuration example
docs/screenshots/    Curated real-phone screenshots
tools/               Instructions; locally installed ADB is ignored
.local/              PRIVATE config, state, logs and archives; never publish
releases/            Generated source ZIP and SHA-256; ignored
~~~

## Troubleshooting and limitations

- No ADB device: unlock the phone, enable USB debugging, select file transfer, use a data-capable cable, and authorize the PC. Run Doctor.cmd.
- Page unavailable: check same-LAN Wi-Fi, run Start.cmd, then Connect.cmd. The credential and address can change on restart.
- RGB unavailable: verify the vendor installation, enable RGB explicitly, accept elevation, run connection detection, and select the correct device. A delivery response is not physical LED readback.
- GPU unavailable: install a supported NVIDIA driver. AMD/Intel GPU providers and CPU temperature are not implemented.
- Portrait: enable phone auto-rotate, then stand it upright. Lighting controls scroll vertically; tabs or deliberate horizontal swipes switch pages.
- Screen: keep-awake applies only while USB is powering the phone. Brightness is adjusted in Android settings; the web theme switch is independent.
- Legacy browsers may have limited fullscreen or TLS support. The UI currently uses Chinese labels; documentation is bilingual.

## Tests and clean-source export

~~~powershell
python -m unittest discover -s tests -v
.\Export-Source.cmd
~~~

The ZIP excludes local credentials, logs, backups, Python/ADB executables and proprietary vendor DLLs. It includes a file hash manifest; a separate SHA-256 is written next to it. This project has hardware validation on the documented phone/PC, not broad hardware certification or a penetration-test guarantee.

## License

Original project source and documentation are licensed under [MIT](LICENSE). Google, Python, NVIDIA and iGC dependencies retain their own licenses. No proprietary vendor libraries are included in the source export.

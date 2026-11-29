# Setup / 配置指南

## Before the command / 前置条件

Install Python 3.10+ and Google Windows Platform-Tools. Authorize USB debugging on exactly one connected phone, and connect it to the PC's trusted local network. RGB additionally needs compatible installed iGC.Lite.

先安装 Python 和 Google Platform-Tools，手机开启 USB 调试并授权，手机与电脑连接同一可信局域网。灯光还需兼容的 iGC.Lite。

Setup discovers Python via an existing local configuration, the py launcher, PATH, and the usual per-user Python installation directory. It discovers ADB via local configuration, tools/platform-tools/, Android Studio's SDK, ANDROID_HOME, or PATH. An explicit parameter takes priority.

## Commands

~~~powershell
# Monitoring only on a fresh copy / 全新副本，纯监控
.\Setup.cmd -Start

# RGB + sign-in startup / 灯光及登录自动启动
.\Setup.cmd -EnableRgb -Autostart -Start

# Switch back to monitoring and update task privileges / 关闭灯光并更新启动权限
.\Setup.cmd -DisableRgb -Autostart

# Upgrade this project's earlier flat layout / 升级本项目旧的平铺目录
.\Setup.cmd -EnableRgb -Autostart -Upgrade -Start
~~~

- PythonPath: existing python.exe; Python 3.10+ required.
- AdbPath: existing adb.exe; retain its supporting DLLs beside it.
- IgcPath: installed vendor directory containing iGameAPI.Contracts.dll. Not needed for monitoring.
- Port: TCP port, 1024–65535; default 8766.
- EnableRgb / DisableRgb: enable or disable optional RGB. Mutually exclusive.
- Autostart: install/update the current user's AMOI-PC-Panel task.
- Start: start/reuse the service after configuration.
- Upgrade: stop only this project's old service/worker and archive known old root files under .local/archive/. Requires elevation. It does not delete arbitrary directories.

Paths are saved to .local/config.json and are excluded from releases. Repeated setup preserves an existing RGB choice unless a switch is supplied. Default fresh-copy mode is monitoring only.

## Privileges and firewall

A firewall helper permits the detected phone IP to reach only the selected PC IPv4 address and TCP port. Existing rule name: Codex-AMOI-Panel-8766. The rule name is stable for compatibility; the actual configured port can change.

Monitor-only launch from a normal terminal stays non-administrator. A separate elevated helper changes the firewall if needed. Monitor-only sign-in tasks use Limited privileges. RGB service/task requires Highest privileges because the vendor libraries access hardware.

UAC prompts are normal Windows security prompts; setup cannot authorize the phone or bypass UAC for you. A single command does not mean zero manual prerequisites or prompts. No remote script is downloaded and executed.

## Startup behavior

Login task: AMOI-PC-Panel. Delay: 20 seconds. Phone wait: up to about 10 minutes. One authorized USB phone is required; Wi-Fi is used for dashboard traffic. Start.cmd can be used later if the phone was absent.

Moving the project again requires rerunning Setup.cmd -Autostart. Stop.cmd stops the current task/service and removes the dedicated firewall rule. Disable-Autostart.cmd removes the task entirely.

## Runtime files / 运行文件

~~~text
.local/config.json                  本机路径与功能选择 / local configuration
.local/state/connection.json         私有会话连接信息 / private session credential
.local/state/service.log             服务状态，不输出令牌 / service status
.local/state/service-error.log       后台异常 / service exceptions
.local/state/startup-error.txt       启动错误 / launch errors
.local/state/setup-error.txt         配置错误 / setup errors
.local/state/autostart-result.txt    任务安装和权限 / task installation result
.local/state/last-client.json        手机 IP 和时间 / last phone contact
.local/archive/                     历史文件，可能含旧凭据 / private historical files
~~~

No uninstaller for Python, ADB, iGC or display drivers is provided: these are separate installations. To remove this project, stop it, disable its startup task, then remove the project folder after preserving any desired local data.

# Mac Monitor

本地 Mac 监控页，针对夏新 N828t 的 Android 4.2 浏览器适配。支持浏览器访问和 USB 同步，无需刷机、root、云服务或手机联网。

## 启动

需要 macOS、Python 3.10+ 和 psutil。当前电脑已经具备依赖；新环境可以运行：

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python monitor.py
```

电脑浏览器打开 http://127.0.0.1:8765 。只运行浏览器版本时，也可以直接使用当前已经安装 psutil 的 `python3 monitor.py`。

连接并授权 Android USB 调试后：

```sh
python3 monitor.py --usb --open-phone
```

ADB 默认使用 `~/Library/Caches/homeauto/platform-tools/adb`，本次已放置 Google 官方工具。可以通过 `--adb /absolute/path/to/adb` 指定其他 Android ADB；注意这台 Mac 原先的 `~/bin/adb` 是其他同名工具。

手机入口为 `file:///sdcard/mac-monitor/index.html`。自动打开时使用内容版本文件名，以避免旧浏览器复用缓存。程序每 3 秒采集 Mac 状态，将约 1KB 的数据文件经 USB 同步到手机；浏览器只更新页面上的数值，不需要刷新整页。页面及数据位于手机 `/sdcard/mac-monitor/`，不安装手机应用。USB 调试连接断开后不再更新，12 秒后显示“数据已过期”。

USB 模式默认开启重力感应自动旋转，并临时开启“USB 或普通充电器供电时保持唤醒”。程序退出时恢复原来的自动旋转、方向和常亮设置；手动按电源键仍可以关闭屏幕。不会绕过密码锁，遇到安全锁屏需要手动解锁。可传入 `--orientation landscape` 固定横屏、`--orientation landscape-flipped` 固定另一侧横屏，或 `--orientation portrait` 固定竖屏；默认值为 `auto`。

当前手机浏览器已启用“设置 → 实验室 → 快速控制”和“全屏”，隐藏地址栏与状态栏。界面按实际视口高度排版：上半屏为 CPU、GPU、内存，下半屏为 Claude Code 与 Codex 用量，底部为网络、磁盘、负载，全部在一屏中显示。青色表示 CPU／应用内存，洋红表示 GPU／系统锁定内存，琥珀表示总内存／压缩内存。CPU 下方为各逻辑核心实时负载，GPU 下方为最近 24 次采样（约 72 秒）的图形利用率。

## 停止与恢复

前台运行时按 `Ctrl-C`。如果在其他终端启动，可在项目目录运行：

```sh
kill -TERM "$(cat .runtime/monitor.pid)"
```

如果上次意外退出或退出时手机不在，重连后恢复常亮设置：

```sh
python3 monitor.py --restore-phone
```

没有安装开机自启服务。Mac 休眠时停止采集；唤醒后程序继续运行，手机仍连接时自动恢复更新。HTTP 服务默认仅监听本机；要在可信局域网使用，显式运行 `--host 0.0.0.0`。

## Wi-Fi 显示

手机已经连入 `scs-sweet-home-2.4g-iot`。当前 Mac 的 Wi-Fi 地址是 `192.168.5.103`，手机浏览器可打开 http://192.168.5.103:8765/ 。这条路径通过 Wi-Fi 更新数据，USB 数据线可以拔掉，也可以换成普通充电器供电。Mac 需要保持运行。

手机主屏幕第一排最右侧已添加 **Mac 监控** 快捷方式，点击直接进入上述 Wi-Fi 页面。浏览器书签中也保存了同名入口。Mac 的地址变化后，需要更新书签和桌面快捷方式。

局域网服务可以这样启动：

```sh
python3 monitor.py --host 0.0.0.0
```

需要同时保留 USB 同步及手机常亮／旋转设置时，启动前连接 USB，并加入 `--usb`。此时不要加 `--open-phone`，以免切回 USB 文件页面。Wi-Fi 模式下数据过期提示与自动恢复同样有效。Mac 的 DHCP 地址变化后，需要在手机上改用新的地址。

## 数据含义

- **CPU**：所有逻辑核心利用率平均，来自 psutil 的两次采样差值。
- **GPU**：Apple 驱动 `IOAccelerator / Device Utilization %`，来自 IORegistry。计数器不可用显示 `—`，不会填成 0。该接口依赖硬件和 macOS，当前 M5 Max 已验证能读取。
- **内存**：从 `vm_stat` 读取。应用内存估算为 `(Anonymous pages − Pages purgeable) × page_size`；加上 wired 和压缩内存作为使用量，文件缓存不计入这一数值。它是监控估算值，可能与活动监视器略有差异。
- **内存压力**：内核 `kern.memorystatus_vm_pressure_level`，区分正常、偏高、很高。
- **网络**：正在运行的物理 `en*` 接口收发差值，不叠加 VPN 虚拟接口；是整台 Mac 的网络流量，不是手机 USB 同步速度。
- **磁盘**：APFS 数据卷可用空间；不是仅根系统卷的大小。
- **交换空间**：当前已用 swap；**负载**为 1 分钟平均 load average，不是 CPU 百分比。
- 页面标注 GB 的容量统一按 GiB（1024³ 字节）计算。

## AI 用量（Claude Code / Codex）

下半屏显示两张卡片，各有 **5H 会话窗口** 与 **7D 每周窗口** 两条分段进度条：

- 进度条和百分比是已用额度；≥60% 变琥珀色，≥85% 变红色。
- 进度条上的白色刻度是该窗口已经过去的时间比例。用量条超过刻度，说明消耗速度快于额度恢复节奏。
- `↻ 3h 51m` 为距离窗口重置的剩余时间。
- 标题下一行是本地时间今日（0 点起）的 token 总量（含缓存读写）与输出 token。

数据来源：

- **Claude Code**：从 macOS 钥匙串 `Claude Code-credentials` 读取 OAuth 访问令牌，每 90 秒调用一次 `https://api.anthropic.com/api/oauth/usage`（与 Claude Code `/usage`、claude-hud 相同的接口），令牌只保存在进程内存中，不写日志、不发送到手机。令牌过期时等待 Claude Code 自行刷新，再从钥匙串重新读取；429 或网络错误后退避 5 分钟。今日 token 由 `~/.claude/projects/**/*.jsonl` 增量统计，按消息 ID 去重。
- **Codex**：读取 `~/.codex/sessions/**/rollout-*.jsonl` 中最新的 `rate_limits` 快照（`limit_id = codex`），不联网。Codex 只在使用时写入快照，所以卡片显示“记录 HH:MM”表示快照时间；窗口重置时间已过则显示 0% 和“已重置”。今日 token 为各会话累计值减去 0 点前的值。

用量采集在独立线程中每 30 秒刷新，不影响每 3 秒的系统指标。不需要时可用 `--no-ai-usage` 关闭。手机只收到百分比、重置时间和 token 数，不包含任何令牌或对话内容。

## 测试

```sh
python3 -m pytest -q tests
```

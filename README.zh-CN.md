# Android Windows Monitor / 安卓电脑监控副屏

让旧安卓手机变成 Windows 性能监控屏与机箱灯光控制台。无需手机 APK、云账号、npm 构建或 pip 依赖，支持竖屏、横屏和明暗主题。

[English](README.md) · [配置指南](docs/SETUP.md) · [安全说明](SECURITY.md) · [安全检查记录](docs/SECURITY-AUDIT.md) · [MIT 许可证](LICENSE)

## 手机实机画面

以下为夏新 AMOI N828（Android 4.2.1）真实截图。截图中的硬件是已验证的测试电脑；当前程序已改为自动识别硬件名称。

| 性能监控 · 亮色 | 灯光控制 · 亮色 |
| --- | --- |
| <img src="docs/screenshots/monitor-light.png" width="270" alt="手机竖屏性能监控实机画面"> | <img src="docs/screenshots/lighting-light.png" width="270" alt="手机竖屏灯光控制实机画面"> |

<details><summary>查看暗色主题</summary>

<img src="docs/screenshots/monitor-dark.png" width="270" alt="手机暗色监控画面">

</details>

## 功能与支持范围

- CPU、内存占用、系统盘容量，每 2 秒更新，保留最近 60 个负载趋势点。
- NVIDIA 显卡负载、温度、显存与功耗，通过已安装驱动的 nvidia-smi 采集。
- 可选 iGC.Lite 灯光接口：主板/机箱与显卡，支持常亮、呼吸、彩虹、渐变、闪烁、跃动、闪电、繁星、脉冲和关闭。
- 颜色、亮度与速度点选或拖动即应用，连续输入短暂合并。
- 竖屏纵向排列、大按键和滑杆，横屏并排显示，主题选择保存在手机浏览器。
- USB 供电常亮、自动打开浏览器，可选登录 Windows 后自动启动。

这不是通用 RGB 驱动：仅验证过一台电脑的主板和显卡，以及夏新 N828。CPU 温度、AMD/Intel GPU 遥测、多手机连接尚未实现。界面目前为中文，文档中英双语。

## 准备环境

| 项目 | 要求 |
| --- | --- |
| 电脑 | Windows 10/11；实机验证范围为开发者当前 Windows 电脑 |
| Python | 3.10 及以上，使用标准库，无需 pip 安装 |
| ADB | Google Windows SDK Platform-Tools，独立安装或放在 tools/platform-tools/ |
| 手机 | 开启 USB 调试，解锁并授权此电脑，使用支持数据传输的 USB 线 |
| 网络 | 手机与电脑处于同一可信局域网 |
| GPU | NVIDIA 遥测需要驱动提供 nvidia-smi；CPU/内存监控不依赖 NVIDIA |
| 灯光 | 可选，需兼容的已安装 iGC.Lite，不附带厂商 DLL |

从 [Python 官网](https://www.python.org/downloads/windows/) 和 [Google 官网](https://developer.android.com/tools/releases/platform-tools) 获取依赖并自行阅读相应许可。配置命令只检测已安装软件，不替你接受第三方协议，也不静默安装驱动。详见 [第三方说明](THIRD_PARTY_NOTICES.md)。

Android 4.2 不支持 adb reverse，本版本通过局域网传输数据，USB 用于供电、调试与打开页面，不能代替 Wi-Fi。

## 一条命令配置

在项目目录打开普通 PowerShell，纯性能监控：

~~~powershell
.\Setup.cmd -Start
~~~

启用兼容的机箱灯光，并设置登录自动启动：

~~~powershell
.\Setup.cmd -EnableRgb -Autostart -Start
~~~

命令会自动检测 Python、ADB 和 iGC 路径，生成本机私有配置，并打开手机面板。手机上的 USB 调试授权需要你操作；Windows 防火墙、计划任务和灯光权限可能弹出管理员提示。

默认不启用灯光，纯监控计划任务为普通权限；灯光模式需要管理员权限。日常纯监控请从普通终端运行，不要主动以管理员身份启动。

自定义依赖路径：

~~~powershell
.\Setup.cmd -PythonPath "D:\Python312\python.exe" -AdbPath "D:\Android\platform-tools\adb.exe" -IgcPath "D:\Apps\iGC.Lite" -EnableRgb -Start
~~~

关闭灯光功能：使用 -DisableRgb；如果同时配置了自动启动，再加 -Autostart 更新任务权限。已配置用户重复运行 Setup 时会保留原有灯光选择，除非显式指定开关。参数说明见 [配置指南](docs/SETUP.md)。

## 日常操作

| 文件 | 用途 |
| --- | --- |
| Start.cmd | 启动或复用服务并打开手机页面 |
| Connect.cmd | 重连页面、设置 USB 供电常亮 |
| Doctor.cmd | 检查 Python、ADB、手机和服务状态 |
| Stop.cmd | 停止项目服务、移除专用防火墙规则、恢复已安装的 iGC |
| Enable-Autostart.cmd | 安装或更新当前用户登录启动任务 |
| Disable-Autostart.cmd | 移除该启动任务 |
| Export-Source.cmd | 通过白名单导出可分享的源码 ZIP |

自动启动任务名 AMOI-PC-Panel，登录后延迟 20 秒，最多等待手机连接约 10 分钟。关闭命令窗口不影响后台服务。不要让原 iGC 与本项目同时控制同一灯光设备。

手机页面通过顶部按钮或明显左右滑动切页，上下滑动用于滚动。竖屏请打开系统自动旋转；屏幕亮度由 Android 系统调整，网页明暗主题是另一项设置。USB 拔掉后恢复手机原有休眠行为。“全屏”是否有效取决于浏览器。

## 安全边界

这是可信家庭局域网工具，不是公网服务。传输为未加密 HTTP，旧安卓和局域网攻击者仍可能造成风险。不要做端口转发，不要接入公共或不可信 Wi-Fi。

已加入每次启动随机凭据、API 请求头鉴权、手机 IP 限制、Host/Origin 校验、JSON 类型/长度/数值校验、写入限速、连接数和超时限制。凭据放在 URL 片段中，不随 HTTP URL 发给服务器；这不等同于 HTTPS 加密。

灯光模式的 HTTP 服务与厂商工作进程具有管理员权限。管理员启动任务会执行项目中的本地脚本，能改写项目目录的人也能改写启动代码。推荐在私人本地目录使用，不要把具有管理员自动启动的代码放入可被不可信人员修改的共享/同步目录。开发时使用的 OneDrive 桌面不是加固安装路径。

本机配置、令牌、日志和旧备份集中在 .local/，不会进入源码包。不要直接上传整个工作目录；发布时运行 Export-Source.cmd，并检查 ZIP 内容。详细风险及已完成的修复见 [安全检查记录](docs/SECURITY-AUDIT.md)。

## 目录

~~~text
app/                 网页与 Python 服务
scripts/             配置、启动、停止、重连、防火墙、任务、灯光和源码导出
config/              公开配置示例
tests/               HTTP 接口安全回归测试
docs/screenshots/    已检查的手机实机截图
tools/               依赖说明；本机 ADB 文件不参与发布
.local/              私有配置、运行状态、日志和历史归档，不要分享
releases/            生成的干净源码包及 SHA-256，不参与 Git
~~~

## 排错

- 无手机：解锁、授权 USB 调试，检查数据线与文件传输模式，运行 Doctor.cmd。
- 无页面：确认同一局域网，运行 Start.cmd 和 Connect.cmd；重启后地址或凭据会变化。
- 灯光不生效：确认 iGC 兼容、显式启用灯光、允许管理员提示并连接检测；接口“已发送”不是硬件回读证明。
- 无显卡数据：检查 NVIDIA 驱动；其他品牌 GPU 暂无提供器。
- 启动错误：查看 .local/state/startup-error.txt、service-error.log、setup-error.txt。
- 已连接手机：.local/state/last-client.json 记录最近访问 IP 和时间。

## 测试与开源发布

~~~powershell
python -m unittest discover -s tests -v
.\Export-Source.cmd
~~~

导出只包含公开源码、配置示例、文档、许可证和经过筛选的截图；排除凭据、日志、备份、个人路径、本机配置、ADB/Python 可执行文件和厂商 DLL。源码包包含文件哈希清单，旁边附 ZIP 的 SHA-256。

本项目采用 [MIT](LICENSE)。第三方软件保留自身许可。测试不能保证无漏洞或适配所有硬件；安全检查不是第三方渗透测试认证。

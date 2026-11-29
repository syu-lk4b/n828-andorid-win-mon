# 局域网相机 / CAM DECK

把 AMOI N828（Android 4.2.1 / API 17）作为 Wi-Fi 摄像头，在同一局域网的 Mac 浏览器观看。独立于现有的 Mac 性能监控项目。

## 使用

1. 手机连接 Wi-Fi，打开 **局域网相机**。
2. 在 Mac 浏览器打开手机屏幕上显示的完整地址，包含 `?key=...`。点“复制观看地址”可以在手机上复制。
3. 手机可切换前后镜头、停止和重新开始；Mac 页面可旋转、重新连接和全屏。

视频通过 Wi-Fi 传输，USB 仅用于安装和调试，也可另接充电器供电。当前手机地址是 `192.168.5.159:8766`，路由器重新分配地址后以手机屏幕为准。

**手机须保持此应用在前台且屏幕点亮。** 切换到 Mac 监控页面、返回桌面或锁屏会停止相机和 HTTP 服务；返回应用后自动恢复，手动停止的画面须点击“开始画面”。手机重启后需要手动打开应用。

## 已实现

- 原生 Camera API 采集；默认后置镜头，优先 640 × 480。
- NV21 转 JPEG，质量 55，编码频率上限 5 帧/秒。AMOI N828 实测后置约 3.5 帧/秒、前置约 4 帧/秒，具体随光照、负载和网络变化。
- MJPEG 实时画面、单帧 JPEG 和状态接口；同时最多两路视频连接。
- 根据手机方向调整浏览器画面，另有手动旋转按钮；本机预览保持宽高比。
- 每次安装生成随机观看密钥，应用私有存储保留密钥；所有 HTTP 接口都检查密钥。
- 仅在内存保留最近一帧，没有录音权限，不保存照片或录像，不接入云服务。原型没有移动侦测、消息提醒、后台拍摄和开机启动。

观看地址使用局域网 HTTP，应仅在可信局域网使用；不要给此端口做公网转发。旧系统浏览器能力有限，使用 Mac 上的现代浏览器观看。

## 构建与安装

在 Mac 上，需要 Java 17 或更新版本、Python 3，以及已授权的 USB 调试设备。已在 Corretto Java 25 / Apple Silicon + Rosetta 环境完成构建、安装。

```sh
python3 camera/build.py --install
/Users/syu/Library/Caches/homeauto/platform-tools/adb shell am start -n local.homeauto.camera/.CameraActivity
```

构建脚本从 Google 下载 Android API 17 平台和 Build Tools 35，缓存至 `~/Library/Caches/homeauto/android-sdk`，校验 Build Tools 官方 SHA-1。APK 使用本机开发密钥和兼容 Android 4 的 v1 签名。输出 `camera/build/homeauto-camera.apk`。不需要 Gradle 或第三方应用商店。

## 验证

```sh
python3 camera/check.py --url '手机屏幕显示的完整观看地址' --frames 60
```

检查观看页、错误密钥被拒绝、JPEG 完整性、连续 MJPEG 帧内容变化、采集计数推进。当前工作区可省略 `--url`，使用 `.runtime/camera-connection.json` 中的本机连接信息（不提交到版本库）。

真机已验证前后镜头、停止/重开、退出前台即停止，以及返回应用恢复。短时验证不代表已通过全天连续运行测试。

## 接口

以下接口均须携带相同的 `?key=...`：

| 路径 | 返回 |
| --- | --- |
| `/` | 浏览器观看页面 |
| `/stream.mjpg` | MJPEG 视频流 |
| `/snapshot.jpg` | 当前 JPEG；尚无画面时返回 503 |
| `/status` | 分辨率、旋转角、镜头、采集帧数、平均帧率、最近一帧距今毫秒数 |

JPEG 本身保留相机原始方向，网页根据 `/status` 的 `rotation` 字段旋转显示。

Android 4.2 使用[传统 Camera API](https://developer.android.com/media/camera/camera-deprecated/camera-api)；Camera2/CameraX 需要更新的 Android 系统。

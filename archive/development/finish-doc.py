from pathlib import Path
p=Path('outputs/phone-panel/README.md');s=p.read_text(encoding='utf-8').replace('手机页面连通验证仍在进行。','手机 Android 4.2.1 浏览器已连接并持续获取数据，横屏显示已验证。USB 供电时屏幕常亮已开启。');s+='\n需要重新打开手机页面时运行 Reconnect-Phone.cmd；平时启动使用 Start-Admin-LAN.cmd，停止并恢复 iGC 使用 Stop-Panel.cmd。\n';p.write_text(s,encoding='utf-8')
p=Path('outputs/phone-panel/server.py');s=p.read_text(encoding='utf-8').replace('关闭窗口可停止服务。局域网版保持手机与电脑在同一网络。','服务在后台运行；使用 Stop-Panel.cmd 停止。手机与电脑需保持同一局域网。');p.write_text(s,encoding='utf-8')

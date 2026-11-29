from pathlib import Path
p=Path('outputs/phone-panel/README.md');s=p.read_text(encoding='utf-8');s=s.replace('顶部按钮或左右滑动切换页面。','点选颜色、灯效或拖动滑块会自动应用（约 350 毫秒合并连续拖动）；顶部按钮或左右滑动切换页面。');s+='\n手机已开启 USB 供电时常亮（系统 stay_on_while_plugged_in=2）；拔掉充电线后仍按手机原有休眠设置工作。\n';p.write_text(s,encoding='utf-8')

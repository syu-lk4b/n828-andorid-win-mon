@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
tools\platform-tools\adb.exe start-server
timeout /t 2 >nul
tools\platform-tools\adb.exe shell svc power stayon usb
"C:\Users\syu\AppData\Local\Programs\Python\Python312\python.exe" -X utf8 connect-phone.py

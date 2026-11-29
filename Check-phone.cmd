@echo off
cd /d "%~dp0"
tools\platform-tools\adb.exe start-server
timeout /t 3 >nul
tools\platform-tools\adb.exe devices -l > phone-diagnostics.txt
tools\platform-tools\adb.exe shell getprop ro.build.version.release >> phone-diagnostics.txt 2>&1
tools\platform-tools\adb.exe shell getprop ro.product.model >> phone-diagnostics.txt 2>&1
type phone-diagnostics.txt
pause

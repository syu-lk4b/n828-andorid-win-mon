@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\task.ps1" -Install %*

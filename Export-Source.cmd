@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\export-source.ps1" %*

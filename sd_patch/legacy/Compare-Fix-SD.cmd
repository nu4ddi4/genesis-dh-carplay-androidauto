@echo off
chcp 65001 >nul
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\compare-fix-sd.ps1" %*
echo.
pause

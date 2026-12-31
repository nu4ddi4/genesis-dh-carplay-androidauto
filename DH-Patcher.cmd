@echo off
setlocal
chcp 65001 >nul
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0tools\dh-patcher.ps1" %*
set "rc=%errorlevel%"
pause
exit /b %rc%

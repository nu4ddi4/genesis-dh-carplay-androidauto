@echo off
setlocal
if "%~1"=="" (
  powershell -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0..\check-logs.ps1"
) else (
  powershell -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0..\check-logs.ps1" -Zip "%~1"
)
set "rc=%errorlevel%"
pause
exit /b %rc%

@echo off
setlocal
cd /d "%~dp0"
py -3 -B android_build.py
if errorlevel 1 (
  echo No new APK was delivered. Check the reported step.
  pause
  exit /b 1
)
pause
exit /b 0

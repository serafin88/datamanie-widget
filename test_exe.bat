@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\DatamanieWidget\DatamanieWidget.exe" (
  echo Executable not found. Run build_windows.bat first.
  pause
  exit /b 1
)
start "" "dist\DatamanieWidget\DatamanieWidget.exe"

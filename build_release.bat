@echo off
setlocal
cd /d "%~dp0"
call build_windows.bat --no-pause
if errorlevel 1 goto :fail
call build_installer.bat
if errorlevel 1 goto :fail
echo RELEASE BUILD COMPLETE.
if /i not "%~1"=="--no-pause" pause
exit /b 0
:fail
echo RELEASE BUILD FAILED. Check the output above.
if /i not "%~1"=="--no-pause" pause
exit /b 1

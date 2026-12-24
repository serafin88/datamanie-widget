@echo off
setlocal
cd /d "%~dp0"
title Datamanie Widget 1.1.0 - Windows build
echo.
echo Datamanie Widget v1.1.0 - GUI and diagnostic executable build
where py >nul 2>&1
if errorlevel 1 goto :fail
py -m pip install -r requirements-windows.lock.txt
if errorlevel 1 goto :fail
py -m PyInstaller --noconfirm --clean DatamanieWidget.spec
if errorlevel 1 goto :fail
echo.
py verify_runtime.py
if errorlevel 1 goto :fail
py collect_licenses.py
if errorlevel 1 goto :fail
echo BUILD COMPLETE:
echo dist\DatamanieWidget\DatamanieWidget.exe
echo dist\DatamanieWidget\DatamanieWidgetDebug.exe
echo WARNING: Run only one variant at a time.
if /i not "%~1"=="--no-pause" pause
exit /b 0
:fail
echo BUILD FAILED. Check the output.
if /i not "%~1"=="--no-pause" pause
exit /b 1

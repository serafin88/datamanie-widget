@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\DatamanieWidget\DatamanieWidget.exe" goto :missing
if not exist "dist\DatamanieWidget\DatamanieWidgetDebug.exe" goto :missing
if not exist "dist\DatamanieWidget\_internal\python*.dll" goto :missing
if not exist "dist\DatamanieWidget\_internal\playwright\driver\node.exe" goto :missing
py verify_runtime.py
if errorlevel 1 exit /b 1
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  echo Inno Setup 6 compiler not found. Install Inno Setup 6.3 or newer.
  exit /b 1
)
"%ISCC%" installer.iss
exit /b %errorlevel%
:missing
echo Application distribution is missing or incomplete. Run build_windows.bat or build_release.bat first.
exit /b 1

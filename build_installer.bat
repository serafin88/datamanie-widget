@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if "%~1"=="" (
    echo Usage: build_installer.bat VENV_PYTHON --iscc ISCC_PATH
    exit /b 2
)
if not exist "%~1" (
    echo Explicit Python interpreter not found.
    exit /b 2
)
set "BUILD_PYTHON=%~1"
"%BUILD_PYTHON%" -E -s -X utf8 -B "%~dp0build_installer.py" %2 %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

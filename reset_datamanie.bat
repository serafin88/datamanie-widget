@echo off
cls
setlocal
 tasklist /FI "IMAGENAME eq DatamanieWidget.exe" /NH | find /I "DatamanieWidget.exe" >nul && goto running
 tasklist /FI "IMAGENAME eq DatamanieWidgetDebug.exe" /NH | find /I "DatamanieWidgetDebug.exe" >nul && goto running
 echo This removes credentials, settings, cache, browser profile, logs and autostart.
 choice /C YN /M "Continue (Y=yes, N=no)"
 if errorlevel 2 exit /b 0
 reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v DatamanieWidget /f
 cmdkey /delete:login@DatamanieWidget_O2
 cmdkey /delete:DatamanieWidget_O2
 if exist "%APPDATA%\DatamanieWidget" rmdir /s /q "%APPDATA%\DatamanieWidget"
 if exist "%APPDATA%\DatamanieWidget" (echo ERROR: Could not remove the configuration folder.) else (echo Configuration folder removed or does not exist.)
 echo Check the cmdkey results above.
 pause
 exit /b
:running
 echo Close the widget first.
 pause
 exit /b 1

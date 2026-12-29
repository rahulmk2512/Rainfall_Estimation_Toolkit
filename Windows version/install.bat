@echo off
setlocal
title Rainfall Estimation Toolkit Installer
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
set "INSTALL_RESULT=%ERRORLEVEL%"
echo.
if not "%INSTALL_RESULT%"=="0" echo Installation failed. See the error and log path above.
pause
exit /b %INSTALL_RESULT%

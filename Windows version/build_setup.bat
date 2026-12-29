@echo off
setlocal
title Rainfall Estimation Toolkit Signed Release Builder
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_setup.ps1" %*
set "BUILD_RESULT=%ERRORLEVEL%"
echo.
if not "%BUILD_RESULT%"=="0" echo Signed release was not produced. Review the error above.
pause
exit /b %BUILD_RESULT%

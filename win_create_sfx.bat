@echo off
setlocal EnableExtensions
title Rainfall Estimation Toolkit SFX Builder

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

set "SOURCE=%ROOT%\standalone_app"
set "ICON=%ROOT%\Linux version\icon.ico"
set "LOGO=%ROOT%\Linux version\icon.png"
set "OUTDIR=%ROOT%\sfx"
set "OUTFILE=%OUTDIR%\RainfallEstimationToolkit.exe"
set "STAGE=%TEMP%\RainfallEstimationToolkit_sfx_stage"
set "APPDIR=%STAGE%\RainfallEstimationToolkit"
set "COMMENT=%STAGE%\sfx_comment.txt"
set "WINRAR="

echo.
echo Rainfall Estimation Toolkit
echo Creating a Windows self-extracting package...
echo.

if not exist "%SOURCE%\RainfallEstimationToolkit.exe" (
    echo ERROR: standalone_app is missing RainfallEstimationToolkit.exe
    echo Build the standalone app first, then rerun this script.
    goto :fail
)
if not exist "%SOURCE%\_internal\" (
    echo ERROR: standalone_app is missing the _internal folder.
    goto :fail
)
if not exist "%ICON%" (
    echo ERROR: icon file not found:
    echo   %ICON%
    goto :fail
)
if not exist "%LOGO%" (
    echo ERROR: logo image not found:
    echo   %LOGO%
    goto :fail
)

if exist "%ProgramFiles%\WinRAR\WinRAR.exe" set "WINRAR=%ProgramFiles%\WinRAR\WinRAR.exe"
if not defined WINRAR if exist "%ProgramFiles(x86)%\WinRAR\WinRAR.exe" set "WINRAR=%ProgramFiles(x86)%\WinRAR\WinRAR.exe"
if not defined WINRAR (
    echo ERROR: WinRAR was not found.
    echo Install WinRAR, then rerun this script.
    goto :fail
)

if exist "%STAGE%" rmdir /s /q "%STAGE%"
mkdir "%APPDIR%" >nul
if not exist "%OUTDIR%" mkdir "%OUTDIR%" >nul

echo Copying standalone files into RainfallEstimationToolkit...
robocopy "%SOURCE%" "%APPDIR%" /E /NFL /NDL /NJH /NJS /nc /ns /np >nul
set "COPY_RESULT=%ERRORLEVEL%"
if %COPY_RESULT% GEQ 8 (
    echo ERROR: failed to copy standalone_app files. Robocopy code %COPY_RESULT%.
    goto :fail
)

copy /y "%ICON%" "%APPDIR%\icon.ico" >nul
copy /y "%LOGO%" "%APPDIR%\icon.png" >nul

> "%COMMENT%" (
    echo Title=Rainfall Estimation Toolkit
    echo Path=%%USERPROFILE%%\Desktop
    echo Text
    echo {
    echo Rainfall Estimation Toolkit
    echo.
    echo Developed by:
    echo Rahul MK, Binoy C, Sabu P.
    echo.
    echo Support email:
    echo rahulmk2512@gmail.com
    echo binoykdl003@gmail.com
    echo.
    echo GitHub:
    echo https://github.com/rahulmk2512/Rainfall_Estimation_Toolkit
    echo.
    echo About the application
    echo ---------------------
    echo Rainfall Estimation Toolkit is a desktop application for processing weather radar data and generating rainfall estimation products.
    echo.
    echo It helps users:
    echo - Download radar datasets
    echo - Remove radar clutter
    echo - Convert radar volumes into gridded NetCDF products
    echo - Estimate rainfall from radar reflectivity
    echo - Generate PPI and CAPPI products
    echo - Inspect datasets on an interactive map
    echo - Manage loaded layers and review processing logs
    echo.
    echo The application works with radar NetCDF files and can produce NetCDF and GeoTIFF outputs. The map view uses an online basemap, so an internet connection is needed for map tiles.
    echo.
    echo This package is a Windows standalone build. Python is not required to run it.
    echo.
    echo How to run
    echo ----------
    echo 1. Extract the complete archive to a writable folder.
    echo 2. Keep RainfallEstimationToolkit.exe and the _internal folder together.
    echo 3. Double-click Start Rainfall Estimation Toolkit.bat, or run RainfallEstimationToolkit.exe.
    echo.
    echo The first launch can take a few seconds while the map starts.
    echo.
    echo Logs are written to:
    echo %%LOCALAPPDATA%%\RainfallEstimationToolkit\logs
    echo }
    echo Overwrite=1
)

if exist "%OUTFILE%" del /f /q "%OUTFILE%"

echo Building %OUTFILE%
echo This can take several minutes.
echo.

start /wait "" "%WINRAR%" a -r -m3 -sfx "-iicon%ICON%" "-iimg%LOGO%" "-iimg%LOGO%" "-z%COMMENT%" -ep1 -ibck -y "%OUTFILE%" "%APPDIR%"
set "SFX_RESULT=%ERRORLEVEL%"
if not "%SFX_RESULT%"=="0" (
    echo ERROR: WinRAR failed to create the SFX archive. Code %SFX_RESULT%.
    goto :fail
)
if not exist "%OUTFILE%" (
    echo ERROR: SFX archive was not created.
    goto :fail
)

if exist "%STAGE%" rmdir /s /q "%STAGE%"

echo.
echo SFX archive created successfully.
echo   %OUTFILE%
echo.
echo When this file is opened, it shows the application information and
echo extracts the program into a folder named RainfallEstimationToolkit.
echo.
pause
exit /b 0

:fail
echo.
pause
exit /b 1

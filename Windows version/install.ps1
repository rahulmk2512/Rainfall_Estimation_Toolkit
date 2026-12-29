#requires -Version 5.1
[CmdletBinding()]
param([switch]$NoLaunch, [switch]$BuildOnly, [string]$BuildDirectory = '')

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Run this installer on Windows, not Linux or WSL.' }
if (-not [Environment]::Is64BitOperatingSystem) { throw '64-bit Windows is required.' }

$AppName = 'Rainfall Estimation Toolkit'
$ExeName = 'RainfallEstimationToolkit.exe'
$InstallRoot = Join-Path $env:LOCALAPPDATA 'Programs\RainfallEstimationToolkit'
$LogRoot = Join-Path $env:LOCALAPPDATA 'RainfallEstimationToolkit\logs'
$BuildRoot = Join-Path $PSScriptRoot '.windows-build'
if ($BuildDirectory) { $BuildRoot = [IO.Path]::GetFullPath($BuildDirectory) }
$StepCount = if ($BuildOnly) { 5 } else { 7 }
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$LogPath = Join-Path $LogRoot "install-$Stamp.log"
New-Item -ItemType Directory -Force -Path $LogRoot | Out-Null

function Show-Step([int]$Number, [string]$Message) {
    Write-Host "`n[$Number/$StepCount] $Message" -ForegroundColor Cyan
    Write-Progress -Activity "Installing $AppName" -Status $Message -PercentComplete (($Number - 1) * 100 / $StepCount)
}

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    # Windows PowerShell treats native stderr as ErrorRecord objects, even for pip progress.
    $savedPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $Program @Arguments 2>&1 | ForEach-Object { Write-Host "$_" }
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $savedPreference
    }
    if ($code -ne 0) { throw "$Program failed (exit code $code). Check the log: $LogPath" }
}

function Find-Python {
    # A missing launcher version is an expected probe failure, not an installer failure.
    $ErrorActionPreference = 'Continue'
    $candidates = @()
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        foreach ($version in @('-3.12', '-3.11')) {
            $found = & $launcher.Source $version -c 'import sys; print(sys.executable)' 2>$null
            if ($LASTEXITCODE -eq 0 -and $found) { $candidates += [string]$found }
        }
    }
    foreach ($tag in @('312', '311')) {
        $candidates += Join-Path $env:LOCALAPPDATA "Programs\Python\Python$tag\python.exe"
    }
    $onPath = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($onPath -and $onPath.Source -notlike '*\WindowsApps\*') { $candidates += $onPath.Source }
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            & $candidate -c 'import sys; sys.exit(0 if sys.version_info[:2] in ((3,11),(3,12)) and sys.maxsize>2**32 else 1)' 2>$null
            if ($LASTEXITCODE -eq 0) { return $candidate }
        }
    }
    return $null
}

function Test-Bundle([string]$Executable, [string]$SourceScript = '') {
    $checkId = [guid]::NewGuid().ToString('N')
    $report = Join-Path $LogRoot "self-test-$checkId.json"
    $checkLog = [IO.Path]::ChangeExtension($report, '.log')
    $nativeArgs = @('--self-test', ('"' + $report + '"'))
    $workingDirectory = Split-Path -Parent $Executable
    if ($SourceScript) {
        $nativeArgs = @(('"' + $SourceScript + '"')) + $nativeArgs
        $workingDirectory = $PSScriptRoot
    }
    Write-Host "Startup check log: $checkLog"
    $process = Start-Process -FilePath $Executable -ArgumentList $nativeArgs -WorkingDirectory $workingDirectory -PassThru
    try {
        # Retain the process handle so ExitCode remains available after a fast exit.
        $processHandle = $process.Handle
        $completed = $process.WaitForExit(180000)
        if (-not $completed) {
            if (-not $process.HasExited) { $process.Kill() }
            if (Test-Path -LiteralPath $checkLog) { Get-Content -LiteralPath $checkLog -Tail 40 | ForEach-Object { Write-Host $_ } }
            throw "Startup check timed out. Last completed operation is in $checkLog. Also check Windows CodeIntegrity events if no log was created."
        }
        $result = $null
        if (Test-Path -LiteralPath $report) { $result = Get-Content -LiteralPath $report -Raw | ConvertFrom-Json }
        if ($process.ExitCode -ne 0 -or -not $result -or $result.success -ne $true) {
            $detail = "No success report (exit code $($process.ExitCode))."
            if ($result -and $result.PSObject.Properties['error']) { $detail = $result.error }
            if (Test-Path -LiteralPath $checkLog) { Get-Content -LiteralPath $checkLog -Tail 40 | ForEach-Object { Write-Host $_ } }
            if ($detail -match 'Application Control|blocked this file') {
                Write-Host 'Windows security policy blocked a dependency. Smart App Control has no per-app exception: use a trusted signed release or an approved build environment. This installer does not disable security controls.' -ForegroundColor Yellow
            }
            throw "Startup check failed: $detail See $checkLog"
        }
    } finally {
        $process.Dispose()
    }
}

$transcriptStarted = $false
$locationPushed = $false
try {
    Start-Transcript -Path $LogPath | Out-Null
    $transcriptStarted = $true
    Push-Location -LiteralPath $PSScriptRoot
    $locationPushed = $true
    if ($BuildOnly) { Write-Host 'Build-only mode: no installation, shortcuts, or application launch.' }
    else { Write-Host 'This builds and installs for the current user; administrator access is not needed.' }
    Write-Host "Internet access and several GB of free disk space are required. Log: $LogPath"
    foreach ($required in @('main.py', 'requirements.txt', 'packaging\windows.spec', 'map\leaflet.html')) {
        if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "Missing source file: $required. Extract the entire Windows version folder first." }
    }

    Show-Step 1 'Finding 64-bit Python 3.12 or 3.11'
    $Python = Find-Python
    if (-not $Python) {
        $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
        if (-not $winget) { throw 'Install 64-bit Python 3.12 from python.org, then run install.bat again (WinGet is unavailable).' }
        Write-Host 'Installing Python 3.12 for this user through WinGet.'
        Invoke-Checked $winget.Source @('install', '--id', 'Python.Python.3.12', '--exact', '--source', 'winget', '--scope', 'user', '--architecture', 'x64', '--silent', '--accept-package-agreements', '--accept-source-agreements')
        $Python = Find-Python
        if (-not $Python) { throw 'Python was not detected after installation. Reopen install.bat or install 64-bit Python 3.12 manually.' }
    }

    Show-Step 2 'Creating an isolated build environment'
    New-Item -ItemType Directory -Force -Path $BuildRoot | Out-Null
    $Venv = Join-Path $BuildRoot 'venv'
    Invoke-Checked $Python @('-m', 'venv', $Venv)
    $BuildPython = Join-Path $Venv 'Scripts\python.exe'

    Show-Step 3 'Installing requirements and packaging tools'
    Invoke-Checked $BuildPython @('-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools', 'wheel')
    Invoke-Checked $BuildPython @('-m', 'pip', 'install', '-r', (Join-Path $PSScriptRoot 'requirements.txt'), 'pyinstaller>=6,<7', 'pyinstaller-hooks-contrib')
    Invoke-Checked $BuildPython @('-m', 'pip', 'check')
    Write-Host 'Checking source dependencies before building (pip check does not test DLL loading).'
    Test-Bundle $BuildPython (Join-Path $PSScriptRoot 'main.py')

    Show-Step 4 'Building the Windows executable (this may take several minutes)'
    $Dist = Join-Path $BuildRoot 'dist'
    Invoke-Checked $BuildPython @('-m', 'PyInstaller', '--noconfirm', '--clean', '--distpath', $Dist, '--workpath', (Join-Path $BuildRoot 'work'), (Join-Path $PSScriptRoot 'packaging\windows.spec'))
    $Bundle = Join-Path $Dist 'RainfallEstimationToolkit'

    Show-Step 5 'Checking the built executable and bundled dependencies'
    Test-Bundle (Join-Path $Bundle $ExeName)

    if ($BuildOnly) {
        Write-Progress -Activity "Installing $AppName" -Completed
        Write-Host "Checked application bundle: $Bundle"
        exit 0
    }

    Show-Step 6 'Installing the application and checking the installed copy'
    # A new release folder keeps previous installations and generated data untouched.
    $Release = Join-Path $InstallRoot "releases\$Stamp"
    New-Item -ItemType Directory -Force -Path $Release | Out-Null
    Get-ChildItem -LiteralPath $Bundle -Force | Copy-Item -Destination $Release -Recurse -Force
    $InstalledExe = Join-Path $Release $ExeName
    Test-Bundle $InstalledExe

    Show-Step 7 'Creating Desktop and Start Menu shortcuts'
    $shell = New-Object -ComObject WScript.Shell
    foreach ($folder in @([Environment]::GetFolderPath('DesktopDirectory'), [Environment]::GetFolderPath('Programs'))) {
        if (-not $folder) { throw 'Could not find the current user shortcut folder.' }
        New-Item -ItemType Directory -Force -Path $folder | Out-Null
        $shortcut = $shell.CreateShortcut((Join-Path $folder "$AppName.lnk"))
        $shortcut.TargetPath = $InstalledExe
        $shortcut.WorkingDirectory = $Release
        $shortcut.IconLocation = "$InstalledExe,0"
        $shortcut.Description = $AppName
        $shortcut.Save()
    }
    Write-Progress -Activity "Installing $AppName" -Completed
    Write-Host "`nInstallation complete: $InstalledExe" -ForegroundColor Green
    Write-Host 'The executable needs its adjacent _internal folder. Do not move the EXE alone.'
    if (-not $NoLaunch) { Start-Process -FilePath $InstalledExe -WorkingDirectory $Release }
} catch {
    Write-Progress -Activity "Installing $AppName" -Completed
    Write-Host "`nInstallation failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Log: $LogPath"
    exit 1
} finally {
    if ($locationPushed) { Pop-Location }
    if ($transcriptStarted) { Stop-Transcript | Out-Null }
}

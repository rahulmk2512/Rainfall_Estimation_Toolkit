#requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[0-9a-fA-F]{40}$')]
    [string]$CertificateThumbprint,
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string]$Version = '1.1.0',
    [string]$SignToolPath = '',
    [string]$InnoCompilerPath = '',
    [ValidatePattern('^https?://[^\s"$]+$')]
    [string]$TimestampUrl = 'http://timestamp.digicert.com'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Build the Windows release on Windows, not Linux or WSL.' }

function Invoke-Native([string]$Program, [string[]]$Arguments) {
    $saved = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $Program @Arguments 2>&1 | ForEach-Object { Write-Host "$_" }
        $code = $LASTEXITCODE
    } finally { $ErrorActionPreference = $saved }
    if ($code -ne 0) { throw "$Program failed with exit code $code. No release should be distributed." }
}

function Assert-Signature([string]$Path) {
    Invoke-Native $SignToolPath @('verify', '/pa', $Path)
}

function Sign-NativeFile([string]$Path) {
    $signature = Get-AuthenticodeSignature -LiteralPath $Path
    if ($signature.Status -eq 'NotSigned') {
        Invoke-Native $SignToolPath @('sign', '/sha1', $CertificateThumbprint, '/s', 'My', '/fd', 'SHA256', '/tr', $TimestampUrl, '/td', 'SHA256', $Path)
    } elseif ($signature.Status -ne 'Valid') {
        # Do not hide tampering or replace an invalid publisher signature with ours.
        throw "Existing signature is $($signature.Status) on $Path. Obtain a verified dependency before releasing."
    }
    Assert-Signature $Path
}

$transcriptStarted = $false
try {
    $certificate = Get-Item -LiteralPath "Cert:\CurrentUser\My\$CertificateThumbprint" -ErrorAction Stop
    if (-not $certificate.HasPrivateKey -or $certificate.NotAfter -le (Get-Date) -or $certificate.NotBefore -gt (Get-Date)) {
        throw 'A currently valid code-signing certificate with an accessible private key is required.'
    }
    if ($certificate.Subject -eq $certificate.Issuer) { throw 'A self-signed certificate cannot be used for this release. Use a publicly trusted code-signing provider.' }
    $eku = @($certificate.Extensions | Where-Object { $_ -is [Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension] } | ForEach-Object { $_.EnhancedKeyUsages } | ForEach-Object { $_.Value })
    if ($eku -notcontains '1.3.6.1.5.5.7.3.3') { throw 'The selected certificate is not a code-signing certificate.' }

    if (-not $SignToolPath) {
        $tool = Get-Command signtool.exe -ErrorAction SilentlyContinue
        if ($tool) { $SignToolPath = $tool.Source }
        else {
            $sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
            $tool = Get-ChildItem -Path "$sdk\*\x64\signtool.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
            if ($tool) { $SignToolPath = $tool.FullName }
        }
    }
    if (-not $SignToolPath -or -not (Test-Path -LiteralPath $SignToolPath)) { throw 'Install the Windows SDK signing tools or supply -SignToolPath.' }
    if (-not $InnoCompilerPath) {
        $compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
        if ($compiler) { $InnoCompilerPath = $compiler.Source }
        else {
            foreach ($base in @(${env:ProgramFiles(x86)}, $env:ProgramFiles, (Join-Path $env:LOCALAPPDATA 'Programs'))) {
                $candidate = Join-Path $base 'Inno Setup 6\ISCC.exe'
                if (Test-Path -LiteralPath $candidate) { $InnoCompilerPath = $candidate; break }
            }
        }
    }
    if (-not $InnoCompilerPath -or -not (Test-Path -LiteralPath $InnoCompilerPath)) { throw 'Install Inno Setup 6.3 or newer from jrsoftware.org or supply -InnoCompilerPath.' }

    $id = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
    $work = Join-Path $PSScriptRoot ".windows-build\release-$id"
    $staging = Join-Path $work 'setup'
    New-Item -ItemType Directory -Force -Path $staging | Out-Null
    Start-Transcript -Path (Join-Path $work 'release.log') | Out-Null
    $transcriptStarted = $true
    Write-Host 'Building a fresh signed release. No Windows security settings will be changed.'
    Write-Host 'Build on a machine where the source dependencies are permitted to run.'
    Write-Host "Signing identity: $($certificate.Subject)"

    # Use a new environment on every release, leaving existing installations untouched.
    Invoke-Native 'powershell.exe' @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $PSScriptRoot 'install.ps1'), '-BuildOnly', '-BuildDirectory', $work)
    $bundle = Join-Path $work 'dist\RainfallEstimationToolkit'
    $nativeFiles = @(Get-ChildItem -LiteralPath $bundle -Recurse -File | Where-Object { $_.Extension.ToLowerInvariant() -in @('.exe', '.dll', '.pyd') })
    if ($nativeFiles.Count -eq 0) { throw 'No native files found in application bundle.' }
    $index = 0
    foreach ($file in $nativeFiles) {
        Write-Progress -Activity 'Signing and verifying native dependencies' -Status $file.Name -PercentComplete (100 * $index / $nativeFiles.Count)
        Sign-NativeFile $file.FullName
        $index++
    }
    Write-Progress -Activity 'Signing and verifying native dependencies' -Completed

    $report = Join-Path $work 'signed-self-test.json'
    $exe = Join-Path $bundle 'RainfallEstimationToolkit.exe'
    $process = Start-Process -FilePath $exe -WorkingDirectory $bundle -ArgumentList @('--self-test', ('"' + $report + '"')) -PassThru
    try {
        $handle = $process.Handle
        if (-not $process.WaitForExit(180000)) {
            if (-not $process.HasExited) { $process.Kill() }
            throw "Signed bundle check timed out. See $work\signed-self-test.log"
        }
        if ($process.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $report)) { throw "Signed bundle failed its self-test. See $work\signed-self-test.log" }
        $result = Get-Content -LiteralPath $report -Raw | ConvertFrom-Json
        if ($result.success -ne $true) { throw "Signed bundle reported failure. See $work\signed-self-test.log" }
    } finally { $process.Dispose() }

    # Inno signs both Setup and its embedded uninstaller using this named signer.
    $signCommand = '$q{0}$q sign /sha1 {1} /s My /fd SHA256 /tr $q{2}$q /td SHA256 $f' -f $SignToolPath, $CertificateThumbprint, $TimestampUrl
    Invoke-Native $InnoCompilerPath @("/DBundleDir=$bundle", "/DReleaseVersion=$Version", "/DBuildId=$id", "/O$staging", "/Sret=$signCommand", (Join-Path $PSScriptRoot 'packaging\windows_setup.iss'))
    $setup = Join-Path $staging "RainfallEstimationToolkit-$Version-Setup.exe"
    Assert-Signature $setup
    $output = Join-Path $PSScriptRoot "dist\$Version-$id"
    New-Item -ItemType Directory -Force -Path $output | Out-Null
    Copy-Item -LiteralPath $setup -Destination $output
    $published = Join-Path $output (Split-Path -Leaf $setup)
    $hash = (Get-FileHash -LiteralPath $published -Algorithm SHA256).Hash
    "$hash  $(Split-Path -Leaf $published)" | Set-Content -LiteralPath "$published.sha256" -Encoding ascii
    Write-Host "Signed installer created: $published" -ForegroundColor Green
    Write-Host 'Test this Setup on a clean Windows machine with Smart App Control enabled before distributing.'
} catch {
    Write-Host "Release build stopped: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
} finally {
    if ($transcriptStarted) { Stop-Transcript | Out-Null }
}

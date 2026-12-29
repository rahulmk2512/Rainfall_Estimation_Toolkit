# Signed Windows Installer

## What This Provides

`build_setup.ps1` creates one signed `RainfallEstimationToolkit-<version>-Setup.exe` containing the application, Python, Qt WebEngine, and the scientific dependencies. End users run Setup rather than installing Python, running pip, or compiling the application. Setup installs for the current user, creates Desktop and Start Menu shortcuts, and registers an uninstaller in Windows Installed apps.

**No signed installer has been produced or tested on Windows from the Linux development environment.** These files are the release build process, not an already signed download. A fresh installer or ZIP does not fix Smart App Control trust by itself.

## Required Build Environment

- A 64-bit Windows build machine where the source dependencies are permitted to run. The existing laptop blocks unsigned Pandas/NetCDF imports, so it cannot finish this build while those dependencies remain blocked. Use an approved Windows build environment; the scripts do not modify Smart App Control, Defender, or App Control policies.
- A publicly trusted code-signing certificate from a provider accepted by Smart App Control, accessible in `Cert:\CurrentUser\My` with its private key, including any required hardware-token provider. A self-signed certificate is not a substitute. Never send private keys or certificate passwords in chat or commit them to this repository.
- Windows SDK `signtool.exe`, and Inno Setup 6.3 or newer from [jrsoftware.org](https://jrsoftware.org/isinfo.php). Install these on the build machine, not on the recipient's laptop.
- Internet access for dependencies and timestamping, and several GB of free space. Python 3.12 or 3.11 is used; the existing build helper attempts to install Python via WinGet if needed.

Microsoft explains [trusted signing requirements](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control). This script supports a certificate-store SignTool workflow, not a cloud-signing service. Local Authenticode validation alone cannot guarantee that every target's reputation and security policies will accept a release.

## Build

From PowerShell in `Windows version`, replace the placeholder with your certificate's 40-character thumbprint:

```powershell
.\build_setup.ps1 -CertificateThumbprint YOUR_CERTIFICATE_THUMBPRINT -Version 1.1.0
```

Alternatively, run `build_setup.bat` and enter the thumbprint when prompted. Tool locations can be explicit:

```powershell
.\build_setup.ps1 -CertificateThumbprint YOUR_CERTIFICATE_THUMBPRINT `
  -SignToolPath "C:\Program Files (x86)\Windows Kits\10\bin\<SDK version>\x64\signtool.exe" `
  -InnoCompilerPath "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
```

The process validates the certificate and tools, creates a fresh timestamped build environment, runs source and bundle checks, then signs every unsigned `.exe`, `.dll`, and `.pyd` in the bundle. Existing valid publisher signatures are preserved and verified; invalid signatures stop the release rather than being overwritten. The signed bundle is tested again. Inno Setup signs the installer, its temporary setup copies, and its uninstaller. The final installer is signature-verified before publication.

Output:

```text
Windows version\dist\<version>-<build ID>\
    RainfallEstimationToolkit-<version>-Setup.exe
    RainfallEstimationToolkit-<version>-Setup.exe.sha256
```

Build logs and intermediate files remain under `.windows-build\release-<build ID>`. The build process neither installs the application nor overwrites an existing installation. The certificate thumbprint is not a secret; private key access stays with the Windows certificate provider. Timestamp service access and any hardware-token authorization are required during signing.

## Acceptance Test Before Distribution

1. Use a clean Windows test machine with Smart App Control **On** and no development Python installed. Verify the setup signature and SHA-256 against the release artifact.
2. Install using Setup, confirm the publisher, and launch from each shortcut.
3. Test online basemap loading, a real radar input, grid conversion, and PPI/CAPPI/rainfall exports. Verify exported values and spatial alignment.
4. Check CodeIntegrity events for any blocked components. Do not label a release Smart App Control-compatible until it passes on the target configuration.
5. Test upgrade and removal using Windows Installed apps. Generated datasets and logs must remain intact.

Setup installs to `%LOCALAPPDATA%\Programs\RainfallEstimationToolkit\releases\<build ID>`. It leaves previous release folders intact and updates shortcuts. Its uninstaller removes files registered by Setup, not user-created datasets or the old script-only installations. Back up datasets before manually removing old folders. Application logs remain in `%LOCALAPPDATA%\RainfallEstimationToolkit\logs`; Inno Setup logs are in the user's temporary directory.

For personal development only, `install.bat` remains the older unsigned build-and-install route. It does **not** solve Smart App Control blocks and is not the release installer to give end users.

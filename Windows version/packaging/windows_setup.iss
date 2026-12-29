; Compile only through build_setup.ps1: bundle, version, build ID and signer are required.
#ifndef BundleDir
  #error BundleDir is required
#endif
#ifndef ReleaseVersion
  #error ReleaseVersion is required
#endif
#ifndef BuildId
  #error BuildId is required
#endif

[Setup]
AppId={{C7BFDD53-AC8D-4AAF-AD76-2F94239B813A}
AppName=Rainfall Estimation Toolkit
AppVersion={#ReleaseVersion}
DefaultDirName={localappdata}\Programs\RainfallEstimationToolkit
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableProgramGroupPage=yes
OutputBaseFilename=RainfallEstimationToolkit-{#ReleaseVersion}-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\releases\{#BuildId}\RainfallEstimationToolkit.exe
SignTool=ret
SignedUninstaller=yes
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
#if FileExists(BundleDir + "\_internal\icon.ico")
SetupIconFile={#BundleDir}\_internal\icon.ico
#endif

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}\releases\{#BuildId}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Rainfall Estimation Toolkit"; Filename: "{app}\releases\{#BuildId}\RainfallEstimationToolkit.exe"; WorkingDir: "{app}\releases\{#BuildId}"
Name: "{userdesktop}\Rainfall Estimation Toolkit"; Filename: "{app}\releases\{#BuildId}\RainfallEstimationToolkit.exe"; WorkingDir: "{app}\releases\{#BuildId}"

[Run]
Filename: "{app}\releases\{#BuildId}\RainfallEstimationToolkit.exe"; Description: "Open Rainfall Estimation Toolkit"; WorkingDir: "{app}\releases\{#BuildId}"; Flags: nowait postinstall skipifsilent

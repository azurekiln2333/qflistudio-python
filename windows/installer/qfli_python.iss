; Inno Setup script for the QFLIPyFlow Windows x64 installer.
;
; CI passes AppVersion, SourceDir, OutputDir and OutputBaseFilename with /D.
; SourceDir is then a staged copy of the release directory that also holds
; the MSVC runtime DLLs. Without the defines the script packages the local
; "flutter build windows --release" output, so it compiles from any directory.
;
; Paths resolve from this file, not from the working directory. ASCII only.

#define AppName "QFLIPyFlow"
#define AppPublisher "azurekiln2333"
#define AppExeName "qfli_python.exe"
#define RepoRoot AddBackslash(SourcePath) + "..\.."

#ifndef SourceDir
  #define SourceDir RepoRoot + "\build\windows\x64\runner\Release"
#endif
#ifndef AppVersion
  #define AppVersion GetFileVersion(AddBackslash(SourceDir) + AppExeName)
#endif
#ifndef OutputDir
  #define OutputDir RepoRoot + "\build\windows\installer"
#endif
#ifndef OutputBaseFilename
  #define OutputBaseFilename AppName + "-" + AppVersion + "-windows-x64-setup"
#endif

; x64compatible also admits Arm64 Windows with x64 emulation. It needs
; Inno Setup 6.3; an older compiler only knows x64.
#if Ver >= 0x06030000
  #define Architectures "x64compatible"
#else
  #define Architectures "x64"
#endif

[Setup]
; AppId identifies the product for upgrades and uninstall. Never change it.
AppId={{5E7B3C1A-9D42-4A86-B0F3-2C6E81D7A954}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://github.com/azurekiln2333/qflistudio-python
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
; A per-user install needs no elevation. The dialog also offers all users.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed={#Architectures}
ArchitecturesInstallIn64BitMode={#Architectures}
; The Flutter Windows engine requires Windows 10 or later.
MinVersion=10.0
LicenseFile={#RepoRoot}\LICENSE
SetupIconFile={#RepoRoot}\windows\runner\resources\app_icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName={#AppName}
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseFilename}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Static plugin archives and linker by-products are not runtime files.
Source: "{#SourceDir}\*"; DestDir: "{app}"; Excludes: "*.lib,*.exp,*.pdb,*.ilk"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
; A silent install never starts the app.
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

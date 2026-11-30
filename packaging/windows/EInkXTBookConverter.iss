#define AppName "EInkXT Book Converter"
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef AppArchitecture
  #define AppArchitecture "x64"
#endif

[Setup]
AppId={{B32D41F8-E50F-4F7D-A4F7-25DE5C6D9E31}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=EInkXT Project
DefaultDirName={autopf}\EInkXT Book Converter
DefaultGroupName=EInkXT Book Converter
UninstallDisplayIcon={app}\EInkXTBookConverter.exe
OutputDir=..\..\dist\release-assets
OutputBaseFilename=EInkXTBookConverter-{#AppVersion}-windows-{#AppArchitecture}-Setup
SetupIconFile=..\icon.ico
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\..\dist\EInkXTBookConverter\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\EInkXT Book Converter"; Filename: "{app}\EInkXTBookConverter.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\EInkXT Book Converter"; Filename: "{app}\EInkXTBookConverter.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\EInkXTBookConverter.exe"; Description: "Launch EInkXT Book Converter"; Flags: postinstall nowait skipifsilent

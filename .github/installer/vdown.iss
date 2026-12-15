#ifndef MyAppVersion
  #define MyAppVersion "2.1.0"
#endif

[Setup]
AppId={{8D4F6C2B-9E3A-4C7D-9B2A-1F5E7A8D3C90}
AppName=VDown
AppVersion={#MyAppVersion}
AppVerName=VDown {#MyAppVersion}
AppPublisher=VDown
AppPublisherURL=https://github.com/dularacharith/vdown
AppSupportURL=https://github.com/dularacharith/vdown/issues
AppUpdatesURL=https://github.com/dularacharith/vdown/releases
DefaultDirName={autopf}\VDown
DefaultGroupName=VDown
AllowNoIcons=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\..\dist
OutputBaseFilename=vdown-setup
SetupIconFile=..\..\assets\icon.ico
UninstallDisplayIcon={app}\vdown.exe
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\..\dist\vdown.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\VDown"; Filename: "{app}\vdown.exe"
Name: "{group}\{cm:UninstallProgram,VDown}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\VDown"; Filename: "{app}\vdown.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\vdown.exe"; Description: "{cm:LaunchProgram,VDown}"; Flags: nowait postinstall skipifsilent

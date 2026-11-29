[Setup]
AppId={{A5EAB640-77DB-494B-84C0-31D5782A8C2D}
AppName=Stream to Sonos
AppVersion={#AppVersion}
AppPublisherURL=https://github.com/pmatra/Stream-to-Sonos
AppUpdatesURL=https://github.com/pmatra/Stream-to-Sonos/releases
DefaultDirName={localappdata}\Programs\Stream to Sonos
DefaultGroupName=Stream to Sonos
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupArchitecture=x64
OutputBaseFilename=Stream-to-Sonos-Setup-{#AppVersion}-x64
SetupIconFile=Stream to Sonos.ico
UninstallDisplayIcon={app}\Stream to Sonos.exe
VersionInfoVersion={#AppVersion}
VersionInfoProductName=Stream to Sonos
VersionInfoDescription=Stream to Sonos Installer
AppMutex=Local\StreamToSonosTray
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "{#Artifacts}\Stream to Sonos.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "Setup.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Artifacts}\Notices\*"; DestDir: "{app}\Notices"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{autoprograms}\Stream to Sonos"; Filename: "{app}\Stream to Sonos.exe"; AppUserModelID: "StreamToSonos.Tray"

[Run]
Filename: "{app}\Stream to Sonos.exe"; Description: "Launch Stream to Sonos"; Flags: nowait postinstall skipifsilent unchecked

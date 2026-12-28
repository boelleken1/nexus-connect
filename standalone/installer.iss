#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{E152E50A-7ABA-4E6C-8B54-4B10B25B4DB4}
AppName=Nexus Connect
AppVersion={#AppVersion}
AppPublisher=Nexus
DefaultDirName={localappdata}\Programs\NexusConnect
DefaultGroupName=Nexus Connect
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=NexusConnectSetup
SetupIconFile=assets\nexus.ico
UninstallDisplayIcon={app}\NexusConnect\NexusConnect.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\dist\NexusConnect\*"; DestDir: "{app}\NexusConnect"; Flags: recursesubdirs ignoreversion
Source: "..\desktop-agent\dist\NexusConnectAgent.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Nexus Connect"; Filename: "{app}\NexusConnect\NexusConnect.exe"
Name: "{autoprograms}\Nexus Connect Agent"; Filename: "{app}\NexusConnectAgent.exe"
Name: "{autodesktop}\Nexus Connect"; Filename: "{app}\NexusConnect\NexusConnect.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\NexusConnect\NexusConnect.exe"; Description: "Start Nexus Connect"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

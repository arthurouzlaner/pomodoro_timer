#define AppName "Pomodoro Timer"
#define AppVersion "1.0"
#define AppExe "Pomodoro.exe"

[Setup]
AppId={{8F3C2A71-6B14-4E9A-9C2D-7A1E5B8D4F20}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\Pomodoro Timer
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=PomodoroSetup
SetupIconFile=pomodoro.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Start Pomodoro Timer"; Flags: nowait postinstall skipifsilent

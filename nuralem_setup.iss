[Setup]
AppName=NURALEM OS
AppVersion=4.0
AppPublisher=NURALEM Systems
DefaultDirName={autopf}\NURALEM
DefaultGroupName=NURALEM
DisableProgramGroupPage=yes
OutputDir=.\installer
OutputBaseFilename=Nuralem_Setup_v4
SetupIconFile=nuralem.ico
UninstallDisplayIcon={app}\NURALEM.exe
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные значки:"; Flags: unchecked

[Files]
; Бағдарламаның бүкіл папкасын көшіреміз (onedir)
Source: "dist\NURALEM\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Түпнұсқа логолар
Source: "nuralemlogo.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "Secret Stamp.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "Staricon.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "nuralem.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\NURALEM"; Filename: "{app}\NURALEM.exe"; IconFilename: "{app}\nuralem.ico"
Name: "{autodesktop}\NURALEM"; Filename: "{app}\NURALEM.exe"; Tasks: desktopicon; IconFilename: "{app}\nuralem.ico"

[Run]
Filename: "{app}\NURALEM.exe"; Description: "Запустить NURALEM"; Flags: nowait postinstall skipifsilent

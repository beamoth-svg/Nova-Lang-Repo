; Inno Setup script: Windows installer for Nova Lang.
; Registers the .nova file type for the current user (no administrator rights needed).
; Double-click a .nova file = run it in a console window. Right-click > Bearbeiten = open in the editor.

[Setup]
AppName=Nova Lang
AppVersion=1.0.0
AppPublisher=Nova Lang
DefaultDirName={autopf}\Nova Lang
DefaultGroupName=Nova Lang
OutputDir=..\..\output
OutputBaseFilename=Nova-Lang-Setup-x64
SetupIconFile=..\icons\4aa84657-Nova-editor.ico
UninstallDisplayIcon={app}\nova-lang.exe
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ChangesAssociations=yes
WizardStyle=modern

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Desktop-Verknüpfung erstellen"; GroupDescription: "Zusätzliche Symbole:"

[Files]
Source: "..\..\dist\nova-lang\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\icons\fda7df82-nova-document.ico"; DestDir: "{app}"; DestName: "nova-document.ico"; Flags: ignoreversion

[Icons]
Name: "{group}\Nova Lang Editor"; Filename: "{app}\nova-lang.exe"
Name: "{group}\Nova Lang deinstallieren"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Nova Lang"; Filename: "{app}\nova-lang.exe"; Tasks: desktopicon

[Registry]
; File type .nova
Root: HKCU; Subkey: "Software\Classes\.nova"; ValueType: string; ValueName: ""; ValueData: "NovaLang.Script"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\NovaLang.Script"; ValueType: string; ValueName: ""; ValueData: "Nova Lang Script"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\NovaLang.Script\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\nova-document.ico"
; Doppelklick: ausführen (Konsolenfenster bleibt offen, bis Enter gedrückt wird)
Root: HKCU; Subkey: "Software\Classes\NovaLang.Script\shell\run"; ValueType: string; ValueName: ""; ValueData: "Ausführen"
Root: HKCU; Subkey: "Software\Classes\NovaLang.Script\shell\run\command"; ValueType: string; ValueName: ""; ValueData: """{app}\nova-lang.exe"" --run ""%1"""
; Rechtsklick: im Editor öffnen
Root: HKCU; Subkey: "Software\Classes\NovaLang.Script\shell\edit"; ValueType: string; ValueName: ""; ValueData: "Im Editor öffnen"
Root: HKCU; Subkey: "Software\Classes\NovaLang.Script\shell\edit\command"; ValueType: string; ValueName: ""; ValueData: """{app}\nova-lang.exe"" ""%1"""
; Standard-Verb
Root: HKCU; Subkey: "Software\Classes\NovaLang.Script\shell"; ValueType: string; ValueName: ""; ValueData: "run"

[Run]
Filename: "{app}\nova-lang.exe"; Description: "Nova Lang jetzt starten"; Flags: nowait postinstall skipifsilent

; Installer Windows di Archimista (Inno Setup 6). Prima serve il pacchetto PyInstaller in dist\archimista.
;
;   iscc.exe /DMyAppVersion=0.60.0 archimista_installer.iss
;
; Produce output\Archimista-Setup-<versione>.exe. Lo prova tests_bundle\smoke_installer.py.
; Testi senza accenti, tranne dove indicato: il file si legge uguale con qualunque codifica.

#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif
#define MyAppName "Archimista"
#define MyAppURL "https://github.com/doriansoru/archimista-python"
#define MyAppExeName "Archimista.exe"

[Setup]
; Non cambiare AppId: serve a riconoscere un'installazione precedente e aggiornarla
AppId={{A3B7C9D1-4E5F-6A7B-8C9D-0E1F2A3B4C5D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppName}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}/releases

; Sempre nella cartella personale di chi installa: niente password di amministratore, database
; scrivibile e non leggibile dagli altri account. In "Programmi" l'app non potrebbe scrivere.
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes

ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

OutputDir=output
OutputBaseFilename=Archimista-Setup-{#MyAppVersion}
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Aggiornamento: via le librerie della versione precedente. I dati stanno fuori da _internal.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\archimista\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\Password dimenticata"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--password-dimenticata"; WorkingDir: "{app}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent

[Code]
// La disinstallazione toglie solo i file del programma: l'archivio resta, e si dice dove.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and not UninstallSilent and FileExists(ExpandConstant('{app}\db.sqlite3')) then
    MsgBox('Il programma e stato rimosso, ma il tuo archivio no.' + #13#10#13#10 +
           'Schede, allegati e copie di sicurezza sono ancora in:' + #13#10 + ExpandConstant('{app}') + #13#10#13#10 +
           'Se reinstalli Archimista li ritrovi. Se non ti servono, elimina la cartella.', mbInformation, MB_OK);
end;

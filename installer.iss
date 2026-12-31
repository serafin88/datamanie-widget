#define AppVersion "1.3.0"
[Setup]
AppId=DatamanieWidget
AppName=Datamanie Widget
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}.0
VersionInfoProductVersion={#AppVersion}.0
VersionInfoTextVersion={#AppVersion}
VersionInfoProductTextVersion={#AppVersion}
AppPublisher=serafin88
AppPublisherURL=https://github.com/serafin88/datamanie-widget
DefaultDirName={localappdata}\Programs\DatamanieWidget
DefaultGroupName=Datamanie Widget
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableProgramGroupPage=yes
UsePreviousTasks=no
OutputDir=installer-output
OutputBaseFilename=DatamanieWidget-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
AppMutex=Local\DatamanieWidget_SingleInstance_v1
CloseApplications=no
RestartApplications=no
SetupIconFile=DatamanieWidget.ico
UninstallDisplayIcon={app}\DatamanieWidget.exe
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "cs"; MessagesFile: "compiler:Languages\Czech.isl"
[CustomMessages]
cs.Desktop=Vytvořit zástupce na ploše
en.Desktop=Create a desktop shortcut
cs.Launch=Spustit Datamanie Widget
en.Launch=Launch Datamanie Widget
cs.Keep=Chcete zachovat nastavení widgetu pro případnou další instalaci?%n%nPřihlašovací údaje, relace a uložená data budou odstraněny.
en.Keep=Would you like to keep the widget settings for a possible future installation?%n%nCredentials, sessions and cached data will be removed.
cs.CleanupFailed=Odstranění uživatelských dat se nezdařilo. Ukončete widget a zkuste odinstalaci znovu.
en.CleanupFailed=User data cleanup failed. Close the widget and retry uninstall.
cs.Yes=Ano
en.Yes=Yes
cs.No=Ne
en.No=No
cs.ExitTitle=Ukončit instalaci
en.ExitTitle=Exit Setup
cs.ExitQuestion=Instalace není dokončena. Chcete ji ukončit?
en.ExitQuestion=Setup is not complete. Do you want to exit?
cs.KeepTitle=Průvodce odinstalací
en.KeepTitle=Uninstall Wizard
cs.RuntimeMissing=Je vyžadován Microsoft Visual C++ Redistributable x64 (14.51.36247 nebo novější). Otevřít oficiální stránku pro stažení? Poté spusťte instalaci znovu.
en.RuntimeMissing=Microsoft Visual C++ Redistributable x64 (14.51.36247 or newer) is required. Open the official download page? Then run Setup again.
cs.EdgeMissing=Je vyžadován Microsoft Edge (stabilní verze). Otevřít oficiální stránku pro stažení? Poté spusťte instalaci znovu.
en.EdgeMissing=Microsoft Edge (stable channel) is required. Open the official download page? Then run Setup again.
cs.SecurityNoticeTitle=Bezpečnostní upozornění
en.SecurityNoticeTitle=Security notice
cs.SecurityNoticeDescription=Informace o digitálním podpisu a bezpečném stažení.
en.SecurityNoticeDescription=Information about digital signing and download safety.
cs.SecurityNoticeText=Instalátor a spustitelné soubory aplikace vytvořené projektem nejsou digitálně podepsané.%n%nWindows SmartScreen může zobrazit upozornění. Bezpečnostní zásady mohou instalaci odmítnout.%n%nKontrolní součty SHA-256 ověřují integritu souborů, nikoliv totožnost vydavatele.%n%nStahujte pouze z oficiálních vydání projektu a ověřte kontrolní součty.%n%nKvůli instalaci nevypínejte Windows Defender, SmartScreen ani jiné bezpečnostní ochrany.
en.SecurityNoticeText=The project-generated installer and application executables are not digitally signed.%n%nWindows SmartScreen may display a warning. Security policies may reject installation.%n%nSHA-256 checksums verify file integrity, not publisher identity.%n%nDownload only from official project releases and verify the checksums.%n%nDo not disable Windows Defender, SmartScreen or other security protections to install the application.
[Tasks]
Name: "desktopicon"; Description: "{cm:Desktop}"
[Files]
Source: "dist\DatamanieWidget\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[InstallDelete]
Type: files; Name: "{app}\LGPL_LIBRARY_REPLACEMENT.md"
Type: filesandordirs; Name: "{app}\DatamanieWidgetDebug"
; Replace the complete bundled runtime, including obsolete native DLLs.
Type: filesandordirs; Name: "{app}\_internal"
; Remove notices for the retired Mesa/LLVM software OpenGL renderer.
Type: filesandordirs; Name: "{app}\licenses\native\mesa-11.2.2"
Type: filesandordirs; Name: "{app}\licenses\native\llvm-3.6.2.src"
[Registry]
Root: HKCU; Subkey: "Software\DatamanieWidget"; ValueType: string; ValueName: "InitialLanguage"; ValueData: "{language}"; Flags: uninsdeletevalue uninsdeletekeyifempty
; Register uninstall cleanup for the ID written at ssPostInstall.
Root: HKCU; Subkey: "Software\DatamanieWidget"; ValueType: none; ValueName: "InstallId"; Flags: uninsdeletevalue
[Icons]
Name: "{group}\Datamanie Widget"; Filename: "{app}\DatamanieWidget.exe"
Name: "{group}\Uninstall Datamanie Widget"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Datamanie Widget"; Filename: "{app}\DatamanieWidget.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\DatamanieWidget.exe"; Description: "{cm:Launch}"; Flags: nowait postinstall skipifsilent
[Code]
const
  WidgetRunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';
  WidgetUninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\DatamanieWidget_is1';
  WidgetRunName = 'DatamanieWidget';

function IsManagedStartup(InstalledPath, RunValue: String): Boolean;
begin
  InstalledPath := AddBackslash(InstalledPath);
  Result := (CompareText(RunValue, '"' + InstalledPath + 'DatamanieWidget.exe"') = 0) or
    (CompareText(RunValue, '"' + InstalledPath + 'DatamanieWidget\DatamanieWidget.exe"') = 0) or
    (CompareText(RunValue, '"' + InstalledPath + 'DatamanieWidget.exe" --autostart') = 0);
end;

type
  TInstallGuid = record
    D1: Cardinal;
    D2, D3: Word;
    D4: array[0..7] of Byte;
  end;

function CoCreateGuid(var Guid: TInstallGuid): Integer;
  external 'CoCreateGuid@ole32.dll stdcall';

{ Fixed-width conversion avoids relying on unsupported IntToHex in Pascal Script. }
function InstallHex(Value: Cardinal; Digits: Integer): String;
var
  I: Integer;
  HexDigits: String;
begin
  HexDigits := '0123456789abcdef';
  Result := '';
  for I := 1 to Digits do
  begin
    Result := HexDigits[(Value mod 16) + 1] + Result;
    Value := Value div 16;
  end;
end;

{ Generate a fresh event ID for each completed installation, not each launch. }
function NewInstallId(): String;
var
  G: TInstallGuid;
  I: Integer;
begin
  if CoCreateGuid(G) <> 0 then
    RaiseException('Could not generate installation ID.');
  Result := InstallHex(G.D1, 8) + InstallHex(G.D2, 4) + InstallHex(G.D3, 4);
  for I := 0 to 7 do
    Result := Result + InstallHex(G.D4[I], 2);
  Result := Lowercase(Result);
end;

{ Explicit labels avoid the Windows UI language in our own confirmations. }
function LocalizedConfirm(const Caption, Question: String): Integer;
var
  Form: TSetupForm;
  TextLabel: TNewStaticText;
  YesButton, NoButton: TNewButton;
begin
  Form := CreateCustomForm(ScaleX(390), ScaleY(145), False, True);
  try
    Form.Caption := Caption;
    Form.ClientWidth := ScaleX(390);
    Form.ClientHeight := ScaleY(145);
    TextLabel := TNewStaticText.Create(Form);
    TextLabel.Parent := Form;
    TextLabel.Left := ScaleX(16);
    TextLabel.Top := ScaleY(16);
    TextLabel.Width := Form.ClientWidth - ScaleX(32);
    TextLabel.AutoSize := False;
    TextLabel.Height := ScaleY(90);
    TextLabel.WordWrap := True;
    TextLabel.Caption := Question;
    YesButton := TNewButton.Create(Form);
    YesButton.Parent := Form;
    YesButton.SetBounds(Form.ClientWidth - ScaleX(178), ScaleY(110), ScaleX(75), ScaleY(25));
    YesButton.Caption := CustomMessage('Yes');
    YesButton.ModalResult := mrYes;
    NoButton := TNewButton.Create(Form);
    NoButton.Parent := Form;
    NoButton.SetBounds(Form.ClientWidth - ScaleX(91), ScaleY(110), ScaleX(75), ScaleY(25));
    NoButton.Caption := CustomMessage('No');
    NoButton.ModalResult := mrNo;
    NoButton.Default := True;
    Form.ActiveControl := NoButton;
    Result := Form.ShowModal();
  finally
    Form.Free();
  end;
end;

function RuntimeReady(): Boolean;
var
  Installed, Major, Minor, Bld: Cardinal;
  Key: String;
begin
  Key := 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64';
  Result := False;
  if not RegQueryDWordValue(HKLM64, Key, 'Installed', Installed) then Exit;
  if Installed <> 1 then Exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Major', Major) then Exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Minor', Minor) then Exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Bld', Bld) then Exit;
  Result := (Major > 14) or ((Major = 14) and ((Minor > 51) or ((Minor = 51) and (Bld >= 36247))));
end;

{ Match the Windows stable-channel paths in Playwright 1.66.1. }
// Check file presence at an expected stable Edge location.
// Presence alone does not establish browser health or authenticity.
function EdgeExistsAt(const Prefix: String): Boolean;
begin
  Result := False;
  if Prefix = '' then Exit;
  Result := FileExists(AddBackslash(Prefix) +
    'Microsoft\Edge\Application\msedge.exe');
end;

function EdgeReady(): Boolean;
var
  HomeDrive, NativeProgramFiles: String;
begin
  Result := True;
  if EdgeExistsAt(GetEnv('LOCALAPPDATA')) then Exit;
  { Setup is a 32-bit process; Playwright uses native Windows paths. }
  NativeProgramFiles := GetEnv('PROGRAMW6432');
  if NativeProgramFiles = '' then
    NativeProgramFiles := GetEnv('PROGRAMFILES');
  if EdgeExistsAt(NativeProgramFiles) then Exit;
  if EdgeExistsAt(GetEnv('PROGRAMFILES(X86)')) then Exit;
  HomeDrive := GetEnv('HOMEDRIVE');
  if HomeDrive <> '' then
  begin
    if EdgeExistsAt(HomeDrive + '\Program Files') then Exit;
    if EdgeExistsAt(HomeDrive + '\Program Files (x86)') then Exit;
  end;
  Result := False;
end;

function InitializeSetup(): Boolean;
var
  ErrorCode: Integer;
begin
  Result := RuntimeReady();
  if not Result then
  begin
    if WizardSilent then Exit;
    if LocalizedConfirm('Microsoft Visual C++ Redistributable', CustomMessage('RuntimeMissing')) = mrYes then
      ShellExec('open', 'https://aka.ms/vc14/vc_redist.x64.exe', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
    Exit;
  end;

  Result := EdgeReady();
  if not Result then
  begin
    Log('Required Microsoft Edge stable executable not found.');
    if WizardSilent then Exit;
    if LocalizedConfirm('Microsoft Edge', CustomMessage('EdgeMissing')) = mrYes then
      ShellExec('open', 'https://www.microsoft.com/edge/download', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
  end;
end;

{ Inform interactive users about the accepted unsigned-distribution risk.
  This informational page does not alter prerequisite checks,
  installation decisions or unattended installation behavior. }
procedure InitializeWizard();
begin
  if WizardSilent then Exit;

  CreateOutputMsgPage(
    wpWelcome,
    CustomMessage('SecurityNoticeTitle'),
    CustomMessage('SecurityNoticeDescription'),
    CustomMessage('SecurityNoticeText'));
end;

var
  StartupWasPresent, StartupWasManaged: Boolean;
  PreviousStartup: String;

procedure CurStepChanged(CurStep: TSetupStep);
var
  OldExe, OldDebug, CurrentStartup, PreviousPath, DesiredStartup: String;
  CanChangeStartup: Boolean;
begin
  OldExe := ExpandConstant('{app}\DatamanieWidget\DatamanieWidget.exe');
  OldDebug := ExpandConstant('{app}\DatamanieWidget\DatamanieWidgetDebug.exe');
  if CurStep = ssInstall then
  begin
    { Capture the old installation path before Setup changes uninstall metadata. }
    StartupWasPresent := RegValueExists(HKCU, WidgetRunKey, WidgetRunName);
    StartupWasManaged := False;
    if StartupWasPresent and RegKeyExists(HKCU, WidgetUninstallKey) then
      if RegQueryStringValue(HKCU, WidgetRunKey, WidgetRunName, PreviousStartup) then
        if RegQueryStringValue(HKCU, WidgetUninstallKey, 'Inno Setup: App Path', PreviousPath) then
          if PreviousPath <> '' then
            StartupWasManaged := IsManagedStartup(PreviousPath, PreviousStartup);
  end;
  if CurStep = ssPostInstall then
  begin
    DesiredStartup := '"' + ExpandConstant('{app}\DatamanieWidget.exe') + '" --autostart';
    { Preserve absent or foreign registrations; migrate only unchanged managed entries. }
    if StartupWasPresent then
    begin
      CanChangeStartup := StartupWasManaged and
        RegQueryStringValue(HKCU, WidgetRunKey, WidgetRunName, CurrentStartup) and
        (CurrentStartup = PreviousStartup);
      if not CanChangeStartup then
        Log('Unrecognized or changed autostart entry preserved.')
      else if PreviousStartup <> DesiredStartup then
        if not RegWriteStringValue(HKCU, WidgetRunKey, WidgetRunName, DesiredStartup) then
          RaiseException('Could not migrate widget autostart.');
    end;
    { Remove only the known legacy distribution, after the new files exist. }
    if FileExists(OldExe) and FileExists(OldDebug) and DirExists(ExpandConstant('{app}\DatamanieWidget\_internal')) then
      if not DelTree(ExpandConstant('{app}\DatamanieWidget'), True, True, True) then
        Log('Legacy distribution could not be fully removed.');
    if not RegWriteStringValue(HKCU, 'Software\DatamanieWidget', 'InstallId', NewInstallId()) then
      RaiseException('Could not record installation ID.');
  end;
end;

procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
begin
  { Leave cancellation during installation to Inno Setup. }
  if CurPageID < wpInstalling then
  begin
    Cancel := LocalizedConfirm(CustomMessage('ExitTitle'), CustomMessage('ExitQuestion')) = mrYes;
    Confirm := False;
  end;
end;

// Require successful account cleanup before allowing uninstall.
function InitializeUninstall(): Boolean;
var
  Params: String;
  ExitCode, Choice: Integer;
begin
  Result := False;
  Params := '--uninstall-cleanup';
  if not UninstallSilent then
  begin
    Choice := LocalizedConfirm(CustomMessage('KeepTitle'), CustomMessage('Keep'));
    if Choice = mrYes then
      Params := Params + ' --keep-preferences'
    else if Choice <> mrNo then
      Exit;
  end;
  if Exec(ExpandConstant('{app}\DatamanieWidget.exe'), Params, '', SW_HIDE, ewWaitUntilTerminated, ExitCode) then
    Result := ExitCode = 0;
  if not Result then
    MsgBox(CustomMessage('CleanupFailed'), mbError, MB_OK);
end;

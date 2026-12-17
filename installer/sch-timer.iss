; School Timer — Inno Setup 6.5+. UI follows School Intercom.
#ifndef AppVersion
 #error "AppVersion is required (run tools/build_release.ps1)"
#endif
#ifndef SourceDir
 #error "SourceDir is required"
#endif
#if !FileExists(SourcePath + "Greek.isl")
 #error "Λείπει το installer/Greek.isl"
#endif
#define TimerAppId "3AAAB8B7-4C8F-4FCD-B4C7-36C6A46A0E92"

[Setup]
AppId={{{#TimerAppId}}
AppName=School Timer
AppVersion={#AppVersion}
AppVerName=School Timer {#AppVersion}
AppPublisher=O kirios Kliklikos
DefaultDirName={autopf}\School Timer
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
WizardStyle=modern
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
DisableStartupPrompt=yes
ShowLanguageDialog=no
AppMutex=SchoolTimer.3AAAB8B7-4C8F-4FCD-B4C7-36C6A46A0E92,Global\SchoolTimer.3AAAB8B7-4C8F-4FCD-B4C7-36C6A46A0E92
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
Compression=lzma2
SolidCompression=yes
OutputBaseFilename=SchTimer-Setup-{#AppVersion}
VersionInfoVersion={#AppVersion}.0
SetupIconFile={#SourceDir}\app.ico
WizardImageFile={#SourceDir}\timer-wizard.bmp
WizardSmallImageFile={#SourceDir}\timer-header.bmp
UninstallDisplayIcon={app}\SchTimer.exe
UninstallDisplayName=School Timer

[Languages]
Name: "el"; MessagesFile: "Greek.isl"

[Files]
Source: "{#SourceDir}\SchTimer.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{commonprograms}\School Timer"; Filename: "{app}\SchTimer.exe"; WorkingDir: "{app}"; AppUserModelID: "OKiriosKliklikos.SchoolTimer"
Name: "{commondesktop}\School Timer"; Filename: "{app}\SchTimer.exe"; WorkingDir: "{app}"; Check: DesktopSelected; AppUserModelID: "OKiriosKliklikos.SchoolTimer"
Name: "{commonstartup}\School Timer"; Filename: "{app}\SchTimer.exe"; WorkingDir: "{app}"; Check: AutoSelected; AppUserModelID: "OKiriosKliklikos.SchoolTimer"

[InstallDelete]
Type: files; Name: "{commondesktop}\School Timer.lnk"; Check: DesktopNotSelected
Type: files; Name: "{commonstartup}\School Timer.lnk"; Check: AutoNotSelected

[Run]
Filename: "{app}\SchTimer.exe"; Description: "Άνοιγμα του School Timer"; Flags: nowait postinstall unchecked skipifsilent runasoriginaluser

[Code]
const
 AppKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{{#TimerAppId}}_is1';
var
 ActionPage, OptionsPage, RemovePage: TWizardPage;
 UpdateRadio, RemoveRadio: TNewRadioButton;
 DesktopBox, AutoBox: TNewCheckBox;
 Existing, Removing, Removed: Boolean;
 InstalledVersion, Uninstaller: String;

#include "wizard-style.isi"
#include "version-check.isi"

function DesktopSelected: Boolean;
begin Result := DesktopBox.Checked; end;
function AutoSelected: Boolean;
begin Result := AutoBox.Checked; end;
function DesktopNotSelected: Boolean;
begin Result := not DesktopSelected; end;
function AutoNotSelected: Boolean;
begin Result := not AutoSelected; end;

procedure InitializeWizard;
var N: TNewStaticText; Y: Integer;
begin
 InitializeInstallerStyle;
 Existing := RegKeyExists(HKLM64, AppKey);
 InstalledVersion := '';
 Uninstaller := '';
 RegQueryStringValue(HKLM64, AppKey, 'DisplayVersion', InstalledVersion);
 RegQueryStringValue(HKLM64, AppKey, 'UninstallString', Uninstaller);
 Uninstaller := RemoveQuotes(Uninstaller);
 ActionPage := CreateCustomPage(wpWelcome, 'Βήμα 1: Εγκατάσταση',
  'Το School Timer θα εγκατασταθεί για όλους τους χρήστες.');
 if Existing then begin
  ActionPage.Description := 'Βρέθηκε εγκατεστημένο School Timer σε αυτόν τον υπολογιστή.';
  N := WizardText(ActionPage.Surface,0,0,ActionPage.SurfaceWidth,
   'Εγκατεστημένη έκδοση: ' + InstalledVersion,False);
  N.Font.Style := [fsBold]; N.AdjustHeight;
  UpdateRadio := TNewRadioButton.Create(WizardForm); UpdateRadio.Parent := ActionPage.Surface;
  UpdateRadio.SetBounds(0,WizardAfter(N,12),ActionPage.SurfaceWidth,ScaleY(17));
  if CompareVersion(InstalledVersion,'{#AppVersion}') = 0 then
   UpdateRadio.Caption := 'Επανεγκατάσταση {#AppVersion}'
  else UpdateRadio.Caption := 'Αναβάθμιση σε {#AppVersion}';
  UpdateRadio.Checked := True; UpdateRadio.Font.Style := [fsBold];
  N := WizardExplanation(UpdateRadio,'Οι προσωπικές ρυθμίσεις όλων των χρηστών διατηρούνται.');
  RemoveRadio := TNewRadioButton.Create(WizardForm); RemoveRadio.Parent := ActionPage.Surface;
  RemoveRadio.SetBounds(0,WizardAfter(N,12),ActionPage.SurfaceWidth,ScaleY(17));
  RemoveRadio.Caption := 'Απεγκατάσταση'; RemoveRadio.Font.Style := [fsBold];
  N := WizardExplanation(RemoveRadio,'Αφαιρείται το πρόγραμμα από τον υπολογιστή. Οι προσωπικές ρυθμίσεις διατηρούνται.');
  if (InstalledVersion = '') or (SetupVersionError(InstalledVersion,'{#AppVersion}') <> '') then begin
   UpdateRadio.Enabled := False; RemoveRadio.Checked := True;
   N := WizardText(ActionPage.Surface,0,WizardAfter(N,12),ActionPage.SurfaceWidth,
    'Η εγκατεστημένη έκδοση είναι νεότερη ή δεν αναγνωρίζεται. Επιτρέπεται μόνο η απεγκατάσταση από αυτόν τον οδηγό.',True);
  end;
 end else begin
  Y := WizardInstallSummary(ActionPage.Surface,0,0,ActionPage.SurfaceWidth,
   'School Timer {#AppVersion}','',False);
  N := WizardText(ActionPage.Surface,0,Y + ScaleY(8),ActionPage.SurfaceWidth,
   'Το πρόγραμμα θα είναι διαθέσιμο σε όλους τους λογαριασμούς Windows. Κάθε χρήστης διατηρεί τις δικές του ρυθμίσεις.',False);
 end;

 OptionsPage := CreateCustomPage(ActionPage.ID,'Βήμα 2: Επιλογές',
  'Τι θα γίνει επιπλέον κατά την εγκατάσταση;');
 DesktopBox := TNewCheckBox.Create(WizardForm); DesktopBox.Parent := OptionsPage.Surface;
 DesktopBox.SetBounds(0,ScaleY(8),OptionsPage.SurfaceWidth,ScaleY(17));
 DesktopBox.Caption := 'Συντόμευση στην επιφάνεια εργασίας';
 DesktopBox.Font.Style := [fsBold]; DesktopBox.Checked := True;
 N := WizardExplanation(DesktopBox,'Η συντόμευση εμφανίζεται σε όλους τους χρήστες.');
 AutoBox := TNewCheckBox.Create(WizardForm); AutoBox.Parent := OptionsPage.Surface;
 AutoBox.SetBounds(0,WizardAfter(N,12),OptionsPage.SurfaceWidth,ScaleY(17));
 AutoBox.Caption := 'Αυτόματη εκκίνηση με τα Windows'; AutoBox.Font.Style := [fsBold];
 AutoBox.Checked := True;
 N := WizardExplanation(AutoBox,'Το School Timer ξεκινά στην περιοχή ειδοποιήσεων (systray) κατά τη σύνδεση κάθε χρήστη, χωρίς παράθυρο.');
 if Existing then begin
  DesktopBox.Checked := FileExists(ExpandConstant('{commondesktop}\School Timer.lnk'));
  AutoBox.Checked := FileExists(ExpandConstant('{commonstartup}\School Timer.lnk'));
 end;
 N := WizardText(OptionsPage.Surface,0,0,OptionsPage.SurfaceWidth,
  'Φάκελος εγκατάστασης: ' + ExpandConstant('{autopf}\School Timer'),True);
 N.Top := OptionsPage.SurfaceHeight - N.Height - ScaleY(12);
 N.Anchors := [akLeft,akRight,akBottom];

 RemovePage := CreateCustomPage(OptionsPage.ID,'Βήμα 2: Απεγκατάσταση',
  'Αφαίρεση του School Timer από αυτόν τον υπολογιστή.');
 N := WizardText(RemovePage.Surface,0,0,RemovePage.SurfaceWidth,
  'Θα αφαιρεθούν το πρόγραμμα, οι κοινές συντομεύσεις και η αυτόματη εκκίνηση για όλους τους χρήστες.',False);
 N := WizardText(RemovePage.Surface,0,WizardAfter(N,12),RemovePage.SurfaceWidth,
  'Οι προσωπικές ρυθμίσεις όλων των χρηστών θα διατηρηθούν.',True);
 WizardForm.FinishedHeadingLabel.Caption := 'Η εγκατάσταση ολοκληρώθηκε';
 WizardForm.FinishedLabel.Caption := 'Το School Timer είναι διαθέσιμο από το μενού Έναρξη.';
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
 Result := ((PageID = OptionsPage.ID) and Removing) or
           ((PageID = RemovePage.ID) and not Removing);
end;

procedure LayoutActionButton(Width: Integer);
begin
 WizardForm.NextButton.Width := ScaleX(Width);
 WizardForm.NextButton.Left := WizardForm.CancelButton.Left - ScaleX(10) - WizardForm.NextButton.Width;
 WizardForm.BackButton.Left := WizardForm.NextButton.Left - ScaleX(10) - WizardForm.BackButton.Width;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
 UpdateInstallerNavigation;
 LayoutActionButton(100);
 if CurPageID = ActionPage.ID then
  WizardForm.NextButton.Caption := 'Επόμενο →';
 if CurPageID = OptionsPage.ID then begin
  if Existing then begin
   if CompareVersion(InstalledVersion,'{#AppVersion}') = 0 then
    WizardForm.NextButton.Caption := 'Επανεγκατάσταση'
   else WizardForm.NextButton.Caption := 'Αναβάθμιση';
  end else WizardForm.NextButton.Caption := 'Εγκατάσταση';
  LayoutActionButton(130);
 end;
 if CurPageID = RemovePage.ID then begin
  WizardForm.NextButton.Caption := 'Απεγκατάσταση'; LayoutActionButton(130);
 end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var ExitCode: Integer; Why: String;
begin
 Result := True;
 if CurPageID = ActionPage.ID then begin
  Removing := False;
  if Existing and not WizardSilent then Removing := RemoveRadio.Checked;
  if Existing and not Removing and not WizardSilent then begin
   Why := SetupVersionError(InstalledVersion,'{#AppVersion}');
   if InstalledVersion = '' then Why := 'Δεν αναγνωρίζεται η εγκατεστημένη έκδοση.';
   if Why <> '' then begin MsgBox(Why,mbError,MB_OK); Result := False; end;
  end;
 end;
 if CurPageID = RemovePage.ID then begin
  Result := False;
  if not FileExists(Uninstaller) then begin
   MsgBox('Δεν βρέθηκε το πρόγραμμα απεγκατάστασης.',mbError,MB_OK); exit;
  end;
  ExitCode := -1;
  if Exec(Uninstaller,'/SILENT /NORESTART','',SW_SHOW,ewWaitUntilTerminated,ExitCode) and
     (ExitCode = 0) and not RegKeyExists(HKLM64,AppKey) then begin
   Removed := True;
   MsgBox('Το School Timer απεγκαταστάθηκε. Οι προσωπικές ρυθμίσεις διατηρήθηκαν.',mbInformation,MB_OK);
   WizardForm.Close;
  end else MsgBox('Η απεγκατάσταση δεν ολοκληρώθηκε.',mbError,MB_OK);
 end;
end;

procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
begin
 if Removed then begin Cancel := True; Confirm := False; end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var Current: String;
begin
 Result := '';
 if RegKeyExists(HKLM64,AppKey) then begin
  if RegQueryStringValue(HKLM64,AppKey,'DisplayVersion',Current) and (Current <> '') then
   Result := SetupVersionError(Current,'{#AppVersion}')
  else Result := 'Δεν αναγνωρίζεται η εγκατεστημένη έκδοση.';
 end;
end;

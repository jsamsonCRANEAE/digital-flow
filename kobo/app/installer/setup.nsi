; Kobo Workshop for Windows. Installs for the person using the computer, so it asks for no administrator password.
;   makensis -DEXE=path\KoboWorkshop.exe -DLOADER=path\WebView2Loader.dll -DPLANS=path\plans -DOUT=path\setup.exe setup.nsi
Unicode true
ManifestDPIAware true
SetCompressor /SOLID lzma
RequestExecutionLevel user
!include MUI2.nsh
!include FileFunc.nsh
!include LogicLib.nsh
!include plans.nsh
!define NAME "Kobo Workshop"
!ifndef VERSION
  !define VERSION "1.0.0"
!endif
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\KoboWorkshop"
!define WV2 "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
Name "${NAME}"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\${NAME}"
InstallDirRegKey HKCU "${UNKEY}" "InstallLocation"
BrandingText " "
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${NAME}"
VIAddVersionKey "FileDescription" "${NAME} setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "${NAME}"
!define MUI_ICON "..\shell\icons\icon.ico"
!define MUI_UNICON "..\shell\icons\icon.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "side.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "side.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "head.bmp"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Welcome to the workshop"
!define MUI_WELCOMEPAGE_TEXT "This puts ${NAME} on your computer. You will build a steel-string guitar by hand, from a bolt of spruce to the last tuning, with a game controller or a mouse.$\r$\n$\r$\nIt needs no administrator password and works without the internet.$\r$\n$\r$\nPress Next to begin."
!define MUI_FINISHPAGE_TITLE "The workshop is ready"
!define MUI_FINISHPAGE_TEXT "Pair your controller in Windows first if you have one: Settings, Bluetooth and devices, Add device. The workshop has a button for that too.$\r$\n$\r$\nYour guitars are kept in Documents, in the folder Kobo Guitars."
!define MUI_FINISHPAGE_RUN "$INSTDIR\KoboWorkshop.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Open the workshop"
!define MUI_FINISHPAGE_SHOWREADME ""
!define MUI_FINISHPAGE_SHOWREADME_TEXT "Put a shortcut on the desktop"
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION Desktop
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function Desktop
  CreateShortcut "$DESKTOP\${NAME}.lnk" "$INSTDIR\KoboWorkshop.exe"
FunctionEnd

; The workshop cannot be replaced while it is open
!macro CLOSED un
Function ${un}Closed
  again:
  ${If} ${FileExists} "$INSTDIR\KoboWorkshop.exe"
    ClearErrors
    FileOpen $0 "$INSTDIR\KoboWorkshop.exe" a
    ${If} ${Errors}
      MessageBox MB_RETRYCANCEL|MB_ICONINFORMATION "${NAME} is still open. Leave it first, then press Retry." /SD IDCANCEL IDRETRY again
      Abort
    ${EndIf}
    FileClose $0
  ${EndIf}
FunctionEnd
!macroend
!insertmacro CLOSED ""
!insertmacro CLOSED "un."

Section
  Call Closed
  SetOutPath "$INSTDIR"
  File "/oname=KoboWorkshop.exe" "${EXE}"
  File "/oname=WebView2Loader.dll" "${LOADER}"
  !insertmacro PLANS_AWAY
  SetOutPath "$INSTDIR\Plans"
  File /r "${PLANS}/*"
  SetOutPath "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\${NAME}.lnk" "$INSTDIR\KoboWorkshop.exe"
  WriteRegStr HKCU "Software\Classes\.guitar" "" "KoboWorkshop.guitar"
  WriteRegStr HKCU "Software\Classes\KoboWorkshop.guitar" "" "Guitar from Kobo Workshop"
  WriteRegStr HKCU "Software\Classes\KoboWorkshop.guitar\DefaultIcon" "" "$INSTDIR\KoboWorkshop.exe,0"
  WriteRegStr HKCU "Software\Classes\KoboWorkshop.guitar\shell\open\command" "" '"$INSTDIR\KoboWorkshop.exe" "%1"'
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "${NAME}"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\KoboWorkshop.exe"
  WriteRegStr HKCU "${UNKEY}" "Publisher" "${NAME}"
  WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNKEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKCU "${UNKEY}" "EstimatedSize" "$0"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
  ; The workshop is drawn by WebView2, which Windows 11 has. If it is missing, fetch it from Microsoft.
  ReadRegStr $0 HKLM "SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\${WV2}" "pv"
  ${If} $0 == ""
  ${OrIf} $0 == "0.0.0.0"
    ReadRegStr $0 HKCU "Software\Microsoft\EdgeUpdate\Clients\${WV2}" "pv"
  ${EndIf}
  ${If} $0 == ""
  ${OrIf} $0 == "0.0.0.0"
    DetailPrint "Fetching WebView2 from Microsoft. This happens once and needs the internet."
    nsExec::ExecToLog `powershell -NoProfile -Command "$$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; Invoke-WebRequest 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -OutFile '$PLUGINSDIR\webview2.exe'; if ((Get-AuthenticodeSignature '$PLUGINSDIR\webview2.exe').SignerCertificate.Subject -notmatch 'O=Microsoft Corporation') { exit 7 }"`
    Pop $0
    ${If} $0 == 0
      ExecWait '"$PLUGINSDIR\webview2.exe" /silent /install' $0
    ${EndIf}
    ${If} $0 != 0
      MessageBox MB_OK|MB_ICONINFORMATION "One part from Microsoft, called WebView2, could not be fetched. Connect to the internet and run this setup again, or get it from microsoft.com/edge/webview2." /SD IDOK
    ${EndIf}
  ${EndIf}
SectionEnd

Function .onInit
  InitPluginsDir
FunctionEnd

; Takes away the program and never the guitars
Section "Uninstall"
  Call un.Closed
  Delete "$INSTDIR\KoboWorkshop.exe"
  Delete "$INSTDIR\WebView2Loader.dll"
  Delete "$INSTDIR\Uninstall.exe"
  !insertmacro PLANS_AWAY
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\${NAME}.lnk"
  Delete "$DESKTOP\${NAME}.lnk"
  RMDir /r "$LOCALAPPDATA\luthier.kobo.workshop"
  ReadRegStr $0 HKCU "Software\Classes\.guitar" ""
  ${If} $0 == "KoboWorkshop.guitar"
    DeleteRegKey HKCU "Software\Classes\.guitar"
  ${EndIf}
  DeleteRegKey HKCU "Software\Classes\KoboWorkshop.guitar"
  DeleteRegKey HKCU "${UNKEY}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd

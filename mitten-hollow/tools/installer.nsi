; The installer. tools/release.sh calls this with everything it needs; it is not meant to be run by hand.
; For one person, without an administrator. 64 bit like the game, and so that it can be tried out in a 64-bit Wine.
Target amd64-unicode
SetCompressor /SOLID lzma
RequestExecutionLevel user
ManifestDPIAware true
!include MUI2.nsh
!include LogicLib.nsh
!include FileFunc.nsh
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\Mitten Hollow"
!define SAVES "$APPDATA\Godot\app_userdata\Mitten Hollow"

Name "Mitten Hollow"
OutFile "${TO}"
InstallDir "$LOCALAPPDATA\Programs\Mitten Hollow"
InstallDirRegKey HKCU "${KEY}" "InstallLocation"
BrandingText "Mitten Hollow ${VERSION}"
VIProductVersion "${FOUR}"
VIFileVersion "${FOUR}"
VIAddVersionKey "ProductName" "Mitten Hollow"
VIAddVersionKey "ProductVersion" "${FOUR}"
VIAddVersionKey "FileVersion" "${FOUR}"
VIAddVersionKey "FileDescription" "Mitten Hollow, installer"
VIAddVersionKey "LegalCopyright" "${COPYRIGHT}"
!if "${PUBLISHER}" != ""
	VIAddVersionKey "CompanyName" "${PUBLISHER}"
!endif

!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
; knitted by tools/make_setup.py
!define MUI_WELCOMEFINISHPAGE_BITMAP "${__FILEDIR__}/setup/side.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "${__FILEDIR__}/setup/head.bmp"
!define MUI_WELCOMEPAGE_TITLE "Mitten Hollow ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "A snow day with nowhere to be.$\r$\n$\r$\nThis puts the game on your PC, just for you. If you have an earlier version, your hollow carries on where it was."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "Ready"
!define MUI_FINISHPAGE_TEXT "Mitten Hollow is in your Start menu."
!define MUI_FINISHPAGE_RUN "$INSTDIR\MittenHollow.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Go outside now"
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "This takes the game off your PC. Your saves stay, in case you come back. They are in ${SAVES}"
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; Windows does not let anybody replace a program that is running.
!macro CLOSED un
Function ${un}Closed
	again:
	IfFileExists "$INSTDIR\MittenHollow.exe" 0 fine
	ClearErrors
	FileOpen $0 "$INSTDIR\MittenHollow.exe" a
	IfErrors 0 shut
	MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Mitten Hollow is still open. Please close it, then choose Retry." /SD IDCANCEL IDRETRY again
	SetErrorLevel 2
	Abort
	shut: FileClose $0
	fine:
FunctionEnd
!macroend
!insertmacro CLOSED ""
!insertmacro CLOSED "un."

Section
	Call Closed
	SetOutPath $INSTDIR
	File "${FROM}\MittenHollow.exe"
	File "${FROM}\README.txt"
	File "${FROM}\LICENSES.txt"
	WriteUninstaller "$INSTDIR\Uninstall.exe"
	CreateShortcut "$SMPROGRAMS\Mitten Hollow.lnk" "$INSTDIR\MittenHollow.exe"
	WriteRegStr HKCU "${KEY}" "DisplayName" "Mitten Hollow"
	WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
	WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\MittenHollow.exe"
	WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
	WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
	WriteRegStr HKCU "${KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
	!if "${PUBLISHER}" != ""
		WriteRegStr HKCU "${KEY}" "Publisher" "${PUBLISHER}"
	!endif
	WriteRegDWORD HKCU "${KEY}" "NoModify" 1
	WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
	${GetSize} "$INSTDIR" "/M=MittenHollow.exe /S=0K /G=0" $0 $1 $2
	WriteRegDWORD HKCU "${KEY}" "EstimatedSize" $0
SectionEnd

Section Uninstall
	Call un.Closed
	; Only what we brought, by name. Nothing else in the folder, and never the saves.
	Delete "$INSTDIR\MittenHollow.exe"
	Delete "$INSTDIR\README.txt"
	Delete "$INSTDIR\LICENSES.txt"
	Delete "$INSTDIR\Uninstall.exe"
	RMDir "$INSTDIR"
	Delete "$SMPROGRAMS\Mitten Hollow.lnk"
	DeleteRegKey HKCU "${KEY}"
SectionEnd

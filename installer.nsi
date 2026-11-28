Unicode true
!include "MUI2.nsh"
!include "x64.nsh"

Name "Stream to Sonos"
OutFile "${OUTPUT}\Stream-to-Sonos-Setup-${VERSION}-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\Stream to Sonos"
InstallDirRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "Stream to Sonos"
VIAddVersionKey "FileDescription" "Stream to Sonos Installer"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "OriginalFilename" "Stream-to-Sonos-Setup-${VERSION}-x64.exe"

!define MUI_ICON "Stream to Sonos.ico"
!define MUI_UNICON "Stream to Sonos.ico"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\Stream to Sonos.exe"
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

!macro CheckClosed
    System::Call 'kernel32::OpenMutexW(i 0x00100000, i 0, w "Local\StreamToSonosTray") p .r0'
    StrCmp $0 0 +4
    System::Call 'kernel32::CloseHandle(p r0)'
    MessageBox MB_OK|MB_ICONEXCLAMATION "Exit Stream to Sonos from the tray first."
    Abort
!macroend

Function .onInit
    ${IfNot} ${RunningX64}
        MessageBox MB_OK|MB_ICONSTOP "Stream to Sonos requires 64-bit Windows."
        Abort
    ${EndIf}
    SetRegView 64
    !insertmacro CheckClosed
FunctionEnd

Function un.onInit
    SetRegView 64
    !insertmacro CheckClosed
FunctionEnd

Section "Install"
    SetShellVarContext current
    SetOutPath "$INSTDIR"
    File "${ARTIFACTS}\Stream to Sonos.exe"
    File "Setup.txt"
    File /r "${ARTIFACTS}\Notices"
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    CreateShortcut "$SMPROGRAMS\Stream to Sonos.lnk" "$INSTDIR\Stream to Sonos.exe"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos" "DisplayName" "Stream to Sonos"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos" "DisplayVersion" "${VERSION}"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos" "DisplayIcon" "$INSTDIR\Stream to Sonos.exe"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos" "URLInfoAbout" "https://github.com/pmatra/Stream-to-Sonos"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos" "UninstallString" '$"$INSTDIR\Uninstall.exe$"'
    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos" "NoModify" 1
    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos" "NoRepair" 1
SectionEnd

Section "Uninstall"
    SetShellVarContext current
    Delete "$SMPROGRAMS\Stream to Sonos.lnk"
    Delete "$INSTDIR\Stream to Sonos.exe"
    Delete "$INSTDIR\Setup.txt"
    Delete "$INSTDIR\Notices\*.*"
    RMDir "$INSTDIR\Notices"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamToSonos"
SectionEnd

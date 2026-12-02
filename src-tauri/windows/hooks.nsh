!macro NSIS_HOOK_POSTINSTALL
  FileOpen $0 "$INSTDIR\.aurum-installed" w
  FileWrite $0 "Aurum NSIS installation"
  FileClose $0
!macroend
!macro NSIS_HOOK_PREUNINSTALL
  Delete "$INSTDIR\.aurum-installed"
!macroend

$script=Join-Path $PSScriptRoot 'install-autostart.ps1'
Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$script+'"')) -Verb RunAs -WindowStyle Hidden

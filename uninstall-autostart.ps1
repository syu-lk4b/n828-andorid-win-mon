$ErrorActionPreference='Stop'
Unregister-ScheduledTask -TaskName 'AMOI-PC-Panel' -Confirm:$false
'Disabled: AMOI-PC-Panel' | Set-Content (Join-Path $PSScriptRoot 'autostart-install-result.txt') -Encoding utf8

$ErrorActionPreference='Stop'
try{
 $identity=[Security.Principal.WindowsIdentity]::GetCurrent().Name
 $action=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "'+(Join-Path $PSScriptRoot 'autostart.ps1')+'"') -WorkingDirectory $PSScriptRoot
 $trigger=New-ScheduledTaskTrigger -AtLogOn -User $identity
 $trigger.Delay='PT20S'
 $principal=New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Highest
 $settings=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -MultipleInstances IgnoreNew
 Register-ScheduledTask -TaskName 'AMOI-PC-Panel' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Start the local phone performance and RGB panel after Windows sign-in; wait for the authorized USB phone.' -Force | Out-Null
 'Enabled: AMOI-PC-Panel. Starts 20 seconds after sign-in; waits up to 10 minutes for the phone.' | Set-Content (Join-Path $PSScriptRoot 'autostart-install-result.txt') -Encoding utf8
}catch{$_ | Out-File (Join-Path $PSScriptRoot 'autostart-install-result.txt') -Encoding utf8;throw}

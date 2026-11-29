param([switch]$Install,[switch]$Remove)
. (Join-Path $PSScriptRoot 'common.ps1')
if(!(Test-PanelAdmin)){
 $mode=if($Remove){'-Remove'}else{'-Install'}
 $proc=Start-Process powershell.exe -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$PSCommandPath+'"'),$mode)
 if($proc.ExitCode -ne 0){throw 'Task configuration failed.'};return
}
try{
 if($Remove){Unregister-ScheduledTask -TaskName 'AMOI-PC-Panel' -Confirm:$false -ErrorAction SilentlyContinue;'Disabled' | Set-Content (Join-Path $StateRoot 'autostart-result.txt');return}
 $cfg=Read-PanelConfig
 $identity=[Security.Principal.WindowsIdentity]::GetCurrent().Name
 $level=if($cfg.EnableRgb){'Highest'}else{'Limited'}
 $action=New-ScheduledTaskAction -Execute (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "'+(Join-Path $PSScriptRoot 'autostart.ps1')+'"') -WorkingDirectory $ProjectRoot
 $trigger=New-ScheduledTaskTrigger -AtLogOn -User $identity;$trigger.Delay='PT20S'
 $principal=New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel $level
 $settings=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -MultipleInstances IgnoreNew
 Register-ScheduledTask -TaskName 'AMOI-PC-Panel' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
 $task=Get-ScheduledTask -TaskName 'AMOI-PC-Panel'
 if(!$task.Actions.Arguments.Contains((Join-Path $PSScriptRoot 'autostart.ps1'))){throw 'Task path verification failed.'}
 ('Enabled; path verified; privilege='+$level) | Set-Content (Join-Path $StateRoot 'autostart-result.txt') -Encoding utf8
}catch{$_ | Out-File (Join-Path $StateRoot 'autostart-error.txt') -Encoding utf8;throw}

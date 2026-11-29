param([switch]$NoRestore)
. (Join-Path $PSScriptRoot 'common.ps1')
if(!(Test-PanelAdmin)){
 $argsList=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$PSCommandPath+'"'));if($NoRestore){$argsList+='-NoRestore'}
 $proc=Start-Process powershell.exe -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ArgumentList $argsList
 if($proc.ExitCode -ne 0){throw 'Stop failed'};return
}
Stop-ScheduledTask -TaskName 'AMOI-PC-Panel' -ErrorAction SilentlyContinue
foreach($proc in Get-CimInstance Win32_Process){
 if($proc.ProcessId -eq $PID -or !$proc.CommandLine){continue}
 if($proc.Name -notin @('python.exe','pythonw.exe','powershell.exe','pwsh.exe')){continue}
 $owned=$false
 foreach($file in @('server.py','rgb-worker.ps1','app\server.py','scripts\rgb-worker.ps1','autostart.ps1','scripts\autostart.ps1')){if($proc.CommandLine.Contains((Join-Path $ProjectRoot $file))){$owned=$true}}
 if($owned){Stop-Process -Id $proc.ProcessId -ErrorAction SilentlyContinue;Wait-Process -Id $proc.ProcessId -Timeout 5 -ErrorAction SilentlyContinue}
}
Get-NetFirewallRule -Name 'Codex-AMOI-Panel-8766' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
if(!$NoRestore){
 $cfg=Read-PanelConfig;$igc=Join-Path $cfg.IgcPath 'iGCBootstrapper\iGCBootstrapper.exe'
 if(Test-Path -LiteralPath $igc){Start-Process -FilePath $igc -WindowStyle Hidden}
}

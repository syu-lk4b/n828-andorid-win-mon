$ErrorActionPreference='Stop'
$server=Join-Path $PSScriptRoot 'server.py'
$worker=Join-Path $PSScriptRoot 'rgb-worker.ps1'
$processes=Get-CimInstance Win32_Process
foreach($p in $processes){
 if($p.ProcessId -eq $PID){continue}
 if(($p.Name -in @('python.exe','pythonw.exe') -and $p.CommandLine.Contains($server)) -or ($p.Name -in @('powershell.exe','pwsh.exe') -and $p.CommandLine.Contains($worker))){Stop-Process -Id $p.ProcessId -ErrorAction SilentlyContinue}
}
Get-NetFirewallRule -Name 'Codex-AMOI-Panel-8766' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
Start-Process -FilePath 'C:\Program Files\iGC.Lite\iGCBootstrapper\iGCBootstrapper.exe' -WindowStyle Hidden

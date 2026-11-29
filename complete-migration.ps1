$ErrorActionPreference='Stop'
$sourceRoot='C:\Users\syu\Documents\Codex\2026-10-24\dang\outputs\phone-panel'
$sourceWork='C:\Users\syu\Documents\Codex\2026-10-24\dang\work'
$projectRoot=[IO.Path]::GetFullPath($PSScriptRoot).TrimEnd('\')
$result=Join-Path $projectRoot 'migration-result.txt'
try{
 if($projectRoot -ne 'C:\Users\syu\OneDrive\Desktop\andorid-win-mon'){throw 'Unexpected destination. Migration has not changed files.'}
 foreach($name in @('server.py','rgb-worker.ps1','index.html','run-lan.ps1','tools\platform-tools\adb.exe')){
  $dest=Join-Path $projectRoot $name
  if(!(Test-Path -LiteralPath $dest -PathType Leaf)){throw ('Missing destination file: '+$name)}
  if(Test-Path -LiteralPath $sourceRoot){
   $oldFile=Join-Path $sourceRoot $name
   if((Get-FileHash -LiteralPath $oldFile).Hash -ne (Get-FileHash -LiteralPath $dest).Hash){throw ('Source changed since copy: '+$name)}
  }
 }
 # Stop only this project's service/worker/startup processes before relocating their files.
 $roots=@($sourceRoot,$projectRoot)
 foreach($proc in Get-CimInstance Win32_Process){
  if($proc.ProcessId -eq $PID -or !$proc.CommandLine){continue}
  $owned=$false
  foreach($root in $roots){
   foreach($name in @('server.py','rgb-worker.ps1','autostart.ps1')){
    if($proc.CommandLine.Contains((Join-Path $root $name))){$owned=$true}
   }
  }
  if($owned -and $proc.Name -in @('python.exe','pythonw.exe','powershell.exe','pwsh.exe')){
   Stop-Process -Id $proc.ProcessId -ErrorAction SilentlyContinue
  }
 }
 Start-Sleep -Seconds 2
 # ADB may keep its old working directory open; restart it from the relocated bundle.
 $adb=Join-Path $projectRoot 'tools\platform-tools\adb.exe'
 $previousPreference=$ErrorActionPreference
 try{$ErrorActionPreference='Continue'; & $adb kill-server 2>$null | Out-Null}finally{$ErrorActionPreference=$previousPreference}
 $backup=Join-Path $projectRoot 'archive\previous-location'
 New-Item -ItemType Directory -Path $backup -Force | Out-Null
 foreach($item in @(@{Source=$sourceRoot;Name='phone-panel'},@{Source=$sourceWork;Name='work'})){
  $resolved=[IO.Path]::GetFullPath($item.Source)
  if($resolved -notin @($sourceRoot,$sourceWork)){throw 'Unexpected source path.'}
  $destination=[IO.Path]::GetFullPath((Join-Path $backup $item.Name))
  if(!$destination.StartsWith($projectRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Backup target is outside the project.'}
  if(Test-Path -LiteralPath $resolved){
   if(Test-Path -LiteralPath $destination){throw ('Backup exists; no files overwritten: '+$destination)}
   Move-Item -LiteralPath $resolved -Destination $destination
  }
 }
 & (Join-Path $projectRoot 'install-autostart.ps1')
 $task=Get-ScheduledTask -TaskName 'AMOI-PC-Panel'
 if(!$task.Actions.Arguments.Contains((Join-Path $projectRoot 'autostart.ps1'))){throw 'Scheduled task did not receive the new project path.'}
 Start-ScheduledTask -TaskName 'AMOI-PC-Panel'
 @('Migration completed.','Project: '+$projectRoot,'Original files: '+$backup,'Startup task: AMOI-PC-Panel','Task path verified; startup task launched and will wait for the authorized phone.','Completed: '+(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) | Set-Content $result -Encoding utf8
}catch{
 ('Migration incomplete: '+$_.Exception.Message) | Set-Content $result -Encoding utf8
 $_ | Out-File (Join-Path $projectRoot 'migration-error.txt') -Encoding utf8
 throw
}

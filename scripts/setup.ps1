param([string]$PythonPath,[string]$AdbPath,[string]$IgcPath,[int]$Port=8766,[switch]$EnableRgb,[switch]$DisableRgb,[switch]$Autostart,[switch]$Start,[switch]$Upgrade)
. (Join-Path $PSScriptRoot 'common.ps1')
try{
 if($EnableRgb -and $DisableRgb){throw 'Use only one RGB switch.'}
 if($Upgrade -and !(Test-PanelAdmin)){
  $argsList=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$PSCommandPath+'"'),'-Upgrade')
  foreach($key in @('EnableRgb','DisableRgb','Autostart','Start')){if($PSBoundParameters[$key]){$argsList+=('-'+$key)}}
  foreach($key in @('PythonPath','AdbPath','IgcPath')){if($PSBoundParameters[$key]){$argsList+=@('-'+$key,('"'+$PSBoundParameters[$key]+'"'))}}
  $argsList+=@('-Port',[string]$Port)
  $proc=Start-Process powershell.exe -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ArgumentList $argsList
  if($proc.ExitCode -ne 0){throw 'Elevated setup failed. See .local/state/setup-error.txt.'};return
 }
 $existing=$null
 if(Test-Path -LiteralPath $ConfigFile){$existing=Get-Content -LiteralPath $ConfigFile -Raw | ConvertFrom-Json}
 if(!$PythonPath -and $existing){$PythonPath=$existing.PythonPath}
 if(!$PythonPath){
  $candidates=@()
  $py=Get-Command py.exe -ErrorAction SilentlyContinue
  if($py){$previousPreference=$ErrorActionPreference;try{$ErrorActionPreference='Continue';$detected=& $py.Source -3 -c 'import sys; print(sys.executable)' 2>$null;if($LASTEXITCODE -eq 0){$candidates+=$detected}}finally{$ErrorActionPreference=$previousPreference}}
  $python=Get-Command python.exe -ErrorAction SilentlyContinue
  if($python -and $python.Source -notmatch 'WindowsApps'){$candidates+=$python.Source}
  $candidates+=@(Get-ChildItem -Path "$env:LOCALAPPDATA\Programs\Python\Python*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object {$_.FullName})
  foreach($candidate in $candidates){if($candidate -and (Test-Path -LiteralPath $candidate)){$PythonPath=$candidate;break}}
 }
 if(!$PythonPath -or !(Test-Path -LiteralPath $PythonPath)){throw 'Install Python 3.10+ from python.org, or pass -PythonPath, then rerun Setup.cmd.'}
 & $PythonPath -I -c 'import sys; assert sys.version_info >= (3,10)'
 if($LASTEXITCODE -ne 0){throw 'Python 3.10+ required.'}
 if(!$AdbPath -and $existing){$AdbPath=$existing.AdbPath}
 if(!$AdbPath){
  foreach($candidate in @((Join-Path $ProjectRoot 'tools\platform-tools\adb.exe'),"$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe",("$env:ANDROID_HOME\platform-tools\adb.exe"))){if(Test-Path -LiteralPath $candidate -PathType Leaf){$AdbPath=$candidate;break}}
  if(!$AdbPath){$adb=Get-Command adb.exe -ErrorAction SilentlyContinue;if($adb){$AdbPath=$adb.Source}}
 }
 if(!$AdbPath -or !(Test-Path -LiteralPath $AdbPath)){throw 'Download Windows Platform-Tools from https://developer.android.com/tools/releases/platform-tools after reviewing Google terms. Extract under tools/, or pass -AdbPath, then rerun Setup.cmd.'}
 if(!$IgcPath -and $existing){$IgcPath=$existing.IgcPath}
 if(!$IgcPath){$IgcPath=Join-Path $env:ProgramFiles 'iGC.Lite'}
 $rgb=[bool]$EnableRgb
 if($existing -and !$PSBoundParameters.ContainsKey('EnableRgb')){$rgb=[bool]$existing.EnableRgb}
 if($DisableRgb){$rgb=$false}
 if($rgb -and !(Test-Path -LiteralPath (Join-Path $IgcPath 'iGameAPI.Contracts.dll'))){throw 'RGB requires compatible iGC.Lite. Pass -IgcPath or -DisableRgb.'}
 if($Port -lt 1024 -or $Port -gt 65535){throw 'Port must be 1024..65535.'}
 [ordered]@{PythonPath=[IO.Path]::GetFullPath($PythonPath);AdbPath=[IO.Path]::GetFullPath($AdbPath);IgcPath=[IO.Path]::GetFullPath($IgcPath);Port=$Port;EnableRgb=$rgb} | ConvertTo-Json | Set-Content -LiteralPath $ConfigFile -Encoding utf8
 if($Upgrade){& (Join-Path $PSScriptRoot 'stop.ps1') -NoRestore;& (Join-Path $PSScriptRoot 'cleanup-legacy.ps1')}
 if($Autostart){& (Join-Path $PSScriptRoot 'task.ps1') -Install}
 'Setup completed. Private config: .local/config.json' | Set-Content (Join-Path $StateRoot 'setup-result.txt') -Encoding utf8
 Write-Host 'Setup complete. Run Start.cmd to open the dashboard.'
 if($Start){if($Autostart -and (Test-PanelAdmin)){Start-ScheduledTask -TaskName 'AMOI-PC-Panel'}else{& (Join-Path $PSScriptRoot 'launch.ps1')}}
}catch{$_ | Out-File (Join-Path $StateRoot 'setup-error.txt') -Encoding utf8;throw}

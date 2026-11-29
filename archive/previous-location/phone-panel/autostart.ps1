$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$adb=Join-Path $PSScriptRoot 'tools\platform-tools\adb.exe'
$python='C:\Users\syu\AppData\Local\Programs\Python\Python312\python.exe'
$env:PYTHONIOENCODING='utf-8'
# Allow USB and Wi-Fi time to become available after sign-in.
for($attempt=0;$attempt -lt 40;$attempt++){
 try{
  $ErrorActionPreference='Continue'
  $devices=& $adb devices 2>$null
  $ErrorActionPreference='Stop'
  if(@($devices | Where-Object {$_ -match '\sdevice$'}).Count -eq 1){
   & (Join-Path $PSScriptRoot 'run-lan.ps1')
   Start-Sleep -Seconds 3
   $url=(Get-Content (Join-Path $PSScriptRoot 'current-url.txt') -Raw).Trim()
   $health=Invoke-RestMethod ($url.Replace('/?','/api/stats?')) -TimeoutSec 5
   if($health.memory){
    & $adb shell svc power stayon usb | Out-Null
    & $python -X utf8 (Join-Path $PSScriptRoot 'connect-phone.py') | Out-File (Join-Path $PSScriptRoot 'autostart.log') -Encoding utf8
    exit 0
   }
  }
 }catch{$_ | Out-File (Join-Path $PSScriptRoot 'autostart.log') -Encoding utf8}
 Start-Sleep -Seconds 15
}

$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
try {
 Set-Location $PSScriptRoot
 $log=Join-Path $PSScriptRoot 'startup.log'
 $urlFile=Join-Path $PSScriptRoot 'current-url.txt'
 if(Test-Path $urlFile){
  try{
   $saved=(Get-Content $urlFile -Raw).Trim()
   $health=Invoke-RestMethod ($saved.Replace('/?','/api/stats?')) -TimeoutSec 2
   if($health.memory){exit}
  }catch{}
 }
 '' | Set-Content (Join-Path $PSScriptRoot 'startup-error.txt') -Encoding utf8
 'Starting phone panel...' | Set-Content $log -Encoding utf8
 $adb=Join-Path $PSScriptRoot 'tools\platform-tools\adb.exe'
 # Windows PowerShell treats native stderr as ErrorRecord; ADB uses it for normal startup messages.
 $previousErrorPreference=$ErrorActionPreference
 try {
  $ErrorActionPreference='Continue'
  & $adb start-server 2>&1 | Out-File $log -Append -Encoding utf8
  $adbExit=$LASTEXITCODE
 } finally { $ErrorActionPreference=$previousErrorPreference }
 if($adbExit -ne 0){throw ('ADB server failed to start (exit '+$adbExit+'). See startup.log.')}
 Start-Sleep -Seconds 2
 $list=& $adb devices
 $devices=@($list | Where-Object {$_ -match '\sdevice$'})
 if($devices.Count -ne 1){throw 'Connect exactly one authorized phone, then retry.'}
 $serial=($devices[0] -split '\s+')[0]
 $wifi=(& $adb -s $serial shell ip -f inet addr show wlan0) -join "`n"
 if($wifi -notmatch 'inet\s+(\d+\.\d+\.\d+\.\d+)/'){throw 'Phone Wi-Fi is not connected.'}
 $phoneIP=$Matches[1]
 $udp=New-Object Net.Sockets.UdpClient
 $udp.Connect($phoneIP,9)
 $pcIP=$udp.Client.LocalEndPoint.Address.ToString();$udp.Close()
 if($pcIP -eq '0.0.0.0'){throw 'Unable to determine PC network address.'}
 $ruleName='Codex-AMOI-Panel-8766'
 $rule=Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue
 if(!$rule){New-NetFirewallRule -Name $ruleName -DisplayName 'AMOI phone panel (one phone only)' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8766 -LocalAddress $pcIP -RemoteAddress $phoneIP -Profile Any | Out-Null}
 else{$rule | Get-NetFirewallAddressFilter | Set-NetFirewallAddressFilter -LocalAddress $pcIP -RemoteAddress $phoneIP | Out-Null}
 "PC=$pcIP Phone=$phoneIP Port=8766" | Out-File $log -Append -Encoding utf8
 # iGC and this service must not write to the same LEDs simultaneously.
 $igc=Get-Process -Name 'iGC.Lite' -ErrorAction SilentlyContinue
 if($igc){$igc | ForEach-Object {[void]$_.CloseMainWindow()};Start-Sleep -Seconds 2;Get-Process -Name 'iGC.Lite' -ErrorAction SilentlyContinue | Stop-Process; 'Closed iGC.Lite to release LED devices.' | Out-File $log -Append -Encoding utf8}
 $env:PANEL_BIND=$pcIP;$env:PANEL_PORT='8766';$env:PYTHONIOENCODING='utf-8'
 $python='C:\Users\syu\AppData\Local\Programs\Python\Python312\python.exe'
 $pythonw=Join-Path (Split-Path $python) 'pythonw.exe'
 $server=Join-Path $PSScriptRoot 'server.py'
 $proc=Start-Process -FilePath $pythonw -ArgumentList @('-u',('"'+$server+'"')) -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'service.log') -RedirectStandardError (Join-Path $PSScriptRoot 'service-error.log') -PassThru
 $proc.Id | Set-Content (Join-Path $PSScriptRoot 'service.pid')
 ('Detached server PID: '+$proc.Id) | Out-File $log -Append -Encoding utf8
}catch{$_ | Out-File (Join-Path $PSScriptRoot 'startup-error.txt') -Encoding utf8}

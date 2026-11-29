param([switch]$FromTask)
. (Join-Path $PSScriptRoot 'common.ps1')
try{
 $cfg=Read-PanelConfig
 if($cfg.EnableRgb -and !(Test-PanelAdmin)){
  Start-Process powershell.exe -Verb RunAs -WindowStyle Hidden -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$PSCommandPath+'"'));return
 }
 if(Test-PanelHealth){& $cfg.PythonPath -I (Join-Path $PSScriptRoot 'connect-phone.py');return}
 Invoke-PanelAdb $cfg @('start-server') | Out-Null
 $devices=Invoke-PanelAdb $cfg @('devices')
 $phones=@($devices -split [Environment]::NewLine | Where-Object {$_ -match '\sdevice$'})
 if($phones.Count -ne 1){throw 'Connect exactly one phone and authorize USB debugging. Run Doctor.cmd.'}
 $serial=($phones[0] -split '\s+')[0]
 $wifi=Invoke-PanelAdb $cfg @('-s',$serial,'shell','ip','-f','inet','addr','show','wlan0')
 if($wifi -notmatch 'inet\s+(\d+\.\d+\.\d+\.\d+)/'){throw 'Phone Wi-Fi is not connected.'}
 $phoneIP=$Matches[1]
 $udp=New-Object Net.Sockets.UdpClient
 try{$udp.Connect($phoneIP,9);$pcIP=$udp.Client.LocalEndPoint.Address.ToString()}finally{$udp.Close()}
 $env:PANEL_PHONE_IP=$phoneIP;$env:PANEL_BIND=$pcIP;$env:PANEL_PORT=[string]$cfg.Port
 $env:PANEL_RGB=if($cfg.EnableRgb){'1'}else{'0'}
 $env:PANEL_ADB=$cfg.AdbPath;$env:PANEL_IGC=$cfg.IgcPath;$env:PYTHONIOENCODING='utf-8'
 & (Join-Path $PSScriptRoot 'firewall.ps1') -LocalIP $pcIP -PhoneIP $phoneIP -Port $cfg.Port
 if($cfg.EnableRgb){
  $igc=Get-Process -Name 'iGC.Lite' -ErrorAction SilentlyContinue
  if($igc){$igc | ForEach-Object {[void]$_.CloseMainWindow()};Start-Sleep -Seconds 2;Get-Process -Name 'iGC.Lite' -ErrorAction SilentlyContinue | Stop-Process}
 }
 $pythonw=Join-Path (Split-Path $cfg.PythonPath) 'pythonw.exe'
 if(!(Test-Path -LiteralPath $pythonw)){$pythonw=$cfg.PythonPath}
 $server=Join-Path $ProjectRoot 'app\server.py'
 $process=Start-Process -FilePath $pythonw -ArgumentList @('-I','-u',('"'+$server+'"')) -WorkingDirectory $ProjectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $StateRoot 'service.log') -RedirectStandardError (Join-Path $StateRoot 'service-error.log') -PassThru
 $process.Id | Set-Content (Join-Path $StateRoot 'service.pid')
 'Service launched.' | Set-Content (Join-Path $StateRoot 'startup.log') -Encoding utf8
}catch{$_ | Out-File (Join-Path $StateRoot 'startup-error.txt') -Encoding utf8;throw}

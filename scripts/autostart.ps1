. (Join-Path $PSScriptRoot 'common.ps1')
$cfg=Read-PanelConfig
for($attempt=0;$attempt -lt 40;$attempt++){
 try{
  if((Invoke-PanelAdb $cfg @('devices')) -match '\sdevice'){
   & (Join-Path $PSScriptRoot 'launch.ps1') -FromTask
   Start-Sleep -Seconds 4
   if(Test-PanelHealth){'Connected' | Set-Content (Join-Path $StateRoot 'autostart.log');exit 0}
  }
 }catch{ $_.Exception.Message | Set-Content (Join-Path $StateRoot 'autostart.log') }
 Start-Sleep -Seconds 15
}

param([Parameter(Mandatory=$true)][string]$LocalIP,[Parameter(Mandatory=$true)][string]$PhoneIP,[Parameter(Mandatory=$true)][int]$Port)
. (Join-Path $PSScriptRoot 'common.ps1')
foreach($ip in @($LocalIP,$PhoneIP)){
 $parsed=$null
 if(![Net.IPAddress]::TryParse($ip,[ref]$parsed) -or $parsed.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork){throw 'Expected IPv4 address.'}
}
if($Port -lt 1024 -or $Port -gt 65535){throw 'Invalid port'}
$name='Codex-AMOI-Panel-8766'
if(!(Test-PanelAdmin)){
 try{
  $rule=Get-NetFirewallRule -Name $name -ErrorAction Stop
  $address=$rule | Get-NetFirewallAddressFilter
  $portFilter=$rule | Get-NetFirewallPortFilter
  if($rule.Enabled -eq 'True' -and $rule.Action -eq 'Allow' -and $rule.Direction -eq 'Inbound' -and $address.LocalAddress -eq $LocalIP -and $address.RemoteAddress -eq $PhoneIP -and $portFilter.LocalPort -eq [string]$Port){return}
 }catch{}
 $proc=Start-Process powershell.exe -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$PSCommandPath+'"'),'-LocalIP',$LocalIP,'-PhoneIP',$PhoneIP,'-Port',[string]$Port)
 if($proc.ExitCode -ne 0){throw 'Firewall configuration was not completed.'};return
}
Get-NetFirewallRule -Name $name -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -Name $name -DisplayName 'Android Windows Monitor (one phone)' -Direction Inbound -Action Allow -Protocol TCP -LocalPort $Port -LocalAddress $LocalIP -RemoteAddress $PhoneIP -Profile Any | Out-Null

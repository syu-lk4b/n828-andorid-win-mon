$ErrorActionPreference='Stop'
$ProjectRoot=Split-Path $PSScriptRoot -Parent
$LocalRoot=Join-Path $ProjectRoot '.local'
$StateRoot=Join-Path $LocalRoot 'state'
New-Item -ItemType Directory -Path $StateRoot -Force | Out-Null
$ConfigFile=Join-Path $LocalRoot 'config.json'
function Read-PanelConfig {
 if(!(Test-Path -LiteralPath $ConfigFile)){throw 'Run Setup.cmd first.'}
 $cfg=Get-Content -LiteralPath $ConfigFile -Raw | ConvertFrom-Json
 foreach($key in @('PythonPath','AdbPath')){if(!$cfg.$key -or !(Test-Path -LiteralPath $cfg.$key -PathType Leaf)){throw ('Missing '+$key+'. Rerun Setup.cmd.')}}
 if([int]$cfg.Port -lt 1024 -or [int]$cfg.Port -gt 65535){throw 'Invalid port.'}
 return $cfg
}
function Test-PanelAdmin {return ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)}
function Invoke-PanelAdb {
 param($Cfg,[string[]]$AdbArguments)
 $oldPreference=$ErrorActionPreference
 try{$ErrorActionPreference='Continue';$output=& $Cfg.AdbPath @AdbArguments 2>$null;$code=$LASTEXITCODE}finally{$ErrorActionPreference=$oldPreference}
 if($code -ne 0){throw ('ADB failed (exit '+$code+'). Check USB debugging and run Doctor.cmd.')}
 return ($output -join [Environment]::NewLine)
}
function Get-PanelConnection {
 $file=Join-Path $StateRoot 'connection.json'
 if(!(Test-Path -LiteralPath $file)){return $null}
 return Get-Content -LiteralPath $file -Raw | ConvertFrom-Json
}
function Test-PanelHealth {
 try{
  $c=Get-PanelConnection
  if(!$c){return $false}
  $r=Invoke-RestMethod ('http://'+$c.host+':'+$c.port+'/api/stats') -Headers @{'X-Panel-Token'=$c.token} -TimeoutSec 3
  return [bool]$r.memory
 }catch{return $false}
}

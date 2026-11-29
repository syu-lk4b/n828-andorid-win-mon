$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$base=$env:PANEL_IGC
if(!$base -or !(Test-Path -LiteralPath (Join-Path $base 'iGameAPI.Contracts.dll'))){throw 'Configure a valid iGC installation path.'}
$env:PATH="$base\iGameAPI;$base;"+$env:PATH
Set-Location "$base\iGameAPI"
[Environment]::CurrentDirectory="$base\iGameAPI"
[void][Reflection.Assembly]::LoadFrom("$base\iGameAPI.Contracts.dll")
$script:devices=@();$script:counts=@{};$script:initialized=$false
function Initialize-Lights {
 [iGameAPI.Contracts.LED.iGameSpaceCalc]::Init()
 [iGameAPI.Contracts.LED.iGameEasyCalc]::Init()
 $script:devices=@();$script:counts=@{}
 foreach($kind in @('MBoard','GCard')){
  $d=[iGameAPI.Contracts.LED.iGameLEDDevices.LEDFactory]::CreateLEDDevice([Enum]::Parse([iGameAPI.Contracts.LED.iGameLEDDeviceType],$kind))
  $d.Init();$script:devices+=@{kind=$kind;device=$d;count=$d.GetDeviceCount()};$script:counts[$kind]=$d.GetDeviceCount()
 }
 $script:initialized=$true
}
while($null -ne ($line=[Console]::ReadLine())){
 try{
  $r=$line | ConvertFrom-Json
  if(!$script:initialized -or $r.action -eq 'rescan'){Initialize-Lights}
  $admin=([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  if($r.action -in @('status','rescan')){$result=@{ok=$true;devices=$script:counts;admin=$admin}}
  else{
   if($r.mode -notin @('Static','Breath','ColorCycle','Rainbow','Tune','Flicker','Lightning','StarryNight','NewStart','Pulse','Sleep')){throw 'Invalid mode'}
   if($r.target -notin @('MBoard','GCard','all')){throw 'Invalid target'}
   $selected=@($script:devices | Where-Object {($r.target -eq 'all' -or $_.kind -eq $r.target) -and $_.count -gt 0})
   if(!$selected.Count){throw '未检测到目标设备。请以管理员身份启动，并退出原 iGC 程序后重试。'}
   $p=[iGameAPI.Contracts.LED.iGameEasyCalc_LEDParameter]::new(0)
   $p.LEDType=[Enum]::Parse([iGameAPI.Contracts.LED.iGameEasyCalc_LEDType],$r.mode)
   $c=New-Object iGameAPI.Contracts.LED.RGB
   $c.R=[byte]$r.r;$c.G=[byte]$r.g;$c.B=[byte]$r.b
   $p.Color=$c;$p.Brightness=[single]($r.brightness/255.0);$p.Speed=[int]$r.speed
   $p.Sensitivity=30;$p.Direction=0;$p.LEDCount=100;$p.FPS=31
   foreach($d in $selected){[void]$d.device.Set_EasyCalc_Effects()}
   [void][iGameAPI.Contracts.LED.iGameEasyCalc]::Set_Effects($p)
   $result=@{ok=$true;devices=$script:counts;applied=@($selected | ForEach-Object {$_.kind});verified=$false}
  }
 }catch{$result=@{ok=$false;error=$_.Exception.Message}}
 [Console]::WriteLine('PANEL_JSON:'+($result | ConvertTo-Json -Compress -Depth 5));[Console]::Out.Flush()
}

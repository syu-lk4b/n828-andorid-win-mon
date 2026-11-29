param([string]$RequestFile)
$ErrorActionPreference='Stop'
try {
$r=Get-Content -LiteralPath $RequestFile -Raw | ConvertFrom-Json
$base='C:\Program Files\iGC.Lite'
$env:PATH="$base\iGameAPI;$base;"+$env:PATH
Set-Location "$base\iGameAPI"
[Environment]::CurrentDirectory="$base\iGameAPI"
[void][Reflection.Assembly]::LoadFrom("$base\iGameAPI.Contracts.dll")
$devices=@()
foreach($kind in @('MBoard','GCard')) {
$d=[iGameAPI.Contracts.LED.iGameLEDDevices.LEDFactory]::CreateLEDDevice([Enum]::Parse([iGameAPI.Contracts.LED.iGameLEDDeviceType],$kind))
$d.Init(); $devices+=@{kind=$kind;device=$d;count=$d.GetDeviceCount()}
}
$counts=@{}; foreach($d in $devices){$counts[$d.kind]=$d.count}
if($r.action -eq 'status'){$result=@{ok=$true;devices=$counts}}
else {
if($r.mode -notin @('Static','Breath','ColorCycle','Rainbow','Tune','Flicker','Lightning','StarryNight','NewStart','Pulse','Sleep')){throw 'Invalid mode'}
if($r.target -notin @('MBoard','GCard','all')){throw 'Invalid target'}
$selected=@($devices | Where-Object {($r.target -eq 'all' -or $_.kind -eq $r.target) -and $_.count -gt 0})
if(!$selected.Count){throw 'Device unavailable. Mainboard may require administrator privileges.'}
$p=[iGameAPI.Contracts.LED.iGameEasyCalc_LEDParameter]::new(0)
$p.LEDType=[Enum]::Parse([iGameAPI.Contracts.LED.iGameEasyCalc_LEDType],$r.mode)
$c=New-Object iGameAPI.Contracts.LED.RGB
$c.R=[byte]$r.r; $c.G=[byte]$r.g; $c.B=[byte]$r.b
$p.Color=$c; $p.Brightness=[single]($r.brightness/255.0); $p.Speed=[int]$r.speed
$p.Sensitivity=30; $p.Direction=0; $p.LEDCount=100; $p.FPS=31
foreach($d in $selected){if(!$d.device.Set_DeviceCalc($p)){throw ('Vendor API rejected '+$d.kind)}}
$result=@{ok=$true;devices=$counts;applied=@($selected | ForEach-Object {$_.kind})}
}
}catch{$result=@{ok=$false;error=$_.Exception.Message}}
[Console]::WriteLine('PANEL_JSON:'+($result | ConvertTo-Json -Compress -Depth 5))

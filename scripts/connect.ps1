. (Join-Path $PSScriptRoot 'common.ps1')
$cfg=Read-PanelConfig
& $cfg.PythonPath -I (Join-Path $PSScriptRoot 'connect-phone.py')
if($LASTEXITCODE -ne 0){throw 'Reconnect failed'}

. (Join-Path $PSScriptRoot 'common.ps1')
$cfg=Read-PanelConfig
& $cfg.PythonPath -I (Join-Path $PSScriptRoot 'export-source.py')
if($LASTEXITCODE -ne 0){throw 'Source export failed'}

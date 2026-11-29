. (Join-Path $PSScriptRoot 'common.ps1')
$cfg=Read-PanelConfig
Write-Host ('Python available: '+(Test-Path -LiteralPath $cfg.PythonPath))
Write-Host ('ADB available: '+(Test-Path -LiteralPath $cfg.AdbPath))
Write-Host ('RGB enabled: '+$cfg.EnableRgb)
Write-Host ('Service healthy: '+(Test-PanelHealth))
Invoke-PanelAdb $cfg @('devices','-l')
Write-Host 'Local diagnostics contain device identifiers. Do not publish .local/.'

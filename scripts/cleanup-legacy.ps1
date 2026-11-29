. (Join-Path $PSScriptRoot 'common.ps1')
$destination=Join-Path $LocalRoot 'archive\legacy-root'
New-Item -ItemType Directory -Path $destination -Force | Out-Null
$known=@('server.py','index.html','rgb-worker.ps1','rgb.ps1','run-lan.ps1','autostart.ps1','connect-phone.py','elevate.ps1','elevate-stop.ps1','stop-panel.ps1','install-autostart.ps1','uninstall-autostart.ps1','enable-autostart.ps1','disable-autostart.ps1','complete-migration.ps1','elevate-migration.ps1','Start-Admin-LAN.cmd','Stop-Panel.cmd','Reconnect-Phone.cmd','Check-phone.cmd','Complete-Migration.cmd','current-url.txt','last-client.json','service.pid','service.log','service-error.log','startup.log','startup-error.txt','autostart.log','phone-diagnostics.txt','autostart-install-result.txt','migration-result.txt','migration-error.txt')
foreach($name in $known){
 $source=Join-Path $ProjectRoot $name
 if(Test-Path -LiteralPath $source){Copy-Item -LiteralPath $source -Destination (Join-Path $destination $name) -Force;Remove-Item -LiteralPath $source}
}
foreach($name in @('archive','__pycache__')){
 $source=Join-Path $ProjectRoot $name
 if(Test-Path -LiteralPath $source){
  $dest=Join-Path $LocalRoot ('archive\original-'+$name)
  $absoluteSource=[IO.Path]::GetFullPath($source)
  $absoluteDest=[IO.Path]::GetFullPath($dest)
  if(!$absoluteSource.StartsWith($ProjectRoot+'\',[StringComparison]::OrdinalIgnoreCase) -or !$absoluteDest.StartsWith($LocalRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Archive path outside project.'}
  if(!(Test-Path -LiteralPath $dest)){Move-Item -LiteralPath $absoluteSource -Destination $absoluteDest}
 }
}
'Legacy files archived under .local/archive/' | Set-Content (Join-Path $StateRoot 'upgrade-result.txt') -Encoding utf8

from pathlib import Path
p=Path('outputs/phone-panel/run-lan.ps1');s=p.read_text(encoding='utf-8-sig')
s=s.replace("$ErrorActionPreference='Stop'", "$ErrorActionPreference='Stop'\n[Console]::OutputEncoding=[Text.Encoding]::UTF8",1)
s=s.replace(" 'Starting phone panel...' | Set-Content $log", """ $urlFile=Join-Path $PSScriptRoot 'current-url.txt'
 if(Test-Path $urlFile){
  try{
   $saved=(Get-Content $urlFile -Raw).Trim()
   $health=Invoke-RestMethod ($saved.Replace('/?','/api/stats?')) -TimeoutSec 2
   if($health.memory){exit}
  }catch{}
 }
 'Starting phone panel...' | Set-Content $log -Encoding utf8""")
s=s.replace('Out-File $log -Append','Out-File $log -Append -Encoding utf8')
s=s.replace(" & $python -u (Join-Path $PSScriptRoot 'server.py') >> $log 2>&1", """ $pythonw=Join-Path (Split-Path $python) 'pythonw.exe'
 $server=Join-Path $PSScriptRoot 'server.py'
 $proc=Start-Process -FilePath $pythonw -ArgumentList @('-u',('"'+$server+'"')) -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'service.log') -RedirectStandardError (Join-Path $PSScriptRoot 'service-error.log') -PassThru
 $proc.Id | Set-Content (Join-Path $PSScriptRoot 'service.pid')
 ('Detached server PID: '+$proc.Id) | Out-File $log -Append -Encoding utf8""")
p.write_text(s,encoding='utf-8-sig')
p=Path('outputs/phone-panel/index.html');s=p.read_text(encoding='utf-8');s=s.replace('</style>','@media(max-width:620px){main{padding:10px}.title{margin-bottom:12px}.title h2{font-size:22px}.cards>.card{width:32.3%;margin:0 1% 12px 0;padding:10px}.cards .label{font-size:10px;letter-spacing:0}.cards .value{font-size:34px;letter-spacing:-1px}.cards .value em{font-size:12px}.cards small{font-size:9px;display:block;min-height:32px;line-height:1.5}.cards canvas{height:40px}.cards .bar{margin:8px 0}.details>.card{padding:12px}.details strong{font-size:20px}footer{font-size:10px}}</style>');p.write_text(s,encoding='utf-8')

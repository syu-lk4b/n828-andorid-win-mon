import pathlib,urllib.request,json
u=pathlib.Path('outputs/phone-panel/current-url.txt').read_text(encoding='utf-8').strip()
base,token=u.split('/?token=')
for p in ['/api/stats','/api/rgb']:
 try: print(p,urllib.request.urlopen(base+p+'?token='+token,timeout=25).read().decode())
 except Exception as e:print(type(e).__name__,str(e))

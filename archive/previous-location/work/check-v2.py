import pathlib,urllib.request,json,urllib.error
u=pathlib.Path('outputs/phone-panel/current-url.txt').read_text(encoding='utf-8');token=u.split('token=')[1]
for path in ('/api/stats','/api/rgb'):
 d=json.load(urllib.request.urlopen('http://127.0.0.1:8766'+path+'?token='+token)); print(path,d)

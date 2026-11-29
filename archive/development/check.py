import importlib.util,pathlib,urllib.request,json,time
p=pathlib.Path('outputs/phone-panel')
u=(p/'current-url.txt').read_text(); token=u.split('token=')[1]
time.sleep(2)
for path in ('/','/api/stats','/api/rgb'):
 r=urllib.request.urlopen('http://127.0.0.1:8765'+path+'?token='+token)
 print(path,r.status,r.read().decode()[:1000] if path!='/' else 'HTML OK')
try:urllib.request.urlopen('http://127.0.0.1:8765/api/stats')
except urllib.error.HTTPError as e:print('unauthenticated',e.code)

import pathlib,urllib.request,urllib.error,json
p=pathlib.Path('outputs/phone-panel'); token=(p/'current-url.txt').read_text().split('token=')[1]
r=urllib.request.Request('http://127.0.0.1:8765/api/rgb',data=json.dumps({'mode':'invalid'}).encode(),headers={'X-Panel-Token':token,'Content-Type':'application/json'})
try:urllib.request.urlopen(r)
except urllib.error.HTTPError as e:print('Invalid RGB request correctly rejected:',e.code)

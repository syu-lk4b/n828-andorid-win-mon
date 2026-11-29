import pathlib,urllib.request,json
u=pathlib.Path('outputs/phone-panel/current-url.txt').read_text(encoding='utf-8').strip();base,token=u.split('/?token=')
r=urllib.request.Request(base+'/api/rgb',data=json.dumps({'mode':'Static','target':'MBoard','r':0,'g':180,'b':255,'brightness':180,'speed':2}).encode(),headers={'Content-Type':'application/json','X-Panel-Token':token})
print(urllib.request.urlopen(r,timeout=25).read().decode())

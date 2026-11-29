from pathlib import Path
p=Path('outputs/phone-panel/server.py');s=p.read_text();s=s.replace("print('手机副屏服务：'+url,flush=True);print(connect_phone(url),flush=True)","print('手机副屏服务：'+url,flush=True)\n    print('灯光检测：'+json.dumps(rgb({'action':'status'}),ensure_ascii=False),flush=True)\n    print(connect_phone(url),flush=True)")
s=s.replace("    def log_message(self,*args):pass", "    def log_message(self,fmt,*args):\n        if urlsplit(self.path).path=='/api/stats':\n            (ROOT/'last-client.json').write_text(json.dumps({'ip':self.client_address[0],'time':time.time(),'user_agent':self.headers.get('User-Agent','')}),encoding='utf-8')")
p.write_text(s,encoding='utf-8')

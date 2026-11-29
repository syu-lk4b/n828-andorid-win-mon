import ctypes,json,os,pathlib,secrets,shutil,subprocess,threading,time,tempfile,queue,atexit,socket
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit,parse_qs
ROOT=pathlib.Path(__file__).resolve().parent
PORT=int(os.environ.get('PANEL_PORT','8766'))
BIND=os.environ.get('PANEL_BIND','127.0.0.1')
TOKEN=secrets.token_urlsafe(24)
NO_WINDOW=0x08000000
ADB=ROOT/'tools/platform-tools/adb.exe'
lock=threading.Lock(); snapshot={}; rgb_lock=threading.Lock()
class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong) for s in ('total','avail','page_total','page_avail','virtual_total','virtual_avail','extended')]
def cpu_times():
    v=[ctypes.c_ulonglong() for _ in range(3)]
    if not ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(x) for x in v)):raise OSError('CPU counters unavailable')
    return [x.value for x in v]
def collect():
    global snapshot
    old=cpu_times()
    while True:
        started=time.time()
        try:
            now=cpu_times();total=now[1]+now[2]-old[1]-old[2]
            cpu=max(0,min(100,100*(1-(now[0]-old[0])/total))) if total else None
            old=now;m=Memory();m.length=ctypes.sizeof(m)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):raise OSError('Memory counters unavailable')
            disk=shutil.disk_usage(os.environ.get('SystemDrive','C:')+'\\')
            data={'time':time.time(),'cpu':round(cpu,1) if cpu is not None else None,'cpu_name':'AMD Ryzen 7 9700X','memory':{'percent':m.load,'used':(m.total-m.avail)/2**30,'total':m.total/2**30},'disk':{'used':disk.used/2**30,'total':disk.total/2**30},'gpu':None,'gpu_error':None}
            try:
                out=subprocess.check_output(['nvidia-smi','--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total,power.draw,fan.speed','--format=csv,noheader,nounits'],creationflags=NO_WINDOW,timeout=4,text=True)
                row=out.splitlines()[0].split(',')
                def num(s):
                    try:return float(s.strip())
                    except ValueError:return None
                data['gpu']=dict(zip(('name','load','temp','used','total','power','fan'),[row[0].strip()]+[num(x) for x in row[1:]]))
            except Exception as e:data['gpu_error']=str(e)
            with lock:snapshot=data
        except Exception as e:
            with lock:snapshot={'error':str(e),'time':time.time()}
        time.sleep(max(.1,2-(time.time()-started)))
worker=None
worker_queue=queue.Queue()
def stop_worker():
    global worker
    if worker and worker.poll() is None:
        worker.terminate()
        try:worker.wait(timeout=3)
        except subprocess.TimeoutExpired:worker.kill()
    worker=None
atexit.register(stop_worker)
def rgb(request):
    global worker,worker_queue
    with rgb_lock:
        try:
            if worker is None or worker.poll() is not None:
                worker_queue=queue.Queue()
                shell=shutil.which('pwsh') or 'powershell.exe'
                worker=subprocess.Popen([shell,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'rgb-worker.ps1')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=NO_WINDOW,bufsize=1)
                def reader(proc,q):
                    for line in proc.stdout:
                        if line.startswith('PANEL_JSON:'):q.put(line[11:])
                threading.Thread(target=reader,args=(worker,worker_queue),daemon=True).start()
            worker.stdin.write(json.dumps(request)+'\n');worker.stdin.flush()
            return json.loads(worker_queue.get(timeout=20))
        except Exception as e:
            stop_worker()
            return {'ok':False,'error':'灯光控制失败：'+str(e)}
class Handler(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args):
        if urlsplit(self.path).path=='/api/stats':
            (ROOT/'last-client.json').write_text(json.dumps({'ip':self.client_address[0],'time':time.time(),'user_agent':self.headers.get('User-Agent','')}),encoding='utf-8')
    def send(self,status,value,kind='application/json; charset=utf-8'):
        body=json.dumps(value,ensure_ascii=False).encode() if not isinstance(value,bytes) else value
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(body)
    def authorized(self):
        supplied=self.headers.get('X-Panel-Token') or parse_qs(urlsplit(self.path).query).get('token',[''])[0]
        return secrets.compare_digest(supplied,TOKEN)
    def do_GET(self):
        if not self.authorized():return self.send(403,{'error':'请从启动器生成的链接打开面板'})
        path=urlsplit(self.path).path
        if path=='/':return self.send(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/api/stats':
            with lock:data=dict(snapshot)
            return self.send(200,data)
        if path=='/api/rgb':return self.send(200,rgb({'action':'status'}))
        return self.send(404,{'error':'Not found'})
    def do_POST(self):
        if not self.authorized():return self.send(403,{'error':'未授权'})
        if urlsplit(self.path).path!='/api/rgb':return self.send(404,{'error':'Not found'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=2048:raise ValueError('请求大小无效')
            r=json.loads(self.rfile.read(size))
            if r.get('mode') not in ('Static','Breath','ColorCycle','Rainbow','Tune','Flicker','Lightning','StarryNight','NewStart','Pulse','Sleep'):raise ValueError('无效灯效')
            if r.get('target') not in ('MBoard','GCard','all'):raise ValueError('无效设备')
            for key,lo,hi in [('r',0,255),('g',0,255),('b',0,255),('brightness',0,255),('speed',0,4)]:
                if type(r.get(key)) is not int or not lo<=r[key]<=hi:raise ValueError('参数无效: '+key)
            r['action']='set';result=rgb(r);self.send(200 if result['ok'] else 503,result)
        except (ValueError,KeyError,TypeError) as e:self.send(400,{'error':str(e)})
def connect_phone(url):
    if not ADB.exists():return '找不到 ADB，请安装 Android platform-tools。'
    try:
        def run(*args):return subprocess.check_output([str(ADB),*args],text=True,stderr=subprocess.STDOUT,timeout=12,creationflags=NO_WINDOW)
        run('start-server');time.sleep(2)
        devices=[l.split()[0] for l in run('devices').splitlines() if '\tdevice' in l]
        if len(devices)!=1:return 'ADB 可用手机数量：%d。请连接一台手机并允许 USB 调试。'%len(devices)
        serial=devices[0]
        sdk=int(run('-s',serial,'shell','getprop','ro.build.version.sdk').strip())
        if urlsplit(url).hostname=='127.0.0.1':
            if sdk<21:return 'Android 4.x 不支持 USB reverse，请使用 Start-Admin-LAN.cmd。'
            run('-s',serial,'reverse','tcp:'+str(PORT),'tcp:'+str(PORT))
        run('-s',serial,'shell','am','start','-a','android.intent.action.VIEW','-d',url)
        return '已向手机浏览器发送面板链接。'
    except Exception as e:return '手机连接失败：'+str(e)
if __name__=='__main__':
    server=ThreadingHTTPServer((BIND,PORT),Handler)
    threading.Thread(target=collect,daemon=True).start()
    url='http://%s:%d/?token=%s'%(BIND,PORT,TOKEN)
    (ROOT/'current-url.txt').write_text(url,encoding='utf-8')
    print('手机副屏服务：'+url,flush=True)
    print('灯光检测：'+json.dumps(rgb({'action':'status'}),ensure_ascii=False),flush=True)
    print(connect_phone(url),flush=True)
    print('服务在后台运行；使用 Stop-Panel.cmd 停止。手机与电脑需保持同一局域网。',flush=True)
    server.serve_forever()

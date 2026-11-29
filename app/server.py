"""Local-network phone dashboard. No arbitrary file serving or remote execution API."""
import ctypes,json,os,pathlib,secrets,subprocess,threading,time,queue,atexit,socket,shutil
from collections import deque
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit
PROJECT=pathlib.Path(__file__).resolve().parent.parent
ROOT=PROJECT/'app'
STATE=PROJECT/'.local/state'
PORT=int(os.environ.get('PANEL_PORT','8766'))
BIND=os.environ.get('PANEL_BIND','127.0.0.1')
PHONE=os.environ.get('PANEL_PHONE_IP','')
ENABLE_RGB=os.environ.get('PANEL_RGB','0')=='1'
TOKEN=secrets.token_urlsafe(32)
NO_WINDOW=0x08000000 if os.name=='nt' else 0
ADB=pathlib.Path(os.environ.get('PANEL_ADB',str(PROJECT/'tools/platform-tools/adb.exe')))
SYSTEM=pathlib.Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'
POWERSHELL=str(pathlib.Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'PowerShell/7/pwsh.exe')
if not pathlib.Path(POWERSHELL).exists():POWERSHELL=str(SYSTEM/'WindowsPowerShell/v1.0/powershell.exe')
NVIDIA_SMI=str(SYSTEM/'nvidia-smi.exe')
if not pathlib.Path(NVIDIA_SMI).exists():NVIDIA_SMI=str(pathlib.Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'NVIDIA Corporation/NVSMI/nvidia-smi.exe')
CPU_NAME='Processor'
try:
 import winreg
 with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as k:CPU_NAME=winreg.QueryValueEx(k,'ProcessorNameString')[0].strip()
except (ImportError,OSError):pass
lock=threading.Lock(); snapshot={}; rgb_lock=threading.Lock()
ALLOWED_CLIENTS={BIND,'127.0.0.1','::1'} | ({PHONE} if PHONE else set())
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
            data={'time':time.time(),'cpu':round(cpu,1) if cpu is not None else None,'cpu_name':CPU_NAME,'cpu_threads':os.cpu_count() or 1,'memory':{'percent':m.load,'used':(m.total-m.avail)/2**30,'total':m.total/2**30},'disk':{'used':disk.used/2**30,'total':disk.total/2**30},'gpu':None,'gpu_error':None}
            try:
                out=subprocess.check_output([NVIDIA_SMI,'--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total,power.draw,fan.speed','--format=csv,noheader,nounits'],creationflags=NO_WINDOW,timeout=4,text=True)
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
    if not ENABLE_RGB:return {'ok':False,'error':'RGB disabled. Run Setup.cmd -EnableRgb to opt in.'}
    with rgb_lock:
        try:
            if worker is None or worker.poll() is not None:
                worker_queue=queue.Queue()
                shell=POWERSHELL
                worker=subprocess.Popen([shell,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(PROJECT/'scripts/rgb-worker.ps1')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=NO_WINDOW,bufsize=1)
                def reader(proc,q):
                    for line in proc.stdout:
                        if line.startswith('PANEL_JSON:'):q.put(line[11:])
                threading.Thread(target=reader,args=(worker,worker_queue),daemon=True).start()
            worker.stdin.write(json.dumps(request)+'\n');worker.stdin.flush()
            return json.loads(worker_queue.get(timeout=20))
        except Exception as e:
            stop_worker()
            return {'ok':False,'error':'灯光控制失败：'+str(e)}
class PanelServer(ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=8
    def __init__(self,*args,**kwargs):
        self.slots=threading.BoundedSemaphore(8)
        self.writes=deque();self.write_lock=threading.Lock()
        super().__init__(*args,**kwargs)
    def get_request(self):
        connection,address=super().get_request()
        connection.settimeout(5)
        return connection,address
    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:super().process_request(request,address)
        except Exception:
            self.slots.release()
            raise
    def process_request_thread(self,request,address):
        try:super().process_request_thread(request,address)
        finally:self.slots.release()

class Handler(BaseHTTPRequestHandler):
    server_version='PhonePanel'
    sys_version=''
    def log_message(self,*args):pass # Never log paths, credentials or arbitrary request text.
    def send(self,status,value,kind='application/json; charset=utf-8'):
        body=value if isinstance(value,bytes) else json.dumps(value,ensure_ascii=False).encode()
        self.send_response(status)
        for key,val in {'Content-Type':kind,'Content-Length':str(len(body)),'Cache-Control':'no-store',
            'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer',
            'Content-Security-Policy':"default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}.items():self.send_header(key,val)
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError,socket.timeout):pass
    def gate(self):
        if self.client_address[0] not in ALLOWED_CLIENTS:
            self.send(403,{'error':'Client not allowed'});return False
        if len(self.path)>2048:
            self.send(414,{'error':'Request URI too long'});return False
        expected='%s:%d'%(BIND,self.server.server_port)
        if self.headers.get_all('Host',[])!=[expected]:
            self.send(403,{'error':'Invalid Host'});return False
        origin=self.headers.get('Origin')
        if origin and origin!='http://'+expected:
            self.send(403,{'error':'Cross-origin request blocked'});return False
        return True
    def authorized(self):
        values=self.headers.get_all('X-Panel-Token',[])
        return len(values)==1 and values[0].isascii() and secrets.compare_digest(values[0],TOKEN)
    def do_GET(self):
        if not self.gate():return
        path=urlsplit(self.path).path
        # The HTML shell contains no secrets or live metrics. Data APIs always require a header token.
        if path=='/':return self.send(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        if path not in ('/api/stats','/api/rgb'):return self.send(404,{'error':'Not found'})
        if not self.authorized():return self.send(403,{'error':'Open the dashboard link from Connect.cmd'})
        if path=='/api/stats':
            with lock:data=dict(snapshot)
            STATE.mkdir(parents=True,exist_ok=True)
            try:(STATE/'last-client.json').write_text(json.dumps({'ip':self.client_address[0],'time':time.time()}),encoding='utf-8')
            except OSError:pass # Diagnostics must not take down the metrics endpoint.
            return self.send(200,data)
        return self.send(200,rgb({'action':'status'}))
    def do_POST(self):
        if not self.gate():return
        if not self.authorized():return self.send(403,{'error':'Unauthorized'})
        if urlsplit(self.path).path!='/api/rgb':return self.send(404,{'error':'Not found'})
        try:
            if self.headers.get('Transfer-Encoding'):raise ValueError('Chunked bodies are not accepted')
            lengths=self.headers.get_all('Content-Length',[])
            if len(lengths)!=1:raise ValueError('Exactly one Content-Length required')
            size=int(lengths[0])
            if not 0<size<=2048:raise ValueError('Body must be 1..2048 bytes')
            if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':raise ValueError('JSON content type required')
            raw=self.rfile.read(size)
            if len(raw)!=size:raise ValueError('Incomplete request body')
            request=json.loads(raw)
            if not isinstance(request,dict):raise ValueError('JSON object required')
            if request.get('mode') not in ('Static','Breath','ColorCycle','Rainbow','Tune','Flicker','Lightning','StarryNight','NewStart','Pulse','Sleep'):raise ValueError('Invalid mode')
            if request.get('target') not in ('MBoard','GCard','all'):raise ValueError('Invalid target')
            clean={'action':'set','mode':request['mode'],'target':request['target']}
            for key,lo,hi in [('r',0,255),('g',0,255),('b',0,255),('brightness',0,255),('speed',0,4)]:
                if type(request.get(key)) is not int or not lo<=request[key]<=hi:raise ValueError('Invalid parameter: '+key)
                clean[key]=request[key]
            with self.server.write_lock:
                now=time.monotonic()
                while self.server.writes and self.server.writes[0]<now-1:self.server.writes.popleft()
                if len(self.server.writes)>=6:return self.send(429,{'error':'Too many changes; retry shortly'})
                self.server.writes.append(now)
            result=rgb(clean)
            self.send(200 if result.get('ok') else 503,result)
        except (ValueError,TypeError,UnicodeError,socket.timeout):self.send(400,{'error':'Invalid JSON request or parameters'})

def connect_phone(url):
    if not ADB.is_file():return 'ADB unavailable; run Setup.cmd.'
    try:
        def run(*args):return subprocess.check_output([str(ADB),*args],text=True,stderr=subprocess.STDOUT,timeout=12,creationflags=NO_WINDOW)
        devices=[line.split()[0] for line in run('devices').splitlines() if '\tdevice' in line]
        if len(devices)!=1:return 'Connect exactly one authorized USB phone.'
        serial=devices[0]
        run('-s',serial,'shell','svc','power','stayon','usb')
        # Quote the whole Android-shell URL so the fragment's & cannot become a shell operator.
        if any(c in url for c in "'\n\r"):raise ValueError('Invalid local URL')
        run('-s',serial,'shell',"am start -a android.intent.action.VIEW -d '"+url+"'")
        return 'Dashboard opened on phone.'
    except (OSError,subprocess.SubprocessError,ValueError):return 'Could not open phone browser; check USB debugging.'

if __name__=='__main__':
    if BIND not in ('127.0.0.1','::1') and not PHONE:raise SystemExit('LAN mode requires an explicit phone IP.')
    STATE.mkdir(parents=True,exist_ok=True)
    server=PanelServer((BIND,PORT),Handler)
    server.writes=deque();server.write_lock=threading.Lock()
    threading.Thread(target=collect,daemon=True).start()
    url='http://%s:%d/#token=%s&view=monitor'%(BIND,PORT,TOKEN)
    (STATE/'connection.json').write_text(json.dumps({'url':url,'host':BIND,'port':PORT,'token':TOKEN,'phone':PHONE,'pid':os.getpid()}),encoding='utf-8')
    print('Service ready. Connection details are in .local/state/connection.json.',flush=True)
    print(connect_phone(url),flush=True)
    server.serve_forever()

import pathlib,re
p=pathlib.Path('outputs/phone-panel/server.py')
s=p.read_text(encoding='utf-8-sig').replace('import ctypes,json,os,pathlib,secrets,shutil,subprocess,threading,time,tempfile','import ctypes,json,os,pathlib,secrets,shutil,subprocess,threading,time,tempfile,queue,atexit,socket')
s=s.replace('PORT=8765',"PORT=int(os.environ.get('PANEL_PORT','8766'))\nBIND=os.environ.get('PANEL_BIND','127.0.0.1')")
a=s.index('def rgb(request):');b=s.index('class Handler',a)
s=s[:a]+'''worker=None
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
            worker.stdin.write(json.dumps(request)+'\\n');worker.stdin.flush()
            return json.loads(worker_queue.get(timeout=20))
        except Exception as e:
            stop_worker()
            return {'ok':False,'error':'灯光控制失败：'+str(e)}
''' + s[b:]
s=s.replace("rgb({'action':'status'})","rgb({'action':'rescan'})")
a=s.index("serial=devices[0];run('-s',serial,'reverse'");b=s.index("        return '已向手机浏览器发送面板链接。'",a)
s=s[:a]+'''serial=devices[0]
        sdk=int(run('-s',serial,'shell','getprop','ro.build.version.sdk').strip())
        if BIND=='127.0.0.1':
            if sdk<21:return 'Android 4.x 不支持 USB reverse，请使用 Start-Admin-LAN.cmd。'
            run('-s',serial,'reverse','tcp:'+str(PORT),'tcp:'+str(PORT))
        run('-s',serial,'shell','am','start','-a','android.intent.action.VIEW','-d',url)
''' + s[b:]
s=s.replace("ThreadingHTTPServer(('127.0.0.1',PORT),Handler)","ThreadingHTTPServer((BIND,PORT),Handler)")
s=s.replace("url='http://127.0.0.1:%d/?token=%s'%(PORT,TOKEN)","url='http://%s:%d/?token=%s'%(BIND,PORT,TOKEN)")
s=s.replace("print('关闭窗口可停止服务。USB 拔插后运行 connect-phone.py。',flush=True)","print('关闭窗口可停止服务。局域网版保持手机与电脑在同一网络。',flush=True)")
p.write_text(s,encoding='utf-8')

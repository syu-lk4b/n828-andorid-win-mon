import http.client,importlib.util,json,pathlib,tempfile,threading,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('panel',ROOT/'app/server.py')
panel=importlib.util.module_from_spec(spec);spec.loader.exec_module(panel)
class SecurityTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  (ROOT/'.local').mkdir(exist_ok=True);cls.tmp=tempfile.TemporaryDirectory(dir=ROOT/'.local');panel.STATE=pathlib.Path(cls.tmp.name)
  panel.BIND='127.0.0.1';panel.ALLOWED_CLIENTS={'127.0.0.1'}
  panel.snapshot={'memory':{'percent':30},'cpu':20}
  cls.calls=[]
  panel.rgb=lambda request:cls.calls.append(request) or {'ok':True,'applied':['MBoard']}
  cls.server=panel.PanelServer(('127.0.0.1',0),panel.Handler)
  cls.port=cls.server.server_port;cls.host='127.0.0.1:'+str(cls.port)
  cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
 @classmethod
 def tearDownClass(cls):
  cls.server.shutdown();cls.server.server_close();cls.tmp.cleanup()
 def setUp(self):
  self.calls.clear();self.server.writes.clear()
 def request(self,path='/api/stats',method='GET',body=None,headers=None,auth=True):
  h={'Host':self.host}
  if auth:h['X-Panel-Token']=panel.TOKEN
  if headers:h.update(headers)
  c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=3)
  c.request(method,path,body,h);r=c.getresponse();data=r.read();result=(r.status,data,dict(r.getheaders()));c.close();return result
 def post(self,data,**kwargs):
  return self.request('/api/rgb','POST',json.dumps(data),{'Content-Type':'application/json',**kwargs})
 def valid(self):return dict(mode='Static',target='MBoard',r=1,g=2,b=3,brightness=127,speed=2)
 def test_no_header_token_is_denied(self):self.assertEqual(self.request(auth=False)[0],403)
 def test_wrong_token_is_denied(self):self.assertEqual(self.request(headers={'X-Panel-Token':'bad'})[0],403)
 def test_query_token_is_not_authentication(self):self.assertEqual(self.request('/api/stats?token='+panel.TOKEN,auth=False)[0],403)
 def test_non_ascii_token_does_not_crash(self):self.assertEqual(self.request(headers={'X-Panel-Token':'é'})[0],403)
 def test_valid_token_returns_metrics(self):self.assertEqual(self.request()[0],200)
 def test_shell_contains_no_session_secret(self):
  code,data,headers=self.request('/',auth=False);self.assertEqual(code,200);self.assertNotIn(panel.TOKEN.encode(),data)
  self.assertEqual(headers['Referrer-Policy'],'no-referrer');self.assertEqual(headers['X-Frame-Options'],'DENY')
 def test_foreign_origin_is_denied(self):self.assertEqual(self.post(self.valid(),Origin='https://attacker.invalid')[0],403);self.assertFalse(self.calls)
 def test_null_origin_is_denied(self):self.assertEqual(self.post(self.valid(),Origin='null')[0],403)
 def test_bad_host_is_denied(self):self.assertEqual(self.request(headers={'Host':'attacker.invalid'})[0],403)
 def test_disallowed_client_is_denied(self):
  panel.ALLOWED_CLIENTS=set()
  try:self.assertEqual(self.request()[0],403)
  finally:panel.ALLOWED_CLIENTS={'127.0.0.1'}
 def test_arrays_null_and_scalars_are_rejected(self):
  for value in ([],None,42,'text'):self.assertEqual(self.post(value)[0],400)
  self.assertFalse(self.calls)
 def test_boolean_and_out_of_range_values_are_rejected(self):
  for key,value in [('r',True),('g',256),('b',-1),('speed',5),('brightness','255')]:
   data=self.valid();data[key]=value;self.assertEqual(self.post(data)[0],400)
  self.assertFalse(self.calls)
 def test_unknown_mode_target_and_missing_field_are_rejected(self):
  for key,value in [('mode','RunCommand'),('target','shell')]:
   data=self.valid();data[key]=value;self.assertEqual(self.post(data)[0],400)
  data=self.valid();del data['r'];self.assertEqual(self.post(data)[0],400)
 def test_oversized_and_malformed_json_are_rejected(self):
  for body in ('['+' '*3000,'{bad'):
   self.assertEqual(self.request('/api/rgb','POST',body,{'Content-Type':'application/json'})[0],400)
 def test_forms_and_chunked_requests_are_rejected(self):
  self.assertEqual(self.request('/api/rgb','POST','r=1',{'Content-Type':'application/x-www-form-urlencoded'})[0],400)
  self.assertEqual(self.post(self.valid(),**{'Transfer-Encoding':'chunked'})[0],400)
 def test_invalid_content_length_is_rejected(self):self.assertEqual(self.post(self.valid(),**{'Content-Length':'invalid'})[0],400)
 def test_path_traversal_never_serves_files(self):self.assertEqual(self.request('/../.local/config.json')[0],404)
 def test_only_allowlisted_fields_reach_rgb_worker(self):
  data=self.valid();data['command']='should-never-pass';self.assertEqual(self.post(data)[0],200)
  self.assertEqual(self.calls[0],{**self.valid(),'action':'set'})
 def test_write_rate_is_bounded(self):
  self.assertEqual([self.post(self.valid())[0] for _ in range(7)],[200]*6+[429])
if __name__=='__main__':unittest.main()

"""A local, isolated persistent browser profile. Verifies two clean launches, no OS integration."""
from pathlib import Path
import json,hashlib,zipfile,threading,sys,os
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1])
profile=Path(sys.argv[2]).resolve()
profile.mkdir(exist_ok=False)
prefix='/apps/bloom/'
blocked=False
bad=[];hits=[]
with zipfile.ZipFile(root) as z:
 assert not z.testzip()
 assets={prefix+key:z.read(key) for key in z.namelist()}
types={'.html':'text/html; charset=utf-8','.png':'image/png','.webmanifest':'application/manifest+json','.js':'application/javascript'}
class Local(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  hits.append(self.path)
  if self.path=='/favicon.ico':self.send_response(204);self.end_headers();return
  if blocked:self.send_error(503);return
  key=prefix+'index.html' if self.path==prefix else self.path
  if key not in assets:bad.append('unexpected route');self.send_error(404);return
  data=assets[key]
  self.send_response(200)
  self.send_header('Content-Type',types[Path(key).suffix])
  self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)))
  self.end_headers()
  try:self.wfile.write(data)
  except (BrokenPipeError,ConnectionResetError):pass
app=ThreadingHTTPServer(('127.0.0.1',0),Local)
threading.Thread(target=app.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(app.server_port)+prefix
def launch(p,off):
 ctx=p.chromium.launch_persistent_context(user_data_dir=profile,executable_path=os.environ['CHROMIUM_PATH'],
     headless=True,chromium_sandbox=True,viewport={'width':1136,'height':766},reduced_motion='reduce',offline=off)
 ctx.set_default_timeout(7000)
 t=ctx.pages[0] if ctx.pages else ctx.new_page()
 t.on('pageerror',lambda _:bad.append('runtime'))
 t.on('request',lambda req:bad.append('unexpected request') if not req.url.startswith(url) else None)
 return ctx,t
try:
 with sync_playwright() as p:
  ctx,t=launch(p,False)
  print('Archive',hashlib.sha256(root.read_bytes()).hexdigest(),flush=True)
  t.goto(url)
  t.wait_for_function("()=>navigator.serviceWorker&&bookReady")
  assert t.evaluate("""async()=>await Promise.race([navigator.serviceWorker.ready.then(()=>true),new Promise(r=>setTimeout(()=>r(false),6000))])""")
  t.reload()
  t.wait_for_function("()=>!!navigator.serviceWorker.controller")
  session=ctx.new_cdp_session(t)
  print('Engine',session.send('Browser.getVersion')['product'],flush=True)
  manifest=session.send('Page.getAppManifest')
  assert not manifest.get('errors') and json.loads(manifest['data'])['id']=='./'
  signals=[x['errorId'] for x in session.send('Page.getInstallabilityErrors')['installabilityErrors']]
  print('Installability errors',signals,flush=True)
  t.select_option('#language','en')
  t.click('#peopleTab');t.fill('#alias','Demo record');t.fill('#personDate','2001-04-15');t.click('#savePerson')
  t.wait_for_selector('.person')
  assert not bad
  ctx.close()
  blocked=True
  ctx,t=launch(p,True)
  response=t.goto(url+'index.html')
  assert response.status==200 and response.from_service_worker
  assert t.input_value('#language')=='en'
  t.click('#peopleTab');t.wait_for_selector('.person')
  assert t.locator('.person b').first.inner_text()=='Demo record'
  t.click('#single');t.click('#example');assert t.is_visible('#age')
  t.click('footer a');assert t.url==url+'privacy.html' and 'Offline use' in t.inner_text('body')
  ctx.close()
  print('PASS closed and reopened offline with saved language, synthetic record, calculation and privacy. OS install not attempted.',flush=True)
  print('Unexpected app requests or errors',len(bad),flush=True)
  assert not bad and not signals
finally:app.shutdown();app.server_close()

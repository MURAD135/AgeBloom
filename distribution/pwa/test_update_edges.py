"""Two regression scenarios for an incomplete first visit and loss of a pending cache entry."""
import os,sys,threading,hashlib,zipfile,re
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from playwright.sync_api import sync_playwright
with zipfile.ZipFile(sys.argv[1]) as a,zipfile.ZipFile(sys.argv[2]) as b:
 assert not a.testzip() and not b.testzip()
 old={k:a.read(k) for k in a.namelist()}
 latest={k:b.read(k) for k in b.namelist()}
 keys=set(latest)-{'.nojekyll'}
 print('Check',hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest(),flush=True)
current=latest
broken=False;down=False
messages=[];problems=[]
class Local(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path=='/outside':
   key='index.html';data=b'<title>Outside</title>'
  else:
   if self.path=='/favicon.ico':self.send_response(204);self.end_headers();return
   if not self.path.startswith('/Test/'):
    problems.append('non-project route');self.send_error(404);return
   key=self.path[len('/Test/'):] or 'index.html'
   if key not in keys:
    problems.append('non-asset request');self.send_error(404);return
   if down or broken and key=='privacy.html':
    self.send_error(503);return
   data=current[key]
  mime={'.html':'text/html;charset=utf-8','.png':'image/png','.js':'application/javascript','.webmanifest':'application/manifest+json'}[Path(key).suffix]
  self.send_response(200);self.send_header('Content-Type',mime)
  self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers()
  try:self.wfile.write(data)
  except (BrokenPipeError,ConnectionResetError):pass
host=ThreadingHTTPServer(('127.0.0.1',0),Local)
url='http://127.0.0.1:'+str(host.server_port)
home=url+'/Test/'
threading.Thread(target=host.serve_forever,daemon=True).start()
def page(c):
 t=c.new_page()
 t.on('request',lambda r:problems.append('external') if not r.url.startswith(url+'/') else None)
 t.on('pageerror',lambda e:problems.append('uncaught error'))
 return t
def ctx(b):
 c=b.new_context(viewport={'width':360,'height':680},reduced_motion='reduce')
 c.set_default_timeout(6000);return c
def activate(t):
 assert t.evaluate("""async()=>Promise.race([navigator.serviceWorker.ready.then(()=>true),new Promise(r=>setTimeout(()=>r(false),5000))])""")
 t.reload();t.wait_for_function('()=>!!navigator.serviceWorker.controller')
def flip(c,v):
 global down
 down=v;c.set_offline(v)
try:
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
  print('Engine',b.version,flush=True)
  # First visit. A service worker registration may succeed even if installation subsequently fails.
  c=ctx(b);t=page(c)
  t.add_init_script("""{
   const usual=navigator.serviceWorker.register.bind(navigator.serviceWorker);
   navigator.serviceWorker.register=async(...args)=>{
    const r=await usual(...args);
    const w=r.installing;
    if(w){const record=()=>{window.initialState=w.state};w.addEventListener('statechange',record);record()}
    return r
   }
  }""")
  broken=True;t.goto(home)
  t.wait_for_function("()=>window.initialState==='redundant'")
  if not t.is_visible('#offlineUnavailable'):problems.append('silent first failure')
  labels=set()
  for language in t.evaluate("()=>Object.keys(catalog)"):
   t.select_option('#language',language)
   labels.add(t.inner_text('#offlineUnavailable'))
   if not t.is_visible('#offlineUnavailable') or not t.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1"):problems.append('warning visibility '+language)
  if len(labels)!=17:problems.append('untranslated warning')
  t.select_option('#language','ar')
  t.click('#example');assert t.is_visible('#age')
  t.click('#peopleTab');t.fill('#alias','Demo');t.fill('#personDate','2001-01-31');t.click('#savePerson');t.wait_for_selector('.person')
  broken=False;t.reload();activate(t)
  if t.is_visible('#offlineUnavailable'):problems.append('stale offline warning')
  flip(c,True);resp=t.reload();assert resp.status==200 and resp.from_service_worker
  t.click('#peopleTab');assert t.locator('.person b').first.inner_text()=='Demo'
  flip(c,False);c.close()
  print('Initial failure and retry',problems,flush=True)
  # A draft must survive the update. Evict only a file in a disposable fixture.
  c=ctx(b);t=page(c);observer=page(c);observer.goto(url+'/outside')
  current=old;t.goto(home);activate(t)
  before=t.evaluate("()=>caches.keys()")
  t.click('#peopleTab');t.fill('#alias','Pending edit');t.fill('#personDate','1998-12-15')
  current=latest
  assert t.evaluate("""async()=>{
    const r=await navigator.serviceWorker.getRegistration();
    const result=new Promise(resolve=>r.addEventListener('updatefound',()=>{
      const w=r.installing;w.addEventListener('statechange',()=>{if(['installed','redundant'].includes(w.state))resolve(w.state)})
    },{once:true}));
    await r.update();
    return await Promise.race([result,new Promise(r=>setTimeout(()=>r('timeout'),5000))])==='installed'
  }""")
  assert t.input_value('#alias')=='Pending edit' and t.input_value('#personDate')=='1998-12-15'
  t.click('#savePerson');t.wait_for_selector('.person')
  assert observer.evaluate("""async u=>{window.next=(await navigator.serviceWorker.getRegistration(u)).waiting;return next?.state==='installed'}""",home)
  assert t.evaluate("""async prev=>{
   const name=(await caches.keys()).find(k=>k.startsWith('agebloom-shell:')&&!prev.includes(k));
   const cache=await caches.open(name);
   return await cache.delete(new URL('index.html',location.href))
  }""",before)
  flip(c,True);t.close()
  observer.wait_for_function("()=>window.next.state==='activated'")
  t=page(c);response=t.goto(home)
  if response.status!=200:problems.append('lost staged page '+str(response.status))
  else:
   assert response.from_service_worker
   assert 'AgeBloom' in t.inner_text('footer')
   assert hashlib.sha256(response.body()).digest()==hashlib.sha256(latest['index.html']).digest()
   t.click('#peopleTab');assert t.locator('.person b').first.inner_text()=='Pending edit'
   assert len(t.evaluate('()=>caches.keys()'))==1
  print('Staged entry recovery, pending editor and activation',problems,flush=True)
  flip(c,False);c.close();b.close()
  assert not problems
finally:host.shutdown();host.server_close()

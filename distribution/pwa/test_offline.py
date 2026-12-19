"""Local-only offline and update test. Uses a new temporary browser context and no real records."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
import os,threading,json,hashlib,sys,zipfile,re,secrets
old,new=map(Path,sys.argv[1:3])
folder=Path(sys.argv[3])
folder.mkdir(exist_ok=False)
root='/sub/tools/AgeBloom/'
resources={'index.html','privacy.html','offline.js','app.webmanifest','icon-512.png','icon-180.png','icon-192.png'}
allowed={root+n for n in resources}|{root,'/check.html','/favicon.ico'}
types={'.js':'application/javascript','.html':'text/html; charset=utf-8','.webmanifest':'application/manifest+json','.png':'image/png'}
def openpkg(f):
 with zipfile.ZipFile(f) as z:
  assert not z.testzip() and set(z.namelist())==resources|{'.nojekyll'}
  data={k:z.read(k) for k in resources}
  spec=json.loads(data['app.webmanifest'])
  assert spec['display']=='standalone' and spec['id']==spec['scope']=='./' and spec['start_url']=='./index.html'
  assert {x['sizes'] for x in spec['icons']}=={'192x192','512x512'}
  return data
before=openpkg(old);after=openpkg(new)
if '--diagnose' in sys.argv:
 for pkg in [before,after]:
  s=pkg['offline.js'].decode()
  s=s.replace('for(const name of await caches.keys()){','for(const name of await caches.keys()){console.log("test-cache",name.startsWith(prefix),name===current,name.slice(prefix.length).length,/^[0-9a-f]{64}$/.test(name.slice(prefix.length)));')
  s=s.replace('await caches.delete(name)','console.log("test-deletion",await caches.delete(name))')
  s=s.replace('console.log("test-','logWorker("test-')
  s="const logWorker=(...args)=>new BroadcastChannel('test-local').postMessage(args);\n"+s
  s=s.replace('const cache=await caches.open(current);','logWorker("test-open",current.slice(-6));const cache=await caches.open(current);')
  s=s.replace('for(const name of await caches.keys()){','logWorker("test-activate",current.slice(-6));for(const name of await caches.keys()){')
  pkg['offline.js']=s.encode()
assert before['offline.js']!=after['offline.js']
def version(pkg):return re.search(rb'AgeBloom \xc2\xb7 (\d+\.\d+\.\d+-beta\d+)',pkg['index.html'])[1].decode()
print('Check offline transition',version(before),version(after),'package',hashlib.sha256(new.read_bytes()).hexdigest(),flush=True)
state={'files':before,'deny':False,'broken':False}
requests=[];problems=[];edge_panel=[]
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  requests.append((self.path,state['deny']))
  if self.path not in allowed:
   problems.append('non-allowlisted request')
   self.send_error(404);return
  if self.path=='/favicon.ico':self.send_response(204);self.end_headers();return
  if self.path=='/check.html':
   key='check.html';content=b'<!doctype html><title>Test workspace</title>'
  else:
   if state['deny']:self.send_error(503);return
   key=self.path[len(root):] or 'index.html'
   content=state['files'][key]
   if state['broken'] and key=='privacy.html':
    content=content+b'\nnot part of this release\n'
  self.send_response(200)
  self.send_header('Content-Type',types[Path(key).suffix]);self.send_header('Cache-Control','no-store')
  self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(content)))
  self.end_headers()
  try:self.wfile.write(content)
  except (BrokenPipeError,ConnectionResetError):pass
 def do_POST(self):
  problems.append('write request');self.send_error(405)
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
origin='http://127.0.0.1:'+str(server.server_port)
url=origin+root
def wait_ready(t,control=False):
 t.wait_for_function("()=>isSecureContext&&navigator.serviceWorker&&bookReady&&$('warning').hidden")
 status=t.evaluate("""async()=>await Promise.race([
    navigator.serviceWorker.ready.then(reg=>reg.active?.state),
    new Promise(res=>setTimeout(()=>res('not installed'),6000))
  ])""")
 print('Worker ready',status,flush=True)
 assert status in ('activating','activated'),status
 if control:t.wait_for_function("()=>!!navigator.serviceWorker.controller")
def cache_info(t):
 return t.evaluate("""async()=>{
  const all=await caches.keys(),result=[];
  for(const k of all){
    const resources=(await (await caches.open(k)).keys()).map(r=>new URL(r.url).pathname.split('/').pop());
    result.push([k.startsWith('agebloom-shell:')?k.slice(-64):k,resources.sort()])
  }
  return result
 }""")
def update(t):
 return t.evaluate("""async()=>{
  const r=await navigator.serviceWorker.getRegistration();
  const answer=new Promise(resolve=>{
    const follow=w=>{const progress=()=>{if(w&&['installed','redundant','activated'].includes(w.state))resolve(w.state)};
      w.addEventListener('statechange',progress);progress()};
    r.addEventListener('updatefound',()=>follow(r.installing),{once:true})
  });
  try{await r.update()}catch{return 'request failed'}
  return Promise.race([answer,new Promise(resolve=>setTimeout(()=>resolve('timeout'),9000))])
 }""")
def assert_valid(t,pkg):
 assert t.evaluate("document.querySelector('footer span').textContent").endswith(version(pkg))
 assert not t.is_visible('#offlineUnavailable')
 t.click('#example')
 assert t.is_visible('#age')
 assert t.evaluate("""()=>{const r=$('age').getBoundingClientRect();
  return r.top>=0&&r.bottom<=innerHeight&&document.activeElement===$('age')&&!!$('age').textContent}""")
def no_network(ctx,enabled):
 state['deny']=enabled;ctx.set_offline(enabled)
def visible_record(t):
 t.click('#peopleTab');t.wait_for_selector('#list .person')
 assert t.locator('#list .person').count()==1 and t.locator('#list .person b').first.inner_text()=='Local QA'
try:
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
  print('Browser',b.version,flush=True)
  context=b.new_context(viewport={'width':390,'height':820},reduced_motion='reduce',timezone_id='Asia/Baghdad')
  context.set_default_timeout(6000)
  if '--diagnose' in sys.argv:context.on('console',lambda m:print(m.text,flush=True) if m.text.startswith('test-') else None)
  def observed(r):
   address=urlparse(r.url)
   if r.url.startswith(origin+'/'):return
   try:owner=urlparse(r.frame.url)
   except Exception:owner=urlparse('unknown:')
   if owner.scheme=='edge' and owner.hostname=='downloads-hub' and address.scheme=='edge' and address.hostname in ('downloads-hub','fileicon','resources'):
    if '1996' in r.url or 'Local%20QA' in r.url:problems.append('private data in browser UI')
    edge_panel.append((owner.hostname,address.hostname,r.resource_type))
    return
   problems.append(('external',address.scheme,r.resource_type,
      address.hostname if address.scheme=='edge' else '-',owner.scheme,owner.hostname if owner.scheme=='edge' else '-'))
  context.on('request',observed)
  context.on('weberror',lambda e:problems.append(('runtime',type(e.error).__name__,e.error.name)))
  help_tab=context.new_page();help_tab.goto(origin+'/check.html')
  if '--diagnose' in sys.argv:help_tab.evaluate("""()=>{window.audit=[];window.bc=new BroadcastChannel('test-local');bc.onmessage=e=>audit.push(e.data)}""")
  # Make sure activation cannot remove another app's cache on the same origin.
  help_tab.evaluate("async()=>{await (await caches.open('other-app')).put('/check.html',new Response('sentinel'))}")
  t=context.new_page();t.goto(url);wait_ready(t);t.reload();wait_ready(t,True)
  assert_valid(t,before)
  oldKeys=cache_info(t);print('Initial cache sizes',[len(x[1]) for x in oldKeys],flush=True)
  files=sorted(resources-{'offline.js'})
  assert len(oldKeys)==2 and any(x[1]==files for x in oldKeys)
  name=next(x[0] for x in oldKeys if x[1]==files)
  t.click('#peopleTab');t.fill('#alias','Local QA');t.fill('#personDate','1996-04-17')
  t.click('#savePerson');t.wait_for_selector('#list .person')
  no_network(context,True)
  response=t.reload();assert response.status==200 and response.from_service_worker
  visible_record(t)
  t.click('#backupOpen')
  key=secrets.token_urlsafe(32);t.fill('#pass',key)
  with t.expect_download() as download:t.click('#exportBook')
  blob=download.value.path().read_bytes()
  assert blob.startswith(b'AgeBloom/1') and b'1996-04-17' not in blob and b'Local QA' not in blob
  t.keyboard.press('Escape')
  t.click('footer a');assert t.url.endswith('/privacy.html') and 'Offline use' in t.inner_text('body')
  t.click('header a');wait_ready(t,True);visible_record(t)
  assert cache_info(t)==oldKeys
  print('PASS offline initial load, privacy, encrypted export, record continuity',flush=True)
  no_network(context,False);state['files']=after;state['broken']=True
  failed=update(t);print('Broken update state',failed,flush=True)
  assert failed=='redundant'
  assert any(x[0]==name and x[1]==files for x in cache_info(t))
  no_network(context,True)
  resp=t.reload();assert resp.from_service_worker
  assert_valid(t,before);visible_record(t)
  no_network(context,False);state['broken']=False
  changed=update(t);print('Complete update while in use',changed,flush=True)
  assert changed=='installed'
  assert t.evaluate("document.querySelector('footer span').textContent").endswith(version(before))
  # The incumbent can still report "activated" while the new worker is
  # between installation and activation. Hold the exact waiting object.
  assert help_tab.evaluate("""async url=>{
    const r=await navigator.serviceWorker.getRegistration(url);
    window.nextWorker=r.waiting;
    return nextWorker?.state==='installed'&&r.active!==nextWorker
  }""",url)
  t.close()
  help_tab.wait_for_function("()=>window.nextWorker.state==='activated'")
  assert help_tab.evaluate("""async url=>{
    const reg=await navigator.serviceWorker.getRegistration(url);
    return !!reg&&!reg.waiting&&reg.active===nextWorker&&nextWorker.state==='activated'
  }""",url)
  active=cache_info(help_tab)
  print('Activation cache inventory',[(entry[0]==name,entry[1]) for entry in active],flush=True)
  if '--diagnose' in sys.argv:
   print('Conditions',help_tab.evaluate("""async url=>(await caches.keys()).map(k=>[k.startsWith('agebloom-shell:'+encodeURIComponent(url)+':'),k.split(':').at(-1).length,/^[0-9a-f]{64}$/.test(k.split(':').at(-1))])""",url))
   help_tab.wait_for_timeout(500)
   print('Number after observation',len(cache_info(help_tab)))
   print('Worker lifecycle',help_tab.evaluate("()=>[nextWorker.state,audit]"))
  assert len(active)==2 and ['other-app',['check.html']] in active and any(x[0]!=name and x[1]==files for x in active)
  print('PASS reject mixed update, wait for editor, activate complete set, preserve unrelated cache',flush=True)
  no_network(context,True)
  t=context.new_page();resp=t.goto(url+'index.html')
  assert resp.status==200 and resp.from_service_worker
  wait_ready(t,True);assert_valid(t,after)
  t.screenshot(path=folder/'offline-phone.png')
  visible_record(t)
  t.click('#backupOpen');t.fill('#pass',key);t.set_input_files('#pick',download.value.path())
  t.click('#merge');t.click('#commitRestore');t.wait_for_selector('#vault',state='hidden')
  assert t.locator('.person').count()==1
  t.click('footer a');assert 'Offline use' in t.inner_text('body')
  t.click('header a');wait_ready(t,True)
  t.set_viewport_size({'width':1344,'height':818});t.select_option('#language','en');t.click('#theme')
  assert_valid(t,after);t.screenshot(path=folder/'offline-desktop.png')
  assert cache_info(t)==active
  print('PASS updated package offline, restore, both sizes, language and theme',flush=True)
  # Corrupt only an app-owned cache entry in this temporary profile.
  awaitable="""async()=>{
    const k=(await caches.keys()).find(x=>x.startsWith('agebloom-shell:'));
    const c=await caches.open(k);
    await c.put(new URL('privacy.html',location.href),new Response('unexpected bytes',{headers:{'Content-Type':'text/html'}}));
  }"""
  t.evaluate(awaitable)
  response=t.goto(url+'privacy.html')
  assert response.status==503 and response.from_service_worker and 'unexpected bytes' not in t.inner_text('body')
  no_network(context,False);response=t.reload()
  assert response.status==200 and 'Offline use' in t.inner_text('body') and response.from_service_worker
  no_network(context,True)
  assert t.reload().status==200
  t.click('header a');wait_ready(t,True);visible_record(t)
  print('PASS damaged cache refused offline, repaired with matching resource, verified again offline',flush=True)
  no_network(context,False)
  session=context.new_cdp_session(t)
  manifest=session.send('Page.getAppManifest')
  assert not manifest.get('errors') and json.loads(manifest['data'])['start_url']=='./index.html'
  print('Manifest installability signals', [x['errorId'] for x in session.send('Page.getInstallabilityErrors')['installabilityErrors']],flush=True)
  expected={p for p,deny in requests if p.startswith(root)}
  print('Local paths',len(expected),'listener hits',len(requests),'unexpected',len(problems),flush=True)
  from collections import Counter
  print('Browser download panel only (edge:// to edge://)',dict(Counter(edge_panel)),flush=True)
  if problems:
   from collections import Counter
   print('Unexpected categories',dict(Counter(problems)),flush=True)
  assert set(p for p,_ in requests)<=allowed and not problems
  assert all('1996' not in p and 'Local' not in p for p,_ in requests)
  context.close();b.close()
finally:
 server.shutdown();server.server_close()

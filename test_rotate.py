"""A focused age must remain on screen when the columns reflow."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os,sys
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 t=b.new_page(viewport={'width':411,'height':900},is_mobile=True)
 t.goto((Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri())
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 failures=[]
 for code in ['ar','ckb','en','de']:
  t.select_option('#language',code)
  for w,h in [(411,900),(800,1280)]:
   t.set_viewport_size({'width':w,'height':h})
   t.click('#example')
   for x,y in [(h,w),(w,h)]:
    t.set_viewport_size({'width':x,'height':y});t.wait_for_timeout(350)
    state=t.evaluate("""()=>{const a=$('age').getBoundingClientRect();return [a.top,a.bottom,innerHeight,document.activeElement.id,$('birth').value]}""")
    if state[0]<0 or state[1]>state[2] or state[3:]!=['age','2000-02-29']:failures.append((code,x,state))
   t.click('#reset')
 print('16 rotations',len(failures),'failures',failures[:2])
 assert not failures and not errors
 b.close()

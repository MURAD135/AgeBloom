"""Historical transitions need sub-minute resolution on the assumed-start and explicit-time paths."""
import sys,os
from pathlib import Path
from playwright.sync_api import sync_playwright
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
checks=[
 ('America/Paramaribo','1935-01-01','00:00:16','00:01'),
 ('Africa/Monrovia','1972-01-07','00:44:30','00:45'),
 ('Asia/Kolkata','1906-01-01','00:08:50','00:09')]
with sync_playwright() as p:
 b=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
 failures=[];seen=0
 for zone,date,expected,valid in checks:
  t=b.new_page(timezone_id=zone,reduced_motion='reduce')
  t.on('pageerror',lambda e:failures.append(['runtime',type(e).__name__]))
  t.goto(url)
  result=t.evaluate("""([date,expected,valid])=>{
    const bad=[],a=$('birth'),c=$('time'),label=$('assumption');
    const start=new Date(date+'T00:00'),actual=[start.getHours(),start.getMinutes(),start.getSeconds()].map(pad).join(':');
    if(actual!==expected)return ['tzdb '+actual];
    for(const method of ['submit','reuse','mode']){
     a.value=date;c.value='';calculate(false);
     if(!birth||+birth!==+start||!label.innerText.includes(expected)||!label.innerText.includes(copy.missingMidnight)
         ||label.innerText.includes(copy.midnight))bad.push(method+'-assumption');
     c.value='00:00';
     if(method==='mode')mode(false);else calculate(method==='reuse');
     if(birth||!$('results').hidden||!$('msg').innerText)bad.push(method+'-invalid');
     c.value=valid;calculate(true);
     if(!birth||birth.getSeconds()!==0||!label.innerText.includes(valid)||label.innerText.includes(copy.estimatedClock))bad.push(method+'-valid')
    }
    return bad
  }""",[date,expected,valid])
  seen+=3
  if result:failures.append([zone,result])
  t.close()
 t=b.new_page(timezone_id='Asia/Baghdad',reduced_motion='reduce')
 t.goto(url)
 t.set_default_timeout(4000)
 t.click('#peopleTab')
 t.fill('#alias','Sample');t.fill('#personDate','2000-02-29');t.click('#savePerson')
 t.wait_for_selector('#list .person');t.click('#single')
 t.fill('#birth','2000-02-29');t.fill('#time','00:00')
 t.click('#form button')
 if not t.evaluate("()=>!$('assumption').innerText.includes(copy.estimatedClock)"):failures.append('explicit midnight')
 t.click('#peopleTab');t.locator('#list .person .actions button').first.click()
 if not t.evaluate("()=>!$('time').value&&$('assumption').innerText.includes(copy.estimatedClock)&&$('assumption').innerText.includes(copy.midnight)"):failures.append('time basis after opening identical birthday')
 t.close()
 b.close()
 print('Sub-minute gaps',seen,'journeys. Issues',failures)
 assert seen==9 and not failures

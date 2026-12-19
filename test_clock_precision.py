"""Show the basis of an elapsed-time estimate. Reject partial, nonexistent and off-step clock input."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
cases=[
 ('America/New_York','2024-11-03','01:30','firstOccurrence','01:30','-04:00'),
 ('Australia/Lord_Howe','2024-04-07','01:45','firstOccurrence','01:45','+11:00'),
 ('America/Sao_Paulo','2018-11-04','','missingMidnight','01:00',''),
 ('America/Sao_Paulo','2018-11-04','00:30','invalid','',''),
 ('Pacific/Apia','2011-12-30','','invalid','',''),
 ('Europe/Berlin','2024-03-31','02:15','invalid','',''),
 ('Asia/Baghdad','2000-02-29','10:50:31','invalid','',''),
 ('Asia/Baghdad','2000-02-29','','estimatedClock','00:00',''),
 ('Asia/Baghdad','2000-02-29','08:30','at','08:30','')]
with sync_playwright() as p:
 b=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ['CHROMIUM_PATH'])
 errors=[];tested=0
 for zone,date,clock,key,display,offset in cases:
  t=b.new_page(viewport={'width':320,'height':640},reduced_motion='reduce',timezone_id=zone)
  t.on('pageerror',lambda e:errors.append(['runtime',type(e).__name__]))
  t.set_default_timeout(4000)
  t.goto(url)
  for lang in t.evaluate('Object.keys(catalog)'):
   t.select_option('#language',lang)
   check=t.evaluate("""([date,clock,key,display,offset])=>{
     $('birth').value=date;$('time').value=clock;calculate(false);
     if(key==='invalid')return !birth&&$('results').hidden&&!!$('msg').textContent;
     const a=$('assumption'),v=a.textContent;
     return !!birth&&!$('results').hidden&&!!copy[key]&&v.includes(copy[key])&&v.includes(display)&&
       (!offset||v.includes('UTC'+offset))&&v.includes(activeZone)&&(!clock?v.includes(copy.estimatedClock):!v.includes(copy.estimatedClock))&&
       document.documentElement.scrollWidth<=innerWidth+1&&a.parentElement.scrollWidth<=a.parentElement.clientWidth+1
   }""",[date,clock,key,display,offset])
   tested+=1
   if not check:errors.append([zone,lang,key])
  t.close()
 print('Clock scenarios',tested,'deviations',len(errors),'first',errors[:4])
 b.close()
 assert tested==153 and not errors

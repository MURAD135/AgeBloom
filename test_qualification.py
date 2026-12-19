"""Independent Gregorian oracle, calendar fixtures, storage and presentation boundaries."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from datetime import date,timedelta
from calendar import monthrange
import random,os,sys,hashlib,base64,re
page=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')
content=page.read_text(encoding='utf8')
script=re.search(r'<script>(.*?)</script>',content,re.S)[1].encode()
assert "'sha256-"+base64.b64encode(hashlib.sha256(script).digest()).decode()+"'" in content
assert "script-src 'unsafe-inline'" not in content
def advance(d,n):
    y,m=divmod(d.year*12+d.month-1+n,12)
    return date(y,m+1,min(d.day,monthrange(y,m+1)[1]))
def oracle(a,z):
    # Search for the last reachable month anniversary without JS Date arithmetic.
    low,high=0,12*(z.year-a.year+1)
    while high-low>1:
        n=(low+high)//2
        if advance(a,n)<=z:low=n
        else:high=n
    return [low//12,low%12,(z-advance(a,low)).days]
randomizer=random.Random(261215)
pairs=[]
for year in range(1800,2101):
    for month in range(1,13):
        d=date(year,month,monthrange(year,month)[1])
        for days in (0,1,28,30,365,366,randomizer.randrange(60000)):
            z=d+timedelta(days)
            pairs.append([d.isoformat(),z.isoformat(),oracle(d,z)])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 for zone in ['Asia/Baghdad','America/New_York','Europe/Berlin','Pacific/Apia']:
  t=b.new_page(timezone_id=zone,viewport={'width':1139,'height':880},reduced_motion='reduce')
  errors=[]
  t.on('pageerror',lambda e:errors.append(str(e)))
  t.on('request',lambda r:errors.append('unexpected network') if r.url.startswith('http') else None)
  t.goto(page.resolve().as_uri())
  t.set_default_timeout(4000)
  ev=t.evaluate
  if zone!='Pacific/Apia':
   diff=ev("""pairs=>pairs.filter(([a,z,want])=>{
    const result=calendar(new Date(a+'T12:00'),new Date(z+'T12:00'));
    return JSON.stringify(result)!==JSON.stringify(want)
   }).slice(0,5)""",pairs)
   print(zone,'Gregorian month-end comparisons',len(pairs),'first differences',diff)
   assert not diff
  assert ev("""()=>{const start=$('fromDay'),end=$('toDay');start.value='2011-12-30';end.value='2011-12-31';durationResult();
    return $('spanDays').textContent.endsWith('1')}""")
  assert ev("""async()=>{const p={id:uid(),date:'2011-12-30',name:'Example'};
   if(!await writeBook([p,{...p,id:uid(),date:'2000-02-29'}],snapshot.rev))return false;
   panel('people');renderPeople();return document.querySelectorAll('.person').length===2}""")
  t.reload();t.click('#peopleTab')
  assert ev('snapshot.people.length===2')
  if zone=='Pacific/Apia':
   assert t.locator('.person button:disabled').count()==1
   assert ev("civil('2011-12-30')===null")
  assert ev("""()=>['2025-02-29','1900-02-29','2000-02-30','2020-13-01','2190-02-10','0000-12-01'].every(s=>!storedDate(s))""")
  t.click('#single');t.fill('#birth','2000-02-29')
  assert t.inner_text('#monthGrid .chosen')=='29'
  assert ev("document.querySelectorAll('#monthGrid span:not(.weekday)').length>=29")
  for lang in ev('Object.keys(catalog)'):
   t.select_option('#language',lang)
   assert ev("""()=>{const v=$('monthTitle').textContent;return v&&$('birth').value==='2000-02-29'&&$('monthGrid').querySelector('.chosen').textContent==='29'&&
     [...document.querySelectorAll('[data-t]')].every(e=>e.textContent.trim()&&e.textContent!=='undefined')&&
     Object.values(catalog[lang]).every(s=>!/[�]/.test(s))}"""),lang
  t.select_option('#language','ar')
  assert ev("""()=>{
   const f=new Intl.DateTimeFormat('en',{calendar:'chinese',numberingSystem:'latn',year:'numeric',month:'numeric',day:'numeric'});
   const fixtures={'1917-03-23':[1917,2,true,1],'1922-06-25':[1922,5,true,1],
    '1954-02-03':[1954,1,false,1],'1955-02-22':[1955,2,false,1],'1987-08-23':[1987,6,true,29],
    '1987-08-24':[1987,7,false,1],'1999-02-15':[1998,12,false,30],'2012-08-17':[2012,7,false,1],
    '2018-11-07':[2018,9,false,30],'2018-11-08':[2018,10,false,1],
    '2027-02-06':[2027,1,false,1],'2030-02-02':[2029,12,false,30],
    '2030-02-03':[2030,1,false,1],'2070-03-12':[2070,2,false,1]};
   return Object.entries(fixtures).every(([date,expected])=>JSON.stringify(chineseParts(new Date(date+'T12:00'),f))===JSON.stringify(expected))
  }""")
  for day,k,anchor in [('2024-02-10','chinese','يوم 1 من الشهر 1'),('2025-01-29','chinese','يوم 1 من الشهر 1'),('2025-07-25','chinese','الشهر 6 الكبيس'),('2024-03-20','persian','1 فروردين 1403'),('2025-03-21','persian','1 فروردين 1404'),('2025-03-01','islamic-umalqura','1 رمضان 1446')]:
   value=ev("([day,k])=>translated(new Date(day+'T12:00'),k)",[day,k])
   assert anchor in value,(day,k,value)
  assert not errors,errors
  t.close()
 print('PASS CSP, civil interval across skipped date, stored record continuity, leap and calendar anchors, 17 language month grid')
 b.close()

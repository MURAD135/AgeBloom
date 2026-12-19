"""Calendar arithmetic is independent from a local sub-day or a missing anniversary."""
from pathlib import Path
from datetime import date,timedelta
from calendar import monthrange
from playwright.sync_api import sync_playwright
import os,sys,random
file=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
def expect(a,b):
    # Construct the last anniversary in the target year, working backwards from December.
    if a>b:a,b=b,a
    for y in (b.year,b.year-1):
        for m in range(12,0,-1):
            if y==0:continue
            anniversary=date(y,m,min(a.day,monthrange(y,m)[1]))
            if anniversary>b:continue
            years,months=divmod((y-a.year)*12+m-a.month,12)
            return [years,months,(b-anniversary).days]
    raise AssertionError()
def scenarios():
    rng=random.Random(17684)
    pairs=[(date(1990,12,30),date(2011,12,31)),(date(1990,12,30),date(2012,1,2)),
           (date(1990,8,21),date(1993,8,22)),(date(1900,12,31),date(1995,1,1)),
           (date(2000,2,29),date(2100,2,28)),(date(1996,2,29),date(2000,2,28))]
    for y in (1800,1844,1899,1900,1904,1918,1941,1969,1970,1993,1994,1999,2000,2010,2011,2012,2023,2024,2025,2026,2099,2100,2399,2400,9997):
        for m in range(1,13):
            stop=monthrange(y,m)[1]
            for day in (1,15,stop-1,stop):
                a=date(y,m,day)
                for offset in (0,1,28,30,31,365,366,rng.randrange(730)):
                    pairs.append((a,a+timedelta(days=offset)))
    return [[a.isoformat(),b.isoformat(),expect(a,b)] for a,b in pairs]
pairs=scenarios()
zones=['Asia/Baghdad','America/New_York','Europe/Berlin','America/Sao_Paulo','Asia/Kathmandu',
       'Australia/Lord_Howe','Pacific/Apia','Pacific/Kwajalein','Pacific/Kiritimati','Pacific/Pago_Pago']
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 errors=[];tested=skipped=0
 for zone in zones:
    t=b.new_page(timezone_id=zone,locale='en-US',reduced_motion='reduce')
    t.set_default_timeout(4500)
    t.on('pageerror',lambda e:errors.append([zone,'runtime']))
    t.goto(file)
    values=t.evaluate("""pairs=>{
      const bad=[];let skip=0;
      for(const [a,b,expected] of pairs){
        const from=new Date(a+'T12:00'),until=new Date(b+'T12:00');
        if(iso(from)!==a||iso(until)!==b){
          // Missing local endpoints cannot be chosen as a local birthday.
          // An existing record from another zone must still be readable.
          for(const [label,x] of [[a,from],[b,until]]){
            if(iso(x)!==label&&(!storedDate(label,true)||civil(label)!==null))bad.push(['absent',label])
          }
          skip++;continue
        }
        const actual=calendar(from,until);
        if(actual.some((v,i)=>v!==expected[i]))bad.push([a,b,expected,actual]);
      }
      return [bad.length,bad.slice(0,3),skip]
    }""",pairs)
    if values[0]:errors.append([zone,*values[:2]])
    skipped+=values[2];tested+=len(pairs)-values[2]
    t.close()
 t=b.new_page(timezone_id='Asia/Baghdad',locale='en-US',reduced_motion='reduce')
 t.goto(file);t.click('#durationTab')
 ranges=[('0001-01-01','0001-01-01'),('0001-01-01','0099-12-31'),('0099-12-31','0100-01-31'),
    ('0001-01-01','9999-12-31'),('9999-12-31','9999-12-31'),('9999-01-31','9999-12-31'),
    ('2000-02-29','2100-02-28'),('1900-01-31','1900-02-28'),('2000-01-31','2000-02-29'),
    ('2011-12-29','2011-12-31'),('2025-05-31','2025-06-30'),('2024-02-29','2024-02-29')]
 labels=[]
 for a,bdate in ranges:
  left,right=date.fromisoformat(a),date.fromisoformat(bdate)
  for inc in [False,True]:
   total=(right-left).days+int(inc)
   if right==date.max and inc:
    value=[[9999,0,0],[0,0,1],[0,11,1]][[date.min,date.max,date(9999,1,31)].index(left)]
   else:value=expect(left,right+timedelta(days=int(inc)))
   for start,end in [(a,bdate),(bdate,a)]:labels.append([start,end,inc,total,value])
 bad=t.evaluate("""rows=>rows.filter(([start,end,inc,total,want])=>{
     $('fromDay').value=start;$('toDay').value=end;$('inclusive').checked=inc;durationResult();
     return $('period').hidden||$('spanDays').innerText!==copy.elapsed+' · '+num(total)
       ||$('spanAge').innerText!==(total?phrase(want):quantity(0,'day'))
       ||$('spanWeeks').innerText!==quantity(Math.floor(total/7),'week')+' + '+quantity(total%7,'day')
    })""",labels)
 if bad:errors.append(['range',bad[:3]])
 if not t.evaluate("""()=>['','0000-01-01','1900-02-29','2024-02-30','2024-04-31','10000-01-01'].every(bad=>{
    $('fromDay').value=bad;durationResult();return $('period').hidden})"""):errors.append(['invalid range'])
 print('Checked anniversary pairs',tested,'absent local endpoints checked separately',skipped,'zones',len(zones),'inclusive/reverse ranges',len(labels))
 print('Deviations',errors)
 b.close()
 assert not errors

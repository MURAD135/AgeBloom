"""First calculation, live clock and private card resource bounds. No timing assumptions."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    for zone in ['Asia/Baghdad','America/New_York','Asia/Kathmandu','Pacific/Apia']:
        page=browser.new_page(viewport={'width':393,'height':638},offline=True,timezone_id=zone)
        page.on('pageerror',lambda e:errors.append(('runtime',type(e).__name__)))
        page.on('request',lambda r:errors.append(('network',r.resource_type)) if r.url.startswith('http') else None)
        page.clock.set_fixed_time('2026-12-28T08:22:13Z')
        page.add_init_script("""{
          const read=Intl.DateTimeFormat.prototype.formatToParts,context=HTMLCanvasElement.prototype.getContext;
          window.cost={lunar:0,dates:0,canvas:0};
          Intl.DateTimeFormat.prototype.formatToParts=function(...args){
            if(this.resolvedOptions().calendar==='islamic-umalqura')cost.lunar++;
            return read.apply(this,args)
          };
          HTMLCanvasElement.prototype.getContext=function(...args){
            if(this.id==='art')cost.canvas++;
            return context.apply(this,args)
          };
        }""")
        page.goto(url)
        result=page.evaluate("""async()=>{
          cost.lunar=0;
          $('example').click();
          const lunar=cost.lunar,initial=$('age').textContent,source=Date;
          const screen=()=>['age','bar','percent','yearStart','yearEnd','lunarAge','born','birthday','count','grid'].map(id=>$(id).textContent);
          const before=screen();
          window.Date=new Proxy(source,{construct(t,a){cost.dates++;return Reflect.construct(t,a)}});
          try{for(let i=0;i<120;i++)tick()}finally{window.Date=source}
          const steady=JSON.stringify(before)===JSON.stringify(screen());
          $('reset').click();
          const lazy=cost.canvas===0;
          $('example').click();$('makeCard').click();
          const full=canvas.width===1080&&canvas.height===1080&&canvas.toDataURL().length>30000;
          $('withName').click();$('cardName').value='Test';drawCard();
          const close=new Promise(resolve=>$('cardBox').addEventListener('close',resolve,{once:true}));
          $('cardBox').close();await close;
          const blank=canvas.width*canvas.height===0&&!$('cardName').value&&!$('withName').checked&&!$('withDate').checked;
          $('makeCard').click();
          const restored=canvas.width===1080&&canvas.height===1080&&canvas.toDataURL().length>30000;
          return {lunar,dates:cost.dates,lazy,steady,full,blank,restored,valid:!!initial&&initial===$('age').textContent}
        }""")
        print(zone,result)
        for field in ['lazy','steady','full','blank','restored','valid']:
            if not result[field]:errors.append((zone,field))
        if result['lunar']>20:errors.append((zone,'lunar',result['lunar']))
        if result['dates']>240:errors.append((zone,'dates',result['dates']))
        blocked=page.evaluate("""()=>{
          canvas.getContext=()=>null;
          drawCard();
          return $('cardStatus').textContent===copy.failed&&$('download').disabled&&$('share').disabled
        }""")
        if not blocked:errors.append((zone,'unavailable card'))
        page.close()
    browser.close()
assert not errors,errors

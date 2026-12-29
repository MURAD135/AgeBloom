"""Check real elapsed seconds, expiry, language and text-node reuse with a local synthetic clock."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], chromium_sandbox=True)
    t=b.new_page(offline=True,timezone_id='Asia/Baghdad',viewport={'width':393,'height':790})
    errors=[]
    t.on('request',lambda r:errors.append('network') if r.url.startswith('http') else None)
    t.on('pageerror',lambda e:errors.append(type(e).__name__))
    t.goto(Path(__file__).resolve().with_name('index.html').as_uri())
    summary=t.evaluate("""()=>{
      const Original=Date,quantityBefore=quantity;
      const initial=Original.parse('2026-12-29T23:55:00+03:00');
      let instant=initial,days=0;
      window.Date=class extends Original {
        constructor(...args){super(...(args.length?args:[instant]))}
        static now(){return instant}
      };
      const result={locales:0,frames:0,values:0,replaced:0,removed:0,days:0,progress:0,boundaries:0,reset:0};
      const delta=Original.parse('2026-12-31T00:00:00+03:00');
      const start=Original.parse('2000-12-31T00:00:00+03:00');
      const watch=new MutationObserver(()=>{});
      try{
       for(const code of Object.keys(catalog)){
        instant=initial;
        $('reset').click();$('language').value=code;refreshLanguage();
        $('birth').value='2000-12-31';$('time').value='00:00';calculate(true);
        const live=[...cells,$('count'),$('percent')],nodes=live.map(el=>el.firstChild);
        for(const el of live)watch.observe(el,{childList:true});
        quantity=(n,unit)=>{if(unit==='day')days++;return quantityBefore(n,unit)};
        result.locales++;
        for(let i=1;i<=180;i++){
         instant=initial+(i===173?12:i)*1000;
         tick();
         const elapsed=Math.floor((instant-start)/1000),left=Math.ceil((delta-instant)/1000);
         const check=[311,Math.floor(elapsed/604800),Math.floor(elapsed/86400),Math.floor(elapsed/3600),Math.floor(elapsed/60),elapsed];
         const label=(L?L.left+' ':'المتبقي ')+quantityBefore(Math.floor(left/86400),'day')+' • '+new Original(left*1000).toISOString().slice(11,19);
         if(cells.some((n,j)=>n.textContent!==num(check[j]))||$('count').textContent!==label)result.values++;
         if(live.some((e,j)=>!nodes[j]||e.firstChild!==nodes[j]))result.replaced++;
         const ratio=(instant-Original.parse('2025-12-31T00:00:00+03:00'))/(365*86400000);
         const percent=(Math.floor(1000*ratio)/10)+'%';
         if($('bar').value!==Math.floor(1000*ratio)/1000||$('percent').textContent!==percent||
          !$('bar').getAttribute('aria-valuetext').startsWith(percent+' · '))result.progress++;
         result.frames++;
        }
        for(const m of watch.takeRecords())result.removed+=m.removedNodes.length;
        watch.disconnect();
        quantity=quantityBefore;
        instant=Original.parse('2026-12-30T00:00:01+03:00');tick();
        if(!($('count').textContent.endsWith(quantity(0,'day')+' • 23:59:59')&&stamp==='2026-12-30'))result.boundaries++;
        instant=delta;tick();
        if(!($('count').textContent.includes(L?L.happy:'اليوم عيد ميلادك!')&&$('yearStart').dateTime==='2026-12-31'&&
            $('yearEnd').dateTime==='2027-12-31'&&cells[0].textContent===num(312)))result.boundaries++;
        $('reset').click();
        if(clockBasis||birth||live.some(e=>e.textContent))result.reset++
       }
      }finally{window.Date=Original;quantity=quantityBefore;watch.disconnect()}
      result.days=days;
      return result
    }""")
    b.close()
print("Clock reading and retained nodes",summary,"runtime",errors)
assert not errors and summary==dict(locales=17,frames=3060,values=0,replaced=0,removed=0,days=0,progress=0,boundaries=0,reset=0)

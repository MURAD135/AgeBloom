"""Simulate text-only enlargement without changing the tested page's layout rules.
This supplements real Android font-size tests. It does not simulate TalkBack.
"""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SCALE_TEXT = """factor=>{
 const nodes=[document.body,...document.querySelectorAll('main *,dialog *')];
 const base=nodes.map(el=>parseFloat(getComputedStyle(el).fontSize));
 nodes.forEach((el,i)=>el.style.fontSize=(base[i]*factor)+'px');
}"""
MEASURE = """()=>{
 const failures=[];
 const el=id=>document.getElementById(id);
 const box=e=>e.getBoundingClientRect();
 const oneLine=(e,word)=>{
   const cursor=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);
   let next;
   while((next=cursor.nextNode())){
     const offset=next.data.indexOf(word);
     if(offset<0)continue;
     const r=document.createRange();
     r.setStart(next,offset);r.setEnd(next,offset+word.length);
     return new Set([...r.getClientRects()].filter(x=>x.width).map(x=>Math.round(x.top))).size===1;
   }
   return false;
 };
 function needs(e,text){
   const styled=getComputedStyle(e);
   const proof=document.createElement('span');
   proof.style.cssText='position:fixed;left:0;top:0;visibility:hidden;white-space:nowrap';
   for(const f of ['fontFamily','fontSize','fontWeight','letterSpacing'])proof.style[f]=styled[f];
   proof.textContent=text;
   document.body.appendChild(proof);
   const width=box(proof).width;
   proof.remove();
   return Math.ceil(width+parseFloat(styled.paddingLeft)+parseFloat(styled.paddingRight));
 }
 if(!oneLine(el('aboutOpen'),'AgeBloom'))failures.push('split brand');
 if(el('language').clientWidth < needs(el('language'),el('language').selectedOptions[0].text)+12)
   failures.push('language clipped');
 // A native Android select can ellipsize even if Chromium reports enough text width.
 if(innerWidth<=354&&document.documentElement.lang==='en'&&parseFloat(getComputedStyle(el('language')).fontSize)>=26&&
    box(el('language')).width < needs(el('language'),'00000000'))
   failures.push('short control at 2x');
 if(document.documentElement.lang==='en'){
   if(!oneLine(el('gregOpen'),'Gregorian'))failures.push('split Gregorian');
   if(!oneLine(el('paletteOpen'),'Appearance'))failures.push('split Appearance');
 }
 if(!oneLine(el('percent'),el('percent').textContent))failures.push('split percent');
 if(box(el('birth')).width<needs(el('birth'),'02/29/2000')+16)failures.push('date space');
 if(box(el('time')).width<needs(el('time'),'08:30 AM')+16)failures.push('time space');
 for(const id of ['aboutOpen','theme','language','birth','time','hijriOpen','gregOpen','typeDate','percent','example']){
   const e=el(id),b=box(e);
   if(b.left<-.5||b.right>innerWidth+.5||b.width<1||b.height<1)failures.push(id+' bounds');
   if(['language','theme','typeDate','gregOpen','hijriOpen','example'].includes(id)&&b.height<47.5)
     failures.push(id+' target');
 }
 if(document.documentElement.scrollWidth>innerWidth+1)failures.push('page overflow');
 return failures;
}"""

with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), chromium_sandbox=True)
    failures, problems = [], []
    checks = 0
    for width, height in ((320, 700), (360, 704), (393, 760), (810, 1024), (1180, 820)):
        tab = browser.new_page(viewport=dict(width=width, height=height), reduced_motion="reduce",
                               timezone_id="Asia/Baghdad", locale="en-US")
        tab.set_default_timeout(4500)
        tab.on("pageerror", lambda _: problems.append("runtime"))
        tab.on("request", lambda r: problems.append("network") if r.url.startswith("http") else None)
        for language in ("ar", "en", "de", "ckb"):
            for scale in (1, 2):
                tab.goto((ROOT / "index.html").as_uri())
                tab.select_option("#language", language)
                tab.click("#example")
                tab.wait_for_selector("#percent")
                if scale != 1:
                    tab.evaluate(SCALE_TEXT, scale)
                issues = tab.evaluate(MEASURE)
                if issues:
                    failures.append((width, language, scale, issues))
                tab.focus("#editDate")
                tab.keyboard.press("Enter")
                assert tab.evaluate("document.activeElement.id==='birth'")
                assert tab.input_value("#birth") == "2000-02-29"
                for trigger, field, year in (("typeDate", "yyyy", "2000"), ("hijriOpen", "hYear", "1446")):
                    tab.focus("#" + trigger)
                    tab.keyboard.press("Enter")
                    tab.fill("#" + field, year)
                    if not tab.evaluate("""field=>{
                        const input=document.getElementById(field);
                        const modal=input.closest('dialog');
                        return modal.open&&input.scrollWidth<=input.clientWidth+1&&
                              modal.scrollWidth<=modal.clientWidth+1&&input.value.length===4;
                    }""", field):
                        failures.append((width, language, scale, field, "four-digit year clipped"))
                    tab.keyboard.press("Escape")
                checks += 1
        tab.close()
    browser.close()
    print("Text-only reflow", checks, "cases", len(failures), "failures", failures[:8], problems[:3])
    assert checks == 40 and not failures and not problems

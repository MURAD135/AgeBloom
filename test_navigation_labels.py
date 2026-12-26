"""At normal and large type, labels may wrap between words but must stay legible."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from collections import Counter
import os,sys
root=Path(__file__).resolve().parent
doc=Path(sys.argv[1]) if len(sys.argv)>1 else root/'index.html'
def check(page):
 rows=[]
 for w in (320,360,390,430,680,820):
  page.set_viewport_size({'width':w,'height':710})
  for lang in page.evaluate("Object.keys(catalog)"):
   page.select_option('#language',lang)
   for factor in (1,2):
    row=page.evaluate(r"""factor=>{
     const buttons=Array.from(document.querySelectorAll('.modes button'));
     const sizes=buttons.map(b=>parseFloat(getComputedStyle(b).fontSize));
     if(factor>1)buttons.forEach((b,i)=>b.style.fontSize=(sizes[i]*factor)+'px');
     const cuts=[],tops=[],widths=[],clips=[];
     for(const b of buttons){
      const box=b.getBoundingClientRect();
      tops.push(Math.round(box.top));widths.push(Math.round(box.width));
      if(box.left<-.5||box.right>innerWidth+.5||box.width<48||b.scrollWidth>b.clientWidth+1)clips.push(b.id);
      for(const n of b.childNodes)if(n.nodeType===3)for(const m of n.data.matchAll(/[\p{L}\p{M}]+/gu)){
       const r=new Range();r.setStart(n,m.index);r.setEnd(n,m.index+m[0].length);
       if(new Set([...r.getClientRects()].filter(b=>b.width>.25).map(r=>Math.round(r.top))).size>1)cuts.push(b.id)
      }
     }
     const v={lang:document.documentElement.lang,cuts,tops,widths,clips,overflow:document.documentElement.scrollWidth-innerWidth};
     buttons.forEach(b=>b.style.removeProperty('font-size'));
     return v
    }""",factor)
    rows.append(dict(w=w,scale=factor,**row))

 for k in (1,2):
  q=[r for r in rows if r['scale']==k]
  cuts=[r for r in q if r['cuts']]
  clip=[r for r in q if r['clips'] or r['overflow']>0]
  wrap=[r for r in q if len(set(r['tops']))>1]
  print("Navigation",k,"layouts",len(q),"split words",len(cuts),Counter(r['lang'] for r in cuts),"clipped controls",len(clip),"wrapped rows",len(wrap),flush=True)
 assert len(rows)==204
 assert all(not r['clips'] and not r['cuts'] and r['overflow']<=0 for r in rows)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 page=b.new_page(viewport={'width':390,'height':844},offline=True,reduced_motion='reduce')
 page.goto(doc.resolve().as_uri())
 check(page)
 b.close()

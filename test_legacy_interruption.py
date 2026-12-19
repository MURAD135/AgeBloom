"""Use a stale revision only for a byte-stable, complete legacy copy of the same verified rows."""
from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright
origin='https://appassets.androidplatform.net/'
file=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 t=b.new_page(viewport={'width':393,'height':670})
 t.route('**/*',lambda route:route.fulfill(path=file,content_type='text/html; charset=utf-8') if route.request.url==origin else route.abort())
 t.goto(origin)
 out=t.evaluate("""()=>{
 const out={};
 const p={id:uid(),date:'1994-01-01',name:'A',alert:{ahead:1,time:'07:50'}},
       q={id:uid(),date:'2008-01-30',name:'B'},
       base={version:1,rev:uid(),people:[p,q]},read=()=>localStorage.getItem(storeKey);
 const newer={...base,rev:uid()},changed={version:1,rev:uid(),people:[q,{name:'C',date:'2001-07-03',id:uid()}]};
 const stage=(raw,reference=newer)=>{
   localStorage.setItem(storeKey,raw);legacyCache=true;compatibilityWarning=false;
   updateLegacy(reference)
 };
 const original=JSON.stringify(base);
 stage(original);
 out.noStartupWrite=!compatibilityWarning&&read()===original;
 updateLegacy(changed,newer);
 out.safeCommit=!compatibilityWarning&&read()===JSON.stringify({version:1,rev:changed.rev,people:[q]});
 const reject=(key,raw)=>{
    stage(raw);
    const warn=compatibilityWarning&&read()===raw;
    updateLegacy(changed,newer);
    out[key]=warn&&compatibilityWarning&&read()===raw
 };
 reject('badName',JSON.stringify({...base,people:[{...p,name:'Changed'},q]}));
 reject('badDate',JSON.stringify({...base,people:[{...p,date:'1993-01-01'},q]}));
 reject('badId',JSON.stringify({...base,people:[{...p,id:uid()},q]}));
 reject('badAlert',JSON.stringify({...base,people:[{...p,alert:{ahead:1,time:'07:51'}},q]}));
 reject('changedAlertSameRev',JSON.stringify({...newer,people:[{...p,alert:{ahead:0,time:'07:50'}},q]}));
 reject('olderSubset',JSON.stringify({...base,people:[p]}));
 reject('unknown',JSON.stringify({...base,extra:true}));
 reject('unknownRow',JSON.stringify({...base,people:[{...p,extra:true},q]}));
 reject('unknownAlert',JSON.stringify({...base,people:[{...p,alert:{...p.alert,extra:true}},q]}));
 reject('badRevision',JSON.stringify({...base,rev:'unexpected'}));
 reject('duplicatedProperty',original.replace('"name":"A"','"name":"previous","name":"A"'));
 reject('reordered',JSON.stringify({...base,people:[q,p]}));
 reject('broken','not JSON');
 for(const [key,extra] of [['unknownReferenceRow',{...p,other:'local'}],['unknownReferenceAlert',{...p,alert:{...p.alert,other:'local'}}]]){
   const extended={...base,people:[extra,q]};
   stage(original,extended);
   const warned=compatibilityWarning;
   updateLegacy({...extended,rev:uid()},extended);
   out[key]=warned&&compatibilityWarning&&read()===original
 }
 stage(original,base);
 updateLegacy({...base,rev:uid(),people:[{...p,extra:'private'},q]},base);
 out.unrelatedNewField=compatibilityWarning&&read()===original;
 stage(JSON.stringify({...newer,people:[q]}));
 out.knownSubset=!compatibilityWarning;
 updateLegacy(changed,newer);
 out.noExpansion=!compatibilityWarning&&JSON.parse(read()).people.length===1&&JSON.parse(read()).people[0].id===q.id;
 stage(original);
 const save=Storage.prototype.setItem;
 Storage.prototype.setItem=function(){throw Error('Quota')};
 try{updateLegacy(changed,newer)}finally{Storage.prototype.setItem=save}
 out.failureShown=compatibilityWarning&&read()===original;
 return out
 }""")
 print('Revision-only and conflict checks',len(out),'failures',[k for k,v in out.items() if not v])
 b.close()
 assert len(out)==21 and all(out.values())

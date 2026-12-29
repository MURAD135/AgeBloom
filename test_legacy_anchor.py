"""An interrupted append may only reuse the exact, independently confirmed old prefix.
The mock returns native acknowledgements. Real SQLite and process checks run on Android."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
url='https://appassets.androidplatform.net/'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    t=b.new_page(offline=True,viewport={'width':393,'height':680})
    errors=[]
    t.route('**/*',lambda r:r.fulfill(path=Path(__file__).with_name('index.html'),content_type='text/html; charset=utf-8') if r.request.url==url else r.abort())
    t.on('pageerror',lambda e:errors.append(type(e).__name__))
    t.goto(url)
    outcome=t.evaluate("""async()=>{
     const test={},copyOf=o=>JSON.parse(JSON.stringify(o)),read=()=>localStorage.getItem(storeKey);
     const a={id:uid(),name:'Example A',date:'2000-02-29',alert:{ahead:1,time:'08:00'}};
     const p={id:uid(),name:'Example B',date:'2004-03-03'},added={id:uid(),name:'Added',date:'2006-07-08'};
     const original={version:1,rev:uid(),people:[a,p]}, raw=JSON.stringify(original);
     const next={version:1,rev:uid(),people:[a,p,added]},link=next.rev+'/'+original.rev+'/2';
     let writes=0;
     const setter=Storage.prototype.setItem;
     Storage.prototype.setItem=function(k,v){if(k===storeKey)writes++;return setter.call(this,k,v)};
     const stage=(data,book,anchor)=>{
       setter.call(localStorage,storeKey,data);writes=0;
       readyBook({book:copyOf(book),options:{language:'ar'},legacyAnchor:anchor});
       return bookReady&&snapshot.rev===book.rev&&writes===0&&read()===data
     };
     test.noWitness=stage(raw,next,null)&&compatibilityWarning;
     test.uninterruptedPrefix=stage(raw,next,link)&&!compatibilityWarning;
     const reject=(key,s,b=next,w=link)=>{
       const data=typeof s==='string'?s:JSON.stringify(s);
       test[key]=stage(data,b,w)&&compatibilityWarning
     };
     reject('wrongTarget',raw,next,uid()+link.slice(32));
     reject('wrongSource',raw,next,next.rev+'/'+uid()+'/2');
     reject('count',raw,next,next.rev+'/'+original.rev+'/1');
     reject('malformed',raw,next,link+'x');
     reject('notText',raw,next,[link]);
     reject('leadingZero',raw,next,link.slice(0,-1)+'02');
     reject('otherSource',{...original,rev:uid()});
     reject('missingPerson',{...original,people:[a]});
     reject('wrongOrder',{...original,people:[p,a]});
     reject('otherName',{...original,people:[{...a,name:'Other'},p]});
     reject('dateChange',{...original,people:[{...a,date:'2000-03-01'},p]});
     reject('alertChange',{...original,people:[{...a,alert:{ahead:0,time:'08:00'}},p]});
     reject('removedAlert',{...original,people:[{id:a.id,date:a.date,name:a.name},p]});
     reject('unknown',{...original,unknown:true});
     reject('unknownPerson',{...original,people:[a,{...p,x:true}]});
     reject('unknownTarget',raw,{...next,unknown:true});
     reject('unknownAlert',{...original,people:[{...a,alert:{...a.alert,extra:true}},p]});
     reject('duplicate',raw.replace('"name":"Example A"','"name":"Other","name":"Example A"'));
     reject('differentLiveOrder',raw,{...next,people:[added,a,p]});
     reject('partial',raw.slice(0,-3));
     reject('oddSerialization',raw+' ');
     reject('floatAlert',raw.replace('"ahead":1','"ahead":1.0'));
     reject('coercibleTime',{...original,people:[{...a,alert:{ahead:1,time:['08:00']}},p]});
     const q=new MessageChannel(),saved=[];
     let accept=true;
     q.port1.onmessage=e=>{
       const m=JSON.parse(e.data);
       if(m.type==='readBook')q.port1.postMessage(JSON.stringify({type:'book',payload:{book:original,options:{}}}));
       if(m.type==='writeBook'){
         const d=m.payload;saved.push(d);
         const proof=accept&&d.legacyBasis?d.next.rev+d.legacyBasis.slice(32):null;
         q.port1.postMessage(JSON.stringify({type:'committed',payload:d.next.rev,legacyAnchor:proof}))
       }
     };
     dispatchEvent(new MessageEvent('message',{data:'AgeBloom/1',ports:[q.port2]}));
     for(let i=0;i<100&&!nativePort;i++)await new Promise(r=>setTimeout(r,15));
     await new Promise(r=>setTimeout(r,50));
     stage(raw,original,null);
     test.append=await writeBook([a,p,added],snapshot.rev)&&!compatibilityWarning&&read()===raw&&writes===0;
     test.metadata=saved.at(-1)?.legacyBasis===original.rev+'/'+original.rev+'/2';
     const after=copyOf(snapshot),anchor=after.rev+'/'+original.rev+'/2';
     test.reopen=stage(raw,after,anchor)&&!compatibilityWarning;
     test.again=await writeBook([...snapshot.people,{...added,id:uid()}],snapshot.rev)&&!compatibilityWarning&&writes===0&&read()===raw&&saved.at(-1)?.legacyBasis===anchor;
     test.delete=await writeBook(snapshot.people.slice(1),snapshot.rev)&&!compatibilityWarning&&JSON.parse(read()).people.length===1&&JSON.parse(read()).people[0].id===p.id&&!saved.at(-1).legacyBasis;
     stage(raw,after,anchor);
     test.replace=await writeBook([a],snapshot.rev,true)&&!compatibilityWarning&&JSON.parse(read()).people.length===0&&!saved.at(-1).legacyBasis;
     stage(raw,next,undefined);
     test.notRetroactive=await writeBook([...snapshot.people,{...p,id:uid()}],snapshot.rev)&&compatibilityWarning&&read()===raw&&!writes&&!saved.at(-1).legacyBasis;
     stage(raw,original,null);accept=false;
     test.noFalseConfirmation=await writeBook([a,p,added],snapshot.rev)&&JSON.parse(read()).rev===snapshot.rev&&JSON.parse(read()).people.length===2&&writes===1;
     stage(raw,original,null);accept=true;
     test.altered=await writeBook([{...a,name:'Edited'},p,added],snapshot.rev)&&!saved.at(-1).legacyBasis&&JSON.parse(read()).people[0].name==='Edited';
     Storage.prototype.setItem=setter;
     return test
    }""")
    failed=[k for k,val in outcome.items() if val is not True]
    print('Verified compatibility generations',len(outcome),'failed',failed,'runtime errors',errors)
    b.close()
    assert len(outcome)==34 and not failed and not errors

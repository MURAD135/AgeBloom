"""Privacy, clock rollback, contention and render churn regressions. Synthetic only."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 t=b.new_page(timezone_id='Asia/Baghdad')
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.goto((Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri())
 t.set_default_timeout(5000)
 checks=t.evaluate("""async()=>{
 const r={}; panel('people');
 const one={id:uid(),name:'Sample',date:iso(new Date())};
 if(!await writeBook([one],snapshot.rev))throw Error('seed');
 const saved=localStorage.getItem(storeKey),before=Date.now;
 Date.now=()=>before()-4*day;
 try{webBook=webBytes=snapshot=null;loadPeople();r.clock=!!snapshot&&snapshot.people.length===1&&storedDate(one.date)===false}
 finally{Date.now=before;loadPeople()}
 const clockFile=await pack(snapshot,'TestClockOnly123');
 try{
  Date.now=()=>before()-4*day;
  await unpack(clockFile,'TestClockOnly123');r.future=false
 }catch(e){r.future=e.message==='clock'}finally{Date.now=before}
 r.corrected=(await unpack(clockFile,'TestClockOnly123')).length===1;
 const keep=saveBlob;let count=0;
 saveBlob=()=>count++;
 $('backupOpen').click();
 const pw='TestOnlyBackupPhrase';
 try{
  $('pass').value=pw;
  localStorage.setItem(storeKey,JSON.stringify({...snapshot,rev:uid(),people:[]}));
  await $('exportBook').onclick();
  r.stale=count===0&&!!$('vaultStatus').textContent&&$('pass').value==='';
  localStorage.setItem(storeKey,saved);
  $('pass').value=pw;
  const pending=$('exportBook').onclick();
  localStorage.setItem(storeKey,JSON.stringify({...snapshot,rev:uid(),people:[]}));
  await pending;
  r.during=count===0&&!!$('vaultStatus').textContent;
  localStorage.setItem(storeKey,saved);
  const oldCount=count;
  $('pass').value=pw;await $('exportBook').onclick();
  r.valid=count===oldCount+1;
 }finally{saveBlob=keep;$('vault').close();localStorage.setItem(storeKey,saved)}
 panel('people');const row=$('list').firstChild;mode(false);$('example').click();
 const first=$('timeline').firstChild;
 for(let i=0;i<12;i++){panel('people');mode(false);$('example').click();bloomBack()}
 r.listReuse=row===$('list').firstChild;
 r.resultReuse=!!first&&first===$('timeline').firstChild;
 panel('people');const id=snapshot.people[0].id;
 r.invalidation=await writeBook([{...one,id,name:'Updated'}],snapshot.rev)&&$('list').textContent.includes('Updated');
 editing=id;editingRevision='prior';$('alias').value='Stale';$('personDate').value='2000-02-29';
 const rev=snapshot.rev;
 await $('personForm').onsubmit({preventDefault(){}});
 r.editor=snapshot.rev===rev&&snapshot.people[0].name==='Updated';
 resetEditor();
 return r
}""")
 print(checks,errors)
 assert all(checks.values()) and not errors
 b.close()

"""Delayed close events must not change a subsequently opened dialog."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os,sys
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 p=b.new_page(reduced_motion='reduce')
 issues=[]
 p.on('pageerror',lambda e:issues.append(type(e).__name__))
 p.goto(url)
 result=p.evaluate("""async()=>{
  const r={};
  async function exercise(id,open,modify,verify){
    const el=$(id),closed=()=>new Promise(resolve=>el.addEventListener('close',resolve,{once:true}));
    open();
    const first=closed();el.close();open();modify();await first;
    r[id]=el.open&&verify();
    const second=closed();el.close();await second
  }
  $('example').click();
  await exercise('entry',()=>$('typeDate').click(),()=>{$('dd').value='08'},()=>$('dd').value==='08');
  await exercise('lunarDialog',()=>$('hijriOpen').click(),()=>{$('hDay').value='12'},()=>$('hDay').value==='12');
  await exercise('cardBox',()=>$('makeCard').click(),()=>{$('withName').click();$('cardName').value='Test'},()=>$('withName').checked&&$('cardName').value==='Test');
  await exercise('about',()=>$('aboutOpen').click(),()=>{$('policy').open=true},()=>$('policy').open);
  $('peopleTab').click();
  const code=uid();
  await exercise('vault',()=>$('backupOpen').click(),()=>{$('pass').value=code},()=>$('pass').value===code);
  if(!await writeBook([{name:'Fixture',id:uid(),date:'2000-01-01'}],snapshot.rev))throw Error('fixture');
  await exercise('confirmDelete',()=>document.querySelector('.person button:last-child').click(),()=>{},()=>removing?.id===snapshot.people[0].id&&$('deleting').textContent.includes('Fixture'));
  r.after=!$('pass').value&&!$('cardName').value&&!$('deleting').textContent&&!removing&&!$('hDay').value;
  return r
 }""")
 print('Dialog results',result,issues)
 b.close()
 assert not issues and all(result.values())

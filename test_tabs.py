"""A deletion in another tab supersedes views and confirmations, not an unrelated draft."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
url=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('index.html')).resolve().as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
 ctx=b.new_context(reduced_motion='reduce')
 failures=[]
 for scenario in ['about','editor','otherDraft','confirmation','image','independent','backup',
                  'entry','independentEntry','replaced','replacedDraft','replacedOther','replacedImage']:
  a=ctx.new_page();a.set_default_timeout(4000);a.goto(url)
  a.on('pageerror',lambda e:failures.append([scenario,type(e).__name__]))
  a.evaluate("""async()=>{
   const rows=['RetiredTag','KeptTag'].map(name=>({id:uid(),name,date:'2002-05-01'}));
   if(!await writeBook(rows,snapshot.rev,true))throw Error('init');
   panel('people');
   window.changes=0;window.addEventListener('storage',e=>{if(e.key===storeKey)changes++});
  }""")
  other=ctx.new_page();other.goto(url)
  selected=a.locator('.person').filter(has_text='RetiredTag')
  if scenario=='about':a.click('#aboutOpen')
  if scenario in ('editor','replaced','replacedDraft'):selected.locator('button').nth(1).click()
  if scenario=='replacedDraft':a.fill('#alias','NameBeforeChange')
  if scenario in ('otherDraft','replacedOther'):
   a.locator('.person').filter(has_text='KeptTag').locator('button').nth(1).click()
   a.fill('#alias','PendingOther')
  if scenario=='confirmation':selected.locator('button').last.click()
  if scenario in ('image','replacedImage'):
   selected.locator('button').first.click()
   a.click('#makeCard')
  if scenario=='entry':
   selected.locator('button').first.click();a.click('#typeDate')
   assert a.input_value('#yyyy')=='2002'
  if scenario=='independentEntry':
   a.click('#single');a.fill('#birth','2002-05-01');a.click('#typeDate')
   assert a.input_value('#yyyy')=='2002'
  if scenario=='independent':
   a.click('#single');a.fill('#birth','2002-05-01')
  if scenario=='backup':
   a.click('#backupOpen')
   a.evaluate("""async()=>{
    const code=uid();$('pass').value=code;
    await previewBook(await pack(snapshot,code));$('replace').click()
   }""")
   assert a.is_visible('#restoreCheck')
  replacement=scenario.startswith('replaced')
  if replacement:
   assert other.evaluate("writeBook(snapshot.people.map(x=>x.name==='RetiredTag'?{...x,name:'NewTag',date:'1999-02-01'}:x),snapshot.rev,true)")
  else:assert other.evaluate("writeBook(snapshot.people.filter(x=>x.name!=='RetiredTag'),snapshot.rev)")
  a.wait_for_function("()=>changes>0")
  if scenario=='about':a.keyboard.press('Escape')
  if not a.evaluate("""n=>snapshot?.people.length===n&&!$('list').textContent.includes('RetiredTag')&&
    !$('deleting').textContent.includes('RetiredTag')&&!$('names').textContent.includes('RetiredTag')""",2 if replacement else 1):
   failures.append([scenario,'old view remained'])
  if scenario=='confirmation' and a.is_visible('#confirmDelete'):failures.append([scenario,'stale delete'])
  if scenario in ('editor','replaced','replacedDraft') and (a.input_value('#alias') or a.input_value('#personDate')):
   failures.append([scenario,'orphaned editor'])
  if scenario in ('otherDraft','replacedOther') and a.input_value('#alias')!='PendingOther':failures.append([scenario,'draft erased'])
  if scenario=='backup' and (a.is_visible('#restoreCheck') or a.evaluate('!!pendingRestore')):failures.append([scenario,'stale import'])
  if scenario in ('image','replacedImage') and not a.evaluate("""()=>!$('cardBox').open&&!$('birth').value&&!$('born').textContent&&!birth"""):
   failures.append([scenario,'linked date remained'])
  if scenario=='independent' and a.input_value('#birth')!='2002-05-01':failures.append([scenario,'independent input erased'])
  if scenario=='entry' and not a.evaluate("""()=>!$('entry').open&&!$('dd').value&&!$('mm').value&&!$('yyyy').value"""):
   failures.append([scenario,'linked date entry remained'])
  if scenario=='independentEntry' and (not a.is_visible('#entry') or a.input_value('#yyyy')!='2002'):
   failures.append([scenario,'independent entry erased'])
  other.close();a.close()
 ctx.close();b.close()
 print('Cross-tab issues',failures)
 assert not failures

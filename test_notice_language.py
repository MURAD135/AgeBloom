"""Regression for a stale compatibility warning when Android restores a different language."""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

doc = (Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('index.html')).resolve()
origin = 'https://appassets.androidplatform.net/'
with sync_playwright() as pw:
    browser = pw.chromium.launch(chromium_sandbox=True, executable_path=os.environ['CHROMIUM_PATH'])
    page = browser.new_page(viewport={'width': 393, 'height': 670}, locale='en-US')
    problems = []
    page.on('pageerror', lambda err: problems.append(type(err).__name__))
    def intercept(route):
        if route.request.url == origin:
            route.fulfill(path=doc, content_type='text/html; charset=utf-8')
        else:
            problems.append('network')
            route.abort()
    page.route('**/*', intercept)
    page.goto(origin)
    result = page.evaluate("""()=>{
      const keys=Object.keys(catalog),fail={},totals={};
      const check=(id,ok)=>{
        totals[id]=(totals[id]||0)+1;
        if(!ok)fail[id]=(fail[id]||0)+1
      };
      const item={id:uid(),name:'Example',date:'2000-02-29',alert:{ahead:1,time:'10:35'}};
      const incoming={id:uid(),name:'Generated',date:'2000-03-01'};
      const old={version:1,rev:uid(),people:[item]},raw=JSON.stringify(old);
      const newer={version:1,rev:uid(),people:[item,incoming]};
      const notice=$('notice'), choose=key=>{
        $('language').value=key;
        $('language').dispatchEvent(new Event('change',{bubbles:true}))
      };
      const show=(book,language)=>readyBook({book,options:{language}});
      const mo=new MutationObserver(()=>{});
      mo.observe(notice,{childList:true,subtree:true,characterData:true});
      localStorage.setItem(storeKey,raw);
      check('fixture',androidBook&&keys.length===17&&notice.getAttribute('role')==='alert');
      for(const source of keys){
        for(const target of keys){
          backgroundWarning=false;
          show(old,source);
          check('clear',!compatibilityWarning&&notice.textContent===''&&lang===source);
          mo.takeRecords();
          show(newer,target);
          check('restored',notice.textContent===catalog[target].legacyIssue&&lang===target&&compatibilityWarning);
          check('singleAnnouncement',mo.takeRecords().length===1);
          choose(target);
          check('sameLanguage',mo.takeRecords().length===0&&notice.textContent===catalog[target].legacyIssue);
          choose(source);
          check('switch',notice.textContent===catalog[source].legacyIssue);
          backgroundWarning=true;
          failedRead();
          choose(target);
          const words=catalog[target];
          check('stacked',notice.textContent===[words.failed,words.legacyIssue,words.syncIssue].join(' · '));
          check('retry',!bookReady&&!$('readAgain').hidden&&$('readAgain').textContent===words.retry);
          check('unchanged',localStorage.getItem(storeKey)===raw);
          $('readAgain').focus({preventScroll:true});
          choose(source);
          check('focus',document.activeElement===$('readAgain')&&notice.textContent.includes(catalog[source].failed));
          backgroundWarning=false;
        }
      }
      show(old,'ar');
      check('end',!compatibilityWarning&&bookReady&&notice.textContent===''&&localStorage.getItem(storeKey)===raw);
      mo.disconnect();
      return {totals,fail}
    }""")
    browser.close()
    print('Notice locale cases', result['totals'], 'failed', result['fail'], 'errors', problems)
    assert not problems and not result['fail']
    assert all(result['totals'][label] == 289 for label in ('restored','switch','stacked','singleAnnouncement','clear','retry','unchanged','sameLanguage','focus'))

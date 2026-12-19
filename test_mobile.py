"""AgeBloom additional regression checks. Set CHROMIUM_PATH for local Chrome."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from datetime import datetime
import os
import sys

def verify():
    page = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("index.html")
    screenshots = Path(os.getenv('BLOOM_SHOTS','screenshots'))
    screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        t=browser.new_page(timezone_id="Asia/Baghdad", reduced_motion="reduce", color_scheme="light")
        t.set_default_timeout(3200)
        errors=[]
        t.on("pageerror",lambda e:errors.append(str(e)))
        t.on("request",lambda r:errors.append(r.url) if r.url.startswith('http') else None)
        t.clock.install(time=datetime.fromisoformat('2026-12-15T23:59:58+03:00'))
        t.goto(page.resolve().as_uri())
        assert '15' in t.inner_text('#dates>div:first-child')
        t.clock.fast_forward(4000)
        assert '16' in t.inner_text('#dates>div:first-child')
        t.click('#typeDate')
        for f,v in [('dd','٢٩'),('mm','۰۲'),('yyyy','٢٠٠١')]:
            t.fill('#'+f,v)
        t.click('#useDate')
        assert t.inner_text('#entryError') and not t.is_visible('#age')
        t.fill('#yyyy','٢٠٠٠')
        t.click('#useDate')
        assert t.input_value('#birth')=='2000-02-29'
        assert t.locator('#upcoming time').evaluate_all('ts=>ts.map(t=>t.dateTime)')==['2027-02-28','2028-02-29','2029-02-28','2030-02-28','2031-02-28']
        assert 'إسفند' in t.inner_text('#dates')
        for language,ramadan in [('en','1 Ramadan 1446 AH'),('fr','1 ramadan 1446 AH'),('tr','1 Ramazan 1446 AH'),('ckb','ڕەمەزان'),('ar','1 رمضان 1446 هـ')]:
            t.select_option('#language',language)
            value=t.evaluate("translated(new Date(2025,2,1,12),'islamic-umalqura')")
            assert ramadan in value and 'BC' not in value,(language,value)
        t.fill('#goal','٢٥')
        assert '28 شباط 2025' in t.inner_text('#reach')
        t.click('[data-years="40"]')
        assert '29 شباط 2040' in t.inner_text('#reach')
        t.fill('#goal','151')
        assert t.inner_text('#reach')=='0 – 150' and not t.inner_text('#distance')
        t.click('#pair')
        for date,who,age in [('2000-02-29','نفس','0 يوم'),('1999-02-28','الثاني','سنة ويوم'),('2001-02-28','الأول','سنة')]:
            t.fill('#other',date)
            assert who in t.inner_text('#older') and t.inner_text('#gapAge')==age
        t.fill('#other','2029-01-01')
        assert t.inner_text('#msg') and not t.is_visible('#gap')
        t.click('#reset')
        assert all(not t.text_content('#'+f) for f in ['age','gapAge','gapDays','upcoming','born','reach'])
        assert all(not t.input_value('#'+f) for f in ['birth','time','other','goal','target','dd','mm','yyyy'])
        t.click('#single')
        t.reload()
        issues=[]
        for width in [320,360,390,415,620,820]:
            t.set_viewport_size({'width':width,'height':820})
            for lang in ['ar','en','ckb','tr','fr']:
                t.select_option('#language',lang)
                assert t.evaluate("document.dir")==('rtl' if lang in ('ar','ckb') else 'ltr')
                for theme in ['light','dark']:
                    if (theme=='dark') != t.evaluate("document.documentElement.classList.contains('dark')"):
                        t.click('#theme')
                    suffix=f'{lang}-{theme}-{width}'
                    def inspect(state):
                        overflow=t.evaluate("""() => Array.from(document.querySelectorAll('html,button,input,.tile b,select,dialog,.brand span,section,header')).filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+2).map(el=>[el.id||el.className||el.tagName,el.scrollWidth,el.clientWidth])""")
                        if overflow: issues.append([suffix,state,overflow])
                        if lang in ('ar','en') and width in (360,820):
                            t.screenshot(path=screenshots/(suffix+'-'+state+'.png'))
                    t.evaluate('window.scrollTo(0,0)')
                    assert t.locator('#byline').bounding_box()['y']<120
                    inspect('home')
                    t.click('#aboutOpen')
                    assert t.is_visible('#about') and ('خيون' if lang=='ar' else 'Khayoon') in t.inner_text('#credit')
                    inspect('about')
                    t.keyboard.press('Escape')
                    t.wait_for_function('document.activeElement.id==="aboutOpen"')
                    t.click('#pair')
                    t.click('#example')
                    assert t.is_visible('#gap') and t.inner_text('#gapAge')
                    inspect('compare')
                    t.click('#single')
                    t.click('#form button')
                    inspect('age')
                    t.click('#reset')
        print('60 language, theme and width combinations. Layout findings:',issues[:10])
        assert not issues and not errors,errors
        print('PASS: midnight, numeric entry, goals, age gap, privacy, layout, keyboard')
        browser.close()

if __name__=='__main__':
    verify()


"""Run with Python and Playwright Chromium."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    t = browser.new_page(timezone_id="Asia/Baghdad", reduced_motion="reduce")
    errors, external = [], []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.on("request", lambda r: external.append(r.url) if r.url.startswith("http") else None)
    t.goto(Path(__file__).with_name("index.html").resolve().as_uri())
    t.set_default_timeout(4000)
    for width in [320, 390, 820]:
        t.set_viewport_size({"width": width, "height": 760})
        t.fill("#birth", "2000-02-29")
        for lang in ["en", "fr", "ckb", "tr", "ar"]:
            t.select_option("#language", lang)
            t.click("#form button")
            t.wait_for_function("() => Math.abs(document.querySelector('#summary').getBoundingClientRect().top - 18) < 2")
            assert t.evaluate("document.documentElement.scrollWidth") == width
            assert t.input_value("#birth") == "2000-02-29"
            assert t.locator("#dates>div").count() == 4
            t.evaluate("window.scrollTo(0,0)")
    t.fill("#birth","2099-01-01")
    assert t.inner_text("#msg") and not t.is_visible("#age")
    t.click('#example');print(t.inner_text('#born'),t.inner_text('#age'))
    for w in [320,390,820]:
        t.set_viewport_size(dict(width=w,height=844));print(w,t.evaluate('document.documentElement.scrollWidth'));assert t.evaluate('document.documentElement.scrollWidth')==w
    for a,z,r in [('2000-02-29','2025-02-28',[25,0,0]),('2024-01-31','2024-03-01',[0,1,1]),('2006-12-16','2026-12-15',[19,11,29]),('2020-02-29','2024-02-29',[4,0,0])]:
        assert t.evaluate("([a,z])=>calendar(new Date(a+'T12:00'),new Date(z+'T12:00'))",[a,z])==r
    for date,k,expected in [("2025-07-25","chinese","الشهر 6 الكبيس"),("2025-01-29","chinese","يوم 1 من الشهر 1 · عام الأفعى"),("2025-03-01","islamic-umalqura","1 رمضان 1446"),("2025-03-21","persian","1404")]:
        v=t.evaluate("([d,k])=>translated(new Date(d+'T12:00'),k)",[date,k]);print(v);assert expected in v
    for key in ["today","next","birth"]:
        t.click("[data-which="+key+"]");print(t.inner_text("#dates")[:50]);assert t.locator("#dates>div").count()==4
    t.fill('#target','2028-02-29');print(t.inner_text('#future'));assert '28' in t.inner_text('#future')
    s=t.inner_text('.tile:last-child b');t.wait_for_function("s=>document.querySelector('.tile:last-child b').textContent!==s",arg=s,timeout=3500);assert s!=t.inner_text('.tile:last-child b')
    t.click('#reset');assert not t.is_visible('#results') and not t.input_value('#birth')
    print('PASS')
    assert not errors and not external, (errors, external)
    browser.close()

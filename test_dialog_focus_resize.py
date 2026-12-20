"""Keep a dialog's active editor in view when the available display height changes.
The small viewports simulate an on-screen keyboard. This does not switch a device setting."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
errors, trials = [], []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), chromium_sandbox=True)
    page = browser.new_page(offline=True, viewport={"width": 412, "height": 855},
                            reduced_motion="reduce", timezone_id="Asia/Baghdad")
    page.set_default_timeout(5000)
    page.on("pageerror", lambda e: errors.append(type(e).__name__))
    page.on("request", lambda req: errors.append("external") if req.url.startswith("http") else None)
    page.goto((root / "index.html").as_uri())

    def settle():
        page.evaluate("""()=>new Promise(done=>requestAnimationFrame(()=>
                requestAnimationFrame(()=>requestAnimationFrame(done))))""")

    def resize(width, height):
        page.set_viewport_size(dict(width=width, height=height))
        settle()

    def check(lang, name, field, width, height):
        resize(width, height)
        result = page.evaluate("""id=>{
            const el=$(id), modal=el.closest('dialog'), r=el.getBoundingClientRect(), b=modal.getBoundingClientRect();
            const top=Math.max(0,b.top+modal.clientTop);
            const bottom=Math.min(innerHeight,b.top+modal.clientTop+modal.clientHeight);
            return {
                fits:r.top>=top-1 && r.bottom<=bottom+1 && r.width>0 && r.height>0,
                inFocus:document.activeElement===el && modal.open,
                preserved:el.value.length===window.startingLength && el.value===({
                    pass:window.startingLength?'x'.repeat(11):'', yyyy:'2000', hYear:'1440', cardName:'Test'
                })[id],
                quiet:!currentDocument && !reviewData && !pendingRestore && !pendingCommit,
                page:document.documentElement.scrollWidth<=innerWidth+1 && modal.scrollWidth<=modal.clientWidth+1,
                feedback:el.getAttribute('aria-invalid')===window.startingError
            };
        }""", field)
        trials.append((lang,name,width,height))
        for key, ok in result.items():
            if not ok:
                errors.append((*trials[-1], key))

    def exercise(code, scenario, field):
        page.focus('#'+field)
        page.evaluate("""id=>{
            window.startingLength=$(id).value.length;
            window.startingError=$(id).getAttribute('aria-invalid')
        }""", field)
        for width,height in ((412,520),(914,128),(914,216),(914,393),(412,520)):
            check(code, scenario, field, width, height)
        page.keyboard.press("Escape")
        page.wait_for_function("()=>!document.querySelector('dialog[open]') && !$('pass').value")
        resize(412,855)

    languages = page.evaluate("Object.keys(catalog)")
    assert len(languages)==17
    for code in languages:
        page.select_option("#language",code)
        page.click("#peopleTab")
        for rejected in (False,True):
            page.click("#backupOpen")
            if rejected:
                page.fill("#pass","x"*11)
                page.click("#exportBook")
                assert page.evaluate("()=>$('pass').getAttribute('aria-invalid')==='true' && !!$('vaultStatus').textContent")
            exercise(code,"rejected" if rejected else "blank","pass")
            if not page.evaluate("()=>document.activeElement===$('backupOpen')"):
                errors.append((code,"focus did not return"))
        page.click("#single")
        page.click("#typeDate")
        page.fill("#yyyy","2000")
        exercise(code,"date","yyyy")
        page.click("#hijriOpen")
        page.fill("#hYear","1440")
        exercise(code,"lunar","hYear")
        page.click("#example")
        page.click("#makeCard")
        page.check("#withName")
        page.fill("#cardName","Test")
        exercise(code,"card","cardName")
    # A delayed callback cannot reopen a closed dialog, take focus or move the document.
    page.click("#peopleTab")
    page.click("#backupOpen")
    page.evaluate("""()=>{
        $('pass').focus();
        window.dispatchEvent(new Event('resize'));
        $('vault').close();
        $('backupOpen').focus();
        window.closedAt=scrollY
    }""")
    settle()
    assert page.evaluate("""()=>!$('vault').open && !$('pass').value &&
        document.activeElement===$('backupOpen') && Math.abs(scrollY-closedAt)<1""")
    page.close()
    browser.close()
print("Dialog focus",len(trials),"layout checks",len(errors),"issues",errors[:6])
assert len(trials)==17*5*5 and not errors

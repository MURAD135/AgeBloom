"""Verify the backup dialog boundary before any document operation. Synthetic local input only."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
url = (root / "index.html").as_uri()
bad, tested = [], []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), chromium_sandbox=True)
    page = browser.new_page(offline=True, viewport={"width": 320, "height": 640}, reduced_motion="reduce")
    page.set_default_timeout(5000)
    page.on("pageerror", lambda ex: bad.append(type(ex).__name__))
    page.on("request", lambda r: bad.append("external request") if r.url.startswith("http") else None)
    page.goto(url)
    page.evaluate("""() => {
      window.delivery = [];
      window.initialStorage = localStorage.getItem(storeKey);
      pack = async (book, value) => {
        delivery.push(['export', value.length]);
        throw Error('stop at document boundary')
      };
      $('pick').addEventListener('click', event => {
        event.preventDefault();
        delivery.push(['import', $('pass').value.length])
      });
    }""")
    languages = sorted(p.stem for p in (root/'web').glob('*.json'))
    assert len(languages) == 17
    for language in languages:
        page.select_option("#language", language)
        page.click("#peopleTab")
        page.click("#backupOpen")
        field = page.locator("#pass")
        label = field.evaluate("e => e.labels[0].innerText")
        if "12" not in label.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")) or "256" not in label.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")):
            bad.append((language, "length disclosure"))
        for operation in ("export", "import"):
            for name, count, extra in [
                ("empty", 0, ""), ("short", 11, ""), ("lower", 12, ""),
                ("upper", 256, ""), ("past", 257, ""), ("long", 640, ""),
                ("pair", 254, chr(0x1f338)), ("split", 255, chr(0x1f338))
            ]:
                page.evaluate("delivery.length=0")
                field.fill("")
                field.focus()
                if count:
                    page.keyboard.insert_text("x" * count + extra)
                page.click("#"+operation+"Book")
                units = count + len(extra.encode("utf-16-le"))//2
                ok = 12 <= units <= 256
                result = page.evaluate("""()=>({
                  sent:delivery.slice(), status:$('vaultStatus').innerText,
                  linked:$('pass').getAttribute('aria-describedby')==='vaultStatus' && $('vaultStatus').getAttribute('role')==='status',
                  focus:document.activeElement===$('pass'), invalid:$('pass').getAttribute('aria-invalid'),
                  open:$('vault').open, hidden:$('review').hidden && $('restoreCheck').hidden,
                  line:document.documentElement.scrollWidth<=innerWidth+1 && $('vault').scrollWidth<=$('vault').clientWidth+1,
                  private:initialStorage===localStorage.getItem(storeKey) && !$('vault').innerText.includes('xxxxxxx')
                })""")
                tested.append((language,operation,name))
                if result["sent"] != ([[operation,units]] if ok else []):
                    bad.append((*tested[-1],"unexpected document action"))
                if not all(result[k] for k in ("open","hidden","private","line")):
                    bad.append((*tested[-1],"dialog state"))
                if not ok and not (result["focus"] and result["invalid"]=="true" and result["status"] and result["linked"]):
                    bad.append((*tested[-1],"missing feedback"))
                if not ok:
                    field.fill("a"*12)
                    if not page.evaluate("""()=>$('pass').getAttribute('aria-invalid')!=='true' &&
                      !$('vaultStatus').textContent && !delivery.length"""):
                        bad.append((*tested[-1],"correction"))
        page.keyboard.press("Escape")
        page.wait_for_function("() => !$('vault').open && !$('pass').value")
        page.click("#backupOpen")
        if not page.evaluate("() => !$('pass').value && !$('vaultStatus').textContent && $('pass').getAttribute('aria-invalid')!=='true'"):
            bad.append((language,"reopen"))
        page.keyboard.press("Escape")
        page.wait_for_function("() => !$('vault').open")
    page.close()
    browser.close()
print("Backup entry", len(languages), "languages", len(tested), "boundary checks", len(bad), "issues", bad[:8])
assert len(tested) == 17 * 2 * 8 and not bad

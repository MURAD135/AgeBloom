"""The age gap between identical dates and a zero-day duration should use the same day unit."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
cases, errors = [], []
with sync_playwright() as pw:
    app = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), chromium_sandbox=True)
    page = app.new_page(offline=True, reduced_motion="reduce", timezone_id="Asia/Baghdad",
                        viewport={"width": 393, "height": 814})
    page.set_default_timeout(5000)
    page.on("pageerror", lambda e: errors.append(type(e).__name__))
    page.on("request", lambda r: errors.append("external") if r.url.startswith("http") else None)
    page.goto((root/"index.html").as_uri())
    # These examples also check the expected form independently of the period panel.
    examples = {"en":"0 days","ar":"0 يوم","ckb":"0 ڕۆژ","de":"0 Tage","cs":"0 dnů",
                "fr":"0 jour","ru":"0 дней","uk":"0 днів","pl":"0 dni","tr":"0 gün"}
    for lang in sorted(p.stem for p in (root/"web").glob("*.json")):
        page.select_option("#language", lang)
        page.click("#pair")
        page.fill("#birth", "2000-02-29")
        page.fill("#other", "2000-02-29")
        page.evaluate("document.getElementById('form').requestSubmit()")
        page.wait_for_selector("#gapAge",state="visible")
        gap = " ".join(page.inner_text("#gapAge").split())
        page.click("#durationTab")
        page.fill("#fromDay", "2000-02-29")
        page.fill("#toDay", "2000-02-29")
        page.uncheck("#inclusive")
        page.wait_for_selector("#spanAge",state="visible")
        duration = " ".join(page.inner_text("#spanAge").split())
        cases.append(lang)
        if not gap or gap != duration or gap != examples.get(lang, gap):
            errors.append((lang, gap, duration))
        page.click("#single")
    app.close()
print("Zero-day wording", len(cases), "languages", len(errors), "issues", errors[:10])
assert len(cases) == 17 and not errors

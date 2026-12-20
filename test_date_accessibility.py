"""An untouched required date is not an error. Read Chromium's accessibility state as well as HTML validity."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), chromium_sandbox=True)
    page = browser.new_page(viewport={"width": 412, "height": 850}, timezone_id="Asia/Baghdad",
                            reduced_motion="reduce", offline=True)
    page.set_default_timeout(4000)
    failures, errors, samples = [], [], []
    page.on("pageerror", lambda ex: errors.append(type(ex).__name__))
    page.on("request", lambda req: errors.append("network") if req.url.startswith("http") else None)
    cdp = page.context.new_cdp_session(page)
    cdp.send("Accessibility.enable")

    def check(key, step, invalid, native_ok):
        el = page.locator("#" + key)
        el.focus()
        page.evaluate("()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        dom = cdp.send("DOM.getDocument")["root"]["nodeId"]
        field = cdp.send("DOM.querySelector", {"nodeId": dom, "selector": "#" + key})["nodeId"]
        info = cdp.send("Accessibility.getPartialAXTree", {"nodeId": field, "fetchRelatives": False})["nodes"][0]
        props = {x["name"]: x["value"]["value"] for x in info["properties"] if x["name"] in ("invalid", "focusable")}
        assert info["role"]["value"] == "Date" and info["name"]["value"] and props["focusable"]
        native = el.evaluate("""e=>[e.required,e.willValidate,e.validity.valid,e.validity.valueMissing,
          e.min,e.max,document.activeElement===e]""")
        assert native[:4] == [True, True, native_ok, not el.input_value()], (lang, step, native)
        assert native[4] == "1800-01-01" and native[5] and native[6], (lang, key, step)
        expected = "true" if invalid else "false"
        samples.append((key,step))
        if props.get("invalid") != expected:
            failures.append((lang, key, step, props.get("invalid"), expected))

    page.goto((root / "index.html").as_uri())
    languages = page.locator("#language option").evaluate_all("opts=>opts.map(o=>o.value)")
    assert len(languages) == 18 and "system" in languages
    for lang in languages:
        page.goto((root / "index.html").as_uri())
        page.select_option("#language", lang)
        # Do not invoke checkValidity while inspecting a pristine field. It dispatches 'invalid'.
        check("birth", "first focus", False, False)
        assert not page.locator("#msg").text_content()
        page.click("#form button")
        assert page.locator("#msg").text_content() and page.locator("#msg").get_attribute("role") == "alert"
        assert not page.locator("#age").is_visible()
        check("birth", "empty submit", True, False)
        page.fill("#birth", "1799-12-31")
        check("birth", "too early", True, False)
        page.fill("#birth", "2000-02-29")
        check("birth", "valid", False, True)
        assert not page.locator("#msg").text_content() and page.locator("#age").is_visible()
        page.click("#reset")
        check("birth", "reset", False, False)
        page.fill("#birth", "2999-01-01")
        check("birth", "future", True, False)
        assert not page.locator("#age").is_visible()
        page.click("#reset")
        page.click("#pair")
        check("birth", "comparison", False, False)
        page.click("#form button")
        check("birth", "empty comparison", True, False)
        assert not page.locator("#gap").is_visible()
        page.click("#peopleTab")
        page.fill("#alias", "Example")
        check("personDate", "first focus", False, False)
        page.click("#savePerson")
        check("personDate", "empty save", True, False)
        assert page.locator("#list .person").count() == 0
        page.fill("#personDate", "1799-12-31")
        page.click("#savePerson")
        check("personDate", "too early", True, False)
        assert page.locator("#list .person").count() == 0
        page.fill("#personDate", "2000-02-29")
        check("personDate", "valid", False, True)
        page.click("#cancelEdit")
        check("personDate", "cancel", False, False)
        assert not page.evaluate("JSON.stringify(localStorage).includes('2000-02-29')")
        # The saved entry and any view linked to it also return to a clean slate.
        page.fill("#alias", "Calendar example")
        page.fill("#personDate", "2000-02-29")
        page.click("#savePerson")
        page.wait_for_selector("#list .person")
        check("personDate", "after save", False, False)
        page.locator("#list .person button").nth(1).click()
        check("personDate", "existing record", False, True)
        page.click("#cancelEdit")
        page.locator("#list .person button").first.click()
        check("birth", "view saved age", False, True)
        page.click("#peopleTab")
        page.locator("#list .person button").last.click()
        page.click("#erase")
        page.wait_for_selector("#list .person", state="detached")
        page.click("#single")
        assert page.input_value("#birth") == ""
        check("birth", "deleted link", False, False)
    browser.close()
    print("Required date accessibility",len(languages),"language settings",len(samples),
          "states",len(failures),"mismatches",failures[:6],"page errors",errors[:3])
    assert len(samples) == 18*17 and not failures and not errors

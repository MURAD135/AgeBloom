"""A corrected date clears the old alert without applying, moving focus or saving a draft."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), chromium_sandbox=True)
    page = browser.new_page(viewport={"width": 360, "height": 740}, timezone_id="Asia/Baghdad",
                            reduced_motion="reduce", color_scheme="light")
    page.set_default_timeout(4000)
    errors = []
    page.on("pageerror", lambda e: errors.append(type(e).__name__))
    page.on("request", lambda r: errors.append("network") if r.url.startswith("http") else None)
    page.goto((root / "index.html").as_uri())
    languages = page.locator("#language option").evaluate_all("xs=>xs.map(x=>x.value)")
    expected = set("ar en ckb fr tr es de it pt nl pl ro el sv uk cs ru system".split())
    assert expected <= set(languages) and len(languages) == len(set(languages))
    alert = page.locator("#entryError")
    assert alert.get_attribute("role") == "alert"

    def fill(day, month, year):
        for key, value in [("dd", day), ("mm", month), ("yyyy", year)]:
            page.fill("#" + key, value)

    def check_draft(target, focus):
        assert page.locator("#entry").is_visible()
        assert page.evaluate("document.activeElement.id") == focus
        assert page.input_value("#" + target) == ""

    for lang in languages:
        page.select_option("#language", lang)
        page.click("#typeDate")
        fill("٢٩", "۰۲", "١٩٠٠")
        assert not alert.text_content(), lang
        page.click("#useDate")
        initial = alert.text_content()
        assert initial and alert.is_visible(), lang
        for partial in ["", "٢", "٢٠٠", "٢٠٠١", "٢x٠٠", "١٧٩٩", "٩٩٩٩"]:
            page.fill("#yyyy", partial)
            check_draft("birth", "yyyy")
            assert alert.text_content() == initial, (lang, partial)
        page.fill("#yyyy", "۲۰۰۰")
        check_draft("birth", "yyyy")
        assert not alert.text_content(), f"stale message after valid year ({lang})"
        page.keyboard.press("Escape")
        assert page.input_value("#birth") == ""
        assert not page.locator("#age").is_visible()
        assert not page.evaluate("JSON.stringify(localStorage).includes('2000-02-29')")

    # Each component can be the correction. Preserve the other person's date.
    page.select_option("#language", "en")
    page.click("#pair")
    page.fill("#birth", "1999-01-01")
    for key, correct, expected in [("dd", "28", "1900-02-28"), ("mm", "3", "1900-03-29")]:
        page.click("#typeDate")
        page.select_option("#who", "other")
        fill("29", "02", "1900")
        page.click("#useDate")
        assert alert.text_content()
        page.fill("#" + key, correct)
        check_draft("other", key)
        assert not alert.text_content()
        page.keyboard.press("Enter")
        assert page.input_value("#other") == expected
        assert page.input_value("#birth") == "1999-01-01"
        page.fill("#other", "")
    assert not errors, errors
    print("PASS corrected date alert, no implicit commit, focus, cancel,", len(languages) - 1,
          "languages plus system, three numeral families, both comparison corrections")
    browser.close()

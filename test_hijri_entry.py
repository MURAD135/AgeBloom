"""A partial Hijri birthday must not fire a live error or apply an earlier conversion."""
from datetime import datetime, timezone
from pathlib import Path
import os
import sys
from playwright.sync_api import sync_playwright

page_file = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('index.html')
languages = 'ar en ckb fr tr es de it pt nl pl ro el sv uk cs ru'.split()
errors = []
issues = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], chromium_sandbox=True)
    tab = browser.new_page(offline=True, viewport={'width': 360, 'height': 720},
                           timezone_id='Asia/Baghdad', reduced_motion='reduce')
    tab.clock.set_fixed_time(datetime(2026, 12, 26, 11, 0, tzinfo=timezone.utc))
    tab.set_default_timeout(4500)
    tab.on('pageerror', lambda e: errors.append(type(e).__name__))
    tab.on('request', lambda r: errors.append('network') if r.url.startswith('http') else None)
    tab.goto(page_file.resolve().as_uri())
    status = tab.locator('#converted')
    confirm = tab.locator('#useHijri')
    assert status.get_attribute('role') == 'status'

    for lang in languages:
        tab.select_option('#language', lang)
        tab.click('#single')
        tab.click('#reset')
        tab.click('#hijriOpen')

        def check(ok, step):
            if not ok:
                issues.append((lang, step))

        def set_part(field, value):
            tab.fill('#h' + field, value)
            assert tab.input_value('#birth') == ''
            assert tab.evaluate('document.activeElement.id') == 'h' + field
            return status.text_content().strip()

        def incomplete(field, value):
            check(not set_part(field, value) and confirm.is_disabled(), 'early ' + field + ' ' + str(len(value)))

        check(confirm.is_disabled() and not status.text_content(), 'initial')
        incomplete('Day', '2')
        incomplete('Day', '23')
        incomplete('Month', '11')
        for year in ['1', '14', '142']:
            incomplete('Year', year)
        tab.keyboard.press('Tab')
        check(bool(status.text_content()) and confirm.is_disabled(), 'unfinished year on leaving field')
        # The Gregorian comparison date is the leap day of 2000.
        first = set_part('Year', '1420')
        check('2000' in first and confirm.is_enabled(), 'first preview')
        incomplete('Year', '142')
        incomplete('Month', '')
        incomplete('Year', '1446')
        incomplete('Day', '30')
        # Ramadan 1446 has 29 days in the bundled test environment.
        invalid = set_part('Month', '9')
        check(confirm.is_disabled() and bool(invalid), 'short month')
        check('1800' not in invalid and '١٨٠٠' not in invalid, 'wrong calendar guidance')
        check('2025' in set_part('Day', '1') and confirm.is_enabled(), 'correction')
        late = set_part('Year', '1500')
        check(confirm.is_disabled() and bool(late) and late != invalid, 'future feedback')
        check('1800' not in late and '١٨٠٠' not in late, 'future calendar')
        check(set_part('Year', '1355') == invalid and confirm.is_disabled(), 'before table')
        check(bool(set_part('Year', 'abcd')) and confirm.is_disabled(), 'non-numeric')
        incomplete('Year', '')
        for key, value in [('Day', '٢٣'), ('Month', '۱۱'), ('Year', '١٤٢٠')]:
            result = set_part(key, value)
        check(first == result and confirm.is_enabled(), 'alternate digits')
        confirm.click()
        check(tab.input_value('#birth') == '2000-02-29' and tab.is_visible('#age'), 'confirm')
        tab.click('#hijriOpen')
        check(not status.text_content() and confirm.is_disabled(), 'stale on reopen')
        # Users can fill the year first. A short year entered earlier
        # must not leave a disabled action with no explanation.
        for selector, value in [('hYear', '142'), ('hMonth', '11'), ('hDay', '23')]:
            tab.fill('#' + selector, value)
        check(status.text_content() == invalid and confirm.is_disabled(), 'year first')
        tab.fill('#hYear', '1420')
        check(status.text_content() == first and confirm.is_enabled(), 'year first corrected')
        tab.keyboard.press('Escape')
        assert tab.input_value('#birth') == '2000-02-29'
    # The short window models the remaining view above a soft keyboard.
    # Keep the conversion next to the year, with the calendar limitations
    # still available through the dialog's own vertical scroll.
    for width, height in [(392, 480), (340, 403), (760, 315)]:
        tab.set_viewport_size({'width': width, 'height': height})
        for lang in languages:
            tab.select_option('#language', lang)
            tab.click('#hijriOpen')
            for field, digits in [('hDay', '23'), ('hMonth', '11'), ('hYear', '1420')]:
                tab.fill('#' + field, digits)
            for year in ('1420', '1500'):
                tab.fill('#hYear', year)
                observed = tab.evaluate("""async () => {
                    await new Promise(requestAnimationFrame);
                    await new Promise(requestAnimationFrame);
                    const modal = document.getElementById('lunarDialog');
                    const rect = modal.getBoundingClientRect();
                    const shown = selector => {
                        const b = modal.querySelector(selector).getBoundingClientRect();
                        return b.top >= Math.max(0, rect.top) - 1 &&
                            b.bottom <= Math.min(innerHeight, rect.bottom) + 1 &&
                            b.width > 0 && b.height > 0 && b.right <= rect.right && b.left >= rect.left;
                    };
                    return {
                        response: shown('#converted') && !!modal.querySelector('#converted').textContent,
                        editing: shown('#hYear') && document.activeElement.id === 'hYear',
                        actions: shown('#useHijri') && shown('[data-close]'),
                        limits: ['1356', '1500', '1–2'].every(v => modal.innerText.includes(v)),
                        vertical: modal.scrollWidth <= modal.clientWidth + 1
                    };
                }""")
                for key, ok in observed.items():
                    check(ok, key + ' at ' + str(width))
            tab.keyboard.press('Escape')
    browser.close()
    print('Hijri entry', len(languages), 'languages. Failed conditions', len(issues),
          'affected languages', len(set(lang for lang, _ in issues)), 'runtime errors', len(errors))
    print('Failures by behaviour', {step: sum(k == step for _, k in issues) for step in sorted(set(k for _, k in issues))})
    assert not errors and not issues

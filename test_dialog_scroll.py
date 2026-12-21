"""Native modal scroll boundaries must leave the page and its focus return target in place."""
from pathlib import Path
from collections import Counter
import os, sys
from playwright.sync_api import sync_playwright

file = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('index.html')
errors = []
samples = 0


def check(page, opener, gesture, short):
    global samples
    anchor = '#' + opener
    direction = 1 if opener == 'aboutOpen' else -1
    start = page.locator(anchor).evaluate("""element => {
        scrollTo({top:element.id === 'aboutOpen' ? 0 : document.documentElement.scrollHeight, behavior:'instant'});
        element.focus({preventScroll:true});
        return [scrollY, element.getBoundingClientRect().top, document.documentElement.clientWidth];
    }""")
    assert page.evaluate("document.documentElement.scrollHeight > innerHeight + 40")
    page.keyboard.press('Enter')
    box = page.locator('#about')
    box.wait_for(state='visible')
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
    if short:
        # Prove the boundary even when the text fits without a scrollbar.
        assert box.evaluate("d => d.scrollHeight === d.clientHeight")
    else:
        assert box.evaluate("d => d.scrollHeight > d.clientHeight")
    x,y = box.evaluate("""(d, direction) => {
        d.scrollTop = direction > 0 ? d.scrollHeight : 0;
        const r=d.getBoundingClientRect();
        return [r.left + r.width/2, r.top + r.height/2];
    }""",direction)
    page.mouse.move(x if gesture=='inside' else 4,y)
    page.mouse.wheel(0,direction*580)
    page.wait_for_timeout(225)
    inside = page.evaluate("() => [scrollY,document.documentElement.clientWidth]")
    if abs(inside[0]-start[0])>1:
        errors.append(('scroll while open',opener,gesture,inside[0]-start[0]))
    if inside[1]!=start[2]:
        errors.append(('layout width',opener,gesture,inside[1]-start[2]))
    if direction>0 and gesture=='inside':
        page.locator('#closeAbout').click()
    else:
        page.keyboard.press('Escape')
    box.wait_for(state='hidden')
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
    result = page.locator(anchor).evaluate("""e => {
        const r=e.getBoundingClientRect();
        return [scrollY, r.top, document.activeElement===e,
                r.top>=-1 && r.bottom<=innerHeight+1 && r.height>0];
    }""")
    if abs(result[0]-start[0])>1 or abs(result[1]-start[1])>1:
        errors.append(('return position',opener,gesture,result[0]-start[0]))
    if not all(result[2:]):
        errors.append(('focus or visibility',opener,gesture))
    samples += 1


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],chromium_sandbox=True)
    for width,height in [(320,480),(940,366),(1280,960)]:
        tab = browser.new_page(offline=True,viewport={'width':width,'height':height},reduced_motion='reduce')
        tab.set_default_timeout(5000)
        tab.on('pageerror',lambda exc: errors.append(('page',type(exc).__name__)))
        tab.on('request',lambda req: errors.append(('network',)) if req.url.startswith(('http:','https:')) else None)
        tab.goto(file.resolve().as_uri())
        for locale in ['ar','en']:
            tab.select_option('#language',locale)
            tab.locator('#example').click()
            tab.locator('#age').wait_for(state='visible')
            assert tab.locator('#age').inner_text().strip()
            for launch in ['aboutOpen','aboutLink']:
                for where in ['inside','backdrop']:
                    check(tab,launch,where,height==960)
            # The modal must release the page. A normal wheel gesture must still work.
            tab.evaluate("scrollTo({top:0,behavior:'instant'})")
            tab.mouse.move(width//2,height//2)
            tab.mouse.wheel(0,245)
            tab.wait_for_timeout(250)
            assert tab.evaluate("() => scrollY > 50")
        tab.close()
    browser.close()
print('Scroll boundaries',samples,'issues',Counter(e[0] for e in errors), 'first',errors[:5])
assert samples==24 and not errors

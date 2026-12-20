"""Check synthetic Android UI Automator output without saving a screen dump.

Use an offline test emulator in English at the default font scale, with no
supported WebView and no personal records. Test both orientations. Verify the
installed preview hash separately. Run with one argument per step and feed the
XML on stdin. For example, on an emulator already selected for this test:

    adb exec-out uiautomator dump /dev/tty | python checks/basic_focus.py start

Start with a fresh launch before touching the page. Check "button" after Tab,
open the date picker with Enter, dismiss it with Back and check "contact" after
another Tab. Input contents are never included in diagnostics.
"""
import re
import sys
from xml.etree import ElementTree

PACKAGE = "io.github.murad135.agebloom.preview"


def require(value, message):
    if not value:
        raise ValueError(message)


def bounds(node):
    match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.get("bounds", ""))
    require(match, "missing view bounds")
    left, top, right, bottom = map(int, match.groups())
    require(left < right and top < bottom, "view has no visible area")
    return left, top, right, bottom


def inspect(data, stage):
    require(stage in ("start", "button", "contact"), "expected start, button or contact")
    require(0 < len(data) <= 1_048_576 and "<!" not in data, "unexpected XML")
    start = data.find("<hierarchy")
    end = data.find("</hierarchy>")
    require(0 <= start < end, "missing view hierarchy")
    doc = ElementTree.fromstring(data[start:end + len("</hierarchy>")])
    nodes = [n for n in doc.iter("node") if n.get("package") == PACKAGE]

    def only(predicate, message):
        candidates = [n for n in nodes if predicate(n)]
        require(len(candidates) == 1, message)
        return candidates[0]

    window = only(lambda n: n.get("class") == "android.widget.ScrollView", "expected one basic view")
    x0, y0, x1, y1 = bounds(window)

    def item(text):
        node = only(lambda n: n.get("text") == text, "expected visible label missing or duplicated")
        x, y, right, bottom = bounds(node)
        require(x0 <= x < right <= x1 and y0 <= y < bottom <= y1, "label outside the viewport")
        return node, y, bottom

    if stage == "contact":
        contact, _, _ = item("murad.support@gmail.com")
        require(contact.get("focused") == "true" and contact.get("long-clickable") == "true",
                "support address is not focusable and selectable")
    else:
        _, top, after_title = item("AgeBloom")
        _, byline, after_byline = item("Developed by Murad Adnan Khayoon")
        button, action, _ = item("Choose your birth date")
        require(y0 <= top < after_title <= byline < after_byline <= action, "title or byline misplaced")
        require(button.get("class") == "android.widget.Button" and button.get("enabled") == "true",
                "date control missing")
        if stage == "button":
            require(button.get("focused") == "true", "keyboard did not reach date selection")
        else:
            require(not any(n.get("focused") == "true" and n.get("text") == "murad.support@gmail.com"
                            for n in nodes), "address took startup focus")
    return "wide" if x1 - x0 > y1 - y0 else "narrow"


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 2, "one stage required")
        xml = sys.stdin.buffer.read(1_048_577).decode("utf-8-sig")
        orientation = inspect(xml, sys.argv[1])
        print("PASS basic mode", sys.argv[1], orientation)
    except (ValueError, ElementTree.ParseError) as error:
        reason = str(error) if type(error) is ValueError else "invalid view hierarchy"
        print("FAIL basic mode:", reason)
        sys.exit(1)

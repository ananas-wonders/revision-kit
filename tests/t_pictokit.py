"""pictokit: every picture has two layouts with the same facts, its styles exist in both stylesheets, and bad input is refused.

usage: python tests/t_pictokit.py [ignored app-folder]
"""
import html
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KIT / "scripts"), str(KIT / "tests/fixtures")]
import demo_pictures as demo  # noqa: E402
import pictokit as pic  # noqa: E402

A, B = dict(icon="coin", num="$3", head="One", body="first case"), dict(icon="coins", num="$5", head="Two", body="second case", tone="r")
SAMPLES = {
    "balance": lambda: pic.balance("t", dict(icons=["coin"], num="$3", head="One"), dict(icons=["coins"] * 6, num="$5", head="Two"), 1, "Two wins"),
    "versus": lambda: pic.versus("t", A, B),
    "change": lambda: pic.change("t", A, B, "a price rise"),
    "flow": lambda: pic.flow("t", [("coin", f"Step {i}", "what happens") for i in range(6)], loop="again"),
    "sorter": lambda: pic.sorter("t", "Which case is it?", [("Up", "coin", "One", "x"), ("Down", "coins", "Two", "y")]),
    "spectrum": lambda: pic.spectrum("t", ("low", "high"), [("coin", "One", "x"), ("coins", "Two", "y")]),
    "hub": lambda: pic.hub("t", ("coin", "Centre", "idea"), [("coins", f"Part {i}", "feeds it") for i in range(5)]),
    "crowd": lambda: pic.crowd("t", [("stay", 35, 100, "after the rise", "a")]),
    "piles": lambda: pic.piles("t", [("1st", 50), ("2nd", 35), ("3rd", 0)], 5, "5 units", "Extra units"),
    "stack": lambda: pic.stack("t", [dict(head="Bill", parts=[("Fixed", 80, ""), ("Profit", 0, "g")])]),
    "story": lambda: pic.story("t", [("1998", "coin", "First", "x"), ("2005", "coins", "Second", "y")]),
    "response": lambda: pic.response("t", [("coin", "One", 20, -45)], "Price", "Quantity"),
}
REFUSED = [
    lambda: pic.versus("t", dict(A, icon="coinz"), B), lambda: pic.versus("t", dict(A, tone="blue"), B),
    lambda: pic.flow("t", [("coin", "Only one")]), lambda: pic.crowd("t", [("x", 12, 10)]), lambda: pic.crowd("t", [("x", 2.5, 10)]),
    lambda: pic.piles("t", [("a", 500), ("b", 1)], 1), lambda: pic.piles("t", [("a", 5), ("b", -1)]), lambda: pic.stack("t", [dict(parts=[("a", -1)])]),
]


def words(svg):
    text = " ".join(html.unescape(re.sub("<[^>]+>", " ", t)) for t in re.findall(r"<text.*?</text>", svg))
    return sorted(set(re.findall(r"[\w$%.]+", text)))


def main():
    bad = []
    if set(SAMPLES) != set(pic.BUILDERS):
        bad.append(f"no sample for {set(pic.BUILDERS) ^ set(SAMPLES)}")
    used = set()
    for name, fn in SAMPLES.items():
        wide, phone = fn()
        if not (wide.w > 600 and phone.w < 400 and wide.h > 60 and phone.h > 60):
            bad.append(f"{name}: canvas {wide.w}x{wide.h} / {phone.w}x{phone.h}")
        a, b = words(wide.svg()), words(phone.svg())
        if a != b:
            bad.append(f"{name}: the two layouts say different things: {set(a) ^ set(b)}")
        used |= set(re.findall(r"\b(?:pic|fig)-[a-z]+", " ".join(re.findall(r'class="([^"]*)"', wide.svg() + phone.svg()))))
        if "nan" in wide.svg() + phone.svg():
            bad.append(f"{name}: a coordinate is not a number")
    for sheet in ("app.css", "labs.css"):
        css = (KIT / "assets/template/engine" / sheet).read_text(encoding="utf-8")
        missing = sorted(c for c in used if f".{c}" not in css)
        if missing:
            bad.append(f"{sheet} has no style for {missing}")
    for i, fn in enumerate(REFUSED):
        try:
            fn()
            bad.append(f"bad input {i} was accepted")
        except (KeyError, ValueError) as e:
            if i == 0 and "coin" not in str(e):
                bad.append("a misspelt icon should suggest the right one")
    course = demo.COURSE.read_text(encoding="utf-8")
    for sid in demo.PICTURES:
        if demo.html(sid).split("<figcaption>")[0] not in course:
            bad.append(f"sample course {sid}: run tests/fixtures/demo_pictures.py")
    for b in bad:
        print("FAIL", b)
    print(f"{len(bad)} problems" if bad else f"PASS t_pictokit ({len(SAMPLES)} pictures, {len(pic.ICONS)} icons)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

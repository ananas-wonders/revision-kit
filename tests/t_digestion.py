#!/usr/bin/env python3
"""The digestion scripts: Word/JSON bank -> import_bank -> build_course -> check_course.

Pure Python, no browser, network, lxml or Pillow. Word files are tiny .docx archives made here.

usage: python tests/t_digestion.py [ignored app-folder]
"""
import contextlib
import copy
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SCRIPTS = TESTS_DIR.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True
import build_course as bc  # noqa: E402
import check_course as cc  # noqa: E402
import check_why as cw  # noqa: E402
import crops  # noqa: E402
import fixvml  # noqa: E402
import import_bank as ib  # noqa: E402
import parse_bank as pb  # noqa: E402
import preflight  # noqa: E402

# ---------------------------------------------------------------- Word fixtures
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
      'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:o="urn:schemas-microsoft-com:office:office"')


def run(t):
    return f'<w:r><w:t xml:space="preserve">{t}</w:t></w:r>'


def P(t="", extra=""):
    return f"<w:p>{run(t) if t else ''}{extra}</w:p>"


def N(t, extra="", num=None, lvl=0):
    ids = f'<w:ilvl w:val="{lvl}"/><w:numId w:val="{num}"/>' if num else ""
    return f"<w:p><w:pPr><w:numPr>{ids}</w:numPr></w:pPr>{run(t)}{extra}</w:p>"


def opts(*texts):
    return "".join(P(f"{'abcde'[i]}.") + P(t) for i, t in enumerate(texts))


def docx(path, body, numbering=None):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f"<w:document {NS}><w:body>{body}</w:body></w:document>")
        if numbering:
            z.writestr("word/numbering.xml", f"<w:numbering {NS}>{numbering}</w:numbering>")
    return str(path)


def parse(tmp, body, profile="auto", numbering=None):
    return pb.parse_docx(docx(tmp / "bank.docx", body, numbering), "ch1", profile)


# ---------------------------------------------------------------- build helpers
def base(**over):
    return {"id": "t101", "code": "T101", "title": "Test", "chapters": [{"id": "ch1", "n": 1, "title": "One"}],
            "cards": [], "questions": [], **over}


def mcq(qid, stem, options, a=0, **over):
    return {"id": qid, "ch": "ch1", "type": "mcq", "stem": stem, "o": options, "a": a, **over}


def build(tmp, files, out=None, **kw):
    """-> (course or None, printed text, return code)"""
    src = tmp / "src"
    for name, content in files.items():
        p = src / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content if isinstance(content, str) else json.dumps(content, ensure_ascii=False), encoding="utf-8")
    out = out or tmp / "out" / "course.js"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = bc.build_course(src, out, SCRIPTS, run_checks=False, run_stamp=False, **kw)
    return bc.load_built(out), buf.getvalue(), rc


def stops(fn, *words):
    """fn must stop with SystemExit naming every word."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            fn()
    except SystemExit as e:
        for w in words:
            assert w in str(e), f"{w!r} not in {e}"
        return
    raise AssertionError(f"should have stopped: {words}")


def script(name, *args):
    r = subprocess.run([sys.executable, str(SCRIPTS / name), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def course_js(path, course):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("window.COURSE = " + json.dumps(course, ensure_ascii=False) + ";\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------- parse_bank
def t_parse_examview(tmp):
    r = parse(tmp, N("What is price?") + opts("Cost", "Value") + P("ANS: B PTS: 1 DIF: 2 REF: 1-1 Prices")
              + P("NAT: Analytic TOP: Price MSC: Applicative")
              + N("Prices rise.") + P("ANS: T PTS: 1"))
    q = r["q"]
    assert r["profile"] == "examview" and len(q) == 2, r
    assert (q[0]["o"], q[0]["a"], q[0]["flags"]) == (["Cost", "Value"], 1, []), q[0]
    assert q[0]["meta"]["DIF"] == "2" and q[0]["meta"]["REF"] == "1-1 Prices" and q[0]["meta"]["MSC"] == "Applicative", q[0]
    assert q[1]["type"] == "tf" and q[1]["a"] is True, q[1]


def t_parse_exhibit_by_label(tmp):
    q = parse(tmp, P("Table 4-1") + P("alpha") + P("Table 4-2") + P("beta")
              + N("Refer to Table 4-1. Which?") + opts("x", "y") + P("ANS: A")
              + N("Refer to Table 4-1 and Table 4-2. Which?") + opts("x", "y") + P("ANS: A")
              + N("Refer to Table 9-9. Which?") + opts("x", "y") + P("ANS: A")
              + N("No exhibit here.") + opts("x", "y") + P("ANS: A"))["q"]
    assert q[0]["ex"] == "ch1-x01" and not q[0]["flags"], q[0]
    assert q[1]["ex"] == ["ch1-x01", "ch1-x02"], q[1]
    assert q[2]["ex"] == "ch1-x02" and {"exhibit-guessed", "exhibit-label-not-found"} <= set(q[2]["flags"]), q[2]
    assert q[3]["ex"] is None, q[3]


def t_parse_stray_answer(tmp):
    q = parse(tmp, N("Government purchases include spending by C DIF: 2") + opts("cities", "states", "all levels") + N("Next?") + opts("a1", "b1") + P("ANS: A"))["q"]
    assert q[0]["stem"] == "Government purchases include spending by" and q[0]["a"] == 2, q[0]
    assert "answer-recovered" in q[0]["flags"] and q[0]["meta"]["DIF"] == "2", q[0]
    # a letter that is part of the sentence stays when the key says otherwise
    assert pb.split_meta("Oranges are rich in vitamin C DIF: 2", "B")[0] == "Oranges are rich in vitamin C"


def t_parse_equations(tmp):
    frac = ("<m:oMath><m:f><m:num><m:r><m:t>a+b</m:t></m:r></m:num><m:den><m:r><m:t>2</m:t></m:r></m:den></m:f>"
            "<m:sSup><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:oMath>")
    ole = '<w:r><w:object><o:OLEObject ProgID="Equation.DSMT4"/></w:object></w:r>'
    sym = '<w:r><w:sym w:font="Symbol" w:char="F0A3"/></w:r>'
    q = parse(tmp, N("Solve ", frac) + opts("3", "9") + P("ANS: A")
              + N("Evaluate ", ole) + opts("3", "9") + P("ANS: A")
              + N("Profit ", sym) + opts("3", "9") + P("ANS: A"))["q"]
    assert q[0]["stem"] == "Solve (a+b)/2x<sup>2</sup>" and q[0]["flags"] == ["equation"], q[0]
    assert "[?]" in q[1]["stem"] and "equation" in q[1]["flags"], q[1]
    assert q[2]["stem"] == "Profit ≤" and q[2]["flags"] == ["symbol"], q[2]


def t_parse_drawing_text(tmp):
    box = ("<w:r><mc:AlternateContent><mc:Choice><w:drawing><w:txbxContent>" + P("Label $65") + "</w:txbxContent></w:drawing></mc:Choice>"
           "<mc:Fallback><w:pict><w:txbxContent>" + P("Label $65") + "</w:txbxContent></w:pict></mc:Fallback></mc:AlternateContent></w:r>")
    q = parse(tmp, N("Read the figure.", box) + opts("x", "y") + P("ANS: A"))["q"][0]
    assert q["stem"] == "Read the figure." and q["drawingText"] == "Label $65" and "text-in-drawing" in q["flags"], q


def t_parse_generic(tmp):
    cases = {
        "typed numbers": P("1. What is price?") + P("a. Cost") + P("b. Value") + P("Answer: B"),
        "all on one line": P("1. What is price? a. Cost b. Value Answer: B"),
        "options on one line": P("1. What is price?") + P("a. Cost    b. Value") + P("ANS: B"),
        "capital letters": P("1) What is price?") + P("A. Cost") + P("B. Value") + P("Answer: B. Value"),
        "auto stem, typed options": N("What is price?") + P("a. Cost") + P("b. Value") + P("ANS: B"),
        "auto stem and options": N("What is price?") + N("Cost") + N("Value") + P("Answer: B"),
        "answer in words": P("1. What is price?") + P("(a) Cost") + P("(b) Value") + P("Correct answer: Value"),
    }
    for name, body in cases.items():
        r = parse(tmp, body)
        assert len(r["q"]) == 1, (name, r)
        q = r["q"][0]
        assert (q["stem"], q["o"], q["a"]) == ("What is price?", ["Cost", "Value"], 1), (name, q)
    lists = ('<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/></w:lvl></w:abstractNum>'
             '<w:abstractNum w:abstractNumId="2"><w:lvl w:ilvl="0"><w:numFmt w:val="upperLetter"/></w:lvl></w:abstractNum>'
             '<w:num w:numId="7"><w:abstractNumId w:val="1"/></w:num><w:num w:numId="8"><w:abstractNumId w:val="2"/></w:num>')
    two = N("One?", num=7) + N("a1", num=8) + N("b1", num=8) + N("Two?", num=7) + N("a2", num=8) + N("b2", num=8)
    q = parse(tmp, two, "generic", lists)["q"]
    assert [(x["stem"], x["o"]) for x in q] == [("One?", ["a1", "b1"]), ("Two?", ["a2", "b2"])], q
    assert all("incomplete" in x["flags"] for x in q), "no key printed: must be flagged"

    r = parse(tmp, P("Table 4.1") + P("alpha") + P("12. Refer to Table 4.1. Pick, e.g. the best. ") + P("a. x") + P("b. y")
              + P("Answer: A, B") + P("13. It rises.") + P("Answer: False"), "generic")
    q = r["q"]
    assert q[0]["num"] == "12" and q[0]["ex"] == "ch1-x01" and q[0]["type"] == "multi" and q[0]["a"] == [0, 1], q[0]
    assert q[0]["stem"].endswith("e.g. the best."), q[0]
    assert q[1]["type"] == "tf" and q[1]["a"] is False, q[1]


# ---------------------------------------------------------------- crops, fixvml
def t_crops_pages(tmp):
    """A4 pages, repeated openings, stems that differ only after 40 letters, an indented first question."""
    def word(x, y, t):
        return f'<word xMin="{x}" yMin="{y}" xMax="{x + 30}" yMax="{y + 10}">{t}</word>'
    same = "Refer to Table 10-5. In which year was the country's"
    page1 = (word(72, 40, "Header") + word(105, 100, "58.") + word(130, 100.4, f"{same} nominal GDP highest?")
             + word(72, 200, "59.") + word(95, 200, f"{same} real GDP highest?") + word(72, 230, "ANS: C"))
    page2 = word(72, 100, "1.") + word(95, 100, "Which of the following is correct?") + word(72, 300, "2.") + word(95, 300, "Which of the following is correct?")
    f = tmp / "b.html"
    f.write_text(f'<html><body><page width="595.3" height="841.9">{page1}</page><page width="720" height="405">{page2}</page></body></html>', encoding="utf-8")
    pages = crops.read_layout("unused.pdf", str(f))
    assert [(round(p["w"]), round(p["h"])) for p in pages] == [(595, 842), (720, 405)], pages
    qs = [{"id": f"q{i}", "stem": s} for i, s in enumerate(
        [f"{same} nominal GDP highest?", f"{same} real GDP highest?", "Which of the following is correct?", "Which of the following is correct?", "Not in the PDF at all, anywhere"])]
    found, _, missing = crops.locate(qs, pages)
    assert crops.page_map(found) == {"q0": {"page": 1, "num": 58}, "q1": {"page": 1, "num": 59},
                                     "q2": {"page": 2, "num": 1}, "q3": {"page": 2, "num": 2}}, found
    assert missing == ["q4"], missing
    small, big = crops._content_box(612, 792), crops._content_box(1224, 1584)
    assert [round(v * 2) for v in small] == [round(v) for v in big], "crop margins must follow the page size"

    bank, out = tmp / "bank.json", tmp / "pages.json"
    bank.write_text(json.dumps({"q": qs, "x": []}), encoding="utf-8")
    rc, text = script("crops.py", "unused.pdf", f, bank, tmp / "figs", "ch1", "--pages-only", "--pages-out", out)
    assert rc == 0 and "q4" in text, text
    assert json.loads(out.read_text())["q1"] == {"page": 1, "num": 59}
    assert json.loads(bank.read_text())["page_map"]["q0"]["num"] == 58


def t_crops_images(tmp):
    """Two exhibits, one of them at the foot of the previous page. Runs only where Pillow is installed."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return
    w, h = 595, 842
    pages = [{"w": w, "h": h, "rows": [("ANS: A", 72, 300, 310)]},
             {"w": w, "h": h, "rows": [("5. Refer to Figure 1", 72, 90, 100), ("ANS: B", 72, 200, 210), ("6. Refer to Figure 2", 72, 500, 510)]}]
    boxes = [(100, 600, 300, 700), (150, 300, 250, 420)]          # page 1 foot; page 2 between the questions

    def render(pdf, pi, tmp_dir):
        im = Image.new("RGB", (w * 2, h * 2), "white")
        ImageDraw.Draw(im).rectangle([v * 2 for v in boxes[pi]], fill="black")
        return im

    data = {"q": [{"id": "ch1-tb001", "ex": "ch1-x01"}, {"id": "ch1-tb002", "ex": ["ch1-x02"]}],
            "x": [{"id": "ch1-x01", "img": True}, {"id": "ch1-x02", "img": True}, {"id": "ch1-x03", "img": True}]}
    found = {"ch1-tb001": {"page": 2, "num": 5, "y": 90}, "ch1-tb002": {"page": 2, "num": 6, "y": 500}}
    real, crops._render_page = crops._render_page, render
    try:
        with contextlib.redirect_stdout(io.StringIO()) as text:
            assert crops.crop_exhibits("x.pdf", pages, data, found, str(tmp), "ch1") == 2
    finally:
        crops._render_page = real
    assert [x.get("src") for x in data["x"]] == ["ch1-x01.png", "ch1-x02.png", None] and "ch1-x03" in text.getvalue(), data
    for name, (x0, y0, x1, y1) in zip(("ch1-x01.png", "ch1-x02.png"), boxes):
        size = Image.open(tmp / name).size
        assert abs(size[0] - (x1 - x0) * 2 - 24) <= 3 and abs(size[1] - (y1 - y0) * 2 - 24) <= 3, (name, size)


def t_fixvml(tmp):
    f = fixvml.fix_path
    assert f("m0,0l10,10t5,5l20,20") == "m0,0l10,10m15,15l20,20"
    assert f("m2,3l10,10xt5,5l20,20e") == "m2,3l10,10xm7,8l20,20e", "after a close the pen is back at the start"
    assert f("m1,1r,5t,e") == "m1,1l1,6m1,6e", "empty values are 0"
    assert f("m0,0qx5,5l@0,10e") == "m0,0qx5,5l@0,10e", "no relative move: untouched"
    assert f("m@0,0l@1,10t5,5e") is None, "position depends on a formula: must not be guessed"
    assert f("m@0,0l3,4t5,5l@2,6e") == "m@0,0l3,4m8,9l@2,6e", "@ references survive a rewrite"
    src, dst = tmp / "a.docx", tmp / "b.docx"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("word/document.xml", '<a path="m0,0l1,1xt5,5e"/><a path="m@0,0t5,5e"/>')
    assert fixvml.fix_docx(str(src), str(dst)) == (1, 1)
    assert zipfile.ZipFile(dst).read("word/document.xml").decode() == '<a path="m0,0l1,1xm5,5e"/><a path="m@0,0t5,5e"/>'


# ---------------------------------------------------------------- import -> build
def t_import_docx_to_build(tmp):
    body = (P("Table 4-1") + "<w:tbl><w:tr><w:tc>" + P("Price") + "</w:tc><w:tc>" + P("Qty") + "</w:tc></w:tr><w:tr><w:tc>" + P("1") + "</w:tc><w:tc>" + P("9") + "</w:tc></w:tr></w:tbl>"
            + N("Refer to Table 4-1. What is the quantity at a price of 1?") + opts("nine", "ten") + P("ANS: A PTS: 1 DIF: 3 REF: 4-1 Demand") + P("MSC: Applicative")
            + N("Demand slopes down.") + P("ANS: T PTS: 1 DIF: 1 REF: 4-1"))
    bank = docx(tmp / "bank.docx", body)
    pages = tmp / "pages.json"
    pages.write_text(json.dumps({"ch1-tb001": {"page": 3, "num": 7}, "ch1-tb002": {"page": 4, "num": 8}}), encoding="utf-8")
    out = tmp / "src" / "bank" / "ch1"
    args = ("import_bank.py", bank, "--ch", "ch1", "--out", out, "--pages", pages, "--ref-file", "materials/Bank.pdf")
    rc, text = script(*args)
    assert rc == 0, text
    q = json.loads((out / "questions.json").read_text(encoding="utf-8"))
    assert q[0]["diff"] == 3 and q[0]["skill"] == "Application" and q[0]["sec"] == "4-1", q[0]
    assert q[0]["ref"] == {"file": "materials/Bank.pdf", "page": "3", "item": "Q7"} and q[0]["origin"] == "bank", q[0]
    assert not {"meta", "flags", "img", "n"} & set(q[0]), q[0]
    x = json.loads((out / "exhibits.json").read_text(encoding="utf-8"))
    assert isinstance(x, dict) and x["ch1-x01"]["label"] == "Table 4-1" and "<table" in x["ch1-x01"]["html"], x
    why = json.loads((out / "why_template.json").read_text(encoding="utf-8"))
    assert why["ch1-tb002"] == {"why": "", "sec": "4-1"}, why
    queue = json.loads((out / "review_queue.json").read_text(encoding="utf-8"))
    assert [i["id"] for i in queue] == ["ch1-tb001"] and "Table 4-1" in queue[0]["reasons"][0], queue

    rc, text = script(*args)
    assert rc != 0 and "already exists" in text, "a second import must not overwrite ids students use"

    # repairing parse_bank.py's own output by hand and importing that gives the same files
    raw_json, again = tmp / "raw.json", tmp / "again"
    assert script("parse_bank.py", bank, "ch1", raw_json)[0] == 0
    rc, text = script("import_bank.py", "--from-json", raw_json, *args[2:4], "--out", again, *args[6:])
    assert rc == 0, text
    for name in ("questions.json", "exhibits.json", "why_template.json", "review_queue.json"):
        assert (again / name).read_text(encoding="utf-8") == (out / name).read_text(encoding="utf-8"), name

    built, text, _ = build(tmp, {"course.json": base(), "why/ch1.json": {
        "ch1-tb001": {"why": "At a price of 1 the table lists a quantity of nine."},
        "ch1-tb002": {"why": "Buyers want less as the price rises, so demand slopes down.", "doubt": "slide 4 disagrees"}}})
    got = {x["id"]: x for x in built["questions"]}
    assert set(got) == {"ch1-tb001", "ch1-tb002"} and "ch1-x01" in built["exhibits"], built
    assert got["ch1-tb002"]["why"].startswith("Buyers") and got["ch1-tb002"]["whyBy"] == "ai", "tf explanations are merged"
    assert "slide 4 disagrees" in text and "slide 4" not in json.dumps(built), "doubts go to the report, never the app"
    log = json.loads((tmp / "src" / "review_log.json").read_text(encoding="utf-8"))
    assert log["doubts"] == [{"id": "ch1-tb002", "doubt": "slide 4 disagrees"}], log

    raw = tmp / "raw"
    raw.mkdir()
    r = pb.parse_docx(bank, "ch1")
    stops(lambda: build(raw, {"course.json": base(), "bank/a.json": {"q": r["q"], "x": r["x"]}}), "import_bank.py")


def t_import_json(tmp):
    src = tmp / "q.json"
    src.write_text(json.dumps({"questions": [
        {"question": "Pick B", "options": {"A": "one", "B": "two"}, "answer": "B", "page": 5, "num": 2},
        {"id": "ch1-tb050", "stem": "By its words", "choices": ["one", "two"], "answer": "two"},
        {"stem": "True?", "answer": "False"},
        {"stem": "Several", "options": ["a1", "b1", "c1"], "answer": "A, C"},
        {"stem": "No key", "options": ["a1", "b1"]},
        {"stem": "Compute", "type": "num", "parts": [{"label": "x", "a": 2}], "work": "1 + 1"},
        {"stem": "Hard to read [?]", "options": ["a1", "b1"], "answer": 0},
        {"stem": "See the picture", "options": ["a1", "b1"], "answer": 0, "img": "p.png"},
    ]}), encoding="utf-8")
    out = tmp / "o"
    rc, text = script("import_bank.py", "--from-json", src, "--ch", "ch1", "--out", out, "--start", 101)
    assert rc == 0 and "1 incomplete" in text, text
    q = json.loads((out / "questions.json").read_text(encoding="utf-8"))
    assert q[0]["id"] == "ch1-tb101" and q[0]["a"] == 1 and q[0]["ref"]["page"] == "5" and q[0]["ref"]["item"] == "Q2", q[0]
    assert q[1]["id"] == "ch1-tb050" and q[1]["a"] == 1, "an id in the file is kept"
    assert q[2]["type"] == "tf" and q[2]["a"] is False and "o" not in q[2], q[2]
    assert q[3]["type"] == "multi" and q[3]["a"] == [0, 2], q[3]
    assert q[5]["type"] == "num" and q[5]["parts"][0]["a"] == 2, q[5]
    x = json.loads((out / "exhibits.json").read_text(encoding="utf-8"))
    assert x[q[7]["ex"]]["img"] == "p.png", x
    queue = {i["id"]: i["reasons"] for i in json.loads((out / "review_queue.json").read_text(encoding="utf-8"))}
    assert "INCOMPLETE" in queue[q[4]["id"]][0] and "[?]" in queue[q[6]["id"]][0], queue


# ---------------------------------------------------------------- build_course
def t_unicode_and_symbols(tmp):
    c, text, _ = build(tmp, {"course.json": base(questions=[
        mcq("ar1", "ما هو الطلب؟", ["السعر", "الكمية"]), mcq("ar2", "ما هو العرض؟", ["السعر", "الكمية"]),
        mcq("ar3", "ما هو  الطلب", ["الكمية", "السعر"], a=1),
        mcq("s1", "Which way?", ["↑", "↓", "→"]), mcq("s2", "Which sign?", ["≤", "≥", "≠"]), mcq("s3", "Which mark?", [".", ",", ";"]),
        mcq("n1", "Elasticity is -1.5, so demand is", ["high", "low"]), mcq("n2", "Elasticity is 1.5, so demand is", ["high", "low"]),
        mcq("n3", "Elasticity is 15, so demand is", ["high", "low"]), mcq("n4", "Elasticity is −1.5, so demand is:", ["High", "Low"]),
        mcq("p1", "Expand x<sup>2</sup>", ["high", "low"]), mcq("p2", "Expand x2", ["high", "low"]),
        mcq("gone1", "Lost formulas", ["", ""]), mcq("gone2", "Lost formulas too", ["<b></b>", " . ", " . "]),
        mcq("img", "Pictures", ['<img src="a.png">', '<img src="b.png">']),
    ])})
    q = {x["id"]: x for x in c["questions"]}
    dup = {k: v["dup"] for k, v in q.items() if v.get("dup")}
    assert dup == {"ar3": "ar1", "n4": "n1"}, dup
    assert "gone1" not in q and "gone2" not in q and len(q) == 13, sorted(q)
    assert "gone1" in text and "gone2" in text and "no option can be read" in text, text
    assert bc.fingerprint("1,500 units") == bc.fingerprint("1500 units") != bc.fingerprint("1 500 units")
    assert bc.fingerprint(".5") == bc.fingerprint("0.5") and bc.fingerprint("long-term") == bc.fingerprint("long term")
    assert bc.fingerprint("x - y") != bc.fingerprint("x + y") and bc.fingerprint("5 < 6") != bc.fingerprint("5 > 6")


def t_scope_names_every_id(tmp):
    c, text, _ = build(tmp, {"course.json": base(
        chapters=[{"id": "ch1", "n": 1, "title": "One"}, {"id": "ch2", "n": 2, "title": "Two"}], scope=["ch1"],
        questions=[mcq("q1", "A", ["x", "y"])] + [dict(mcq(f"ch2-tb{i:03d}", f"S{i}", ["x", "y"]), ch="ch2") for i in (1, 2, 3, 7)])})
    assert [x["id"] for x in c["questions"]] == ["q1"]
    assert "ch2-tb001…ch2-tb003, ch2-tb007" in text, text


def t_why_all_types(tmp):
    qs = [mcq("m", "S", ["a", "b"]), {"id": "t", "type": "tf", "a": True}, {"id": "u", "type": "multi", "o": ["a", "b"], "a": [0]},
          {"id": "n", "type": "num", "parts": [{"a": 1}], "work": "w"}, {"id": "c", "type": "cloze", "stem": "{{1}}", "a": [["x"]]},
          {"id": "h", "type": "match", "pairs": [["a", "b"], ["c", "d"]]}, {"id": "o", "type": "order", "items": ["a", "b"]},
          {"id": "s", "type": "short", "model": "m"}, {"id": "e", "type": "essay", "model": "m"}]
    qs = [{"stem": "Stem", "ch": "ch1", **q} for q in qs]
    whys = {q["id"]: {"why": "Because."} for q in qs}
    c, text, _ = build(tmp, {"course.json": base(questions=qs), "why/a.json": {**whys, "nobody": {"why": "x"}}})
    assert all(q.get("why") == "Because." for q in c["questions"]), c["questions"]
    assert "unknown questions 1: nobody" in text, text
    c, text, _ = build(tmp, {"course.json": base(questions=qs, whyTypes=["mcq"])})
    assert sum("why" in q for q in c["questions"]) == 1 and "left out by whyTypes 8" in text, text


def t_sections(tmp):
    notes = '<h3 id="s-1-1">A</h3><p>x</p><h3 id="s-1-4" data-kind="class">Case</h3><p>x</p><h3 id="s-1-5">T</h3><p>x</p>'
    secs = [{"id": "1-1", "ch": "ch1", "title": "From costs to profit", "merged": ["1-2"]}, {"id": "1-2", "ch": "ch1", "title": "B", "merged": "1-3"},
            {"id": "1-3", "ch": "ch1", "title": "C"}, {"id": "1-4", "ch": "ch1", "title": "Pricing case"},
            {"id": "1-5", "ch": "ch1", "title": "Tools", "kind": "class"}]
    c, _, _ = build(tmp, {"course.json": base(sections=secs, questions=[mcq("q", "S", ["a", "b"], sec="1-3")],
                                              cards=[{"id": "k", "ch": "ch1", "sec": "1-3", "front": "f", "back": "b"}]), "notes/ch1.html": notes})
    assert c["secAlias"] == {"1-2": "1-1", "1-3": "1-1"} and c["questions"][0]["sec"] == "1-1" and c["cards"][0]["sec"] == "1-1", c
    assert {s["id"]: s.get("kind") for s in c["sections"]} == {"1-1": None, "1-4": "class", "1-5": "class"}, c["sections"]
    kind = lambda t: bc._is_class_section({"title": t}, "<h3>x</h3>")
    assert kind("From class: tools and policy") and kind("From session 1: the manager") and kind("From lecture 3")
    assert not kind("From costs to profit") and not kind("From class struggle to markets") and not kind("From lecture halls to markets")
    stops(lambda: bc._merge_aliases([{"id": "a", "merged": ["b"]}, {"id": "b", "merged": ["a"]}]), "circle")
    stops(lambda: bc._merge_aliases([{"id": "a", "merged": ["a"]}]), "circle")
    stops(lambda: bc._merge_aliases([{"id": "a", "merged": ["c"]}, {"id": "b", "merged": ["c"]}]), "both")


def t_duplicates_keep_history(tmp):
    bank = mcq("ch1-tb001", "What is demand?", ["x", "y"], origin="bank")
    slide = mcq("ch1-sl01", "What is demand?", ["y", "x"], a=1, origin="slides")
    dups = lambda c: {q["id"]: q["dup"] for q in c["questions"] if q.get("dup")}
    c, _, _ = build(tmp, {"course.json": base(), "bank/a.json": [bank], "questions/l.json": [slide]})
    assert dups(c) == {"ch1-sl01": "ch1-tb001"}, "fresh build: the bank question is the original"
    # a slide question students already have stays the original when a bank arrives later
    late = tmp / "late"
    c, _, _ = build(late, {"course.json": base(), "questions/l.json": [slide]})
    c, text, _ = build(late, {"bank/a.json": [dict(bank, a=1)]})
    assert dups(c) == {"ch1-tb001": "ch1-sl01"} and "answer key is different" in text, text
    js = tmp / "c" / "course" / "course.js"
    rc, text = script("check_course.py", course_js(js, c))
    assert "dup" not in text, text
    stops(lambda: build(tmp / "loop", {"course.json": base(questions=[mcq("a", "1", ["x", "y"], dup="b"), mcq("b", "2", ["x", "y"], dup="a")])}), "circle")


def t_card_ids(tmp):
    old = [{"ch": "ch1", "front": "Alpha", "back": "1"}, {"ch": "ch1", "front": "Beta", "back": "2"}]
    new = {"ch": "ch1", "front": "Brand new", "back": "n"}
    ids = lambda c: {x["front"]: x["id"] for x in c["cards"]}
    c, text, _ = build(tmp, {"course.json": base(cards=old)})
    assert ids(c) == {"Alpha": "k-ch1-01", "Beta": "k-ch1-02"} and "note: 2 card(s)" in text, text
    out = tmp / "out" / "course.js"
    course_js(out, dict(c, build="abc123"))                      # stamped, so students may have it
    c, text, _ = build(tmp, {"course.json": base(cards=[new] + old)})
    assert ids(c) == {"Brand new": "k-ch1-03", "Alpha": "k-ch1-01", "Beta": "k-ch1-02"}, "inserting a card must not move the others"
    assert "WARNING: 3 card(s) have no id" in text, text
    c, _, _ = build(tmp, {"course.json": base(cards=[new, old[1]])})
    assert ids(c)["Beta"] == "k-ch1-02" and "k-ch1-01" not in ids(c).values(), "a retired id is not handed to another card"
    stops(lambda: build(tmp, {"course.json": base(cards=old, strictCardIds=True)}), "without an id", "Alpha")
    stops(lambda: build(tmp, {"course.json": base(cards=old)}, require_card_ids=True), "without an id")
    c, _, _ = build(tmp, {"course.json": base(cards=[dict(old[0], id="k-ch1-09")], strictCardIds=True)})
    assert ids(c) == {"Alpha": "k-ch1-09"} and "strictCardIds" not in c
    # a new app folder still holds the sample course: its cards are not this course's history
    course_js(out, base(id="demo", build="x", cards=[dict(old[0], id="k-ch1-07")]))
    c, text, _ = build(tmp, {"course.json": base(cards=old)})
    assert ids(c)["Alpha"] == "k-ch1-01" and "WARNING" not in text, text


def t_verify_scripts(tmp):
    files = {"course.json": base(questions=[mcq("q", "S", ["a", "b"])]), "verify/ch1.py": "from _h import near\nassert near(600/1.1, 545.45)\n",
             "verify/_h.py": "def near(a, b): return abs(a - b) < .01\n"}
    c, text, rc = build(tmp, files)
    assert rc == 0 and "verify: 1 of 1 scripts passed" in text, text
    before = (tmp / "out" / "course.js").read_bytes()
    c, text, rc = build(tmp, {"verify/ch2.py": "assert 2 + 2 == 5, 'ch2-a01 is wrong'\n", "course.json": base(title="Changed")})
    assert rc != 0 and "verify FAILED: ch2.py" in text and "ch2-a01 is wrong" in text, text
    assert (tmp / "out" / "course.js").read_bytes() == before, "a failed check must leave the app as it was"
    _, text, rc = build(tmp, {}, skip_verify=True)
    assert rc == 0 and "verify" not in text, text


def t_ledger(tmp):
    led = [{"file": "materials/a.pdf", "pages": 63, "ch": "ch1", "status": "partial", "produced": ["pp. 1–25: digests/ch1.md", "p. 30: figure"]},
           {"file": "materials/b.pdf", "pages": 10, "status": "done", "produced": ["slides 1-8: notes", "pp. 9, 10: skipped, bibliography"]},
           {"file": "materials/c.pdf", "status": "pending"}, {"file": "materials/d.pdf", "pages": 3, "status": "finished"}, {"status": "done"},
           {"file": "materials/e.txt", "sha256": "0" * 64, "pages": 1, "status": "done", "produced": ["p. 1: cards"]}]
    (tmp / "materials").mkdir()
    (tmp / "materials" / "e.txt").write_text("new text")
    c, text, rc = build(tmp, {"course.json": base(), "sources.json": led})
    assert rc == 0 and "coverage: 2 sources digested, 2 pending/partial" in text, text
    assert "a.pdf: pages not accounted for: 26–29, 31–63" in text and "b.pdf" not in text and "c.pdf: not read yet" in text, text
    assert "d.pdf: status must be" in text and 'entry 5: needs "file"' in text and "e.txt: the file changed" in text, text
    assert "sources" not in c, "the ledger is not course.yaml's `sources` list"
    stops(lambda: build(tmp, {"sources.json": '{"a": 1}'}), "sources.json must be a list")


# ---------------------------------------------------------------- check_course
def t_baseline(tmp):
    old = base(sections=[{"id": "1-1", "ch": "ch1", "title": "A"}, {"id": "1-2", "ch": "ch1", "title": "B"}], questions=[
        mcq("m", "Pick", ["one", "two", "three"], a=0), {"id": "t", "ch": "ch1", "type": "tf", "stem": "T", "a": True},
        {"id": "n", "ch": "ch1", "type": "num", "stem": "N", "parts": [{"a": 2.5}], "work": "w"},
        {"id": "c", "ch": "ch1", "type": "cloze", "stem": "{{1}}", "a": [["market"]]},
        {"id": "o", "ch": "ch1", "type": "order", "stem": "O", "items": ["x", "y"]}],
        cards=[{"id": f"k{i}", "ch": "ch1", "front": f, "back": "b"} for i, f in enumerate(["Opportunity cost", "Law of demand", "Price ceiling"])])

    def diff(edit, **allow):
        new = copy.deepcopy(old)
        edit(new, {q["id"]: q for q in new["questions"]}, new["cards"])
        return cc.compare_baseline(old, new, **allow)

    assert diff(lambda c, q, k: None) == ([], [], "baseline: +0 added, ~0 changed, -0 removed (questions); +0/-0 (cards)")
    fine = [lambda c, q, k: q["m"].update(o=["two", "one", "three"], a=1), lambda c, q, k: q["m"].update(o=["One!", "two", "three"]),
            lambda c, q, k: q["m"].update(o=["first", "two", "three"]), lambda c, q, k: q["c"].update(a=[["market", "mkt"]]),
            lambda c, q, k: k[0].update(front="Opportunity cost (OC)"), lambda c, q, k: k[1].update(front="Demand law")]
    for i, e in enumerate(fine):
        assert diff(e)[0] == [], (i, diff(e))
    wrong = {"answer changed": lambda c, q, k: q["m"].update(a=1), "answer changed ": lambda c, q, k: q["m"].update(o=["two", "one", "three"]),
             "True -> False": lambda c, q, k: q["t"].update(a=False), "[2.5] -> [2.6]": lambda c, q, k: q["n"].update(parts=[{"a": 2.6}]),
             "type changed": lambda c, q, k: q["m"].update(type="multi", a=[0]), "order changed": lambda c, q, k: q["o"].update(items=["y", "x"]),
             "accepted answers": lambda c, q, k: q["c"].update(a=[["final"]]), "question m was removed": lambda c, q, k: c["questions"].pop(0),
             "card k0 was removed": lambda c, q, k: k.pop(0), "now a different card": lambda c, q, k: k[0].update(front="Elastic supply curve"),
             "course id changed": lambda c, q, k: c.update(id="other")}
    for want, e in wrong.items():
        got = diff(e)[0]
        assert len(got) == 1 and want.strip() in got[0], (want, got)

    def shift(c, q, k):
        fronts = [x["front"] for x in k]
        k[1]["front"], k[2]["front"] = fronts[0], fronts[1]
    assert sum("Ids have shifted" in p for p in diff(shift)[0]) == 2, diff(shift)
    assert diff(lambda c, q, k: q["m"].update(a=1), allow_answer={"m"})[0] == []
    assert diff(lambda c, q, k: c["questions"].pop(0), allow_remove={"m"})[0] == []
    assert diff(lambda c, q, k: k[0].update(id="k9", aliases=["k0"]))[0] == [], "a renamed card with an alias keeps its progress"
    assert "1-2" in diff(lambda c, q, k: c["sections"].pop())[1][0]
    assert diff(lambda c, q, k: (c["sections"].pop(), c.update(secAlias={"1-2": "1-1"})))[1] == []

    new = copy.deepcopy(old)
    new["questions"][0]["a"] = 1
    new["questions"].append(mcq("m2", "New", ["x", "y"]))
    new["cards"].pop()
    a, b = course_js(tmp / "old.js", old), course_js(tmp / "new.js", new)
    rc, text = script("check_course.py", b, "--baseline", a)
    assert rc == 1 and "baseline: +1 added, ~1 changed, -0 removed (questions); +0/-1 (cards)" in text and "card k2 was removed" in text, text
    rc, text = script("check_course.py", b, "--baseline", a, "--allow-answer-fix", "m", "--allow-remove", "k2")
    assert "baseline: question" not in text and "baseline: card" not in text, text


def t_build_with_baseline(tmp):
    """--baseline may name the file the build is about to replace."""
    q = mcq("q1", "Pick", ["one", "two"], origin="bank", ref={"file": "f", "page": "1"})
    app = tmp / "app"
    files = {"course.json": base(), "bank/a.json": [q]}
    build(tmp, files, out=app)
    built = subprocess.run([sys.executable, str(SCRIPTS / "build_course.py"), str(tmp / "src"), str(app), "--baseline", str(app), "--no-stamp"],
                           capture_output=True, text=True, encoding="utf-8").stdout
    assert "+0 added, ~0 changed, -0 removed" in built, built
    (tmp / "src" / "bank" / "a.json").write_text(json.dumps([dict(q, id="q2")]), encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPTS / "build_course.py"), str(tmp / "src"), str(app), "--baseline", str(app), "--no-stamp"],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1 and "question q1 was removed" in r.stdout, r.stdout


def t_unsure_marks(tmp):
    c = base(questions=[mcq("q1", "Read [?] here", ["x", "y"])], notes={"ch1": "<h3>A</h3><p>ok [ ? ]</p>"},
             cards=[{"id": "k", "ch": "ch1", "front": "f", "back": "b [?]"}], formulas={"items": [{"id": "f1", "name": "n", "f": "x = [?]"}]},
             frameworks={"items": [{"id": "w1", "body": "[?]"}]}, essay={"prompts": [{"id": "e1", "prompt": "p [?]"}]})
    js = course_js(tmp / "c.js", c)
    rc, text = script("check_course.py", js, "--strict")
    assert rc == 1 and text.count("  - ") >= 6, text
    for place in ("notes.ch1", "questions q1.stem", "cards k.back", "formulas.items f1.f", "frameworks.items w1.body", "essay.prompts e1.prompt"):
        assert f"  - {place}: [?] left" in text, (place, text)
    rc, text = script("check_course.py", js)
    assert rc == 0 and "  ! notes.ch1: [?] left" in text, text


def t_spoiled(tmp):
    hit = lambda text, **part: cc._spoiled_check(f"<p>{text}</p><!--check:q-->", "q", {"parts": [part]})
    assert hit("the share is 25%", a=0.25) and hit("a rate of 0.25", a=25, unit="%") and hit("25 percent of it", a=0.25)
    assert hit("a rate of .25", a=25, unit="percent") and hit("33.3% of it", a=0.333) and hit("it is 25% here", a=25, unit="%")
    assert hit("total 2,040 units", a=2040) and hit("a loss of −5", a=-5) and hit("corner (3,4)", a=4)
    assert not hit("price $2.50 and Figure 4.5", a=5) and not hit("a gain of 5", a=-5) and not hit("x1 and x2", a=1)
    assert not hit("25% of it", a=2.5) and not hit("0.25 kg", a=25, unit="kg"), "0.25 only gives away 25 when it is a percentage"
    assert not cc._spoiled_check("<p>it is 5</p><!--check:q-->", "q", {"parts": [{"a": 5}, {"a": 6}]}), "one part still has to be worked out"


# ---------------------------------------------------------------- check_why
def t_check_why(tmp):
    qs = [mcq("q1", "At a price of $3 buyers want 6 cones and sellers offer 10. What happens?", ["surplus", "shortage"], sec="1-1"),
          {"id": "q2", "type": "tf", "stem": "A price ceiling above equilibrium is binding.", "a": False, "sec": "1-1"},
          {"id": "q3", "type": "num", "stem": "Find the area of the rectangle.", "parts": [{"label": "Area", "a": 20}], "sec": "1-1"},
          {"id": "q4", "type": "mcq", "stem": "ما الذي يحدث عندما يرتفع السعر؟", "o": ["ينخفض الطلب", "يرتفع الطلب"], "a": 0}]
    good = {"q1": {"why": "Sellers offer 10 but buyers want only 6, so 4 cones are left over and the price is pushed down."},
            "q2": {"why": "A ceiling above equilibrium changes nothing, because the market price is already below the legal maximum.", "doubt": "p. 9 says binding"},
            "q3": {"why": "The correct answer is 20 because area is length times width, and 5 × 4 gives twenty square units here."},
            "q4": {"why": "عندما يرتفع السعر يشتري الناس كمية أقل من السلعة، ولذلك تتحرك الكمية المطلوبة إلى أسفل على المنحنى.", "sec": "1-1"}}
    n, bad = cw.check_why(qs, good)
    assert n == 4 and bad == [], bad
    assert cw.doubts(good) == [("q2", "p. 9 says binding")]
    say = lambda w, **k: [b[1] for b in cw.check_why(qs[:1], {"q1": {"why": w, **k}})[1]]
    filler = "This is a fundamental idea that every student should know very well before sitting the final examination."
    assert "generic" in say(filler)[0], say(filler)
    lazy = "This is the correct answer. The other options are incorrect. As explained in the chapter, review the notes again."
    assert "filler" in say(lazy)[0], say(lazy)
    assert any("doubt" in b for b in say(good["q1"]["why"], doubt=["x"])) and any("letter" in b for b in say(good["q1"]["why"] + " So option A is wrong."))
    twice = {"q1": good["q1"], "q2": {"why": good["q1"]["why"]}}
    assert any("same explanation as q1" in b[1] for b in cw.check_why(qs[:2], twice)[1])

    (tmp / "q.json").write_text(json.dumps(qs), encoding="utf-8")
    (tmp / "w.json").write_text(json.dumps(good), encoding="utf-8")
    (tmp / "course.json").write_text(json.dumps(base(sections=[{"id": "1-1"}])), encoding="utf-8")
    rc, text = script("check_why.py", "--in", tmp / "q.json", "--out", tmp / "w.json", "--sections", tmp)
    assert rc == 0 and "problems 0" in text and "? q2 p. 9 says binding" in text, text


# ---------------------------------------------------------------- preflight
def t_preflight(tmp):
    rc, text = script("preflight.py")
    assert rc == 0, text
    for name in ("pillow", "playwright", "lxml", "python-docx", "python-pptx", "pymupdf", "pyyaml", "node", "pdftotext", "pdftoppm", "soffice", "tesseract"):
        assert f"  {name}" in text, (name, text)
    rows = [{"name": n, "ok": False, "group": g, "kind": k, "use": ""} for n, g, k in
            [(p[1], p[2], "python") for p in preflight.PACKAGES] + [(t[1], t[2], "tool") for t in preflight.TOOLS]]
    cmds = preflight.install_commands(rows, "apt")
    assert "python-pptx" in cmds[0] and "playwright install chromium" in cmds[1] and cmds[2] == "sudo apt install -y nodejs poppler-utils libreoffice tesseract-ocr", cmds
    assert "brew install poppler" in preflight.install_commands(rows, "brew")
    lack = lambda **ok: preflight.lacking([dict(r, ok=ok.get(r["name"].replace("-", "_"), False)) for r in rows], "extract")
    assert "pdftotext" in lack() and "tesseract" not in lack()
    assert "pdftotext" not in lack(pymupdf=True) and "pymupdf" not in lack(pdftotext=True, pdftoppm=True)
    real, preflight.survey = preflight.survey, lambda: rows
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            assert preflight.main([]) == 0 and preflight.main(["--require-browser"]) == 1 and preflight.main(["--require-extract"]) == 1
    finally:
        preflight.survey = real
    assert "python-pptx" in (SCRIPTS.parent / "requirements.txt").read_text(encoding="utf-8")


def main():
    tests = [(n, f) for n, f in globals().items() if n.startswith("t_") and callable(f)]
    failed = 0
    for name, fn in tests:
        with tempfile.TemporaryDirectory() as td:
            try:
                fn(Path(td))
            except (Exception, SystemExit) as e:  # report every failure, then exit 1
                failed += 1
                print(f"FAIL {name}: {type(e).__name__}: {str(e)[:1500]}")
    if failed:
        print(f"{failed} of {len(tests)} failed")
        return 1
    print(f"t_digestion: ok ({len(tests)} tests)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""The independent verification loop (scripts/verify_loop.py): what must be checked, what counts as evidence, when it passes."""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import verify_loop as V

SVG = '<svg class="{c}" viewBox="0 0 10 10" aria-label="Demand"><text class="fig-t m c-3">20</text><text class="fig-t b">Demand curve</text><text class="fig-t">$2.00</text>{x}</svg>'


def fig(wide="", phone="", cap="At $2.00 buyers want more"):
    return f'<figure class="fig has-n">{SVG.format(c="fig-w", x=wide)}{SVG.format(c="fig-n", x=phone)}<figcaption><span class="fn">Figure 1.1</span>{cap}</figcaption></figure>'


def course(n=60):
    ref = {"file": "bank.docx", "page": "3"}
    qs = [{"id": f"ch1-tb{i:03}", "ch": "ch1", "sec": "1-1", "type": "mcq", "stem": f"Question {i}", "o": ["one", "two", "three"], "a": 1, "ref": ref} for i in range(n)]
    qs.append({"id": "ch1-n1", "ch": "ch1", "sec": "1-1", "type": "num", "stem": "Cost?", "parts": [{"label": "Total", "a": 1200, "unit": "$"}], "ref": {"file": "slides.pdf", "page": "9"}})
    return {"chapters": [{"id": "ch1"}], "sections": [{"id": "1-1", "ch": "ch1", "title": "S"}], "questions": qs,
            "cards": [{"id": "k1", "sec": "1-1", "front": "Demand", "back": "A schedule"}],
            "notes": {"ch1": '<h3 id="s-1-1">S</h3><p>Text.</p>' + fig() + '<table><tr><th>a</th><th>b</th></tr><tr><td>1</td><td>2</td></tr></table><footer class="src">Lecture 1</footer>'},
            "formulas": {"items": [{"id": "tc", "ch": "ch1", "name": "Total cost", "f": "TC = F + vQ"}]}}


class Case:
    def __init__(self, td, C):
        self.src, self.js, self.C = td / "course-src", td / "course.js", C
        self.src.mkdir(exist_ok=True)
        self.write()

    def write(self):
        self.js.write_text("window.COURSE = " + json.dumps(self.C) + ";", encoding="utf-8")

    def run(self, cmd, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = V.main([cmd, str(self.src), str(self.js), *extra])
        return rc, out.getvalue()

    def plan(self):
        rc, text = self.run("plan", "--no-render")
        assert rc == 0, text
        led = V.load_ledger(self.src)
        p = self.src / "verification" / f"round-{led['round']}" / "packet-ch1.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"items": []}

    def answer(self, packet, who="A", **over):
        items = []
        for e in packet["items"]:
            f = {"id": e["id"], "verdict": "ok", "evidence": "source p. 3"}
            if e["kind"] == "question":
                f["answer"] = [1200] if e["in_app"]["type"] == "num" else "B"
            if e["kind"] == "figure":
                f["seen"] = "Demand curve, $2.00"
            f.update(over.get(e["id"].replace(":", "_").replace("-", "_"), {}))
            items.append(f)
        p = self.src / f"found-{who}.json"
        p.write_text(json.dumps({"verifier": who, "items": items}), encoding="utf-8")
        return self.run("record", str(p))


def t_full_round_passes_then_only_changes_reopen(td):
    c = Case(td, course())
    assert c.run("status")[0] == 1
    pk = c.plan()
    kinds = {e["kind"] for e in pk["items"]}
    assert kinds == {"question", "figure", "table", "notes", "formula"}, kinds
    assert sum(e["kind"] == "question" for e in pk["items"]) == 6 + 1            # 10% of 60, plus the calculation
    rc, text = c.answer(pk)
    assert rc == 0 and "PASS" in text, text
    assert "Nothing to verify" in c.run("plan")[1]
    c.C["questions"].append(dict(c.C["questions"][0], id="ch1-n2", type="num", parts=[{"label": "x", "a": 5}]))
    c.C["formulas"]["items"][0]["f"] = "TC = F - vQ"
    c.write()
    assert {e["id"] for e in c.plan()["items"]} == {"q:ch1-n2", "m:tc"}
    assert "1 changed since it was verified" in c.run("status")[1]


def t_packet_never_shows_the_key(td):
    for e in Case(td, course()).plan()["items"]:
        if e["kind"] == "question":
            text = json.dumps(e)
            assert "1200" not in text and '"a"' not in text and "correct" not in text.lower(), text


def t_different_answer_is_wrong_and_widens_the_sample(td):
    c = Case(td, course())
    pk = c.plan()
    q = next(e["id"] for e in pk["items"] if e["id"].startswith("q:ch1-tb"))
    rc, text = c.answer(pk, **{q.replace(":", "_").replace("-", "_"): {"answer": "C"}})
    assert rc == 1 and "the app says" in text, text
    c.C["questions"][int(q[-3:])]["a"] = 2                                      # the verifier was right: fix it
    c.write()
    assert sum(e["kind"] == "question" for e in c.plan()["items"]) == 60 - 5    # every question from that file now
    assert "q:ch1-n1" not in V.required([], V.load_ledger(c.src))


def t_dispute_needs_a_second_verifier(td):
    c = Case(td, course())
    bad = {"m_tc": {"verdict": "wrong", "note": "slide says F + vQ + s"}}
    assert c.answer(c.plan(), **bad)[0] == 1
    pk = c.plan()
    assert [e["id"] for e in pk["items"]] == ["m:tc"] and "DIFFERENT" in pk["items"][0]["disputed"]
    rc, text = c.answer(pk, who="A")
    assert rc == 1 and "different verifier" in text.lower(), text
    assert c.answer(pk, who="B")[0] == 0


def t_an_overruled_verifier_does_not_widen_the_sample(td):
    c = Case(td, course())
    pk = c.plan()
    q = next(e["id"] for e in pk["items"] if e["id"].startswith("q:ch1-tb"))
    c.answer(pk, **{q.replace(":", "_").replace("-", "_"): {"answer": "A"}})
    c.answer({"items": [e for e in c.plan()["items"] if e["id"] == q]}, who="B")
    items = V.collect(c.C)
    assert sum(k.startswith("q:ch1-tb") for k in V.required(items, V.load_ledger(c.src))) == 6


def t_lazy_reports_are_refused(td):
    c = Case(td, course())
    pk = c.plan()
    for over, why in (({"n_1_1": {"evidence": ""}}, "needs evidence"), ({"q_ch1_n1": {"answer": None}}, "your own answer"), ({"q_ch1_n1": {"answer": ["lots"]}}, "not a number"),
                      ({"f_1_1_1": {"seen": ""}}, "missing from 'seen'"), ({"f_1_1_1": {"seen": "2.00"}}, "too few of the labels"), ({"m_tc": {"verdict": "wrong"}}, "say what is wrong"), ({"m_tc": {"verdict": "fine"}}, "verdict must be")):
        rc, text = c.answer(pk, **over)
        assert rc == 1 and why in text, (over, text)
        (V.ledger_path(c.src)).unlink()
        c.plan()


def t_verdict_belongs_to_the_version_that_was_read(td):
    c = Case(td, course())
    pk = c.plan()
    c.C["formulas"]["items"][0]["f"] = "TC = F"                                 # rebuilt while the verifier was reading
    c.write()
    rc, text = c.answer(pk)
    assert rc == 1 and "1 changed since it was verified" in text, text


def t_review_queue_is_always_checked(td):
    c = Case(td, course())
    q = c.src / "bank" / "ch1" / "review_queue.json"
    q.parent.mkdir(parents=True)
    ids = [f"ch1-tb{i:03}" for i in range(20, 40)]
    q.write_text(json.dumps([{"id": i, "reasons": ["equation"]} for i in ids]), encoding="utf-8")
    assert {"q:" + i for i in ids} <= {e["id"] for e in c.plan()["items"]}


def t_figure_and_table_flags(td):
    flags = lambda *a: V.figure_flags(*V.split_figure(fig(*a)), "")
    assert flags() == []
    assert flags('<text class="fig-t">45</text>') == ["only in the desktop drawing: 45"]
    assert flags("", '<text class="fig-t">−7</text>') == ["only in the phone drawing: -7"]
    assert flags('<text class="fig-t m c-3">45</text>') == [], "axis ticks may differ"
    assert flags("", "", "Costs reach $19,200") == ["in the caption but not in the drawing or the text: 19200"]
    assert V.figure_flags(SVG.format(c="fig-w", x=""), "", "", "") == ["no phone drawing"]
    assert V.table_flags("<table><tr><td>1</td><td>2</td></tr><tr><td>1</td></tr></table>")
    assert not V.table_flags('<table><tr><td rowspan="2">1</td><td>2</td></tr><tr><td>3</td></tr><tr><td colspan="2">4</td></tr></table>')
    assert V.numbers("1,200 − 50, −3.5, 10 - 4, D1") == {1200.0, 50.0, -3.5, 10.0, 4.0}


def t_every_answer_type_compares(td):
    same = V.same_answer
    assert same({"type": "multi", "a": [0, 2]}, "C, A") is True and same({"type": "multi", "a": [0, 2]}, ["A"]) is False
    assert same({"type": "tf", "a": False}, "False") is True and isinstance(same({"type": "tf", "a": False}, "maybe"), str)
    num = {"type": "num", "parts": [{"a": 1200}, {"a": -3.5, "tol": 0}]}
    assert same(num, ["$1,200", "−3.5"]) is True and same(num, [1200, 3.5]) is False and isinstance(same(num, [1]), str)
    assert same({"type": "cloze", "a": [["States", "state"], "value"]}, ["state", "Value"]) is True
    assert same({"type": "order", "items": ["<b>One</b>", "Two"]}, ["one", "two"]) is True and same({"type": "order", "items": ["One", "Two"]}, ["Two", "One"]) is False
    assert same({"type": "match", "pairs": [["a", "x"], ["b", "y"]]}, {"b": "y", "a": "x"}) is True


def t_damaged_ledger_is_not_overwritten(td):
    c = Case(td, course())
    c.plan()
    V.ledger_path(c.src).write_text("{oops", encoding="utf-8")
    try:
        c.run("plan", "--no-render")
    except SystemExit as e:
        assert "damaged" in str(e) and V.ledger_path(c.src).read_text(encoding="utf-8") == "{oops"
    else:
        raise AssertionError("a damaged ledger was accepted")


def t_sample_course_renders_and_plans(td):
    js = ROOT / "assets" / "template" / "course" / "course.js"
    with contextlib.redirect_stdout(io.StringIO()) as out:
        assert V.main(["plan", str(td), str(js)]) == 0
    pk = [e for f in (td / "verification" / "round-1").glob("packet-*.json") for e in json.loads(f.read_text(encoding="utf-8"))["items"]]
    figs = [e for e in pk if e["kind"] == "figure"]
    assert figs and all((td / "verification" / "round-1" / e[k]).stat().st_size > 2000 for e in figs for k in ("image_wide", "image_phone")), out.getvalue()


def main():
    tests = [(n, f) for n, f in globals().items() if n.startswith("t_") and callable(f)]
    failed = 0
    for name, fn in tests:
        with tempfile.TemporaryDirectory() as td:
            try:
                fn(Path(td))
            except (Exception, SystemExit) as e:
                failed += 1
                print(f"FAIL {name}: {type(e).__name__}: {str(e)[:900]}")
    print(f"{failed} of {len(tests)} failed" if failed else f"t_verify: ok ({len(tests)} tests)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

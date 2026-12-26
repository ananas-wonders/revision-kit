"""The visual review loop: it covers every page, refuses careless reports, reopens what changed and gates the upload zip.

usage: python tests/t_visual_review.py [app-folder]   (default: the sample app)
"""
import io
import json
import re
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "scripts"))
import visual_review as vr  # noqa: E402
from update_courses import visual_state  # noqa: E402


def report(folder, name, items, **top):
    p = folder / f"{name}.json"
    p.write_text(json.dumps({"reviewer": name, "built_this": False, "items": items, **top}), encoding="utf-8")
    return str(p)


def main():
    app0 = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else KIT / "assets/template"
    tmp = Path(tempfile.mkdtemp(prefix="look_"))
    try:
        app, src = tmp / "app", tmp / "course-src"
        shutil.copytree(app0, app, ignore=shutil.ignore_patterns("sync-data"))
        src.mkdir()
        # a few pages are enough to test the loop; the list itself is checked in full
        C, every = vr.load_course(app / "course/course.js"), vr.course_items(vr.load_course(app / "course/course.js"))
        off = {c["id"] for c in C["chapters"] if c.get("defaultOff")}
        ids = [i[0] for i in every]
        assert len(ids) == len(set(ids)), "ids are unique"
        assert {f"read:{s['id']}" for s in C["sections"] if s["ch"] not in off} <= set(ids), "every section on the exam is looked at"
        assert {f"method:{m['id']}" for m in (C.get("frameworks") or {}).get("items", []) if m.get("ch") not in off} <= set(ids), "every method is looked at"
        few = ["cover", "home"] + [i for i in ids if i.startswith("read:")][:2]
        real = vr.course_items
        vr.course_items = lambda c: [i for i in real(c) if i[0] in few]
        run = lambda f, *a: (lambda b: (f(*a), b.getvalue()))(io.StringIO())
        look = lambda: vr.Review(src / "verification", app, False)

        def say(f, *a):
            b = io.StringIO()
            with redirect_stdout(b):
                rc = f(*a)
            return rc, b.getvalue()

        ok, need, line = visual_state(app)
        assert not ok and not need and "Recommended" in line, "a live course without a review only gets a reminder"
        rc, out = say(vr.plan, look(), False)
        assert rc == 1 and "4 pages" in out, out
        d = src / "verification/look-1"
        pack = json.loads((d / "packet-1.json").read_text(encoding="utf-8"))
        assert [i["id"] for i in pack["items"]] == few and len(pack["rules"]) >= 15 and all(Path(p).stat().st_size > 5000 for i in pack["items"] for p in i["images"].values())
        assert "key" not in json.dumps(pack["items"]), "the packet doesn't give the text away"
        text = json.loads((d / "key.json").read_text(encoding="utf-8"))
        three = lambda k: [" ".join(w) for w in (lambda t: [t[2:5], t[8:11], t[14:17]])(re.findall(r"\S+", text[k]))]
        good = lambda k, **x: {"id": k, "verdict": "ok", "first": "Press the main button", "seen": three(k), "weakest": "The caption is a little small", **x}
        prob = [{"rule": "V5", "must": True, "where": "top", "what": "too long", "better": "split it"}]
        for what, item in {
            "never opened": good(few[0], seen=["not on this page", "nor is this one", "made up words"]), "two phrases": good(few[0], seen=three(few[0])[:2]),
            "no weakest": good(few[0], weakest=""), "ok with a must": good(few[0], problems=prob), "fix with only polish": good(few[0], verdict="fix", problems=[{**prob[0], "must": False}]), "no must or polish": good(few[0], verdict="fix", problems=[{k: v for k, v in prob[0].items() if k != "must"}]), "fix without a problem": good(few[0], verdict="fix"),
            "unknown rule": good(few[0], verdict="fix", problems=[{**prob[0], "rule": "V99"}]), "unknown page": good(few[0], id="nowhere"),
        }.items():
            rc, out = say(vr.record, look(), [report(tmp, "ann", [item])])
            assert rc == 1 and "recorded 0" in out and "refused" in out, f"{what} was accepted: {out}"
        rc, out = say(vr.record, look(), [report(tmp, "builder", [good(k) for k in few], built_this=True)])
        assert "recorded 0" in out, "the builder can't review"
        rc, out = say(vr.record, look(), [report(tmp, "ann", [good(few[0], verdict="fix", problems=prob)] + [good(k) for k in few[1:]])])
        assert rc == 1 and "recorded 4" in out and "split it" in out, out
        ok, need, _ = visual_state(app)
        assert need and not ok, "after its first review a course has to pass"
        rc, out = say(vr.record, look(), [report(tmp, "ann", [good(few[0])])])
        assert "has not changed" in out, "the same reviewer can't change their mind about the same page"
        rc, out = say(vr.record, look(), [report(tmp, "ben", [good(few[0])])])
        assert rc == 0 and "PASS" in out, out
        assert visual_state(app)[0]
        rc, out = say(vr.plan, look(), False)
        assert rc == 0 and "nothing to look at" in out
        # a changed section reopens that section and nothing else
        cjs = app / "course/course.js"
        raw = cjs.read_text(encoding="utf-8")
        sid = few[2].split(":")[1]
        ch = next(x["ch"] for x in C["sections"] if x["id"] == sid)
        cjs.write_text(raw + f"\n;window.COURSE.notes[{json.dumps(ch)}]=window.COURSE.notes[{json.dumps(ch)}].replace(/(id=.s-{sid}.[^]*?class=.lede.>)/,'$1Changed ');", encoding="utf-8")
        assert look().open() == [few[2]], look().open()
        # small rendering noise is not a change; a different picture is
        from PIL import Image, ImageDraw

        def png(shift=0, noise=False):
            im = Image.new("RGB", (480, 480), "#F8F4EC")
            dr = ImageDraw.Draw(im)
            for y in range(60, 420, 24):
                dr.rectangle([60 + shift, y, 300 + shift, y + 9], fill="#241F1A")
            if noise:
                im.putpixel((60, 60), (80, 80, 80))
            b = io.BytesIO()
            im.save(b, "PNG")
            return vr.signature(b.getvalue())
        assert vr.alike(png(), png(noise=True)) and not vr.alike(png(), png(shift=6)) and not vr.alike(None, png())
        ids = [i[0] for i in vr.engine_items()]
        assert len(ids) == len(set(ids)) >= 45
        print(f"PASS t_visual_review ({app0.name}: {len(every)} pages in its review)")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Skill 3.1.0 script regression tests (pure Python, no browser):
- build_course.py keeps explicit card ids when a new card is inserted first (no saved-progress shift).
- build_course.py accepts an array `ex` and unquoted YAML dates cleanly.
- check_course.py validates credits/attribution, unknown top-level keys, class-notes credits warning,
  and demo-leftover errors on non-demo101 courses.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SCRIPTS = TESTS_DIR.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import build_course as bc  # noqa: E402

CHECK = SCRIPTS / "check_course.py"


def _json_body(text: str) -> str:
    marker = "window.COURSE = "
    i = text.index(marker) + len(marker)
    body = text[i:].strip()
    assert body.endswith(";"), "built course.js should end with ;"
    return body[:-1]


def build(files: dict, tmp: Path) -> dict:
    src = tmp / "src"
    src.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        p = src / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    out = tmp / "out" / "course.js"
    rc = bc.build_course(src, out, SCRIPTS, run_checks=False, run_stamp=False)
    assert rc == 0, f"build_course returned {rc}"
    return json.loads(_json_body(out.read_text(encoding="utf-8")))


def base_course(**over):
    c = {
        "id": "check101",
        "code": "CHECK101",
        "title": "Check Course",
        "chapters": [{"id": "ch1", "n": 1, "title": "One"}],
        "questions": [
            {"id": "q1", "ch": "ch1", "type": "mcq", "stem": "Pick one", "o": ["a", "b"], "a": 0, "origin": "bank"}
        ],
        "cards": [],
    }
    c.update(over)
    return c


def run_check(course: dict, app_files: dict | None = None):
    with tempfile.TemporaryDirectory() as td:
        app = Path(td) / "app"
        (app / "course").mkdir(parents=True)
        (app / "course" / "course.js").write_text(
            "window.COURSE = " + json.dumps(course, ensure_ascii=False) + ";\n", encoding="utf-8"
        )
        for name, content in (app_files or {}).items():
            p = app / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        res = subprocess.run(
            [sys.executable, str(CHECK), str(app / "course" / "course.js")],
            capture_output=True, text=True, encoding="utf-8",
        )
        return res.returncode, res.stdout + res.stderr


def test_card_ids_preserved():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        base = {
            "id": "cards101", "code": "CARDS101", "title": "Cards Test",
            "chapters": [{"id": "ch1", "n": 1, "title": "One"}],
            "questions": [{"id": "q1", "ch": "ch1", "type": "mcq", "stem": "S", "o": ["a", "b"], "a": 0}],
            "cards": [{"id": "k-ch1-01", "ch": "ch1", "front": "Old card", "back": "B"}],
        }
        first = build({"course.json": json.dumps(base)}, tmp)
        assert [c["id"] for c in first["cards"]] == ["k-ch1-01"], first["cards"]

        # Insert a brand-new auto-id card first; the old explicit card must keep its id.
        base["cards"] = [
            {"ch": "ch1", "front": "Brand new first card", "back": "N"},
            {"id": "k-ch1-01", "ch": "ch1", "front": "Old card", "back": "B"},
            {"id": "c-custom", "ch": "ch1", "front": "Custom explicit id", "back": "C"},
        ]
        second = build({"course.json": json.dumps(base)}, tmp)
        ids = [c["id"] for c in second["cards"]]
        assert ids == ["k-ch1-02", "k-ch1-01", "c-custom"], (
            f"Explicit card ids shifted when inserting first: {ids}"
        )
        old = next(c for c in second["cards"] if c["id"] == "k-ch1-01")
        assert old["front"] == "Old card", old


def test_array_ex_and_yaml_dates():
    yaml_src = """id: yaml101
code: YAML101
title: YAML Test
updated: 2026-12-24
exam:
  date: 2027-05-01
  label: Final
chapters:
- id: ch1
  n: 1
  title: Chapter One
exhibits:
  x1:
    html: "<table><tr><td>Alpha</td></tr></table>"
  x2:
    html: "<table><tr><td>Beta</td></tr></table>"
questions:
- id: q1
  ch: ch1
  type: mcq
  stem: Pick one
  ex: [x1, x2]
  o: [a, b]
  a: 0
"""
    with tempfile.TemporaryDirectory() as td:
        built = build({"course.yaml": yaml_src}, Path(td))
    assert built["updated"] == "2026-12-24", built.get("updated")
    assert built["exam"]["date"] == "2027-05-01", built.get("exam")
    q = built["questions"][0]
    assert q["ex"] == ["x1", "x2"], q
    assert sorted(built["exhibits"]) == ["x1", "x2"], built["exhibits"]


def test_credits_and_metadata_rules():
    # Valid credits + attribution false: clean, no warnings
    rc, out = run_check(base_course(
        credits={
            "lecturer": {"name": "Dr Ada Lovelace", "role": "Module lead"},
            "contributors": [{"name": "Sam Taylor"}, {"name": "Alex Morgan", "role": "Notes editor"}],
            "note": "Course notes compiled for study.",
        },
        attribution=False,
    ))
    assert rc == 0 and "0 problems" in out and "warning(s)" not in out, out
    rc, out = run_check(base_course(attribution=True))
    assert rc == 0 and "0 problems" in out, out

    # Bad credit shapes / unknown keys
    rc, out = run_check(base_course(
        credits={
            "lecturer": {"name": "Ok Name", "extra": 1},
            "contributors": "not a list",
            "note": 42,
            "wat": True,
        }
    ))
    assert rc == 1, out
    for msg in (
        "credits: unknown key 'wat'",
        "credits.lecturer: unknown key 'extra'",
        "credits.contributors: must be a list of {name, role?}",
        "credits.note: must be a string",
    ):
        assert msg in out, f"Missing {msg!r} in:\n{out}"
    rc, out = run_check(base_course(credits="nope"))
    assert rc == 1 and "credits: must be an object with lecturer/contributors/note" in out, out
    rc, out = run_check(base_course(credits={"lecturer": "Prof X"}))
    assert rc == 1 and "credits.lecturer: must be an object with name and optional role" in out, out

    # HTML / email / duplicate contributor names
    rc, out = run_check(base_course(
        credits={
            "lecturer": {"name": "<b>Prof Bad</b>"},
            "contributors": [
                {"name": "Jane Doe"},
                {"name": "  jane   doe "},
                {"name": "jane@example.com"},
            ],
        }
    ))
    assert rc == 1, out
    for msg in (
        "credits.lecturer.name: name must be plain text (no HTML)",
        "credits.contributors[1].name: duplicate contributor",
        "credits.contributors[2].name: name must not contain an email address",
    ):
        assert msg in out, f"Missing {msg!r} in:\n{out}"

    # attribution must be a strict boolean
    rc, out = run_check(base_course(attribution="false"))
    assert rc == 1 and "attribution: must be a boolean true/false" in out, out
    rc, out = run_check(base_course(attribution=1))
    assert rc == 1 and "attribution: must be a boolean true/false" in out, out

    # Unknown top-level key is a warning only
    rc, out = run_check(base_course(mysteryTop=123))
    assert rc == 0, out
    assert "course: unknown top-level key 'mysteryTop'" in out, out
    assert "1 warning(s):" in out, out

    # Class-notes source without contributors warns; adding contributors clears it
    notes_q = [{"id": "q1", "ch": "ch1", "type": "mcq", "stem": "Pick one", "o": ["a", "b"], "a": 0, "origin": "notes"}]
    note_warn = "credits: class-notes source present but credits.contributors is empty or missing"
    rc, out = run_check(base_course(questions=notes_q))
    assert rc == 0 and note_warn in out, out
    rc, out = run_check(base_course(questions=notes_q, credits={"lecturer": {"name": "Dr Ada"}}))
    assert rc == 0 and note_warn in out, out
    rc, out = run_check(base_course(
        questions=notes_q,
        credits={"lecturer": {"name": "Dr Ada"}, "contributors": [{"name": "Sam Taylor"}]},
    ))
    assert rc == 0 and note_warn not in out and "warning(s)" not in out, out


def test_demo_leftovers():
    demo_index = """<!doctype html><html><head>
<title>DEMO101 — Applied Decision Science · Revision Kit</title>
<meta name="description" content="Sample course for the Revision Kit.">
<meta property="og:image" content="https://example.com/demo101/icons/share.png">
<meta property="og:url" content="https://example.com/demo101/">
</head><body></body></html>"""
    manifest = json.dumps({"name": "DEMO101 Revision", "short_name": "DEMO101"})

    econ = base_course(id="econ201", code="ECON201", title="Economics")
    rc, out = run_check(econ, {"index.html": demo_index, "manifest.webmanifest": manifest})
    assert rc == 1, out
    for msg in (
        "index.html: leftover demo/generic <title> for non-demo course",
        "index.html: og:image still points at example.com for non-demo course",
        "index.html: og:url still points at example.com for non-demo course",
        "manifest.webmanifest: still names DEMO101 for a non-demo course",
    ):
        assert msg in out, f"Missing {msg!r} in:\n{out}"

    # A generic <title>Revision</title> is also a leftover for a non-demo course
    generic_index = demo_index.replace(
        "DEMO101 — Applied Decision Science · Revision Kit", "Revision"
    ).replace("https://example.com/demo101/icons/share.png", "https://econ.example.org/og.png").replace(
        "https://example.com/demo101/", "https://econ.example.org/"
    )
    rc, out = run_check(econ, {"index.html": generic_index, "manifest.webmanifest": json.dumps({"name": "ECON201"})})
    assert rc == 1 and "index.html: leftover demo/generic <title> for non-demo course: 'Revision'" in out, out
    assert "example.com" not in out and "manifest.webmanifest" not in out, out

    # The demo course itself is allowed to carry the demo branding
    demo = base_course(id="demo101", code="DEMO101", title="Applied Decision Science")
    rc, out = run_check(demo, {"index.html": demo_index, "manifest.webmanifest": manifest})
    assert rc == 0, out
    assert "leftover demo/generic" not in out and "still names DEMO101" not in out, out


def main():
    test_card_ids_preserved()
    test_array_ex_and_yaml_dates()
    test_credits_and_metadata_rules()
    test_demo_leftovers()
    print("t_build_v31: ok")


if __name__ == "__main__":
    main()

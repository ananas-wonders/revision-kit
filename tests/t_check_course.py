#!/usr/bin/env python3
"""Section content model rules (references/course-schema.md).

The app's own course.js must pass check_course.py --strict with sections,
and tests/fixtures/sections_bad.js must fire every section rule exactly once.

usage: python tests/t_check_course.py <app-folder>
"""
import re
import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR))
from testutil import resolve_app

CHECK = TESTS_DIR.parent / "scripts" / "check_course.py"
BAD = TESTS_DIR / "fixtures" / "sections_bad.js"

ERRORS = [
    "card c-nosec: missing sec",
    "card c-badsec: unknown section 9-9",
    "formula f-nosec: missing sec",
    "formula f-bad: unknown section 9-9",
    "section 1-1: check q-b belongs to section '1-2'",
    "section 1-1: check q-a is used twice",
    "section 1-2: has 1 question(s) but no checks",
    "section 1-3: 6 checks (max 5)",
    "section 1-4: check 'q-nope' is not a question in this course",
    "section 1-5: duplicate beat id b-1-5-1",
    "section 1-5: beat id 'beat-two' is not b-1-5-<n>",
    "section 1-6: beat without id",
    "section 1-14: qcheck q-n1 is not directly after a paragraph, list, table, figure or details.try",
    "section 1-18: <h4> without beat id",
]
WARNINGS = [
    r"section 1-7: \d+ words of prose \(soft limit 450\)",
    r"section 1-8 beat b-1-8-1: \d+ words of prose \(soft limit 200\)",
    r"section 1-9: two figures next to each other",
    r"section 1-10 beat b-1-10-1: has both a table and a figure",
    r"section 1-11: source chatter in the body \('Coverage'\)",
    r"section 1-12: source chatter in the body \('slides N–M'\)",
    r"section\(s\) with no illustration",
    r"section 1-13: lede is \d+ words \(max 30\)",
    r"section 1-15: source chatter in the body \('minutes'\)",
    r"section 1-16: source chatter in the body \('slide coverage'\)",
    r"section 1-17: source chatter in the body \(\"From … 's\"\)",
    r"section 1-20 intro: \d+ words of prose \(soft limit 80\)",
    r"section 1-21: check q-num1 answer appears above it",
    r"credits: class-notes source present but credits\.contributors is empty or missing",
]


def run(path, strict=False):
    cmd = [sys.executable, str(CHECK), str(path)] + (["--strict"] if strict else [])
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")


def main():
    app = resolve_app(sys.argv)
    failures = []

    clean = run(app / "course" / "course.js", strict=True)
    if clean.returncode != 0 or "0 problems" not in clean.stdout:
        failures.append("the app's course.js must pass --strict with sections\n"
                        + clean.stdout + clean.stderr)

    bad = run(BAD)
    out = bad.stdout + bad.stderr
    if bad.returncode != 1:
        failures.append(f"sections_bad.js must exit 1 (got {bad.returncode})")
    for msg in ERRORS:
        if out.count(msg) != 1:
            failures.append(f"error fired {out.count(msg)} time(s), want 1: {msg}")
    for pat in WARNINGS:
        hits = len(re.findall(pat, out))
        if hits != 1:
            failures.append(f"warning fired {hits} time(s), want 1: {pat}")
    m = re.search(r"^(\d+) problem\(s\):", out, re.M)
    if not m or int(m.group(1)) != len(ERRORS):
        failures.append(f"problem count is {m.group(1) if m else '?'}, want {len(ERRORS)}")
    m = re.search(r"^(\d+) warning\(s\):", out, re.M)
    if not m or int(m.group(1)) != len(WARNINGS):
        failures.append(f"warning count is {m.group(1) if m else '?'}, want {len(WARNINGS)}")

    if "qcheck q-r1" in out:
        failures.append("an HTML comment between a paragraph and a qcheck must not count as text")
    strict_bad = run(BAD, strict=True)
    leftover = "chapter ch1: unreplaced <!--check:--> placeholder (build step skipped?)"
    if strict_bad.returncode != 1 or strict_bad.stdout.count(leftover) != 1:
        failures.append("--strict must report one leftover <!--check:--> placeholder")

    if failures:
        for f in failures:
            print("FAIL:", f)
        return 1
    print(f"ok: clean {app.name} with sections · {len(ERRORS)} errors and {len(WARNINGS)} warnings each fired once")
    return 0


if __name__ == "__main__":
    sys.exit(main())

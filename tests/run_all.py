"""Run all browser tests in tests/ against any built revision app folder.

usage: python tests/run_all.py <app-folder> [-v|--verbose] [--retries N]
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR))
from testutil import resolve_app

TESTS = [
    "t_31b.py",
    "t_progress.py",
    "t_record.py",
    "t_upd.py",
    "t_mig.py",
    "t_cache.py",
    "t_sync.py",
    "t_join2.py",
    "t_syncphp.py",
    "t_studio.py",
    "t_studio_state.py",
    "t_studio_layout.py",
    "t_pages.py",
    "t_pictokit.py",
    "t_walk.py",
]


def _discover_tests():
    ordered = [TESTS_DIR / name for name in TESTS if (TESTS_DIR / name).is_file()]
    known = set(TESTS)
    extras = sorted(p for p in TESTS_DIR.glob("t_*.py") if p.name not in known)
    return ordered + extras


def _extract_reason(stdout: str, stderr: str) -> str:
    lines = [ln.strip() for ln in (stderr + "\n" + stdout).splitlines() if ln.strip()]
    for ln in reversed(lines):
        if (
            not ln.startswith("File ")
            and not ln.startswith("^")
            and not ln.startswith("at ")
            and not ln.startswith("=")
            and not ln.startswith("Call log:")
            and not ln.startswith("- ")
        ):
            return ln[:160]
    return "non-zero exit"


def main():
    retries = 1
    if "--retries" in sys.argv:
        i = sys.argv.index("--retries")
        retries = int(sys.argv[i + 1])
    drop = {"-v", "--verbose", "--retries"}
    args = [a for i, a in enumerate(sys.argv[1:], start=1) if a not in drop and sys.argv[i - 1] != "--retries"]
    verbose = "-v" in sys.argv[1:] or "--verbose" in sys.argv[1:]
    app = resolve_app([sys.argv[0], *args], script_name="tests/run_all.py")

    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    tests = _discover_tests()
    passed = skipped = failed = 0

    for test_path in tests:
        name = test_path.stem
        t0 = time.monotonic()
        try:
            attempts = 0
            while True:
                res = subprocess.run(
                    [sys.executable, str(test_path), str(app)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=120,
                    env=env,
                )
                attempts += 1
                if res.returncode == 0 or attempts > retries:
                    break
            dt = time.monotonic() - t0
            out = res.stdout.strip()
            err = res.stderr.strip()

            if res.returncode != 0:
                failed += 1
                reason = _extract_reason(out, err)
                print(f"FAIL  {name:<14} {reason} ({dt:.1f}s)", flush=True)
                if verbose and (out or err):
                    for ln in (out + "\n" + err).strip().splitlines():
                        print(f"      {ln}", flush=True)
            elif out.startswith("SKIP"):
                skipped += 1
                m = re.search(r"\((.+)\)", out)
                why = m.group(1) if m else "skipped"
                print(f"SKIP  {name:<14} ({why})", flush=True)
            else:
                passed += 1
                flaky = f", attempt {attempts}" if attempts > 1 else ""
                print(f"PASS  {name:<14} ({dt:.1f}s{flaky})", flush=True)
                if verbose and out:
                    print(f"      {out}", flush=True)
        except subprocess.TimeoutExpired:
            failed += 1
            print(f"FAIL  {name:<14} timed out after 120s", flush=True)

    print(f"\n{passed} passed, {skipped} skipped, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

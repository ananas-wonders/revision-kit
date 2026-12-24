"""Node unit test for engine 4.1.2 numbers and mock sampling: unicode dashes, currency
before and after the number, space thousands, accounting brackets, exhibit parts staying
in source order, and the cross-question leak guard for random mocks.
Skips when node is not on PATH."""
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from testutil import resolve_app

NODE_TEST = Path(__file__).resolve().with_name("parse.test.js")


def run(app: Path):
    node = shutil.which("node")
    if not node:
        print("SKIP (node not found)")
        return
    res = subprocess.run(
        [node, str(NODE_TEST), str(app / "engine" / "app.js")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.stdout:
        sys.stdout.write(res.stdout)
    if res.stderr:
        sys.stderr.write(res.stderr)
    if res.returncode != 0:
        sys.exit(res.returncode)


if __name__ == "__main__":
    run(resolve_app(sys.argv))

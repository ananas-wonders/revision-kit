"""Shared portable helpers for browser tests under tests/."""
import contextlib
import functools
import http.server
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
IGNORE_DIRS = {"_source", ".git", "__pycache__", "sync-data"}


class SkipTest(Exception):
    """Raised when a test cannot run in this environment (e.g. PHP not installed)."""


def resolve_app(argv, script_name=None):
    if len(argv) < 2:
        name = script_name or Path(argv[0]).name
        print(f"usage: python {name} <app-folder>", file=sys.stderr)
        sys.exit(2)
    app = Path(argv[1]).resolve()
    if not (app / "index.html").is_file() or not (app / "course" / "course.js").is_file():
        print(f"error: {app} is not a revision app folder (missing index.html or course/course.js)", file=sys.stderr)
        sys.exit(2)
    return app


def _ignore_copy(_src, names):
    return [n for n in names if n in IGNORE_DIRS]


@contextlib.contextmanager
def copy_app(src: Path):
    tmp = Path(tempfile.mkdtemp(prefix="rev_test_"))
    dst = tmp / "app"
    shutil.copytree(src, dst, ignore=_ignore_copy)
    try:
        yield dst
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class _QuietStaticHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".mjs": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".webmanifest": "application/manifest+json; charset=utf-8",
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".woff2": "font/woff2",
        ".ico": "image/x-icon",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format, *args):
        pass


@contextlib.contextmanager
def http_server(root: Path):
    import threading

    handler = functools.partial(_QuietStaticHandler, directory=str(root))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)      # the system picks a free port, so parallel tests never collide
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield port, f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown()
        httpd.server_close()


@contextlib.contextmanager
def php_server(root: Path):
    php_bin = shutil.which("php")
    if not php_bin:
        raise SkipTest("php not found")
    port = free_port()
    proc = subprocess.Popen(
        [php_bin, "-S", f"127.0.0.1:{port}", "-t", str(root)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 8.0
    try:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError(f"php -S exited early with code {proc.returncode}")
            try:
                with urllib.request.urlopen(f"{url}/index.html", timeout=1.0) as resp:
                    if resp.status == 200:
                        break
            except Exception:
                time.sleep(0.1)
        else:
            raise RuntimeError("php -S failed to become ready in time")
        yield proc, port, url
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


def load_fixture(name="progress-3.3.json"):
    p = FIXTURES_DIR / name
    return json.loads(p.read_text(encoding="utf-8"))

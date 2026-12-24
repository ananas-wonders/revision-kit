"""sync.php & .htaccess tests (Plan 03 items 3, 4, 5 + Plan 02 fields):
- PHP unit test (with SYNC_NO_RUN): invalid UTF-8 triggers json_encode 500 without touching store.
- Kill php -S mid-write between fflush and rename: old store remains intact.
- HTTP tests against php -S:
  * plain sync to unknown code -> 404 (no file created)
  * create twice -> 200 then 409 (inside lock)
  * >2 MB payload -> 413; >20,000 question records -> 413
  * 31 unknown-code attempts in a minute -> 429 on 31st (no usleep)
  * timestamp clamping (+2 days -> <= serverTime + 5 min) + serverTime returned
  * migr/sess/s/l preserved across merges
  * .htaccess hardening & sync-data/.htaccess IfModule fallback verified (or 403 on Apache).
Skips cleanly when php is not installed."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from testutil import SkipTest, copy_app, free_port, php_server, resolve_app


def _post(url: str, body: bytes):
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            data = json.loads(raw)
        except Exception:
            data = {"raw": raw}
        return e.code, data


def _post_json(url: str, obj: dict):
    return _post(url, json.dumps(obj).encode("utf-8"))


def _check_htaccess(app: Path):
    ht = app / ".htaccess"
    assert ht.is_file(), f"Missing {ht}"
    txt = ht.read_text(encoding="utf-8")
    assert re.search(r"(?m)^\s*Options\s+-Indexes\b", txt), "Missing Options -Indexes in .htaccess"


def _run_php_unit_utf8(tmp_app: Path):
    sync_php = tmp_app / "engine" / "sync.php"
    unit_php = tmp_app / "_unit_utf8.php"
    unit_php.write_text(
        r"""<?php
define('SYNC_NO_RUN', true);
require $argv[1];
$dir = $argv[2];
[$c1, $b1] = sync_process([
    'c' => 'unit1',
    'k' => 'ABCD-EFGH-JKMN',
    'mode' => 'create',
    'data' => ['v' => 1, 'q' => ['q1' => ['r' => 1, 'k' => 2, 't' => 1000]], 'cards' => [], 'mocks' => [], 'resetAt' => 0]
], '10.0.0.1', $dir);
if ($c1 !== 200) { fwrite(STDERR, "create failed: $c1 $b1\n"); exit(1); }
$file = $dir . '/' . hash('sha256', 'unit1|ABCDEFGHJKMN') . '.json';
$before = file_get_contents($file);
[$c2, $b2] = sync_process([
    'c' => 'unit1',
    'k' => 'ABCD-EFGH-JKMN',
    'mode' => 'sync',
    'data' => ['v' => 1, 'q' => ['q1' => ['r' => 1, 'k' => 2, 't' => 2000, 'bad' => "\xFF"]], 'cards' => [], 'mocks' => [], 'resetAt' => 0]
], '10.0.0.1', $dir);
if ($c2 !== 500) { fwrite(STDERR, "expected 500 on invalid utf8, got $c2 $b2\n"); exit(1); }
$after = file_get_contents($file);
if ($before !== $after) { fwrite(STDERR, "store modified on failed json_encode!\n"); exit(1); }
$tmps = glob($dir . '/*.tmp.*');
if ($tmps) { fwrite(STDERR, "leftover tmp file after 500\n"); exit(1); }
echo "UTF8_UNIT_OK\n";
""",
        encoding="utf-8",
    )
    unit_dir = tmp_app / "unit-data"
    res = subprocess.run(
        ["php", str(unit_php), str(sync_php), str(unit_dir)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert res.returncode == 0 and "UTF8_UNIT_OK" in res.stdout, (
        f"PHP UTF-8 unit check failed: {res.stdout} {res.stderr}"
    )


def _run_midwrite_kill(app: Path):
    with copy_app(app) as tmp_app:
        sync_php = tmp_app / "engine" / "sync.php"
        src = sync_php.read_text(encoding="utf-8")
        marker = "fclose($tf);"
        assert marker in src, "Expected fclose($tf); in sync.php"
        patched = src.replace(marker, marker + "\n  sleep(2);", 1)
        sync_php.write_text(patched, encoding="utf-8")

        port = free_port()
        proc = subprocess.Popen(
            ["php", "-S", f"127.0.0.1:{port}", "-t", str(tmp_app)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        base_url = f"http://127.0.0.1:{port}"
        try:
            for _ in range(50):
                try:
                    with urllib.request.urlopen(f"{base_url}/index.html", timeout=1.0) as r:
                        if r.status == 200:
                            break
                except Exception:
                    time.sleep(0.1)
            ep = f"{base_url}/engine/sync.php"
            # Wait: create also hits sleep(2), so use a 6s timeout for create
            req = urllib.request.Request(
                ep,
                data=json.dumps({
                    "c": "killtest",
                    "k": "AAAA-BBBB-CCCC",
                    "mode": "create",
                    "data": {"v": 1, "q": {"q1": {"r": 1, "k": 2, "t": 1000}}, "cards": {}, "mocks": [], "resetAt": 0},
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8) as r:
                assert r.status == 200
            sync_data = tmp_app / "engine" / "sync-data"
            jsons = [p for p in sync_data.glob("*.json") if not p.name.startswith(".")]
            assert len(jsons) == 1
            store_file = jsons[0]
            before = store_file.read_text(encoding="utf-8")

            # Launch a child curl/python process that triggers sync and waits during sleep(2)
            req_body = json.dumps({
                "c": "killtest",
                "k": "AAAA-BBBB-CCCC",
                "mode": "sync",
                "data": {"v": 1, "q": {"q2": {"r": 1, "k": 2, "t": 2000}}, "cards": {}, "mocks": [], "resetAt": 0},
            })
            sender = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    f"import urllib.request; r=urllib.request.Request({ep!r},data={req_body!r}.encode(),headers={{'Content-Type':'application/json'}}); urllib.request.urlopen(r,timeout=5)",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            # Wait until .tmp.* file is created, then kill php -S mid-write before rename()
            deadline = time.monotonic() + 1.5
            while time.monotonic() < deadline:
                if list(sync_data.glob("*.tmp.*")):
                    break
                time.sleep(0.05)
            proc.kill()
            proc.wait(timeout=5)
            sender.wait(timeout=5)

            after = store_file.read_text(encoding="utf-8")
            assert after == before, "Store file was corrupted or emptied when write was killed mid-way"
            parsed = json.loads(after)
            assert "q1" in parsed["data"]["q"], f"Original data lost after killed write: {parsed}"
        finally:
            if proc.poll() is None:
                proc.kill()


def run(app: Path):
    if not shutil.which("php"):
        raise SkipTest("php not found")

    _check_htaccess(app)

    with copy_app(app) as tmp_app:
        # 1. PHP unit check for invalid UTF-8 -> 500 without touching store
        _run_php_unit_utf8(tmp_app)

        # 2. HTTP tests against php -S
        with php_server(tmp_app) as (_proc, _port, base_url):
            ep = f"{base_url}/engine/sync.php"
            sync_data = tmp_app / "engine" / "sync-data"

            # Plain sync to unknown code -> 404, no store created
            st, body = _post_json(ep, {
                "c": "demo101",
                "k": "ZZZZ-YYYY-XXXX",
                "data": {"v": 1, "q": {}, "cards": {}, "mocks": [], "resetAt": 0},
            })
            assert st == 404 and body.get("error") == "unknown", f"Expected 404 unknown, got {st} {body}"
            store_files = [p for p in sync_data.glob("*.json") if not p.name.startswith(".")]
            assert not store_files, f"Plain sync to unknown code must not create store: {store_files}"

            # Create -> 200 with serverTime; create same code again -> 409
            st, body = _post_json(ep, {
                "c": "demo101",
                "k": "ABCD-EFGH-JKMN",
                "mode": "create",
                "now": int(time.time() * 1000),
                "data": {"v": 1, "migr": 34, "sess": 3, "q": {"q1": {"r": 1, "k": 1, "c": 1, "l": 1, "s": 3, "t": 1000}}, "cards": {}, "mocks": [], "resetAt": 0},
            })
            assert st == 200 and isinstance(body.get("serverTime"), int), f"Bad create response: {st} {body}"
            assert body["data"].get("migr") == 34 and body["data"].get("sess") == 3
            assert body["data"]["q"]["q1"].get("l") == 1 and body["data"]["q"]["q1"].get("s") == 3

            st2, body2 = _post_json(ep, {
                "c": "demo101",
                "k": "ABCD-EFGH-JKMN",
                "mode": "create",
                "data": {"v": 1, "q": {}, "cards": {}, "mocks": [], "resetAt": 0},
            })
            assert st2 == 409, f"Expected 409 on duplicate create, got {st2} {body2}"

            # Join returns serverTime and keeps migr/sess
            stj, bodyj = _post_json(ep, {"c": "demo101", "k": "ABCD-EFGH-JKMN", "mode": "join", "now": int(time.time() * 1000)})
            assert stj == 200 and isinstance(bodyj.get("serverTime"), int), f"Bad join response: {stj} {bodyj}"

            # Server-side timestamp clamping (+2 days -> <= serverTime + 5 min)
            future = int(time.time() * 1000) + 2 * 86400 * 1000
            st_cl, body_cl = _post_json(ep, {
                "c": "demo101",
                "k": "ABCD-EFGH-JKMN",
                "now": future,
                "data": {
                    "v": 1,
                    "migr": 1,
                    "sess": 1,
                    "resetAt": future,
                    "mreset": future,
                    "q": {"q2": {"r": 1, "k": 2, "t": future, "f": 1, "ft": future}},
                    "cards": {"c1": {"k": 1, "t": future}},
                    "mocks": [{"id": "m1", "at": future}],
                },
            })
            assert st_cl == 200, f"Clamp sync failed: {st_cl} {body_cl}"
            max_allowed = body_cl["serverTime"] + 300000 + 1000
            d = body_cl["data"]
            assert d["resetAt"] <= max_allowed and d["mreset"] <= max_allowed, "resetAt/mreset not clamped"
            assert d["q"]["q2"]["t"] <= max_allowed and d["q"]["q2"]["ft"] <= max_allowed, "q timestamps not clamped"
            assert d["cards"]["c1"]["t"] <= max_allowed, "card timestamp not clamped"
            assert d["mocks"][0]["at"] <= max_allowed, "mock timestamp not clamped"
            assert d.get("migr") == 34 and d.get("sess") == 3, "migr/sess max merge failed"

            # > 2 MB payload -> 413
            big_pad = "x" * (2 * 1024 * 1024 + 50000)
            st_big, body_big = _post_json(ep, {
                "c": "demo101",
                "k": "ABCD-EFGH-JKMN",
                "data": {"v": 1, "q": {"q1": {"r": 1, "t": 1, "pad": big_pad}}, "cards": {}, "mocks": [], "resetAt": 0},
            })
            assert st_big == 413 and body_big.get("error") == "Too large", f"Expected 413 Too large, got {st_big} {body_big}"

            # > 20,000 question records -> 413
            many_q = {f"q{i}": {"r": 1, "t": 1} for i in range(20001)}
            st_many, body_many = _post_json(ep, {
                "c": "demo101",
                "k": "ABCD-EFGH-JKMN",
                "data": {"v": 1, "q": many_q, "cards": {}, "mocks": [], "resetAt": 0},
            })
            assert st_many == 413 and body_many.get("error") == "Too many records", f"Expected 413 Too many records, got {st_many} {body_many}"

            # Verify sync-data/.htaccess IfModule syntax; GET engine/sync-data/ is 403 on Apache
            sd_ht = (sync_data / ".htaccess").read_text(encoding="utf-8")
            assert "<IfModule mod_authz_core.c>" in sd_ht and "Require all denied" in sd_ht
            assert "<IfModule !mod_authz_core.c>" in sd_ht and "Deny from all" in sd_ht
            try:
                with urllib.request.urlopen(f"{base_url}/engine/sync-data/", timeout=5) as r:
                    # php -S does not enforce .htaccess and serves empty index.html with 200
                    assert r.status == 200 and r.read() == b""
            except urllib.error.HTTPError as e:
                assert e.code == 403, f"Expected 403 on engine/sync-data/, got {e.code}"

            # 31 unknown-code attempts -> 404 for first 30, 429 on 31st
            # (1 already sent above, so send 29 more expecting 404, then 31st -> 429)
            for idx in range(2, 31):
                sti, _ = _post_json(ep, {"c": "demo101", "k": f"BAD0-0000-{idx:04d}", "mode": "join"})
                assert sti == 404, f"Expected 404 on attempt #{idx}, got {sti}"
            st31, _ = _post_json(ep, {"c": "demo101", "k": "BAD0-0000-0031", "mode": "join"})
            assert st31 == 429, f"Expected 429 on 31st unknown-code attempt, got {st31}"

    # 3. Mid-write kill test
    _run_midwrite_kill(app)
    print(f"PASS t_syncphp ({app.name})")


if __name__ == "__main__":
    try:
        run(resolve_app(sys.argv))
    except SkipTest as e:
        print(f"SKIP ({e})")
        sys.exit(0)

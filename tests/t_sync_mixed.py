"""Mixed-version sync for P.seen (plan 09 B4).

A 3.5 device marks sections seen. A recorded 3.4 payload (tests/fixtures/progress-3.4.json,
no "seen" key) syncs in. The 3.5 device syncs again: the marks are still there, merged by key
with the larger timestamp, and q/cards/mocks from both versions survive. A reset drops marks
older than resetAt, and timestamps are clamped like q[*].t. seen is always {} in JSON, never [].
HTTP-level against php -S; skips cleanly when php is not installed. Run after t_syncphp-style.
"""
import json
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from testutil import FIXTURES_DIR, SkipTest, copy_app, php_server, resolve_app


def _post_json(url: str, obj: dict):
    req = urllib.request.Request(
        url,
        data=json.dumps(obj).encode("utf-8"),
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


def _q(at: int) -> dict:
    return {"n": 1, "c": 1, "v": 0, "r": 1, "t": at, "g": 0, "k": 2}


def run(app: Path):
    if not shutil.which("php"):
        raise SkipTest("php not found")

    payload_34 = json.loads((FIXTURES_DIR / "progress-3.4.json").read_text(encoding="utf-8"))["progress"]
    assert "seen" not in payload_34, "the 3.4 fixture must not carry a seen key"

    now = int(time.time() * 1000)
    with copy_app(app) as tmp_app:
        with php_server(tmp_app) as (_proc, _port, base_url):
            ep = f"{base_url}/engine/sync.php"

            # 1. A 3.5 payload marks a section seen.
            c35 = "LABS-0000-0001"
            st, body = _post_json(ep, {
                "c": "mixed", "k": c35, "mode": "create",
                "data": {"v": 1, "migr": 35, "sess": 1, "q": {"q-35a": _q(now)},
                         "cards": {}, "mocks": [], "seen": {"1-1": now - 1000}, "resetAt": 0},
            })
            assert st == 200, f"create 3.5 failed: {st} {body}"
            d = body["data"]
            assert isinstance(d.get("seen"), dict), f"seen must be an object, got {type(d.get('seen'))}"
            assert d["seen"].get("1-1") == now - 1000, f"seen lost on create: {d.get('seen')}"

            # 2. A recorded 3.4 payload (no seen) syncs into the same code.
            st, body = _post_json(ep, {"c": "mixed", "k": c35, "mode": "sync", "data": payload_34})
            assert st == 200, f"3.4 sync failed: {st} {body}"
            d = body["data"]
            assert d["seen"].get("1-1") == now - 1000, f"3.4 client wiped seen: {d.get('seen')}"
            assert "q-35a" in d["q"] and "ch1-sl01" in d["q"], "question records did not merge"
            assert d["cards"].get("k-ch1-01", {}).get("k") == 1, f"cards lost: {d.get('cards')}"
            assert any(m.get("id") == "m3f9a2" for m in d["mocks"]), f"mocks lost: {d.get('mocks')}"
            assert d.get("migr") == 35, f"migr should keep the larger value, got {d.get('migr')}"

            # 3. The 3.5 device syncs again: seen merges by key, the larger timestamp wins.
            st, body = _post_json(ep, {
                "c": "mixed", "k": c35, "mode": "sync",
                "data": {"v": 1, "migr": 35, "sess": 2, "q": {"q-35b": _q(now + 1)},
                         "cards": {}, "mocks": [],
                         "seen": {"1-1": now + 5000, "1-2": now}, "resetAt": 0},
            })
            assert st == 200, f"second 3.5 sync failed: {st} {body}"
            d = body["data"]
            assert d["seen"].get("1-1") == now + 5000, f"seen merge kept the older timestamp: {d['seen']}"
            assert "1-2" in d["seen"], f"new seen mark lost: {d['seen']}"
            assert d["cards"].get("k-ch1-01", {}).get("k") == 1 and any(m.get("id") == "m3f9a2" for m in d["mocks"]), \
                "q/cards/mocks did not survive the second sync"

            # 4. Empty seen serialises as {} (finalize_empty_maps), not [].
            st, body = _post_json(ep, {
                "c": "mixed", "k": "LABS-0000-0004", "mode": "create",
                "data": {"v": 1, "migr": 35, "q": {}, "cards": {}, "mocks": [], "resetAt": 0},
            })
            assert st == 200, f"create without seen failed: {st} {body}"
            assert isinstance(body["data"].get("seen"), dict), \
                f"seen should be a JSON object, got {body['data'].get('seen')!r}"

            # 5. resetAt drops older marks; timestamps clamp like q[*].t.
            st, body = _post_json(ep, {
                "c": "mixed", "k": "LABS-0000-0003", "mode": "create",
                "data": {"v": 1, "migr": 35, "q": {}, "cards": {}, "mocks": [], "resetAt": now - 5000,
                         "seen": {"1-1": now - 20000, "1-2": now - 1000, "1-3": now + 2 * 86400000}},
            })
            assert st == 200, f"reset create failed: {st} {body}"
            d = body["data"]
            assert "1-1" not in d["seen"], f"mark older than resetAt survived: {d['seen']}"
            assert d["seen"].get("1-2") == now - 1000, f"mark after resetAt lost: {d['seen']}"
            max_allowed = body["serverTime"] + 300000 + 1000
            assert d["seen"].get("1-3", 0) <= max_allowed, f"seen timestamp not clamped: {d['seen']}"

            st, body = _post_json(ep, {
                "c": "mixed", "k": "LABS-0000-0003", "mode": "sync",
                "data": {"v": 1, "migr": 35, "q": {}, "cards": {}, "mocks": [],
                         "seen": {"1-1": now + 4000}, "resetAt": 0},
            })
            assert st == 200 and "1-1" in body["data"]["seen"], \
                f"a new mark after a reset was dropped: {body.get('data', {}).get('seen')}"

    print(f"PASS t_sync_mixed ({app.name})")


if __name__ == "__main__":
    try:
        run(resolve_app(sys.argv))
    except SkipTest as e:
        print(f"SKIP ({e})")
        sys.exit(0)

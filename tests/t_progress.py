"""Regression guard for engine 3.3/3.4 progress backups and the 3.5 migration:
imports tests/fixtures/progress-3.3.json (or maps its 3.3.2 record shapes onto
another course's questions), checks Overview status counts match, then reloads
twice to verify migration preserves Solid counts and is idempotent. Also loads the
recorded 3.4 file (no seen key) to prove migr=35/seen={} with q/cards/mocks intact,
and checks the client Sync.merge rule for seen, resetAt and the older payload."""
import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import FIXTURES_DIR, copy_app, http_server, load_fixture, resolve_app

from playwright.async_api import async_playwright


def _expected_from_qmap(qmap):
    done = sum(1 for r in qmap.values() if r.get("k") is not None)
    solid = sum(1 for r in qmap.values() if r.get("k") is not None and r["k"] >= 2)
    shaky = sum(1 for r in qmap.values() if r.get("k") is not None and r["k"] < 2)
    flag = sum(1 for r in qmap.values() if r.get("f"))
    return {"practised": done, "solid": solid, "shaky": shaky, "flagged": flag}


def _build_mapped_backup(course_id, questions, fixture):
    """Map the 3.3.2 fixture's record shapes onto another course's actual questions
    with valid right/wrong responses so key-regrade checks stay consistent."""
    gradable = [q for q in questions if q["type"] in ("mcq", "tf", "num")]
    assert len(gradable) >= 4, f"Need at least 4 gradable questions in {course_id}"

    fx_items = list(fixture["progress"]["q"].values())
    solid_recs = [r for r in fx_items if r.get("k") is not None and r["k"] >= 2]
    shaky_wrong = [r for r in fx_items if r.get("k") == 0]
    shaky_unsure = [r for r in fx_items if r.get("k") == 1]

    def right_resp(q):
        if q["type"] == "mcq":
            return q["a"]
        if q["type"] == "tf":
            return 0 if q["a"] else 1
        return [str(p["a"]) for p in q["parts"]]

    def wrong_resp(q):
        if q["type"] == "mcq":
            return (q["a"] + 1) % len(q["o"])
        if q["type"] == "tf":
            return 1 if q["a"] else 0
        return [str((float(p["a"]) or 1) + 9999) for p in q["parts"]]

    qmap = {}
    n_solid = max(1, round(len(gradable) * 0.5))
    n_wrong = max(1, round(len(gradable) * 0.25))
    for i, q in enumerate(gradable):
        if i < n_solid:
            tmpl = solid_recs[i % len(solid_recs)]
            rec = {"n": 1, "c": 1, "v": right_resp(q), "r": 1, "t": tmpl["t"], "g": 0, "k": tmpl["k"]}
        elif i < n_solid + n_wrong:
            tmpl = shaky_wrong[(i - n_solid) % len(shaky_wrong)]
            rec = {"n": 1, "c": 0, "v": wrong_resp(q), "r": 0, "t": tmpl["t"], "g": 0, "k": 0}
        else:
            tmpl = shaky_unsure[(i - n_solid - n_wrong) % len(shaky_unsure)]
            rec = {"n": 1, "c": 1, "v": right_resp(q), "r": 1, "t": tmpl["t"], "g": 1, "k": 1}
        if i in (0, n_solid):
            rec["f"] = 1
            rec["ft"] = rec["t"] + 100
        qmap[q["id"]] = rec

    return {
        "app": "revision",
        "course": course_id,
        "exported": fixture.get("exported", ""),
        "progress": {"v": 1, "q": qmap, "cards": {}, "mocks": [], "resetAt": 0},
    }


def _payload_34(course, fixture):
    """A 3.4-shaped progress payload (no seen, migr 34) using real questions and cards."""
    base = fixture["progress"]
    card_ids = set(course.get("cards") or [])
    if course["id"] == fixture.get("course") and set(base["q"]).issubset({q["id"] for q in course["questions"]}):
        qmap = base["q"]
    else:
        qmap = _build_mapped_backup(course["id"], course["questions"], fixture)["progress"]["q"]
    cards = {k: v for k, v in (base.get("cards") or {}).items() if k in card_ids}
    if not cards and card_ids:
        t = next(iter(qmap.values()))["t"] if qmap else 1000
        cards = {sorted(card_ids)[0]: {"k": 1, "t": t}}
    return {"v": 1, "q": qmap, "cards": cards, "mocks": base.get("mocks") or [], "resetAt": 0, "migr": 34, "sess": 2}


def _counts_34(payload):
    return {
        "qDone": sum(1 for r in payload["q"].values() if r.get("k") is not None),
        "cards": len(payload["cards"]),
        "mocks": len(payload["mocks"]),
    }


async def _read_overview_stats(pg):
    await pg.wait_for_selector(".stats > div", timeout=3000)
    await pg.wait_for_timeout(750)
    raw = await pg.evaluate(
        """() => {
        const out = {};
        for (const box of document.querySelectorAll('.stats > div')) {
            const lbl = (box.querySelector('.lbl')?.innerText || '').trim().toLowerCase();
            const n = parseInt((box.querySelector('.n')?.innerText || '').trim(), 10);
            if (lbl) out[lbl] = n;
        }
        return out;
    }"""
    )
    return raw


async def run(app: Path):
    fixture_path = FIXTURES_DIR / "progress-3.3.json"
    fixture = load_fixture("progress-3.3.json")
    fx_expected = _expected_from_qmap(fixture["progress"]["q"])
    assert fx_expected["practised"] >= 25, f"Fixture too small: {fx_expected}"
    assert fx_expected["solid"] > 0 and fx_expected["shaky"] > 0 and fx_expected["flagged"] > 0

    errs = []

    # serve over http (not file://): same storage behaviour as the real app, and no SW in the way
    with tempfile.TemporaryDirectory(prefix="rev_prog_") as tmpdir, copy_app(app) as served, http_server(served) as (_port, base):
        async with async_playwright() as p:
            url = base + "/index.html?classic=1"
            browser = await p.chromium.launch()
            try:
                async def no_sw(route):
                    await route.abort()

                ctx = await browser.new_context(viewport={"width": 1300, "height": 900})
                await ctx.route("**/sw.js", no_sw)
                await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                pg = await ctx.new_page()
                await route_fonts(pg)
                pg.on("pageerror", lambda e: errs.append(str(e)))

                await pg.goto(url)
                await pg.wait_for_timeout(400)

                course = await pg.evaluate(
                    "() => ({id: REVISION.course.id, questions: REVISION.course.questions,"
                    " cards: (REVISION.course.cards || []).map(c => c.id), off: REVISION._core.U().off || []})"
                )
                qids = {q["id"] for q in course["questions"]}
                active_qids = {q["id"] for q in course["questions"] if q.get("ch") not in set(course["off"])}

                if course["id"] == fixture.get("course") and set(fixture["progress"]["q"]).issubset(qids):
                    import_file = fixture_path
                    expected = _expected_from_qmap({k: v for k, v in fixture["progress"]["q"].items() if k in active_qids})
                else:
                    mapped = _build_mapped_backup(course["id"], course["questions"], fixture)
                    import_file = Path(tmpdir) / "mapped-progress-3.3.json"
                    import_file.write_text(json.dumps(mapped, indent=1), encoding="utf-8")
                    expected = _expected_from_qmap({k: v for k, v in mapped["progress"]["q"].items() if k in active_qids})

                await pg.click('.rail [data-act="settings"]')
                await pg.wait_for_selector("#ovSet.on", timeout=2000)
                async with pg.expect_file_chooser() as fc_info:
                    await pg.click('[data-act="import"]')
                fc = await fc_info.value
                await fc.set_files(str(import_file))
                await pg.wait_for_timeout(300)
                await pg.keyboard.press("Escape")
                # the import applies asynchronously and saves on a 150 ms debounce: wait until the
                # imported answers are actually in localStorage, not just in memory
                for _ in range(60):
                    try:
                        saved = await pg.evaluate(
                            "() => { try { const u = JSON.parse(localStorage.getItem('rev:' + REVISION.course.id + ':progress'));"
                            " return !!(u && Object.keys(u.q || {}).length); } catch (e) { return false; } }"
                        )
                        if saved:
                            break
                    except Exception:
                        pass
                    await pg.wait_for_timeout(150)
                else:
                    raise AssertionError("import did not reach saved progress")

                if await pg.evaluate("document.body.dataset.view !== 'home'"):
                    await pg.click('.rail [data-tab="home"]')

                for label in ("import", "reload-1", "reload-2"):
                    if label != "import":
                        # progress is saved on a 150 ms debounce; flush before reloading
                        await pg.evaluate("() => window.dispatchEvent(new Event('pagehide'))")
                        await pg.wait_for_timeout(250)
                        await pg.reload()
                    got = await _read_overview_stats(pg)
                    for k, v in expected.items():
                        assert got.get(k) == v, f"[{label}] {k}: expected {v}, got {got.get(k)} (all={got})"

                # Plan 09 B3/B4: a recorded 3.4 file (no seen key) converts to 35, gets seen {}
                # and keeps its answers, cards and mock results.
                fx34 = load_fixture("progress-3.4.json")
                assert "seen" not in fx34["progress"], "the 3.4 fixture must not carry a seen key"
                p34 = _payload_34(course, fx34)
                exp34 = _counts_34(p34)
                ctx2 = await browser.new_context(viewport={"width": 1300, "height": 900})
                await ctx2.route("**/sw.js", no_sw)
                await ctx2.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                pg2 = await ctx2.new_page()
                await route_fonts(pg2)
                pg2.on("pageerror", lambda e: errs.append(str(e)))
                await pg2.goto(url)
                await pg2.wait_for_timeout(300)
                await pg2.evaluate(
                    "([k, v]) => localStorage.setItem(k, JSON.stringify(v))",
                    [f"rev:{course['id']}:progress", p34],
                )
                await pg2.reload()
                await pg2.wait_for_timeout(400)
                got34 = await pg2.evaluate(
                    """() => {
                        const P = REVISION._core.P();
                        return {migr: P.migr, seen: P.seen,
                                qDone: Object.values(P.q).filter(r => r && r.k != null).length,
                                cards: Object.keys(P.cards || {}).length,
                                mocks: (P.mocks || []).length};
                    }"""
                )
                assert got34["migr"] == 35, f"3.4 progress not migrated to 35: {got34}"
                assert got34["seen"] == {}, f"3.4 progress should get seen={{}}, got {got34['seen']}"
                for k, v in exp34.items():
                    assert got34[k] == v, f"3.4 migration lost {k}: expected {v}, got {got34[k]} ({got34})"
                print(f"PASS t_progress 3.4 migration ({app.name}: migr 35, seen empty, {exp34})")

                # Plan 09 B4: the client merge keeps the larger seen timestamp, drops marks older
                # than resetAt, and keeps q/cards/mocks from a 3.4-shaped payload.
                payload34 = fx34["progress"]
                merge = await pg2.evaluate(
                    """(payload34) => {
                        const a = {v: 1, q: {qa: {k: 2, t: 200}}, cards: {ca: {k: 1, t: 200}},
                                   mocks: [{id: 'ma', label: '', at: 200, n: 1, score: 1, pct: 100, secs: 10, ch: []}],
                                   seen: {'1-1': 500, '1-2': 100}, resetAt: 150, migr: 35, sess: 1};
                        const b = JSON.parse(JSON.stringify(payload34));
                        b.seen = {'1-1': 400, '1-3': 900};
                        const m = REVISION.merge(a, b);
                        return {seen: m.seen, q: Object.keys(m.q), cards: Object.keys(m.cards || {}),
                                mocks: (m.mocks || []).map(x => x.id), migr: m.migr};
                    }""",
                    payload34,
                )
                assert merge["seen"] == {"1-1": 500, "1-3": 900}, f"seen merge wrong: {merge['seen']}"
                assert "qa" in merge["q"] and set(payload34["q"]).issubset(merge["q"]), "client merge lost answers"
                assert "ca" in merge["cards"] and len(merge["cards"]) >= len(payload34["cards"]), "client merge lost cards"
                assert "ma" in merge["mocks"] and {m["id"] for m in payload34["mocks"]}.issubset(merge["mocks"]), \
                    "client merge lost mocks"
                assert merge["migr"] == 35, f"client merge migr wrong: {merge['migr']}"
                print(f"PASS t_progress client merge ({app.name}: seen by timestamp, resetAt, no loss)")

                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_progress ({app.name}, {expected})")
            finally:
                await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

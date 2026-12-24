"""Engine 4.3.0 regression tests:
- B1: two tabs save different answers, both survive (merge, no overwrite).
- B4: chapter scope reaches Home's next step and Quick 5.
- B6: backup includes settings (never the sync code); Erase everything + Replace restores answers/settings.
- B7: Sync.probe() on a real PHP server (405 {"error":"POST only"} = ready); missing sync.php keeps the code.
- U.accent (six calm colours + course colour), U.dailyGoal clearing U.tgt immediately (cache key includes the goal),
  and 4.2 -> 4.3 migration (existing progress / rev-tour-v1 skips setup).
"""
import asyncio
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import SkipTest, copy_app, php_server, resolve_app

from playwright.async_api import async_playwright

READY = "() => window.REVISION && window.REVISION._core && window.REVISION.course"


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp, php_server(tmp) as (_proc, _port, base):
        url = f"{base}/index.html"
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                async def new_ctx(init=None, w=1280, h=800):
                    ctx = await browser.new_context(viewport={"width": w, "height": h}, service_workers="block")
                    if init:
                        await ctx.add_init_script(init)
                    pg = await ctx.new_page()
                    await route_fonts(pg)
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    return ctx, pg

                async def go_home(pg):
                    await pg.goto(url, wait_until="domcontentloaded")
                    await pg.wait_for_function(READY)
                    await pg.wait_for_selector("body.labs-home .home .nextcard", timeout=5000)

                # ---------------------------------------------------------
                # A. 4.2 -> 4.3 migration: fresh sees Cover; existing users skip it
                # ---------------------------------------------------------
                c0, pg0 = await new_ctx()
                await pg0.goto(url + "?labs=1", wait_until="domcontentloaded")
                await pg0.wait_for_selector("#setupOv #cover:not([hidden])", timeout=5000)
                meta = await pg0.evaluate("""() => ({
                    id: REVISION.course.id,
                    qid: (REVISION.course.questions || []).find(q => q.type === 'mcq')?.id || null,
                    cid: (REVISION.course.cards || [])[0]?.id || null,
                    setup: REVISION._core.U().setup,
                    tourKey: localStorage.getItem('rev-tour-v1')
                })""")
                assert meta["qid"], "course needs at least one mcq for the engine tests"
                assert meta["setup"] == {"v": 1, "done": False, "step": 0}, f"Fresh U.setup wrong: {meta['setup']}"
                assert meta["tourKey"] is None, "Fresh open must not write rev-tour-v1"
                await c0.close()

                # rev-tour-v1 only: existing student, no Cover
                c1, pg1 = await new_ctx("localStorage.setItem('rev-tour-v1','1')")
                await go_home(pg1)
                await pg1.wait_for_timeout(150)
                r1 = await pg1.evaluate("""() => ({
                    setup: !!document.querySelector('#setupOv'),
                    done: REVISION._core.U().setup.done,
                    key: localStorage.getItem('rev-tour-v1')
                })""")
                assert not r1["setup"] and r1["done"] is True and r1["key"] == "1", f"rev-tour-v1 user saw setup: {r1}"
                await c1.close()

                # 4.2 progress only: progress kept, migr 35, setup skipped
                old_progress = {
                    "v": 1, "migr": 34, "sess": 2,
                    "q": {meta["qid"]: {"r": 1, "k": 2, "n": 1, "c": 2, "s": 2, "t": 1700000000000}},
                    "cards": {}, "mocks": [], "seen": {}, "resetAt": 0,
                }
                seed_old = (
                    f"localStorage.setItem({json.dumps('rev:' + meta['id'] + ':progress')}, "
                    f"{json.dumps(json.dumps(old_progress))});"
                    f"localStorage.setItem({json.dumps('rev:' + meta['id'] + ':ui')}, "
                    f"JSON.stringify({{tab:'home', labs:false, exam:'2027-05-01'}}));"
                )
                c2, pg2 = await new_ctx(seed_old)
                await go_home(pg2)
                await pg2.wait_for_timeout(200)
                r2 = await pg2.evaluate("""(qid) => ({
                    setup: !!document.querySelector('#setupOv'),
                    done: REVISION._core.U().setup.done,
                    migr: REVISION._core.P().migr,
                    kept: !!(REVISION._core.P().q || {})[qid],
                    labs: 'labs' in REVISION._core.U()
                })""", meta["qid"])
                assert not r2["setup"] and r2["done"] is True, f"4.2 progress user saw setup: {r2}"
                assert r2["migr"] == 35 and r2["kept"] and not r2["labs"], f"4.3 migration wrong: {r2}"
                await c2.close()

                # ---------------------------------------------------------
                # B. U.accent (6 calm colours + course colour) and U.dailyGoal clearing U.tgt
                # ---------------------------------------------------------
                c3, pg3 = await new_ctx("localStorage.setItem('rev-tour-v1','done')")
                await go_home(pg3)
                acc = await pg3.evaluate("""() => {
                    const K = REVISION._core, S = K.Settings;
                    const pal = S.palette.map(p => p[1]);
                    const seen = [];
                    for (const hex of pal) {
                        S.setAccent(hex);
                        seen.push([hex, K.U().accent, document.documentElement.style.getPropertyValue('--course-acc').trim()]);
                    }
                    S.setAccent(null);
                    const course = [K.U().accent, document.documentElement.style.getPropertyValue('--course-acc').trim(), S.courseAccent()];
                    S.setAccent('#BADBAD');
                    const bad = K.U().accent;
                    S.setAccent(null);
                    return { pal, seen, course, bad };
                }""")
                assert len(acc["pal"]) == 6 and all(re.match(r"^#[0-9A-Fa-f]{6}$", x) for x in acc["pal"]), acc["pal"]
                for hexv, uacc, cssvar in acc["seen"]:
                    assert uacc == hexv and cssvar.lower() == hexv.lower(), f"accent {hexv} not applied: {uacc}, {cssvar}"
                assert acc["course"][0] is None and acc["course"][1].lower() == acc["course"][2].lower(), (
                    f"course colour fallback wrong: {acc['course']}"
                )
                assert acc["bad"] is None, f"Invalid accent should be ignored: {acc['bad']}"

                goal = await pg3.evaluate("""() => {
                    const K = REVISION._core, U = K.U(), out = {};
                    K.Events.list().forEach(e => K.Events.remove(e.id));
                    K.Pace.setGoal('custom', 30);
                    out.g1 = U.dailyGoal; out.tgt1 = U.tgt;
                    out.t1 = K.dailyTarget().t;
                    out.cached = !!U.tgt;
                    K.Pace.setGoal('light');
                    out.g2 = U.dailyGoal; out.tgt2 = U.tgt; out.t2 = K.dailyTarget().t;
                    K.Pace.setGoal('custom', 25);
                    out.tgt3 = U.tgt; out.t3 = K.dailyTarget().t;
                    K.Pace.setGoal('custom', 9999); out.g4 = U.dailyGoal;
                    K.Pace.setGoal('custom', 1); out.g5 = U.dailyGoal;
                    K.Pace.setGoal('auto'); out.g6 = U.dailyGoal;
                    out.tgt6 = U.tgt; out.auto = K.Pace.plan().auto; out.t6 = K.dailyTarget().t;
                    return out;
                }""")
                assert goal["g1"] == {"mode": "custom", "n": 30} and goal["tgt1"] is None, f"goal set did not clear tgt: {goal}"
                assert goal["t1"] == 30 and goal["cached"], f"custom target wrong: {goal['t1']}"
                assert goal["g2"] == {"mode": "light", "n": 10} and goal["tgt2"] is None and goal["t2"] == 10, goal
                assert goal["tgt3"] is None and goal["t3"] == 25, f"same-day goal change not applied: {goal}"
                assert goal["g4"]["n"] == 100 and goal["g5"]["n"] == 5, f"custom goal clamp wrong: {goal['g4']} {goal['g5']}"
                assert goal["g6"] == {"mode": "auto", "n": 0} and goal["tgt6"] is None, goal
                assert goal["auto"] == 15 and goal["t6"] == 15, f"auto no-date target should be 15: {goal}"
                await c3.close()

                # ---------------------------------------------------------
                # B1. Two open tabs save different answers; both survive
                # ---------------------------------------------------------
                c4, pgA = await new_ctx("localStorage.setItem('rev-tour-v1','done')")
                await go_home(pgA)
                pgB = await c4.new_page()
                await route_fonts(pgB)
                pgB.on("pageerror", lambda e: errs.append(f"tab B: {e}"))
                await pgB.goto(url + "#home", wait_until="domcontentloaded")
                await pgB.wait_for_function(READY)
                await pgB.wait_for_selector("body.labs-home .home .nextcard", timeout=5000)
                ids = await pgA.evaluate("() => REVISION.course.questions.filter(q => q.type === 'mcq').map(q => q.id)")
                assert len(ids) >= 5, "Need at least 5 mcq questions for B1"
                rec_js = """(qids) => qids.forEach(id => {
                    const q = REVISION.course.questions.find(x => x.id === id);
                    REVISION.record(q, q.a, 1, false);
                })"""
                await pgB.evaluate(rec_js, ids[:3])
                await pgB.wait_for_timeout(300)
                await pgA.evaluate(rec_js, [ids[4]])
                await pgA.wait_for_timeout(450)
                expected = set(ids[:3] + [ids[4]])
                stored = await pgA.evaluate(
                    """(key) => Object.keys((JSON.parse(localStorage.getItem(key)) || {}).q || {})""",
                    f"rev:{meta['id']}:progress",
                )
                assert set(stored) == expected, f"Two tabs overwrote answers: {stored} vs {sorted(expected)}"
                memA = await pgA.evaluate("() => Object.keys(REVISION.progress.q || {})")
                assert set(memA) == expected, f"Tab A memory lost merged answers: {memA}"
                await c4.close()

                # ---------------------------------------------------------
                # B4. Scope reaches Home's next step and Quick 5 (only one non-first chapter on)
                # ---------------------------------------------------------
                c5, pg5 = await new_ctx("localStorage.setItem('rev-tour-v1','done')")
                await go_home(pg5)
                target_info = await pg5.evaluate("""() => {
                    const K = REVISION._core;
                    const chs = K.C.chapters || [];
                    const secs = K.C.sections || [];
                    const ordered = chs.slice(1).concat(chs.slice(0, 1));
                    const chosen = ordered.find(c =>
                        K.C.questions.filter(q => q.ch === c.id).length >= 5 &&
                        (!secs.length || secs.some(s => s.ch === c.id))
                    ) || chs[0];
                    const tid = chosen.id;
                    K.U().off = chs.map(c => c.id).filter(id => id !== tid);
                    K.U().resume = { view: null, sec: null, beat: null, y: 0 };
                    K.U().tgt = null;
                    K.save(true);
                    return {
                        tid,
                        off: K.U().off,
                        secs: secs.length ? secs.filter(s => s.ch === tid).map(s => s.id) : [tid],
                        count: K.C.questions.filter(q => q.ch === tid).length
                    };
                }""")
                assert target_info["off"] and target_info["secs"] and target_info["count"] >= 5, target_info
                await pg5.wait_for_timeout(250)
                await pg5.reload(wait_until="domcontentloaded")
                await pg5.wait_for_function(READY)
                await pg5.wait_for_selector("body.labs-home .home .nextcard", timeout=5000)
                nxt = await pg5.evaluate("() => ({ sec: document.querySelector('.nextcard')?.dataset.sec, rule: document.querySelector('.nextcard')?.dataset.rule })")
                assert nxt["sec"] in target_info["secs"], f"Home next step ignored scope: {nxt} (target sections {target_info['secs']})"

                await pg5.click('[data-act="labs-quick-start"]')
                await pg5.wait_for_selector(".pract-page .qcard", timeout=4000)
                qchs = []
                for i in range(5):
                    qid = await pg5.get_attribute(".pract-page .qcard", "data-qid")
                    ch = await pg5.evaluate("(id) => (REVISION.course.questions.find(q => q.id === id) || {}).ch", qid)
                    qchs.append(ch)
                    if i < 4:
                        await pg5.click('[data-act="labs-q5-step"][data-dir="1"]')
                        await pg5.wait_for_timeout(80)
                assert len(qchs) == 5 and set(qchs) == {target_info["tid"]}, f"Quick 5 ignored scope: {qchs} (expected {target_info['tid']})"
                await c5.close()

                # ---------------------------------------------------------
                # B6. Backup includes settings, never sync code; Erase -> Replace restores both
                # ---------------------------------------------------------
                c6, pg6 = await new_ctx("localStorage.setItem('rev-tour-v1','done')")
                await go_home(pg6)
                prep = await pg6.evaluate("""(meta) => {
                    const R = REVISION, K = R._core;
                    const firstCh = (K.C.chapters || [])[0]?.id || 'ch1';
                    const qs = R.course.questions.filter(q => q.type === 'mcq').slice(0, 5);
                    const Y = Date.now() - 3 * 864e5;
                    qs.forEach((q, i) => R.record(q, q.a, 1, false, Y + i));
                    if (meta.cid) K.P().cards[meta.cid] = { k: 1, t: Y };
                    K.P().mocks.push({ id: 'm1', label: '', at: Y, n: 5, score: 4, pct: 80, secs: 60, ch: [] });
                    K.Settings.setAccent('#6B3E5E');
                    K.Pace.setGoal('custom', 22);
                    K.Events.add({ kind: 'final', date: '2030-01-01', chapters: [firstCh] });
                    K.U().sync = { code: 'ABCD-EFGH-JKMN', at: 1 };
                    K.save(true);
                    return { ids: qs.map(q => q.id), cid: meta.cid, count: qs.length, firstCh };
                }""", {"cid": meta["cid"]})
                await pg6.wait_for_timeout(250)
                backup_text = await pg6.evaluate("() => JSON.stringify(REVISION._core.Backup.data())")
                data = json.loads(backup_text)
                assert data.get("app") == "revision" and data.get("course") == meta["id"], data.get("app")
                assert "settings" in data and isinstance(data["settings"], dict), f"Backup missing settings block: {list(data)}"
                assert "ABCD-EFGH-JKMN" not in backup_text and "ABCDEFGHJKMN" not in backup_text, "Backup leaked the sync code"
                assert "sync" not in data["settings"], f"Backup settings must not carry sync: {list(data['settings'])}"
                assert data["settings"].get("accent") == "#6B3E5E", data["settings"].get("accent")
                assert data["settings"].get("dailyGoal") == {"mode": "custom", "n": 22}, data["settings"].get("dailyGoal")
                assert any(e.get("chapters") == [prep["firstCh"]] for e in (data["settings"].get("events") or [])), data["settings"].get("events")
                assert len(data["progress"]["q"]) == 5, len(data["progress"]["q"])

                # Erase everything through the Settings UI
                await pg6.click('[data-act="settings"]:not([data-sub]):visible')
                await pg6.wait_for_selector("#ovSet.on", timeout=3000)
                await pg6.click('[data-act="labs-set-go"][data-id="reset"]')
                await pg6.wait_for_selector('#setBody [data-act="reset"]', timeout=2000)
                await pg6.click('#setBody [data-act="reset"]')
                await pg6.click('#setBody [data-act="reset"]')
                await pg6.wait_for_timeout(250)
                erased = await pg6.evaluate("""() => ({
                    q: Object.keys(REVISION._core.P().q || {}).length,
                    resetAt: REVISION._core.P().resetAt || 0
                })""")
                assert erased["q"] == 0 and erased["resetAt"] > 0, f"Erase everything failed: {erased}"

                # Change settings so Replace must really bring them back
                await pg6.evaluate("""() => {
                    const K = REVISION._core;
                    K.Settings.setAccent(null);
                    K.Pace.setGoal('light');
                    K.Events.list().forEach(e => K.Events.remove(e.id));
                    K.save(true);
                }""")
                await pg6.wait_for_timeout(250)
                changed = await pg6.evaluate("() => ({ accent: REVISION._core.U().accent, goal: REVISION._core.U().dailyGoal, events: (REVISION._core.U().events || []).length })")
                assert changed["accent"] is None and changed["goal"] == {"mode": "light", "n": 10} and changed["events"] == 0, changed

                with tempfile.TemporaryDirectory() as td:
                    bpath = Path(td) / "backup.json"
                    bpath.write_text(backup_text, encoding="utf-8")
                    await pg6.click('[data-act="labs-set-back"]')
                    await pg6.click('[data-act="labs-set-go"][data-id="sync"]')
                    await pg6.wait_for_selector('#setBody [data-act="import"]', timeout=2000)
                    async with pg6.expect_file_chooser() as fc_info:
                        await pg6.click('#setBody [data-act="import"]')
                    fc = await fc_info.value
                    await fc.set_files(str(bpath))
                    await pg6.wait_for_selector("#impAsk", timeout=3000)
                    assert await pg6.locator('#impAsk [data-act="imp-replace"]').count() == 1, "Replace option missing"
                    await pg6.click('#impAsk [data-act="imp-replace"]')
                    await pg6.wait_for_timeout(350)
                    restored = await pg6.evaluate("""(meta) => {
                        const K = REVISION._core;
                        return {
                            answers: Object.keys(K.P().q || {}).length,
                            qids: Object.keys(K.P().q || {}).sort(),
                            accent: K.U().accent,
                            goal: K.U().dailyGoal,
                            events: (K.U().events || []).map(e => [e.date, e.chapters || null]),
                            mocks: (K.P().mocks || []).length
                        };
                    }""", meta)
                assert restored["answers"] == 5 and restored["qids"] == sorted(prep["ids"]), (
                    f"Replace did not restore answers: {restored}"
                )
                assert restored["accent"] == "#6B3E5E", f"Replace did not restore accent: {restored['accent']}"
                assert restored["goal"] == {"mode": "custom", "n": 22}, f"Replace did not restore dailyGoal: {restored['goal']}"
                assert ["2030-01-01", [prep["firstCh"]]] in restored["events"], f"Replace did not restore exam event: {restored['events']}"
                assert restored["mocks"] == 1, f"Replace did not restore mocks: {restored['mocks']}"
                await pg6.reload(wait_until="domcontentloaded")
                await pg6.wait_for_function(READY)
                await pg6.wait_for_selector("body.labs-home .home", timeout=4000)
                after_reload = await pg6.evaluate("() => ({ answers: Object.keys(REVISION._core.P().q || {}).length, accent: REVISION._core.U().accent })")
                assert after_reload == {"answers": 5, "accent": "#6B3E5E"}, f"Restored backup did not persist: {after_reload}"
                await c6.close()

                # ---------------------------------------------------------
                # B7. Probe against a real PHP server; missing sync.php keeps the code
                # ---------------------------------------------------------
                c7, pg7 = await new_ctx("localStorage.setItem('rev-tour-v1','done')")
                await go_home(pg7)
                probe_ok = await pg7.evaluate("() => REVISION._core.Sync.probe()")
                assert probe_ok == {"ok": True}, f"Sync.probe() on real sync.php should be ready: {probe_ok}"
                created = await pg7.evaluate("() => REVISION._core.Sync.create()")
                assert created.get("ok") and re.match(r"^[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$", created.get("code", "")), created
                code = created["code"]
                await pg7.wait_for_timeout(250)
                sync_php = tmp / "engine" / "sync.php"
                assert sync_php.is_file()
                moved = tmp / "engine" / "sync.php.off"
                sync_php.rename(moved)
                try:
                    probe_missing = await pg7.evaluate("() => REVISION._core.Sync.probe()")
                    assert probe_missing == {"ok": False, "why": "server"}, f"Missing sync.php probe wrong: {probe_missing}"
                    await pg7.evaluate("() => REVISION._core.Sync.run()")
                    await pg7.wait_for_timeout(250)
                    st = await pg7.evaluate("""(code) => {
                        const K = REVISION._core;
                        const s = K.Sync.state();
                        let saved = null;
                        try { saved = JSON.parse(localStorage.getItem('rev:' + K.C.id + ':ui') || '{}').sync; } catch (e) {}
                        return {
                            gone: s.gone,
                            last: s.last && s.last.state,
                            code: K.U().sync && K.U().sync.code,
                            saved: saved && saved.code
                        };
                    }""", code)
                    assert st["gone"] is False and st["last"] == "err" and st["code"] == code and st["saved"] == code, (
                        f"Missing sync.php deleted or misreported the sync code: {st}"
                    )
                    await pg7.reload(wait_until="domcontentloaded")
                    await pg7.wait_for_function(READY)
                    await pg7.wait_for_timeout(300)
                    kept = await pg7.evaluate("() => ({ code: REVISION._core.U().sync && REVISION._core.U().sync.code, gone: REVISION._core.Sync.state().gone })")
                    assert kept["code"] == code and kept["gone"] is False, f"Sync code lost after reload: {kept}"
                finally:
                    if moved.exists():
                        moved.rename(sync_php)
                await c7.close()

                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_engine_43 ({app.name})")
            finally:
                await browser.close()


def main():
    try:
        asyncio.run(run(resolve_app(sys.argv)))
    except SkipTest as e:
        print(f"SKIP ({e})")


if __name__ == "__main__":
    main()

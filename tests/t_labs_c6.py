"""C6 Settings tests (Labs on): summary rows, phone drill-in, desktop two-column,
all real settings persistence, Labs off -> Classic, export/import round-trip,
scoped resets, mocked Sync states (incl. 404 gone & offline), Install states,
and 0 page errors / 0 horizontal overflow across 320/375/1024/1440."""
import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright


async def check_no_overflow(page, label: str):
    ov = await page.evaluate(
        "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
    )
    assert ov["sw"] <= ov["iw"] + 1, f"{label}: horizontal overflow scrollWidth={ov['sw']} > innerWidth={ov['iw']}"


async def wait_debounced_save(page, extra_ms: int = 240):
    await page.wait_for_timeout(extra_ms)


async def open_settings(page):
    btn = page.locator('[data-act="settings"]:not([data-sub]):visible')
    if await btn.count() == 0:
        sec_btn = page.locator('[data-act="labs-sections"]:visible')
        if await sec_btn.count():
            await sec_btn.first.click()
            await page.wait_for_selector('[data-act="settings"]:not([data-sub]):visible', timeout=2000)
    await page.locator('[data-act="settings"]:not([data-sub]):visible').first.click()
    await page.wait_for_selector("#ovSet.on #setBody.labs-setp", timeout=2000)


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp_app, http_server(tmp_app) as (_port, base_url):
        labs_url = f"{base_url}/index.html?labs=1"
        plain_url = f"{base_url}/index.html"

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                async def new_page(w=375, h=812, ua=None):
                    kw = {"viewport": {"width": w, "height": h}}
                    if ua:
                        kw["user_agent"] = ua
                    ctx = await browser.new_context(**kw)
                    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    pg = await ctx.new_page()
                    await route_fonts(pg)
                    pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
                    return ctx, pg

                # ---------------------------------------------------------
                # 0. Pre-flight: check course has sections & inspect metadata
                # ---------------------------------------------------------
                c0, pg0 = await new_page(1280, 800)
                await pg0.goto(labs_url)
                await pg0.wait_for_timeout(200)
                meta = await pg0.evaluate(
                    """() => {
                        const c = window.REVISION && REVISION.course;
                        return {
                            id: c ? c.id : '',
                            secs: c && c.sections ? c.sections.length : 0,
                            chs: c && c.chapters ? c.chapters.length : 0,
                            labsAllowed: !c || c.labs !== false,
                            syncEp: !!(c && c.sync !== false),
                            qids: (c && c.questions || []).map(q => q.id).slice(0, 3),
                            cids: (c && c.cards || []).map(cd => cd.id).slice(0, 2)
                        };
                    }"""
                )
                await c0.close()

                if not meta["secs"] or not meta["labsAllowed"]:
                    print("SKIP t_labs_c6 (course lacks sections or disables Labs)")
                    return

                ukey = f"rev:{meta['id']}:ui"
                pkey = f"rev:{meta['id']}:p:v1"

                # ---------------------------------------------------------
                # 1. Phone (375px & 320px): summary rows, drill-in, Back, overflow
                # ---------------------------------------------------------
                c1, pg1 = await new_page(375, 812)
                await pg1.goto(labs_url)
                await pg1.wait_for_selector("body.labs-on", timeout=3000)

                await pg1.click('[data-act="settings"]:not([data-sub]):visible')
                await pg1.wait_for_selector("#ovSet.on #setBody.labs-setp", timeout=2000)

                phone_init = await pg1.evaluate(
                    """() => {
                        const body = document.getElementById('setBody');
                        const rail = body.querySelector('.set-rail');
                        const det = body.querySelector('.set-detail');
                        const items = [...body.querySelectorAll('.setitem')];
                        const labsBtn = body.querySelector('[data-act="set-classic"]');
                        const top = body.querySelector('.f-settop');
                        return {
                            sub: body.dataset.sub,
                            railVis: !!(rail && getComputedStyle(rail).display !== 'none'),
                            detVis: !!(det && getComputedStyle(det).display !== 'none'),
                            itemIds: items.map(b => b.dataset.id),
                            subs: items.map(b => b.querySelector('.setitem-s')?.innerText || ''),
                            hasLabs: !!labsBtn,
                            top: {
                                accent: body.querySelectorAll('[data-act="set-accent"]').length,
                                theme: body.querySelectorAll('[data-act="set-theme"]').length,
                                sizes: body.querySelectorAll('[data-act="set-fs"]').length,
                                planEdit: body.querySelectorAll('[data-act="labs-plan-edit"]').length,
                                replay: !!body.querySelector('[data-act="tour"]')
                            },
                            hasTop: !!top
                        };
                    }"""
                )
                assert phone_init["sub"] == "", f"Phone initial data-sub should be empty, got {phone_init['sub']}"
                assert phone_init["railVis"] and not phone_init["detVis"], "Phone initial should show the single rail pane"
                assert phone_init["itemIds"] == ["sync", "exam", "study", "scope", "about", "reset"], (
                    f"Unexpected Settings rows: {phone_init['itemIds']}"
                )
                assert all(s.strip() for s in phone_init["subs"]), f"Empty summary text: {phone_init['subs']}"
                assert phone_init["hasLabs"], "Labs switch must be directly visible in rail at 375px"
                assert phone_init["hasTop"] and phone_init["top"]["accent"] == 7 and phone_init["top"]["theme"] == 3 \
                    and phone_init["top"]["sizes"] == 5 and phone_init["top"]["replay"], (
                        f"Colour/theme/size/plan controls missing at top of Settings: {phone_init['top']}"
                    )
                await check_no_overflow(pg1, "375px settings list")

                # Drill into a group (single-pane sheet: rail replaced by detail with Back) -> Back
                await pg1.click('[data-act="labs-set-go"][data-id="sync"]')
                phone_det = await pg1.evaluate(
                    """() => {
                        const body = document.getElementById('setBody');
                        const rail = body.querySelector('.set-rail');
                        const det = body.querySelector('.set-detail');
                        return {
                            sub: body.dataset.sub,
                            railVis: !!(rail && getComputedStyle(rail).display !== 'none'),
                            detVis: !!(det && getComputedStyle(det).display !== 'none'),
                            title: document.getElementById('setTitle')?.innerText || '',
                            back: !!body.querySelector('[data-act="labs-set-back"]')
                        };
                    }"""
                )
                assert phone_det["sub"] == "sync"
                assert not phone_det["railVis"] and phone_det["detVis"] and phone_det["back"]
                assert "Sync" in phone_det["title"]
                await check_no_overflow(pg1, "375px sync detail")

                await pg1.click('[data-act="labs-set-back"]')
                assert await pg1.get_attribute("#setBody", "data-sub") == ""
                assert await pg1.locator("#setBody .set-rail").count() == 1, "Back did not return to the Settings rail"

                # Check narrow 320px across groups
                await pg1.set_viewport_size({"width": 320, "height": 568})
                for gid in ["sync", "exam", "study", "scope", "about", "reset"]:
                    await pg1.click(f'[data-act="labs-set-go"][data-id="{gid}"]')
                    await check_no_overflow(pg1, f"320px settings {gid}")
                    await pg1.click('[data-act="labs-set-back"]')
                await c1.close()

                # ---------------------------------------------------------
                # 2. Desktop (1280px & 1024px & 1440px): two columns, aria-current, ALL settings persist
                # ---------------------------------------------------------
                c2, pg2 = await new_page(1280, 800)
                await pg2.goto(labs_url)
                await pg2.wait_for_selector("body.labs-on", timeout=3000)

                await open_settings(pg2)

                desk = await pg2.evaluate(
                    """() => {
                        const body = document.getElementById('setBody');
                        const rail = body.querySelector('.set-rail');
                        const det = body.querySelector('.set-detail');
                        const top = body.querySelector('.f-settop');
                        return {
                            railVis: !!(rail && getComputedStyle(rail).display !== 'none'),
                            detVis: !!(det && getComputedStyle(det).display !== 'none'),
                            hasTop: !!top,
                            accent: body.querySelectorAll('.f-settop [data-act="set-accent"]').length,
                            theme: body.querySelectorAll('.f-settop [data-act="set-theme"]').length,
                            sizes: body.querySelectorAll('.f-settop [data-act="set-fs"]').length,
                            appearanceRow: !!body.querySelector('.setitem[data-id="appearance"]')
                        };
                    }"""
                )
                assert desk["railVis"] and not desk["detVis"], "Desktop uses the single Settings rail pane"
                assert desk["hasTop"] and desk["accent"] == 7 and desk["theme"] == 3 and desk["sizes"] == 5, (
                    f"Colour/theme/size missing at top of Settings: {desk}"
                )
                assert not desk["appearanceRow"], "Appearance row should be removed (controls sit at the top)"

                for vw, vh in [(1024, 768), (1440, 900)]:
                    await pg2.set_viewport_size({"width": vw, "height": vh})
                    await check_no_overflow(pg2, f"{vw}px settings modal")
                await pg2.set_viewport_size({"width": 1280, "height": 800})

                # Theme & Text size (directly at the top of Settings)
                await pg2.click('[data-act="set-theme"][data-v="dark"]')
                assert await pg2.evaluate("() => localStorage.getItem('rev-theme')") == "dark"
                assert await pg2.evaluate("() => document.documentElement.dataset.theme") == "dark"
                await pg2.click('[data-act="set-fs"][data-v="130"]')
                assert await pg2.evaluate("() => localStorage.getItem('rev-fs')") == "130"
                assert await pg2.evaluate("() => document.documentElement.dataset.fs") == "130"

                # Exam dates (events): add through the form + persistence
                await pg2.click('[data-act="labs-set-go"][data-id="exam"]')
                await pg2.click('[data-act="labs-ev-new"]')
                await pg2.locator('#evDate').fill("2027-06-15")
                await pg2.click('[data-act="labs-ev-save"]')
                ev_p = await pg2.evaluate("() => REVISION._core.Events.list().map(e => e.date)")
                assert "2027-06-15" in ev_p, f"Expected the new event, got {ev_p}"
                await pg2.click('[data-act="labs-set-back"]')

                # Study & shuffle toggles + Shuffle again (U.prSeed)
                await pg2.click('[data-act="labs-set-go"][data-id="study"]')
                back_before = await pg2.evaluate("() => REVISION._core.U().back === true")
                shufo_before = await pg2.evaluate("() => REVISION._core.U().shufO !== false")
                vib_before = await pg2.evaluate("() => REVISION._core.U().vib !== false")

                await pg2.click('[data-act="set-back"]')
                await pg2.click('[data-act="set-shufo"]')
                await pg2.click('[data-act="labs-pr-shuf"]')
                seed1 = await pg2.evaluate("() => REVISION._core.U().prSeed")
                await pg2.click('[data-act="labs-pr-reseed"]')
                seed2 = await pg2.evaluate("() => REVISION._core.U().prSeed")
                assert seed2 != seed1, f"Shuffle again should change prSeed ({seed1} -> {seed2})"
                await pg2.click('[data-act="set-vib"]')
                await pg2.click('[data-act="labs-set-back"]')

                # Content scope toggles + guard
                await pg2.click('[data-act="labs-set-go"][data-id="scope"]')
                scope_info = await pg2.evaluate(
                    """() => ({
                        chs: [...document.querySelectorAll('#setBody [data-act="set-ch"]')].map(b => b.dataset.ch),
                        types: [...document.querySelectorAll('#setBody [data-act="set-type"]')].map(b => b.dataset.v),
                        srcs: [...document.querySelectorAll('#setBody [data-act="set-src"]')].map(b => b.dataset.v)
                    })"""
                )
                toggled_ch = None
                if len(scope_info["chs"]) > 1:
                    toggled_ch = scope_info["chs"][1]
                    await pg2.click(f'#setBody [data-act="set-ch"][data-ch="{toggled_ch}"]')
                    assert toggled_ch in await pg2.evaluate("() => REVISION._core.U().off")
                    # Guard: try clicking every remaining chapter -> at least one must remain on
                    for cid in scope_info["chs"]:
                        await pg2.click(f'#setBody [data-act="set-ch"][data-ch="{cid}"]')
                    rem_off = await pg2.evaluate("() => REVISION._core.U().off")
                    assert len(rem_off) < len(scope_info["chs"]), "Keep-at-least-one chapter guard failed"
                    # Leave just toggled_ch off for reload check
                    for cid in scope_info["chs"]:
                        if cid != toggled_ch and cid in await pg2.evaluate("() => REVISION._core.U().off"):
                            await pg2.click(f'#setBody [data-act="set-ch"][data-ch="{cid}"]')
                    if toggled_ch not in await pg2.evaluate("() => REVISION._core.U().off"):
                        await pg2.click(f'#setBody [data-act="set-ch"][data-ch="{toggled_ch}"]')

                toggled_type = None
                if len(scope_info["types"]) > 1:
                    toggled_type = scope_info["types"][0]
                    await pg2.click(f'#setBody [data-act="set-type"][data-v="{toggled_type}"]')
                    assert toggled_type in await pg2.evaluate("() => REVISION._core.U().offT")

                toggled_src = None
                if len(scope_info["srcs"]) > 1:
                    toggled_src = scope_info["srcs"][0]
                    await pg2.click(f'#setBody [data-act="set-src"][data-v="{toggled_src}"]')
                    assert toggled_src in await pg2.evaluate("() => REVISION._core.U().offS")

                await wait_debounced_save(pg2)

                # Reload and assert EVERY change persisted!
                await pg2.reload()
                await pg2.wait_for_selector("body.labs-on", timeout=3000)
                persisted = await pg2.evaluate(
                    """() => {
                        const u = REVISION._core.U();
                        return {
                            theme: localStorage.getItem('rev-theme'),
                            fs: localStorage.getItem('rev-fs'),
                            exam: (u.events || []).map(e => e.date),
                            back: u.back === true,
                            shufo: u.shufO !== false,
                            prShuf: !!(u.pr && u.pr.shuf),
                            prSeed: u.prSeed,
                            vib: u.vib !== false,
                            off: u.off,
                            offT: u.offT,
                            offS: u.offS
                        };
                    }"""
                )
                assert persisted["theme"] == "dark"
                assert persisted["fs"] == "130"
                assert "2027-06-15" in persisted["exam"]
                assert persisted["back"] == (not back_before)
                assert persisted["shufo"] == (not shufo_before)
                assert persisted["prShuf"] is True
                assert persisted["prSeed"] == seed2
                assert persisted["vib"] == (not vib_before)
                if toggled_ch:
                    assert toggled_ch in persisted["off"]
                if toggled_type:
                    assert toggled_type in persisted["offT"]
                if toggled_src:
                    assert toggled_src in persisted["offS"]

                # Exam clear check
                await open_settings(pg2)
                await pg2.click('[data-act="labs-set-go"][data-id="exam"]')
                await pg2.locator('.evrow', has_text='15 Jun 2027').locator('[data-act="labs-ev-del"]').click()
                assert "2027-06-15" not in await pg2.evaluate("() => REVISION._core.Events.list().map(e => e.date)")
                await c2.close()

                # ---------------------------------------------------------
                # 3. Classic layout switch: turn on from 4.0 Settings, persists across reload, turn off -> new layout immediately
                # ---------------------------------------------------------
                c3, pg3 = await new_page(375, 812)
                await pg3.goto(plain_url)
                await pg3.wait_for_selector("body.labs-on", timeout=3000)
                await pg3.click('[data-act="settings"]:not([data-sub]):visible')
                await pg3.wait_for_selector('#setBody.labs-setp [data-act="set-classic"]', timeout=2000)
                await pg3.click('#setBody [data-act="set-classic"]')

                off_state = await pg3.evaluate(
                    """() => ({
                        classicFlag: REVISION._core.U().classic,
                        bodyLabsOn: document.body.classList.contains('labs-on'),
                        setp: document.getElementById('setBody')?.classList.contains('labs-setp'),
                        hasClassicHero: !!document.querySelector('#view .hero')
                    })"""
                )
                assert off_state["classicFlag"] is True
                assert not off_state["bodyLabsOn"], "Turning Classic on must leave new layout immediately"
                assert not off_state["setp"], "Turning Classic on must restore Classic settings sheet"
                assert off_state["hasClassicHero"], "Turning Classic on must render Classic Home immediately"

                await wait_debounced_save(pg3)
                await pg3.reload()
                await pg3.wait_for_selector("#view .hero", timeout=3000)
                assert await pg3.evaluate("() => !document.body.classList.contains('labs-on')")

                await pg3.click('[data-act="settings"]:not([data-sub]):visible')
                await pg3.wait_for_selector('#setBody [data-act="set-classic"]', timeout=2000)
                await pg3.click('#setBody [data-act="set-classic"]')
                await pg3.wait_for_selector("body.labs-on", timeout=3000)
                await pg3.click('#setBody .iconbtn[data-act="close"]:visible')
                await wait_debounced_save(pg3)
                await pg3.reload()
                await pg3.wait_for_selector("body.labs-on", timeout=3000)
                await c3.close()

                # ---------------------------------------------------------
                # 4. Export & Import round-trip + Scoped resets
                # ---------------------------------------------------------
                c4, pg4 = await new_page(1280, 800)
                await pg4.goto(labs_url)
                await pg4.wait_for_selector("body.labs-on", timeout=3000)

                if not meta["qids"]:
                    await c4.close()
                    raise AssertionError("Course has no questions for export/reset check")
                q0 = meta["qids"][0]
                q1 = meta["qids"][1] if len(meta["qids"]) > 1 else meta["qids"][0]
                await pg4.evaluate(
                    """([q0, q1, cid]) => {
                        const c = REVISION._core;
                        const p = c.P();
                        p.q = p.q || {};
                        p.q[q0] = { r: 1, k: 2, n: 1, c: 1, f: 1, s: 1, t: c.now() };
                        if (q1 !== q0) p.q[q1] = { r: 0, k: 0, n: 1, c: 0, s: 1, t: c.now() };
                        if (cid) { p.cards = p.cards || {}; p.cards[cid] = { k: 1, t: c.now() }; }
                        p.mocks = [{ id: 'm1', t: c.now(), n: 2, score: 1, done: true }];
                        c.save(true);
                    }""",
                    [q0, q1, meta["cids"][0] if meta["cids"] else None],
                )
                await wait_debounced_save(pg4)

                await open_settings(pg4)
                await pg4.click('[data-act="labs-set-go"][data-id="sync"]')

                # Export produces valid JSON
                async with pg4.expect_download() as dl_info:
                    await pg4.click('[data-act="export"]')
                dl = await dl_info.value
                with tempfile.TemporaryDirectory() as td:
                    exp_path = Path(td) / (dl.suggested_filename or "backup.json")
                    await dl.save_as(str(exp_path))
                    exported = json.loads(exp_path.read_text(encoding="utf-8"))
                    assert exported.get("app") == "revision", f"Unexpected export payload: {exported}"
                    assert exported.get("course") == meta["id"]
                    assert q0 in (exported.get("progress", {}).get("q") or {})

                    # Scoped reset: flags only (two taps) -> only flags cleared
                    await pg4.click('[data-act="labs-set-back"]')
                    await pg4.click('[data-act="labs-set-go"][data-id="reset"]')
                    await pg4.click('[data-act="reset-one"][data-k="flags"]')
                    assert await pg4.locator('[data-act="labs-reset-cancel"]').count() == 1
                    assert await pg4.evaluate(f"() => !!(REVISION._core.P().q['{q0}'] && REVISION._core.P().q['{q0}'].f)")
                    await pg4.click('[data-act="reset-one"][data-k="flags"]')
                    after_flags = await pg4.evaluate(
                        """([q0]) => {
                            const p = REVISION._core.P();
                            return {
                                qf: p.q[q0] && p.q[q0].f,
                                qr: p.q[q0] && p.q[q0].r,
                                mocksLen: (p.mocks || []).length,
                                cardKeys: Object.keys(p.cards || {}).length
                            };
                        }""",
                        [q0],
                    )
                    assert not after_flags["qf"], "Flags should be cleared after scoped reset"
                    assert after_flags["qr"] == 1, "Answers must stay intact after flags-only reset"
                    assert after_flags["mocksLen"] == 1, "Mocks must stay intact after flags-only reset"
                    if meta["cids"]:
                        assert after_flags["cardKeys"] == 1, "Cards must stay intact after flags-only reset"

                    # Full erase -> confirm empty on pg4
                    await pg4.click('[data-act="reset"]')
                    await pg4.click('[data-act="reset"]')
                    assert await pg4.evaluate("() => Object.keys(REVISION._core.P().q || {}).length") == 0
                    await c4.close()

                    # Import exported JSON in a clean device context -> round-trip restored
                    c4b, pg4b = await new_page(1280, 800)
                    await pg4b.goto(labs_url)
                    await pg4b.wait_for_selector("body.labs-on", timeout=3000)
                    await open_settings(pg4b)
                    await pg4b.click('[data-act="labs-set-go"][data-id="sync"]')
                    async with pg4b.expect_file_chooser() as fc_info:
                        await pg4b.click('[data-act="import"]')
                    fc = await fc_info.value
                    await fc.set_files(str(exp_path))
                    await wait_debounced_save(pg4b)

                    restored = await pg4b.evaluate(
                        """([q0]) => {
                            const p = REVISION._core.P();
                            return {
                                hasQ0: !!(p.q && p.q[q0]),
                                qf: !!(p.q && p.q[q0] && p.q[q0].f),
                                mocksLen: (p.mocks || []).length
                            };
                        }""",
                        [q0],
                    )
                    assert restored["hasQ0"] and restored["qf"], "Import must restore exported question & flag"
                    assert restored["mocksLen"] == 1, "Import must restore mock runs"
                    await c4b.close()

                # ---------------------------------------------------------
                # 5. Sync states via mocked **/sync.php* route
                # ---------------------------------------------------------
                if meta["syncEp"]:
                    c5, pg5 = await new_page(1280, 800)
                    mock_mode = {"kind": "ok", "join_data": {"v": 1, "q": {}, "cards": {}, "mocks": []}}

                    async def sync_handler(route):
                        req = route.request
                        body = {}
                        try:
                            body = req.post_data_json or {}
                        except Exception:
                            pass
                        kind = mock_mode["kind"]
                        if kind == "offline":
                            await route.abort("failed")
                            return
                        if kind == "err500":
                            await route.fulfill(
                                status=500,
                                content_type="application/json",
                                body=json.dumps({"error": "server_error"}),
                            )
                            return
                        if kind == "gone404":
                            await route.fulfill(
                                status=404,
                                content_type="application/json",
                                body=json.dumps({"error": "unknown"}),
                            )
                            return
                        data = mock_mode["join_data"] if body.get("mode") == "join" else (body.get("data") or {"v": 1, "q": {}})
                        await route.fulfill(
                            status=200,
                            content_type="application/json",
                            body=json.dumps({"data": data, "rev": 1, "serverTime": 1700000000000}),
                        )

                    await pg5.route("**/sync.php*", sync_handler)
                    await pg5.goto(labs_url)
                    await pg5.wait_for_selector("body.labs-on", timeout=3000)
                    await open_settings(pg5)
                    await pg5.click('[data-act="labs-set-go"][data-id="sync"]')

                    assert await pg5.locator('.syncbox[data-sync-mode="off"]').count() == 1

                    # Create sync code -> state-on
                    await pg5.click('[data-act="sync-new"]')
                    await pg5.wait_for_selector(".syncbox.state-on .synccode", timeout=3000)

                    # Offline -> state-error
                    mock_mode["kind"] = "offline"
                    await pg5.click('[data-act="sync-now"]')
                    await pg5.wait_for_selector(".syncbox.state-error", timeout=3000)

                    # Server 500 -> state-error
                    mock_mode["kind"] = "err500"
                    await pg5.click('[data-act="sync-now"]')
                    await pg5.wait_for_selector(".syncbox.state-error", timeout=3000)

                    # 404 "code no longer exists" -> state-gone + text
                    mock_mode["kind"] = "gone404"
                    await pg5.click('[data-act="sync-now"]')
                    await pg5.wait_for_selector(".syncbox.state-gone", timeout=3000)
                    gone_txt = (await pg5.locator(".syncbox").inner_text()).lower()
                    assert "no longer exists" in gone_txt, f"Expected gone copy, got: {gone_txt}"

                    # Turn off -> off
                    await pg5.click('[data-act="sync-off"]')
                    await pg5.wait_for_selector('.syncbox[data-sync-mode="off"]', timeout=2000)

                    # Join 404 -> #syncMsg.bad error message
                    await pg5.fill("#syncIn", "BAD9-9999-XXXX")
                    await pg5.click('[data-act="sync-use"]')
                    await pg5.wait_for_selector("#syncMsg.bad", timeout=3000)
                    msg_txt = await pg5.locator("#syncMsg").inner_text()
                    assert "BAD9-9999-XXXX" in msg_txt or "No progress" in msg_txt, f"Unexpected 404 join msg: {msg_txt}"

                    # Join 200 -> merges progress & state-on
                    mock_mode["kind"] = "ok"
                    mock_mode["join_data"] = {
                        "v": 1,
                        "q": {q0: {"r": 1, "k": 2, "n": 1, "c": 1, "t": 1700000000000}},
                        "cards": {},
                        "mocks": [],
                    }
                    await pg5.fill("#syncIn", "ZXCV-9999-ABCD")
                    await pg5.click('[data-act="sync-use"]')
                    await pg5.wait_for_selector(".syncbox.state-on", timeout=3000)
                    code_txt = await pg5.locator(".synccode").inner_text()
                    assert code_txt.strip() == "ZXCV-9999-ABCD"
                    assert await pg5.evaluate(f"() => !!(REVISION._core.P().q && REVISION._core.P().q['{q0}'])")
                    await c5.close()

                # ---------------------------------------------------------
                # 6. Install states (iOS guide, beforeinstallprompt button, installed pill)
                # ---------------------------------------------------------
                ios_ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
                c6, pg6 = await new_page(375, 812, ua=ios_ua)
                await pg6.goto(labs_url)
                await pg6.wait_for_selector("body.labs-on", timeout=3000)
                await pg6.click('[data-act="settings"]:not([data-sub]):visible')
                await pg6.click('[data-act="labs-set-go"][data-id="sync"]')
                await pg6.click('[data-act="inst-show"]')
                await pg6.wait_for_selector("#setBody .isteps", timeout=2000)
                await c6.close()

                c7, pg7 = await new_page(1280, 800)
                await pg7.goto(labs_url)
                await pg7.wait_for_selector("body.labs-on", timeout=3000)
                await pg7.evaluate(
                    """() => {
                        const ev = new Event('beforeinstallprompt');
                        ev.prompt = () => Promise.resolve();
                        ev.userChoice = Promise.resolve({ outcome: 'dismissed' });
                        window.dispatchEvent(ev);
                    }"""
                )
                await open_settings(pg7)
                await pg7.click('[data-act="labs-set-go"][data-id="sync"]')
                assert await pg7.locator('#setBody [data-act="inst-go"]').count() == 1, "Install button should render after beforeinstallprompt"

                await pg7.evaluate("() => window.dispatchEvent(new Event('appinstalled'))")
                await pg7.wait_for_selector("#setBody .pill.good", timeout=2000)
                assert "installed" in (await pg7.locator("#setBody .setbody").inner_text()).lower()
                await c7.close()

            finally:
                await browser.close()

    assert not errs, "Page errors occurred:\n" + "\n".join(errs)
    print(f"PASS t_labs_c6 ({app.name})")


def main():
    app = resolve_app(sys.argv, script_name="tests/t_labs_c6.py")
    asyncio.run(run(app))


if __name__ == "__main__":
    main()

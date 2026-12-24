"""Tests for plan 09 E1 — Engine 4.0.0 new-layout default, migrations & switches.

Course-agnostic: reads course id/sections from REVISION.course. Verifies:
  1. Fresh user opens in the new layout with no migration note (plan 10 E4: note is for returning users only).
  2. Migrating U.labs=true stays in the new layout with U.labs removed and no note.
  3. Migrating U.labs=false (3.x user) moves to the new layout with progress kept + note.
  4. Settings -> Classic layout switch & ?classic=1 & ?labs=1 all work as specified.
  5. C.layout: "classic" defaults fresh users to Classic, overridable via Settings or ?labs=1.
  6. Zero page errors and zero horizontal overflow at 320, 375, 1024, and 1440 px.
"""
import asyncio
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright

NOTE_SUB = "Settings → Classic layout switches back"


async def no_sw(route):
    await route.abort()


async def wait_save(pg):
    await pg.wait_for_timeout(240)


async def check_no_overflow(pg, label):
    ov = await pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert ov <= 1, f"{label}: horizontal overflow {ov}px"


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp, http_server(tmp) as (_port, base):
        plain_url = f"{base}/index.html"

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                async def new_page(w, h, init_js=None):
                    ctx = await browser.new_context(viewport={"width": w, "height": h})
                    await ctx.route("**/sw.js", no_sw)
                    if init_js:
                        await ctx.add_init_script(init_js)
                    pg = await ctx.new_page()
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    await route_fonts(pg)
                    return ctx, pg

                # Discover course metadata (course-agnostic)
                c0, pg0 = await new_page(375, 812)
                await pg0.goto(plain_url, wait_until="domcontentloaded")
                meta = await pg0.evaluate(
                    """() => {
                        const c = REVISION.course || {};
                        const secs = Array.isArray(c.sections) ? c.sections : [];
                        const chs = Array.isArray(c.chapters) ? c.chapters : [];
                        return {
                            id: c.id,
                            hasUnits: secs.length > 0 || chs.length > 0,
                            q0: (c.questions && c.questions[0]) ? c.questions[0].id : null
                        };
                    }"""
                )
                await c0.close()

                if not meta or not meta["hasUnits"]:
                    print(f"SKIP t_labs_e40 ({app.name}: no sections or chapters)")
                    return

                ukey = f"rev:{meta['id']}:ui"
                pkey = f"rev:{meta['id']}:progress"

                # 1. Fresh user: gets new layout, no migration note (P1-9), note never fires later either
                c1, pg1 = await new_page(375, 812)
                await pg1.goto(plain_url, wait_until="domcontentloaded")
                await pg1.wait_for_selector("body.labs-on", timeout=3000)
                await pg1.wait_for_timeout(400)
                t_fresh = await pg1.evaluate("document.getElementById('toast').classList.contains('on')")
                assert not t_fresh, "Brand-new first open must not show the new-layout note"
                u1 = await pg1.evaluate("() => JSON.parse(localStorage.getItem(%s))" % json.dumps(ukey))
                assert u1.get("v4Note") is True and "labs" not in u1, f"Fresh U migration unexpected: {u1}"

                await pg1.reload(wait_until="domcontentloaded")
                await pg1.wait_for_selector("body.labs-on", timeout=3000)
                await pg1.wait_for_timeout(300)
                t2_on = await pg1.evaluate("document.getElementById('toast').classList.contains('on')")
                assert not t2_on, "One-time note must not repeat on reload"
                await c1.close()

                # 2. U.labs === true user stays on new layout with labs cleaned up and NO note
                init_labs_true = (
                    f"localStorage.setItem({json.dumps(ukey)}, "
                    f"JSON.stringify({{tab:'home', labs:true, exam:'2027-05-01'}}));"
                )
                c2, pg2 = await new_page(375, 812, init_labs_true)
                await pg2.goto(plain_url, wait_until="domcontentloaded")
                await pg2.wait_for_selector("body.labs-on", timeout=3000)
                await pg2.wait_for_timeout(250)
                u2 = await pg2.evaluate("() => REVISION._core.U()")
                t2 = await pg2.evaluate("document.getElementById('toast').textContent || ''")
                assert u2.get("classic") is False and "labs" not in u2, f"U.labs=true did not migrate cleanly: {u2}"
                assert u2.get("exam") == "2027-05-01", "Migration lost U.exam"
                assert NOTE_SUB not in t2, f"Existing U.labs=true user should not get new-layout toast: {t2}"
                await c2.close()

                # 3. Pre-4.0 U.labs === false user gets new layout + one-time note + progress preserved
                sample_p = {
                    "v": 1, "migr": 34, "sess": 3,
                    "q": {meta["q0"]: {"r": 1, "k": 1, "c": 1, "n": 1, "t": 1000}} if meta["q0"] else {},
                    "cards": {}, "mocks": [], "resetAt": 0
                }
                init_labs_false = (
                    f"localStorage.setItem({json.dumps(ukey)}, JSON.stringify({{tab:'home', labs:false}}));"
                    f"localStorage.setItem({json.dumps(pkey)}, {json.dumps(json.dumps(sample_p))});"
                )
                c3, pg3 = await new_page(375, 812, init_labs_false)
                await pg3.goto(plain_url, wait_until="domcontentloaded")
                await pg3.wait_for_selector("body.labs-on", timeout=3000)
                await pg3.wait_for_selector("#toast.on", timeout=3000)
                t3 = await pg3.evaluate("document.getElementById('toast').textContent || ''")
                assert NOTE_SUB in t3, f"3.x user missing new-layout note: '{t3}'"
                assert "for now" not in t3 and "one release" not in t3, f"Stale wording in new-layout note: '{t3}'"
                if meta["q0"]:
                    kept = await pg3.evaluate("(qid) => !!(REVISION._core.P().q || {})[qid]", meta["q0"])
                    assert kept, "4.0 migration lost saved question progress"
                await c3.close()

                # 4. Classic layout switch, ?classic=1, and ?labs=1
                c4, pg4 = await new_page(375, 812, "localStorage.setItem('rev-tour-v1','done')")
                await pg4.goto(plain_url, wait_until="domcontentloaded")
                await pg4.wait_for_selector("body.labs-on", timeout=3000)
                await pg4.click('[data-act="settings"]:not([data-sub]):visible')
                await pg4.wait_for_selector('#setBody.labs-setp [data-act="set-classic"]', timeout=2000)
                lbl = await pg4.evaluate("document.querySelector('.labs-set-classic')?.innerText || ''")
                assert "Classic layout" in lbl and "Use the older layout" in lbl, f"Classic switch label unexpected: {lbl}"
                assert "for now" not in lbl and "one release" not in lbl, f"Stale Classic wording: {lbl}"
                await pg4.click('#setBody [data-act="set-classic"]')
                await pg4.wait_for_selector("#view .hero", timeout=3000)
                assert await pg4.evaluate("() => !document.body.classList.contains('labs-on') && REVISION._core.U().classic === true")
                await wait_save(pg4)

                # ?labs=1 overrides U.classic=true
                await pg4.goto(f"{plain_url}?labs=1", wait_until="domcontentloaded")
                await pg4.wait_for_selector("body.labs-on", timeout=3000)

                # Toggle Classic back off via Settings, then verify ?classic=1 still forces Classic
                await pg4.goto(plain_url, wait_until="domcontentloaded")
                await pg4.wait_for_selector("#view .hero", timeout=3000)
                await pg4.click('[data-act="settings"]:not([data-sub]):visible')
                await pg4.wait_for_selector('#setBody [data-act="set-classic"]', timeout=2000)
                await pg4.click('#setBody [data-act="set-classic"]')
                await pg4.wait_for_selector("body.labs-on", timeout=3000)
                await wait_save(pg4)

                await pg4.goto(f"{plain_url}?classic=1", wait_until="domcontentloaded")
                await pg4.wait_for_selector("#view .hero", timeout=3000)
                assert not await pg4.evaluate("document.body.classList.contains('labs-on')"), "?classic=1 failed to force Classic"
                await c4.close()

                # 5. Width & overflow checks at 320, 375, 1024, 1440
                for w, h in [(320, 640), (375, 812), (1024, 768), (1440, 900)]:
                    cw, pgw = await new_page(w, h, "localStorage.setItem('rev-tour-v1','done')")
                    for hsh in ["#home", "#sections", "#practice", "#mock"]:
                        await pgw.goto(f"{plain_url}{hsh}", wait_until="domcontentloaded")
                        await pgw.wait_for_selector("body.labs-on", timeout=3000)
                        await check_no_overflow(pgw, f"{w}x{h} {hsh}")
                    await cw.close()

                # 6. C.layout: "classic" defaults fresh users to Classic, overridable by switch or ?labs=1
                with copy_app(app) as tmp2:
                    cj = tmp2 / "course" / "course.js"
                    src = cj.read_text(encoding="utf-8")
                    m = re.search(r"window\.COURSE\s*=\s*\{", src)
                    assert m, "course.js must assign window.COURSE = {...}"
                    cj.write_text(src[:m.end()] + '\n  layout: "classic",' + src[m.end():], encoding="utf-8")
                    with http_server(tmp2) as (_p2, base2):
                        u_cl = f"{base2}/index.html"
                        cc, pgc = await new_page(375, 812, "localStorage.setItem('rev-tour-v1','done')")
                        await pgc.goto(u_cl, wait_until="domcontentloaded")
                        await pgc.wait_for_selector("#view .hero", timeout=3000)
                        assert not await pgc.evaluate("document.body.classList.contains('labs-on')"), \
                            "C.layout:'classic' should default fresh user to Classic"

                        # Switching Classic layout OFF in Settings enables new layout and persists
                        await pgc.click('.top [data-act="settings"]:not([data-sub])')
                        await pgc.wait_for_selector('#setBody [data-act="set-classic"]', timeout=2000)
                        checked = await pgc.evaluate(
                            "document.querySelector('#setBody [data-act=\"set-classic\"]').getAttribute('aria-pressed')"
                        )
                        assert checked == "true", f"Classic toggle should start ON when C.layout==='classic', got {checked}"
                        await pgc.click('#setBody [data-act="set-classic"]')
                        await pgc.wait_for_selector("body.labs-on", timeout=3000)
                        await wait_save(pgc)
                        await pgc.reload(wait_until="domcontentloaded")
                        await pgc.wait_for_selector("body.labs-on", timeout=3000)
                        await cc.close()

                        # Fresh user with ?labs=1 overrides C.layout:'classic'
                        cc2, pgc2 = await new_page(375, 812)
                        await pgc2.goto(f"{u_cl}?labs=1", wait_until="domcontentloaded")
                        await pgc2.wait_for_selector("body.labs-on", timeout=3000)
                        await cc2.close()

                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_labs_e40 ({app.name}: 4.0 default, U.labs migration, Classic switch, ?classic=1, C.layout)")
            finally:
                await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

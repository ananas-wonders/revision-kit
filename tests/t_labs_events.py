"""Exam events: migration from U.exam, add/edit/delete in Settings, next-event pick, past-only shows
nothing, "No exam dates" hides every exam surface, event chapters drive the mock defaults.

usage: python tests/t_labs_events.py <app-folder>
"""
import asyncio
import datetime
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402


def iso(n):
    return (datetime.date.today() + datetime.timedelta(days=n)).isoformat()


SURFACES = """() => ({
  topChip: !!document.querySelector('.top .dayschip'),
  spineExam: !!document.querySelector('#spine .sf-exam'),
  examLine: !!document.querySelector('.exam-date'),
  coverDate: !!document.querySelector('.ct-date'),
})"""


async def fresh(browser, base, w, init=None):
    ctx = await browser.new_context(viewport={"width": w, "height": 900})
    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
    if init:
        await ctx.add_init_script(init)
    page = await ctx.new_page()
    await route_fonts(page)
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    await page.goto(f"{base}/index.html?labs=1#home", wait_until="domcontentloaded")
    await page.wait_for_function("() => window.REVISION && window.REVISION._core && document.body.classList.contains('labs-on')")
    return ctx, page, errs


async def run_checks(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            # --- 1. Migration: the old U.exam becomes the first event, once ---
            # Direct migration check through a fresh page whose storage is seeded before the engine loads
            ctx = await browser.new_context(viewport={"width": 1280, "height": 900})
            await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            page = await ctx.new_page()
            await route_fonts(page)
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            await page.goto(f"{base}/index.html?labs=1#home", wait_until="domcontentloaded")
            await page.wait_for_function("() => window.REVISION && window.REVISION._core")
            kname = await page.evaluate("""() => {
                const u = REVISION._core.U();
                return Object.keys(localStorage).find(k => { try { const o = JSON.parse(localStorage.getItem(k)); return o && o.tab && o.pr && o.keys; } catch (e) { return false; } });
            }""")
            assert kname, "could not find the U storage key"
            await page.evaluate("""([k, d]) => {
                const o = JSON.parse(localStorage.getItem(k));
                delete o.events; delete o.eventsOff; o.exam = d;
                localStorage.setItem(k, JSON.stringify(o));
            }""", [kname, iso(9)])
            await page.reload(wait_until="domcontentloaded")
            await page.wait_for_function("() => window.REVISION && window.REVISION._core && document.body.classList.contains('labs-on')")
            ev = await page.evaluate("() => REVISION._core.Events.list()")
            assert len(ev) == 1 and ev[0]["date"] == iso(9), f"U.exam should become the first event: {ev}"
            assert ev[0]["chapters"] is None
            # once: deleting it does not bring it back after a reload
            await page.evaluate("() => { const E = REVISION._core.Events; E.list().forEach(e => E.remove(e.id)); REVISION._core.save(true); }")
            await page.evaluate("() => window.dispatchEvent(new Event('pagehide'))")   # save is debounced
            await page.wait_for_timeout(250)
            await page.reload(wait_until="domcontentloaded")
            await page.wait_for_function("() => window.REVISION && window.REVISION._core")
            assert await page.evaluate("() => REVISION._core.Events.list().length") == 0, "migration must run only once"
            # Classic keeps working: examDate() follows the next event
            await page.evaluate("(d) => REVISION._core.Events.add({kind: 'quiz', date: d})", iso(4))
            ed = await page.evaluate("() => { const d = REVISION._core.examDate(); return d && d.toLocaleDateString('en-CA'); }")
            assert ed == iso(4), f"core.examDate() should return the next event: {ed}"
            assert not errs, errs
            await ctx.close()

            # --- 2. Settings: add / edit / delete; sorting; Past group ---
            ctx, page, errs = await fresh(browser, base, 390)
            await page.evaluate("() => { const E = REVISION._core.Events; E.list().forEach(e => E.remove(e.id)); E.setOff(false); }")
            await page.evaluate("() => REVISION_LABS.render()")
            await page.click('[data-act="settings"]:not([data-sub]) >> visible=true')
            await page.click('[data-act="labs-set-go"][data-id="exam"]')
            for kind, days, label in (("final", 30, ""), ("midterm", -2, ""), ("quiz", 5, "Quiz 1")):
                await page.click('[data-act="labs-ev-new"]')
                await page.click(f'[data-act="labs-ev-kind"][data-kind="{kind}"]')
                if label:
                    await page.fill('#evLabel', label)
                await page.fill('#evDate', iso(days))
                await page.click('[data-act="labs-ev-save"]')
            rows = await page.evaluate("() => Array.from(document.querySelectorAll('.evrow')).map(r => ({t: r.querySelector('.ev-t').textContent.replace(/\\s+/g, ' ').trim(), past: r.classList.contains('ev-past')}))")
            assert [r["t"].split(" in ")[0] for r in rows] == ["Quiz 1", "Final", "Midterm"], rows
            assert [r["past"] for r in rows] == [False, False, True], rows
            nxt = await page.evaluate("() => REVISION._core.Events.name(REVISION._core.Events.next())")
            assert nxt == "Quiz 1", nxt
            # save without a date is refused with a message
            await page.click('[data-act="labs-ev-new"]')
            await page.click('[data-act="labs-ev-save"]')
            assert await page.locator('#evErr').count() == 1, "missing date should show an error"
            await page.click('[data-act="labs-ev-cancel"]')
            # edit: choose chapters on the quiz
            await page.locator('.evrow', has_text="Quiz 1").locator('[data-act="labs-ev-edit"]').click()
            chs = page.locator('[data-act="labs-ev-ch"]')
            assert await chs.count() >= 2
            await chs.nth(1).click()
            await page.click('[data-act="labs-ev-save"]')
            sel = await page.evaluate("() => REVISION._core.Events.next().chapters")
            assert sel and len(sel) == 1, f"quiz should be limited to one chapter: {sel}"
            # edit back to all chapters
            await page.locator('.evrow', has_text="Quiz 1").locator('[data-act="labs-ev-edit"]').click()
            await page.click('[data-act="labs-ev-all"]')
            await page.click('[data-act="labs-ev-save"]')
            assert await page.evaluate("() => REVISION._core.Events.next().chapters") is None
            # delete
            await page.locator('.evrow', has_text="Midterm").locator('[data-act="labs-ev-del"]').click()
            assert await page.evaluate("() => REVISION._core.Events.list().length") == 2
            assert not errs, errs
            await ctx.close()

            # --- 3. Next event wins everywhere; past-only shows nothing; No dates hides it all ---
            ctx, page, errs = await fresh(browser, base, 1280)
            await page.evaluate("""([a, b, c]) => { const E = REVISION._core.Events; E.list().forEach(e => E.remove(e.id)); E.setOff(false);
                E.add({kind: 'midterm', date: a}); E.add({kind: 'final', date: c}); E.add({kind: 'quiz', date: b}); REVISION_LABS.render(); }""",
                            [iso(-1), iso(6), iso(23)])
            await page.wait_for_timeout(300)
            chip = (await page.evaluate("() => (document.querySelector('.top .dayschip, #spine .sf-exam') || {}).textContent || ''"))
            spine = await page.evaluate("() => (document.querySelector('#spine .sf-exam') || {}).textContent || ''")
            assert "Quiz" in spine and "in 6 days" in spine, f"spine should show the next event: {spine!r}"
            assert "Midterm" not in spine and "passed" not in spine.lower()
            nav = await page.evaluate("() => Array.from(document.querySelectorAll('#spine .spine-nav button span:not(.kbd)')).map(s => s.textContent.trim()).filter(Boolean)")
            assert nav[:4] == ["Home", "Sections", "Practise", "Formulas"], nav
            # past only
            await page.evaluate("""([a, b]) => { const E = REVISION._core.Events; E.list().forEach(e => E.remove(e.id));
                E.add({kind: 'midterm', date: a}); E.add({kind: 'quiz', date: b}); REVISION_LABS.render(); }""", [iso(-1), iso(-8)])
            await page.wait_for_timeout(300)
            s = await page.evaluate(SURFACES)
            assert not s["spineExam"] and not s["topChip"], f"past-only must show nothing: {s}"
            await page.goto(f"{page.url.split('#')[0]}#mock")
            await page.wait_for_selector(".exam-page")
            assert not await page.evaluate("() => !!document.querySelector('.exam-date')")
            assert "passed" not in (await page.evaluate("() => document.body.textContent")).lower().replace("past papers", "")
            # No dates: switch on, everything hidden, events kept, daily target flat
            await page.evaluate("""(a) => { const E = REVISION._core.Events; E.add({kind: 'final', date: a}); E.setOff(true); REVISION_LABS.render(); }""", iso(3))
            await page.wait_for_timeout(300)
            s = await page.evaluate(SURFACES)
            assert not any(s.values()), f"No exam dates must hide every exam surface: {s}"
            assert await page.evaluate("() => REVISION._core.examDate()") is None
            assert await page.evaluate("() => REVISION._core.Events.list().length") == 3, "events are kept while dates are off"
            nsr = await page.evaluate("() => { const u = REVISION._core.U(); u.tgt = null; return REVISION._core.dailyTarget().days; }")
            assert nsr is None, "daily target must not use dates when they are off"
            # Settings switch
            await page.click('[data-act="settings"]:not([data-sub]) >> visible=true')
            await page.click('[data-act="labs-set-go"][data-id="exam"]')
            assert await page.locator('[data-act="labs-ev-new"]').count() == 0, "the editor is hidden while dates are off"
            await page.click('[data-act="labs-ev-off"]')
            assert not await page.evaluate("() => REVISION._core.Events.off()")
            assert await page.locator('[data-act="labs-ev-new"]').count() == 1
            assert not errs, errs
            await ctx.close()

            # --- 4. Event chapters drive the mock defaults ---
            ctx, page, errs = await fresh(browser, base, 1280)
            res = await page.evaluate("""(d) => {
                const c = REVISION._core, E = c.Events;
                E.list().forEach(e => E.remove(e.id)); E.setOff(false); c.U().mockCfg = null;
                const all = c.Mock.cfg().ch.slice();
                const one = c.C.chapters[c.C.chapters.length - 1].id;
                E.add({kind: 'quiz', date: d, chapters: [one]});
                const focused = c.Mock.cfg().ch.slice();
                const pool = c.Mock.pool(c.Mock.cfg()).every(q => q.ch === one);
                c.U().mockCfg = { ch: [c.C.chapters[0].id] };
                const own = c.Mock.cfg().ch.slice();
                return { all, one, focused, pool, own, first: c.C.chapters[0].id };
            }""", iso(5))
            assert len(res["all"]) > 1 and res["focused"] == [res["one"]] and res["pool"], res
            assert res["own"] == [res["first"]], f"the student's own mock chapters still win: {res}"
            assert not errs, errs
            await ctx.close()
        finally:
            await browser.close()


async def main(argv):
    app = resolve_app(argv)
    with copy_app(app) as tmp:
        with http_server(tmp) as (_port, base):
            await run_checks(base)
    print("t_labs_events: ok")


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv))
    except SkipTest as sk:
        print(f"SKIP t_labs_events: {sk}")

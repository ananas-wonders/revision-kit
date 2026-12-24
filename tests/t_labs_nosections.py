"""Plan 09 D2: No-sections course fallback in Engine 4.0 new layout.

Loads a copy of the app with tests/fixtures/course-nosections.js (chapters,
notes with h3/h4, cards, questions, formulas, and NO sections[]) and checks
that Home, Sections map, chapter-as-section reading page (beats sliced at h3/h4,
Keep, Done reading), Practise, and Cram sheet render with zero page errors and
zero horizontal overflow.
"""
import asyncio
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "course-nosections.js"


async def no_sw(route):
    await route.abort()


async def check_no_overflow(pg, label):
    ov = await pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert ov <= 1, f"{label}: horizontal overflow {ov}px"


async def run(app: Path):
    if not FIXTURE.is_file():
        raise FileNotFoundError(f"Missing fixture: {FIXTURE}")

    errs = []
    with copy_app(app) as tmp:
        shutil.copy2(FIXTURE, tmp / "course" / "course.js")
        with http_server(tmp) as (_port, base):
            async with async_playwright() as p:
                browser = await p.chromium.launch()
                try:
                    # Phone 375x812: Fusion Cover -> Skip to Home -> Next step opens ch1 -> Sections -> Practise
                    ctx = await browser.new_context(viewport={"width": 375, "height": 812})
                    await ctx.route("**/sw.js", no_sw)
                    pg = await ctx.new_page()
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    await route_fonts(pg)

                    await pg.goto(f"{base}/index.html?labs=1", wait_until="domcontentloaded")
                    await pg.wait_for_selector("#setupOv #cover:not([hidden])", timeout=4000)
                    await check_no_overflow(pg, "cover-375")

                    # Skip setup -> single-screen Home
                    await pg.click('#cover [data-act="skip"]')
                    await pg.wait_for_function("() => !document.querySelector('#setupOv')", timeout=3000)
                    await pg.wait_for_selector("body.labs-home .home .nextcard", timeout=4000)
                    await check_no_overflow(pg, "home-375")

                    # Next step opens the ch1 chapter (virtual section) page
                    await pg.click(".nextcard")
                    await pg.wait_for_selector("body.labs-section #section-page", timeout=4000)
                    beats = await pg.evaluate("document.querySelectorAll('#section-page .beat').length")
                    assert beats >= 3, f"expected h3/h4 beats for ch1, got {beats}"
                    await check_no_overflow(pg, "sec-ch1-375")

                    # Keep renders card c-ns-1 tagged by chapter, Done marks ch1 seen
                    has_keep_card = await pg.evaluate("!!document.querySelector('#keep [data-cid=\"c-ns-1\"]')")
                    assert has_keep_card, "chapter card c-ns-1 missing from Keep zone"
                    await pg.click('[data-act="labs-done"]')
                    await pg.wait_for_timeout(150)
                    assert await pg.evaluate("REVISION.marks.seen('ch1') === true"), "Done reading did not mark ch1 seen"

                    # Sections map renders both chapters
                    await pg.evaluate("location.hash = '#sections'")
                    await pg.wait_for_selector("body.labs-sections .srow", timeout=4000)
                    map_ids = await pg.evaluate("Array.from(document.querySelectorAll('.sections-page .srow')).map(el => el.dataset.sec)")
                    assert map_ids == ["ch1", "ch2"], f"unexpected section map rows: {map_ids}"
                    await check_no_overflow(pg, "sections-375")

                    # Practise renders and accepts an answer
                    await pg.evaluate("location.hash = '#practice'")
                    await pg.wait_for_selector("body.labs-practice .qcard", timeout=4000)
                    qid = await pg.get_attribute("body.labs-practice .qcard", "data-qid")
                    assert qid, "Practise rendered no question card"
                    await pg.click("body.labs-practice .qcard [data-act='labs-pick']")
                    await pg.wait_for_selector("body.labs-practice .qfb", timeout=3000)
                    await check_no_overflow(pg, "practice-375")

                    # Home after progress
                    await pg.evaluate("location.hash = '#home'")
                    await pg.wait_for_selector("body.labs-home", timeout=4000)
                    await check_no_overflow(pg, "home-375")

                    # 320px narrow check
                    await pg.set_viewport_size({"width": 320, "height": 640})
                    await pg.evaluate("location.hash = '#s/ch2'")
                    await pg.wait_for_selector("body.labs-section #section-page", timeout=4000)
                    await pg.wait_for_timeout(100)
                    await check_no_overflow(pg, "sec-ch2-320")
                    has_f = await pg.evaluate("!!document.querySelector('#keep .fitem')")
                    assert has_f, "chapter formula missing from ch2 Keep zone"
                    await ctx.close()

                    # Desktop 1280x800: spine + Cram sheet (#keys)
                    ctx_d = await browser.new_context(viewport={"width": 1280, "height": 800})
                    await ctx_d.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    await ctx_d.route("**/sw.js", no_sw)
                    pg_d = await ctx_d.new_page()
                    pg_d.on("pageerror", lambda e: errs.append(str(e)))
                    await route_fonts(pg_d)

                    await pg_d.goto(f"{base}/index.html#s/ch1", wait_until="domcontentloaded")
                    await pg_d.wait_for_selector("body.labs-section #spine .srow", timeout=4000)
                    await check_no_overflow(pg_d, "sec-ch1-1280")

                    await pg_d.evaluate("location.hash = '#keys'")
                    await pg_d.wait_for_selector("body.labs-exam .cram-page", timeout=4000)
                    await check_no_overflow(pg_d, "cram-1280")
                    await ctx_d.close()

                    assert not errs, f"Page errors: {errs}"
                    print(f"PASS t_labs_nosections ({app.name}: ch1/ch2 sliced, Home/Sections/Practise/Cram clean)")
                finally:
                    await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

"""Multi-device sync over PHP:
A answers 2 questions and creates a sync code -> B joins with normalized code and sees them ->
B answers & flags a 3rd question -> A pulls via visibilitychange ->
A resets everything -> B pulls and clears."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import SkipTest, copy_app, php_server, resolve_app

from playwright.async_api import async_playwright


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp_app, php_server(tmp_app) as (_proc, _port, base_url):
        url = f"{base_url}/index.html?classic=1"
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                async def new_dev():
                    c = await browser.new_context(viewport={"width": 1280, "height": 800})
                    await c.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    pg = await c.new_page()
                    await route_fonts(pg)
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    await pg.goto(url)
                    await pg.wait_for_timeout(400)
                    return c, pg

                cA, A = await new_dev()
                cB, B = await new_dev()

                # Go to Practice on A and filter to MCQ so [data-act=pick] cards are immediately visible
                await A.click('[data-tab="practice"]:visible')
                await A.wait_for_selector("#prFilters", timeout=2000)
                if await A.locator('[data-act="pr-ty"]').count():
                    await A.select_option('[data-act="pr-ty"]', "mcq")
                    await A.wait_for_timeout(150)

                qids = await A.evaluate(
                    "() => [...document.querySelectorAll('#view article.q')].slice(0, 3).map(a => a.dataset.qid)"
                )
                assert len(qids) >= 3, f"Need at least 3 MCQ questions, got {qids}"
                q1, q2, q3 = qids[0], qids[1], qids[2]

                await A.click(f'#pr-{q1} [data-act="pick"] >> nth=0')
                await A.click(f'#pr-{q2} [data-act="pick"] >> nth=0')
                await A.click('[data-act="settings"]:visible')
                await A.click('[data-act="sync-new"]')
                await A.wait_for_selector(".synccode", timeout=4000)
                # save() is debounced by 150 ms; wait for the code to reach localStorage before reading it
                await A.wait_for_function(
                    "() => { try { const u = JSON.parse(localStorage.getItem('rev:' + REVISION.course.id + ':ui')); return !!(u && u.sync && u.sync.code); } catch (e) { return false; } }",
                    timeout=4000,
                )
                code = await A.evaluate(
                    "() => JSON.parse(localStorage.getItem('rev:' + REVISION.course.id + ':ui')).sync.code"
                )
                assert code and len(code.replace("-", "")) == 12, f"Bad sync code: {code!r}"

                # B joins using lowercase dashless code
                await B.click('[data-act="settings"]:visible')
                await B.fill("#syncIn", code.lower().replace("-", ""))
                await B.click('[data-act="sync-use"]')
                await B.wait_for_selector(".synccode", timeout=4000)
                b_keys = await B.evaluate("Object.keys(REVISION.progress.q)")
                assert q1 in b_keys and q2 in b_keys, f"B missing synced answers: {b_keys}"

                # B answers & flags q3, waits for 4s debounced sync
                await B.keyboard.press("Escape")
                await B.click('[data-tab="practice"]:visible')
                if await B.locator('[data-act="pr-ty"]').count():
                    await B.select_option('[data-act="pr-ty"]', "mcq")
                    await B.wait_for_timeout(150)
                await B.click(f'#pr-{q3} [data-act="pick"] >> nth=0')
                await B.click(f'#pr-{q3} [data-act="flag"]')
                await B.wait_for_timeout(5500)

                # A pulls via visibilitychange
                await A.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
                await A.wait_for_function(
                    f"() => !!(REVISION.progress.q[{q3!r}] && REVISION.progress.q[{q3!r}].f)",
                    timeout=5000,
                )

                # A resets everything -> propagates to B
                await A.click('[data-act="reset"]')
                await A.click('[data-act="reset"]')
                await A.wait_for_timeout(5500)

                await B.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
                await B.wait_for_function(
                    "() => Object.keys(REVISION.progress.q).length === 0",
                    timeout=5000,
                )

                await cA.close()
                await cB.close()
                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_sync ({app.name})")
            finally:
                await browser.close()


if __name__ == "__main__":
    try:
        asyncio.run(run(resolve_app(sys.argv)))
    except SkipTest as e:
        print(f"SKIP ({e})")
        sys.exit(0)

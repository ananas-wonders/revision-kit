"""Service worker update flow: publish -> update bar -> Update loads new content;
notice held while a mock exam is active and shown after submit; Later hides it and
brings it back after 30 minutes on screen, but a reload starts the new version."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright

BAR_JS = "(() => { const b = document.getElementById('updBar'); return !!(b && b.classList.contains('on')); })()"


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp_app, http_server(tmp_app) as (_port, base_url):
        url = f"{base_url}/index.html?classic=1"
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                ctx = await browser.new_context(
                    viewport={"width": 375, "height": 780},
                    device_scale_factor=2,
                    is_mobile=True,
                    has_touch=True,
                )
                await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                pg = await ctx.new_page()
                await route_fonts(pg)
                pg.on("pageerror", lambda e: errs.append(str(e)))

                # 1. First visit: SW installs & claims, no update bar
                await pg.goto(url)
                await pg.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=8000)
                await pg.wait_for_timeout(3000)
                assert not await pg.evaluate(BAR_JS), "Update bar should not show on first visit"

                # 2. Reload with no changes: still controlled, no update bar
                await pg.reload()
                await pg.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=8000)
                await pg.wait_for_timeout(3000)
                assert not await pg.evaluate(BAR_JS), "Update bar should not show when nothing changed"

                # 3. Publish a course change -> check() -> bar appears
                course_js = tmp_app / "course" / "course.js"
                course_js.write_text(
                    course_js.read_text(encoding="utf-8") + "\nwindow.__NEWVER=1;\n",
                    encoding="utf-8",
                )
                await pg.evaluate("window.dispatchEvent(new PointerEvent('pointerdown'))")
                await pg.evaluate("REVISION.update.check(true)")
                await pg.wait_for_selector("#updBar.on", timeout=8000)
                assert await pg.evaluate(BAR_JS), "Update bar did not appear after publish"

                # 4. Tap Update -> reloads with new content, bar gone
                await pg.click('[data-act="upd-now"]')
                try:
                    await pg.wait_for_function("() => window.__NEWVER === 1", timeout=6000)
                except Exception as exc:
                    raise AssertionError("upd-now did not reload with updated course.js (window.__NEWVER !== 1)") from exc
                await pg.wait_for_timeout(400)
                assert not await pg.evaluate(BAR_JS), "Update bar should be hidden after Update reload"

                # 5. Start a mock, publish another change -> notice held until submit
                course_js.write_text(
                    course_js.read_text(encoding="utf-8") + "\nwindow.__NEWVER=2;\n",
                    encoding="utf-8",
                )
                if await pg.locator('[data-tab="mock"]:visible').count():
                    await pg.click('[data-tab="mock"]:visible')
                else:
                    await pg.click('.bnav [data-act="more"]')
                    await pg.wait_for_selector('#ovMore.on [data-tab="mock"]', timeout=2000)
                    await pg.click('#ovMore [data-tab="mock"]')
                await pg.wait_for_selector('[data-act="mk-start"]', timeout=3000)
                await pg.click('[data-act="mk-start"]')
                await pg.wait_for_selector('[data-act="mk-submit"]', timeout=3000)

                await pg.evaluate("REVISION.update.check(true)")
                await pg.wait_for_timeout(2500)
                assert not await pg.evaluate(BAR_JS), "Update bar must be held during an active mock"

                # 6. Submit mock (tap twice if confirmation for blanks is shown) -> bar shows
                await pg.click('[data-act="mk-submit"]')
                await pg.wait_for_timeout(250)
                if not await pg.evaluate("/Your result|Mark your written answers/.test(document.body.innerText)"):
                    await pg.click('[data-act="mk-submit"]')
                await pg.wait_for_function(
                    "() => /Your result|Mark your written answers/.test(document.body.innerText)",
                    timeout=5000,
                )
                await pg.wait_for_selector("#updBar.on", timeout=8000)

                # 7. Tap Later -> bar hides
                await pg.click('[data-act="upd-later"]')
                await pg.wait_for_timeout(400)
                assert not await pg.evaluate(BAR_JS), "Update bar should hide after Later"

                # 8. Plan 03 #2: after 30 minutes back on screen, the bar returns.
                #    The test hook ages the stored Later time; the real visibility handler does the rest.
                await pg.evaluate("REVISION.update._test('laterAged', 31*60*1000)")
                await pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
                try:
                    await pg.wait_for_selector("#updBar.on", timeout=4000)
                except Exception as exc:
                    raise AssertionError("Update bar did not return 30+ minutes after Later") from exc
                assert await pg.evaluate(BAR_JS), "Update bar should return after the Later reminder delay"

                # 9. Reload: the new version is running and no bar (the reminder does not survive a reload)
                await pg.reload()
                await pg.wait_for_function("() => window.__NEWVER === 2", timeout=8000)
                await pg.wait_for_timeout(1200)
                assert not await pg.evaluate(BAR_JS), "Update bar should not return after a reload"
                assert await pg.evaluate("sessionStorage.getItem('rev-upd-later') === null"), (
                    "The Later reminder must be cleared by a reload"
                )

                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_upd ({app.name})")
            finally:
                await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

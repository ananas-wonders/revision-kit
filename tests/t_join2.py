"""Sync join edge cases & offline errors over PHP:
create code, B joins & answers -> A syncs manually -> C tries bad code (rejected,
no store created) -> stop PHP -> C sees offline errors on join and create."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import SkipTest, copy_app, php_server, resolve_app

from playwright.async_api import async_playwright


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp_app, php_server(tmp_app) as (proc, _port, base_url):
        url = f"{base_url}/index.html?classic=1"
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                async def dev():
                    c = await browser.new_context(
                        viewport={"width": 390, "height": 800}, device_scale_factor=2
                    )
                    await c.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    pg = await c.new_page()
                    await route_fonts(pg)
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    await pg.goto(url)
                    await pg.wait_for_timeout(600)
                    return c, pg

                async def open_settings(pg):
                    await pg.evaluate(
                        "[...document.querySelectorAll('[data-act=settings]')].find(x => x.offsetParent).click()"
                    )
                    await pg.wait_for_selector("#ovSet.on", timeout=2000)

                cA, A = await dev()
                await open_settings(A)
                await A.click('[data-act="sync-new"]')
                await A.wait_for_selector(".synccode", timeout=4000)
                code = (await A.inner_text(".synccode")).strip()

                cB, B = await dev()
                await open_settings(B)
                await B.fill("#syncIn", code)
                await B.press("#syncIn", "Enter")
                await B.wait_for_selector(".synccode", timeout=4000)
                await B.keyboard.press("Escape")

                await B.evaluate("document.querySelector('.rail [data-tab=practice]').click()")
                await B.wait_for_selector("#prFilters", timeout=2000)
                if await B.locator('[data-act="pr-ty"]').is_visible():
                    await B.select_option('[data-act="pr-ty"]', "mcq")
                    await B.wait_for_timeout(150)
                await B.click('main [data-act="pick"] >> nth=0')
                await B.wait_for_timeout(5500)

                await A.click('[data-act="sync-now"]')
                await A.wait_for_function(
                    "() => Object.keys(REVISION.progress.q).length >= 1",
                    timeout=5000,
                )

                # Typo code rejected and creates nothing
                cC, C = await dev()
                await open_settings(C)
                sync_dir = tmp_app / "engine" / "sync-data"

                def store_files():
                    # .ratelimit.json is written for every unknown code on purpose; lock files are bookkeeping
                    if not sync_dir.exists():
                        return set()
                    return {p for p in sync_dir.glob("*")
                            if p.name != ".ratelimit.json" and not p.name.endswith(".lock")}

                before_files = store_files()

                await C.fill("#syncIn", "QQQQ-WWWW-RRRR")
                await C.press("#syncIn", "Enter")
                await C.wait_for_selector("#syncMsg:not([hidden])", timeout=4000)
                typo_msg = (await C.inner_text("#syncMsg")).strip()
                assert typo_msg, "Expected error message for unknown sync code"
                assert not await C.locator(".synccode").count(), "Typo code should not link device"
                after_files = store_files()
                assert after_files == before_files, "Unknown sync code must not create store files"

                # Stop PHP server -> verify offline messages on join and create
                proc.terminate()
                proc.wait(timeout=5)
                await asyncio.sleep(0.3)

                await C.fill("#syncIn", code)
                await C.press("#syncIn", "Enter")
                await C.wait_for_selector("#syncMsg:not([hidden])", timeout=4000)
                off_join = (await C.inner_text("#syncMsg")).strip()
                assert "reach" in off_join.lower() or "connection" in off_join.lower(), (
                    f"Expected offline message on join, got {off_join!r}"
                )

                await C.click('[data-act="sync-new"]')
                await C.wait_for_selector("#syncMsg:not([hidden])", timeout=4000)
                off_create = (await C.inner_text("#syncMsg")).strip()
                assert "reach" in off_create.lower() or "connection" in off_create.lower(), (
                    f"Expected offline message on create, got {off_create!r}"
                )
                assert not await C.locator(".synccode").count(), "Offline create should not link device"

                await cA.close()
                await cB.close()
                await cC.close()
                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_join2 ({app.name})")
            finally:
                await browser.close()


if __name__ == "__main__":
    try:
        asyncio.run(run(resolve_app(sys.argv)))
    except SkipTest as e:
        print(f"SKIP ({e})")
        sys.exit(0)

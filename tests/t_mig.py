"""Engine version migration over service worker:
a phone cached on an older engine (3.3.0) receives an upload of <app-folder>
and is running the target engine version by the second open."""
import asyncio
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import _ignore_copy, copy_app, http_server, resolve_app

from playwright.async_api import async_playwright


def _patch_version(app_dir: Path, ver: str):
    app_js = app_dir / "engine" / "app.js"
    js_txt = app_js.read_text(encoding="utf-8")
    js_new, n1 = re.subn(r"(ENGINE_VERSION\s*=\s*['\"])[^'\"]+(['\"])", rf"\g<1>{ver}\g<2>", js_txt, count=1)
    assert n1 == 1, "Could not locate ENGINE_VERSION in engine/app.js"
    app_js.write_text(js_new, encoding="utf-8")

    sw_js = app_dir / "sw.js"
    sw_txt = sw_js.read_text(encoding="utf-8")
    sw_new, n2 = re.subn(r"(const\s+VERSION\s*=\s*['\"])[^'\"]+(['\"])", rf"\g<1>{ver}\g<2>", sw_txt, count=1)
    assert n2 == 1, "Could not locate VERSION in sw.js"
    sw_js.write_text(sw_new, encoding="utf-8")


async def run(app: Path):
    m = re.search(r"ENGINE_VERSION\s*=\s*['\"]([^'\"]+)['\"]", (app / "engine" / "app.js").read_text(encoding="utf-8"))
    assert m, f"Missing ENGINE_VERSION in {app / 'engine' / 'app.js'}"
    target_ver = m.group(1)
    old_ver = "3.2.9" if target_ver == "3.3.0" else "3.3.0"

    errs = []
    with copy_app(app) as tmp_app:
        _patch_version(tmp_app, old_ver)
        with http_server(tmp_app) as (_port, base_url):
            url = f"{base_url}/index.html"
            async with async_playwright() as p:
                browser = await p.chromium.launch()
                try:
                    ctx = await browser.new_context(viewport={"width": 375, "height": 780})
                    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    pg = await ctx.new_page()
                    await route_fonts(pg)
                    pg.on("pageerror", lambda e: errs.append(str(e)))

                    # Visit 1 + reload: install and activate old SW
                    await pg.goto(url)
                    await pg.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=8000)
                    await pg.wait_for_timeout(1500)
                    await pg.reload()
                    await pg.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=8000)
                    await pg.wait_for_timeout(1000)
                    installed = await pg.evaluate("REVISION.version")
                    assert installed == old_ver, f"Expected old version {old_ver}, got {installed}"

                    # Upload the real target app files over the server directory
                    shutil.copytree(app, tmp_app, dirs_exist_ok=True, ignore=_ignore_copy)

                    async def sw_try(js, timeout=6000):
                        """evaluate while the service worker's 3.x->4.x bridge may be navigating"""
                        try:
                            return await pg.wait_for_function(js, timeout=timeout)
                        except Exception:
                            return None

                    async def ver():
                        for _ in range(20):
                            try:
                                return await pg.evaluate("() => window.REVISION && REVISION.version")
                            except Exception:
                                await pg.wait_for_timeout(400)
                        return None

                    # the 3.x page only offers an "Update" bar; the new sw.js reloads open windows itself
                    for _ in range(30):
                        if await ver() == target_ver:
                            break
                        await pg.wait_for_timeout(500)
                    assert await ver() == target_ver, (
                        f"Expected the bridge to move an open 3.x page to {target_ver}, got {await ver()}"
                    )
                    bar = await pg.evaluate(
                        "!!(document.getElementById('updBar')||{}).classList?.contains('on')"
                    )
                    assert not bar, "Bridge reload should not leave the update bar up"
                    await pg.reload()
                    await pg.wait_for_function("() => !!window.REVISION", timeout=8000)
                    await pg.wait_for_timeout(1000)
                    assert await pg.evaluate("REVISION.version") == target_ver
                    bar = await pg.evaluate(
                        "!!(document.getElementById('updBar')||{}).classList?.contains('on')"
                    )
                    assert not bar, "No bar should remain once the new engine is running"
                    assert not errs, f"Page errors: {errs}"
                    print(f"PASS t_mig ({app.name}: {old_ver} -> {target_ver})")
                finally:
                    await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

"""Service worker cache & update tests (Plan 03 item 1, Engine 4.3 B2/B3):
1. A failed download during a fresh install aborts install cleanly (no controller, no empty cache).
2. Successful install uses a scope-safe cache name `rev-v<version>-<hash>` and canonical app-file keys
   (no ?v= entries; a cache miss is filled under the canonical path).
3. Publish a course.js change, run update check -> update bar appears -> Update loads new file.
4. Activate deletes any pre-existing ?v= app-file entries.
5. A failed download during an *update* aborts it cleanly: the old cache stays intact and the app
   still opens when the server is stopped (B2)."""
import asyncio
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright

APP_FILE_PATHS = {
    "/",
    "/index.html",
    "/engine/app.css",
    "/engine/app.js",
    "/engine/labs.css",
    "/engine/labs.js",
    "/course/course.js",
    "/manifest.webmanifest",
}


async def _cache_urls(pg):
    return await pg.evaluate(
        """async () => {
            const ks = await caches.keys();
            const out = {};
            for (const k of ks) {
                const c = await caches.open(k);
                out[k] = (await c.keys()).map(r => r.url);
            }
            return out;
        }"""
    )


def _query_app_entries(cache_map):
    bad = []
    for cname, urls in cache_map.items():
        for u in urls:
            if "?" not in u:
                continue
            path = "/" + u.split("://", 1)[1].split("/", 1)[1].split("?", 1)[0]
            if path in APP_FILE_PATHS:
                bad.append((cname, u))
    return bad


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp_app:
        srv = http_server(tmp_app)
        _port, base_url = srv.__enter__()
        url = f"{base_url}/index.html"
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch()
                try:
                    # --- 1. A failed download during a fresh install aborts cleanly ---
                    ctx0 = await browser.new_context(viewport={"width": 375, "height": 780})
                    await ctx0.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    aborted0 = [False]
                    fail_manifest = [True]

                    async def abort_first_install(route):
                        if fail_manifest[0] and route.request.url.endswith("/manifest.webmanifest"):
                            aborted0[0] = True
                            await route.abort()
                            return
                        await route.continue_()

                    await ctx0.route("**/*", abort_first_install)
                    await route_fonts(ctx0)
                    pg0 = await ctx0.new_page()
                    pg0.on("pageerror", lambda e: errs.append(str(e)))
                    await pg0.goto(url)
                    await pg0.wait_for_timeout(1600)
                    assert aborted0[0], "Expected the first install route to abort manifest.webmanifest"
                    assert not await pg0.evaluate("() => !!navigator.serviceWorker.controller"), (
                        "A failed install must not activate a controller"
                    )
                    cmap0 = await _cache_urls(pg0)
                    for k, urls in cmap0.items():
                        if k.startswith("rev-v"):
                            assert not any(u.endswith("/manifest.webmanifest") for u in urls), (
                                f"Aborted install cached the failed manifest download: {cmap0}"
                            )
                    await ctx0.close()

                    # --- 2. Normal install: scope-safe cache name, canonical keys ---
                    ctx = await browser.new_context(viewport={"width": 375, "height": 780})
                    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    await route_fonts(ctx)
                    pg = await ctx.new_page()
                    pg.on("pageerror", lambda e: errs.append(str(e)))

                    await pg.goto(url)
                    await pg.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=10000)
                    await pg.reload()
                    await pg.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=8000)
                    await pg.wait_for_timeout(400)

                    cmap = await _cache_urls(pg)
                    cache_names = [k for k in cmap if k.startswith("rev-v")]
                    assert cache_names, f"No rev-v cache created: {cmap}"
                    assert all(re.match(r"^rev-v\d+\.\d+\.\d+-[a-z0-9]+$", k) for k in cache_names), (
                        f"Cache names must be rev-v<version>-<scope hash>: {cache_names}"
                    )
                    assert not any(k.startswith("rev-app-") for k in cmap), f"Legacy cache name used: {cache_names}"

                    bad = _query_app_entries(cmap)
                    assert not bad, f"Found ?v= cache entries for app files after fetch(): {bad}"

                    all_urls = [u for urls in cmap.values() for u in urls]
                    assert f"{base_url}/course/course.js" in all_urls, (
                        f"Expected canonical course/course.js key in cache, got {cmap}"
                    )

                    # A cache miss filled by fetch() keeps the canonical key (no ?v=)
                    await pg.evaluate(
                        """async (u) => {
                            const ks = await caches.keys();
                            const c = await caches.open(ks.find(x => x.startsWith('rev-v')));
                            await c.delete(new Request(u));
                        }""",
                        f"{base_url}/course/course.js",
                    )
                    await pg.reload()
                    await pg.wait_for_timeout(500)
                    cmap_miss = await _cache_urls(pg)
                    miss_urls = [u for urls in cmap_miss.values() for u in urls]
                    assert f"{base_url}/course/course.js" in miss_urls, (
                        f"fetch() miss was not stored under the canonical key: {cmap_miss}"
                    )
                    bad_miss = _query_app_entries(cmap_miss)
                    assert not bad_miss, f"fetch() miss stored a ?v= entry: {bad_miss}"

                    # --- 3. Publish a change -> check() -> update bar -> Update loads new file ---
                    course_js = tmp_app / "course" / "course.js"
                    course_js.write_text(
                        course_js.read_text(encoding="utf-8") + "\nwindow.__CACHE_NEW=1;\n",
                        encoding="utf-8",
                    )
                    await pg.evaluate("window.dispatchEvent(new PointerEvent('pointerdown'))")
                    await pg.evaluate("REVISION.update.check(true)")
                    await pg.wait_for_selector("#updBar.on", timeout=8000)

                    await pg.click('[data-act="upd-now"]')
                    await pg.wait_for_function("() => window.__CACHE_NEW === 1", timeout=8000)

                    cmap2 = await _cache_urls(pg)
                    bad2 = _query_app_entries(cmap2)
                    assert not bad2, f"Found ?v= cache entries after check/update: {bad2}"

                    # --- 4. activate() purges pre-existing ?v= app-file entries ---
                    await pg.evaluate(
                        """async (staleUrl) => {
                            const ks = await caches.keys();
                            const k = ks.find(x => x.startsWith('rev-v'));
                            const c = await caches.open(k);
                            await c.put(new Request(staleUrl), new Response('window.__CACHE_NEW=0;', {
                                headers: {'Content-Type': 'application/javascript'}
                            }));
                        }""",
                        f"{base_url}/course/course.js?v=STALE",
                    )
                    sw_js = tmp_app / "sw.js"
                    sw_orig = sw_js.read_text(encoding="utf-8")
                    m = re.search(r"const VERSION = '([^']+)';", sw_orig)
                    assert m, "sw.js must declare const VERSION = '...'"
                    old_ver = m.group(1)
                    sw_js.write_text(sw_orig + "\n/* bump */\n", encoding="utf-8")
                    await pg.evaluate(
                        """async () => {
                            const reg = await navigator.serviceWorker.getRegistration();
                            await reg.update();
                        }"""
                    )
                    await pg.wait_for_timeout(1200)

                    async def cache_urls_settled(page):
                        """a new controller can trigger the engine's silent reload; retry across it"""
                        for _ in range(15):
                            try:
                                return await _cache_urls(page)
                            except Exception:
                                await page.wait_for_timeout(400)
                        return await _cache_urls(page)

                    cmap3 = await cache_urls_settled(pg)
                    bad3 = _query_app_entries(cmap3)
                    assert not bad3, f"activate() failed to purge ?v= cache entries: {bad3}"

                    # --- 5. B2: failed download during an *update* keeps the old cache (offline boot works) ---
                    new_ver = "99.0.0" if old_ver != "99.0.0" else "99.0.1"
                    sw_fail = sw_orig.replace(m.group(0), f"const VERSION = '{new_ver}';", 1) + "\n/* next version */\n"
                    assert sw_fail != sw_orig
                    await ctx.route("**/*", abort_first_install)
                    aborted0[0] = False
                    fail_manifest[0] = True
                    sw_js.write_text(sw_fail, encoding="utf-8")
                    await pg.evaluate(
                        """async () => {
                            const reg = await navigator.serviceWorker.getRegistration();
                            await reg.update();
                        }"""
                    )
                    await pg.wait_for_timeout(1600)
                    assert aborted0[0], "Expected the update install route to abort manifest.webmanifest"

                    cmap4 = await _cache_urls(pg)
                    old_caches = {k: v for k, v in cmap4.items() if k.startswith(f"rev-v{old_ver}-")}
                    assert old_caches and all(len(v) >= len(APP_FILE_PATHS) for v in old_caches.values()), (
                        f"Aborted update destroyed the old offline cache: {cmap4}"
                    )
                    for k, urls in cmap4.items():
                        if k.startswith(f"rev-v{new_ver}-"):
                            assert not any(u.endswith("/manifest.webmanifest") for u in urls), (
                                f"Aborted update cached the failed manifest download: {cmap4}"
                            )
                    assert await pg.evaluate("() => !!navigator.serviceWorker.controller"), (
                        "Old service worker should still control the page after a failed update"
                    )
                    fail_manifest[0] = False

                    # Stop the server for real; Playwright's offline mode misses SW fetches.
                    srv.__exit__(None, None, None)
                    srv = None
                    await pg.close()
                    pg_off = await ctx.new_page()
                    pg_off.on("pageerror", lambda e: errs.append(f"offline: {e}"))
                    await pg_off.goto(url, wait_until="domcontentloaded", timeout=8000)
                    await pg_off.wait_for_function("() => window.REVISION && window.REVISION.course", timeout=8000)
                    assert await pg_off.evaluate("() => REVISION.version") == old_ver, (
                        "Offline boot after an aborted update should still run the old engine"
                    )
                    assert await pg_off.evaluate("() => !!document.querySelector('body')"), "Offline page did not render"

                    await ctx.close()
                    assert not errs, f"Page errors: {errs}"
                    print(
                        f"PASS t_cache ({app.name}: scope-safe cache, canonical keys, failed fresh install aborted, "
                        f"failed update kept {old_ver} offline cache)"
                    )
                finally:
                    await browser.close()
        finally:
            if srv is not None:
                srv.__exit__(None, None, None)


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

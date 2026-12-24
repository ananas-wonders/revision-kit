"""Plan 10 E3 — mock runner actions stay on screen; skipped grid tiles stay in the grid."""
import asyncio
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402

BAR_SELECTORS = {
    "Finish": '.mockbar [data-act="labs-mk-submit"]',
    "Abandon": '.mockbar [data-act="labs-mk-quit"]',
    "Grid": '.mockbar [data-act="labs-mk-grid"]',
}
MEASURE = """(sels) => {
  const W = document.documentElement.clientWidth;
  const out = { W, sw: document.documentElement.scrollWidth };
  for (const k of Object.keys(sels)) {
    const el = document.querySelector(sels[k]);
    if (!el) { out[k] = null; continue; }
    const r = el.getBoundingClientRect();
    out[k] = { left: r.left, right: r.right, top: r.top, bottom: r.bottom, height: r.height };
  }
  const nx = document.querySelector('.practfoot [data-act="labs-mk-step"][data-dir="1"]')
    || document.querySelector('.practfoot [data-act="labs-mk-submit"]');
  if (nx) {
    const r = nx.getBoundingClientRect();
    out.Next = { left: r.left, right: r.right, top: r.top, bottom: r.bottom, height: r.height };
  } else out.Next = null;
  return out;
}"""


def _check_bar(m: dict, label: str) -> None:
    assert m["sw"] <= m["W"], f"Horizontal overflow ({label}): scrollWidth={m['sw']} > {m['W']}"
    for name in ("Finish", "Abandon", "Grid", "Next"):
        r = m.get(name)
        assert r, f"{name} is missing ({label})"
        assert r["left"] >= -0.5, f"{name} starts off-screen at {r['left']:.1f}px ({label})"
        assert r["right"] <= m["W"] + 0.5, f"{name} right edge {r['right']:.1f}px is past the viewport {m['W']}px ({label})"
        assert r["height"] >= 43.5, f"{name} is {r['height']:.1f}px tall, below the 44px touch target ({label})"


async def _set_scale(page, pct: str) -> None:
    await page.evaluate(
        "(p) => { document.documentElement.setAttribute('data-fs', p);"
        " document.documentElement.setAttribute('data-scale', p); }",
        pct,
    )


async def run_checks(base: str, app_name: str) -> None:
    from playwright.async_api import async_playwright

    errs = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            ctx = await browser.new_context(viewport={"width": 390, "height": 844})
            await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done');localStorage.setItem('rev-fs','150');")
            page = await ctx.new_page()
            await route_fonts(page)
            page.on("pageerror", lambda e: errs.append(f"phone: {e}"))

            await page.goto(f"{base}/index.html?labs=1#mock", wait_until="domcontentloaded")
            await page.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")
            await page.wait_for_selector('[data-act="labs-mk-opts"]')

            # Start a short untimed mock so the runner bar and footer are on screen.
            await page.click('[data-act="labs-mk-opts"]')
            await page.wait_for_selector("#ovMkOpt.on [data-act=\"labs-mk-start\"]")
            if await page.locator('[data-act="labs-mk-n"][data-v="custom"]').count():
                await page.click('[data-act="labs-mk-n"][data-v="custom"]')
                await page.fill('[data-act="labs-mk-n-custom"]', "3")
                await page.dispatch_event('[data-act="labs-mk-n-custom"]', "change")
            await page.click('[data-act="labs-mk-time"][data-v="none"]')
            await page.click('#ovMkOpt [data-act="labs-mk-start"]')
            await page.wait_for_selector(".mock-page .mockbar")
            await page.wait_for_timeout(60)

            scale = await page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--scale').trim()")
            assert scale == "1.5", f"150% text did not apply (--scale={scale!r})"

            _check_bar(await page.evaluate(MEASURE, BAR_SELECTORS), "390px at 150% text")

            # 320px at 100% text: the bar must wrap instead of clipping its actions.
            await page.set_viewport_size({"width": 320, "height": 568})
            await _set_scale(page, "100")
            await page.wait_for_timeout(80)
            _check_bar(await page.evaluate(MEASURE, BAR_SELECTORS), "320px at 100% text")

            # Back to 390px / 150%: finish with blanks so the review grid has skipped tiles.
            await page.set_viewport_size({"width": 390, "height": 844})
            await _set_scale(page, "150")
            await page.wait_for_timeout(80)
            await page.click('.mockbar [data-act="labs-mk-submit"]')
            await page.click('.mockbar [data-act="labs-mk-submit"]')
            await page.wait_for_selector(".mk-review-card .grid-nav")
            await page.wait_for_timeout(60)

            grid = await page.evaluate("""() => {
              const nav = document.querySelector('.mk-review-card .grid-nav');
              const nr = nav.getBoundingClientRect();
              const tiles = Array.from(nav.querySelectorAll('button')).map(b => {
                const r = b.getBoundingClientRect();
                return {
                  cls: b.className, left: r.left, right: r.right, top: r.top, bottom: r.bottom,
                  position: getComputedStyle(b).position,
                };
              });
              return {
                box: { left: nr.left, right: nr.right, top: nr.top, bottom: nr.bottom },
                tiles, skipped: tiles.filter(t => t.cls.split(/\\s+/).includes('skipped')).length,
              };
            }""")
            assert grid["skipped"] >= 1, f"No skipped tiles in the results grid: {grid}"
            for t in grid["tiles"]:
                assert t["position"] not in ("absolute", "fixed"), \
                    f"Skipped tile is taken out of the grid (position={t['position']}): {t}"
                assert t["left"] >= grid["box"]["left"] - 0.5 and t["right"] <= grid["box"]["right"] + 0.5 \
                    and t["top"] >= grid["box"]["top"] - 0.5 and t["bottom"] <= grid["box"]["bottom"] + 0.5, \
                    f"Tile {t['cls']!r} sits outside the grid box {grid['box']}: {t}"

            skipped_px = await page.evaluate("""() => {
              const b = document.querySelector('.grid-nav button.skipped');
              return b ? b.getBoundingClientRect().left : null;
            }""")
            assert skipped_px is not None and skipped_px >= 0, f"Skipped tile left is {skipped_px}"

            assert not errs, f"Page errors: {errs}"
            print(f"PASS t_labs_mock_layout ({app_name})")
        finally:
            await browser.close()


async def main(argv) -> None:
    app = resolve_app(argv)
    with copy_app(app) as tmp:
        with http_server(tmp) as (_port, base):
            await run_checks(base, app.name)


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv))
    except SkipTest as sk:
        print(f"SKIP t_labs_mock_layout: {sk}")

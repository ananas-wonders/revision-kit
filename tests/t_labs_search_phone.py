"""E7: Search overlay on phones and the Settings sheet drag (Labs layout).

At 390 px (and on any touch screen) Search shows a 44 px × close button instead of
the desktop esc chip, and no keyboard footer. A hovered result stays quiet while
only the selected one takes the accent fill. The Settings sheet drag captures the
pointer, adds no touch scrolling, and resets on lostpointercapture and on blur.
The reading-scale preview sentence is course-neutral.

usage: python tests/t_labs_search_phone.py <app-folder>
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import SkipTest, copy_app, http_server, resolve_app

from playwright.async_api import async_playwright

VIS = "const vis = el => !!el && el.getClientRects().length > 0;"


async def new_page(browser, base, w, h, touch=False):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=touch)
    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
    page = await ctx.new_page()
    await route_fonts(page)
    page._errs = []
    page.on("pageerror", lambda e: page._errs.append(str(e)))
    await page.goto(f"{base}/index.html?labs=1", wait_until="domcontentloaded")
    await page.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")
    if await page.locator('[data-act="labs-cover-quick5"]:visible').count():
        await page.click('[data-act="labs-cover-quick5"]')
        await page.wait_for_selector('[data-act="labs-quick-close"]', timeout=5000)
        await page.click('[data-act="labs-quick-close"]')
    await page.wait_for_timeout(200)
    return page


async def open_search(page):
    if await page.locator('.bnav [data-act="search"]:visible').count():
        await page.click('.bnav [data-act="search"]')
    else:
        await page.keyboard.press("/")
    await page.wait_for_selector("#ovSearch.on", timeout=3000)


async def type_term(page, need=1):
    """A query from the course with at least `need` result rows."""
    term = await page.evaluate("""() => {
      const s = (window.REVISION.course.sections || [])[0];
      if (!s) return '';
      return (String(s.title || '').match(/[A-Za-z]{4,}/) || [''])[0];
    }""")
    best = None
    for t in (term, "and", "the", "a"):
        if not t:
            continue
        await page.fill("#sIn", t)
        await page.wait_for_timeout(200)
        n = await page.locator('#sRes [data-act="s-go"]').count()
        if n >= need:
            return t
        if n and best is None:
            best = t
    return best


def check_bar(info):
    assert not info["kbd"] and info["x"], f"phone Search shows a × close, not the esc chip: {info}"
    assert info["w"] >= 44 and info["h"] >= 44, f"× close is a 44 px target: {info}"
    assert not info["foot"], f"phone Search hides the keyboard footer: {info}"
    assert "esc" not in info["txt"] and "move" not in info["txt"], f"no desktop key hints in phone Search: {info['txt']!r}"


async def check_phone_search(browser, base):
    page = await new_page(browser, base, 390, 844, touch=True)
    await open_search(page)
    info = await page.evaluate(f"""() => {{
      {VIS}
      const q = document.querySelector('#ovSearch'), sin = q.querySelector('.sin'), x = sin.querySelector('.sin-x');
      const r = x.getBoundingClientRect();
      return {{ kbd: vis(sin.querySelector('.kbd')), x: vis(x), w: r.width, h: r.height,
               foot: vis(q.querySelector('.sfoot')), txt: q.innerText }};
    }}""")
    check_bar(info)

    term = await type_term(page)
    if term:
        res = await page.evaluate(f"""() => {{
          {VIS}
          const rows = [...document.querySelectorAll('#sRes [data-act="s-go"]')];
          const x = document.querySelector('#ovSearch .sin .sin-x').getBoundingClientRect();
          return {{ n: rows.length, minH: rows.length ? Math.min(...rows.map(b => b.getBoundingClientRect().height)) : 0,
                   x: vis(document.querySelector('#ovSearch .sin .sin-x')), foot: vis(document.querySelector('#ovSearch .sfoot')),
                   kbd: vis(document.querySelector('#ovSearch .sin .kbd')) }};
        }}""")
        assert res["n"] >= 1 and res["minH"] >= 44, f"phone result rows stay 44 px tall: {res}"
        check_bar({**info, "x": res["x"], "foot": res["foot"], "kbd": res["kbd"]})

    await page.click("#ovSearch .sin .sin-x")
    await page.wait_for_function("() => !document.querySelector('#ovSearch.on')", timeout=3000)
    assert not page._errs, page._errs
    await page.context.close()


async def check_desktop_search(browser, base):
    page = await new_page(browser, base, 1440, 900)
    await open_search(page)
    desk = await page.evaluate(f"""() => {{
      {VIS}
      const q = document.querySelector('#ovSearch');
      return {{ kbd: vis(q.querySelector('.sin .kbd')), x: vis(q.querySelector('.sin .sin-x')),
               foot: vis(q.querySelector('.sfoot')) }};
    }}""")
    assert desk["kbd"] and desk["foot"] and not desk["x"], f"desktop keeps the esc chip and the keyboard footer: {desk}"

    term = await type_term(page, need=2)
    n = await page.locator('#sRes [data-act="s-go"]').count()
    if not term or n < 2:
        raise SkipTest("no query with two search results")
    res = await page.evaluate("""() => {
      const btns = [...document.querySelectorAll('#sRes [data-act="s-go"]')];
      const bg = el => getComputedStyle(el).backgroundColor;
      const probe = v => { const d = document.createElement('div'); d.style.background = 'var(' + v + ')';
        document.body.appendChild(d); const c = getComputedStyle(d).backgroundColor; d.remove(); return c; };
      const sel = btns.find(b => b.getAttribute('aria-selected') === 'true') || btns[0];
      return { n: btns.length, idx: btns.indexOf(sel), selBg: bg(sel), selBorder: getComputedStyle(sel).borderTopColor,
               s2: probe('--surface2'), soft: probe('--accent-soft'), line: probe('--accent-line') };
    }""")
    assert res["selBg"] == res["soft"] and res["selBorder"] == res["line"], f"the selected result takes the accent fill and line: {res}"
    other = 1 if res["idx"] == 0 else 0
    await page.locator('#sRes [data-act="s-go"]').nth(other).hover()
    await page.wait_for_timeout(400)  # background transitions to the hover fill
    hover = await page.evaluate("(i) => getComputedStyle(document.querySelectorAll('#sRes [data-act=\"s-go\"]')[i]).backgroundColor", other)
    assert hover == res["s2"], f"hover is the quiet --surface2 fill: {hover} vs {res['s2']}"
    assert hover != res["soft"], "hover must not look selected"
    await page.keyboard.press("Escape")
    assert not page._errs, page._errs
    await page.context.close()


async def check_touch_wide(browser, base):
    """A wide touch screen still gets the × (hover can't be relied on)."""
    page = await new_page(browser, base, 900, 800, touch=True)
    await open_search(page)
    info = await page.evaluate(f"""() => {{
      {VIS}
      const q = document.querySelector('#ovSearch');
      return {{ kbd: vis(q.querySelector('.sin .kbd')), x: vis(q.querySelector('.sin .sin-x')), foot: vis(q.querySelector('.sfoot')) }};
    }}""")
    assert info["x"] and not info["kbd"], f"touch screens show the × even above 700 px: {info}"
    await page.context.close()


async def check_settings_drag(browser, base):
    page = await new_page(browser, base, 390, 844, touch=True)
    settings = page.locator('[data-act="settings"]:visible')
    if not await settings.count():
        raise SkipTest("no visible Settings button")
    await settings.first.click()
    await page.wait_for_selector("#ovSet.on #setBody.labs-setp", timeout=3000)
    # a settings button can deep-link into one group; the drag is on the main list
    if await page.get_attribute("#setBody", "data-sub"):
        await page.click('#setBody [data-act="labs-set-back"]')
    await page.wait_for_selector("#setBody .set-rail .set-head", timeout=3000)

    ta = await page.evaluate("""() => {
      const body = document.getElementById('setBody');
      const head = body.querySelector('.sheet-h'), grab = body.querySelector('.sheetgrab');
      return { head: getComputedStyle(head).touchAction, grab: getComputedStyle(grab).touchAction,
               liveHead: !!body.querySelector('.set-rail .set-head') };
    }""")
    assert ta["liveHead"], f"phone Settings shows the rail head as the grab area: {ta}"
    assert ta["head"] == "none" and ta["grab"] == "none", f"the grab area owns the gesture (touch-action:none): {ta}"

    if await page.locator('[data-act="labs-set-go"][data-id="appearance"]').count():
        await page.click('[data-act="labs-set-go"][data-id="appearance"]')
        await page.wait_for_selector("#setBody .fsp-copy", timeout=3000)
        copy = (await page.inner_text("#setBody .fsp-copy")).strip().lower()
        assert "reading scale resizes notes, checks and cards" in copy, f"course-neutral preview copy: {copy!r}"
        assert "marginal cost" not in copy, f"no economics copy left: {copy!r}"
        await page.click('#setBody [data-act="labs-set-back"]')
        await page.wait_for_selector("#setBody .set-rail .set-head", timeout=3000)

    tf = "() => ({ t: document.getElementById('setBody').style.transform, tr: document.getElementById('setBody').style.transition })"

    async def grab_point():
        """The head settles between drags; measure it fresh each time."""
        await page.wait_for_timeout(450)
        box = await page.locator("#setBody .set-rail .set-head h2").bounding_box()
        return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

    cx, cy = await grab_point()
    await page.mouse.move(cx, cy)
    await page.mouse.down()
    await page.mouse.move(cx, cy + 40, steps=4)
    moved = await page.evaluate(tf)
    assert moved["t"] == "translateY(40px)" and moved["tr"] == "none", f"dragging the head moves the sheet: {moved}"
    # losing focus mid-drag must not leave the sheet shifted
    await page.evaluate("() => window.dispatchEvent(new Event('blur'))")
    reset = await page.evaluate(tf)
    assert reset["t"] == "" and reset["tr"] == "", f"blur resets the drag: {reset}"
    await page.mouse.up()

    cx, cy = await grab_point()
    await page.mouse.move(cx, cy)
    await page.mouse.down()
    await page.mouse.move(cx, cy + 30, steps=3)
    assert await page.evaluate("() => document.getElementById('setBody').style.transform") == "translateY(30px)"
    await page.evaluate("() => document.getElementById('setBody').dispatchEvent(new PointerEvent('lostpointercapture'))")
    reset = await page.evaluate(tf)
    assert reset["t"] == "" and reset["tr"] == "", f"lostpointercapture resets the drag: {reset}"
    await page.mouse.up()

    # a long pull dismisses the sheet
    cx, cy = await grab_point()
    await page.mouse.move(cx, cy)
    await page.mouse.down()
    await page.mouse.move(cx, cy + 140, steps=5)
    await page.mouse.up()
    await page.wait_for_function("() => !document.querySelector('#ovSet.on')", timeout=3000)
    assert not page._errs, page._errs
    await page.context.close()


async def run_checks(base):
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            await check_phone_search(browser, base)
            await check_desktop_search(browser, base)
            await check_touch_wide(browser, base)
            await check_settings_drag(browser, base)
        finally:
            await browser.close()


async def main(argv):
    app = resolve_app(argv)
    with copy_app(app) as tmp:
        with http_server(tmp) as (_port, base):
            await run_checks(base)
    print("t_labs_search_phone: ok")


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv))
    except SkipTest as sk:
        print(f"SKIP t_labs_search_phone: {sk}")

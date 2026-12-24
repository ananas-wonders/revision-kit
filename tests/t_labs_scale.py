"""Plan 10 E4 — responsive and text-scale fixes (UI P1-2, P1-6, P1-8, P1-9, P2-2, P3-2).

Course-agnostic. At 390 px with 150% text:
  * #practice, Settings and #formulas have no horizontal overflow;
  * the three Practise doors are all inside the viewport;
  * the Settings sheet is a bottom sheet (its bottom edge is the viewport bottom)
    and the 150% scale button sits inside it;
  * the pressed Formulas tab keeps its 2 px accent underline, and the sticky tab
    row does not overlap the top bar when scrolled;
  * a brand-new first open shows no migration toast.
At 1440 px with 150% text: the spine section list is at least 200 px tall, or the
spine itself scrolls; the exam date does not wrap to a column of single characters.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright

SCALE = "150"


def no_overflow(box, label):
    assert box["sw"] <= box["iw"] + 1, f"{label}: scrollWidth={box['sw']} > innerWidth={box['iw']}"


async def new_page(browser, width, height, scale=SCALE, theme="light"):
    ctx = await browser.new_context(viewport={"width": width, "height": height}, color_scheme=theme)
    await ctx.add_init_script(
        "localStorage.setItem('rev-tour-v1','done');localStorage.setItem('rev-fs','%s');localStorage.setItem('rev-theme','%s')" % (scale, theme)
    )
    return ctx, await ctx.new_page()


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp_app, http_server(tmp_app) as (_port, base_url):
        url = f"{base_url}/index.html"

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                # courses without sections/chapters never use the new layout
                ctx, pg = await new_page(browser, 390, 844)
                await pg.goto(url, wait_until="domcontentloaded")
                await pg.wait_for_timeout(250)
                units = await pg.evaluate(
                    """() => {
                        const c = (window.REVISION && REVISION.course) || {};
                        return ((c.sections || []).length) + ((c.chapters || []).length);
                    }"""
                )
                await ctx.close()
                if not units:
                    print(f"SKIP t_labs_scale ({app.name}: no sections or chapters)")
                    return

                # ---------- first open: no migration toast ----------
                ctx, pg = await new_page(browser, 390, 844)
                await route_fonts(pg)
                pg.on("pageerror", lambda e: errs.append(str(e)))
                await pg.goto(url, wait_until="domcontentloaded")
                await pg.wait_for_selector("body.labs-on", timeout=5000)
                await pg.wait_for_timeout(400)
                assert not await pg.evaluate(
                    "() => { const t = document.getElementById('toast'); return !!(t && t.classList.contains('on')); }"
                ), "Brand-new first open must not show the new-layout toast"
                await ctx.close()

                # ---------- 390 px / 150% ----------
                ctx, pg = await new_page(browser, 390, 844)
                await route_fonts(pg)
                pg.on("pageerror", lambda e: errs.append(str(e)))
                await pg.goto(url, wait_until="domcontentloaded")
                await pg.wait_for_selector("body.labs-on", timeout=5000)

                # Practise: no overflow, every door inside the viewport
                await pg.evaluate("location.hash = '#practice'")
                await pg.wait_for_selector("body.labs-practice .doors", timeout=5000)
                await pg.wait_for_timeout(350)
                no_overflow(
                    await pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: innerWidth})"),
                    "#practice at 390/150",
                )
                doors = await pg.evaluate(
                    """() => {
                        const box = document.querySelector('.doors').getBoundingClientRect();
                        return [...document.querySelectorAll('.doors .door')].map(d => {
                            const r = d.getBoundingClientRect();
                            return {label: d.querySelector('.dt').textContent.trim(),
                                    left: Math.round(r.left), right: Math.round(r.right),
                                    inside: r.left >= box.left - 1 && r.right <= box.right + 1};
                        });
                    }"""
                )
                assert len(doors) == 3, f"Expected 3 Practise doors, got {len(doors)}"
                for d in doors:
                    assert d["inside"] and d["right"] <= 390, f"Door '{d['label']}' clipped at 390/150: {d}"

                # Settings: bottom sheet touching the viewport bottom, scale buttons inside
                await pg.click("[data-act='settings']:not([data-sub]):visible")
                await pg.wait_for_selector("#ovSet.on", timeout=3000)
                await pg.wait_for_timeout(350)
                sheet = await pg.evaluate(
                    """() => {
                        const p = document.querySelector('#ovSet .sheetp');
                        const r = p.getBoundingClientRect();
                        const over = [...p.querySelectorAll('*')].filter(el => {
                            const b = el.getBoundingClientRect();
                            return b.width > 0 && b.right > innerWidth + 1;
                        }).map(el => el.className || el.tagName);
                        return {top: Math.round(r.top), bottom: Math.round(r.bottom),
                                vh: innerHeight, over: over.slice(0, 6),
                                sw: document.documentElement.scrollWidth, iw: innerWidth};
                    }"""
                )
                no_overflow(sheet, "Settings at 390/150")
                assert not sheet["over"], f"Settings content clipped at 390/150: {sheet['over']}"
                assert abs(sheet["bottom"] - sheet["vh"]) <= 1, (
                    f"Settings sheet is not a bottom sheet: bottom={sheet['bottom']} viewport={sheet['vh']}"
                )
                # Colour, Theme and Text size live directly at the top of the single-pane sheet
                top_controls = await pg.evaluate(
                    """() => ({
                        accent: document.querySelectorAll('#ovSet [data-act="set-accent"]').length,
                        theme: document.querySelectorAll('#ovSet [data-act="set-theme"]').length,
                        sizes: document.querySelectorAll('#ovSet [data-act="set-fs"]').length,
                        appearanceRow: [...document.querySelectorAll('#ovSet .setitem')].some(b => b.dataset.id === 'appearance')
                    })"""
                )
                assert top_controls["accent"] == 7 and top_controls["theme"] >= 2 and top_controls["sizes"] == 5, (
                    f"Colour/theme/size controls missing from top of Settings: {top_controls}"
                )
                assert not top_controls["appearanceRow"], "Appearance row should be gone; colour/theme/size sit at the top"
                await pg.locator('#ovSet [data-act="set-fs"][data-v="150"]').scroll_into_view_if_needed()
                await pg.wait_for_timeout(150)
                scale_btn = await pg.evaluate(
                    """() => {
                        const b = document.querySelector('#ovSet [data-act="set-fs"][data-v="150"]');
                        if (!b) return null;
                        const r = b.getBoundingClientRect();
                        const p = document.querySelector('#ovSet .sheetp').getBoundingClientRect();
                        return {right: Math.round(r.right), bottom: Math.round(r.bottom),
                                inside: r.left >= p.left - 1 && r.right <= p.right + 1 && r.bottom <= p.bottom + 1 && r.bottom <= innerHeight + 1};
                    }"""
                )
                assert scale_btn, "150% scale button not found in Settings"
                assert scale_btn["inside"] and scale_btn["right"] <= 390, (
                    f"150% scale button clipped at 390/150: {scale_btn}"
                )
                await pg.keyboard.press("Escape")
                await pg.wait_for_timeout(250)

                # Formulas: pressed tab keeps the accent underline; sticky row sits under the top bar
                await pg.evaluate("location.hash = '#formulas'")
                await pg.wait_for_timeout(500)
                if await pg.locator(".cram-tabs").count():
                    tab = await pg.evaluate(
                        """() => {
                            const b = document.querySelector('.cram-tabs button[aria-pressed="true"]');
                            if (!b) return null;
                            const a = getComputedStyle(b, '::after');
                            return {display: a.display, h: parseFloat(a.height), w: parseFloat(a.width)};
                        }"""
                    )
                    assert tab and tab["display"] != "none" and tab["h"] >= 2 and tab["w"] > 0, (
                        f"Pressed Formulas tab lost its underline: {tab}"
                    )
                    no_overflow(
                        await pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: innerWidth})"),
                        "#formulas at 390/150",
                    )
                    await pg.evaluate("window.scrollTo(0, 600)")
                    await pg.wait_for_timeout(400)
                    sticky = await pg.evaluate(
                        """() => {
                            const top = document.querySelector('.top');
                            const tw = document.querySelector('.cram-tabwrap');
                            if (!top || !tw) return null;
                            return {topBottom: Math.round(top.getBoundingClientRect().bottom),
                                    tabTop: Math.round(tw.getBoundingClientRect().top)};
                        }"""
                    )
                    if sticky:
                        assert sticky["tabTop"] >= sticky["topBottom"] - 1, (
                            f"Sticky Formulas tabs overlap the top bar: {sticky}"
                        )
                    await pg.evaluate("window.scrollTo(0, 0)")
                await ctx.close()

                # ---------- 1440 px / 150% ----------
                ctx, pg = await new_page(browser, 1440, 900)
                await route_fonts(pg)
                pg.on("pageerror", lambda e: errs.append(str(e)))
                await pg.goto(url, wait_until="domcontentloaded")
                await pg.wait_for_selector("body.labs-on", timeout=5000)
                await pg.evaluate("location.hash = '#home'")
                await pg.wait_for_timeout(450)
                if await pg.locator(".spine-body").count():
                    spine = await pg.evaluate(
                        """() => {
                            const sp = document.querySelector('.spine');
                            const b = document.querySelector('.spine-body');
                            const grow = document.querySelector('.sf-exam .grow');
                            const lh = grow ? parseFloat(getComputedStyle(grow).lineHeight) : 0;
                            return {listH: Math.round(b.getBoundingClientRect().height),
                                    spineScrolls: sp.scrollHeight > sp.clientHeight + 1,
                                    examLines: grow && lh ? Math.round(grow.getBoundingClientRect().height / lh) : 1,
                                    sw: document.documentElement.scrollWidth, iw: innerWidth};
                        }"""
                    )
                    assert spine["listH"] >= 200 or spine["spineScrolls"], (
                        f"Spine section list collapsed at 1440/150: {spine}"
                    )
                    assert spine["examLines"] <= 2, f"Spine exam date stacked one character per line: {spine}"
                    no_overflow(spine, "#home at 1440/150")
                await ctx.close()

                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_labs_scale ({app.name})")
            finally:
                await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

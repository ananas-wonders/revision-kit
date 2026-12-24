"""Tests for plan 10 E1 — Past Papers, Methods and Essay subviews.

Course-agnostic: reads ids and labels from REVISION.course, skips cleanly when
the course has no papers/frameworks/essay. A temp copy renames
`frameworks.label` to "Methods" so the back control's label check is meaningful.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright

WIDTHS = (390, 1440)


def force_methods_label(app: Path) -> None:
    f = app / "course" / "course.js"
    raw = f.read_text(encoding="utf-8")
    f.write_text(
        raw
        + '\n;(function(){if(window.COURSE&&window.COURSE.frameworks){window.COURSE.frameworks.label="Methods";}})();\n',
        encoding="utf-8",
    )


async def state(pg, back_act: str, label_prefix: str) -> dict:
    return await pg.evaluate(
        """([backAct, labelPrefix]) => {
          const q = s => document.querySelectorAll(s);
          const back = document.querySelector('[data-act="' + backAct + '"]');
          const h1 = document.querySelector('h1');
          const h1s = q('h1');
          const first = document.querySelector('.subview-head');
          const r = el => el ? el.getBoundingClientRect() : null;
          const prose = document.querySelector('.fw-card .prose');
          const para = prose ? prose.querySelector('p') : null;
          const cs = prose ? getComputedStyle(prose) : null;
          const ps = para ? getComputedStyle(para) : null;
          return {
            overflow: document.documentElement.scrollWidth - window.innerWidth,
            h1: h1s.length,
            backH: back ? Math.round(r(back).height) : null,
            backText: back ? back.textContent.trim() : null,
            backLeft: back ? Math.round(r(back).left) : null,
            headLeft: first ? Math.round(r(first).left) : null,
            h1BelowBack: back && h1 ? r(back).bottom <= r(h1).top + 1 : null,
            h1Text: h1 ? h1.textContent.trim() : null,
            paperRows: q('.pp-list .pp-row').length,
            paperH2: q('.pp-list .pp-row h2').length,
            fwRows: q('.fw-list .fw-row').length,
            fwH2: q('.fw-list .fw-row h2').length,
            prose: !!prose,
            proseFont: cs ? cs.fontFamily : '',
            proseParaLine: ps ? parseFloat(ps.lineHeight) / parseFloat(ps.fontSize) : null,
            labelHit: back ? back.textContent.includes(labelPrefix) : false,
          };
        }""",
        [back_act, label_prefix],
    )


async def run(app: Path) -> None:
    errs = []
    with copy_app(app) as tmp, http_server(tmp) as (_port, base):
        force_methods_label(tmp)
        url = f"{base}/index.html?labs=1"

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                ctx0 = await browser.new_context(viewport={"width": 390, "height": 844})
                await ctx0.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                pg0 = await ctx0.new_page()
                await route_fonts(pg0)
                pg0.on("pageerror", lambda e: errs.append(str(e)))
                await pg0.goto(url, wait_until="domcontentloaded")
                await pg0.wait_for_timeout(400)
                has = await pg0.evaluate(
                    """() => {
                      const c = REVISION.course || {};
                      const qs = Array.isArray(c.questions) ? c.questions : [];
                      const papersRaw = Array.isArray(c.papers) ? c.papers : (c.papers && Array.isArray(c.papers.items) ? c.papers.items : []);
                      const papers = papersRaw.filter(x => x && x.id && Array.isArray(x.qs) && x.qs.some(id => qs.some(q => q.id === id)));
                      const fwRaw = Array.isArray(c.frameworks) ? c.frameworks : (c.frameworks && Array.isArray(c.frameworks.items) ? c.frameworks.items : []);
                      const fw = fwRaw.filter(x => x && x.id);
                      return {
                        paper: papers[0] ? papers[0].id : null,
                        paperN: papers.length,
                        paperLabel: (c.papers && !Array.isArray(c.papers) && c.papers.label) || 'Past papers',
                        fw: fw[0] ? fw[0].id : null,
                        fwN: fw.length,
                        essay: !!c.essay,
                      };
                    }"""
                )
                await ctx0.close()

                if not has["paper"] and not has["fw"] and not has["essay"]:
                    print(f"SKIP t_labs_subviews ({app.name}: no papers, frameworks or essay)")
                    return

                async def check_route(pg, route, back_act, want_label):
                    await pg.goto(url + route, wait_until="domcontentloaded")
                    await pg.wait_for_timeout(350)
                    s = await state(pg, back_act, want_label)
                    at = f"{app.name} {route} {pg.viewport_size['width']}px"
                    assert s["overflow"] <= 1, f"{at}: horizontal overflow {s['overflow']}px"
                    assert s["h1"] == 1, f"{at}: expected exactly one h1, got {s['h1']}"
                    assert s["backH"] is not None, f"{at}: back control missing ({back_act})"
                    assert s["backH"] < 48, f"{at}: back control {s['backH']}px tall (want < 48)"
                    assert s["backLeft"] >= 8, f"{at}: back control flush to the edge (left {s['backLeft']})"
                    assert s["headLeft"] >= 8, f"{at}: header flush to the edge (left {s['headLeft']})"
                    assert s["h1BelowBack"], f"{at}: h1 is not below the back control"
                    if want_label:
                        assert s["labelHit"], f"{at}: back control {s['backText']!r} misses {want_label!r}"
                    return s

                for w in WIDTHS:
                    ctx = await browser.new_context(viewport={"width": w, "height": 900 if w > 1000 else 844})
                    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    pg = await ctx.new_page()
                    await route_fonts(pg)
                    pg.on("pageerror", lambda e: errs.append(f"{w}px: {e}"))

                    if has["paper"]:
                        s = await check_route(pg, "#papers", "labs-exam-back", None)
                        assert s["paperRows"] == has["paperN"], f"{w}px papers: {s['paperRows']} rows for {has['paperN']} papers"
                        assert s["paperH2"] == has["paperN"], f"{w}px papers: rows not h2 ({s['paperH2']}/{has['paperN']})"
                        await check_route(pg, f"#papers/{has['paper']}", "labs-pp-back", has["paperLabel"])

                    if has["fw"]:
                        s = await check_route(pg, "#frameworks", "labs-exam-back", None)
                        assert s["fwRows"] == has["fwN"], f"{w}px methods: {s['fwRows']} rows for {has['fwN']} methods"
                        assert s["fwH2"] == has["fwN"], f"{w}px methods: rows not h2 ({s['fwH2']}/{has['fwN']})"
                        s = await check_route(pg, f"#frameworks/{has['fw']}", "labs-fw-back", "Methods")
                        assert s["prose"], f"{w}px method page: body is not .prose"
                        assert "literata" in s["proseFont"].lower(), f"{w}px method page: prose font is {s['proseFont']!r}"
                        assert s["proseParaLine"] and s["proseParaLine"] >= 1.55, \
                            f"{w}px method page: prose line-height ratio {s['proseParaLine']}"

                    if has["essay"]:
                        await check_route(pg, "#essay", "labs-exam-back", None)
                        parts = await pg.evaluate("() => document.querySelectorAll('.es-parts [data-act=\"labs-es-mode\"]').length")
                        assert parts > 0, f"{w}px essay: no parts row"

                    # #exam is an alias for the Exam hub
                    await pg.goto(url + "#exam", wait_until="domcontentloaded")
                    await pg.wait_for_timeout(350)
                    hub = await pg.evaluate(
                        """() => {
                          const h = document.querySelector('.exam-head h1');
                          return {
                            h1: h ? h.textContent.trim() : null,
                            door: !!document.querySelector('[data-act="labs-mk-start"]'),
                            toast: document.querySelector('.toast.on') ? document.querySelector('.toast.on').textContent : '',
                          };
                        }"""
                    )
                    assert hub["h1"] and hub["h1"].startswith("Practise"), f"{w}px #exam did not open the Exam hub: {hub}"
                    assert hub["door"], f"{w}px #exam hub has no mock door"
                    assert "not recognised" not in hub["toast"], f"{w}px #exam shows {hub['toast']!r}"

                    await ctx.close()

                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_labs_subviews ({app.name})")
            finally:
                await browser.close()


def main(argv) -> None:
    app = resolve_app(argv)
    asyncio.run(run(app))


if __name__ == "__main__":
    main(sys.argv)

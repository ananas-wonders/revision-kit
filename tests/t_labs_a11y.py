"""Tests for plan 10 E5 — accessibility (focus, dialogs, contrast, targets, h1, reduced motion).

Course-agnostic: reads the course from REVISION.course and skips a screen when the
course has no data for it. Verifies:
  1. Every .input shows the DESIGN.md 2 px focus-visible outline (P1-3).
  2. An open Settings / Search dialog traps Tab and Escape returns focus to the opener;
     the dialog is aria-modal and #sIn has an accessible name (P1-4).
  3. Every P1-5 text role reaches 4.5:1, measured, in both themes — including the
     course-accent guard on --accent-soft (P1-5).
  4. Home has exactly one h1 (P1-10).
  5. The reduced-motion block parses (no dropped rules) and still keeps the Keep cross-fade (P1-10).
  6. Phone touch targets from P2-3 are at least 44 px tall (P2-3).
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright

MIN = 4.5

# Effective foreground (element colour x ancestor opacity, blended onto the nearest opaque
# background) and its contrast ratio. Handles rgb() and Chromium's color(srgb ...) form.
CONTRAST_JS = r"""
([sel, pseudo]) => {
  const parse = (c) => {
    if (!c) return null;
    c = String(c).trim();
    let m = /^rgba?\(([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s\/]+([\d.]+%?))?\)$/.exec(c);
    if (m) return { rgb: [+m[1], +m[2], +m[3]], a: m[4] === undefined ? 1 : (String(m[4]).endsWith('%') ? parseFloat(m[4]) / 100 : +m[4]) };
    m = /^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\)$/.exec(c);
    if (m) return { rgb: [+m[1] * 255, +m[2] * 255, +m[3] * 255], a: m[4] === undefined ? 1 : +m[4] };
    return null;
  };
  const L = (rgb) => {
    const c = rgb.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  };
  const el = document.querySelector(sel);
  if (!el) return null;
  let op = 1, n = el;
  while (n && n.nodeType === 1) { const o = parseFloat(getComputedStyle(n).opacity); if (!isNaN(o)) op *= o; n = n.parentElement; }
  let bg = null, bgel = el;
  while (bgel) { const b = parse(getComputedStyle(bgel).backgroundColor); if (b && b.a > 0.999) { bg = b.rgb; break; } bgel = bgel.parentElement; }
  if (!bg) bg = [255, 255, 255];
  const f = parse(getComputedStyle(el, pseudo || null).color);
  if (!f) return null;
  const fg = f.rgb.map((v, i) => v * f.a * op + bg[i] * (1 - f.a * op));
  const lf = L(fg), lb = L(bg);
  return { ratio: +((Math.max(lf, lb) + 0.05) / (Math.min(lf, lb) + 0.05)).toFixed(2),
           fg: `rgb(${fg.map(v => Math.round(v)).join(',')})`, bg: `rgb(${bg.join(',')})` };
}
"""

MEASURED = []


async def contrast(pg, sel, label, pseudo=None, minimum=MIN):
    r = await pg.evaluate(CONTRAST_JS, [sel, pseudo])
    if r is None:
        return None
    MEASURED.append((label, sel, r["ratio"]))
    assert r["ratio"] >= minimum, f"{label}: {sel} is {r['ratio']}:1 (needs {minimum}), fg {r['fg']} on {r['bg']}"
    return r["ratio"]


async def go(pg, route, wait=650):
    await pg.evaluate("r => { location.hash = r }", route)
    await pg.wait_for_timeout(wait)


async def leave_cover(pg, base_url):
    """The cover only lifts once the user has started; #sections does that deterministically."""
    await pg.goto(f"{base_url}/index.html?labs=1", wait_until="domcontentloaded")
    await pg.wait_for_timeout(700)
    await go(pg, "#sections", 800)


def visible_click_js(act):
    return (
        "() => { const b = Array.from(document.querySelectorAll('[data-act=\"%s\"]'))"
        ".find(x => x.getBoundingClientRect().height > 0); if (!b) return false;"
        " b.focus(); b.click(); return true; }" % act
    )


async def focus_trap(pg, panel_sel, opener_act, tabs, label):
    clicked = await pg.evaluate(visible_click_js(opener_act))
    assert clicked, f"{label}: no visible [data-act={opener_act}] trigger"
    await pg.wait_for_selector(panel_sel, timeout=3000)
    await pg.wait_for_timeout(450)
    modal = await pg.evaluate(
        "s => { const p = document.querySelector(s); const d = p && (p.matches('[role=dialog]') ? p : p.querySelector('[role=dialog]')); return d ? d.getAttribute('aria-modal') : null; }",
        panel_sel,
    )
    assert modal == "true", f"{label}: dialog is not aria-modal (got {modal!r})"
    for _ in range(tabs):
        await pg.keyboard.press("Tab")
        inside = await pg.evaluate("s => !!document.activeElement.closest(s)", panel_sel)
        assert inside, f"{label}: Tab escaped the dialog to {await pg.evaluate('document.activeElement.tagName')}"
    for _ in range(tabs):
        await pg.keyboard.press("Shift+Tab")
        inside = await pg.evaluate("s => !!document.activeElement.closest(s)", panel_sel)
        assert inside, f"{label}: Shift+Tab escaped the dialog"
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(450)
    back = await pg.evaluate("a => { const el = document.activeElement; return !!(el && el.closest && el.closest('[data-act=\"' + a + '\"]')); }", opener_act)
    assert back, f"{label}: Escape did not return focus to the opener ([data-act={opener_act}])"


async def touch_targets(pg, route, sels, label):
    await go(pg, route, 900)
    res = await pg.evaluate(
        """(sels) => sels.map(s => {
            const els = Array.from(document.querySelectorAll(s)).filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden');
            return { s, n: els.length, small: els.map(e => +e.getBoundingClientRect().height.toFixed(1)).filter(h => h < 43.5) };
        })""",
        sels,
    )
    for r in res:
        assert not r["small"], f"{label}: {r['s']} under 44 px at 390 ({r['small']} of {r['n']})"


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp, http_server(tmp) as (_port, base):
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                async def new_page(w, h, dark=False, reduce=False, init=None):
                    ctx = await browser.new_context(
                        viewport={"width": w, "height": h},
                        reduced_motion="reduce" if reduce else "no-preference",
                    )
                    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    if dark:
                        await ctx.add_init_script("localStorage.setItem('rev-theme','dark')")
                    if init:
                        await ctx.add_init_script(init)
                    pg = await ctx.new_page()
                    await route_fonts(pg)
                    pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
                    return ctx, pg

                # ---- course metadata (course-agnostic) ----
                c0, pg0 = await new_page(1440, 900)
                await leave_cover(pg0, base)
                meta = await pg0.evaluate(
                    """() => {
                        const c = REVISION.course || {};
                        const secs = c.sections || [];
                        const notes = c.notes || {};
                        const num = (c.questions || []).find(q => q.type === 'num');
                        const xtSec = secs.find(s => /class=.?xt/.test(notes[s.ch] || ''));
                        const exs = c.exhibits || {};
                        const xtKey = Object.keys(exs).find(k => /class=.?xt/.test(String((exs[k] || {}).html || '')));
                        const xtQ = xtKey ? (c.questions || []).find(q => Array.isArray(q.ex) ? q.ex.indexOf(xtKey) >= 0 : q.ex === xtKey) : null;
                        const callSec = secs.find(s => /class="callout"/.test(notes[s.ch] || ''));
                        return {
                            
                            first: secs[0] ? { id: secs[0].id, ch: secs[0].ch } : null,
                            numId: num ? num.id : null,
                            terms: (secs[0] && (secs[0].title || '').split(/\\s+/).slice(0, 2).join(' ')) || '',
                            xt: xtSec ? { route: '#notes/' + xtSec.ch + '/' + xtSec.id } : (xtQ ? { route: '#q/' + xtQ.id } : null),
                            call: callSec ? { id: callSec.id, ch: callSec.ch } : null,
                        };
                    }"""
                )
                await c0.close()
                if not meta["first"]:
                    print("SKIP t_labs_a11y (course has no sections)")
                    return

                # =====================================================================
                # 1. Home h1, focus outlines, focus restore, h1, contrast (light)
                # =====================================================================
                c1, pg = await new_page(1440, 900)
                await pg.goto(f"{base}/index.html?labs=1", wait_until="domcontentloaded")
                await pg.wait_for_timeout(800)
                await contrast(pg, ".cover-cta .cc-m", "cover cta sub-line")
                await leave_cover(pg, base)
                if meta["numId"]:
                    await go(pg, f"#q/{meta['numId']}", 1100)
                    got = await pg.evaluate(
                        """() => Array.from(document.querySelectorAll('.input')).filter(e => e.getClientRects().length).map(el => {
                            el.focus();
                            const cs = getComputedStyle(el);
                            return { fv: el.matches(':focus-visible'), style: cs.outlineStyle, width: parseFloat(cs.outlineWidth) };
                        })"""
                    )
                    assert got, "no .input rendered on the numeric question"
                    for g in got:
                        assert g["fv"] and g["style"] != "none" and g["width"] >= 2, f".input focus outline missing: {g}"
                # Home: exactly one h1
                await go(pg, "#home", 800)
                h1 = await pg.evaluate("document.querySelectorAll('#view h1').length")
                assert h1 == 1, f"Home has {h1} h1 elements, expected 1"
                # Spine exam chip (P1-5)
                await contrast(pg, ".sf-exam .grow", "spine exam date")
                # Practice doors
                await go(pg, "#practice", 900)
                await contrast(pg, ".door[aria-pressed='true'] .dt", "pressed door title")
                # Sections map legend summary
                await go(pg, "#sections", 800)
                await contrast(pg, ".legend summary", "legend summary")
                # Section page: exhibit table head, current spine row, callout label
                await go(pg, f"#notes/{meta['first']['ch']}/{meta['first']['id']}", 1000)
                await contrast(pg, ".spine-list .srow[aria-current='page'] .snum", "spine current row number")
                await contrast(pg, ".p3lab b", "section progress label")
                if meta["xt"]:
                    await go(pg, meta["xt"]["route"], 1000)
                    await contrast(pg, ".xt th", "exhibit table head")
                if meta["call"]:
                    await go(pg, f"#notes/{meta['call']['ch']}/{meta['call']['id']}", 1000)
                    await contrast(pg, ".callout .lbl", "callout label")
                # Search: placeholder + note pill + selected result subtitle
                await go(pg, "#home", 700)
                assert await pg.evaluate(visible_click_js("search")), "no visible search trigger"
                await pg.wait_for_selector("#ovSearch.on", timeout=3000)
                await pg.wait_for_timeout(450)
                await contrast(pg, "#sIn", "search placeholder (light)", pseudo="::placeholder")
                label = await pg.evaluate("document.querySelector('#sIn').getAttribute('aria-label')")
                assert label and label.strip(), "#sIn has no accessible name"
                if meta["terms"]:
                    await pg.fill("#sIn", meta["terms"])
                    await pg.wait_for_timeout(500)
                    await contrast(pg, ".sres .pill.acc", "search note pill")
                    await contrast(pg, ".sres .s", "search result subtitle")
                await pg.keyboard.press("Escape")
                await pg.wait_for_timeout(400)
                # Settings: current subtitle
                assert await pg.evaluate(visible_click_js("settings")), "no visible settings trigger"
                await pg.wait_for_selector("#ovSet.on", timeout=3000)
                await pg.wait_for_timeout(450)
                await contrast(pg, ".setitem[aria-current='true'] .setitem-s", "settings current subtitle")
                await pg.keyboard.press("Escape")
                await pg.wait_for_timeout(400)
                await c1.close()

                # =====================================================================
                # 2. Focus trap + restore in Settings and Search
                # =====================================================================
                c2, pg = await new_page(1440, 900)
                await leave_cover(pg, base)
                await focus_trap(pg, "#ovSet", "settings", 14, "Settings")
                assert not await pg.evaluate("!!document.querySelector('#ovSet.on')")
                await focus_trap(pg, "#ovSearch", "search", 8, "Search")
                assert not await pg.evaluate("!!document.querySelector('#ovSearch.on')")
                await c2.close()

                # =====================================================================
                # 3. Reduced motion: the block applies (not dropped) and keeps the cross-fade
                # =====================================================================
                c3, pg = await new_page(1440, 900, reduce=True)
                await leave_cover(pg, base)
                await go(pg, f"#notes/{meta['first']['ch']}/{meta['first']['id']}", 1000)
                rm = await pg.evaluate(
                    """() => {
                        const media = [];
                        for (const s of Array.from(document.styleSheets)) {
                            let rules; try { rules = Array.from(s.cssRules); } catch (e) { continue; }
                            for (const r of rules) {
                                if (r.media && /prefers-reduced-motion/.test(r.conditionText || r.media.mediaText) && r.cssRules) {
                                    media.push(...Array.from(r.cssRules).map(x => x.selectorText));
                                }
                            }
                        }
                        const va = document.querySelector('.view-anim, .qcard, .card');
                        const kf = document.querySelector('.kface');
                        return {
                            anim: va ? getComputedStyle(va).animationName : null,
                            kfaceTransition: kf ? getComputedStyle(kf).transitionProperty + ' ' + getComputedStyle(kf).transitionDuration : null,
                            kfaceRule: media.some(s => s && s.indexOf('.kface') >= 0),
                            fixedSelector: media.some(s => s && s.indexOf('body.labs-on ::before') >= 0),
                            mediaRules: media.length,
                        };
                    }"""
                )
                assert rm["mediaRules"] >= 2, f"reduced-motion rules are missing from the parsed sheet ({rm})"
                assert rm["fixedSelector"], "the fixed `body.labs-on *::before` selector is not in the parsed sheet"
                assert rm["kfaceRule"], "the reduced-motion Keep cross-fade rule is not in the parsed sheet"
                if rm["kfaceTransition"]:
                    assert "opacity" in rm["kfaceTransition"], f"Keep cross-fade lost under reduced motion ({rm['kfaceTransition']})"
                    assert "0s" not in rm["kfaceTransition"].split()[-1], f"Keep cross-fade duration is zero ({rm['kfaceTransition']})"
                await c3.close()

                # =====================================================================
                # 4. Dark theme contrast (P1-5)
                # =====================================================================
                c4, pg = await new_page(1440, 900, dark=True)
                await leave_cover(pg, base)
                await go(pg, "#home", 700)
                await contrast(pg, ".cover-cta .cc-m", "cover cta sub-line (dark)")
                await contrast(pg, ".sf-exam .grow", "spine exam date (dark)")
                await go(pg, "#practice", 900)
                await contrast(pg, ".door[aria-pressed='true'] .dt", "pressed door title (dark)")
                await go(pg, f"#notes/{meta['first']['ch']}/{meta['first']['id']}", 1000)
                await contrast(pg, ".spine-list .srow[aria-current='page'] .snum", "spine current row number (dark)")
                await go(pg, "#home", 700)
                assert await pg.evaluate(visible_click_js("search")), "no visible search trigger"
                await pg.wait_for_selector("#ovSearch.on", timeout=3000)
                await pg.wait_for_timeout(450)
                await contrast(pg, "#sIn", "search placeholder (dark)", pseudo="::placeholder")
                if meta["terms"]:
                    await pg.fill("#sIn", meta["terms"])
                    await pg.wait_for_timeout(500)
                    await contrast(pg, ".sres .pill.acc", "search note pill (dark)")
                    await contrast(pg, ".sres .s", "search result subtitle (dark)")
                await pg.keyboard.press("Escape")
                await pg.wait_for_timeout(400)
                assert await pg.evaluate(visible_click_js("settings")), "no visible settings trigger"
                await pg.wait_for_selector("#ovSet.on", timeout=3000)
                await pg.wait_for_timeout(450)
                await contrast(pg, ".setitem[aria-current='true'] .setitem-s", "settings current subtitle (dark)")
                await pg.keyboard.press("Escape")
                await pg.wait_for_timeout(300)
                if meta["numId"]:
                    await go(pg, f"#q/{meta['numId']}", 1100)
                    await contrast(pg, ".numrow .input", "numeric input placeholder (dark)", pseudo="::placeholder")
                if meta["xt"]:
                    await go(pg, meta["xt"]["route"], 1000)
                    await contrast(pg, ".xt th", "exhibit table head (dark)")
                await c4.close()

                # =====================================================================
                # 5. Course-accent guard: a light accent still clears 4.5:1 on --accent-soft
                # =====================================================================
                c5, pg = await new_page(1440, 900)
                await leave_cover(pg, base)
                await go(pg, "#practice", 900)
                guarded = await pg.evaluate(
                    """() => {
                        document.documentElement.style.setProperty('--course-acc', '#7FB069');
                        if (!REVISION._core.guardAccent) return { missing: true };
                        REVISION._core.guardAccent();
                        return { text: getComputedStyle(document.documentElement).getPropertyValue('--accent-text').trim() };
                    }"""
                )
                assert not guarded.get("missing"), "guardAccent is not exposed on the engine core"
                assert guarded["text"], "guardAccent did not set --accent-text for a light accent"
                await contrast(pg, ".door[aria-pressed='true'] .dt", "guarded accent on a light course accent")
                await c5.close()

                # =====================================================================
                # 6. Phone touch targets (P2-3) and no overflow on the same screens
                # =====================================================================
                c6, pg = await new_page(390, 844)
                await leave_cover(pg, base)
                await go(pg, "#home", 800)
                await touch_targets(pg, "#home", ["button.brand", ".btn.sm", ".chip"], "home")
                await touch_targets(pg, "#sections", [".legend summary"], "sections")
                await touch_targets(pg, f"#notes/{meta['first']['ch']}/{meta['first']['id']}", [".p3", ".btn.sm", ".chip"], "section")
                await touch_targets(pg, "#formulas", [".btn.sm", ".chip", ".cram-ref"], "formulas")
                await touch_targets(pg, "#practice", [".fbtn", ".btn.sm", ".chip"], "practise")
                await go(pg, "#home", 700)
                assert await pg.evaluate(visible_click_js("settings")), "no visible settings trigger"
                await pg.wait_for_selector("#ovSet.on", timeout=3000)
                await pg.wait_for_timeout(500)
                res = await pg.evaluate(
                    """() => { const p = document.querySelector('#ovSet [role=dialog]'); const segs = Array.from(p.querySelectorAll('.seg button')).filter(e => e.getClientRects().length); return segs.map(e => +e.getBoundingClientRect().height.toFixed(1)).filter(h => h < 43.5); }"""
                )
                assert not res, f"Settings segmented buttons under 44 px at 390: {res}"
                await pg.keyboard.press("Escape")
                await pg.wait_for_timeout(300)
                # No horizontal overflow on the screens E5 touches
                for route in ("#home", "#sections", "#formulas", "#practice"):
                    await go(pg, route, 800)
                    ov = await pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                    assert ov <= 1, f"{route}: horizontal overflow {ov}px at 390"
                await c6.close()

                assert not errs, "page errors: " + " | ".join(errs[:5])
                print(f"t_labs_a11y: {len(MEASURED)} contrast checks, all >= {MIN}:1")
                for label, sel, r in MEASURED:
                    print(f"  {r:5.2f}:1  {label}")
            finally:
                await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

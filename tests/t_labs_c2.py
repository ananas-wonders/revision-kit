"""Tests for plan 09 C2 — Labs Section page (desktop spine, drawer, J/K, live resize)."""
import asyncio
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402


async def run_checks(base: str) -> None:
    from playwright.async_api import async_playwright

    page_errors = []

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            # --- 1. Desktop 1280x800: Spine, 18px/68ch prose, J/K keyboard, input guards ---
            ctx = await browser.new_context(viewport={"width": 1280, "height": 800})
            await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            page = await ctx.new_page()
            await route_fonts(page)
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            await page.goto(f"{base}/index.html?labs=1#notes", wait_until="domcontentloaded")
            await page.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")

            setup = await page.evaluate("""() => {
              const c = window.REVISION.course;
              const secs = Array.isArray(c.sections) ? c.sections : [];
              const qm = Object.create(null);
              (c.questions || []).forEach(q => { qm[q.id] = q; });
              const checkSec = secs.find(s => Array.isArray(s.checks) && s.checks.some(id => qm[id] && (qm[id].type === 'mcq' || qm[id].type === 'tf')))
                || secs.find(s => Array.isArray(s.checks) && s.checks.length > 0);
              if (!checkSec) return null;
              const qid = checkSec.checks.find(id => qm[id] && (qm[id].type === 'mcq' || qm[id].type === 'tf'));
              const q = qid ? qm[qid] : null;
              const rightOi = q ? (q.type === 'tf' ? (q.a ? 0 : 1) : q.a) : null;
              const wrongOi = q ? (q.type === 'tf' ? (q.a ? 1 : 0) : (q.a === 0 ? 1 : 0)) : null;
              const keepSecObj = secs.find(s => (c.cards || []).some(k => k.sec === s.id))
                || secs.find(s => ((c.formulas && c.formulas.items) || []).some(f => f.sec === s.id))
                || checkSec;
              const keepSecId = keepSecObj.id;
              const expectedKcards = (c.cards || []).filter(k => k.sec === keepSecId).length;
              const expectedFormulas = ((c.formulas && c.formulas.items) || []).filter(f => f.sec === keepSecId).length;
              return {
                totalSecs: secs.length,
                firstSec: secs[0].id,
                secondSec: secs.length > 1 ? secs[1].id : null,
                checkSec: checkSec.id,
                qid: q ? q.id : null,
                rightOi,
                wrongOi,
                keepSec: keepSecId,
                expectedKcards,
                expectedFormulas,
              };
            }""")
            if not setup:
                raise SkipTest("no section with checks found in course")

            await page.wait_for_selector("#spine .srow")
            await page.evaluate("() => { window.__c2Alive = true; }")

            spine_info = await page.evaluate("""() => {
              const sp = document.getElementById('spine');
              const spRect = sp.getBoundingClientRect();
              const rows = Array.from(sp.querySelectorAll('.srow'));
              const cur = rows.filter(r => r.getAttribute('aria-current') === 'page');
              const curStyle = cur[0] ? getComputedStyle(cur[0]) : null;
              const secNav = document.querySelector('.sec-navwrap');
              const bnav = document.querySelector('.bnav');
              const rail = document.querySelector('.rail');
              const prose = document.querySelector('#read .prose');
              const proseStyle = prose ? getComputedStyle(prose) : null;
              const drawer = document.getElementById('drawer');
              return {
                spineWidth: Math.round(spRect.width),
                rowCount: rows.length,
                curIds: cur.map(r => r.dataset.sec),
                pageSec: document.getElementById('section-page').dataset.sec,
                curHasBorder: curStyle ? (curStyle.borderTopStyle !== 'none' && curStyle.borderTopWidth !== '0px') : false,
                curHasBg: curStyle ? curStyle.backgroundColor !== 'rgba(0, 0, 0, 0)' : false,
                marksCount: rows[0] ? rows[0].querySelectorAll('.mk').length : 0,
                secNavHidden: !secNav || getComputedStyle(secNav).display === 'none',
                bnavHidden: !bnav || getComputedStyle(bnav).display === 'none',
                railHidden: !rail || getComputedStyle(rail).display === 'none',
                proseFontPx: proseStyle ? parseFloat(proseStyle.fontSize) : null,
                drawerHidden: !document.body.classList.contains('drawer-open') && (!drawer || drawer.hasAttribute('inert')),
                overflow: document.documentElement.scrollWidth > window.innerWidth,
              };
            }""")
            assert 300 <= spine_info["spineWidth"] <= 308, f"Spine width expected ~304px: {spine_info}"
            assert spine_info["rowCount"] == setup["totalSecs"], f"Spine row count mismatch: {spine_info}"
            assert spine_info["curIds"] == [spine_info["pageSec"]], f"Spine current mismatch: {spine_info}"
            assert spine_info["curHasBorder"] and spine_info["curHasBg"], f"Current spine item needs shape+fill cue: {spine_info}"
            assert spine_info["marksCount"] == 3, f"Expected 3 marks (Seen/Checked/Solid) per spine row: {spine_info}"
            assert spine_info["secNavHidden"] and spine_info["bnavHidden"] and spine_info["railHidden"], f"Desktop chrome visibility mismatch: {spine_info}"
            assert spine_info["proseFontPx"] == 18.0, f"Desktop prose should be 18px: {spine_info}"
            assert spine_info["drawerHidden"], f"Drawer should stay closed (overlay, off by default) at 1280px: {spine_info}"
            assert not spine_info["overflow"], f"Horizontal overflow at 1280px: {spine_info}"

            # J / K navigation (when at least 2 sections exist)
            if setup["secondSec"]:
                # Ensure we start on first section
                if spine_info["pageSec"] != setup["firstSec"]:
                    await page.click(f'#spine .srow[data-sec="{setup["firstSec"]}"]')
                    await page.wait_for_function(f"() => document.getElementById('section-page')?.dataset.sec === {setup['firstSec']!r}")

                await page.keyboard.press("j")
                await page.wait_for_function(f"() => document.getElementById('section-page')?.dataset.sec === {setup['secondSec']!r}")
                after_j = await page.evaluate("""() => ({
                  alive: window.__c2Alive === true,
                  sec: document.getElementById('section-page')?.dataset.sec,
                  hash: location.hash,
                  spineCur: document.querySelector('#spine .srow[aria-current="page"]')?.dataset.sec,
                  liveText: document.getElementById('labs-live')?.textContent || '',
                  activeTag: document.activeElement ? document.activeElement.id || document.activeElement.tagName : '',
                })""")
                assert after_j["alive"], "J navigation reloaded the page!"
                assert after_j["sec"] == setup["secondSec"], f"J did not advance to second section: {after_j}"
                assert after_j["spineCur"] == setup["secondSec"], f"Spine current did not update on J: {after_j}"
                assert setup["secondSec"] in after_j["liveText"], f"SR live region did not announce section: {after_j}"
                assert after_j["activeTag"] == "section-page", f"Focus should move sensibly to section-page on J: {after_j}"

                # Modifier guard: Control+j and Alt+k should NOT navigate
                await page.keyboard.press("Control+j")
                await page.keyboard.press("Alt+k")
                await page.wait_for_timeout(80)
                still_second = await page.evaluate("() => document.getElementById('section-page')?.dataset.sec")
                assert still_second == setup["secondSec"], "Modified J/K should be ignored!"

                # Input typing guard: focus a temporary input, type k -> ignored
                await page.evaluate("""() => {
                  const inp = document.createElement('input');
                  inp.id = 'test-kbd-guard';
                  document.getElementById('view').prepend(inp);
                  inp.focus();
                }""")
                await page.keyboard.press("k")
                await page.wait_for_timeout(80)
                still_second_2 = await page.evaluate("() => document.getElementById('section-page')?.dataset.sec")
                assert still_second_2 == setup["secondSec"], "K inside <input> should be ignored!"
                await page.evaluate("() => { document.getElementById('test-kbd-guard')?.remove(); }")

                # Real K moves back
                await page.keyboard.press("k")
                await page.wait_for_function(f"() => document.getElementById('section-page')?.dataset.sec === {setup['firstSec']!r}")

            # --- 2. Check overflow at 1024, 1440, 1920 ---
            for w, h in [(1024, 768), (1440, 900), (1920, 1080)]:
                await page.set_viewport_size({"width": w, "height": h})
                await page.wait_for_timeout(60)
                ov = await page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert ov["sw"] <= ov["iw"], f"Horizontal overflow at {w}x{h}: {ov}"

            # --- 3. Drawer at 1440x900: Keep + Mistakes inline answer flow ---
            await page.set_viewport_size({"width": 1440, "height": 900})
            if setup["keepSec"]:
                await page.click(f'#spine .srow[data-sec="{setup["keepSec"]}"]')
                await page.wait_for_function(f"() => document.getElementById('section-page')?.dataset.sec === {setup['keepSec']!r}")
                assert await page.evaluate("document.body.classList.contains('drawer-open')"), "Drawer must be open by default at 1440px (third column)"
                has_drawer_keep = await page.evaluate("""() => {
                  const dr = document.getElementById('drawer');
                  const kcards = dr ? dr.querySelectorAll('.kcard').length : 0;
                  const fitems = dr ? dr.querySelectorAll('.fitem').length : 0;
                  const vis = dr && getComputedStyle(dr).visibility === 'visible';
                  return { vis, kcards, fitems, openBody: document.body.classList.contains('drawer-open') };
                }""")
                assert has_drawer_keep["vis"] and has_drawer_keep["openBody"], f"Drawer should open at 1440px: {has_drawer_keep}"
                assert has_drawer_keep["kcards"] == min(1, setup["expectedKcards"]) and has_drawer_keep["fitems"] == setup["expectedFormulas"], (
                    f"Drawer Keep mismatch ({setup}): {has_drawer_keep}"
                )
                if setup["expectedKcards"] > 0:
                    await page.click("#drawer .kcard [data-act='labs-krev']")
                    sync_rev = await page.evaluate("""() => ({
                      drawerBack: !!document.querySelector('#drawer .kcard.revealed .kback'),
                      inlineBack: !!document.querySelector('#keep .kcard.revealed .kback'),
                    })""")
                    assert sync_rev["drawerBack"] and sync_rev["inlineBack"], f"Keep reveal did not sync drawer & inline: {sync_rev}"

            # Switch to checkSec at 1440x900 and miss a check -> verify Mistakes in drawer -> answer right in drawer
            await page.click(f'#spine .srow[data-sec="{setup["checkSec"]}"]')
            await page.wait_for_function(f"() => document.getElementById('section-page')?.dataset.sec === {setup['checkSec']!r}")

            if setup["qid"] is not None and setup["wrongOi"] is not None:
                qid = setup["qid"]
                await page.click(f'#read .qcard[data-qid="{qid}"] [data-act="labs-pick"][data-oi="{setup["wrongOi"]}"]')
                await page.wait_for_selector(f'#drawer-mistake-list .mistake-item[data-qid="{qid}"]')

                # Expand mistake inline inside drawer (no section/hash change)
                await page.click(f'#drawer-mistake-list .mistake-item[data-qid="{qid}"] summary')
                await page.wait_for_selector(f'#drawer-mistake-list .mistake-item[data-qid="{qid}"] .qcard[data-qid="{qid}"]')

                # Retry + answer right inside drawer
                await page.click(f'#drawer-mistake-list .qcard[data-qid="{qid}"] [data-act="labs-retry"]')
                await page.click(f'#drawer-mistake-list .qcard[data-qid="{qid}"] [data-act="labs-pick"][data-oi="{setup["rightOi"]}"]')

                res_after = await page.evaluate("""(qid) => {
                  const p = window.REVISION._core.P();
                  const inlineCard = document.querySelector('#read .qcard[data-qid="' + CSS.escape(qid) + '"]');
                  const drawerItem = document.querySelector('#drawer-mistake-list .mistake-item[data-qid="' + CSS.escape(qid) + '"]');
                  return {
                    r: p.q && p.q[qid] ? p.q[qid].r : null,
                    secAfter: document.getElementById('section-page')?.dataset.sec,
                    inlineOk: !!inlineCard && inlineCard.classList.contains('ok'),
                    drawerOk: !!drawerItem && drawerItem.classList.contains('is-fixed'),
                    alive: window.__c2Alive === true,
                  };
                }""", qid)
                assert res_after["alive"], "Mistake drawer interaction reloaded page!"
                assert res_after["secAfter"] == setup["checkSec"], f"Mistake retry changed section: {res_after}"
                assert res_after["r"] == 1 and res_after["inlineOk"] and res_after["drawerOk"], f"Drawer retry should fix both drawer & inline state: {res_after}"

            # Escape (focus inside the drawer) collapses it to the rail, the drawer's own toggle reopens it
            await page.focus("#drawer .drawer-toggle")
            await page.keyboard.press("Escape")
            await page.wait_for_function("() => !document.body.classList.contains('drawer-open')")
            await page.click("#drawer .drawer-toggle")
            await page.wait_for_function("() => document.body.classList.contains('drawer-open')")

            # --- 4. Live resize 375 <-> 1280 <-> 1440 without reload or losing state/resume ---
            await page.set_viewport_size({"width": 375, "height": 812})
            await page.wait_for_timeout(120)
            await page.evaluate("() => window.scrollTo(0, 260)")
            await page.wait_for_timeout(550)

            phone_state = await page.evaluate("""() => ({
              bnavVisible: getComputedStyle(document.querySelector('.bnav')).display !== 'none',
              spineHidden: getComputedStyle(document.getElementById('spine')).display === 'none',
              secNavVisible: !document.querySelector('.sec-navwrap') || getComputedStyle(document.querySelector('.sec-navwrap')).display !== 'none',
              resumeY: (window.REVISION._core.U().resume && window.REVISION._core.U().resume.y) || 0,
              alive: window.__c2Alive === true,
              overflow: document.documentElement.scrollWidth > window.innerWidth,
            })""")
            assert phone_state["alive"] and phone_state["bnavVisible"] and phone_state["spineHidden"], f"Resize to 375px failed: {phone_state}"
            assert phone_state["secNavVisible"] and phone_state["resumeY"] >= 100, f"Phone switcher / resume lost at 375px: {phone_state}"
            assert not phone_state["overflow"], f"Overflow at 375px after resize: {phone_state}"

            await page.set_viewport_size({"width": 1280, "height": 800})
            await page.wait_for_timeout(120)
            back_desktop = await page.evaluate("""(qid) => ({
              alive: window.__c2Alive === true,
              spineVisible: getComputedStyle(document.getElementById('spine')).display !== 'none',
              bnavHidden: getComputedStyle(document.querySelector('.bnav')).display === 'none',
              qStillSaved: !qid || (window.REVISION._core.P().q[qid] && window.REVISION._core.P().q[qid].r === 1),
              scrollStillDown: window.scrollY > 50,
            })""", setup["qid"])
            assert back_desktop["alive"] and back_desktop["spineVisible"] and back_desktop["bnavHidden"], f"Live resize back to 1280 failed: {back_desktop}"
            assert back_desktop["qStillSaved"] and back_desktop["scrollStillDown"], f"Live resize lost state/scroll: {back_desktop}"

            await ctx.close()

            # --- 5. Labs OFF at 1280x800 = Classic unchanged ---
            ctx_off = await browser.new_context(viewport={"width": 1280, "height": 800})
            await ctx_off.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            page_off = await ctx_off.new_page()
            await route_fonts(page_off)
            page_off.on("pageerror", lambda err: page_errors.append(str(err)))
            await page_off.goto(f"{base}/index.html?classic=1#notes", wait_until="domcontentloaded")
            await page_off.wait_for_selector("#notesBody")
            classic = await page_off.evaluate("""() => ({
              labsClass: document.body.classList.contains('labs-section'),
              hasNotesBody: !!document.getElementById('notesBody'),
              hasSpine: !!document.getElementById('spine'),
              railVisible: getComputedStyle(document.querySelector('.rail')).display !== 'none',
            })""")
            assert not classic["labsClass"] and classic["hasNotesBody"] and not classic["hasSpine"] and classic["railVisible"], (
                f"Labs OFF desktop should render Classic unchanged: {classic}"
            )
            await ctx_off.close()
        finally:
            await browser.close()

    assert not page_errors, f"Page errors encountered: {page_errors}"


def main() -> int:
    app_src = resolve_app(sys.argv, "t_labs_c2.py")
    with copy_app(app_src) as app, http_server(app) as (_port, base):
        try:
            asyncio.run(run_checks(base))
        except SkipTest as ex:
            print(f"SKIP {ex}")
            return 0
    print("PASS t_labs_c2")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

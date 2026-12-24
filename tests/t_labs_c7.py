"""C7 Search, deep links, update bar, install card, FAB non-overlap & Classic audit (Labs on).
Covers: search open (button, /, Ctrl+K) + q/note/card/mod routing into Labs screens;
deep links (#q/<id>, #s/<sec>, #notes/<ch>/<sec> incl. s- and secAlias, #papers/<id>) on
cold load, hashchange and Back button; SW update bar per t_upd; Install card in #instSlot;
FAB bounding-box non-overlap against bars/drawer/headers/updbar/controls at 320/375/1024/1440;
Classic tabs/overlays audit with Labs on; 0 page errors & 0 horizontal overflow."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright


async def check_no_overflow(page, label: str):
    ov = await page.evaluate(
        "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
    )
    assert ov["sw"] <= ov["iw"] + 1, f"{label}: scrollWidth={ov['sw']} > innerWidth={ov['iw']}"


async def check_fab_clear(page, label: str):
    """Assert visible .fab buttons do not overlap .bnav, open #labs-drawer, sticky headers,
    #updBar.on, or any visible interactive control in #view."""
    await page.wait_for_timeout(560)
    res = await page.evaluate(
        """() => {
            const box = document.getElementById('fabs');
            if (!box) return { ok: true, hidden: true };
            const bcs = getComputedStyle(box);
            if (bcs.display === 'none' || bcs.visibility === 'hidden' || parseFloat(bcs.opacity) < 0.05 || box.classList.contains('ohide') || box.classList.contains('away')) {
                return { ok: true, hidden: true };
            }
            const visFabs = Array.from(box.querySelectorAll('.fab')).filter(el => {
                const cs = getComputedStyle(el);
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0 && cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity) >= 0.05;
            });
            if (!visFabs.length) return { ok: true, hidden: true };

            const overlaps = [];
            const checkTarget = (el, kind) => {
                const cs = getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) return;
                const r = el.getBoundingClientRect();
                if (r.width <= 0 || r.height <= 0) return;
                for (const fab of visFabs) {
                    const fr = fab.getBoundingClientRect();
                    const ix = Math.min(fr.right, r.right) - Math.max(fr.left, r.left);
                    const iy = Math.min(fr.bottom, r.bottom) - Math.max(fr.top, r.top);
                    if (ix > 1 && iy > 1) {
                        overlaps.push({ kind, id: el.id || el.className || el.tagName, ix: Math.round(ix), iy: Math.round(iy), fr: { t: Math.round(fr.top), b: Math.round(fr.bottom), l: Math.round(fr.left), r: Math.round(fr.right) }, r: { t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right) } });
                    }
                }
            };

            const bn = document.querySelector('.bnav');
            if (bn) checkTarget(bn, 'bnav');
            const sh = document.querySelector('.sechead');
            if (sh) checkTarget(sh, 'sechead');
            const mb = document.querySelector('.mockbar');
            if (mb) checkTarget(mb, 'mockbar');
            const upd = document.querySelector('#updBar.on');
            if (upd) checkTarget(upd, 'updbar');
            if (document.body.classList.contains('drawer-open')) {
                const dr = document.getElementById('drawer');
                if (dr) checkTarget(dr, 'drawer');
            }
            document.querySelectorAll('#view button, #view a, #view input, #view select, #view textarea, #view [data-act], #view .opt').forEach(el => {
                if (el.closest('.sechead, .mockbar, .fabs')) return;
                checkTarget(el, 'control');
            });
            return { ok: overlaps.length === 0, overlaps };
        }"""
    )
    assert res["ok"], f"{label}: FAB overlap detected: {res.get('overlaps')}"


async def run(app: Path):
    errs = []
    with copy_app(app) as tmp_app, http_server(tmp_app) as (_port, base_url):
        labs_url = f"{base_url}/index.html?labs=1"

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            try:
                async def new_ctx_page(w=375, h=812, seed_ui=True):
                    ctx = await browser.new_context(viewport={"width": w, "height": h})
                    if seed_ui:
                        await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                    pg = await ctx.new_page()
                    await route_fonts(pg)
                    pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
                    return ctx, pg

                # ---------------------------------------------------------
                # 0. Pre-flight course inspection
                # ---------------------------------------------------------
                c0, pg0 = await new_ctx_page(1280, 800)
                await pg0.goto(labs_url)
                await pg0.wait_for_timeout(250)
                meta = await pg0.evaluate(
                    """() => {
                        const c = window.REVISION && REVISION.course;
                        if (!c) return null;
                        const secs = c.sections || [];
                        let beatHit = null;
                        for (const s of secs) {
                            const html = (c.notes && c.notes[s.ch]) || '';
                            const div = document.createElement('div');
                            div.innerHTML = html;
                            const h3 = div.querySelector('h3#s-' + CSS.escape(s.id)) || div.querySelector('h3#' + CSS.escape(s.id));
                            let cur = h3 ? h3.nextElementSibling : null;
                            let h4 = null;
                            let idx = 0;
                            while (cur && cur.tagName !== 'H3') {
                                if (cur.tagName === 'H4') {
                                    idx++;
                                    if (idx >= 2) { h4 = cur; break; }
                                    h4 = cur;
                                }
                                cur = cur.nextElementSibling;
                            }
                            if (h4) {
                                let ptxt = '';
                                let n = h4.nextElementSibling;
                                while (n && n.tagName !== 'H4' && n.tagName !== 'H3') {
                                    const t = (n.textContent || '').trim();
                                    if (t.length > 20) { ptxt = t; break; }
                                    n = n.nextElementSibling;
                                }
                                const words = (ptxt || h4.textContent || '').replace(/[^A-Za-z0-9\\s]/g, ' ').trim().split(/\\s+/).filter(w => w.length >= 5);
                                if (words.length >= 2) {
                                    beatHit = { secId: s.id, ch: s.ch, beatId: h4.id || '', beatTitle: h4.textContent.trim(), query: words.slice(0, 4).join(' ') };
                                    break;
                                }
                            }
                        }
                        const qSample = (c.questions || []).find(q => (q.stem || '').replace(/<[^>]+>/g, '').trim().length > 15);
                        let qQuery = '';
                        if (qSample) {
                            const ws = qSample.stem.replace(/<[^>]+>/g, ' ').replace(/[^A-Za-z0-9\\s]/g, ' ').trim().split(/\\s+/).filter(w => w.length >= 5);
                            qQuery = ws.slice(0, 4).join(' ');
                        }
                        const cardWithSec = (c.cards || []).find(k => k.sec && secs.some(s => s.id === k.sec));
                        const cardNoSec = (c.cards || []).find(k => !k.sec);
                        const aliases = Object.entries(c.secAlias || {}).filter(([k, v]) => secs.some(s => s.id === v));
                        const paper = (c.papers && c.papers.items || [])[0] || null;
                        const formula = (c.formulas && c.formulas.items || [])[0] || null;
                        const figSrc = (c.sections || []).find(s => /<svg|<img/i.test((c.notes && c.notes[s.ch]) || ''));
                        return {
                            id: c.id,
                            secsCount: secs.length,
                            secs: secs.map(s => ({ id: s.id, ch: s.ch, title: s.title })).slice(0, 4),
                            labsAllowed: c.labs !== false,
                            beatHit,
                            qSample: qSample ? { id: qSample.id, query: qQuery } : null,
                            cardWithSec: cardWithSec ? { id: cardWithSec.id, sec: cardWithSec.sec, front: cardWithSec.front.replace(/<[^>]+>/g, '') } : null,
                            cardNoSec: cardNoSec ? { id: cardNoSec.id, front: cardNoSec.front.replace(/<[^>]+>/g, '') } : null,
                            alias: aliases.length ? { oldId: aliases[0][0], canonId: aliases[0][1] } : null,
                            paper: paper ? { id: paper.id, title: paper.title } : null,
                            formula: formula ? { id: formula.id, name: formula.name } : null,
                            hasFig: !!figSrc,
                            hasRevisitTab: !c.hideRevisit,
                            hasKeys: !!(c.cards && c.cards.length)
                        };
                    }"""
                )
                await c0.close()

                if not meta or not meta["secsCount"] or not meta["labsAllowed"]:
                    print("SKIP t_labs_c7 (course lacks sections or disables Labs)")
                    return

                ukey = f"rev:{meta['id']}:ui"
                sec0 = meta["secs"][0]
                sec1 = meta["secs"][1] if len(meta["secs"]) > 1 else sec0

                # ---------------------------------------------------------
                # 1. Search overlay: desktop button + / shortcut, q/note/card/mod hits,
                #    and Back button from search result
                # ---------------------------------------------------------
                cd, pgd = await new_ctx_page(1280, 800)
                await pgd.goto(labs_url)
                await pgd.wait_for_selector("body.labs-home .home .nextcard", timeout=4000)
                await pgd.click('#spine [data-act="labs-sections"]')
                await pgd.wait_for_selector("body.labs-sections .sections-page", timeout=3000)

                # Desktop: spine search visible, .fabsearch hidden
                assert await pgd.locator('#spine [data-act="search"]').is_visible()
                assert await pgd.evaluate("getComputedStyle(document.querySelector('.fabsearch')).display === 'none'")

                # `/` and `Ctrl+K` open #ovSearch
                await pgd.keyboard.press("/")
                await pgd.wait_for_selector("#ovSearch.on", timeout=2000)
                await pgd.keyboard.press("Escape")
                await pgd.wait_for_timeout(150)
                assert await pgd.evaluate("!document.querySelector('#ovSearch.on')")
                await pgd.keyboard.press("Control+k")
                await pgd.wait_for_selector("#ovSearch.on", timeout=2000)
                await pgd.keyboard.press("Escape")
                await pgd.wait_for_timeout(150)
                assert await pgd.evaluate("!document.querySelector('#ovSearch.on')")

                # Spine button opens Search -> Note hit opens section at right beat + flashes
                if meta["beatHit"]:
                    bh = meta["beatHit"]
                    await pgd.click('#spine [data-act="search"]')
                    await pgd.wait_for_selector("#ovSearch.on #sIn", timeout=2000)
                    await pgd.fill("#sIn", bh["query"])
                    await pgd.wait_for_selector('#sRes [data-act="s-go"]', timeout=2000)
                    hit_idx = await pgd.evaluate(
                        """(secId) => {
                            const btns = Array.from(document.querySelectorAll('#sRes [data-act="s-go"]'));
                            const n = btns.findIndex(b => {
                                const p = b.querySelector('.pill.acc');
                                return !!p;
                            });
                            return n >= 0 ? n : 0;
                        }""",
                        bh["secId"],
                    )
                    await pgd.click(f'#sRes [data-act="s-go"][data-i="{hit_idx}"]')
                    await pgd.wait_for_selector("body.labs-section #section-page", timeout=3000)
                    await pgd.wait_for_timeout(150)
                    flashed = await pgd.evaluate("document.querySelectorAll('.beat.flashbeat').length")
                    assert flashed >= 1, "Note search hit did not flash target beat"
                    # Back from search note hit returns to sections map
                    await pgd.go_back()
                    await pgd.wait_for_selector("body.labs-sections", timeout=3000)

                # Question hit -> opens Practise single question card
                if meta["qSample"]:
                    qs = meta["qSample"]
                    await pgd.keyboard.press("/")
                    await pgd.wait_for_selector("#ovSearch.on #sIn", timeout=2000)
                    await pgd.fill("#sIn", qs["query"])
                    await pgd.wait_for_selector('#sRes [data-act="s-go"]', timeout=2000)
                    q_btn_idx = await pgd.evaluate(
                        """() => {
                            const res = document.getElementById('sRes');
                            const btns = Array.from(res.querySelectorAll('[data-act="s-go"]'));
                            for (const b of btns) {
                                let prev = b.previousElementSibling;
                                while (prev && !prev.classList.contains('sgrp')) prev = prev.previousElementSibling;
                                if (prev && /Questions/i.test(prev.textContent)) return b.dataset.i;
                            }
                            return null;
                        }"""
                    )
                    if q_btn_idx is not None:
                        await pgd.click(f'#sRes [data-act="s-go"][data-i="{q_btn_idx}"]')
                        await pgd.wait_for_selector("body.labs-practice .qcard", timeout=3000)
                        assert f"#q/" in pgd.url

                # Card hit -> Keep card on section or Cram sheet
                if meta["cardWithSec"]:
                    cw = meta["cardWithSec"]
                    await pgd.keyboard.press("/")
                    await pgd.wait_for_selector("#ovSearch.on #sIn", timeout=2000)
                    await pgd.fill("#sIn", cw["front"][:40])
                    await pgd.wait_for_selector('#sRes [data-act="s-go"]', timeout=2000)
                    c_btn_idx = await pgd.evaluate(
                        """() => {
                            const btns = Array.from(document.querySelectorAll('#sRes [data-act="s-go"]'));
                            for (const b of btns) {
                                let prev = b.previousElementSibling;
                                while (prev && !prev.classList.contains('sgrp')) prev = prev.previousElementSibling;
                                if (prev && /Key ideas|Flashcards|Cards/i.test(prev.textContent)) return b.dataset.i;
                            }
                            return null;
                        }"""
                    )
                    if c_btn_idx is not None:
                        await pgd.click(f'#sRes [data-act="s-go"][data-i="{c_btn_idx}"]')
                        await pgd.wait_for_selector("body.labs-section #keep, body.labs-exam .cram-page", timeout=3000)

                # Mod hit (formula / past paper)
                if meta["formula"] or meta["paper"]:
                    mod_q = meta["paper"]["title"] if meta["paper"] else meta["formula"]["name"]
                    await pgd.keyboard.press("/")
                    await pgd.wait_for_selector("#ovSearch.on #sIn", timeout=2000)
                    await pgd.fill("#sIn", mod_q[:40])
                    await pgd.wait_for_selector('#sRes [data-act="s-go"]', timeout=2000)
                    m_btn_idx = await pgd.evaluate(
                        """() => {
                            const btns = Array.from(document.querySelectorAll('#sRes [data-act="s-go"]'));
                            for (const b of btns) {
                                let prev = b.previousElementSibling;
                                while (prev && !prev.classList.contains('sgrp')) prev = prev.previousElementSibling;
                                if (prev && /Formulas/i.test(prev.textContent)) return b.dataset.i;
                            }
                            return null;
                        }"""
                    )
                    if m_btn_idx is not None:
                        await pgd.click(f'#sRes [data-act="s-go"][data-i="{m_btn_idx}"]')
                        await pgd.wait_for_selector("body.labs-exam", timeout=3000)

                await cd.close()

                # Phone (375px): .bnav Search is the search entry; the floating .fabsearch is hidden (it covered body copy); full-screen #ovSearch
                cp, pgp = await new_ctx_page(375, 812)
                await pgp.goto(labs_url)
                await pgp.wait_for_selector("body.labs-home .home .nextcard", timeout=4000)
                assert await pgp.locator('.bnav [data-act="search"]').is_visible()
                assert not await pgp.locator(".fabsearch").is_visible()
                await pgp.click('.bnav [data-act="search"]')
                await pgp.wait_for_selector("#ovSearch.on", timeout=2000)
                sp_rect = await pgp.evaluate("document.querySelector('#ovSearch .searchp').getBoundingClientRect()")
                assert sp_rect["width"] >= 370 and sp_rect["height"] >= 700, f"Phone Search overlay not full-screen: {sp_rect}"
                await check_no_overflow(pgp, "phone-search")
                await cp.close()

                # ---------------------------------------------------------
                # 2. Deep links on cold load + hashchange + Back button
                # ---------------------------------------------------------
                deep_cases = [
                    ("cold #s/<sec>", f"{labs_url}#s/{sec1['id']}", "body.labs-section", sec1["title"]),
                    ("cold #s/s-<sec>", f"{labs_url}#s/s-{sec1['id']}", "body.labs-section", sec1["title"]),
                    ("cold #notes/<ch>/s-<sec>", f"{labs_url}#notes/{sec1['ch']}/s-{sec1['id']}", "body.labs-section", sec1["title"]),
                    ("cold #notes/<ch>/<sec>", f"{labs_url}#notes/{sec1['ch']}/{sec1['id']}", "body.labs-section", sec1["title"]),
                ]
                if meta["qSample"]:
                    deep_cases.append(("cold #q/<id>", f"{labs_url}#q/{meta['qSample']['id']}", "body.labs-practice .qcard", None))
                if meta["alias"]:
                    al = meta["alias"]
                    canon_title = next((s["title"] for s in meta["secs"] if s["id"] == al["canonId"]), "")
                    deep_cases.append(("cold #s/<alias>", f"{labs_url}#s/{al['oldId']}", "body.labs-section", canon_title))
                    deep_cases.append(("cold #notes/<ch>/<alias>", f"{labs_url}#notes/{sec0['ch']}/{al['oldId']}", "body.labs-section", canon_title))
                if meta["paper"]:
                    deep_cases.append(("cold #papers/<id>", f"{labs_url}#papers/{meta['paper']['id']}", "body.labs-exam", meta["paper"]["title"]))

                for cname, curl, wait_sel, expect_txt in deep_cases:
                    cc, pgc = await new_ctx_page(375, 812)
                    await pgc.goto(curl)
                    await pgc.wait_for_selector(wait_sel, timeout=3000)
                    toast_txt = await pgc.evaluate("document.getElementById('toast').textContent || ''")
                    assert "not recognised" not in toast_txt.lower() and "wasn’t found" not in toast_txt.lower(), f"{cname}: unexpected toast '{toast_txt}'"
                    if expect_txt:
                        body_txt = await pgc.evaluate("document.getElementById('view').innerText")
                        assert expect_txt in body_txt, f"{cname}: expected '{expect_txt}' in view"
                    await cc.close()

                # Runtime hashchange + browser Back
                cb, pgb = await new_ctx_page(1280, 800)
                await pgb.goto(f"{labs_url}#sections")
                await pgb.wait_for_selector("body.labs-sections", timeout=3000)
                await pgb.evaluate(f"location.hash = '#s/{sec1['id']}'")
                await pgb.wait_for_selector("body.labs-section", timeout=3000)
                assert sec1["title"] in await pgb.evaluate("document.getElementById('section-page').innerText")
                if meta["qSample"]:
                    await pgb.evaluate(f"location.hash = '#q/{meta['qSample']['id']}'")
                    await pgb.wait_for_selector("body.labs-practice .qcard", timeout=3000)
                    await pgb.go_back()
                    await pgb.wait_for_selector("body.labs-section", timeout=3000)
                await pgb.go_back()
                await pgb.wait_for_selector("body.labs-sections", timeout=3000)
                await cb.close()

                # ---------------------------------------------------------
                # 3. Install card (#instSlot) on Labs Home & Exam
                # ---------------------------------------------------------
                ci, pgi = await new_ctx_page(375, 812)
                await pgi.goto(labs_url)
                await pgi.wait_for_selector("body.labs-home .home", timeout=4000)
                await pgi.evaluate("REVISION.install.show('ios')")
                await pgi.wait_for_selector("#instCard", timeout=2000)
                assert await pgi.evaluate("getComputedStyle(document.querySelector('#instCard .eyebrow')).display === 'none'"), "Install card should hide Classic .eyebrow in Labs"
                await check_no_overflow(pgi, "labs-home-install")
                await pgi.click('#instCard [data-act="inst-later"]')
                await pgi.wait_for_timeout(300)
                assert await pgi.locator("#instCard").count() == 0
                await ci.close()

                # ---------------------------------------------------------
                # 4. Update bar on new course.js publish (t_upd approach, Labs on)
                # ---------------------------------------------------------
                cu = await browser.new_context(
                    viewport={"width": 375, "height": 780},
                    device_scale_factor=2,
                    is_mobile=True,
                    has_touch=True,
                )
                await cu.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                pgu = await cu.new_page()
                await route_fonts(pgu)
                pgu.on("pageerror", lambda e: errs.append(f"upd pageerror: {e}"))

                await pgu.goto(labs_url)
                await pgu.wait_for_selector("body.labs-home .home", timeout=4000)
                await pgu.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=8000)
                await pgu.wait_for_timeout(1200)
                assert not await pgu.evaluate("!!document.querySelector('#updBar.on')")

                course_js = tmp_app / "course" / "course.js"
                course_js.write_text(
                    course_js.read_text(encoding="utf-8") + "\nwindow.__C7_UPD=1;\n",
                    encoding="utf-8",
                )
                await pgu.evaluate("window.dispatchEvent(new PointerEvent('pointerdown'))")
                await pgu.evaluate("REVISION.update.check(true)")
                await pgu.wait_for_selector("#updBar.on", timeout=8000)
                # Check 1px border (no 3px left stripe) and no FAB/bnav overlap
                blw = await pgu.evaluate("getComputedStyle(document.getElementById('updBar')).borderLeftWidth")
                assert blw == "1px", f"Expected 1px left border on updbar in Labs, got {blw}"
                await check_fab_clear(pgu, "upd-bar-375")

                await pgu.click('[data-act="upd-now"]')
                await pgu.wait_for_function("() => window.__C7_UPD === 1", timeout=6000)
                await pgu.wait_for_selector("body.labs-on", timeout=3000)

                # Mock holds update notice until submitted
                await pgu.click('.bnav [data-tab="mock"]')
                await pgu.wait_for_selector('[data-act="labs-mk-start"]', timeout=3000)
                course_js.write_text(
                    course_js.read_text(encoding="utf-8") + "\nwindow.__C7_UPD=2;\n",
                    encoding="utf-8",
                )
                await pgu.click('[data-act="labs-mk-start"]')
                await pgu.wait_for_selector('[data-act="labs-mk-submit"]', timeout=3000)
                await pgu.evaluate("window.dispatchEvent(new PointerEvent('pointerdown'))")
                await pgu.evaluate("REVISION.update.check(true)")
                await pgu.wait_for_timeout(2000)
                assert not await pgu.evaluate("!!document.querySelector('#updBar.on')"), "Update bar must be held during Labs mock"
                await pgu.click('[data-act="labs-mk-submit"]')
                await pgu.wait_for_timeout(200)
                if await pgu.locator("body.labs-mock .mockbar").count():
                    await pgu.click('[data-act="labs-mk-submit"]')
                await pgu.wait_for_selector("#updBar.on", timeout=8000)
                await pgu.click('[data-act="upd-later"]')
                await pgu.wait_for_timeout(300)
                assert not await pgu.evaluate("!!document.querySelector('#updBar.on')")
                await pgu.evaluate("REVISION.update._test('laterAged', 31*60*1000)")
                await pgu.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
                await pgu.wait_for_selector("#updBar.on", timeout=4000)
                await cu.close()

                # ---------------------------------------------------------
                # 5. FAB bounding-box + overflow audit across 320/375/1024/1440 px
                # ---------------------------------------------------------
                for vw, vh in [(320, 640), (375, 812), (1024, 768), (1440, 900)]:
                    cf, pgf = await new_ctx_page(vw, vh, seed_ui=False)
                    await pgf.goto(labs_url)
                    await pgf.wait_for_selector("#setupOv #cover:not([hidden])", timeout=4000)
                    await check_no_overflow(pgf, f"cover-{vw}")

                    # Skip setup -> Home
                    await pgf.click('#cover [data-act="skip"]')
                    await pgf.wait_for_function("() => !document.querySelector('#setupOv')", timeout=4000)
                    await pgf.wait_for_selector("body.labs-home .home", timeout=3000)
                    await check_no_overflow(pgf, f"home-{vw}")
                    await check_fab_clear(pgf, f"home-{vw}")

                    # Section (top & scrolled > 800 so #fabTop shows)
                    await pgf.evaluate(f"location.hash = '#s/{sec0['id']}'")
                    await pgf.wait_for_selector("body.labs-section #section-page", timeout=3000)
                    await check_no_overflow(pgf, f"section-{vw}")
                    await check_fab_clear(pgf, f"section-top-{vw}")
                    await pgf.evaluate("window.scrollTo(0, 900); window.dispatchEvent(new Event('scroll'));")
                    await pgf.wait_for_timeout(200)
                    await check_fab_clear(pgf, f"section-scrolled-{vw}")
                    # Trigger update bar in section view too
                    await pgf.evaluate("window.scrollTo(0, 0); window.dispatchEvent(new Event('scroll')); REVISION.update._test('show');")
                    await pgf.wait_for_selector("#updBar.on", timeout=2000)
                    await check_fab_clear(pgf, f"section-upd-{vw}")
                    await pgf.evaluate("REVISION.update.hide()")

                    # Drawer toggle check at >= 1440px (where desktop right drawer is mounted)
                    if vw >= 1440 and await pgf.locator("#labs-drawer-btn").is_visible():
                        await pgf.click("#labs-drawer-btn")
                        await pgf.wait_for_timeout(300)
                        await check_no_overflow(pgf, f"section-drawer-{vw}")
                        await check_fab_clear(pgf, f"section-drawer-{vw}")

                    # Practise
                    await pgf.evaluate("location.hash = '#practice'")
                    await pgf.wait_for_selector("body.labs-practice", timeout=3000)
                    await check_no_overflow(pgf, f"practice-{vw}")
                    await check_fab_clear(pgf, f"practice-{vw}")

                    # Exam
                    await pgf.evaluate("location.hash = '#mock'")
                    await pgf.wait_for_selector("body.labs-exam", timeout=3000)
                    await check_no_overflow(pgf, f"exam-{vw}")
                    await check_fab_clear(pgf, f"exam-{vw}")
                    await cf.close()

                # ---------------------------------------------------------
                # 6. Classic tabs / overlays walk with Labs on
                # ---------------------------------------------------------
                ca, pga = await new_ctx_page(1280, 800)
                await pga.goto(f"{labs_url}#home")
                await pga.wait_for_selector("body.labs-home", timeout=3000)

                if meta["hasRevisitTab"]:
                    await pga.evaluate("location.hash = '#revisit'")
                    await pga.wait_for_selector("body.labs-practice", timeout=3000)
                    assert await pga.evaluate("document.body.classList.contains('labs-on')"), "#revisit dropped out of new layout"
                if meta["hasKeys"]:
                    await pga.evaluate("location.hash = '#keys'")
                    await pga.wait_for_selector("body.labs-exam .cram-page", timeout=3000)
                    assert await pga.evaluate("document.body.classList.contains('labs-on')"), "#keys dropped out of new layout"

                # Overlays: Search, Settings, Figure Viewer (if section has exhibit/figure)
                await pga.evaluate("location.hash = '#home'")
                await pga.wait_for_selector("body.labs-home", timeout=3000)
                await pga.click('#spine [data-act="settings"]:not([data-sub])')
                await pga.wait_for_selector("#ovSet.on", timeout=2000)
                await pga.keyboard.press("Escape")
                await pga.wait_for_timeout(200)
                assert not await pga.evaluate("!!document.querySelector('#ovSet.on')")

                if meta["hasFig"]:
                    await pga.evaluate(f"location.hash = '#s/{sec0['id']}'")
                    await pga.wait_for_selector("body.labs-section", timeout=3000)
                    fig_btn = pga.locator("[data-act='fig-open']:visible, [data-act='zoom']:visible")
                    if await fig_btn.count():
                        await fig_btn.first.click()
                        await pga.wait_for_selector("#ovView.on", timeout=2000)
                        await pga.keyboard.press("Escape")
                        await pga.wait_for_timeout(200)
                        assert not await pga.evaluate("!!document.querySelector('#ovView.on')")

                await ca.close()

                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_labs_c7 ({app.name})")
            finally:
                await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

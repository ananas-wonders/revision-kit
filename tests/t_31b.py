"""Smoke test for core interactive features: search, notes fold, practice solution & check-all,
optional modules (papers/formulas/frameworks/essay), resets, and phone navigation."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import resolve_app

from playwright.async_api import async_playwright


async def run(app: Path):
    url = (app / "index.html").resolve().as_uri() + "?classic=1"
    errs = []

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        try:
            # 1. Desktop checks
            ctx = await browser.new_context(viewport={"width": 1300, "height": 900})
            await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg = await ctx.new_page()
            await route_fonts(pg)
            pg.on("pageerror", lambda e: errs.append(f"desktop: {e}"))

            await pg.goto(url)
            await pg.wait_for_timeout(400)

            # Search tests from course.js (if defined)
            search_tests = await pg.evaluate("REVISION.course.searchTests || []")
            for st in search_tests:
                hits = await pg.evaluate("q => REVISION.search(q).slice(0, 3)", st["q"])
                assert any(st["expect"].lower() in h["title"].lower() for h in hits), (
                    f"searchTests failed for {st['q']!r}: expected {st['expect']!r}, got {hits}"
                )

            # Search UI + jump to note paragraph (derived from course notes)
            phrase = await pg.evaluate(
                """() => {
                const notes = REVISION.course.notes || {};
                const doc = new DOMParser();
                for (const ch of Object.keys(notes)) {
                    const html = typeof notes[ch] === 'string' ? notes[ch] : (notes[ch].html || '');
                    const dom = doc.parseFromString(html, 'text/html');
                    for (const p of dom.querySelectorAll('p')) {
                        const words = p.textContent.replace(/[^A-Za-z0-9\\s]/g, ' ').trim().split(/\\s+/).filter(w => w.length >= 4);
                        for (let i = 0; i + 2 < words.length && i < 6; i++) {
                            const q = words.slice(i, i + 3).join(' ');
                            const hits = REVISION.search(q);
                            if (hits.length && hits[0].kind === 'note') return q;
                        }
                    }
                }
                for (const ch of Object.keys(notes)) {
                    const html = typeof notes[ch] === 'string' ? notes[ch] : (notes[ch].html || '');
                    const dom = doc.parseFromString(html, 'text/html');
                    for (const p of dom.querySelectorAll('p')) {
                        const words = p.textContent.replace(/[^A-Za-z0-9\\s]/g, ' ').trim().split(/\\s+/).filter(w => w.length >= 4);
                        if (words.length >= 2) {
                            const q = words.slice(0, 2).join(' ');
                            if (REVISION.search(q).some(h => h.kind === 'note')) return q;
                        }
                    }
                }
                return null;
            }"""
            )
            assert phrase, "Could not derive a search phrase that matches a note paragraph"

            await pg.keyboard.press("Control+k")
            await pg.wait_for_selector("#ovSearch.on", timeout=2000)
            await pg.fill("#sIn", phrase)
            await pg.wait_for_selector('#sRes [data-act="s-go"]', timeout=2000)

            top_is_note = await pg.evaluate("() => (REVISION.search(document.getElementById('sIn').value)[0] || {}).kind === 'note'")
            if top_is_note:
                await pg.keyboard.press("Enter")
            else:
                await pg.click('#sRes [data-act="s-go"] >> nth=0')
            await pg.wait_for_selector("#view .flashhit", timeout=3000)
            assert await pg.evaluate("document.body.dataset.view") == "notes", "Expected search jump to switch to notes"

            # Notes folding
            total_secs = await pg.locator("#view .nsec").count()
            assert total_secs > 0, "Expected at least one .nsec in notes"
            await pg.click('[data-act="n-all"][data-v="0"]')
            folded = await pg.locator("#view .nsec.folded").count()
            assert folded == total_secs, f"Expected all {total_secs} sections folded, got {folded}"
            await pg.click('[data-act="n-all"][data-v="1"]')
            folded_after = await pg.locator("#view .nsec.folded").count()
            assert folded_after == 0, f"Expected 0 folded sections after expand, got {folded_after}"

            # Practice: Show solution + Check all
            await pg.click('.rail [data-tab="practice"]')
            await pg.wait_for_selector("#prFilters", timeout=2000)

            has_ty = await pg.locator('[data-act="pr-ty"]').count() > 0
            avail_types = await pg.evaluate(
                "[...new Set(REVISION.course.questions.map(q => q.type))]"
            )

            sol_type = next((t for t in ("multi", "num", "cloze", "mcq", "tf") if t in avail_types), None)
            assert sol_type, "Course has no gradable question type for solution test"
            if has_ty:
                await pg.select_option('[data-act="pr-ty"]', sol_type)
                await pg.wait_for_timeout(150)

            sol_qid = await pg.evaluate("() => document.querySelector('#view article.q')?.dataset.qid")
            assert sol_qid, "No question card rendered in Practice"
            await pg.click(f"#pr-{sol_qid} [data-act='solution']")
            await pg.wait_for_selector(f"#pr-{sol_qid} .verdict", timeout=2000)
            sol_verdict = await pg.inner_text(f"#pr-{sol_qid} .verdict")
            assert "solution shown" in sol_verdict.lower(), f"Unexpected solution verdict: {sol_verdict!r}"

            # Check-all requires at least one non-mcq/tf non-written question in the filtered list
            chk_type = next((t for t in ("num", "cloze") if t in avail_types), None)
            if chk_type:
                if has_ty:
                    await pg.select_option('[data-act="pr-ty"]', chk_type)
                    await pg.wait_for_timeout(150)
                q_info = await pg.evaluate(
                    """() => {
                    const art = [...document.querySelectorAll('#view article.q')].find(a => !a.querySelector('.verdict'));
                    if (!art) return null;
                    const q = REVISION.course.questions.find(x => x.id === art.dataset.qid);
                    return q ? {id: q.id, type: q.type, parts: q.parts, a: q.a} : null;
                }"""
                )
                assert q_info, f"Expected an unanswered {chk_type} question"
                if q_info["type"] == "num":
                    for i, part in enumerate(q_info["parts"]):
                        await pg.fill(f"#pr-{q_info['id']} input[data-part='{i}']", str(part["a"]))
                elif q_info["type"] == "cloze":
                    for i, acc in enumerate(q_info["a"]):
                        val = acc[0] if isinstance(acc, list) else acc
                        await pg.fill(f"#pr-{q_info['id']} .blank[data-part='{i}']", str(val))
                await pg.click('[data-act="check-all"]')
                await pg.wait_for_selector(f"#pr-{q_info['id']} .verdict", timeout=2000)
                chk_verdict = await pg.inner_text(f"#pr-{q_info['id']} .verdict")
                assert "correct" in chk_verdict.lower(), f"Expected Correct after check-all, got {chk_verdict!r}"

            # Optional modules (papers, formulas, frameworks, essay)
            if await pg.locator('.rail [data-tab="papers"]').count():
                await pg.click('.rail [data-tab="papers"]')
                await pg.click('[data-act="pp-open"] >> nth=0')
                await pg.click('[data-act="pp-exam"]')
                await pg.wait_for_timeout(150)
                assert await pg.evaluate("document.body.dataset.view") == "mock", "Expected mock view from paper"
                await pg.click('[data-act="mk-quit"]')
                await pg.click('[data-act="mk-quit"]')
                await pg.wait_for_timeout(150)

            if await pg.locator('.rail [data-tab="formulas"]').count():
                await pg.click('.rail [data-tab="formulas"]')
                if await pg.locator('[data-act="fm-mode"][data-v="symbols"]').count():
                    await pg.click('[data-act="fm-mode"][data-v="symbols"]')
                    await pg.click('[data-act="fm-hide"]')
                    await pg.click('[data-act="fm-reveal"] >> nth=0')
                    sym_txt = (await pg.inner_text(".symlist")).strip()
                    assert sym_txt, "Expected .symlist text after reveal"
                    query = await pg.evaluate(
                        """() => {
                        const syms = REVISION.course.formulas?.symbols || [];
                        for (const s of syms) {
                            const w = String(s.name || s.sym || '').replace(/[^A-Za-z0-9]/g, '');
                            if (w.length >= 3) return w.slice(0, 3).toLowerCase();
                        }
                        return '';
                    }"""
                    )
                    if query:
                        total_rows = await pg.locator(".symlist > *").count()
                        await pg.fill('[data-act="fm-find"]', query)
                        await pg.wait_for_timeout(250)
                        vis_rows = await pg.locator(".symlist > *:visible").count()
                        assert 0 < vis_rows <= total_rows, f"Expected filtered symbols >0, got {vis_rows}/{total_rows}"

            if await pg.locator('.rail [data-tab="frameworks"]').count():
                await pg.click('.rail [data-tab="frameworks"]')
                await pg.click('[data-act="fw-open"] >> nth=0')
                await pg.wait_for_timeout(150)
                assert len((await pg.inner_text("#view")).strip()) > 20

            has_essay = await pg.locator('.rail [data-tab="essay"]').count() > 0
            if has_essay:
                await pg.click('.rail [data-tab="essay"]')
                await pg.click('[data-act="es-mode"][data-v="drill"]')
                await pg.click('[data-act="es-reveal"]')
                await pg.click('[data-act="es-mark"][data-r="1"]')
                await pg.wait_for_timeout(150)
                assert await pg.evaluate("Object.keys(REVISION.progress.q).some(k => k.startsWith('es:'))")

            # Flag a question, then test Settings resets
            await pg.click('.rail [data-tab="practice"]')
            await pg.wait_for_selector("#view article.q", timeout=2000)
            await pg.click('#view article.q [data-act="flag"] >> nth=0')
            await pg.wait_for_timeout(100)
            assert await pg.evaluate("Object.values(REVISION.progress.q).some(r => r.f)")

            await pg.click('.rail [data-act="settings"]')
            await pg.wait_for_selector("#ovSet.on", timeout=2000)
            assert await pg.locator("#setBody .setrow").count() >= 3

            # Double-tap reset flags
            await pg.click('[data-act="reset-one"][data-k="flags"]')
            assert await pg.evaluate("Object.values(REVISION.progress.q).some(r => r.f)"), "Flags cleared on single tap!"
            await pg.click('[data-act="reset-one"][data-k="flags"]')
            await pg.wait_for_timeout(150)
            assert not await pg.evaluate("Object.values(REVISION.progress.q).some(r => r.f)"), "Flags not cleared on second tap"

            if has_essay and await pg.locator('[data-act="reset-one"][data-k="essay"]:not([disabled])').count():
                await pg.click('[data-act="reset-one"][data-k="essay"]')
                await pg.click('[data-act="reset-one"][data-k="essay"]')
                await pg.wait_for_timeout(150)
                assert not await pg.evaluate(
                    "Object.entries(REVISION.progress.q).some(([k, v]) => k.startsWith('es:') && v.k != null)"
                ), "Essay drill mark not cleared"

            await pg.keyboard.press("Escape")
            await ctx.close()

            # 2. Phone bottom nav + More sheet
            ctx2 = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            await ctx2.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            m = await ctx2.new_page()
            await route_fonts(m)
            m.on("pageerror", lambda e: errs.append(f"mobile: {e}"))
            await m.goto(url)
            await m.wait_for_timeout(400)

            bnav_count = await m.locator(".bnav button").count()
            assert bnav_count >= 4, f"Expected >= 4 bottom nav buttons, got {bnav_count}"
            await m.click('.bnav [data-act="more"]')
            await m.wait_for_selector("#ovMore.on", timeout=2000)
            more_tabs = m.locator("#ovMore [data-tab]")
            assert await more_tabs.count() > 0, "Expected tabs inside #ovMore"
            target_tab = await more_tabs.first.get_attribute("data-tab")
            await more_tabs.first.click()
            await m.wait_for_timeout(200)
            assert await m.evaluate("document.body.dataset.view") == target_tab, "More sheet tab did not navigate"
            await ctx2.close()

            assert not errs, f"Page errors: {errs}"
            print(f"PASS t_31b ({app.name})")
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

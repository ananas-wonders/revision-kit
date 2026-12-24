"""Tests for plan 09 C5 — Labs Exam (mock settings/runner/results, cram, papers, essay, frameworks)."""
import asyncio
import re
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402


async def _no_overflow(page, label: str) -> None:
    res = await page.evaluate(
        "() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})"
    )
    assert res["sw"] <= res["iw"], f"Horizontal overflow ({label}): scrollWidth={res['sw']} > innerWidth={res['iw']}"


async def _wait_save(page) -> None:
    await page.wait_for_timeout(260)


async def run_checks(base: str, app_name: str, check_hidden_doors_dir: Path | None = None) -> None:
    from playwright.async_api import async_playwright

    errs = []

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            # --- 0. Probe course capabilities ---
            ctx0 = await browser.new_context(viewport={"width": 375, "height": 812})
            await ctx0.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            p0 = await ctx0.new_page()
            await route_fonts(p0)
            p0.on("pageerror", lambda e: errs.append(f"probe: {e}"))
            await p0.goto(f"{base}/index.html?labs=1#mock", wait_until="domcontentloaded")
            await p0.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")

            info = await p0.evaluate("""() => {
              const c = window.REVISION.course;
              const secs = Array.isArray(c.sections) ? c.sections : [];
              const qs = Array.isArray(c.questions) ? c.questions : [];
              const hasNotes = !!(c.notes && Object.keys(c.notes).length);
              if (!secs.length || !hasNotes || qs.length < 3) return null;

              const papersRaw = Array.isArray(c.papers) ? c.papers : (c.papers && Array.isArray(c.papers.items) ? c.papers.items : []);
              const papers = papersRaw.filter(x => x && x.id && Array.isArray(x.qs) && x.qs.some(id => qs.some(q => q.id === id)));
              const fwRaw = Array.isArray(c.frameworks) ? c.frameworks : (c.frameworks && Array.isArray(c.frameworks.items) ? c.frameworks.items : []);
              const frameworks = fwRaw.filter(x => x && x.id);
              const ess = c.essay || null;
              const eprompts = ess && Array.isArray(ess.prompts) ? ess.prompts : [];
              const hasEssay = !!(ess && (eprompts.length || (ess.blueprint && ess.blueprint.length) || (ess.verbs && ess.verbs.length) || (ess.mistakes && ess.mistakes.length) || (ess.routine && ess.routine.length) || (ess.rubric && ess.rubric.length)));
              const formRaw = Array.isArray(c.formulas) ? c.formulas : (c.formulas && Array.isArray(c.formulas.items) ? c.formulas.items : []);
              const cards = Array.isArray(c.cards) ? c.cards : [];
              const mcqs = qs.filter(q => (q.type === 'mcq' || q.type === 'tf') && q.sec && secs.some(s => s.id === q.sec));
              const sampleMcq = mcqs[0] || qs.find(q => q.type === 'mcq' || q.type === 'tf');
              return {
                code: c.code || '',
                chCount: (c.chapters || []).length,
                qCount: qs.length,
                hasPapers: papers.length > 0,
                papersCount: papers.length,
                hasFrameworks: frameworks.length > 0,
                hasEssay,
                promptsCount: eprompts.length,
                formulasCount: formRaw.length,
                cardsCount: cards.length,
                hasDup: qs.some(q => q.dup),
                hasWritten: qs.some(q => q.type === 'short' || q.type === 'essay'),
                sampleMcqId: sampleMcq ? sampleMcq.id : null,
                sampleWrongOi: sampleMcq ? (sampleMcq.type === 'tf' ? (sampleMcq.a ? 1 : 0) : (sampleMcq.a === 0 ? 1 : 0)) : 0,
              };
            }""")
            await ctx0.close()

            if not info:
                raise SkipTest("Course lacks sections, notes, or >= 3 questions")

            # --- 1. Mobile (375px & 320px): Exam hub doors, Mock settings, 3-Q Mock flow ---
            ctx_m = await browser.new_context(viewport={"width": 375, "height": 812}, has_touch=True)
            await ctx_m.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg_m = await ctx_m.new_page()
            await route_fonts(pg_m)
            pg_m.on("pageerror", lambda e: errs.append(f"mobile: {e}"))

            await pg_m.goto(f"{base}/index.html?labs=1#mock", wait_until="domcontentloaded")
            await pg_m.wait_for_selector(".exam-page .examdoor")
            await _no_overflow(pg_m, "375 exam hub")

            doors_state = await pg_m.evaluate("""() => ({
              papers: !!document.querySelector('[data-act="labs-exam-sub"][data-sub="papers"]'),
              essay: !!document.querySelector('[data-act="labs-exam-sub"][data-sub="essay"]'),
              frameworks: !!document.querySelector('[data-act="labs-exam-sub"][data-sub="frameworks"]'),
              cram: !!document.querySelector('[data-act="labs-exam-sub"][data-sub="cram"]'),
              labsExamBody: document.body.classList.contains('labs-exam'),
            })""")
            assert doors_state["labsExamBody"], f"Expected body.labs-exam: {doors_state}"
            assert doors_state["papers"] == info["hasPapers"], f"Papers door mismatch: {doors_state} vs {info}"
            assert doors_state["essay"] == info["hasEssay"], f"Essay door mismatch: {doors_state} vs {info}"
            assert doors_state["frameworks"] == info["hasFrameworks"], f"Frameworks door mismatch: {doors_state} vs {info}"

            # Check 320px exam hub width
            await pg_m.set_viewport_size({"width": 320, "height": 568})
            await pg_m.wait_for_timeout(60)
            await _no_overflow(pg_m, "320 exam hub")
            await pg_m.set_viewport_size({"width": 375, "height": 812})

            # Configure a 3-question untimed mock (options sit behind the hub's Options control)
            await pg_m.click('[data-act="labs-mk-opts"]')
            await pg_m.wait_for_selector("#ovMkOpt.on #mkOptBody .exam-setup")
            sheet = await pg_m.evaluate("""() => {
              const b = document.getElementById('mkOptBody'), r = b.getBoundingClientRect();
              const foot = b.querySelector('.sheet-foot .btn.pri');
              return {
                title: b.querySelector('.sheet-h h2').textContent.trim(),
                close: !!b.querySelector('.sheet-h [data-act="close"]'),
                start: foot ? foot.textContent.trim() : null,
                dupHeading: Array.from(b.querySelectorAll('h2')).some(h => h.textContent.trim() === 'Mock exam'),
                inlineCard: !!document.querySelector('.exam-page .exam-setup'),
                bottom: Math.round(r.bottom), vh: innerHeight,
              };
            }""")
            assert sheet["title"] == "Mock options" and sheet["close"], f"Options sheet header: {sheet}"
            assert sheet["start"] and sheet["start"].startswith("Start the mock"), f"Sticky start missing: {sheet}"
            assert not sheet["dupHeading"] and not sheet["inlineCard"], f"Options must not render a separate Mock exam card: {sheet}"
            assert abs(sheet["bottom"] - sheet["vh"]) <= 2, f"Options sheet must be anchored to the bottom: {sheet}"
            await pg_m.click('[data-act="labs-mk-n"][data-v="custom"]')
            await pg_m.fill('[data-act="labs-mk-n-custom"]', "3")
            await pg_m.dispatch_event('[data-act="labs-mk-n-custom"]', "change")
            await pg_m.click('[data-act="labs-mk-time"][data-v="none"]')
            if info["hasDup"]:
                await pg_m.click('[data-act="labs-mk-dup"]')
                await pg_m.click('[data-act="labs-mk-dup"]')
            if info["hasWritten"]:
                # Include written answers when course has them, verify toggle works
                await pg_m.click('[data-act="labs-mk-w"][data-v="1"]')
                await pg_m.click('[data-act="labs-mk-w"][data-v="0"]')

            start_txt = await pg_m.text_content('.examdoor:has([data-act="labs-mk-start"]) h2')
            assert "3-question" in (start_txt or ""), f"Expected 3-question start label, got: {start_txt}"
            meta_txt = await pg_m.text_content('.examdoor .edm .mono')
            assert meta_txt.strip() == "Untimed · 3 questions", f"Mock meta line must reflect options immediately: {meta_txt!r}"

            # Close button dismisses the sheet; reopening works; then start from the sticky button
            await pg_m.click('#mkOptBody [data-act="close"]')
            await pg_m.wait_for_selector("#ovMkOpt:not(.on)", state="attached")
            await pg_m.click('[data-act="labs-mk-opts"]')
            await pg_m.wait_for_selector("#ovMkOpt.on")
            await pg_m.click('#mkOptBody [data-act="labs-mk-start"]')
            await pg_m.wait_for_selector(".mock-page .mockbar")
            await _no_overflow(pg_m, "375 active mock")

            # Active mock must NOT reveal immediate feedback and must allow picking / flagging / grid jump
            active_chk = await pg_m.evaluate("""() => ({
              mockBody: document.body.classList.contains('labs-mock'),
              hasTimer: !!document.getElementById('labs-mk-timer'),
              hasFeedback: !!document.querySelector('#labs-mk-qwrap .qfb'),
              qid: document.getElementById('labs-mk-qwrap')?.dataset.qid || null,
              idsLen: REVISION._core.U().mock?.ids?.length || 0,
            })""")
            assert active_chk["mockBody"] and active_chk["hasTimer"], f"Active mock chrome missing: {active_chk}"
            assert not active_chk["hasFeedback"], "Active mock must not show feedback before finish"
            assert active_chk["idsLen"] == 3, f"Expected 3 mock questions, got {active_chk['idsLen']}"

            # Answer all 3 questions cleanly using DOM interactions across types
            async def answer_current_mock_q():
                qtype = await pg_m.evaluate("""() => {
                  const id = document.getElementById('labs-mk-qwrap')?.dataset.qid;
                  const q = REVISION.course.questions.find(x => x.id === id);
                  return q ? q.type : null;
                }""")
                if qtype in ("mcq", "tf"):
                    await pg_m.click('#labs-mk-qwrap .opt')
                elif qtype == "multi":
                    await pg_m.click('#labs-mk-qwrap .opt')
                elif qtype in ("num", "cloze"):
                    inputs = pg_m.locator('#labs-mk-qwrap input.qfield')
                    cnt = await inputs.count()
                    for idx in range(cnt):
                        await inputs.nth(idx).fill("1")
                elif qtype == "match":
                    selects = pg_m.locator('#labs-mk-qwrap select.qfield')
                    cnt = await selects.count()
                    for idx in range(cnt):
                        await selects.nth(idx).select_option(index=1)
                elif qtype in ("short", "essay"):
                    await pg_m.fill('#labs-mk-qwrap textarea.qfield', "Sample written response")

            await answer_current_mock_q()
            # Open Grid overlay, verify 3 items, jump to index 1, flag it, answer it
            await pg_m.click('[data-act="labs-mk-grid"]')
            await pg_m.wait_for_selector('#ovMkGrid.on [data-act="labs-mk-jump"]')
            grid_cnt = await pg_m.locator('#ovMkGrid [data-act="labs-mk-jump"]').count()
            assert grid_cnt == 3, f"Expected 3 grid buttons, got {grid_cnt}"
            await pg_m.click('#ovMkGrid [data-act="labs-mk-jump"][data-i="1"]')
            await pg_m.click('#labs-mk-qwrap [data-act="labs-flag"]')
            await answer_current_mock_q()
            await pg_m.click('.practfoot [data-act="labs-mk-step"][data-dir="1"]')
            await answer_current_mock_q()

            # Finish exam (2nd tap if any blank remains, else 1 tap)
            await pg_m.click('.mockbar [data-act="labs-mk-submit"]')
            if await pg_m.locator('.mockbar [data-act="labs-mk-submit"][data-sure="1"]').count():
                await pg_m.click('.mockbar [data-act="labs-mk-submit"]')
            await pg_m.wait_for_selector(".mkres .resulthead")
            await _wait_save(pg_m)
            await _no_overflow(pg_m, "375 mock results")

            # Verify P.mocks recorded, ring + section breakdown + review cards work
            res_chk = await pg_m.evaluate("""() => {
              const p = REVISION.progress;
              const u = REVISION._core.U();
              const secRows = Array.from(document.querySelectorAll('.mk-sec-row'));
              return {
                mockDone: !!(u.mock && u.mock.done),
                mockId: u.mock ? u.mock.id : null,
                pMocksCount: (p.mocks || []).length,
                lastMockId: p.mocks && p.mocks.length ? p.mocks[p.mocks.length - 1].id : null,
                lastMockN: p.mocks && p.mocks.length ? p.mocks[p.mocks.length - 1].n : null,
                hasRing: !!document.querySelector('.mkres .ring'),
                secRowsCount: secRows.length,
                hasOpenSecRow: secRows.some(b => b.dataset.act === 'labs-open-sec' && b.dataset.sec),
                reviewRowsCount: document.querySelectorAll('.resultlist .rrow').length,
              };
            }""")
            assert res_chk["mockDone"], f"Expected U.mock.done === true: {res_chk}"
            assert res_chk["pMocksCount"] >= 1 and res_chk["lastMockId"] == res_chk["mockId"], \
                f"Expected P.mocks entry for mock: {res_chk}"
            assert res_chk["lastMockN"] == 3, f"Expected n=3 in P.mocks: {res_chk}"
            assert res_chk["hasRing"] and res_chk["secRowsCount"] >= 1 and res_chk["reviewRowsCount"] == 3, \
                f"Results UI incomplete: {res_chk}"

            # Test Regrade button + Expand review row
            await pg_m.click('[data-act="labs-mk-regrade"]')
            await _wait_save(pg_m)
            await pg_m.click('.resultlist .rrow >> nth=0')
            assert await pg_m.locator('.resultlist .rrow-card .qcard').count() >= 1, \
                "Expanding result row should render locked review .qcard"

            # Verify per-section breakdown links into C1 Section page when any question has a section
            if res_chk["hasOpenSecRow"]:
                await pg_m.click('.mk-sec-row[data-act="labs-open-sec"] >> nth=0')
                await pg_m.wait_for_selector("body.labs-section #section-page")
                await _no_overflow(pg_m, "375 section from mock breakdown")

            # Verify Classic layout shows this mock result when Classic is on
            await pg_m.evaluate("""() => {
              const u = REVISION._core.U();
              u.tab = 'mock';
              u.classic = true;
              REVISION._core.save(true);
            }""")
            await _wait_save(pg_m)
            await pg_m.goto(f"{base}/index.html#mock", wait_until="domcontentloaded")
            await pg_m.wait_for_timeout(200)
            classic_mock = await pg_m.evaluate("""(mockId) => {
              const p = REVISION.progress;
              return {
                labsOn: document.body.classList.contains('labs-on'),
                hasClassicResult: !!document.querySelector('#view .mkres, #view .ring'),
                hasClassicStats: !!document.querySelector('#view .stats'),
                stillInP: !!(p.mocks && p.mocks.some(m => m.id === mockId)),
              };
            }""", res_chk["mockId"])
            assert not classic_mock["labsOn"] and classic_mock["hasClassicResult"] and classic_mock["stillInP"], \
                f"Mock started in Labs not visible in Classic when Labs off: {classic_mock}"

            # --- 2. Cram sheet: formulas, key ideas, traps, weak-chapter filter ---
            await pg_m.evaluate("""(info) => {
              const u = REVISION._core.U();
              u.classic = false;
              u.labsStarted = true;
              if (info.sampleMcqId) {
                const q = REVISION.course.questions.find(x => x.id === info.sampleMcqId);
                if (q) REVISION._core.record(q, info.sampleWrongOi, 0, false);
              }
              REVISION._core.save(true);
            }""", info)
            await _wait_save(pg_m)
            await pg_m.goto(f"{base}/index.html?labs=1#formulas", wait_until="domcontentloaded")
            await pg_m.wait_for_selector(".cram-page")
            await _no_overflow(pg_m, "375 cram sheet")

            cram_chk = await pg_m.evaluate("""() => ({
              formulas: document.querySelectorAll('.cf').length,
              ideas: document.querySelectorAll('.ideacard').length,
              traps: document.querySelectorAll('.trapitem').length,
              weakBtnText: document.querySelector('[data-act="labs-cram-weak"]')?.textContent || '',
            })""")
            if info["formulasCount"]:
                assert cram_chk["formulas"] > 0, f"Expected formulas on cram sheet: {cram_chk}"
            if info["cardsCount"]:
                assert cram_chk["ideas"] > 0, f"Expected key ideas on cram sheet: {cram_chk}"
            assert cram_chk["formulas"] + cram_chk["ideas"] + cram_chk["traps"] > 0, \
                f"Expected cram sheet content: {cram_chk}"

            # Activate weak-chapter filter
            await pg_m.click('[data-act="labs-cram-weak"]')
            weak_pressed = await pg_m.get_attribute('[data-act="labs-cram-weak"]', 'aria-pressed')
            assert weak_pressed == "true", "Weak chapters filter chip did not toggle active"
            await _no_overflow(pg_m, "375 cram weak filter")
            await pg_m.click('[data-act="labs-cram-ch"][data-ch="all"]')

            # --- 3. Conditional doors: Past papers, Essay drill, Frameworks ---
            if info["hasPapers"]:
                await pg_m.goto(f"{base}/index.html?labs=1#papers", wait_until="domcontentloaded")
                await pg_m.wait_for_selector(".pp-list .pp-row")
                await _no_overflow(pg_m, "375 papers list")
                await pg_m.click('[data-act="labs-pp-open"] >> nth=0')
                await pg_m.wait_for_selector(".pp-qs .qcard")
                await _no_overflow(pg_m, "375 open paper")

            if info["hasEssay"]:
                await pg_m.goto(f"{base}/index.html?labs=1#essay", wait_until="domcontentloaded")
                await pg_m.wait_for_selector(".es-parts")
                await _no_overflow(pg_m, "375 essay drill")
                if info["promptsCount"]:
                    await pg_m.click('[data-act="labs-es-mode"][data-v="prompts"]')
                    await pg_m.click('[data-act="labs-es-open"] >> nth=0')
                    await pg_m.click('[data-act="labs-es-mark"] >> nth=0')
                    await _wait_save(pg_m)
                    marked_es = await pg_m.evaluate("() => Object.keys(REVISION.progress.q || {}).some(k => k.startsWith('es:'))")
                    assert marked_es, "Expected essay prompt mark in P.q"

            if info["hasFrameworks"]:
                await pg_m.goto(f"{base}/index.html?labs=1#frameworks", wait_until="domcontentloaded")
                await pg_m.wait_for_selector(".fw-list .fw-row")
                await _no_overflow(pg_m, "375 frameworks list")
                await pg_m.click('[data-act="labs-fw-open"] >> nth=0')
                await pg_m.wait_for_selector(".fcard")

            await ctx_m.close()

            # --- 4. Desktop (1024px / 1280px / 1440px): Spine layout + Exam / Mock Results / Cram ---
            ctx_d = await browser.new_context(viewport={"width": 1280, "height": 860})
            await ctx_d.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg_d = await ctx_d.new_page()
            await route_fonts(pg_d)
            pg_d.on("pageerror", lambda e: errs.append(f"desktop: {e}"))

            await pg_d.goto(f"{base}/index.html?labs=1#mock", wait_until="domcontentloaded")
            await pg_d.wait_for_selector(".exam-page #labs-mk-start, #spine")
            await pg_d.wait_for_selector("#spine")
            await _no_overflow(pg_d, "1280 exam hub")

            await pg_d.set_viewport_size({"width": 1024, "height": 768})
            await pg_d.wait_for_timeout(60)
            await _no_overflow(pg_d, "1024 exam hub")

            await pg_d.set_viewport_size({"width": 1440, "height": 900})
            await pg_d.wait_for_timeout(60)
            await _no_overflow(pg_d, "1440 exam hub")

            # Start a short mock on desktop as well and check 1024/1440 widths
            await pg_d.click('[data-act="labs-mk-opts"]')
            inl = await pg_d.evaluate("""() => {
              const door = document.querySelector('.examdoor:has([data-act="labs-mk-start"])');
              const f = door.querySelector('.exam-setup'), edf = door.querySelector('.edf');
              return {
                inside: !!f, below: f ? f.getBoundingClientRect().top >= edf.getBoundingClientRect().bottom - 1 : false,
                dupHeading: !!(f && f.querySelector('h2')), sheet: !!document.querySelector('#ovMkOpt.on'),
                standalone: !!document.querySelector('.exam-page > .page-in > .exam-setup'),
              };
            }""")
            assert inl["inside"] and inl["below"] and not inl["dupHeading"] and not inl["sheet"] and not inl["standalone"], f"Desktop options must expand inline under the mock card: {inl}"
            await pg_d.click('[data-act="labs-mk-n"][data-v="custom"]')
            await pg_d.fill('[data-act="labs-mk-n-custom"]', "3")
            await pg_d.dispatch_event('[data-act="labs-mk-n-custom"]', "change")
            await pg_d.click('[data-act="labs-mk-time"][data-v="none"]')
            await pg_d.click('[data-act="labs-mk-start"]')
            await pg_d.wait_for_selector(".mock-page .mockbar")
            await _no_overflow(pg_d, "1440 active mock")
            await pg_d.set_viewport_size({"width": 1024, "height": 768})
            await pg_d.wait_for_timeout(60)
            await _no_overflow(pg_d, "1024 active mock")

            # Cram sheet desktop overflow check
            await pg_d.goto(f"{base}/index.html?labs=1#formulas", wait_until="domcontentloaded")
            await pg_d.wait_for_selector(".cram-page")
            await _no_overflow(pg_d, "1024 cram sheet")
            await pg_d.set_viewport_size({"width": 1440, "height": 900})
            await pg_d.wait_for_timeout(60)
            await _no_overflow(pg_d, "1440 cram sheet")

            await ctx_d.close()

            # --- 5. Missing optional doors check on isolated mutated copy ---
            if check_hidden_doors_dir is not None:
                cfile = check_hidden_doors_dir / "course" / "course.js"
                if cfile.exists():
                    raw = cfile.read_text(encoding="utf-8")
                    patched = raw + "\n;(function(){if(window.COURSE){delete window.COURSE.papers;delete window.COURSE.frameworks;window.COURSE.essay=null;}})();\n"
                    cfile.write_text(patched, encoding="utf-8")
                    with http_server(check_hidden_doors_dir) as (_p2, base2):
                        ctx_h = await browser.new_context(viewport={"width": 375, "height": 812})
                        await ctx_h.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                        pg_h = await ctx_h.new_page()
                        await route_fonts(pg_h)
                        pg_h.on("pageerror", lambda e: errs.append(f"hidden-doors: {e}"))
                        await pg_h.goto(f"{base2}/index.html?labs=1#mock", wait_until="domcontentloaded")
                        await pg_h.wait_for_selector(".exam-page")
                        hidden_doors = await pg_h.evaluate("""() => ({
                          papers: document.querySelectorAll('[data-act="labs-exam-sub"][data-sub="papers"]').length,
                          essay: document.querySelectorAll('[data-act="labs-exam-sub"][data-sub="essay"]').length,
                          frameworks: document.querySelectorAll('[data-act="labs-exam-sub"][data-sub="frameworks"]').length,
                          cram: document.querySelectorAll('.examdoor [data-act="labs-exam-sub"][data-sub="cram"]').length,
                        })""")
                        assert hidden_doors["papers"] == 0, f"Papers door should be hidden when missing: {hidden_doors}"
                        assert hidden_doors["essay"] == 0, f"Essay door should be hidden when missing: {hidden_doors}"
                        assert hidden_doors["frameworks"] == 0, f"Frameworks door should be hidden when missing: {hidden_doors}"
                        assert hidden_doors["cram"] == 1, f"Cram door should remain visible: {hidden_doors}"
                        await ctx_h.close()

            assert not errs, f"Page errors: {errs}"
            print(f"PASS t_labs_c5 ({app_name})")
        finally:
            await browser.close()


async def main(argv) -> None:
    app = resolve_app(argv)
    with copy_app(app) as tmp:
        with copy_app(app) as tmp_hidden:
            with http_server(tmp) as (_port, base):
                await run_checks(base, app.name, check_hidden_doors_dir=tmp_hidden)


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv))
    except SkipTest as sk:
        print(f"SKIP t_labs_c5: {sk}")

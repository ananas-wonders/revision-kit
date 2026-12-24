"""Tests for plan 09 C1 — Labs Section page (phone-first)."""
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
            # --- 1. Labs ON at 375x812 ---
            ctx = await browser.new_context(viewport={"width": 375, "height": 812})
            await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            page = await ctx.new_page()
            await route_fonts(page)
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            await page.goto(f"{base}/index.html?labs=1#notes", wait_until="domcontentloaded")
            await page.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")

            picked = await page.evaluate("""() => {
              const c = window.REVISION.course;
              const secs = Array.isArray(c.sections) ? c.sections : [];
              const qm = Object.create(null);
              (c.questions || []).forEach(q => { qm[q.id] = q; });
              const target = secs.find(s => Array.isArray(s.checks) && s.checks.some(id => qm[id] && (qm[id].type === 'mcq' || qm[id].type === 'tf')))
                || secs.find(s => Array.isArray(s.checks) && s.checks.length > 0);
              if (!target) return null;
              const qlist = target.checks.map(id => qm[id]).filter(Boolean);
              const mq = qlist.find(q => q.type === 'mcq' || q.type === 'tf') || null;
              const rightOi = mq ? (mq.type === 'tf' ? (mq.a ? 0 : 1) : mq.a) : null;
              const wrongOi = mq ? (mq.type === 'tf' ? (mq.a ? 1 : 0) : (mq.a === 0 ? 1 : 0)) : null;
              const hasCard = (c.cards || []).some(k => k.sec === target.id);
              return {
                sec: target.id,
                ch: target.ch,
                hasLede: !!target.lede,
                beatCount: Array.isArray(target.beats) ? target.beats.length : 0,
                checksLen: target.checks.length,
                qid: mq ? mq.id : null,
                rightOi,
                wrongOi,
                hasCard
              };
            }""")

            if not picked:
                raise SkipTest("Course has no sections with inline checks")

            sec_url = f"{base}/index.html?labs=1#notes/{picked['ch']}/s-{picked['sec']}"
            page = await ctx.new_page()
            await route_fonts(page)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            await page.goto(sec_url, wait_until="domcontentloaded")
            await page.wait_for_selector("#section-page .qcard")

            layout = await page.evaluate("""() => {
              return {
                labsClass: document.body.classList.contains('labs-section'),
                hasHead: !!document.querySelector('.sechead .progress3'),
                hasLede: !!document.querySelector('.section-hero .lede'),
                beats: document.querySelectorAll('.beat').length,
                qcards: document.querySelectorAll('#section-page .qcard[data-qid]').length,
                qcheckClass: document.querySelectorAll('#section-page .qcheckb').length,
                hash: location.hash
              };
            }""")

            assert layout["labsClass"], "Expected body.labs-section when Labs ON on notes view"
            assert layout["hasHead"], "Expected sticky .sechead with .progress3"
            if picked["hasLede"]:
                assert layout["hasLede"], "Expected .section-hero .lede"
            if picked["beatCount"]:
                assert layout["beats"] == picked["beatCount"], f"Expected {picked['beatCount']} beats, got {layout['beats']}"
            else:
                assert layout["beats"] >= 1, "Expected fallback beat rendering"
            assert layout["qcards"] == picked["checksLen"], f"Expected {picked['checksLen']} inline checks, got {layout['qcards']}"
            assert layout["qcheckClass"] == 0, "Classic .qcheckb buttons must not appear in Labs section page"

            # Answer inline check: wrong first -> peek opens -> retry -> right -> recorded in P().q
            if picked["qid"]:
                qid = picked["qid"]
                hash_before = await page.evaluate("() => location.hash")

                await page.locator(f'.qcard[data-qid="{qid}"] .opt[data-oi="{picked["wrongOi"]}"]:visible').first.click()
                await page.wait_for_timeout(250)

                wrong_collapsed = await page.evaluate("""(qid) => {
                  const card = document.querySelector('.qcard[data-qid="' + qid + '"]');
                  return !!(card && card.querySelector('.peek [data-act="labs-peek"]'));
                }""", qid)
                if wrong_collapsed:
                    await page.locator(f'.qcard[data-qid="{qid}"] .peek [data-act="labs-peek"]:visible').first.click()
                    await page.wait_for_timeout(150)

                wrong_state = await page.evaluate("""(qid) => {
                  const card = document.querySelector('.qcard[data-qid="' + qid + '"]');
                  const peek = card ? card.querySelector('.peek.open') : null;
                  const p = window.REVISION._core.P();
                  return {
                    isWrong: !!(card && card.classList.contains('no')),
                    hasPeekOpen: !!peek,
                    hasPeekJump: !!(peek && peek.querySelector('[data-act="labs-jump-beat"], [data-act="labs-open-sec"]')),
                    hash: location.hash,
                    r: p.q && p.q[qid] ? p.q[qid].r : null
                  };
                }""", qid)

                assert wrong_state["isWrong"], "Wrong option did not mark card .no"
                assert wrong_state["hasPeekOpen"] and wrong_state["hasPeekJump"], "Wrong answer did not open beat peek with jump link"
                assert wrong_state["hash"] == hash_before, "Answering inline check navigated away"
                assert wrong_state["r"] == 0, f"Expected P().q['{qid}'].r == 0, got {wrong_state['r']}"

                # Retry and answer right
                await page.locator(f'.qcard[data-qid="{qid}"] [data-act="labs-retry"]:visible').first.click()
                await page.wait_for_timeout(120)   # the card re-renders after retry
                await page.locator(f'.qcard[data-qid="{qid}"] .opt[data-oi="{picked["rightOi"]}"]:visible').first.click()
                await page.wait_for_timeout(250)

                right_state = await page.evaluate("""(qid) => {
                  const card = document.querySelector('.qcard[data-qid="' + qid + '"]');
                  const p = window.REVISION._core.P();
                  return {
                    isRight: !!(card && card.classList.contains('ok')),
                    hasPeek: !!(card && card.querySelector('.peek')),
                    hash: location.hash,
                    r: p.q && p.q[qid] ? p.q[qid].r : null
                  };
                }""", qid)

                assert right_state["isRight"], "Right option did not mark card .ok"
                assert not right_state["hasPeek"], "Right answer should not show peek"
                assert right_state["hash"] == hash_before, "Right answer navigated away"
                assert right_state["r"] == 1, f"Expected P().q['{qid}'].r == 1, got {right_state['r']}"

            # Keep card reveal & rate if present
            if picked["hasCard"]:
                await page.click('.kcard [data-act="labs-krev"]')
                # Stack (phones) keeps Knew it / Not yet below the card; Grid keeps them on the flipped card
                await page.locator('[data-act="labs-krate"][data-k="1"] >> visible=true').first.click()
                await page.wait_for_timeout(250)
                k_ok = await page.evaluate("""() => {
                  const el = document.querySelector('.kcard');
                  const cid = el && el.dataset.cid;
                  const p = window.REVISION._core.P();
                  return !!(cid && p.cards && p.cards[cid] && p.cards[cid].k === 1);
                }""")
                assert k_ok, "Keep card rating was not recorded in P().cards"

            # Done reading -> sets P().seen[sec]
            if await page.locator('[data-act="labs-done"]').count():
                await page.locator('[data-act="labs-done"]').first.click()   # locator re-resolves after re-renders
                await page.wait_for_timeout(250)
            seen_ok = await page.evaluate("""(sec) => {
              const p = window.REVISION._core.P();
              return !!(p.seen && p.seen[sec] && window.REVISION.marks.seen(sec) && document.querySelector('#done-block.isseen'));
            }""", picked["sec"])
            assert seen_ok, "Done reading did not record P().seen[sec] and update marks"

            # Revisit shows persisted inline check result and seen state
            await page.reload(wait_until="domcontentloaded")
            await page.wait_for_selector("#section-page .qcard")
            revisit = await page.evaluate("""(qid) => {
              const card = qid ? document.querySelector('.qcard[data-qid="' + qid + '"]') : null;
              const u = window.REVISION._core.U();
              return {
                isRight: !!(card && card.classList.contains('ok')),
                isSeen: !!document.querySelector('#done-block.isseen'),
                resumeSec: u.resume ? u.resume.sec : null
              };
            }""", picked["qid"])
            if picked["qid"]:
                assert revisit["isRight"], "Revisit did not preserve inline check result"
            assert revisit["isSeen"], "Revisit did not preserve seen status"
            assert revisit["resumeSec"] == picked["sec"], f"Expected U.resume.sec == {picked['sec']}, got {revisit['resumeSec']}"

            # #s/<sec> hash support
            await page.goto(f"{base}/index.html?labs=1#s/{picked['sec']}", wait_until="domcontentloaded")
            await page.wait_for_selector("#section-page")
            s_sec = await page.evaluate("() => document.getElementById('section-page').dataset.sec")
            assert s_sec == picked["sec"], f"Expected #s/{picked['sec']} to render section {picked['sec']}, got {s_sec}"

            # Classic bottom bar leaves section page cleanly
            await page.click('.bnav [data-tab="home"]')
            await page.wait_for_timeout(150)
            left_sec = await page.evaluate("() => !document.body.classList.contains('labs-section') && document.body.dataset.view === 'home'")
            assert left_sec, "Bottom bar Home click did not leave section page cleanly"

            # --- 2. 320 px narrow phone check: zero horizontal overflow ---
            await page.set_viewport_size({"width": 320, "height": 640})
            await page.goto(sec_url, wait_until="domcontentloaded")
            await page.wait_for_selector("#section-page .qcard")
            overflow = await page.evaluate("""() => ({
              sw: document.documentElement.scrollWidth,
              cw: document.documentElement.clientWidth
            })""")
            assert overflow["sw"] <= overflow["cw"], f"Horizontal overflow at 320px: scrollWidth={overflow['sw']} > clientWidth={overflow['cw']}"
            await ctx.close()

            # --- 3. Labs OFF -> Classic notes unchanged ---
            ctx_off = await browser.new_context(viewport={"width": 375, "height": 812})
            await ctx_off.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            page_off = await ctx_off.new_page()
            await route_fonts(page_off)
            page_off.on("pageerror", lambda err: page_errors.append(str(err)))

            await page_off.goto(f"{base}/index.html?classic=1#notes/{picked['ch']}/s-{picked['sec']}", wait_until="domcontentloaded")
            await page_off.wait_for_selector("#notesBody")
            classic = await page_off.evaluate("""() => ({
              labsClass: document.body.classList.contains('labs-section'),
              hasNotesBody: !!document.getElementById('notesBody'),
              hasSectionPage: !!document.getElementById('section-page')
            })""")
            assert not classic["labsClass"] and classic["hasNotesBody"] and not classic["hasSectionPage"], (
                f"Labs OFF should render Classic notes unchanged: {classic}"
            )
            await ctx_off.close()
        finally:
            await browser.close()

    assert not page_errors, f"Page errors encountered: {page_errors}"


def main() -> int:
    app_src = resolve_app(sys.argv, "t_labs_c1.py")
    with copy_app(app_src) as app, http_server(app) as (_port, base):
        try:
            asyncio.run(run_checks(base))
        except SkipTest as ex:
            print(f"SKIP {ex}")
            return 0
    print("PASS t_labs_c1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

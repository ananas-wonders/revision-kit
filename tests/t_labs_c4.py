"""Tests for plan 09 C4 — Labs Practise (three doors, filter sheet, swipe/keys, #q links)."""
import asyncio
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


async def run_checks(base: str, app_name: str) -> None:
    from playwright.async_api import async_playwright

    errs = []

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            # --- 0. Guard & inspect course suitability ---
            ctx0 = await browser.new_context(viewport={"width": 375, "height": 812})
            await ctx0.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            p0 = await ctx0.new_page()
            await route_fonts(p0)
            p0.on("pageerror", lambda e: errs.append(f"probe: {e}"))
            await p0.goto(f"{base}/index.html?labs=1#practice", wait_until="domcontentloaded")
            await p0.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")

            info = await p0.evaluate("""() => {
              const c = window.REVISION.course;
              const secs = Array.isArray(c.sections) ? c.sections : [];
              const qs = Array.isArray(c.questions) ? c.questions : [];
              const hasNotes = !!(c.notes && Object.keys(c.notes).length);
              if (!secs.length || !hasNotes || qs.length < 4) return null;

              const mcqs = qs.filter(q => q.type === 'mcq' || q.type === 'tf');
              const rightOf = q => q.type === 'tf' ? (q.a ? 0 : 1) : q.a;
              const wrongOf = q => q.type === 'tf' ? (q.a ? 1 : 0) : (q.a === 0 ? 1 : 0);

              // Pick distinct questions for shaky, likely, due, and another section to force weakest new
              const qShaky = mcqs[0] || qs[0];
              const qLikely = mcqs[1] || qs[1];
              const qDue = qs.find(q => q.id !== qShaky.id && q.id !== qLikely.id);
              const targetSec = secs.find(s => qs.some(q => q.sec === s.id && (q.type === 'mcq' || q.type === 'tf'))) || secs[0];
              const otherSec = secs.find(s => s.id !== targetSec.id && qs.some(q => q.sec === s.id && q.id !== qShaky.id && q.id !== qLikely.id && q.id !== qDue.id));
              const qNewInOther = otherSec
                ? qs.find(q => q.sec === otherSec.id && q.id !== qShaky.id && q.id !== qLikely.id && q.id !== qDue.id)
                : null;
              // Prefer picking a sec-grouped mistake in otherSec so otherSec has lowest accuracy for weakest-new
              const qSeedWrongOther = otherSec
                ? (qs.find(q => q.sec === otherSec.id && q.id !== qNewInOther?.id && q.id !== qShaky.id && q.id !== qLikely.id && q.id !== qDue.id) || qShaky)
                : qShaky;

              const allTargetSecMcq = mcqs.find(q => q.sec === targetSec.id) || qShaky;
              return {
                chCount: (c.chapters || []).length,
                firstCh: (c.chapters && c.chapters[0] && c.chapters[0].id) || null,
                qCount: qs.length,
                targetSec: targetSec.id,
                otherSec: otherSec ? otherSec.id : null,
                qShaky: qShaky.id,
                qLikely: qLikely.id,
                qDue: qDue.id,
                qNewOther: qNewInOther ? qNewInOther.id : null,
                qWrongOther: qSeedWrongOther.id,
                interactiveId: allTargetSecMcq.id,
                rightOi: rightOf(allTargetSecMcq),
                wrongOi: wrongOf(allTargetSecMcq),
                secCheckTarget: secs.find(s => Array.isArray(s.checks) && s.checks.some(id => qs.some(q => q.id === id && (q.type === 'mcq' || q.type === 'tf'))))
                  ? (() => {
                      const s = secs.find(s => Array.isArray(s.checks) && s.checks.some(id => qs.some(q => q.id === id && (q.type === 'mcq' || q.type === 'tf'))));
                      const cid = s.checks.find(id => qs.some(q => q.id === id && (q.type === 'mcq' || q.type === 'tf')));
                      const cq = qs.find(q => q.id === cid);
                      return { sec: s.id, qid: cq.id, rightOi: rightOf(cq), checks: s.checks };
                    })()
                  : null
              };
            }""")
            await ctx0.close()

            if not info:
                raise SkipTest("Course lacks sections, notes, or >= 4 questions")

            # --- 1. Fresh state: Continue populated, Weak spots & Mistakes empty states ---
            ctx_m = await browser.new_context(viewport={"width": 375, "height": 812}, has_touch=True)
            await ctx_m.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg_m = await ctx_m.new_page()
            await route_fonts(pg_m)
            pg_m.on("pageerror", lambda e: errs.append(f"mobile: {e}"))

            await pg_m.goto(f"{base}/index.html?labs=1#practice", wait_until="domcontentloaded")
            await pg_m.wait_for_selector(".pract-page .doors")

            fresh = await pg_m.evaluate("""() => {
              const doors = Array.from(document.querySelectorAll('.doors .door')).map(b => ({
                door: b.dataset.door,
                on: b.getAttribute('aria-pressed') === 'true',
                pressed: b.getAttribute('aria-pressed'),
                cnt: Number((b.querySelector('.dn')?.textContent || '-1').replace(/,/g, ''))
              }));
              const det = document.querySelector('.qdetails');
              const sumText = det ? (det.querySelector('summary')?.textContent || '').trim() : '';
              return {
                hasPracticeBody: document.body.classList.contains('labs-practice'),
                viewAttr: document.body.dataset.view,
                hasBnav: !!document.querySelector('.bnav .bnind'),
                hasQcard: !!document.querySelector('#labs-pract-qwrap .qcard'),
                detailsCollapsed: det ? !det.open : false,
                detailsLine: sumText,
                doors
              };
            }""")
            assert fresh["hasPracticeBody"] and fresh["viewAttr"] == "practice", f"Expected labs-practice state: {fresh}"
            assert fresh["hasBnav"] and fresh["hasQcard"], f"Missing Labs chrome or question card: {fresh}"
            assert fresh["detailsCollapsed"] and len(fresh["detailsLine"]) > 3, f"Metadata must collapse behind one summary line: {fresh}"
            door_map = {d["door"]: d for d in fresh["doors"]}
            assert door_map["continue"]["on"] and door_map["continue"]["cnt"] > 0, f"Continue door empty on fresh course: {door_map}"
            assert door_map["weak"]["cnt"] == 0 and door_map["mistakes"]["cnt"] == 0, f"Expected 0 weak/mistakes initially: {door_map}"

            # Weak spots & Mistakes empty states
            await pg_m.click('.door[data-door="weak"]')
            assert await pg_m.locator('.pract-empty').is_visible(), "Expected empty state message in Weak spots"
            await pg_m.click('.door[data-door="mistakes"]')
            assert await pg_m.locator('.pract-empty').is_visible(), "Expected empty state message in Mistakes"
            await pg_m.click('.door[data-door="continue"]')

            # --- 2. Seeded P state: Queue order shaky -> likely -> due -> weakest new, + Weak spots & Mistakes populated ---
            await pg_m.evaluate("""(inf) => {
              const core = REVISION._core;
              const p = core.P();
              const u = core.U();
              u.back = true;
              const now = core.now();
              const DAY = 86400000;
              p.sess = 3;
              p.q = {};
              // Shaky
              p.q[inf.qShaky] = { n: 2, c: 0, r: 0, k: 0, t: now - 3 * DAY, s: 2, v: 0 };
              // Likely (previous session so ordered cleanly)
              p.q[inf.qLikely] = { n: 1, c: 1, r: 1, k: 1, l: 1, lt: now - 2 * DAY, t: now - 2 * DAY, s: 2, v: 0 };
              // Due (solid k=2 older than 7 days -> due under u.back=true)
              p.q[inf.qDue] = { n: 2, c: 2, r: 1, k: 2, t: now - 14 * DAY, s: 1, v: 0 };
              // Make otherSec the weakest section if it exists and differs from shaky/likely/due
              if (inf.qWrongOther && inf.qWrongOther !== inf.qShaky && inf.qWrongOther !== inf.qLikely && inf.qWrongOther !== inf.qDue) {
                p.q[inf.qWrongOther] = { n: 3, c: 0, r: 0, k: 0, t: now - 5 * DAY, s: 2, v: 0 };
              }
              core.save(true);
            }""", info)
            await _wait_save(pg_m)
            await pg_m.goto(f"{base}/index.html?labs=1#practice", wait_until="domcontentloaded")
            await pg_m.wait_for_selector(".pract-page .doors")

            seeded = await pg_m.evaluate("""() => ({
              contCnt: Number((document.querySelector('.door[data-door="continue"] .dn')?.textContent || '0').replace(/,/g, '')),
              weakCnt: Number((document.querySelector('.door[data-door="weak"] .dn')?.textContent || '0').replace(/,/g, '')),
              mistCnt: Number((document.querySelector('.door[data-door="mistakes"] .dn')?.textContent || '0').replace(/,/g, '')),
              firstQ: document.querySelector('#labs-pract-qwrap')?.dataset.qid,
              firstReason: (document.querySelector('#labs-pract-qwrap')?.dataset.reason || '').trim()
            })""")
            assert seeded["contCnt"] >= 4 and seeded["weakCnt"] >= 1 and seeded["mistCnt"] >= 1, f"Seeded doors failed: {seeded}"
            assert seeded["firstReason"] == "Shaky", f"Expected Shaky first in Continue queue, got: {seeded}"

            # Walk first cards via Next button and verify shaky -> likely -> due sequence
            seen_order = []
            for _ in range(min(4, seeded["contCnt"])):
                cur = await pg_m.evaluate("() => ({qid: document.querySelector('#labs-pract-qwrap')?.dataset.qid, reason: (document.querySelector('#labs-pract-qwrap')?.dataset.reason || '').trim()})")
                seen_order.append(cur)
                nxt = pg_m.locator('[data-act="labs-next-q"]')
                if await nxt.is_enabled():
                    await nxt.click()
                    await pg_m.wait_for_timeout(40)

            reasons = [x["reason"] for x in seen_order]
            # Shaky must precede Likely, Likely must precede Due, Due must precede Weakest new
            idx_of = lambda r: next((i for i, x in enumerate(reasons) if x == r), None)
            i_sh = idx_of("Shaky")
            i_lk = idx_of("Likely")
            i_du = idx_of("Due")
            assert i_sh is not None and i_lk is not None and i_du is not None, f"Missing expected tiers in Continue start: {seen_order}"
            assert i_sh < i_lk < i_du, f"Continue tier order wrong: {seen_order}"

            # Weak spots & Mistakes doors are non-empty when seeded
            await pg_m.click('.door[data-door="weak"]')
            weak_q = await pg_m.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
            assert weak_q, "Weak spots should render a question when seeded"

            await pg_m.click('.door[data-door="mistakes"]')
            mist_q = await pg_m.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
            assert mist_q, "Mistakes should render a question when seeded"
            await pg_m.click('.door[data-door="continue"]')

            # --- 3. Inline filter bar (anchored popover / bottom sheet on phones) & Classic Scope respect ---
            before_cnt = await pg_m.evaluate("() => Number((document.querySelector('.door[data-door=\"continue\"] .dn')?.textContent || '0').replace(/,/g, ''))")
            assert await pg_m.locator('#ovFilt.labs-filtsheet').count() == 0, "Old filter sheet must not exist in the new layout"
            await pg_m.click('.fbtn[data-kind="secs"]')
            await pg_m.wait_for_selector(".fpop")
            await _no_overflow(pg_m, "375 filter popover")
            await pg_m.click('.fpop [data-act="labs-f-none"]')
            await pg_m.click(f'.fpop input[data-act="labs-f-item"][data-key="sec:{info["targetSec"]}"]')
            await pg_m.wait_for_function("(b) => Number((document.querySelector('.door[data-door=\"continue\"] .dn')?.textContent || '0').replace(/,/g, '')) < b", arg=before_cnt)
            after_cnt = await pg_m.evaluate("() => Number((document.querySelector('.door[data-door=\"continue\"] .dn')?.textContent || '0').replace(/,/g, ''))")
            assert 0 < after_cnt < before_cnt, f"Section filter did not narrow queue cleanly: before={before_cnt}, after={after_cnt}"
            btn_label = await pg_m.inner_text('.fbtn[data-kind="secs"]')
            assert btn_label.strip() and btn_label.strip() != "All sections", f"Filter button should summarise the selection: {btn_label!r}"
            await pg_m.click('.fpop [data-act="labs-f-done"]')
            await pg_m.wait_for_selector(".fpop", state="detached")

            # Clear filter and test Classic scope (U.off chapter exclusion)
            await pg_m.click('[data-act="labs-clear-filter"]')
            if info["chCount"] >= 2 and info["firstCh"]:
                scoped_cnt = await pg_m.evaluate("""(ch) => {
                  const u = REVISION._core.U();
                  u.off = [ch];
                  REVISION._core.save();
                  window.REVISION_LABS.render();
                  return Number((document.querySelector('.door[data-door="continue"] .dn')?.textContent || '0').replace(/,/g, ''));
                }""", info["firstCh"])
                assert scoped_cnt < info["qCount"], f"Classic U.off scope not respected: scoped={scoped_cnt}, total={info['qCount']}"
                await pg_m.evaluate("""() => {
                  REVISION._core.U().off = [];
                  REVISION._core.save();
                  window.REVISION_LABS.render();
                }""")

            # --- 4. Touch swipe left / right + Prev / Next (normal & reduced motion) ---
            await pg_m.wait_for_selector("#labs-pract-qwrap")
            q_before = await pg_m.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
            await pg_m.evaluate("""() => {
              const wrap = document.querySelector('#labs-pract-qwrap .qstem') || document.querySelector('#labs-pract-qwrap');
              const t0 = new Touch({ identifier: 1, target: wrap, clientX: 280, clientY: 320 });
              const t1 = new Touch({ identifier: 1, target: wrap, clientX: 110, clientY: 322 });
              wrap.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, cancelable: true, touches: [t0], targetTouches: [t0], changedTouches: [t0] }));
              wrap.dispatchEvent(new TouchEvent('touchend', { bubbles: true, cancelable: true, touches: [], targetTouches: [], changedTouches: [t1] }));
            }""")
            await pg_m.wait_for_timeout(80)
            q_after_left = await pg_m.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
            assert q_after_left != q_before, f"Touch swipe left did not advance card ({q_before} == {q_after_left})"

            await pg_m.evaluate("""() => {
              const wrap = document.querySelector('#labs-pract-qwrap .qstem') || document.querySelector('#labs-pract-qwrap');
              const t0 = new Touch({ identifier: 2, target: wrap, clientX: 90, clientY: 320 });
              const t1 = new Touch({ identifier: 2, target: wrap, clientX: 270, clientY: 322 });
              wrap.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, cancelable: true, touches: [t0], targetTouches: [t0], changedTouches: [t0] }));
              wrap.dispatchEvent(new TouchEvent('touchend', { bubbles: true, cancelable: true, touches: [], targetTouches: [], changedTouches: [t1] }));
            }""")
            await pg_m.wait_for_timeout(80)
            q_after_right = await pg_m.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
            assert q_after_right == q_before, f"Touch swipe right did not move back ({q_after_right} != {q_before})"

            # Reduced motion swipe check
            await pg_m.emulate_media(reduced_motion="reduce")
            await pg_m.evaluate("""() => {
              const wrap = document.querySelector('#labs-pract-qwrap .qstem') || document.querySelector('#labs-pract-qwrap');
              const t0 = new Touch({ identifier: 3, target: wrap, clientX: 280, clientY: 320 });
              const t1 = new Touch({ identifier: 3, target: wrap, clientX: 110, clientY: 320 });
              wrap.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, cancelable: true, touches: [t0], targetTouches: [t0], changedTouches: [t0] }));
              wrap.dispatchEvent(new TouchEvent('touchend', { bubbles: true, cancelable: true, touches: [], targetTouches: [], changedTouches: [t1] }));
            }""")
            await pg_m.wait_for_timeout(40)
            q_rm = await pg_m.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
            assert q_rm == q_after_left, "Swipe under reduced motion should still move cleanly"
            await pg_m.emulate_media(reduced_motion="no-preference")

            # Overflow at 375 and 320
            await _no_overflow(pg_m, "375 practice")
            await pg_m.set_viewport_size({"width": 320, "height": 568})
            await pg_m.wait_for_timeout(80)
            await _no_overflow(pg_m, "320 practice")
            await ctx_m.close()

            # --- 5. Desktop (1280 & 1440): keyboard arrows, Flag, I guessed, #q/<id>, stats consistency, Classic OFF ---
            ctx_d = await browser.new_context(viewport={"width": 1280, "height": 800})
            await ctx_d.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg_d = await ctx_d.new_page()
            await route_fonts(pg_d)
            pg_d.on("pageerror", lambda e: errs.append(f"desktop: {e}"))

            # Deep link #q/<id> + stats consistency on a real section check question
            target_q = info["secCheckTarget"] or {"qid": info["interactiveId"], "rightOi": info["rightOi"], "sec": info["targetSec"], "checks": None}
            await pg_d.goto(f"{base}/index.html?labs=1#q/{target_q['qid']}", wait_until="domcontentloaded")
            await pg_d.wait_for_selector(f'#labs-pract-qwrap[data-qid="{target_q["qid"]}"]')

            # Verify metadata collapsed + can expand, pre-answer "I guessed" + Flag + Answer right
            await pg_d.click(f'.qcard[data-qid="{target_q["qid"]}"] .qdetails summary')
            det_open = await pg_d.evaluate("""(qid) => {
              const d = document.querySelector(`.qcard[data-qid="${qid}"] .qdetails`);
              return !!(d && d.open && (d.querySelector('.qdetail-grid')?.textContent || '').trim().length > 5);
            }""", target_q["qid"])
            assert det_open, "Question metadata details did not expand cleanly"
            assert await pg_d.locator(f'.qcard[data-qid="{target_q["qid"]}"] [data-act="labs-flag"]').count() == 0, "Separate Flag button must be gone from question cards"
            await pg_d.click(f'.qcard[data-qid="{target_q["qid"]}"] [data-act="labs-pre-unsure"]')
            await pg_d.click(f'.qcard[data-qid="{target_q["qid"]}"] .opt[data-oi="{target_q["rightOi"]}"]')
            await pg_d.wait_for_selector(f'.qcard[data-qid="{target_q["qid"]}"] .qfb')

            rec_state = await pg_d.evaluate("""(qid) => {
              const r = REVISION._core.P().q[qid];
              return { f: r && r.f, g: r && r.g, r: r && r.r, k: r && r.k };
            }""", target_q["qid"])
            assert rec_state["f"] == 1 and rec_state["g"] == 1 and rec_state["r"] == 1 and rec_state["k"] == 1, \
                f"Expected flag=1, guessed=1, right=1, k=1 on recorded question: {rec_state}"

            # Back to Practise clears single linked question and shows full queue
            await pg_d.click('[data-act="labs-back-pract"]')
            await pg_d.wait_for_selector(".doors .door")

            # Verify .qcheckb (data-act="qcheck") still opens question in Practise
            await pg_d.evaluate("""(qid) => {
              const btn = document.createElement('button');
              btn.className = 'qcheckb';
              btn.dataset.act = 'qcheck';
              btn.dataset.q = qid;
              document.body.appendChild(btn);
              btn.click();
              btn.remove();
            }""", target_q["qid"])
            await pg_d.wait_for_selector(f'#labs-pract-qwrap[data-qid="{target_q["qid"]}"]')
            await pg_d.click('[data-act="labs-back-pract"]')
            await pg_d.wait_for_selector(".doors .door")

            # Desktop keyboard ← / →
            dq0 = await pg_d.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
            await pg_d.keyboard.press("ArrowRight")
            await pg_d.wait_for_timeout(60)
            dq1 = await pg_d.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
            assert dq1 != dq0, f"Desktop ArrowRight did not move to next question ({dq0} == {dq1})"
            await pg_d.keyboard.press("ArrowLeft")
            await pg_d.wait_for_timeout(60)
            dq2 = await pg_d.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
            assert dq2 == dq0, f"Desktop ArrowLeft did not move back ({dq2} != {dq0})"

            # Move to second card (distinct from target_q) and test keyboard F & G
            await pg_d.keyboard.press("ArrowRight")
            await pg_d.wait_for_timeout(60)
            fg_js = """() => document.querySelector('.qcard [data-act="labs-unsure"], .qcard [data-act="labs-pre-unsure"]')?.getAttribute('aria-pressed')"""
            fg_before = await pg_d.evaluate(fg_js)
            await pg_d.keyboard.press("f")
            fg_after_f = await pg_d.evaluate(fg_js)
            await pg_d.keyboard.press("g")
            fg_after_g = await pg_d.evaluate(fg_js)
            assert fg_after_f != fg_before and fg_after_g == fg_before, \
                f"Desktop F / G both drive the merged Not sure toggle: before={fg_before}, after F={fg_after_f}, after G={fg_after_g}"

            # Stats consistency: answer remaining checks in section & verify marks + Home next-step + Classic Practice
            if target_q.get("sec"):
                marks_res = await pg_d.evaluate("""(tq) => {
                  const core = REVISION._core;
                  const p = core.P();
                  const validResp = q => {
                    if (q.type === 'tf') return q.a ? 0 : 1;
                    if (q.type === 'mcq') return q.a;
                    if (q.type === 'multi') return q.a || [0];
                    if (q.type === 'num') return (q.parts || []).map(x => String(x.a));
                    if (q.type === 'cloze') return (q.a || []).map(a => Array.isArray(a) ? a[0] : String(a));
                    if (q.type === 'match') return (q.pairs || []).map((_, i) => i);
                    if (q.type === 'order') return (q.items || []).map((_, i) => i);
                    return { txt: q.model || 'ok', r: 1 };
                  };
                  (tq.checks || []).forEach(id => {
                    const q = REVISION.course.questions.find(x => x.id === id);
                    if (q && (!p.q[id] || p.q[id].r == null)) {
                      core.record(q, validResp(q), 1, false);
                    }
                  });
                  return {
                    checked: REVISION.marks.checked(tq.sec),
                    qRec: !!core.P().q[tq.qid]
                  };
                }""", target_q)
                assert marks_res["checked"] and marks_res["qRec"], f"Section marks did not update after Practise answers: {marks_res}"

            await _wait_save(pg_d)
            await _no_overflow(pg_d, "1280 practice")
            await pg_d.set_viewport_size({"width": 1024, "height": 768})
            await pg_d.wait_for_timeout(80)
            await _no_overflow(pg_d, "1024 practice")
            await pg_d.set_viewport_size({"width": 1440, "height": 900})
            await pg_d.wait_for_timeout(80)
            await _no_overflow(pg_d, "1440 practice")

            # Classic consistency check when Classic layout is turned ON
            await pg_d.evaluate("() => { REVISION._core.U().classic = true; REVISION._core.save(true); }")
            await _wait_save(pg_d)
            await pg_d.goto(f"{base}/index.html#practice", wait_until="domcontentloaded")
            await pg_d.wait_for_timeout(200)
            classic_ok = await pg_d.evaluate("""(qid) => {
              const p = REVISION._core.P().q || {};
              return {
                labsOn: document.body.classList.contains('labs-on'),
                hasClassicFlagged: !!(p[qid] && p[qid].f === 1 && p[qid].g === 1),
                classicPracticeRendered: !!document.querySelector('#view .prhead, #view .seg, #view article.q')
              };
            }""", target_q["qid"])
            assert not classic_ok["labsOn"] and classic_ok["hasClassicFlagged"] and classic_ok["classicPracticeRendered"], \
                f"Labs OFF stats / Classic Practice check failed: {classic_ok}"

            await ctx_d.close()
            assert not errs, f"Page errors: {errs}"
            print(f"PASS t_labs_c4 ({app_name})")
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
        print(f"SKIP t_labs_c4: {sk}")

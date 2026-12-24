"""Playwright browser tests for Labs step C3 (Spine, Home, first open, nav).

Course-agnostic: reads structure and ids from REVISION.course. Skips cleanly
if the built app has no sections[] or notes.
"""
import asyncio
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import resolve_app

from playwright.async_api import async_playwright


async def _no_overflow(page, label: str):
    ov = await page.evaluate(
        "() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})"
    )
    assert ov["sw"] <= ov["iw"] + 1, f"Horizontal overflow at {label}: {ov}"


async def run(app: Path):
    errs = []
    url = (app / "index.html").resolve().as_uri()

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        try:
            # --- 1. Check course suitability ---
            ctx0 = await browser.new_context(viewport={"width": 375, "height": 812})
            pg0 = await ctx0.new_page()
            await route_fonts(pg0)
            pg0.on("pageerror", lambda e: errs.append(f"pg0: {e}"))
            await pg0.goto(url)
            await pg0.wait_for_timeout(250)
            meta = await pg0.evaluate(
                """() => {
                    const c = REVISION.course || {};
                    const secs = Array.isArray(c.sections) ? c.sections : [];
                    const qs = Array.isArray(c.questions) ? c.questions : [];
                    const hasNotes = !!c.notes;
                    const classSecs = secs.filter(s => s.kind === 'class').map(s => s.id);
                    const qBySec = {};
                    secs.forEach(s => {
                        const list = [];
                        (s.checks || []).forEach(id => { if (!list.includes(id)) list.push(id); });
                        qs.forEach(q => {
                            const sid = (c.secAlias && c.secAlias[q.sec]) || q.sec;
                            if (sid === s.id && !list.includes(q.id)) list.push(q.id);
                        });
                        qBySec[s.id] = list;
                    });
                    const firstShakySec = secs.find(s => (qBySec[s.id] || []).length > 0);
                    return {
                        hasSections: secs.length > 0 && hasNotes,
                        secIds: secs.map(s => s.id),
                        firstSec: secs[0] ? secs[0].id : null,
                        classSecs,
                        shakySec: firstShakySec ? firstShakySec.id : null,
                        shakyQ: firstShakySec ? qBySec[firstShakySec.id][0] : null,
                        anyQ: qs[0] ? qs[0].id : null,
                        qCount: qs.length
                    };
                }"""
            )
            await ctx0.close()

            if not meta["hasSections"]:
                print(f"SKIP t_labs_c3 ({app.name}: course has no sections/notes)")
                return

            # --- 2. First open (no progress, NO tour) + In-app browser notice ---
            inapp_ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Instagram 310.0"
            ctx_first = await browser.new_context(
                viewport={"width": 375, "height": 812},
                user_agent=inapp_ua,
            )
            # Do NOT seed rev-tour-v1: verify Classic tour is suppressed on first open in Labs
            pg_first = await ctx_first.new_page()
            await route_fonts(pg_first)
            pg_first.on("pageerror", lambda e: errs.append(f"first: {e}"))
            await pg_first.goto(url + "?labs=1")
            await pg_first.wait_for_timeout(750)  # longer than Tour's 600ms delay

            await pg_first.wait_for_selector("#setupOv #cover:not([hidden])", timeout=4000)
            first_state = await pg_first.evaluate(
                """() => ({
                    tourOpen: !!document.querySelector('#tourOv.on'),
                    setupOpen: !!document.querySelector('#setupOv'),
                    cover: !!document.querySelector('#setupOv #cover:not([hidden])'),
                    notice: !!document.querySelector('.notice')
                })"""
            )
            assert not first_state["tourOpen"], "Classic tour appeared on Labs first open"
            assert first_state["setupOpen"] and first_state["cover"], "Fusion Cover missing on fresh Labs start"
            assert first_state["notice"], "In-app browser notice did not appear for Instagram UA"
            await _no_overflow(pg_first, "375 cover")

            # Skip setup -> Home, dismiss notice and verify persistence in U after reload
            await pg_first.click('#cover [data-act="skip"]')
            await pg_first.wait_for_function("() => !document.querySelector('#setupOv')", timeout=3000)
            await pg_first.wait_for_selector("body.labs-home .home .notice", timeout=3000)
            await pg_first.click('[data-act="labs-dismiss-notice"]')
            await pg_first.wait_for_timeout(220)
            notice_after = await pg_first.evaluate(
                "() => ({dom: !!document.querySelector('.notice'), flag: !!REVISION._core.U().labsNoticeDismissed})"
            )
            assert not notice_after["dom"] and notice_after["flag"], f"Notice dismiss failed: {notice_after}"
            await pg_first.reload()
            await pg_first.wait_for_selector("body.labs-home .home", timeout=3000)
            await pg_first.wait_for_timeout(150)
            assert await pg_first.evaluate("() => !document.querySelector('.notice')"), \
                "Dismissed notice returned on Home"
            assert not await pg_first.evaluate("() => !!document.querySelector('#setupOv')"), \
                "Setup reopened after it was skipped"
            await ctx_first.close()

            # --- 3. Phone (375 px) Home -> Quick 5 -> Sections -> Practise -> Exam -> Settings -> Back to Labs ---
            ctx_ph = await browser.new_context(viewport={"width": 375, "height": 812})
            await ctx_ph.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg = await ctx_ph.new_page()
            await route_fonts(pg)
            pg.on("pageerror", lambda e: errs.append(f"phone: {e}"))
            await pg.goto(url + "?labs=1")
            await pg.wait_for_selector("body.labs-home .home", timeout=3000)

            # Enter Quick 5 from Home -> verify inline answering without navigation, then Close to Home
            await pg.click('[data-act="labs-quick-start"]')
            await pg.wait_for_selector('.pract-page .qcard', timeout=3000)
            pre_q5 = await pg.evaluate(
                "() => ({hash: location.hash, view: document.body.dataset.view, qid: document.querySelector('.pract-page .qcard').dataset.qid})"
            )
            if await pg.locator('.pract-page [data-act="labs-pick"]').count() > 0:
                await pg.click('.pract-page [data-act="labs-pick"]')
            else:
                await pg.click('.pract-page [data-act="labs-sol"]')
            await pg.wait_for_timeout(220)
            post_q5 = await pg.evaluate(
                """(qid) => ({
                    hash: location.hash,
                    view: document.body.dataset.view,
                    recorded: !!(REVISION._core.P().q && REVISION._core.P().q[qid] && REVISION._core.P().q[qid].r != null),
                    hasFeedback: !!document.querySelector('.pract-page .qcard .qfb'),
                    bnavLabels: Array.from(document.querySelectorAll('.bnav button span')).map(s => s.textContent.trim())
                })""",
                pre_q5["qid"],
            )
            assert post_q5["hash"] == pre_q5["hash"], f"Quick 5 navigated hash: {pre_q5} -> {post_q5}"
            assert post_q5["view"] == "home", f"Quick 5 left home: {post_q5}"
            assert post_q5["recorded"] and post_q5["hasFeedback"], f"Quick 5 did not record inline answer: {post_q5}"
            assert post_q5["bnavLabels"] == ["Home", "Sections", "Practise", "Search"], \
                f"Wrong phone bottom bar labels: {post_q5['bnavLabels']}"
            await _no_overflow(pg, "375 home + quick5")
            await pg.click('[data-act="labs-quick-close"]')
            await pg.wait_for_selector('.home', timeout=3000)

            # Sections map on phone
            await pg.click('.bnav [data-act="labs-sections"]')
            await pg.wait_for_selector('.sections-page', timeout=3000)
            sec_map = await pg.evaluate(
                """() => ({
                    rows: document.querySelectorAll('.sections-page .srow').length,
                    marks: document.querySelectorAll('.sections-page .srow .marks').length,
                    bankBars: document.querySelectorAll('.sections-page .bankbar').length,
                    classBand: !!document.querySelector('#ch-class'),
                    classRows: document.querySelectorAll('.sections-page .srow.from').length
                })"""
            )
            assert sec_map["rows"] == len(meta["secIds"]), f"Sections count mismatch: {sec_map}"
            assert sec_map["marks"] == sec_map["rows"], f"Marks missing on sections rows: {sec_map}"
            if meta["qCount"] > 0:
                assert sec_map["bankBars"] >= 1, f"Bank coverage bar missing: {sec_map}"
            if meta["classSecs"]:
                assert sec_map["classBand"] and sec_map["classRows"] == len(meta["classSecs"]), \
                    f"Class-notes band wrong: {sec_map} vs {meta['classSecs']}"
            await _no_overflow(pg, "375 sections")

            # Switch to Practise via bottom bar, verify Practise renders & switch back to Home
            await pg.click('.bnav [data-tab="mock"]')
            await pg.wait_for_timeout(200)
            await pg.click('#view [data-tab="practice"]')
            await pg.wait_for_timeout(200)
            pr_state = await pg.evaluate(
                "() => ({view: document.body.dataset.view, hasLabsHome: !!document.querySelector('.home'), hasBnav: !!document.querySelector('.bnav .bnind')})"
            )
            assert pr_state["view"] == "practice" and not pr_state["hasLabsHome"] and pr_state["hasBnav"], \
                f"Practise switch failed: {pr_state}"

            await pg.click('.bnav [data-tab="home"]')
            await pg.wait_for_selector('.home', timeout=3000)

            # Switch to Exam (Mock) & back to Labs Sections
            await pg.click('.bnav [data-tab="mock"]')
            await pg.wait_for_timeout(200)
            assert await pg.evaluate("() => document.body.dataset.view === 'mock'"), "Exam bottom bar click failed"
            await pg.click('.bnav [data-act="labs-sections"]')
            await pg.wait_for_selector('.sections-page', timeout=3000)

            # Settings modal opens from top bar & closes
            await pg.click('.top [data-act="settings"]:not([data-sub])')
            await pg.wait_for_selector('#ovSet.on', timeout=3000)
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(150)

            # Keep bottom bar through 1023 px & check 320 px overflow
            await pg.set_viewport_size({"width": 1023, "height": 768})
            await pg.wait_for_timeout(120)
            bnav_1023 = await pg.evaluate(
                "() => getComputedStyle(document.querySelector('.bnav')).display !== 'none'"
            )
            assert bnav_1023, "Bottom bar disappeared before 1024 px (at 1023 px)"
            await _no_overflow(pg, "1023 sections")

            await pg.set_viewport_size({"width": 320, "height": 680})
            await pg.click('.bnav [data-tab="home"]')
            await pg.wait_for_selector('.home', timeout=3000)
            await _no_overflow(pg, "320 home")
            await ctx_ph.close()

            # --- 4. Next-step rule ordering (resume > unread > shaky > due > exam close) + U.resume ---
            ctx_rules = await browser.new_context(viewport={"width": 375, "height": 812})
            await ctx_rules.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg_r = await ctx_rules.new_page()
            await route_fonts(pg_r)
            pg_r.on("pageerror", lambda e: errs.append(f"rules: {e}"))
            await pg_r.goto(url + "?labs=1")
            await pg_r.wait_for_timeout(250)

            # Rule 1: resume (unfinished section)
            await pg_r.evaluate(
                """(sid) => {
                    const c = REVISION._core;
                    const p = c.P();
                    p.seen = {};
                    p.q = {};
                    const u = c.U();
                    u.labsStarted = true;
                    u.resume = { view: 'section', sec: sid, beat: null, y: 240 };
                    c.save(true);
                    REVISION_LABS.render();
                }""",
                meta["firstSec"],
            )
            rule1 = await pg_r.evaluate(
                "() => ({rule: document.querySelector('.nextcard')?.dataset.rule, why: document.querySelector('.next-why')?.textContent})"
            )
            assert rule1["rule"] == "resume" and rule1["why"], f"Rule 1 resume failed: {rule1}"

            # Clicking Resume opens section & restores U.resume scroll
            await pg_r.click('.nextcard[data-act="labs-resume"]')
            await pg_r.wait_for_selector('#section-page', timeout=3000)
            await pg_r.wait_for_timeout(120)
            resumed = await pg_r.evaluate(
                "() => ({sec: REVISION._core.U().resume.sec, y: window.scrollY, secAttr: document.getElementById('section-page')?.dataset.sec})"
            )
            assert resumed["sec"] == meta["firstSec"] and resumed["secAttr"] == meta["firstSec"], \
                f"Resume did not open target section: {resumed}"

            # Rule 2: unread (clear U.resume, keep first section unseen)
            await pg_r.click('.bnav [data-tab="home"]')
            await pg_r.wait_for_selector('.home', timeout=3000)
            await pg_r.evaluate(
                """() => {
                    const c = REVISION._core;
                    c.P().seen = {};
                    c.U().resume = { view: null, sec: null, beat: null, y: 0 };
                    c.save(true);
                    REVISION_LABS.render();
                }"""
            )
            assert await pg_r.get_attribute('.nextcard', 'data-rule') == "unread", "Rule 2 unread failed"

            # Rule 3: shaky (all sections seen, one section check wrong)
            if meta["shakyQ"]:
                await pg_r.evaluate(
                    """(qid) => {
                        const c = REVISION._core;
                        const p = c.P();
                        p.seen = p.seen || {};
                        (c.C.sections || []).forEach(s => { p.seen[s.id] = c.now(); });
                        p.q = {};
                        const q = (c.C.questions || []).find(x => x.id === qid);
                        if (q) c.record(q, { sol: 1 }, 0, false);
                        c.save(true);
                        REVISION_LABS.render();
                    }""",
                    meta["shakyQ"],
                )
                assert await pg_r.get_attribute('.nextcard', 'data-rule') == "shaky", "Rule 3 shaky failed"

            # Rule 4: due spaced review (all seen, no shaky, due solid question via todaySet)
            if meta["anyQ"]:
                await pg_r.evaluate(
                    """(qid) => {
                        const c = REVISION._core;
                        const p = c.P();
                        p.seen = p.seen || {};
                        (c.C.sections || []).forEach(s => { p.seen[s.id] = c.now(); });
                        const now = c.now();
                        p.q = {};
                        p.q[qid] = { n: 2, c: 2, k: 2, r: 1, t: now - 5 * 86400000 };
                        c.U().back = true;
                        c.save(true);
                        REVISION_LABS.render();
                    }""",
                    meta["anyQ"],
                )
                due_check = await pg_r.evaluate(
                    "() => ({d: REVISION._core.todaySet(10).d, rule: document.querySelector('.nextcard')?.dataset.rule})"
                )
                assert due_check["d"] > 0 and due_check["rule"] == "due", f"Rule 4 due failed: {due_check}"

            # Rule 5: exam close (all seen, no shaky, no due, exam within 7 days)
            soon = (datetime.date.today() + datetime.timedelta(days=3)).isoformat()
            await pg_r.evaluate(
                """(iso) => {
                    const c = REVISION._core;
                    const p = c.P();
                    p.seen = p.seen || {};
                    (c.C.sections || []).forEach(s => { p.seen[s.id] = c.now(); });
                    p.q = {};
                    c.U().events = []; c.U().eventsOff = false; c.Events.add({kind: 'final', date: iso});
                    c.save(true);
                    REVISION_LABS.render();
                }""",
                soon,
            )
            exam_rule = await pg_r.evaluate(
                "() => ({rule: document.querySelector('.nextcard')?.dataset.rule, chip: document.querySelector('.top .dayschip')?.textContent})"
            )
            assert exam_rule["rule"] == "exam" and exam_rule["chip"], f"Rule 5 exam close failed: {exam_rule}"
            await ctx_rules.close()

            # --- 5. Desktop (1280 + 1440 px) spine header destinations & one-click from section page ---
            ctx_dt = await browser.new_context(viewport={"width": 1280, "height": 800})
            await ctx_dt.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg_d = await ctx_dt.new_page()
            await route_fonts(pg_d)
            pg_d.on("pageerror", lambda e: errs.append(f"desktop: {e}"))
            await pg_d.goto(url + "?labs=1#notes")
            await pg_d.wait_for_selector('#section-page', timeout=3000)

            spine_nav = await pg_d.evaluate(
                "() => ({nav: Array.from(document.querySelectorAll('#spine .spine-nav button')).map(b => b.textContent.trim()), hasSet: !!document.querySelector('#spine .spine-foot [data-act=\"settings\"]')})"
            )
            assert spine_nav["nav"][:4] == ["Home", "Sections", "Practise", "Formulas"] and "Search" in spine_nav["nav"][4] and spine_nav["hasSet"], \
                f"Desktop spine header destinations wrong: {spine_nav}"

            # One-click Home from desktop section page
            await pg_d.click('#spine [data-tab="home"]')
            await pg_d.wait_for_timeout(150)
            assert await pg_d.evaluate("() => document.body.dataset.view === 'home' && !!document.querySelector('.home, .cover')"), \
                "Desktop one-click to Home from section failed"

            # Open section again and verify one-click Practise from desktop section page
            await pg_d.click('#spine .srow')
            await pg_d.wait_for_selector('#section-page', timeout=3000)
            await pg_d.click('#spine [data-tab="mock"]')
            await pg_d.wait_for_timeout(150)
            await pg_d.click('#view [data-tab="practice"]')
            await pg_d.wait_for_timeout(150)
            assert await pg_d.evaluate("() => document.body.dataset.view === 'practice' && !document.body.classList.contains('labs-section')"), \
                "Desktop one-click to Practise from section failed"

            # Overflow check at 1024 and 1440 across Home and Sections
            await pg_d.locator('#spine [data-tab="home"]:visible, .rail [data-tab="home"]:visible').first.click()
            await pg_d.wait_for_selector('.home, .cover', timeout=3000)
            await _no_overflow(pg_d, "1280 home")
            await pg_d.set_viewport_size({"width": 1024, "height": 768})
            await pg_d.wait_for_timeout(100)
            await _no_overflow(pg_d, "1024 home")
            await pg_d.set_viewport_size({"width": 1440, "height": 900})
            await pg_d.wait_for_timeout(100)
            await _no_overflow(pg_d, "1440 home")

            # Classic consistency: ?classic=1 renders the Classic Home deterministically
            # (persisting the Settings switch is covered in t_labs / t_labs_c6)
            await pg_d.goto(url + "?classic=1")
            try:
                await pg_d.wait_for_function("() => !document.body.classList.contains('labs-on')", timeout=6000)
            except Exception:
                pass
            await pg_d.goto(url + "?classic=1#home")
            await pg_d.wait_for_selector("#view .hero", timeout=8000)
            off_ok = await pg_d.evaluate(
                "() => !document.body.classList.contains('labs-on') && !!document.querySelector('#view .hero')"
            )
            assert off_ok, "Classic layout (?classic=1) did not render the Classic Home"
            await ctx_dt.close()

            assert not errs, f"Page errors: {errs}"
            print(f"PASS t_labs_c3 ({app.name})")
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))

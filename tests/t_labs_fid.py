"""Fidelity tests for the Engine 4.0 layout across phones and desktop."""
import asyncio
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent

if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402

VIEWPORTS = [
    ("390", 390, 844),
    ("1440", 1440, 900),
]

CHECK_BOUNDS_JS = """() => {
  const vw = window.innerWidth;
  const overflowX = document.documentElement.scrollWidth > vw;
  const bad = [];
  const skipSelector = '#toast:not(.on), .ov:not(.on), .sr, .skip:not(:focus), .kface, .spine, .drawer';
  const els = document.querySelectorAll('body.labs-on *');
  for (const el of els) {
    if (el.closest(skipSelector)) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
    if (cs.position === 'fixed' && parseFloat(cs.opacity) === 0) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    // Ignore ancestor clips where scrolled/transformed content lives inside an overflow container
    if (el.closest('.hero-strip, .progress-bars, .table-wrap, .exb, .math-scroll, .chips, .fbar')) continue;
    if (r.right > vw + 1.5 || r.left < -1.5) {
      bad.push({
        tag: el.tagName.toLowerCase(),
        cls: (el.className && typeof el.className === 'string') ? el.className : '',
        left: Math.round(r.left * 10) / 10,
        right: Math.round(r.right * 10) / 10,
        vw,
      });
      if (bad.length >= 12) break;
    }
  }
  return {
    vw,
    scrollWidth: document.documentElement.scrollWidth,
    overflowX,
    bad,
  };
}"""

async def pick_course_targets(page) -> dict:
    return await page.evaluate("""() => {
      const c = window.REVISION.course;
      const secs = Array.isArray(c.sections) ? c.sections : [];
      if (!secs.length || c.labs === false) return { skip: 'Course has no sections or Labs disabled' };
      const qm = Object.create(null);
      (c.questions || []).forEach(q => { qm[q.id] = q; });
      const cards = Array.isArray(c.cards) ? c.cards : [];
      const cardSecs = new Set(cards.map(k => k.sec).filter(Boolean));
      const hasBeatChecks = (s) => Array.isArray(s.checks) && s.checks.some(id => {
        const q = qm[id];
        return q && (q.type === 'mcq' || q.type === 'tf') && (q.beat || (Array.isArray(s.notes) && s.notes.length));
      });
      // Prefer section with both cards and beat checks
      let checkSec = secs.find(s => cardSecs.has(s.id) && hasBeatChecks(s))
        || secs.find(s => hasBeatChecks(s))
        || secs.find(s => Array.isArray(s.checks) && s.checks.length > 0)
        || secs[0];
      let cardSec = secs.find(s => cardSecs.has(s.id)) || null;
      let wrongInfo = null;
      if (checkSec && Array.isArray(checkSec.checks)) {
        for (const id of checkSec.checks) {
          const q = qm[id];
          if (q && (q.type === 'mcq' || q.type === 'tf')) {
            wrongInfo = {
              qid: q.id,
              wrongOi: q.type === 'tf' ? (q.a ? 1 : 0) : (q.a === 0 ? 1 : 0),
            };
            break;
          }
        }
      }
      return {
        skip: null,
        code: c.code || '',
        firstSec: secs[0].id,
        firstCh: secs[0].ch,
        checkSec: checkSec ? { id: checkSec.id, ch: checkSec.ch } : null,
        cardSec: cardSec ? { id: cardSec.id, ch: cardSec.ch } : null,
        hasQuestions: Array.isArray(c.questions) && c.questions.length > 0,
        wrongInfo,
      };
    }""")


def assert_bounds(res: dict, screen: str, size_label: str, assert_elements: bool = True) -> None:
    assert not res["overflowX"], (
        f"[{size_label} {screen}] Horizontal overflow: scrollWidth={res['scrollWidth']} > vw={res['vw']}"
    )
    if assert_elements and res.get("bad"):
        raise AssertionError(
            f"[{size_label} {screen}] Elements extend past viewport ({res['vw']}px): {res['bad']}"
        )


async def wait_settle(page, ms: int = 520) -> None:
    await page.wait_for_timeout(ms)


async def run_ours_viewport(browser, base: str, size_label: str, vw: int, vh: int, info: dict, page_errors: list) -> None:
    ctx = await browser.new_context(viewport={"width": vw, "height": vh})
    page = await ctx.new_page()
    await route_fonts(page)
    page.on("pageerror", lambda err: page_errors.append(f"ours {size_label}: {err}"))
    is_phone = vw < 1024

    try:
        # 1. Fusion Cover (first open without hash renders the full-screen setup Cover)
        await page.goto(f"{base}/index.html?labs=1", wait_until="domcontentloaded")
        await page.wait_for_selector("#setupOv #cover:not([hidden])", timeout=10000)
        await wait_settle(page)
        assert await page.locator("#cover .f-cv-lines").is_visible(), f"[{size_label}] cover lines missing"
        assert await page.locator("#cover .f-tele").is_visible(), f"[{size_label}] cover counts missing"
        assert await page.locator('#cover [data-act="next"]').is_visible(), f"[{size_label}] cover CTA missing"
        assert await page.locator('#cover [data-act="skip"]').is_visible(), f"[{size_label}] cover skip missing"
        b = await page.evaluate(CHECK_BOUNDS_JS)
        assert_bounds(b, "cover", size_label, assert_elements=is_phone)

        # 2. Skip setup -> single-screen Home
        await page.click('#cover [data-act="skip"]')
        await page.wait_for_function("() => !document.querySelector('#setupOv')", timeout=4000)
        await page.wait_for_selector("#view .home .nextcard", timeout=10000)
        await wait_settle(page)

        home_sel = await page.evaluate("""(isPhone) => ({
          topBadge: !!document.querySelector('.top .top-in .brand-badge'),
          topVisible: isPhone ? getComputedStyle(document.querySelector('.top')).display !== 'none' : true,
          bnind: !!document.querySelector('.bnav .bnind'),
          bnavCount: document.querySelectorAll('.bnav button').length,
          spineBadge: !!document.querySelector('#spine .spine-brand .brand-badge'),
          spineSvg: !!document.querySelector('#spine .spine-nav button svg'),
          spineExam: !!document.querySelector('#spine .spine-foot .sf-exam, #spine .spine-foot .sf-row'),
          nextcard: !!document.querySelector('.home .nextcard'),
          nextStatus: !!document.querySelector('.home .next-status'),
          nextTitle: !!document.querySelector('.home .next-title'),
          quick: !!document.querySelector('.home .f-quick[data-act="labs-quick-start"]'),
          instSlot: !!document.querySelector('.home #instSlot'),
          homeFoot: !!document.querySelector('.home .home-foot'),
        })""", is_phone)
        assert home_sel["nextcard"] and home_sel["homeFoot"] and home_sel["nextStatus"] and home_sel["nextTitle"], (
            f"[{size_label}] home structure missing: {home_sel}"
        )
        assert home_sel["quick"] and home_sel["instSlot"], f"[{size_label}] home controls missing: {home_sel}"
        if is_phone:
            assert home_sel["topBadge"] and home_sel["topVisible"], f"[{size_label}] topbar missing: {home_sel}"
            assert home_sel["bnind"] and home_sel["bnavCount"] == 4, f"[{size_label}] bnav wrong: {home_sel}"
        else:
            assert home_sel["spineBadge"] and home_sel["spineSvg"] and home_sel["spineExam"], f"[{size_label}] spine missing: {home_sel}"
        assert_bounds(await page.evaluate(CHECK_BOUNDS_JS), "home", size_label, assert_elements=is_phone)

        # 3. Sections map
        if is_phone:
            await page.click('.bnav button[data-act="labs-sections"]')
        else:
            await page.click('#spine .spine-nav button[data-act="labs-sections"]')
        await page.wait_for_selector("#view .sections-page .srow", timeout=10000)
        await wait_settle(page)
        assert await page.locator(".sections-page .chaphead").count() >= 1, f"[{size_label}] missing .chaphead"
        assert_bounds(await page.evaluate(CHECK_BOUNDS_JS), "sections", size_label, assert_elements=is_phone)

        # 4. Section page (+ .peek on wrong check + .kflipper)
        if info["checkSec"]:
            sec = info["checkSec"]
            await page.goto(f"{base}/index.html?labs=1#notes/{sec['ch']}/s-{sec['id']}", wait_until="domcontentloaded")
            await page.wait_for_selector("#section-page .sechead .progress3", timeout=10000)
            await wait_settle(page)
            assert await page.locator("#section-page .beat").count() >= 1, f"[{size_label}] missing .beat"
            await page.evaluate("window.scrollTo(0,0)")
            if info["wrongInfo"]:
                wi = info["wrongInfo"]
                opt_sel = f'.qcard[data-qid="{wi["qid"]}"] .opt[data-oi="{wi["wrongOi"]}"]'
                if await page.locator(opt_sel).count() > 0:
                    await page.click(opt_sel)
                    await page.wait_for_selector(f'.qcard[data-qid="{wi["qid"]}"] .peek', timeout=10000)
                    await wait_settle(page)
            if info["cardSec"] and info["cardSec"]["id"] == sec["id"]:
                assert await page.locator(".ktilt").count() >= 1, f"[{size_label}] missing .ktilt on card+check section"
                assert await page.locator(".kflipper").count() >= 1, f"[{size_label}] missing .kflipper on card+check section"
            assert_bounds(await page.evaluate(CHECK_BOUNDS_JS), "section", size_label, assert_elements=is_phone)
        if info["cardSec"] and (not info["checkSec"] or info["cardSec"]["id"] != info["checkSec"]["id"]):
            csec = info["cardSec"]
            await page.goto(f"{base}/index.html?labs=1#notes/{csec['ch']}/s-{csec['id']}", wait_until="domcontentloaded")
            await page.wait_for_selector("#section-page .kflipper", timeout=10000)
            await wait_settle(page)
            assert_bounds(await page.evaluate(CHECK_BOUNDS_JS), "section-keep", size_label, assert_elements=is_phone)

        # Reset progress so Practise/Exam are captured in the same untouched state as the first open
        if info["checkSec"]:
            sec = info["checkSec"]
            await ctx.close()
            ctx = await browser.new_context(viewport={"width": vw, "height": vh})
            await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            page = await ctx.new_page()
            await route_fonts(page)
            page.on("pageerror", lambda err: page_errors.append(f"ours {size_label}: {err}"))
            await page.goto(f"{base}/index.html?labs=1#notes/{sec['ch']}/s-{sec['id']}", wait_until="domcontentloaded")
            await page.wait_for_selector("#section-page .sechead .progress3", timeout=10000)
            await wait_settle(page)
        # 5. Practise
        if is_phone:
            await page.click('.bnav button[data-tab="mock"]')
        else:
            await page.click('#spine .spine-nav button[data-tab="mock"]')
        await page.click('#view .exam-grid [data-tab="practice"]')
        await page.wait_for_selector("#view .pract-page .doors .door", timeout=10000)
        await wait_settle(page)
        assert_bounds(await page.evaluate(CHECK_BOUNDS_JS), "practise", size_label, assert_elements=is_phone)

        # 6. Exam
        if is_phone:
            await page.click('.bnav button[data-tab="mock"]')
        else:
            await page.click('#spine .spine-nav button[data-tab="mock"]')
        await page.wait_for_selector("#view .exam-page .examdoor", timeout=10000)
        await wait_settle(page)
        assert_bounds(await page.evaluate(CHECK_BOUNDS_JS), "exam", size_label, assert_elements=is_phone)

        # 7. Search & Settings overlay sanity (no 390px overflow)
        if is_phone:
            await page.click('.bnav button[data-act="search"]')
        else:
            await page.click('#spine .spine-nav button[data-act="search"]')
        await page.wait_for_selector("#ovSearch.on .searchp", timeout=10000)
        await wait_settle(page)
        assert_bounds(await page.evaluate(CHECK_BOUNDS_JS), "search", size_label, assert_elements=is_phone)
        await page.keyboard.press("Escape")
        await wait_settle(page, 180)

        if is_phone:
            await page.click('.top .top-in [data-act="settings"]:not([data-sub])')
        else:
            await page.click('#spine [data-act="settings"]:not([data-sub])')
        await page.wait_for_selector("#ovSet.on #setBody.setp .set-cols", timeout=10000)
        await wait_settle(page)
        assert_bounds(await page.evaluate(CHECK_BOUNDS_JS), "settings", size_label, assert_elements=is_phone)
        await page.keyboard.press("Escape")
    finally:
        await ctx.close()


async def run_checks(base: str) -> None:
    from playwright.async_api import async_playwright

    page_errors = []

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            # Inspect course first
            ctx0 = await browser.new_context(viewport={"width": 390, "height": 844})
            await ctx0.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            p0 = await ctx0.new_page()
            await route_fonts(p0)
            p0.on("pageerror", lambda err: page_errors.append(str(err)))
            await p0.goto(f"{base}/index.html?labs=1#home", wait_until="domcontentloaded")
            await p0.wait_for_function("() => window.REVISION && window.REVISION.course")
            info = await pick_course_targets(p0)
            await ctx0.close()

            if info.get("skip"):
                raise SkipTest(info["skip"])

            for size_label, vw, vh in VIEWPORTS:
                await run_ours_viewport(browser, base, size_label, vw, vh, info, page_errors)

        finally:
            await browser.close()

    assert not page_errors, f"Page errors during fid suite: {page_errors}"


def main():
    app = resolve_app(sys.argv, "t_labs_fid.py")
    with copy_app(app) as tmp_app:
        with http_server(tmp_app) as (_, base):
            asyncio.run(run_checks(base))
    print("PASS: t_labs_fid (fidelity, parity selectors, 390px bounds)")


if __name__ == "__main__":
    main()

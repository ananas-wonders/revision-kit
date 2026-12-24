"""E2 numeric question card: `steps` reveal, per-part marks, partial credit,
worked-solution wrap, labelled answer line.

usage: python tests/t_labs_steps.py <app-folder>
"""
import asyncio
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402

PICK_STEPS = """() => {
  const c = window.REVISION.course;
  const q = (c.questions || []).find(x => x.type === 'num' && Array.isArray(x.steps) && x.steps.length >= 2);
  return q ? { qid: q.id, n: q.steps.length,
               steps: q.steps.map(s => String(s).replace(/<[^>]+>/g, ' ').replace(/\\s+/g, ' ').trim()) } : null;
}"""

PICK_MULTI = """() => {
  const c = window.REVISION.course;
  const q = (c.questions || []).find(x => x.type === 'num' && (x.parts || []).length >= 3);
  return q ? { qid: q.id, n: q.parts.length, answers: q.parts.map(p => String(p.a)),
               labels: q.parts.map(p => String(p.label || '')) } : null;
}"""

# one worked-solution line, 150+ characters, with a long unbreakable token
LONG_WORK = ("EVPI = EVwPI - max(EMV) = 81.0 - 64.5 = 16.5 | EMV = 30 + 22.5 - 3 + 44 x 2 - 15 / 3 "
             "+ 18 + 6.5 + 9 - 4.25 + 3 + 1.75 + 11 - 8 + 5 + 7 - 12.5 + 4 + 2.25 - 6 + 8.75 "
             "= 49.50; 1234567890abcdefghijklmnopqrstuvwxyz1234567890ABCDEFGHIJKLMNOPQRSTUVWX")


async def new_page(browser, base, w, h, hash_, touch=False):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=touch)
    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
    page = await ctx.new_page()
    await route_fonts(page)
    page._errs = []
    page.on("pageerror", lambda e: page._errs.append(str(e)))
    await page.goto(f"{base}/index.html?labs=1{hash_}", wait_until="domcontentloaded")
    await page.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")
    return page


async def open_question(page, qid):
    card = f'.qcard[data-qid="{qid}"]'
    await page.evaluate("(q) => { location.hash = '#q/' + q; }", qid)
    await page.wait_for_selector(card)
    return card


async def check_steps_reveal(browser, base):
    page = await new_page(browser, base, 390, 844, "#practice", touch=True)
    try:
        pick = await page.evaluate(PICK_STEPS)
        if not pick:
            raise SkipTest("no num question with steps")
        card = await open_question(page, pick["qid"])
        n = pick["n"]
        btn = f'{card} [data-act="labs-step"]'

        assert await page.locator(btn).count() == 1, "a steps question offers the quiet step button"
        assert (await page.inner_text(btn)).strip() == f"Show a step (1 of {n})", await page.inner_text(btn)
        assert await page.locator(f"{card} .steps").count() == 0, "nothing is revealed before the first tap"

        await page.focus(btn)
        await page.keyboard.press("Enter")
        await page.wait_for_selector(f"{card} .steps.live")
        assert await page.locator(f"{card} .steps.live > li").count() == 1, "one tap reveals exactly one step"
        assert (await page.inner_text(f"{card} .steps.live li >> nth=0")).strip() == pick["steps"][0]
        assert (await page.inner_text(btn)).strip() == f"Show a step (2 of {n})", "the button counts on"
        assert await page.evaluate("() => document.activeElement && document.activeElement.dataset.act") == "labs-step", \
            "focus stays on the step button after revealing"

        for i in range(2, n + 1):
            await page.keyboard.press("Enter")
            await page.wait_for_function("(a) => document.querySelectorAll(a[0]).length === a[1]",
                                         arg=[f"{card} .steps.live > li", i])
            if i < n:
                assert (await page.inner_text(btn)).strip() == f"Show a step ({i + 1} of {n})"
        shown = [t.strip() for t in await page.locator(f"{card} .steps.live > li").all_inner_texts()]
        assert shown == pick["steps"], f"revealed steps match the course exactly: {shown}"
        assert await page.locator(btn).count() == 0, "the button hides once every step is shown"

        # UI-only: revealing never writes progress
        assert await page.evaluate("(q) => !(window.REVISION._core.P().q || {})[q]", pick["qid"]), \
            "revealed steps are not stored"

        # Show solution: the feedback lists every step as "Step by step", then the working
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector(card)
        assert (await page.inner_text(btn)).strip() == f"Show a step (1 of {n})", "reveal resets on a fresh render"
        await page.click(f'{card} [data-act="labs-sol"]')
        await page.wait_for_selector(f"{card} .fbstep .steps")
        assert (await page.inner_text(f"{card} .fbstep .lbl")).strip().lower() == "step by step", "titled Step by step"
        fb = [t.strip() for t in await page.locator(f"{card} .fbstep .steps > li").all_inner_texts()]
        assert fb == pick["steps"], f"feedback shows the full list: {fb}"
        order = await page.evaluate("""(c) => {
          const card = document.querySelector(c);
          const st = card.querySelector('.fbstep'), wk = card.querySelector('.workbox');
          if (!wk) return 'no work';
          return st.compareDocumentPosition(wk) & Node.DOCUMENT_POSITION_FOLLOWING ? 'ok' : 'work first';
        }""", card)
        assert order == "ok", f"steps come before the working: {order}"
        saved = await page.evaluate("(q) => { const r = window.REVISION._core.P().q[q]; return r ? r.r : null; }", pick["qid"])
        assert saved == 0, f"solution stays a stored 0: {saved}"
    finally:
        assert not page._errs, page._errs
        await page.context.close()


async def check_marks_and_credit(browser, base):
    page = await new_page(browser, base, 390, 844, "#practice", touch=True)
    try:
        pick = await page.evaluate(PICK_MULTI)
        if not pick:
            raise SkipTest("no num question with 3+ parts")
        qid, answers, labels = pick["qid"], pick["answers"], pick["labels"]
        card = await open_question(page, qid)

        # grading rule, straight from the engine
        rule = await page.evaluate("""(a) => {
          const q = window.REVISION.course.questions.find(x => x.id === a.qid);
          const g = window.REVISION._core.grade;
          const p = a.answers;
          return [g(q, [p[0], '0', '0']), g(q, [p[0], p[1], '0']), g(q, p.slice())];
        }""", {"qid": qid, "answers": answers})
        assert rule == [0, 0.5, 1], f"1 of 3 -> 0, 2 of 3 -> 0.5, 3 of 3 -> 1 (got {rule})"

        # two right, one wrong -> half credit, with per-part marks
        await page.fill(f'{card} input[data-pi="0"]', answers[0])
        await page.fill(f'{card} input[data-pi="1"]', answers[1])
        await page.fill(f'{card} input[data-pi="2"]', "0")
        await page.click(f'{card} [data-act="labs-check"]')
        await page.wait_for_selector(f"{card} .qfb")
        state = await page.evaluate("""(c) => {
          const card = document.querySelector(c);
          return { okIn: card.querySelectorAll('.numrow .input.ok').length,
                   noIn: card.querySelectorAll('.numrow .input.no').length,
                   okMark: card.querySelectorAll('.numrow .mark.ok').length,
                   noMark: card.querySelectorAll('.numrow .mark.no').length,
                   markNo: (card.querySelector('.numrow .mark.no') || {}).textContent || '',
                   verdict: (card.querySelector('.verdict') || {}).textContent || '',
                   answer: (card.querySelector('.answerline') || {}).textContent || '' };
        }""", card)
        assert state["okIn"] == 2 and state["noIn"] == 1, f"per-part input states: {state}"
        assert state["okMark"] == 2 and state["noMark"] == 1, f"per-part marks: {state}"
        assert answers[2] in state["markNo"], f"the wrong part shows its correct value: {state['markNo']!r}"
        assert "Partly right" in state["verdict"], state["verdict"]
        assert " · " in state["answer"], f"the answer line separates parts: {state['answer']!r}"
        for label in labels:
            if label:
                assert label in state["answer"], f"part label {label!r} in {state['answer']!r}"
        r = await page.evaluate("(q) => window.REVISION._core.P().q[q].r", qid)
        assert r == 0.5, f"stored 0.5: {r}"

        # one right, two wrong -> no credit (1 of 3 is below half)
        await page.click(f'{card} [data-act="labs-retry"]')
        await page.wait_for_selector(f'{card} [data-act="labs-check"]')
        await page.fill(f'{card} input[data-pi="0"]', answers[0])
        await page.fill(f'{card} input[data-pi="1"]', "0")
        await page.fill(f'{card} input[data-pi="2"]', "0")
        await page.click(f'{card} [data-act="labs-check"]')
        await page.wait_for_selector(f"{card} .qfb")
        two = await page.evaluate("""(c) => {
          const card = document.querySelector(c);
          return { ok: card.querySelectorAll('.numrow .mark.ok').length,
                   no: card.querySelectorAll('.numrow .mark.no').length,
                   verdict: (card.querySelector('.verdict') || {}).textContent || '' };
        }""", card)
        assert two["ok"] == 1 and two["no"] == 2 and "Not quite" in two["verdict"], f"1 of 3 scores 0: {two}"
        r = await page.evaluate("(q) => window.REVISION._core.P().q[q].r", qid)
        assert r == 0, f"stored 0: {r}"
        keys = await page.evaluate("(q) => Object.keys(window.REVISION._core.P().q[q]).sort()", qid)
        assert set(keys) <= {"r", "v", "g", "t", "k", "f", "ft", "n", "c", "s", "l", "lt"}, f"no new progress fields: {keys}"
    finally:
        assert not page._errs, page._errs
        await page.context.close()


async def check_work_wrap(browser, base):
    page = await new_page(browser, base, 320, 700, "#practice", touch=True)
    try:
        pick = await page.evaluate(PICK_MULTI)
        if not pick:
            raise SkipTest("no num question with 3+ parts")
        qid = pick["qid"]
        line = LONG_WORK
        assert len(line) >= 150, len(line)
        await page.evaluate("""(a) => {
          const q = window.REVISION.course.questions.find(x => x.id === a.qid);
          q.work = a.line;
        }""", {"qid": qid, "line": line})
        card = await open_question(page, qid)
        await page.fill(f'{card} input[data-pi="0"]', pick["answers"][0])
        await page.click(f'{card} [data-act="labs-check"]')
        await page.wait_for_selector(f"{card} .workbox")
        wb = await page.evaluate("""(c) => {
          const w = document.querySelector(c + ' .workbox');
          const r = w.getBoundingClientRect();
          const cs = getComputedStyle(w);
          return { scrollW: w.scrollWidth, clientW: w.clientWidth, right: r.right, vw: innerWidth,
                   ws: cs.whiteSpace, wrap: cs.overflowWrap, mono: cs.fontFamily,
                   text: w.textContent, pageW: document.documentElement.scrollWidth };
        }""", card)
        assert wb["scrollW"] <= wb["clientW"] + 2, f"no line clips at 320 px: {wb['scrollW']} > {wb['clientW']}"
        assert wb["right"] <= wb["vw"] + 1 and wb["pageW"] <= wb["vw"] + 1, f"stays inside the viewport: {wb}"
        assert wb["ws"] == "pre-wrap" and wb["wrap"] == "anywhere", f"mono working wraps: {wb['ws']}/{wb['wrap']}"
        assert "mono" in wb["mono"].lower() or "monospace" in wb["mono"].lower(), wb["mono"]
        assert line[:40] in wb["text"] and line[-40:] in wb["text"], "the whole working is present"
    finally:
        assert not page._errs, page._errs
        await page.context.close()


async def run_checks(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            for fn in (lambda: check_steps_reveal(browser, base),
                       lambda: check_marks_and_credit(browser, base),
                       lambda: check_work_wrap(browser, base)):
                try:
                    await fn()
                except SkipTest as sk:
                    print(f"  skip: {sk}")
        finally:
            await browser.close()


async def main(argv):
    app = resolve_app(argv)
    with copy_app(app) as tmp:
        with http_server(tmp) as (_port, base):
            await run_checks(base)
    print("t_labs_steps: ok")


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv))
    except SkipTest as sk:
        print(f"SKIP t_labs_steps: {sk}")

"""Labs "Show me in the notes" peek: short excerpt for the right beat, section only when no q.beat.

usage: python tests/t_labs_peek.py <app-folder>
"""
import asyncio
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402

PICK = """() => {
  const c = window.REVISION.course;
  const secs = (c.sections || []).filter(s => (s.beats || []).length >= 2);
  for (const s of secs) {
    const q = c.questions.find(x => x.sec === s.id && x.type === 'mcq' && typeof x.a === 'number');
    if (q) return { qid: q.id, sec: s.id, beat: s.beats[s.beats.length - 1].id, beatTitle: s.beats[s.beats.length - 1].title,
                    first: s.beats[0].id, wrongOi: q.a === 0 ? 1 : 0 };
  }
  return null;
}"""

STATE = """(qid) => {
  const card = document.querySelector('.qcard[data-qid="' + qid + '"]');
  const peek = card && card.querySelector('.peek');
  if (!peek) return null;
  const ex = peek.querySelector('.peek-content .prose');
  const btnTxt = peek.querySelector('.peekbtn .pkm').textContent.trim();
  const body = peek.querySelector('.peek-content');
  return {
    btn: btnTxt,
    paras: ex ? ex.querySelectorAll('p').length : 0,
    hasExcerpt: !!ex,
    table: !!peek.querySelector('table, figure'),
    chars: ex ? ex.textContent.length : 0,
    dupLabel: Array.from(body.querySelectorAll('.mono, b')).some(n => n.textContent.trim() === btnTxt),
    act: (body.querySelector('[data-act="labs-jump-beat"], [data-act="labs-open-sec"]') || {}).dataset,
  };
}"""


async def run_checks(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
            await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            page = await ctx.new_page()
            await route_fonts(page)
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            await page.goto(f"{base}/index.html?labs=1#practice", wait_until="domcontentloaded")
            await page.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")
            pick = await page.evaluate(PICK)
            if not pick:
                raise SkipTest("no multi-beat section with an MCQ")

            for label, beat in (("with beat", pick["beat"]), ("no beat", None)):
                await page.evaluate("""([qid, beat]) => {
                  const q = window.REVISION.course.questions.find(x => x.id === qid);
                  if (beat) q.beat = beat; else delete q.beat;
                  const p = window.REVISION._core.P(); if (p.q) delete p.q[qid];
                  location.hash = '';
                }""", [pick["qid"], beat])
                await page.evaluate("(qid) => { location.hash = '#q/' + qid; }", pick["qid"])
                await page.wait_for_selector(f'.qcard[data-qid="{pick["qid"]}"] .opt')
                await page.click(f'.qcard[data-qid="{pick["qid"]}"] .opt[data-oi="{pick["wrongOi"]}"]')
                await page.wait_for_selector(f'.qcard[data-qid="{pick["qid"]}"] .peek')
                op = await page.evaluate("(qid) => !!document.querySelector('.qcard[data-qid=\"'+qid+'\"] .peek.open')", pick["qid"])
                if not op:
                    await page.click(f'.qcard[data-qid="{pick["qid"]}"] .peekbtn')
                    await page.wait_for_timeout(150)
                st = await page.evaluate(STATE, pick["qid"])
                assert st, f"{label}: no peek"
                assert not st["dupLabel"], f"{label}: section/beat label duplicated in the peek body: {st}"
                assert not st["table"], f"{label}: peek must not contain a table or figure: {st}"
                if beat:
                    assert st["hasExcerpt"] and st["paras"] == 1, f"{label}: excerpt must be exactly one paragraph: {st}"
                    assert st["chars"] < 1200, f"{label}: excerpt too long: {st}"
                    assert pick["beatTitle"] in st["btn"], f"{label}: button should name the beat: {st}"
                else:
                    assert not st["hasExcerpt"], f"{label}: no q.beat -> no excerpt (must not fall back to the first beat): {st}"
                    assert pick["beatTitle"] not in st["btn"], st
                    assert "beat" not in (st["act"] or {}) or st["act"].get("beat") is None, f"{label}: must not target a beat: {st}"
            assert not errs, f"page errors: {errs}"
        finally:
            await browser.close()


async def main(argv):
    app = resolve_app(argv)
    with copy_app(app) as tmp:
        with http_server(tmp) as (_port, base):
            await run_checks(base)
    print("t_labs_peek: ok")


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv))
    except SkipTest as sk:
        print(f"SKIP t_labs_peek: {sk}")

"""E6: the Formulas page gains each formula's worked example and a Symbols view;
the Keep cards get prefixed kind classes, a corner flip-back and a separated trap label.

usage: python tests/t_labs_formulas.py <app-folder>
"""
import asyncio
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402

PICK_FORMULA = """() => {
  const c = window.REVISION.course;
  const items = (c.formulas && !Array.isArray(c.formulas) ? c.formulas.items : []) || [];
  const f = items.find(x => x.example);
  if (!f) return null;
  const plain = String(f.example).replace(/<[^>]*>/g, ' ').replace(/\\s+/g, ' ').trim();
  return { id: f.id, words: plain.split(' ').filter(w => w.length > 4).slice(0, 3) };
}"""

PICK_SYMBOLS = """() => {
  const c = window.REVISION.course;
  const syms = (c.formulas && !Array.isArray(c.formulas) ? c.formulas.symbols : []) || [];
  return syms.map(x => ({ sym: String(x.sym || ''), name: String(x.name || ''), means: String(x.means || '') }));
}"""

PICK_FORMULA_CARD = """() => {
  const c = window.REVISION.course;
  const card = (c.cards || []).find(x => (x.kind || 'term') === 'formula' && x.sec);
  if (!card) return null;
  const sec = (c.sections || []).find(s => s.id === card.sec);
  return sec ? { cid: card.id, sec: sec.id, ch: sec.ch } : null;
}"""



async def new_page(browser, base, w, h, hash_):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=w < 700)
    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
    page = await ctx.new_page()
    await route_fonts(page)
    page._errs = []
    page.on("pageerror", lambda e: page._errs.append(str(e)))
    await page.goto(f"{base}/index.html?labs=1{hash_}", wait_until="domcontentloaded")
    await page.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")
    return page


async def no_overflow(page, tag):
    box = await page.evaluate("() => ({ doc: document.documentElement.scrollWidth, win: window.innerWidth })")
    assert box["doc"] <= box["win"] + 1, f"{tag}: horizontal overflow {box}"


async def check_worked_example(browser, base, w, h):
    tag = f"worked example at {w}px"
    page = await new_page(browser, base, w, h, "#formulas")
    pick = await page.evaluate(PICK_FORMULA)
    if not pick:
        raise SkipTest("the course has no formula with an example")
    await page.wait_for_selector(f'#cp-formulas .cf[data-cid="{pick["id"]}"] details')
    row = page.locator(f'#cp-formulas .cf[data-cid="{pick["id"]}"]')
    await row.locator("summary").click()
    await page.wait_for_timeout(120)
    got = await row.evaluate("""(r) => {
      const ex = r.querySelector('.cf-ex'), trap = r.querySelector('.ftrap');
      const mono = r.querySelector('.cf-eq');
      return { has: !!ex, shown: !!(ex && ex.offsetParent), text: ex ? ex.textContent : '',
               lbl: ex && ex.querySelector('.lbl') ? ex.querySelector('.lbl').textContent.trim() : '',
               before: !!(ex && trap && (ex.compareDocumentPosition(trap) & Node.DOCUMENT_POSITION_FOLLOWING)),
               ff: ex ? getComputedStyle(ex).fontFamily : '', eqFf: mono ? getComputedStyle(mono).fontFamily : '',
               clip: ex ? ex.scrollWidth - ex.clientWidth : 0 };
    }""")
    assert got["has"] and got["shown"], f"{tag}: the expanded formula shows its worked example: {got}"
    assert got["lbl"].lower() == "worked example", f"{tag}: labelled 'Worked example': {got['lbl']!r}"
    for word in pick["words"]:
        assert word in got["text"], f"{tag}: example text missing {word!r}: {got['text']!r}"
    assert got["before"], f"{tag}: the example sits before the trap"
    assert got["ff"] != got["eqFf"], f"{tag}: the example reads as prose, not as the equation's mono type: {got}"
    assert got["clip"] <= 0, f"{tag}: the example wraps instead of clipping: {got}"
    await no_overflow(page, tag)
    assert not page._errs, page._errs
    await page.context.close()


async def check_symbols_view(browser, base, w, h):
    tag = f"symbols view at {w}px"
    page = await new_page(browser, base, w, h, "#formulas")
    syms = await page.evaluate(PICK_SYMBOLS)
    if not syms:
        raise SkipTest("the course has no formulas.symbols")
    tabs = await page.evaluate("() => [...document.querySelectorAll('.cram-tabs button')].map(b => b.dataset.ctab)")
    assert "symbols" in tabs, f"{tag}: a Symbols view joins the segmented control: {tabs}"
    await page.click('.cram-tabs [data-ctab="symbols"]')
    await page.wait_for_selector("#cp-symbols")
    vis = await page.evaluate("""() => ({ sym: !!document.querySelector('#cp-symbols').offsetParent,
                                        form: !!document.querySelector('#cp-formulas').offsetParent })""")
    assert vis["sym"] and not vis["form"], f"{tag}: Symbols is the visible panel: {vis}"

    got = await page.evaluate("""() => [...document.querySelectorAll('#cp-symbols .sy-row')].map(r => ({
      sym: r.querySelector('dt').textContent.trim(), mean: r.querySelector('dd').textContent.replace(/\\s+/g, ' ').trim() }))""")
    assert [g["sym"] for g in got] == [s["sym"] for s in syms], f"{tag}: every symbol is listed, in course order"
    named = next((i for i, s in enumerate(syms) if s["name"]), None)
    if named is not None:
        assert syms[named]["name"] in got[named]["mean"], f"{tag}: name shown beside the symbol: {got[named]}"
    with_mean = next((i for i, s in enumerate(syms) if s["means"]), None)
    if with_mean is not None:
        assert syms[with_mean]["means"].strip().lower() in got[with_mean]["mean"].lower(), f"{tag}: meaning shown: {got[with_mean]}"
    await no_overflow(page, tag)

    # live search over the glossary
    word = next((s["means"] for s in syms if len(s["means"].split()) >= 2), None)
    if word:
        term = " ".join(word.split()[:2])
        await page.fill(".cram-search input", term)
        await page.wait_for_timeout(120)
        hits = await page.locator("#cp-symbols .sy-row").count()
        assert 0 < hits <= len(syms), f"{tag}: search narrows the glossary: {hits}/{len(syms)}"
        await page.fill(".cram-search input", "")
        await page.wait_for_timeout(120)
        assert await page.locator("#cp-symbols .sy-row").count() == len(syms), f"{tag}: clearing the search restores every symbol"

    # drill: hide the meanings, reveal them one at a time
    await page.click('#cp-symbols [data-act="labs-cram-symhide"]')
    await page.wait_for_timeout(120)
    drill = await page.evaluate("""() => ({
      pressed: document.querySelector('#cp-symbols [data-act="labs-cram-symhide"]').getAttribute('aria-pressed'),
      revenued: [...document.querySelectorAll('#cp-symbols .sy-rev')].some(e => e.offsetParent),
      btns: document.querySelectorAll('#cp-symbols [data-act="labs-cram-sym"]').length,
      focused: document.activeElement === document.querySelector('#cp-symbols [data-act="labs-cram-symhide"]') })""")
    assert drill["pressed"] == "true" and not drill["revenued"], f"{tag}: hide meanings hides every meaning: {drill}"
    assert drill["btns"] == len(syms), f"{tag}: one reveal button per symbol: {drill}"
    assert drill["focused"], f"{tag}: the drill toggle keeps focus after the refresh"
    await page.click("#cp-symbols .sy-row [data-act=labs-cram-sym]")
    await page.wait_for_timeout(120)
    one = await page.evaluate("""() => {
      const rows = [...document.querySelectorAll('#cp-symbols .sy-row')];
      const shown = rows.filter(r => r.querySelector('.sy-rev').offsetParent).length;
      const b = rows[0].querySelector('[data-act="labs-cram-sym"]');
      return { shown, first: rows[0].querySelector('.sy-rev').offsetParent !== null,
               expanded: b ? b.getAttribute('aria-expanded') : null, focus: document.activeElement === b }; }""")
    assert one["shown"] == 1 and one["first"] and one["expanded"] == "true", f"{tag}: one tap reveals one meaning: {one}"
    assert one["focus"], f"{tag}: focus stays on the reveal button"
    await page.click('#cp-symbols [data-act="labs-cram-symhide"]')
    await page.wait_for_timeout(120)
    back = await page.evaluate("""() => ({ pressed: document.querySelector('#cp-symbols [data-act="labs-cram-symhide"]').getAttribute('aria-pressed'),
                                         all: [...document.querySelectorAll('#cp-symbols .sy-rev')].every(e => e.offsetParent) })""")
    assert back["pressed"] == "false" and back["all"], f"{tag}: turning the drill off shows every meaning again: {back}"
    assert not page._errs, page._errs
    await page.context.close()


async def check_keep_cards(browser, base, w, h):
    tag = f"Keep cards at {w}px"
    page = await new_page(browser, base, w, h, "#practice")
    pick = await page.evaluate(PICK_FORMULA_CARD)
    if not pick:
        raise SkipTest("the course has no formula-kind card in a section")
    await page.evaluate("(h) => { location.hash = h; }", f'#notes/{pick["ch"]}/s-{pick["sec"]}')
    await page.wait_for_selector(f'#keep .kcard[data-cid="{pick["cid"]}"]')

    kind = await page.evaluate("""(cid) => {
      const k = document.querySelector('#keep .kcard[data-cid="' + cid + '"] .kkind');
      const cs = getComputedStyle(k);
      return { cls: k.className, bg: cs.backgroundColor, border: cs.borderTopWidth, pad: cs.paddingTop,
               text: k.textContent.trim() }; }""", pick["cid"])
    assert "kkind-formula" in kind["cls"].split() and "formula" not in kind["cls"].split(), f"{tag}: kind classes are prefixed: {kind['cls']!r}"
    assert kind["bg"] in ("rgba(0, 0, 0, 0)", "transparent") and kind["border"] in ("0px", ""), f"{tag}: the kind label is not an equation box: {kind}"
    assert float(kind["pad"].replace("px", "")) <= 2, f"{tag}: no equation-box padding: {kind['pad']}"

    await page.click(f'#keep .kcard[data-cid="{pick["cid"]}"] .kfront-face .kreveal')
    await page.wait_for_timeout(600)
    flip = await page.evaluate("""(cid) => {
      const card = document.querySelector('#keep .kcard[data-cid="' + cid + '"]');
      const b = card.querySelector('.kflipback');
      if (!b) return null;
      const cr = card.getBoundingClientRect(), br = b.getBoundingClientRect();
      return { cls: b.className, w: br.width, h: br.height, topGap: br.top - cr.top, rightGap: cr.right - br.right,
               expanded: b.getAttribute('aria-expanded'), card: cr.width }; }""", pick["cid"])
    assert flip, f"{tag}: the flipped card has a flip-back control"
    assert "kreveal" not in flip["cls"].split(), f"{tag}: the flip-back no longer carries .kreveal: {flip['cls']!r}"
    assert flip["w"] <= 34 and flip["h"] <= 34, f"{tag}: the flip-back keeps its 1.75rem box: {flip}"
    assert flip["rightGap"] <= 24 and flip["topGap"] <= 16, f"{tag}: the flip-back sits in the top-right corner: {flip}"
    await page.click(f'#keep .kcard[data-cid="{pick["cid"]}"] .kflipback')
    await page.wait_for_timeout(600)
    back = await page.evaluate("""(cid) => {
      const card = document.querySelector('#keep .kcard[data-cid="' + cid + '"]');
      return { revealed: card.classList.contains('revealed'), expanded: card.querySelector('.kflipback').getAttribute('aria-expanded') }; }""", pick["cid"])
    assert not back["revealed"] and back["expanded"] == "false", f"{tag}: the flip-back returns to the term: {back}"
    assert not page._errs, page._errs
    await page.context.close()


async def check_trap_label(browser, base, w):
    tag = f"trap label at {w}px"
    page = await new_page(browser, base, w, 900, "#practice")
    secs = await page.evaluate("() => (window.REVISION.course.sections || []).slice(0, 8).map(s => ({ id: s.id, ch: s.ch }))")
    got = None
    for sec in secs:
        await page.evaluate("(h) => { location.hash = h; }", f'#notes/{sec["ch"]}/s-{sec["id"]}')
        await page.wait_for_selector("#keep")
        await page.wait_for_timeout(150)
        if await page.locator("#keep .trapbody .lbl").count():
            got = await page.locator("#keep .trapitem").first.evaluate("""(r) => {
              const lbl = r.querySelector('.trapbody .lbl');
              if (!lbl) return null;
              const lr = lbl.getBoundingClientRect();
              return { display: getComputedStyle(lbl).display, ownLine: lr.width > 0 && lr.height > 0,
                       text: r.textContent.replace(/\\s+/g, ' ').trim(),
                       dup: !!r.querySelector('.trapbody > .sr') }; }""")
            break
    if got is None:
        raise SkipTest("no section files a labelled trap")
    assert got["display"] == "block", f"{tag}: the trap label sits on its own line: {got}"
    assert not got["dup"], f"{tag}: no hidden duplicate label beside a visible one: {got}"
    assert "EXAM TRAPSubtract" not in got["text"], f"{tag}: label and text are separated: {got['text']!r}"
    await no_overflow(page, tag)
    assert not page._errs, page._errs
    await page.context.close()


async def run_checks(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            for fn in (lambda: check_worked_example(browser, base, 390, 844),
                       lambda: check_worked_example(browser, base, 1440, 900),
                       lambda: check_symbols_view(browser, base, 390, 844),
                       lambda: check_symbols_view(browser, base, 1440, 900),
                       lambda: check_keep_cards(browser, base, 390, 844),
                       lambda: check_keep_cards(browser, base, 1440, 900),
                       lambda: check_trap_label(browser, base, 390),
                       lambda: check_trap_label(browser, base, 1440)):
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
    print("t_labs_formulas: ok")


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv))
    except SkipTest as sk:
        print(f"SKIP t_labs_formulas: {sk}")

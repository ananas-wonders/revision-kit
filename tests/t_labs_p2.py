"""Design polish pass 2: Keep stack/grid, drawer column, Practise filter bar,
merged "Not sure", cram sheet tabs/search, no raw ids, quiet class band.

usage: python tests/t_labs_p2.py <app-folder>
"""
import asyncio
import re
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402

PICK_KEEP = """() => {
  const c = window.REVISION.course;
  const by = {};
  (c.cards || []).forEach(k => { if (k.sec) by[k.sec] = (by[k.sec] || 0) + 1; });
  const s = (c.sections || []).filter(x => by[x.id] >= 3).sort((a, b) => by[b.id] - by[a.id])[0];
  return s ? { sec: s.id, n: by[s.id] } : null;
}"""

PICK_Q = """() => {
  const c = window.REVISION.course;
  const q = (c.questions || []).find(x => x.type === 'mcq' && typeof x.a === 'number');
  return q ? { qid: q.id, rightOi: q.a, wrongOi: q.a === 0 ? 1 : 0 } : null;
}"""

STATE = "(cid) => { const p = window.REVISION._core.P(); return p.cards && p.cards[cid] ? p.cards[cid].k : null; }"


async def new_page(browser, base, w, h, hash_, reduced=False, touch=False):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, has_touch=touch,
                                    reduced_motion="reduce" if reduced else "no-preference")
    await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
    page = await ctx.new_page()
    await route_fonts(page)
    page._errs = []
    page.on("pageerror", lambda e: page._errs.append(str(e)))
    await page.goto(f"{base}/index.html?labs=1{hash_}", wait_until="domcontentloaded")
    await page.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")
    return page


async def check_keep_stack(browser, base, reduced=False):
    page = await new_page(browser, base, 390, 844, "#practice", reduced=reduced, touch=True)
    pick = await page.evaluate(PICK_KEEP)
    if not pick:
        raise SkipTest("no section with >= 3 key-idea cards")
    await page.evaluate("(s) => { location.hash = '#s/' + s; }", pick["sec"])
    await page.wait_for_selector("#keep .kstack .kstage")
    n = pick["n"]
    tag = "reduced-motion " if reduced else ""

    info = await page.evaluate("""() => {
      const faces = [...document.querySelectorAll('#keep .kstage .kface')];
      return { faces: faces.length, cards: document.querySelectorAll('#keep .kstage .kcard').length,
               bf: faces.map(f => getComputedStyle(f).backfaceVisibility),
               pos: document.querySelector('#keep .kpos').textContent.trim() };
    }""")
    assert info["cards"] == 1 and info["faces"] == 2, f"{tag}Stack shows one card at a time: {info}"
    if not reduced:
        assert all(b == "hidden" for b in info["bf"]), f"{tag}faces must hide their backs (no mirrored text): {info}"
    assert info["pos"] == f"1 / {n}", f"{tag}progress: {info}"

    # the deck stays inside its container and never paints over the sticky header
    await page.evaluate("() => { const s = document.querySelector('#keep .kstage'); window.scrollTo({ top: s.getBoundingClientRect().top + scrollY - 20, behavior: 'instant' }); }")
    await page.wait_for_timeout(150)
    inside = await page.evaluate("""() => {
      const st = document.querySelector('#keep .kstage').getBoundingClientRect();
      const kz = document.querySelector('#keep').getBoundingClientRect();
      const cards = [...document.querySelectorAll('#keep .kstage .kcard, #keep .kstage .kghost')].map(e => e.getBoundingClientRect());
      const head = document.getElementById('sechead').getBoundingClientRect();
      const probe = document.elementFromPoint(window.innerWidth / 2, head.top + 8);
      return { stageInKeep: st.top >= kz.top - 1 && st.bottom <= kz.bottom + 1,
               cardsInStage: cards.every(r => r.left >= st.left - 1 && r.right <= st.right + 1 && r.top >= st.top - 1 && r.bottom <= st.bottom + 24),
               headOnTop: !!(probe && probe.closest('.sechead')) };
    }""")
    assert inside["stageInKeep"] and inside["cardsInStage"] and inside["headOnTop"], f"{tag}deck must stay in its box, under the header: {inside}"

    cid = await page.evaluate("() => document.querySelector('#keep .kstage .kcard').dataset.cid")
    await page.click("#keep .kstage .kfront-face .kreveal")
    await page.wait_for_timeout(450 if not reduced else 300)
    flipped = await page.evaluate("""() => {
      const card = document.querySelector('#keep .kstage .kcard');
      const fl = card.querySelector('.kflipper'), back = card.querySelector('.fb2');
      const m = new DOMMatrix(getComputedStyle(fl).transform).multiply(new DOMMatrix(getComputedStyle(back).transform));
      const r = back.getBoundingClientRect();
      const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
      return { revealed: card.classList.contains('revealed'), mirrored: m.a < 0, hitBack: !!(hit && hit.closest('.fb2')),
               op: getComputedStyle(back).opacity };
    }""")
    assert flipped["revealed"] and not flipped["mirrored"] and flipped["hitBack"], f"{tag}back face must face the reader, unmirrored: {flipped}"

    await page.click('#keep .kstack-acts [data-k="1"]')
    await page.wait_for_function("(n) => document.querySelector('#keep .kpos')?.textContent.trim() === '2 / ' + n", arg=n, timeout=3000)
    assert await page.evaluate(STATE, cid) == 1, f"{tag}Knew it must be stored"
    cid2 = await page.evaluate("() => document.querySelector('#keep .kstage .kcard').dataset.cid")
    assert cid2 != cid, "next card must be dealt"
    await page.click('#keep .kstack-acts [data-k="0"]')
    await page.wait_for_function("(n) => document.querySelector('#keep .kpos')?.textContent.trim() === '3 / ' + n", arg=n, timeout=3000)
    assert await page.evaluate(STATE, cid2) == 0, f"{tag}Not yet must be stored"

    # swipe right = Knew it (pointer drag across the card)
    cid3 = await page.evaluate("() => document.querySelector('#keep .kstage .kcard').dataset.cid")
    box = await page.locator("#keep .kstage .kcard").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    await page.mouse.move(cx, cy)
    await page.mouse.down()
    await page.mouse.move(cx + 60, cy + 2, steps=4)
    await page.mouse.move(cx + 150, cy + 4, steps=4)
    await page.mouse.up()
    await page.wait_for_function("(n) => document.querySelector('#keep .kpos')?.textContent.trim() === '4 / ' + n", arg=n, timeout=3000)
    assert await page.evaluate(STATE, cid3) == 1, f"{tag}swipe right stores Knew it"
    assert not await page.evaluate("() => document.querySelector('#keep .kstage .kcard').classList.contains('revealed')"), "a drag is not a tap: the next card is face up"

    # keyboard: ← Not yet, → Knew it, then run to the end summary
    await page.focus("#keep .kstage")
    left = n - 3
    for i in range(left):
        await page.keyboard.press("ArrowRight" if i % 2 == 0 else "ArrowLeft")
        await page.wait_for_timeout(420 if not reduced else 260)
    await page.wait_for_selector("#keep .kstack.kdone", timeout=3000)
    summary = await page.inner_text("#keep .kdone-card")
    assert "knew it" in summary and "not yet" in summary, f"{tag}end summary: {summary!r}"
    notyet = await page.evaluate("() => Object.values(window.REVISION._core.P().cards || {}).filter(x => x.k === 0).length")
    assert notyet >= 1
    await page.click('#keep [data-act="labs-kagain"][data-only="1"]')
    await page.wait_for_selector("#keep .kstack:not(.kdone) .kstage")
    pos = await page.inner_text("#keep .kpos")
    assert pos.strip() == f"1 / {notyet}", f"{tag}Go again (not yet only) deals just the not-yet cards: {pos!r}"
    assert not page._errs, page._errs
    await page.context.close()


async def check_keep_grid_and_mode(browser, base):
    page = await new_page(browser, base, 1440, 900, "#practice")
    pick = await page.evaluate(PICK_KEEP)
    if not pick:
        raise SkipTest("no section with >= 3 key-idea cards")
    await page.evaluate("(s) => { location.hash = '#s/' + s; }", pick["sec"])
    await page.wait_for_selector("#keep .keep-grid")
    assert await page.locator("#keep .kgrid .kcard").count() >= 1, "Grid is the desktop default"
    box = await page.evaluate("""() => {
      const k = document.querySelector('#keep').getBoundingClientRect();
      const cards = [...document.querySelectorAll('#keep .kgrid .kcard')].map(c => c.getBoundingClientRect());
      const w = Math.min(...cards.map(r => r.width));
      return { inside: cards.every(r => r.left >= k.left - 1 && r.right <= k.right + 1), minW: w };
    }""")
    assert box["inside"] and box["minW"] >= 250, f"grid cards inside Keep, >= ~260px wide: {box}"
    await page.click("#keep .kgrid .kcard .kfront-face .kreveal")
    await page.wait_for_timeout(450)
    bf = await page.evaluate("""() => {
      const c = document.querySelector('#keep .kgrid .kcard');
      const m = new DOMMatrix(getComputedStyle(c.querySelector('.kflipper')).transform).multiply(new DOMMatrix(getComputedStyle(c.querySelector('.fb2')).transform));
      return { hidden: [...c.querySelectorAll('.kface')].every(f => getComputedStyle(f).backfaceVisibility === 'hidden'), mirrored: m.a < 0 };
    }""")
    assert bf["hidden"] and not bf["mirrored"], f"grid flip is unmirrored: {bf}"
    # remembered mode
    await page.click('#keep [data-act="labs-keep-mode"][data-v="stack"]')
    await page.wait_for_selector("#keep .kstack")
    assert await page.evaluate("() => window.REVISION._core.U().keepMode") == "stack"
    await page.evaluate("() => window.REVISION._core.save()")
    await page.wait_for_timeout(400)
    await page.reload(wait_until="domcontentloaded")
    await page.wait_for_selector("#keep .kstack")
    assert not page._errs, page._errs
    await page.context.close()


async def check_drawer(browser, base):
    pick = None
    page = await new_page(browser, base, 1440, 900, "#practice")
    pick = await page.evaluate(PICK_KEEP) or None
    sec = pick["sec"] if pick else await page.evaluate("() => window.REVISION.course.sections[0].id")
    await page.evaluate("(s) => { location.hash = '#s/' + s; }", sec)
    await page.wait_for_selector("#drawer")
    st = await page.evaluate("""() => {
      const sb = document.querySelector('.section-body'), dr = document.getElementById('drawer').getBoundingClientRect();
      const col = document.querySelector('.section-col').getBoundingClientRect();
      return { open: document.body.classList.contains('drawer-open'), pr: parseFloat(getComputedStyle(sb).paddingRight),
               drawerW: dr.width, colRight: col.right, drawerLeft: dr.left, inert: document.getElementById('drawer').hasAttribute('inert'),
               colW: col.width, fs: parseFloat(getComputedStyle(document.querySelector('.prose')).fontSize) };
    }""")
    assert st["open"] and not st["inert"], f"drawer open by default at 1440: {st}"
    assert st["pr"] >= st["drawerW"] - 1 and st["colRight"] <= st["drawerLeft"] + 1, f"drawer is a column that pushes the content: {st}"
    assert st["colW"] >= 600, f"reading column keeps its measure (~68ch): {st}"
    await page.click("#drawer .drawer-toggle")
    await page.wait_for_function("() => document.body.classList.contains('drawer-rail')")
    await page.wait_for_timeout(400)
    rail = await page.evaluate("() => ({ u: window.REVISION._core.U().drawer, w: document.getElementById('drawer').getBoundingClientRect().width, vis: !!document.querySelector('#drawer .drawer-toggle').offsetParent })")
    assert rail["u"] is False and rail["w"] < 80 and rail["vis"], f"collapsed = thin rail with the toggle, state in U.drawer: {rail}"
    await page.evaluate("() => window.REVISION._core.save()")
    await page.wait_for_timeout(400)
    await page.reload(wait_until="domcontentloaded")
    await page.wait_for_selector("#drawer")
    assert await page.evaluate("() => document.body.classList.contains('drawer-rail') && !document.body.classList.contains('drawer-open')"), "collapsed state is remembered"
    await page.click("#drawer .drawer-toggle")
    await page.wait_for_function("() => document.body.classList.contains('drawer-open')")
    assert await page.evaluate("() => window.REVISION._core.U().drawer") is True
    await page.context.close()

    # 1280: closed by default, opens as an overlay without moving the content
    page = await new_page(browser, base, 1280, 860, "#practice")
    await page.evaluate("(s) => { location.hash = '#s/' + s; }", sec)
    await page.wait_for_selector("#drawer")
    before = await page.evaluate("() => ({ open: document.body.classList.contains('drawer-open'), colW: document.querySelector('.section-col').getBoundingClientRect().width })")
    assert not before["open"], f"closed by default between 1024 and 1439: {before}"
    await page.click("#labs-drawer-btn")
    await page.wait_for_function("() => document.body.classList.contains('drawer-open')")
    await page.wait_for_timeout(450)
    after = await page.evaluate("() => ({ colW: document.querySelector('.section-col').getBoundingClientRect().width, left: document.getElementById('drawer').getBoundingClientRect().left })")
    assert abs(after["colW"] - before["colW"]) < 2 and after["left"] < 1280 - 300, f"overlay: content does not move: {before} {after}"
    await page.context.close()


async def check_filter_bar(browser, base):
    for w, h, phone in ((1440, 900, False), (390, 844, True)):
        page = await new_page(browser, base, w, h, "#practice", touch=phone)
        await page.wait_for_selector("#labs-fbar .fbtn")
        kinds = await page.evaluate("() => [...document.querySelectorAll('#labs-fbar .fbtn')].map(b => b.dataset.kind)")
        assert "secs" in kinds, kinds
        full = await page.evaluate("() => Number(document.querySelector('.door[data-door=\"continue\"] .dn').textContent.replace(/,/g, ''))")
        await page.click('.fbtn[data-kind="secs"]')
        await page.wait_for_selector(".fpop")
        pop = await page.evaluate("""() => {
          const p = document.querySelector('.fpop'), r = p.getBoundingClientRect();
          return { search: !!p.querySelector('input[type=search]'), all: !!p.querySelector('[data-act="labs-f-all"]'), none: !!p.querySelector('[data-act="labs-f-none"]'),
                   groups: p.querySelectorAll('.fgrp').length, items: p.querySelectorAll('.fitm').length, foot: p.querySelector('.fpop-count').textContent,
                   done: !!p.querySelector('.fpop-foot [data-act="labs-f-done"]'), inView: r.left >= -1 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1,
                   sheet: getComputedStyle(p).position === 'absolute' && r.bottom >= innerHeight - 2 };
        }""")
        assert pop["all"] and pop["none"] and pop["items"] >= 2 and pop["done"], f"popover anatomy: {pop}"
        if pop["items"] > 8:
            assert pop["search"], f"popover >8 items missing search: {pop}"
        else:
            assert not pop["search"], f"popover <=8 items should hide search: {pop}"
        assert re.match(r"^\d+ of \d+ selected$", pop["foot"]), pop
        assert pop["inView"], f"popover stays on screen: {pop}"
        if phone:
            assert pop["sheet"], f"phone popover is a bottom sheet: {pop}"
        if pop["groups"]:
            assert await page.locator(".fpop .fgrp .fn").first.inner_text() != "", "groups show n/n"
        # search narrows the list (when shown for >8 options)
        term = await page.evaluate("() => document.querySelector('.fpop .fitm .ft').textContent.trim().split(' ').find(x => x.length > 3) || ''")
        if term and pop["search"]:
            await page.fill(".fpop-search input", term)
            vis = await page.evaluate("() => [...document.querySelectorAll('.fpop .fitm')].filter(l => !l.hidden).length")
            assert 0 < vis <= pop["items"], f"search filters the list: {vis} / {pop['items']}"
            await page.fill(".fpop-search input", "")
        await page.click('.fpop [data-act="labs-f-none"]')
        first = await page.evaluate("() => document.querySelector('.fpop .fitm input').dataset.key")
        await page.click(f'.fpop input[data-act="labs-f-item"][data-key="{first}"]')
        await page.wait_for_function("(b) => Number(document.querySelector('.door[data-door=\"continue\"] .dn').textContent.replace(/,/g, '')) < b", arg=full)
        label = (await page.inner_text('.fbtn[data-kind="secs"]')).strip()
        assert label and label != "All sections", f"button summarises the selection: {label!r}"
        await page.click('.fpop [data-act="labs-f-all"]')
        await page.wait_for_function("(b) => Number(document.querySelector('.door[data-door=\"continue\"] .dn').textContent.replace(/,/g, '')) === b", arg=full)
        assert (await page.inner_text('.fbtn[data-kind="secs"]')).strip() == "All sections"
        await page.click('.fpop input[data-act="labs-f-item"] >> nth=0')   # untick one -> filtered again
        await page.wait_for_function("(b) => Number(document.querySelector('.door[data-door=\"continue\"] .dn').textContent.replace(/,/g, '')) < b", arg=full)
        await page.keyboard.press("Escape")
        await page.wait_for_selector(".fpop", state="detached")
        # persists across a reload and U.off / offT / offS stay untouched
        await page.evaluate("() => window.REVISION._core.save()")
        await page.wait_for_timeout(400)
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector("#labs-fbar .fbtn")
        assert (await page.inner_text('.fbtn[data-kind="secs"]')).strip() != "All sections", "selection persists"
        u = await page.evaluate("() => { const u = window.REVISION._core.U(); return { off: u.off, offT: u.offT, offS: u.offS, prf: !!u.prf }; }")
        assert u["off"] == [] and u["offT"] == [] and u["offS"] == [] and u["prf"], f"Scope keys untouched: {u}"
        await page.click('[data-act="labs-clear-filter"]')
        await page.wait_for_function("(b) => Number(document.querySelector('.door[data-door=\"continue\"] .dn').textContent.replace(/,/g, '')) === b", arg=full)
        assert not page._errs, page._errs
        await page.context.close()


async def check_not_sure(browser, base):
    page = await new_page(browser, base, 1440, 900, "#practice")
    pick = await page.evaluate(PICK_Q)
    if not pick:
        raise SkipTest("no mcq")
    await page.evaluate("(qid) => { location.hash = '#q/' + qid; }", pick["qid"])
    card = f'.qcard[data-qid="{pick["qid"]}"]'
    await page.wait_for_selector(card)
    assert await page.locator(f'{card} [data-act="labs-flag"]').count() == 0, "no separate Flag on question cards"
    assert (await page.inner_text(f'{card} [data-act="labs-pre-unsure"]')).strip() == "Not sure"
    await page.click(f'{card} [data-act="labs-pre-unsure"]')
    rec = await page.evaluate("(q) => { const r = window.REVISION._core.P().q[q]; return r ? { f: r.f } : null; }", pick["qid"])
    assert rec and rec["f"] == 1, f"Not sure marks the question for review through the Flag path: {rec}"
    await page.click(f'{card} .opt[data-oi="{pick["rightOi"]}"]')
    await page.wait_for_selector(f"{card} .qfb")
    rec = await page.evaluate("(q) => { const r = window.REVISION._core.P().q[q]; return { f: r.f, g: r.g, r: r.r, k: r.k }; }", pick["qid"])
    assert rec["f"] == 1 and rec["g"] == 1 and rec["r"] == 1 and rec["k"] == 1, f"right answer still counts as shaky, still marked: {rec}"
    # after answering: toggle off clears both, F turns both back on
    await page.click(f'{card} [data-act="labs-unsure"]')
    rec = await page.evaluate("(q) => { const r = window.REVISION._core.P().q[q]; return { f: r.f || 0, g: r.g || 0 }; }", pick["qid"])
    assert rec == {"f": 0, "g": 0}, f"toggle off: {rec}"
    await page.keyboard.press("f")
    rec = await page.evaluate("(q) => { const r = window.REVISION._core.P().q[q]; return { f: r.f || 0, g: r.g || 0 }; }", pick["qid"])
    assert rec == {"f": 1, "g": 1}, f"F drives the merged toggle: {rec}"
    # compat: an old flag alone puts the question in the Mistakes door, and reads as Not sure
    other = await page.evaluate("""(q) => { const c = window.REVISION.course; const o = c.questions.find(x => x.id !== q && x.type === 'mcq');
      const P = window.REVISION._core.P(); P.q = P.q || {}; P.q[o.id] = { f: 1, ft: Date.now(), t: 0 }; window.REVISION._core.save(true); return o.id; }""", pick["qid"])
    await page.evaluate("() => { location.hash = '#practice'; }")
    await page.wait_for_selector('.door[data-door="mistakes"]')
    await page.evaluate("() => window.REVISION_LABS.render()")
    sub = await page.inner_text('.door[data-door="mistakes"] .dm')
    assert sub.strip() == "Wrong or not sure", sub
    await page.click('.door[data-door="mistakes"]')
    ids = await page.evaluate("() => window.REVISION_LABS && 1")
    shown = await page.evaluate("() => document.querySelector('#labs-pract-qwrap')?.dataset.qid")
    assert shown, "Mistakes door shows flagged questions"
    assert not page._errs, page._errs
    await page.context.close()


async def check_cram(browser, base):
    page = await new_page(browser, base, 1440, 900, "#formulas")
    await page.wait_for_selector(".cram-tabs")
    counts = await page.evaluate("() => [...document.querySelectorAll('.cram-tabs button')].map(b => ({ t: b.dataset.ctab, n: b.querySelector('.n') ? Number(b.querySelector('.n').textContent) : null }))")
    has_syms = await page.evaluate("() => !!(window.REVISION.course.formulas && window.REVISION.course.formulas.symbols && window.REVISION.course.formulas.symbols.length)")
    expect = ["formulas"] + (["symbols"] if has_syms else []) + ["ideas", "traps"]
    assert [t["t"] for t in counts] == expect, counts
    vis = lambda sel: page.evaluate("(s) => !!document.querySelector(s).offsetParent", sel)
    assert await vis("#cp-formulas") and not await vis("#cp-ideas") and not await vis("#cp-traps"), "Formulas is the first tab"
    sticky = await page.evaluate("() => getComputedStyle(document.querySelector('.cram-bar')).position")
    assert sticky == "sticky", sticky
    await page.click('.cram-tabs [data-ctab="ideas"]')
    assert await vis("#cp-ideas") and not await vis("#cp-formulas")
    n_ideas = await page.locator("#cp-ideas .ci").count()
    if n_ideas:
        term = await page.evaluate("() => (document.querySelector('#cp-ideas .ci-t').textContent.trim().split(/\\s+/).find(x => x.length > 3) || '')")
        if term:
            await page.fill(".cram-search input", term)
            nn = await page.locator("#cp-ideas .ci").count()
            assert 0 < nn <= n_ideas, f"search filters live: {nn}/{n_ideas}"
            if not has_syms:
                tab_n = await page.evaluate("() => Number(document.querySelector('.cram-tabs [data-ctab=\"ideas\"] .n').textContent)")
                assert tab_n == nn, f"tab count follows the search: {tab_n} vs {nn}"
            await page.fill(".cram-search input", "zzzzqqqq")
            assert await page.locator("#cp-ideas .ci").count() == 0 and await page.locator("#cp-ideas .empty-cram").count() == 1
            await page.fill(".cram-search input", "")
            assert await page.locator("#cp-ideas .ci").count() == n_ideas
    await page.click('.cram-tabs [data-ctab="traps"]')
    if await page.locator("#cp-traps .trapitem").count() and (has_syms or next(t["n"] for t in counts if t["t"] == "traps")):
        t = await page.evaluate("""() => { const e = document.querySelector('#cp-traps .trapitem');
          return { glyph: !!e.querySelector('.trapglyph svg'), bg: getComputedStyle(e).backgroundColor, bc: getComputedStyle(e).borderTopColor,
                   gc: getComputedStyle(e.querySelector('.trapglyph')).color, n: document.querySelectorAll('#cp-traps .trapitem').length }; }""")
        assert t["glyph"] and t["bg"] in ("rgba(0, 0, 0, 0)", "transparent"), f"traps are quiet rows with one glyph, not red boxes: {t}"
        if not has_syms:
            assert t["n"] == next(x["n"] for x in counts if x["t"] == "traps")
    if await page.locator("#cp-formulas .cf").count() and (has_syms or next(t["n"] for t in counts if t["t"] == "formulas")):
        await page.click('.cram-tabs [data-ctab="formulas"]')
        row = await page.evaluate("() => { const r = document.querySelector('#cp-formulas .cf'); return { eq: !!r.querySelector('.cf-eq'), name: !!r.querySelector('.cf-name'), det: !!r.querySelector('details') }; }")
        assert row["name"] and row["eq"], row
    # print: every panel expanded, no toolbar
    await page.emulate_media(media="print")
    pr = await page.evaluate("() => ({ bar: getComputedStyle(document.querySelector('.cram-bar')).display, panels: [...document.querySelectorAll('.cram-page .cp')].map(p => getComputedStyle(p).display) })")
    assert pr["bar"] == "none" and all(d != "none" for d in pr["panels"]), f"print shows everything, no chrome: {pr}"
    assert not page._errs, page._errs
    await page.context.close()


async def check_copy_and_band(browser, base):
    page = await new_page(browser, base, 390, 844, "#sections", touch=True)
    await page.wait_for_selector(".sections-page")
    s = await page.evaluate("""() => ({ legends: document.querySelectorAll('.legend').length, tags: document.querySelectorAll('.classtag').length,
        dashed: [...document.querySelectorAll('.sections-page .srow')].some(r => getComputedStyle(r).borderTopStyle === 'dashed'),
        from: [...document.querySelectorAll('.sections-page .chn')].filter(e => e.textContent.trim() === 'From class').length,
        band: document.querySelectorAll('.sections-page .chapter.band').length,
        zeroVisible: [...document.querySelectorAll('.sections-page .srow-bot.zero')].some(e => getComputedStyle(e).display !== 'none'),
        text: document.querySelector('.sections-page').textContent });""")
    assert s["legends"] == 1 and s["tags"] == 0 and not s["dashed"], s
    assert s["from"] == s["band"] and not s["zeroVisible"], f"class band: one 'From class' label, quiet empty banks: {s}"
    for phrase in ("hidden algorithm", "One queue"):
        assert phrase not in s["text"]
    await page.evaluate("(h) => { location.hash = h; }", "#practice")
    await page.wait_for_selector(".pract-wrap")
    assert "hidden algorithm" not in await page.inner_text(".pract-wrap") and "One queue" not in await page.inner_text(".pract-wrap")
    await page.evaluate("() => { location.hash = '#sections'; }")
    secs = await page.evaluate("() => window.REVISION.course.sections.filter(s => (s.checks || []).length).map(s => s.id)")
    if secs:
        await page.evaluate("(s) => { location.hash = '#s/' + s; }", secs[0])
        await page.wait_for_selector(".qcard .qno")
        qnos = await page.evaluate("() => [...document.querySelectorAll('#read .qcard .qno')].map(e => e.textContent.trim())")
        ids = await page.evaluate("() => window.REVISION.course.questions.map(q => q.id)")
        assert qnos and all(re.match(r"^Check \d+ of \d+$", t) for t in qnos), qnos
        assert not any(i in t for t in qnos for i in ids), qnos
        hm = await page.evaluate("() => ({ legend: document.querySelectorAll('.section-page .legend, .legend-inline').length, titled: document.querySelectorAll('#head-marks .mk[title]').length })")
        assert hm["legend"] == 0 and hm["titled"] == 3, f"section hero: marks have tooltips, no repeated legend: {hm}"
    assert not page._errs, page._errs
    await page.context.close()


async def run_checks(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            for fn in (lambda: check_keep_stack(browser, base),
                       lambda: check_keep_stack(browser, base, reduced=True),
                       lambda: check_keep_grid_and_mode(browser, base),
                       lambda: check_drawer(browser, base),
                       lambda: check_filter_bar(browser, base),
                       lambda: check_not_sure(browser, base),
                       lambda: check_cram(browser, base),
                       lambda: check_copy_and_band(browser, base)):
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
    print("t_labs_p2: ok")


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv))
    except SkipTest as sk:
        print(f"SKIP t_labs_p2: {sk}")

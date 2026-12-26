"""Pages rebuilt in engine 5.2, on any course: first paint, chapters left out, no daily goal, formulas, methods, writing page."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t_studio import App
from testutil import copy_app, http_server, resolve_app

SHOWN = """()=>[...document.querySelectorAll('body *')].filter(e=>e.offsetParent&&e.children.length===0&&e.textContent.trim()&&!/^(SCRIPT|STYLE)$/.test(e.tagName)).map(e=>e.textContent.trim()).slice(0,5)"""


def t_first_paint_never_shows_the_other_layout(b, base):
    cx = b.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
    cx.route("**/*fonts.g*", lambda r: r.abort())
    cx.add_init_script("try{localStorage['rev-tour-v1']='done'}catch(e){}")
    pg, held = cx.new_page(), []
    pg.route("**/engine/labs.js*", lambda r: held.append(r))
    pg.goto(base + "/index.html", wait_until="commit")
    pg.wait_for_function("window.REVISION&&document.querySelector('#classic-shell')")
    pg.wait_for_timeout(150)
    assert not pg.evaluate(SHOWN), f"seen while the layout is still loading: {pg.evaluate(SHOWN)}"
    held[0].continue_()
    pg.wait_for_function("window.REVISION_LABS&&document.querySelector('#main h1')")
    assert pg.evaluate("()=>[document.querySelectorAll('#classic-shell').length,document.querySelectorAll('#toast').length,document.querySelectorAll('#main').length]") == [1, 1, 1]
    pg.unroute("**/engine/labs.js*")
    pg.route("**/engine/labs.js*", lambda r: r.abort())
    pg.goto(base + "/index.html")
    pg.wait_for_function("!document.querySelector('#classic-shell')")
    assert pg.evaluate(SHOWN), "if the layout can't load, the plain one still opens"
    cx.close()


def t_a_chapter_left_out_leaves_every_list(b, base):
    a = App(b, base)
    chs = a.ev("()=>REVISION._core.C.chapters.map(c=>c.id)")
    if len(chs) < 2:
        return a.close()
    out = a.ev("()=>{const c=REVISION._core.C.chapters[0].id;REVISION._core.U().off=[c];REVISION_LABS._k.touch(true);return {id:c,secs:REVISION_LABS._k.SECS.filter(s=>s.ch===c).map(s=>s.id)}}")
    a.open()
    a.ev("c=>{REVISION._core.U().off=[c];REVISION_LABS._k.touch(true)}", out["id"])
    seen = lambda sel: a.ev("([sel,ids])=>[...document.querySelectorAll(sel)].filter(e=>ids.some(i=>(e.dataset.v||e.getAttribute('href')||e.value||'').split('/').pop()===i)&&!e.closest('details:not([open])')).length", [sel, out["secs"] + [out["id"]]])
    for h in ("#/home", "#/sections", "#/practise", "#/cards", "#/formulas", "#/methods", "#/written", "#/read/" + a.ev("()=>REVISION_LABS._k.mine()[0].id")):
        a.go(h)
        assert not seen("#main a,#main button,#main option,#toc button,#toc a"), f"{h} still offers chapter {out['id']}"
    a.go("#/sections")
    assert a.n("#main .restd") == 1 and a.n("#main .restd[open]") == 0, "left-out chapters wait in one closed group"
    a.ev("()=>{document.querySelector('#main .restd').open=true}")
    assert a.n("#main .restd .srow") == len(out["secs"]) or not out["secs"]
    a.go("#/home")
    assert "Change" in a.text(), "Home says some chapters are left out and where to change it"
    a.close()


def t_goal_can_be_off_and_never_nags(b, base):
    a = App(b, base)
    a.ev("()=>{const E=REVISION._core.Events;E.list().forEach(e=>E.remove(e.id));const d=new Date();d.setDate(d.getDate()+9);E.add({kind:'final',date:REVISION_LABS._k.dkey(d)})}")
    for n in (1, 30, 200):
        a.ev("n=>{REVISION._core.Pace.setGoal('custom',n);REVISION_LABS._k.touch()}", n)
        a.open()
        t = a.text().lower()
        assert not any(w in t for w in ("isn’t time", "isn't time", "not enough", "past the exam", "behind", "too late")), t[:400]
    a.ev("()=>REVISION._core.Pace.setGoal('auto')")
    p = a.ev("()=>REVISION_LABS._k.pace()")
    left = a.ev("()=>REVISION_LABS._k.pool().length")
    assert p["goal"] * 8 >= left, f"auto finishes the day before: {p['goal']} a day for 8 days, {left} questions"
    a.click("#rail [data-a=settings]")
    a.click("#set [data-a=setgo][data-v=exam]")
    a.click("#set [data-a=goal][data-v=off]")
    assert a.ev("()=>REVISION_LABS._k.pace().off===true")
    a.open()
    assert "goal" not in a.text().lower().replace("no daily goal", "") and " a day" not in a.text().lower(), "no goal means no goal on Home"
    a.close()


def t_setup_preview_follows_text_size(b, base):
    a = App(b, base, setup=False)
    size = lambda: a.ev("()=>parseFloat(getComputedStyle(document.querySelector('#setupOv .f-read p')).fontSize)")
    got = []
    for v in ("90", "100", "115", "130", "150"):
        a.ev("v=>{const b=[...document.querySelectorAll('#setupOv [data-act]')].find(b=>/scale|size|fs/.test(b.dataset.act)&&b.dataset.v===v);if(!b)throw Error('no size '+v);b.click()}", v)
        a.pg.wait_for_timeout(700)
        got.append(size())
    assert got == sorted(set(got)), f"each size step shows in the preview: {got}"
    a.close()


def t_formulas_are_typeset_without_losing_a_character(b, base):
    a = App(b, base)
    a.go("#/formulas")
    bad = a.ev("""()=>{const C=REVISION._core.C,o=[],n=h=>{const d=document.createElement('div');d.innerHTML=String(h).replace(/<br\\s*\\/?>/g,' ');return d.textContent.replace(/[\\s·\\u2061-\\u2064]/g,'')};
      ((C.formulas||{}).items||[]).forEach(f=>{const e=document.querySelector('#r-'+CSS.escape(f.id)+' .plate');if(!e)return;if(n(e.innerHTML)!==n(f.f))o.push(f.id+': '+n(f.f)+' -> '+n(e.innerHTML))});return o}""")
    assert not bad, bad[:3]
    for w in (1280, 360):
        a.pg.set_viewport_size({"width": w, "height": 800})
        for h in ["#/formulas"] + a.ev("()=>((REVISION._core.C.frameworks||{}).items||[]).map(f=>'#/methods/'+f.id)"):
            a.go(h)
            cut = a.ev("()=>[...document.querySelectorAll('#main .math .ml')].filter(e=>{const r=document.createRange();r.selectNodeContents(e);let b=e.parentNode;while(b&&getComputedStyle(b).overflowX==='visible')b=b.parentElement;return b&&r.getBoundingClientRect().right>b.getBoundingClientRect().right+1}).map(e=>e.textContent)")
            assert not cut, f"{w}px {h}: cut off: {cut[:2]}"
    a.close()


def t_methods_pair_steps_with_the_worked_numbers(b, base):
    a = App(b, base)
    ids = a.ev("()=>((REVISION._core.C.frameworks||{}).items||[]).map(f=>f.id)")
    for i in ids:
        a.go(f"#/methods/{i}")
        lost = a.ev("""i=>{const f=REVISION._core.C.frameworks.items.find(x=>x.id===i),d=document.createElement('div');d.innerHTML=(f.body||'').replace(/<\\/?(p|li|td|th|br|h\\d|div|tr)\\b[^>]*>/g,' $& ');d.querySelectorAll('svg,style').forEach(e=>e.remove());
          const w=t=>t.toLowerCase().match(/[\\p{L}\\p{N}.,]+/gu)||[],page=new Set(w([...document.querySelectorAll('.doc *')].map(e=>[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.data).join(' ')).join(' ')+' '+document.querySelector('.doc').textContent)),all=document.querySelector('.doc').textContent.toLowerCase().replace(/\\s/g,'');
          return [...new Set(w(d.textContent.replace(/practi[sc]e[^]*$/i,'')))].map(t=>t.replace(/[.,]+$/,'')).filter(t=>t&&!/^(step|steps|worked|example|paper)$/.test(t)&&!page.has(t)&&!/^\\d$/.test(t)&&!all.includes(t)).slice(0,6)}""", i)
        assert not lost, f"{i}: missing from the page: {lost}"
    a.close()


def t_written_page_saves_marks_and_keeps(b, base):
    a = App(b, base)
    a.go("#/written")
    if not a.n(".wq"):
        return a.close()
    a.click(".wq")
    a.pg.wait_for_selector("#dskb textarea")
    a.pg.fill("#dskb textarea", "Quantity falls because buyers switch.")
    assert "5 words" in a.text("#wcnt")
    a.click("#dskb [data-a=wdone]")
    assert a.n(".marks") == 1 and "buyers switch" in a.text(".ans")
    here = a.pg.url
    a.pg.reload()
    a.pg.wait_for_function("window.REVISION_LABS&&document.querySelector('#main h1')")
    assert a.pg.url == here and "buyers switch" in a.ev("()=>document.querySelector('#main').textContent+[...document.querySelectorAll('textarea')].map(t=>t.value).join()"), "the answer survives a reload"
    a.close()


def main():
    app = resolve_app(sys.argv)
    tests = [(k, v) for k, v in globals().items() if k.startswith("t_") and callable(v)]
    fails = []
    with copy_app(app) as tmp, http_server(tmp) as (_, base), sync_playwright() as p:
        b = p.chromium.launch()
        for name, fn in tests:
            try:
                fn(b, base)
                print("ok  ", name)
            except Exception as e:  # noqa: BLE001
                fails.append(name)
                print("FAIL", name + ":", type(e).__name__ + ":", str(e)[:400])
        b.close()
    print(f"{len(fails)} of {len(tests)} failed" if fails else f"all {len(tests)} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

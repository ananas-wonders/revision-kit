"""Walks the app the way a student does, on any course. It doesn't test one feature: it looks for kinds of sloppiness.
A control that changes nothing, a page that flashes while files load, a choice that is forgotten, alarming or broken wording,
and content that is longer than anyone planned for. Rules and examples: references/visual-review.md"""
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t_studio import App
from testutil import copy_app, http_server, resolve_app

# Words that blame or alarm, and text that means a value was missing.
ALARM = r"isn.t (enough )?time|not enough time|too late|running out|behind schedule|you.re behind|falling behind|past the exam|you failed|hurry|panic|warning:|unfortunately|oops"
BROKEN = r"\bundefined\b|\bNaN\b|\[object|\bnull\b|\bInfinity\b|\b1 (questions|days|sections|cards|chapters|mocks|answers|minutes|words)\b|(?<![\d.,])0 (days|minutes) (to|left)|\$\{|\{\{|<!--"

# What a student can see, with the things a setting could change about it: words, size, colours, order.
WORLD = """()=>{const cs=(e,p)=>getComputedStyle(e)[p],o=[];document.querySelectorAll('#app *').forEach(e=>{if(!e.offsetParent||e.closest('dialog,svg'))return;const t=[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.data.trim()).join(' ').trim();if(t||e.matches('button,a,i'))o.push(t+'|'+cs(e,'fontSize')+cs(e,'color')+cs(e,'backgroundColor'))});return o.join('\\n')}"""
PLACES = "()=>{const K=REVISION_LABS._k,s=K.mine()[0]||K.SECS[0],q=K.QS.find(q=>q.type==='mcq')||K.QS[0];return ['#/home','#/sections','#/practise','#/read/'+s.id].concat(q?['#/one/'+q.id]:[])}"

# The sample page in setup: its type size and its colours.
PREVIEW = "()=>[...document.querySelectorAll('#setup .f-read, #setup .f-read *')].filter(e=>e.offsetParent&&!e.closest('svg')).map(e=>{const s=getComputedStyle(e);return s.fontSize+s.color+s.backgroundColor}).join()"

# Controls that rightly change nothing on the page. Everything else has to.
QUIET = {"vib": "felt on a phone, not seen", "evadd": "opens a form", "eved": "opens a form", "export": "saves a file", "import": "opens a file",
         "snew": "needs a server", "tour": "opens setup", "install": "the browser's own dialog", "wipe": "asks first", "erase": "asks first", "sprobe": "asks a server", "setgo": "menu", "setback": "menu", "close": "closes"}


def world(a):
    out = []
    for h in a.ev(PLACES):
        a.go(h)
        out.append(a.ev(WORLD))
    return out


def t_every_setting_changes_something(b, base, root):
    a = App(b, base, color_scheme="dark")          # so that Light is a real change
    a.ev("()=>{const E=REVISION._core.Events,d=new Date();E.list().forEach(e=>E.remove(e.id));d.setDate(d.getDate()+20);E.add({kind:'final',date:REVISION_LABS._k.dkey(d)})}")
    open_ = lambda g: (a.go("#/home"), a.ev("g=>{const s=document.querySelector('#set');if(!s.open)document.querySelector('[data-a=settings]').click();document.querySelector('#set [data-a=setgo][data-v='+g+']').click()}", g))
    dead, tried = [], 0
    open_("exam")
    groups = a.ev("()=>[...document.querySelectorAll('#set [data-a=setgo]')].map(b=>b.dataset.v)")
    for g in groups:
        open_(g)
        ctl = a.ev("""()=>{const seen={};return [...document.querySelectorAll('#set .sp [data-a],#set .sp [data-in]')].map(e=>{const k=e.dataset.a||'in:'+e.dataset.in,v=e.dataset.v||e.value||'';const on=e.getAttribute('aria-pressed')==='true';return {k,v,on}}).filter(c=>!c.on).filter(c=>{seen[c.k]=(seen[c.k]||0)+1;return seen[c.k]<=(c.k==='scale'||c.k==='goal'||c.k==='thset'?9:2)})}""")
        for c in ctl:
            if c["k"] in QUIET:
                continue
            before = world(a)
            open_(g)
            hit = a.ev("""c=>{const e=[...document.querySelectorAll('#set .sp [data-a],#set .sp [data-in]')].find(e=>(e.dataset.a||'in:'+e.dataset.in)===c.k&&(e.dataset.v||e.value||'')===c.v);if(!e)return false;e.click();return true}""", c)
            if not hit:
                continue
            a.pg.wait_for_timeout(40)
            tried += 1
            a.ev("()=>document.querySelector('#set').open&&document.querySelector('#set [data-a=close]').click()")
            if world(a) == before:
                dead.append(f"{g}: {c['k']} {c['v']}".strip())
            # put a left-out item back, so the next one starts from a full course
            if c["k"].startswith("in:"):
                open_(g)
                a.ev("c=>{const e=[...document.querySelectorAll('#set .sp [data-in]')].find(e=>'in:'+e.dataset.in===c.k&&e.value===c.v);if(e)e.click()}", c)
    assert tried > 8, f"only {tried} settings were tried"
    assert not dead, f"changing these does nothing a student can see: {dead}"
    a.close()


def t_every_setup_choice_shows_at_once(b, base, root):
    a = App(b, base, setup=False)
    a.ev("()=>document.querySelector('#cover [data-act=next]').click()")
    a.pg.wait_for_timeout(250)
    # everything on the step except the control's own group: the preview, the totals, the chart
    rest = """c=>{const cs=(e,p)=>getComputedStyle(e)[p],b=[...document.querySelectorAll('#setup [data-act]')].find(e=>e.offsetParent&&e.dataset.act===c.k&&(e.dataset.v||'')===c.v),own=b&&(b.closest('[role=group]')||b),o=[];document.querySelectorAll('#setup *').forEach(e=>{if(!e.offsetParent||(own&&(own.contains(e)||e.contains(own)))||e.closest('svg'))return;const t=[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.data.trim()).join(' ').trim(),r=e.getBoundingClientRect();if(t||e.matches('i,span'))o.push(t+'|'+cs(e,'fontSize')+cs(e,'color')+cs(e,'backgroundColor')+Math.round(r.height))});return o.join('\\n')}"""
    dead, tried = [], 0
    ctl = a.ev("""()=>{const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),own=rgb(REVISION._core.Settings.courseAccent()),near=v=>/^#/.test(v)&&rgb(v).every((x,i)=>Math.abs(x-own[i])<12);
      return [...document.querySelectorAll('#setup [data-act]')].filter(e=>e.offsetParent&&(['ch','src'].includes(e.dataset.act)||['set-theme','set-accent','set-fs','goal','noexam','inc','dec'].includes(e.dataset.act)&&e.getAttribute('aria-pressed')!=='true')&&!near(e.dataset.v||'')).map(e=>({k:e.dataset.act,v:e.dataset.v||''}))}""")
    for c in ctl:
        if c["k"] == "set-theme" and c["v"] != "dark":      # Light and Device can equal the theme already on
            continue
        look = c["k"].startswith("set-")          # on the Appearance step only the preview counts, not a label that repeats the choice
        before = a.ev(PREVIEW if look else rest, c)
        a.ev("c=>[...document.querySelectorAll('#setup [data-act]')].find(e=>e.offsetParent&&e.dataset.act===c.k&&(e.dataset.v||'')===c.v).click()", c)
        a.pg.wait_for_timeout(460 if look else 120)
        tried += 1
        if a.ev(PREVIEW if look else rest, c) == before:
            dead.append(f"{c['k']} {c['v']}".strip())
    assert tried > 8, f"only {tried} choices were tried"
    assert not dead, f"choosing these changes nothing but the button itself: {dead}"
    a.close()


def t_nothing_flashes_while_files_load(b, base, root):
    see = """()=>{const v=e=>{const s=getComputedStyle(e);return e.offsetParent&&s.visibility!=='hidden'&&+s.opacity>.05};
      const t=[...document.querySelectorAll('body *')].filter(e=>e.children.length===0&&e.textContent.trim()&&!/^(SCRIPT|STYLE|NOSCRIPT|TITLE)$/.test(e.tagName)&&!e.closest('svg')&&v(e)).map(e=>e.textContent.trim());
      return document.body?{t:t.slice(0,400),on:document.body.classList.contains('labs-on'),bg:getComputedStyle(document.documentElement).backgroundColor+getComputedStyle(document.body).backgroundColor,css:[...document.styleSheets].length}:null}"""
    bad = []
    for who in ("new", "returning"):
        for slow in ("labs.js", "labs.css", "app.css", "course.js"):
            cx = b.new_context(viewport={"width": 1280, "height": 800}, color_scheme="dark", service_workers="block")
            cx.route("**/*fonts.g*", lambda r: r.abort())
            cx.add_init_script("try{localStorage['rev-theme']='dark'" + (";localStorage['rev-tour-v1']='done'" if who == "returning" else "") + "}catch(e){}")
            pg, held = cx.new_page(), []
            pg.route(f"**/{slow}*", lambda r: held.append(r))
            pg.goto(base + "/index.html", wait_until="commit")
            frames, t0 = [], time.time()
            while time.time() - t0 < 2.2:
                try:
                    f = pg.evaluate(see)
                except Exception:  # noqa: BLE001  the page is between documents
                    f = None
                if f:
                    frames.append(f)
                if held and time.time() - t0 > .7:
                    held.pop().continue_()
                pg.wait_for_timeout(45)
            assert frames and frames[-1]["t"], f"{who}, {slow} slow: nothing on screen after 2 seconds"
            end = set(frames[-1]["t"])
            for f in frames:
                odd = [x for x in f["t"] if x not in end and not re.fullmatch(r"[\d,.%\s]+", x)]
                if len(odd) > 3:
                    bad.append(f"{who} student, {slow} slow: {len(odd)} texts appear and then vanish, such as {odd[:3]}")
                    break
            if frames[-1]["on"] and any(f["t"] and not f["on"] for f in frames):
                bad.append(f"{who} student, {slow} slow: the page is drawn before its layout is ready")
            cx.close()
    assert not bad, bad


def t_every_situation_is_calm_and_complete(b, base, root):
    # a big course is where the arithmetic gets frightening, so every course is tested as one
    with (root / "course" / "course.js").open("a", encoding="utf-8") as f:
        f.write("\n;(()=>{const C=window.COURSE,m=C.questions.filter(q=>q.type==='mcq');for(let i=C.questions.length;m.length&&i<1500;i++)C.questions.push(Object.assign({},m[i%m.length],{id:'walk-'+i,dup:undefined}))})();")
    a = App(b, base)
    set_day = "n=>{const E=REVISION._core.Events;E.list().forEach(e=>E.remove(e.id));if(n!==null){const d=new Date();d.setDate(d.getDate()+n);E.add({kind:'final',date:REVISION_LABS._k.dkey(d)})}}"
    bad = []

    def read(label):
        for h in ("#/home", "#/practise", "#/sections", "#/cards"):
            a.go(h)
            t = a.text()
            for rx, what in ((ALARM, "alarming"), (BROKEN, "broken")):
                m = re.search(rx, t, re.I if what == "alarming" else 0)
                if m:
                    bad.append(f"{label} {h}: {what}: “{t[max(0, m.start() - 40):m.end() + 30]}”".replace("\n", " "))
        a.ev("()=>{document.querySelector('[data-a=settings]').click();document.querySelector('#set [data-a=setgo][data-v=exam]').click()}")
        t = a.text("#set")
        m = re.search(ALARM, t, re.I) or re.search(BROKEN, t)
        if m:
            bad.append(f"{label} Settings: “{t[max(0, m.start() - 40):m.end() + 30]}”".replace("\n", " "))
        a.ev("()=>document.querySelector('#set [data-a=close]').click()")

    for done in ("nothing", "one", "everything"):
        if done != "nothing":
            a.ev("n=>{const K=REVISION_LABS._k;K.QS.slice(0,n).forEach(q=>K.record(q,q.a||'x',1,false));if(n>1)K.CARDS.forEach(c=>{REVISION._core.P().cards[c.id]={k:1,t:Date.now()}});K.touch(true)}", 1 if done == "one" else 1e9)
        for n in (None, -5, 0, 1, 2, 3, 30):
            a.ev(set_day, n)
            for g, k in (("auto", 0), ("custom", 200), ("custom", 5), ("off", 0)):
                a.ev("([g,k])=>{REVISION._core.Pace.setGoal(g,k);REVISION_LABS._k.touch()}", [g, k])
                a.go("#/practise")
                read(f"{done} done, exam {'not set' if n is None else f'in {n} days'}, goal {g} {k or ''}:") if g != "custom" or n in (1, 3) else None
    a.close()
    a = App(b, base, setup=False)
    a.ev("()=>document.querySelector('#cover [data-act=next]').click()")
    for _ in range(2):
        a.pg.wait_for_timeout(250)
        a.ev("()=>[...document.querySelectorAll('#setupOv button')].filter(b=>b.offsetParent&&/Continue|Next/.test(b.textContent)).pop().click()")
    a.pg.wait_for_timeout(250)
    for n in (1, 3, 9, 30):
        a.ev(set_day, n)
        for g in ("light", "sprint", "auto", "custom"):
            a.ev("g=>[...document.querySelectorAll('#setup [data-act=goal]')].find(e=>e.dataset.v===g).click()", g)
            a.pg.wait_for_timeout(40)
            t = a.text("#setup")
            m = re.search(ALARM, t, re.I) or re.search(BROKEN, t)
            if m:
                bad.append(f"setup, exam in {n} days, goal {g}: “{t[max(0, m.start() - 40):m.end() + 30]}”".replace("\n", " "))
    a.close()
    assert not bad, f"{len(bad)} found: {bad[:4]}"


def t_the_plan_adds_up(b, base, root):
    """what Home promises is what the arithmetic gives: the finish day, and no work planned after it"""
    a = App(b, base)
    for days in (4, 12, 40):
        for g, k in (("auto", 0), ("custom", 5), ("custom", 50)):
            a.ev("([n,g,k])=>{const E=REVISION._core.Events,d=new Date();E.list().forEach(e=>E.remove(e.id));d.setDate(d.getDate()+n);E.add({kind:'final',date:REVISION_LABS._k.dkey(d)});REVISION._core.Pace.setGoal(g,k);REVISION_LABS._k.touch()}", [days, g, k])
            a.open("#/home")
            p = a.ev("()=>{const p=REVISION_LABS._k.pace();return {goal:p.goal,left:p.left,bars:document.querySelectorAll('.plot .bar.plan').length}}")
            need = max(0, -(-(p["left"] - p["goal"]) // p["goal"]))
            assert p["bars"] <= need and p["bars"] >= min(need, days - 2, 29), f"{days} days, goal {g} {k}: {p['left']} left at {p['goal']} a day needs {need} more days, the chart plans {p['bars']}"
    a.close()


def t_sets_never_ask_about_what_was_left_out(b, base, root):
    a = App(b, base)
    out = a.ev("()=>{const K=REVISION_LABS._k,c=REVISION._core.C.chapters;if(c.length<2)return null;REVISION._core.U().off=c.slice(1).map(x=>x.id);K.touch(true);return c[0].id}")
    if out:
        for h in ("#/run/smart/20", "#/run/due/20", "#/run/new/20", "#/run/quick/5"):
            a.go(h)
            wrong = a.ev("()=>{const e=document.querySelector('[data-ctx=run]');if(!e)return 0;const K=REVISION_LABS._k;const r=REVISION._core.U().run;return ((r&&r.ids)||[]).filter(i=>!K.inScope(K.Q[i].ch)).length}")
            assert not wrong, f"{h}: {wrong} questions from chapters the student left out"
    a.close()


def t_long_content_still_fits(b, base, root):
    cjs = root / "course" / "course.js"
    raw = cjs.read_text(encoding="utf-8")
    long_f = "Combined weighted total cost per unit = (fixed cost + variable cost per unit × quantity produced + overhead allocated by department) ÷ (quantity produced − units rejected at inspection) × (1 + inflation rate) − subsidy per unit + transport"
    cjs.write_text(raw + """
;(()=>{const C=window.COURSE,W='Counterrevolutionaryinstitutionalisationprocesses';C.sections&&C.sections[0]&&(C.sections[0].title='The very long name of a section that nobody planned for, which runs on across several lines and ends in '+W);
C.formulas&&C.formulas.items&&C.formulas.items[0]&&(C.formulas.items[0].f=%r);C.chapters[0].title='A chapter with an unusually long name about '+W;
const q=C.questions.find(q=>q.type==='mcq');q&&(q.o[0]=W+' '+q.o[0]+' '.repeat(1)+'and '.repeat(60));const f=C.frameworks&&C.frameworks.items&&C.frameworks.items[0];f&&(f.title+=' '+W)})();""" % long_f, encoding="utf-8")
    try:
        for w in (320, 1280):
            a = App(b, base, w=w, h=720)
            hs = a.ev("()=>{const K=REVISION_LABS._k,C=REVISION._core.C,f=((C.frameworks||{}).items||[])[0],q=K.QS.find(q=>q.type==='mcq');return ['#/home','#/sections','#/formulas','#/practise','#/read/'+K.SECS[0].id].concat(f?['#/methods/'+f.id]:[],q?['#/one/'+q.id]:[])}")
            for h in hs:
                a.go(h)
                over = a.ev("()=>{const W=document.documentElement.clientWidth;return document.documentElement.scrollWidth>W+1?[...document.querySelectorAll('#app *')].filter(e=>e.offsetParent&&e.getBoundingClientRect().right>W+2).map(e=>e.tagName+'.'+String(e.className).slice(0,30)).slice(-2):null}")
                assert not over, f"{w}px {h}: long content pushes the page sideways: {over}"
            a.close()
    finally:
        cjs.write_text(raw, encoding="utf-8")


def main():
    app = resolve_app(sys.argv)
    only = sys.argv[2:]
    tests = [(k, v) for k, v in globals().items() if k.startswith("t_") and callable(v) and (not only or any(o in k for o in only))]

    def one(t):
        name, fn = t
        t0 = time.time()
        with copy_app(app) as tmp, http_server(tmp) as (_, base), sync_playwright() as p:
            b = p.chromium.launch()
            try:
                fn(b, base, tmp)
                return True, f"ok   {name} ({time.time() - t0:.0f}s)"
            except Exception as e:  # noqa: BLE001
                return False, f"FAIL {name}: {type(e).__name__}: {str(e)[:1500]}"
            finally:
                b.close()

    fails = 0
    with ThreadPoolExecutor(3) as ex:
        for good, line in ex.map(one, tests):
            fails += not good
            print(line, flush=True)
    print(f"{fails} of {len(tests)} failed" if fails else f"PASS t_walk ({app.name}: {len(tests)} walks)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

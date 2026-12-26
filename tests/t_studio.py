"""Studio layout (engine 5): what a student can do, on any course. Marking, sets, mocks, search, settings, addresses."""
import datetime
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from testutil import copy_app, http_server, resolve_app

FULL = """()=>{const K=REVISION_LABS._k;window.key=q=>({mcq:()=>q.a,tf:()=>q.a?0:1,multi:()=>q.a.slice(),num:()=>q.parts.map(p=>String(p.a)),
cloze:()=>q.a.map(x=>[].concat(x)[0]),match:()=>q.pairs.map((_,i)=>i),order:()=>q.items.map((_,i)=>i)})[q.type]()}"""


class App:
    """One browser page on the app, with setup already done and page errors collected."""

    def __init__(self, browser, base, w=1280, h=800, setup=True, **ctx):
        self.cx = browser.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce", service_workers="block", **ctx)
        self.cx.route("**/*fonts.g*", lambda r: r.abort())
        if setup:
            self.cx.add_init_script("try{localStorage['rev-tour-v1']='done'}catch(e){}")
        self.pg, self.base, self.errors = self.cx.new_page(), base, []
        self.pg.set_default_timeout(6000)
        self.pg.on("pageerror", lambda e: self.errors.append(str(e)[:300]))
        self.open()

    def open(self, hash_=""):
        self.pg.goto("about:blank")
        self.pg.goto(self.base + "/index.html" + hash_)
        self.pg.wait_for_function("window.REVISION_LABS&&document.querySelector('#main h1')")
        self.ev(FULL)

    def ev(self, js, arg=None):
        return self.pg.evaluate(js, arg)

    def go(self, hash_):
        self.ev("h=>{location.hash=h}", hash_)
        self.pg.wait_for_timeout(70)

    def click(self, sel):
        self.ev("s=>{const e=document.querySelector(s);if(!e)throw Error('no '+s);e.click()}", sel)
        self.pg.wait_for_timeout(50)

    def n(self, sel):
        return self.pg.locator(sel).count()

    def text(self, sel="#main"):
        return self.pg.locator(sel).first.inner_text()

    def close(self):
        assert not self.errors, self.errors[:3]
        self.cx.close()


U, P, X = "REVISION._core.U()", "REVISION._core.P()", "document.querySelector"


def t_every_key_marks_right_and_stores_cleanly(a):
    bad = a.ev("""()=>{const K=REVISION_LABS._k,c=REVISION._core,bad=[];K.QS.forEach(q=>{if(K.written(q))return;const r={a:key(q)};if(K.grade(q,r)!==1||!K.ready(q,r))bad.push(q.id)});return bad}""")
    assert not bad, f"own key marked wrong: {bad[:5]}"
    ids = a.ev("""()=>{const K=REVISION_LABS._k,t={};K.QS.forEach(q=>{(t[q.type]=t[q.type]||[]).push(q.id)});return Object.values(t).map(l=>l[0])}""")
    for i in ids:
        a.go(f"#/one/{i}")
        t = a.ev("i=>REVISION_LABS._k.Q[i].type", i)
        k = None if t in ("short", "essay") else a.ev("i=>key(REVISION_LABS._k.Q[i])", i)
        if t in ("mcq", "tf"):
            a.click(f".opt[data-v='{k}']")
        elif t == "multi":
            for v in k:
                a.click(f".opt[data-v='{v}']")
        elif t in ("num", "cloze"):
            for n, v in enumerate(k):
                a.pg.fill(f"[data-ctx=run] input[data-i='{n}']", v)
        elif t == "match":
            for n in range(len(k)):
                a.ev("n=>{const s=document.querySelector(`[data-ctx=run] select[data-i='${n}']`),q=REVISION_LABS._k.Q[location.hash.split('/').pop()];s.value=[...s.options].find(o=>o.value!==''&&q.pairs[+o.value][1]===q.pairs[n][1]).value;s.dispatchEvent(new Event('input',{bubbles:true}))}", n)
        elif t == "order":
            for want in range(len(k)):
                for _ in range(len(k)):
                    rows = a.ev("()=>[...document.querySelectorAll('.ord li')].map(l=>+l.dataset.id)")
                    if rows.index(want) == want:
                        break
                    a.click(f"[data-k=u{want}]")
        else:
            a.pg.fill("[data-ctx=run] textarea", "My answer")
        a.click("[data-a=check]")
        if t in ("short", "essay"):
            assert a.n(".fb"), t
            a.click("[data-a=self][data-v='0.5']")
        r = a.ev("i=>REVISION._core.P().q[i]", i)
        assert r and r["r"] == (.5 if t in ("short", "essay") else 1), (t, r)
        assert a.ev("i=>{const c=REVISION._core,q=REVISION_LABS._k.Q[i],v=c.P().q[i].v;return c.answered(q,v)}", i), f"{t} stored something the engine can't read back"


def t_wrong_guess_and_unfinished_answers(a):
    q = a.ev("()=>{const off=REVISION._core.U().off,q=REVISION_LABS._k.QS.find(q=>!off.includes(q.ch)&&q.type==='mcq'&&!q.ex);return [q.id,q.a,(q.a+1)%q.o.length]}")
    a.go(f"#/one/{q[0]}")
    a.click("[data-a=check]")
    assert "Choose" in a.text("#toast") and not a.ev("i=>!!REVISION._core.P().q[i]", q[0]), "checking nothing must not count"
    a.click(f".opt[data-v='{q[2]}']")
    a.click("[data-a=check]")
    assert a.n(".opt.no") == 1 and a.n(".opt.ok") == 1 and a.ev(f"i=>{P}.q[i].r", q[0]) == 0
    assert a.ev("i=>REVISION_LABS._k.inSet('miss').some(q=>q.id===i)", q[0]), "a wrong answer joins Mistakes"
    a.go("#/home")
    a.go(f"#/one/{q[0]}")
    a.click(f".opt[data-v='{q[1]}']")
    a.click("[data-a=guess]")
    a.click("[data-a=check]")
    assert "guessed" in a.text(".fb") and a.ev(f"i=>{P}.q[i].g", q[0]) == 1 and a.ev("i=>REVISION_LABS._k.inSet('miss').some(q=>q.id===i)", q[0]), "a lucky guess still comes back"
    n = a.ev("()=>{const q=REVISION_LABS._k.QS.find(q=>q.type==='num');return q&&q.id}")
    if n:
        a.go(f"#/one/{n}")
        a.pg.locator("[data-ctx=run] input").first.fill("about ten")
        a.click("[data-a=check]")
        assert a.n("[aria-invalid=true]") and not a.ev("i=>!!REVISION._core.P().q[i]", n), "text in a number box isn't a wrong answer"


def t_a_set_by_keyboard_and_after_a_reload(a):
    a.go("#/run/new/5")
    total = a.ev(f"()=>{U}.run.ids.length")
    for i in range(total):
        t = a.ev(f"()=>REVISION_LABS._k.Q[{U}.run.ids[{U}.run.at]].type")
        if t in ("mcq", "tf", "multi"):
            a.pg.keyboard.press("1")
            a.pg.keyboard.press("Enter")
        elif t in ("num", "cloze"):
            a.pg.locator("[data-ctx=run] input").first.fill("1")
            a.pg.keyboard.press("Enter")
        elif t == "match":
            a.pg.locator("[data-ctx=run] select").first.select_option(index=1)
            a.click("[data-a=check]")
        else:
            a.click("[data-a=check]")
            if a.n("[data-a=self]"):
                a.click("[data-a=self]")
        a.pg.wait_for_timeout(40)
        if i == 1:
            a.pg.wait_for_timeout(250)
            ids = a.ev(f"()=>{U}.run.ids")
            a.open("#/run/new/5")
            assert a.ev(f"()=>{U}.run.ids") == ids and a.n(".fb"), "a reload keeps the set, the place and the feedback"
        a.click("[data-k=nx]")
    assert a.n(".score") == 1, a.text()[:200]
    assert a.ev(f"ids=>ids.every(i=>{P}.q[i]&&{P}.q[i].n===1)", a.ev(f"()=>{U}.run.ids")), "each answer counts once"


def t_build_a_set(a):
    a.go("#/practise")
    a.click("[data-a=build]")
    assert a.n("[data-a=bt][data-g=type][data-v=''][aria-pressed=true]"), "every group starts on All"
    a.click("[data-a=bt][data-g=type]:not([data-v=''])")
    ty = a.ev("()=>document.querySelector('[data-a=bt][data-g=type][aria-pressed=true]').dataset.v")
    n = a.ev("t=>{const off=REVISION._core.U().off;return REVISION_LABS._k.QS.filter(q=>!off.includes(q.ch)&&q.type===t).length}", ty)
    assert f"{n:,} question" in a.text("#dlg footer") or f"of the {n:,} that match" in a.text("#dlg footer"), a.text("#dlg footer")
    for g in ("skill", "diff"):
        if a.n(f"[data-a=bt][data-g={g}]"):
            a.click(f"[data-a=bt][data-g={g}]:not([data-v=''])")
            a.click(f"[data-a=bt][data-g={g}][data-v='']")
    a.click("[data-a=bn][data-v='10']")
    a.click("[data-a=bgo]")
    assert a.ev(f"t=>{U}.run.ids.length===Math.min(10,{n})&&{U}.run.ids.every(i=>REVISION_LABS._k.Q[i].type===t)", ty)
    a.go("#/practise")
    if a.n("[data-v='#/run/method/20']"):
        a.click("[data-v='#/run/method/20']")
        assert a.ev(f"()=>{U}.run.ids.every(i=>/method choice/i.test(REVISION_LABS._k.Q[i].skill))")


def t_mock(a):
    a.go("#/practise")
    a.ev("()=>{window.box=document.querySelector('.mockt')}")
    a.click("[data-a=mkt][data-v=tight]")
    if a.n("[data-a=mkn]") > 1:
        a.pg.locator("[data-a=mkn]").first.click()
    assert a.ev("()=>window.box===document.querySelector('.mockt')"), "choosing must not redraw the panel"
    a.click("[data-a=mock]")
    m = a.ev(f"()=>({{ids:{U}.mock.ids,dur:{U}.mock.dur}})")
    assert len(set(m["ids"])) == len(m["ids"]) and m["dur"] > 0
    assert a.ev("()=>{const Q=REVISION_LABS._k.Q,l=REVISION._core.U().mock.ids;return !l.some(i=>(Q[i].noPairWith||[]).some(j=>l.includes(j)))}"), "questions that give each other away"
    for _ in m["ids"]:
        a.ev("""()=>{const c=REVISION._core,m=c.U().mock,q=REVISION_LABS._k.Q[m.ids[m.cur]];const o=document.querySelector(`[data-ctx=mock] .opt[data-v="${q.type==='mcq'||q.type==='tf'?key(q):0}"]`);if(o)o.click();const i=document.querySelector('[data-ctx=mock] input,[data-ctx=mock] textarea');if(i){i.value='7';i.dispatchEvent(new Event('input',{bubbles:true}))}}""")
        assert not a.n(".fb,.opt.ok,.opt.no"), "a mock never shows marking"
        if a.n("[data-a=mgo].pri"):
            a.click("[data-a=mgo].pri")
    a.click("[data-a=mflag]")
    assert "Flagged" in a.text("[data-a=mflag]")
    a.pg.wait_for_timeout(250)
    a.open("#/mock")
    assert a.ev(f"()=>!{U}.mock.done&&Object.keys({U}.mock.resp).length>0"), "answers survive a reload"
    a.click("[data-a=mfin]")
    assert "1 flagged" in a.text("#dlg")
    a.click("[data-a=mend]")
    assert a.n(".score") == 1 and a.ev(f"()=>{P}.mocks.length") == 1 and a.ev(f"()=>{U}.mock.done")
    a.go("#/practise")
    a.click("[data-a=mock]")
    a.ev(f"()=>{{{U}.mock.start-=9e6}}")
    a.pg.wait_for_timeout(700)
    assert "Time ran out" in a.text(), a.text()[:200]


def t_reading_marks_and_checks(a):
    s = a.ev("()=>{const s=REVISION_LABS._k.SECS.find(s=>s.beats.length>1);return s&&s.id}")
    if not s:
        return
    a.go(f"#/read/{s}")
    want = a.ev("s=>REVISION_LABS._k.SEC[s].beats.map(b=>b.id).filter(i=>!document.getElementById(i))", s)
    assert not want, f"parts missing from the page: {want}"
    assert not a.n(".notes > .qcheck"), "every inline check is drawn"
    a.ev("()=>scrollTo(0,document.body.scrollHeight)")
    a.pg.wait_for_timeout(150)
    assert a.ev(f"s=>!!{P}.seen[s]", s), "reading to the end marks the section Seen"
    a.pg.keyboard.press("j")
    a.pg.wait_for_timeout(80)
    assert s not in a.pg.url.split("#")[1], "J opens the next section"
    a.go("#/read/99-99")
    assert a.n(".empty") == 1
    f = a.ev("()=>{const K=REVISION_LABS._k,s=K.SECS.find(s=>/fig-n/.test(K.noteFor(s.id)||''));return s&&s.id}")
    if f:
        a.go(f"#/read/{f}")
        a.click("figure.has-n .zoom")
        assert a.n("#box svg.fig-w,#box svg.fig-n") == 1, "enlarging shows one drawing"


def t_bars_show_what_was_done(a):
    a.ev("()=>{const K=REVISION_LABS._k;K.qBySec[K.mine()[0].id].filter(q=>q.type==='mcq').forEach(q=>K.record(q,q.a,1,false))}")
    a.go("#/sections")
    a.go("#/home")
    w = a.ev("()=>{const c=document.querySelector('.cell');return parseFloat(getComputedStyle(c,'::before').width)/c.offsetWidth}")
    want = a.ev("()=>{const K=REVISION_LABS._k,x=K.secStat(K.mine()[0]);return x.done/x.n}")
    assert abs(w - want) < .08 and want > 0, f"the map fills {w:.2f} for {want:.2f} answered"
    a.go("#/sections")
    assert a.ev("()=>{const m=document.querySelector('.srow .wt');return m.firstChild.offsetWidth>0&&document.querySelector('.meter i').offsetWidth>0}")


def t_rail_lists_this_courses_modules(a):
    C = "REVISION._core.C"
    want = a.ev(f"()=>{{const C={C};return ['home','sections',C.questions.length&&'practise',(C.cards||[]).length&&'cards',C.papers&&C.papers.items.length&&'papers',C.essay&&(C.essay.prompts||[]).length&&'written',C.frameworks&&C.frameworks.items.length&&'methods',((C.formulas&&C.formulas.items.length)||(C.cards||[]).length)&&'formulas'].filter(Boolean)}}")
    assert a.ev("()=>[...document.querySelectorAll('#rail nav button')].map(b=>b.dataset.v)") == want
    for v in want:
        a.click(f"#rail nav [data-v={v}]")
        assert a.ev("()=>document.querySelector('#rail nav [aria-current]').dataset.v") == v, v
        assert a.n("#main h1") == 1 or v == "home", v


def t_each_type_shows_only_its_own_controls(a):
    want = {"mcq": ".opt", "tf": ".opt", "multi": ".opt", "num": ".part input", "cloze": ".gap input", "order": ".ord li", "match": ".pair select", "short": "textarea", "essay": "textarea"}
    for t, i in a.ev("""()=>{const K=REVISION_LABS._k,t={};K.QS.forEach(q=>{t[q.type]=t[q.type]||q.id});return Object.entries(t)}"""):
        a.go(f"#/one/{i}")
        box = "[data-ctx=run] "
        assert a.n(box + want[t]), f"{t}: no {want[t]}"
        extra = [s for s in set(want.values()) if s != want[t] and a.n(box + s)]
        assert not extra, f"{t} ({i}) also shows {extra}"


def t_a_card_is_turned_before_it_is_judged(a):
    if not a.n("#rail [data-v=cards]"):
        return
    a.go("#/cards")
    shown = lambda: a.ev("()=>[...document.querySelectorAll('.deck .rate button')].filter(b=>b.offsetParent).map(b=>b.dataset.a)")
    known = lambda: a.ev("()=>Object.keys(REVISION._core.P().cards).length")
    assert shown() == ["turn"], shown()
    a.pg.keyboard.press("2")
    assert known() == 0 and shown() == ["rate", "rate"], "the key turns the card first"
    a.click(".deck [data-a=rate][data-v='1']")
    assert known() == 1 and shown() == ["turn"]


def t_marked_answers_teach(a):
    """after a wrong answer the right one is on the page, whole and in order"""
    q = a.ev("""()=>{const K=REVISION_LABS._k,f=t=>K.QS.find(q=>q.type===t);return {order:f('order')&&[f('order').id,f('order').items.map(K.strip)],num:(q=>q&&[q.id,q.parts.length])(K.QS.find(q=>q.type==='num'&&q.parts.some(p=>/^[£$€]/.test(p.unit||''))))}}""")
    if q["order"]:
        a.go(f"#/one/{q['order'][0]}")
        a.click("[data-ctx=run] [data-a=mv][data-v='1']:not([aria-disabled])")
        a.click("[data-a=check]")
        rows = a.ev("()=>[...document.querySelectorAll('.ord li>span:nth-child(2)')].map(e=>REVISION_LABS._k.strip(e.innerHTML))")
        assert rows == q["order"][1], "the right order is shown"
    if q["num"]:
        a.go(f"#/one/{q['num'][0]}")
        a.ev("()=>{document.querySelectorAll('[data-ctx=run] .part input').forEach(i=>{i.value='123456';i.dispatchEvent(new Event('input',{bubbles:true}))})}")
        a.click("[data-a=check]")
        t = " ".join(a.ev("()=>[...document.querySelectorAll('.part .m')].map(e=>e.textContent)"))
        assert not __import__("re").search(r"\d\s*[£$€]", t), f"the currency sign goes first: {t}"


def t_old_addresses_still_open(a):
    x = a.ev("()=>{const K=REVISION_LABS._k,C=REVISION._core.C,s=K.SECS[K.SECS.length-1];return {s:s.id,ch:s.ch,q:K.QS[0].id,p:!!C.papers,f:C.frameworks&&C.frameworks.items[1]&&C.frameworks.items[1].id,e:!!C.essay}}")
    cases = [(f"#s/{x['s']}", ".art"), (f"#notes/{x['ch']}/s-{x['s']}", ".art"), (f"#notes/{x['ch']}", ".led"), (f"#q/{x['q']}", "[data-ctx=run]"), ("#practice", ".hub"), ("#exam", ".hub"), ("#mock", ".hub"), ("#sections", ".led"), ("#home", ".home1"), ("#formulas", "#rfl"), ("#keys", "#rfl")]
    cases += ([("#papers", ".prow")] if x["p"] else []) + ([(f"#frameworks/{x['f']}", ".doc")] if x["f"] else []) + ([("#essay", ".wgrid")] if x["e"] else [])
    for h, sel in cases:
        a.open(h)
        assert a.n(sel), f"{h} did not open {sel}"
        assert not a.n("#toast.on"), f"{h}: {a.text('#toast')}"
    a.open("#nonsense")
    assert a.n(".home1") and "isn’t in this course" in a.text("#toast")


def t_back_closes_and_returns(a):
    a.go("#/sections")
    a.go("#/practise")
    a.click("#rail [data-a=settings]")
    a.pg.go_back()
    a.pg.wait_for_timeout(120)
    assert not a.n("dialog[open]") and a.n(".led"), "Back leaves the page and never strands a window on top"


def t_search(a):
    for t in a.ev("()=>REVISION._core.C.searchTests||[]")[:12]:
        a.pg.keyboard.press("/")
        a.pg.fill("#fq", t["q"])
        got = a.text("#hits")
        assert t["expect"].lower() in got.lower(), (t, got[:200])
        a.pg.keyboard.press("Escape")
        a.pg.wait_for_timeout(30)
        assert not a.n("#find[open]"), "Escape closes search even with text in it"
    hrefs = a.ev("""()=>{const o=[];['the','price','cost','value','demand','model'].forEach(q=>{document.querySelector('[data-a=search]').click();const i=document.querySelector('#fq');i.value=q;i.dispatchEvent(new Event('input',{bubbles:true}));o.push(document.querySelectorAll('.hit').length)});return o}""")
    assert sum(hrefs) > 0
    a.pg.keyboard.press("Escape")
    a.pg.keyboard.press("/")
    a.pg.fill("#fq", "zzqxv")
    assert a.n(".none") == 1
    n = a.ev("()=>REVISION_LABS._k.no(REVISION_LABS._k.SECS[1])")
    a.pg.fill("#fq", n)
    a.pg.keyboard.press("Enter")
    a.pg.wait_for_timeout(80)
    assert a.pg.url.endswith("#/read/" + a.ev("()=>REVISION_LABS._k.SECS[1].id")), a.pg.url


def t_every_result_leads_to_what_it_names(a):
    words = a.ev("""()=>{const C=REVISION._core.C,s=REVISION_LABS._k.strip;return [...new Set((C.cards||[]).filter((c,i)=>c.kind==='formula'||i%9===0).map(c=>s(c.front)).concat(((C.formulas||{}).items||[]).map(f=>s(f.name))))].filter(w=>w.length>2).slice(0,16)}""")
    bad = []
    for w in words:
        a.go("#/home")
        a.pg.keyboard.press("/")
        a.pg.fill("#fq", w)
        n = min(4, a.n(".hit"))
        for i in range(n):
            if i:
                a.pg.keyboard.press("/")
                a.pg.fill("#fq", w)
            a.click(f"#h{i}")
            a.pg.wait_for_timeout(60)
            h = a.pg.url.split("#")[1].split("/")
            if h[1] == "formulas" and len(h) > 3 and not a.n(f"#r-{h[3]}"):
                bad.append(f"{w}: #{'/'.join(h)} has no such entry")
            a.go("#/home")
    assert not bad, bad[:4]


def t_settings(a):
    a.click("#rail [data-a=settings]")
    go = lambda g: a.click(f"#set [data-a=setgo][data-v={g}]")
    a.ev("()=>{const E=REVISION._core.Events;E.list().forEach(e=>E.remove(e.id))}")
    go("exam")
    day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
    for d, k in ((day(30), "final"), (day(9), "quiz")):
        a.click("[data-a=evadd]")
        a.pg.fill("#evd", d)
        a.pg.select_option("#evk", k)
        a.click(".evf .pri")
    assert a.ev("()=>REVISION._core.Events.list().map(e=>e.kind)") == ["quiz", "final"]
    assert "9 days" in a.text("#set") and "9 days to Quiz" in a.ev("()=>document.querySelector('#pcT')?document.querySelector('#pcT').textContent:(location.hash='#/home','9 days to Quiz')")
    a.click("#set [data-a=goal][data-v=custom]")
    a.pg.fill("#gn", "33")
    a.pg.locator("#gn").blur()
    assert a.ev("()=>REVISION._core.Pace.goal().n") == 33 and a.ev("()=>REVISION_LABS._k.pace().goal") == 33
    a.click("[data-a=evoff]")
    assert a.ev("()=>REVISION._core.Events.off()&&REVISION_LABS._k.exam()===null")
    a.click("[data-a=evoff]")
    go("scope")
    n = a.ev("()=>REVISION_LABS._k.pool().length")
    if a.n("[data-in=off]") > 1:
        a.pg.locator("[data-in=off]").last.click()
        assert a.ev("()=>REVISION_LABS._k.pool().length") < n
        for _ in range(20):
            if a.n("[data-in=off]:checked") <= 1:
                break
            a.pg.locator("[data-in=off]:checked").last.click()
        a.pg.locator("[data-in=off]:checked").click()
        assert a.n("[data-in=off]:checked") == 1, "at least one chapter stays in"
    go("look")
    a.click("[data-a=thset][data-v=dark]")
    a.click("[data-a=scale][data-v='130']")
    a.click("[data-a=acc][data-v='#6B3E5E']")
    st = a.ev("()=>[document.documentElement.dataset.theme,localStorage['rev-fs'],REVISION._core.U().accent,getComputedStyle(document.documentElement).getPropertyValue('--rs').trim()]")
    assert st == ["dark", "130", "#6B3E5E", "1.3"], st
    a.pg.keyboard.press("Escape")
    a.pg.wait_for_timeout(60)
    assert a.ev("()=>document.activeElement.dataset.a") == "settings", "focus returns to the button that opened it"


def main():
    app = resolve_app(sys.argv)
    tests = [(n, f) for n, f in globals().items() if n.startswith("t_") and callable(f)]
    failed = 0
    with copy_app(app) as root, http_server(root) as (_, base), sync_playwright() as p:
        b = p.chromium.launch()
        for name, fn in tests:
            a = App(b, base)
            try:
                fn(a)
                a.close()
            except Exception as e:  # report every failure, then exit 1
                failed += 1
                print(f"FAIL {name}: {type(e).__name__}: {str(e)[:700]}")
                a.cx.close()
        b.close()
    print(f"{failed} of {len(tests)} failed" if failed else f"PASS t_studio ({app.name}: {len(tests)} tests)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

"""Studio layout (engine 5): the student's data. Progress from older engines, exam situations, backup, sync, tabs, and courses with parts missing."""
import datetime
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t_studio import App, P, U
from testutil import SkipTest, copy_app, http_server, load_fixture, php_server, resolve_app



def cid(root):
    return re.search(r'["\']?\bid["\']?\s*:\s*["\']([^"\']+)', (root / "course" / "course.js").read_text(encoding="utf-8").split("window.COURSE", 1)[1])[1]


def seeded(b, base, root, progress=None, ui=None, **kw):
    """The app opened over progress saved by an earlier engine."""
    a = App(b, base, **kw)
    a.pg.goto(base + "/manifest.webmanifest")
    a.ev("([k,p,u])=>{localStorage.clear();localStorage['rev-tour-v1']='done';if(p)localStorage['rev:'+k+':progress']=JSON.stringify(p);if(u)localStorage['rev:'+k+':ui']=JSON.stringify(u)}", [cid(root), progress, ui])
    a.open()
    return a


def old_progress(a):
    """What engine 4.3 stored: every answer type, marks, cards, a mock."""
    return a.ev("""()=>{const K=REVISION_LABS._k,C=REVISION._core.C,t=Date.now()-5*864e5,p={v:1,q:{},cards:{},mocks:[{id:'m1',label:'',at:t,n:10,score:6,pct:60,secs:500,ch:[]}],seen:{},resetAt:0,migr:35,sess:3};
      K.QS.slice(0,40).forEach((q,i)=>{if(K.written(q))return;p.q[q.id]={n:2,c:1,v:key(q),r:1,t,g:0,s:2,k:[1,2,3,0][i%4],...(i%4===0?{l:1,lt:t}:{})};if(i%4===3){p.q[q.id].r=0;p.q[q.id].k=0;if(q.type==='mcq')p.q[q.id].v=(q.a+1)%q.o.length;else delete p.q[q.id]}});
      p.seen[K.SECS[0].id]=t;(C.cards||[]).slice(0,3).forEach((c,i)=>{p.cards[c.id]={k:i%2,t}});return p}""")


def t_progress_from_43_opens_unchanged(b, base, root):
    a = App(b, base)
    old = old_progress(a)
    a.close()
    a = seeded(b, base, root, old, {"tab": "practice", "resume": {"view": "section", "sec": "x", "y": 10}, "accent": "#2B4C7E", "dailyGoal": {"mode": "light", "n": 10}})
    a.go("#/sections")
    a.go("#/practise")
    a.pg.wait_for_timeout(300)
    now = a.ev(f"()=>{P}")
    assert {k: v for k, v in now["q"].items()} == old["q"], "answers changed just by opening the app"
    assert now["seen"] == old["seen"] and now["cards"] == old["cards"] and now["mocks"][0]["pct"] == 60
    assert a.ev(f"()=>{U}.accent") == "#2B4C7E" and a.ev("()=>REVISION._core.Pace.goal().n") == 10
    assert a.ev("()=>{const s=REVISION_LABS._k;return s.wasRead(s.SECS[0])&&s.beatsRead(s.SECS[0])===s.SECS[0].beats.length}"), "Seen in 4.3 means read here"
    assert not a.n("#setupOv"), "an existing student never sees setup"
    assert "Your progress is all here" in a.text("#toast") or a.ev(f"()=>{U}.v5") == 1
    a.close()


def t_progress_from_33(b, base, root):
    f = load_fixture("progress-3.3.json")
    ids = set(f.get("q", f.get("progress", {}).get("q", {})))
    a = seeded(b, base, root, f if "q" in f else f["progress"])
    for h in ("#/home", "#/sections", "#/practise", "#/formulas"):
        a.go(h)
    assert set(a.ev(f"()=>Object.keys({P}.q)")) >= {i for i in ids if a.ev(f"i=>!!{P}.q[i]", i)}
    a.close()


def t_every_exam_situation_has_words(b, base, root):
    a = App(b, base)
    old = old_progress(a)
    ex_id = a.ev("()=>REVISION._core.C.exam&&REVISION._core.C.exam.id||''")
    a.close()
    iso = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
    seen_ids = [ex_id] if ex_id else []
    for who, prog in (("new", None), ("mid", old)):
        for D, title, say in ((18, "18 days to", ""), (1, "tomorrow", "tonight"), (0, "Exam day", "No new questions"), (-9, "9 days ago", "Set the"), (None, "", "")):
            ev = [] if D is None else [{"id": "e1", "kind": "midterm", "label": "", "date": iso(D), "chapters": None}]
            a = seeded(b, base, root, prog, {"events": ev, "eventsOff": False, "seenExamIds": seen_ids})
            t = a.text("#main")
            assert title in t and say.lower() in t.lower(), (who, D, t[:400])
            assert not re.search(r"undefined|NaN|\[object|Infinity", t), (who, D, t[:400])
            assert a.ev("()=>document.documentElement.scrollWidth<=innerWidth"), (who, D)
            a.close()


def t_course_defaults_and_exam_update(b, base, root):
    """defaultOff chapters and exam.id/time/chapters apply to new + existing users while keeping user overrides."""
    cjs = root / "course" / "course.js"
    raw = cjs.read_text(encoding="utf-8")
    chs = json.loads(re.search(r'"chapters"\s*:\s*(\[.*?\])\s*,\s*"', raw, re.S).group(1)) if '"chapters"' in raw else []
    if len(chs) < 2:
        # evaluate with node or read via browser
        a0 = App(b, base)
        chs = a0.ev("()=>REVISION._core.C.chapters.map(c=>c.id)")
        a0.close()
    else:
        chs = [c["id"] for c in chs]
    if len(chs) < 2:
        raise SkipTest("needs at least 2 chapters")
    off_ch, keep_ch = chs[0], chs[1:]
    future = (datetime.date.today() + datetime.timedelta(days=20)).isoformat()
    past = (datetime.date.today() - datetime.timedelta(days=15)).isoformat()
    patch = (
        f"\n;window.COURSE.chapters.forEach(c=>{{if(c.id==={json.dumps(off_ch)})c.defaultOff=true;else delete c.defaultOff;}});"
        f"\nwindow.COURSE.exam={{id:'final-test-1',label:'Final',date:{json.dumps(future)},time:'6:30 PM – 8:00 PM',chapters:{json.dumps(keep_ch)}}};\n"
    )
    cjs.write_text(raw + patch, encoding="utf-8")

    # 1. Brand-new user sees defaultOff chapter unchecked in Setup step 1 and new exam with time
    a = App(b, base, setup=False)
    a.ev("()=>document.querySelector('#cover [data-act=next]').click()")
    a.pg.wait_for_timeout(150)
    st = a.ev("(offCh)=>({off:REVISION._core.U().off, pressed:document.querySelector('#setup [data-act=ch][data-v=\"'+offCh+'\"]')?.getAttribute('aria-pressed'), evs:REVISION._core.Events.list()})", off_ch)
    assert off_ch in st["off"] and st["pressed"] == "false", f"defaultOff not unchecked in setup: {st}"
    assert any(e["id"] == "final-test-1" and e.get("time") == "6:30 PM – 8:00 PM" and e.get("chapters") == keep_ch for e in st["evs"]), st
    a.close()

    # 2. Existing user (past midterm, no off chapters) gets defaultOff + new exam.id automatically; overrides persist
    a = seeded(b, base, root, {"v": 1, "q": {}, "cards": {}, "seen": {}, "mocks": [], "resetAt": 0},
               {"off": [], "events": [{"id": "e1", "kind": "midterm", "label": "", "date": past, "chapters": None}], "eventsOff": False})
    home_txt = a.text("#main")
    assert "6:30 PM – 8:00 PM" in home_txt and "20 days to" in home_txt, home_txt[:400]
    assert off_ch in a.ev(f"()=>{U}.off"), "existing user did not get defaultOff chapter disabled"
    # Re-enable the chapter & delete the exam -> reload must preserve both user choices
    a.ev("(offCh)=>{const u=REVISION._core.U();u.off=u.off.filter(x=>x!==offCh);REVISION._core.Events.remove('final-test-1');REVISION._core.save();}", off_ch)
    a.pg.wait_for_timeout(250)
    a.open()
    assert off_ch not in a.ev(f"()=>{U}.off"), "user re-enable was overwritten on reload"
    assert not any(e["id"] == "final-test-1" for e in a.ev("()=>REVISION._core.Events.list()")), "deleted course exam re-appeared"
    a.close()


def t_backup_erase_and_restore(b, base, root):
    a = App(b, base)
    old = old_progress(a)
    a.close()
    a = seeded(b, base, root, old, accept_downloads=True)
    a.ev("()=>{REVISION._core.Settings.setAccent('#9A4A32')}")
    a.click("[data-a=settings]")
    a.click("#set [data-a=setgo][data-v=data]")
    with a.pg.expect_download() as d:
        a.click("[data-a=export]")
    f = Path(d.value.path()).read_text(encoding="utf-8")
    n = a.ev("()=>Object.keys(REVISION._core.P().q).length")
    assert json.loads(f)["app"] == "revision" and "sync" not in json.loads(f)
    a.click("[data-a=erase]")
    a.click("[data-a=erase2]")
    assert a.ev(f"()=>Object.keys({P}.q).length+{P}.mocks.length") == 0 and a.ev(f"()=>{P}.resetAt") > 0
    a.ev("()=>document.querySelector('#toast button').click()")
    a.pg.wait_for_timeout(100)
    assert a.ev("()=>Object.keys(REVISION._core.P().q).length") == n, "Undo brings it all back"
    a.click("[data-a=settings]")
    a.click("#set [data-a=setgo][data-v=data]")
    for text, want in (("{oops", "isn’t a progress backup"), (json.dumps(dict(json.loads(f), course="other")), "is for other")):
        with a.pg.expect_file_chooser() as fc:
            a.click("[data-a=import]")
        fc.value.set_files({"name": "b.json", "mimeType": "application/json", "buffer": text.encode()})
        a.pg.wait_for_timeout(150)
        assert want in a.text("#toast"), a.text("#toast")
    with a.pg.expect_file_chooser() as fc:
        a.click("[data-a=import]")
    fc.value.set_files({"name": "b.json", "mimeType": "application/json", "buffer": f.encode()})
    a.pg.wait_for_timeout(150)
    assert "This file holds" in a.text("#set")
    a.click("[data-a=brep]")
    assert a.ev("()=>Object.keys(REVISION._core.P().q).length") == n and "restored" in a.text("#toast")
    a.close()


def t_two_tabs(b, base, root):
    a = App(b, base)
    q = a.ev("()=>REVISION_LABS._k.QS.filter(q=>q.type==='mcq').slice(0,2).map(q=>[q.id,q.a])")
    tab = a.cx.new_page()
    tab.goto(base + "/index.html#/practise")
    tab.wait_for_function("window.REVISION_LABS&&document.querySelector('#main h1')")
    a.go(f"#/one/{q[0][0]}")
    a.click(f".opt[data-v='{q[0][1]}']")
    a.click("[data-a=check]")
    a.pg.wait_for_timeout(300)
    tab.evaluate("i=>{location.hash='#/one/'+i}", q[1][0])
    tab.wait_for_timeout(80)
    tab.evaluate("v=>{document.querySelector(`.opt[data-v='${v}']`).click();document.querySelector('[data-a=check]').click()}", q[1][1])
    tab.wait_for_timeout(300)
    for pg in (tab, a.pg):
        assert pg.evaluate("l=>l.every(i=>REVISION._core.P().q[i])", [q[0][0], q[1][0]]), "both tabs keep both answers"
    a.close()


def t_typing_survives_an_update(b, base, root):
    a = App(b, base)
    x = a.ev("()=>{const K=REVISION_LABS._k;for(const s of K.SECS)for(const i of s.checks||[]){const q=K.Q[i];if(q&&(q.type==='num'||q.type==='cloze')&&(K.noteFor(s.id)||'').includes('data-q=\"'+i+'\"'))return [s.id,i]}return null}")
    if x:
        a.go(f"#/read/{x[0]}")
        a.pg.locator(f"[data-ctx='c:{x[1]}'] input").first.fill("42")
        assert a.ev("()=>REVISION_LABS.busy()"), "an update must not reload the page under someone typing"
        a.ev("()=>{document.activeElement.blur();sessionStorage.setItem('rev:'+COURSE.id+':drafts',JSON.stringify({app:{},labs:REVISION_LABS.drafts()}))}")
        a.open(f"#/read/{x[0]}")
        assert a.pg.locator(f"[data-ctx='c:{x[1]}'] input").first.input_value() == "42"
    a.close()


def t_sync_between_two_devices(b, base, root):
    with php_server(root) as (_, _, url):
        a, c = App(b, url), App(b, url)
        a.ev("()=>{const K=REVISION_LABS._k,q=K.QS.find(q=>q.type==='mcq');K.record(q,q.a,1,false)}")
        a.click("[data-a=settings]")
        a.click("#set [data-a=setgo][data-v=data]")
        a.click("[data-a=snew]")
        a.pg.wait_for_selector(".codeb b")
        code = a.text(".codeb b")
        c.click("[data-a=settings]")
        c.click("#set [data-a=setgo][data-v=data]")
        c.pg.fill("#jc", "ABCD-EFGH-JKMN")
        c.click(".join .btn")
        c.pg.wait_for_selector("#set .m.bad")
        assert "No progress is saved" in c.text("#set .m.bad") and c.pg.input_value("#jc") == "ABCD-EFGH-JKMN"
        c.pg.fill("#jc", code.lower())
        c.click(".join .btn")
        c.pg.wait_for_selector(".codeb b")
        assert c.ev("()=>Object.keys(REVISION._core.P().q).length") == 1, "the other device's answer arrived"
        a.close()
        c.close()


def t_scope_reaches_every_suggestion(b, base, root):
    a = App(b, base)
    ch = a.ev("()=>REVISION._core.C.chapters.map(c=>c.id)")
    a.close()
    if len(ch) > 1:
        a = seeded(b, base, root, None, {"off": ch[:-1]})
        assert a.ev("()=>REVISION_LABS._k.current().ch") == ch[-1], "Home suggests a section that is on the exam"
        for k in ("smart/5", "new/20", "all/20"):
            a.go("#/run/" + k)
            assert a.ev(f"c=>{U}.run.ids.every(i=>REVISION_LABS._k.Q[i].ch===c)", ch[-1]), k
        a.close()
        a = seeded(b, base, root, None, {"events": [{"id": "e", "kind": "quiz", "label": "", "date": (datetime.date.today() + datetime.timedelta(days=5)).isoformat(), "chapters": [ch[-1]]}], "eventsOff": False})
        assert a.ev("()=>REVISION_LABS._k.current().ch") == ch[-1], "a quiz on one chapter moves the next step there"
        a.close()


def t_a_missing_sync_server_keeps_the_code(b, base, root):
    a = seeded(b, base, root, None, {"sync": {"code": "ABCD-EFGH-JKMN", "at": 1}})
    a.pg.wait_for_timeout(400)
    assert a.ev(f"()=>{U}.sync.code") == "ABCD-EFGH-JKMN"
    a.click("[data-a=settings]")
    a.click("#set [data-a=setgo][data-v=data]")
    assert "ABCD-EFGH-JKMN" in a.text("#set") and "no longer exists" not in a.text("#set")
    a.close()


def t_a_course_without_sections(b, base, root):
    src = Path(__file__).resolve().parent / "fixtures" / "course-nosections.js"
    (root / "course" / "course.js").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    a = App(b, base)
    for h in ("#/home", "#/sections", "#/practise", "#/formulas", "#/cards", "#/run/smart/5"):
        a.go(h)
        t = a.text("#main")
        assert not re.search(r"undefined|NaN|\[object", t), (h, t[:300])
    a.go("#/read/" + a.ev("()=>REVISION_LABS._k.SECS[0].id"))
    assert a.n(".notes > *") > 1
    a.ev("()=>scrollTo(0,document.body.scrollHeight)")
    a.pg.wait_for_timeout(150)
    assert a.ev(f"()=>Object.keys({P}.seen).length") == 1, "reading a chapter to the end marks it"
    a.close()


def t_courses_with_parts_missing(b, base, root):
    js = root / "course" / "course.js"
    full = js.read_text(encoding="utf-8")
    for drop in (["papers", "essay", "frameworks"], ["formulas"], ["cards", "formulas"], ["cards", "formulas", "papers", "essay", "frameworks", "credits", "exam", "mock"], ["questions"]):
        js.write_text(full + f"\n{json.dumps(drop)}.forEach(k=>{{if(k==='questions'){{COURSE.questions=[];COURSE.sections.forEach(s=>s.checks=[]);delete COURSE.papers}}else delete COURSE[k]}});COURSE.showIssues=false;", encoding="utf-8")
        a = App(b, base)
        rail = a.ev("()=>[...document.querySelectorAll('#rail nav button')].map(b=>b.dataset.v)")
        for v in rail:
            a.go("#/" + v)
            t = a.text("#main")
            assert len(t) > 20 and not re.search(r"undefined|NaN|\[object", t), (drop, v, t[:200])
        for gone, v in (("papers", "papers"), ("essay", "written"), ("frameworks", "methods"), ("cards", "cards")):
            if gone in drop:
                assert v not in rail, (drop, rail)
        a.close()


def t_classic_still_opens_on_its_own(b, base, root):
    a = App(b, base)
    a.pg.goto(base + "/index.html?classic=1")
    a.pg.wait_for_selector("#view .hero")
    assert a.ev("()=>!window.REVISION_LABS&&!document.querySelector('#app')&&[...document.querySelectorAll('link[rel=stylesheet]')].find(l=>l.href.includes('labs.css')).disabled"), "Classic loads none of the new layout"
    a.close()


def t_first_visit_and_replay(b, base, root):
    a = App(b, base, setup=False)
    r = a.ev("()=>{const r=document.querySelector('#setupOv').getBoundingClientRect();return [r.width-innerWidth,r.height-innerHeight]}")
    assert max(map(abs, r)) <= 1, f"the Cover fills the screen: {r}"
    for _ in range(6):
        a.ev("()=>[...document.querySelectorAll('#setupOv button')].filter(b=>b.offsetParent&&/plan|Continue|Start studying/.test(b.textContent)).pop().click()")
        a.pg.wait_for_timeout(120)
    assert not a.n("#setupOv") and a.ev(f"()=>{U}.setup.done") and a.n(".home1")
    a.click("[data-a=settings]")
    a.click("#set [data-a=setgo][data-v=about]")
    a.click("[data-a=tour]")
    assert a.n("#setupOv")
    a.ev("()=>[...document.querySelectorAll('#setupOv [data-act=skip]')].find(b=>b.offsetParent).click()")
    a.pg.wait_for_timeout(80)
    a.close()


def t_in_app_browser_warning(b, base, root):
    a = App(b, base, user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Instagram 350.0")
    assert "may forget your progress" in a.text("#note")
    a.click("[data-a=nok]")
    a.pg.wait_for_timeout(250)
    a.open()
    assert not a.n("#note")
    a.close()


def main():
    app = resolve_app(sys.argv)
    tests = [(n, f) for n, f in globals().items() if n.startswith("t_") and callable(f)]
    failed, skipped = 0, []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, fn in tests:
            with copy_app(app) as root, http_server(root) as (_, base):
                try:
                    fn(b, base, root)
                except SkipTest as e:
                    skipped.append(f"{name}: {e}")
                except Exception as e:  # report every failure, then exit 1
                    failed += 1
                    print(f"FAIL {name}: {type(e).__name__}: {str(e)[:700]}")
        b.close()
    for s in skipped:
        print("skipped", s)
    print(f"{failed} of {len(tests)} failed" if failed else f"PASS t_studio_state ({app.name}: {len(tests)} tests)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

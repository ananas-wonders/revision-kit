#!/usr/bin/env python3
"""Visual review loop: has someone who didn't build this looked at every page and found it good?

Tests measure what can be measured. They pass on a page that is a wall of text, says something frightening, or simply
looks unfinished. So a reviewer who didn't build the app looks at pictures of it, the way a student would, and says what
is weak. This script takes the pictures, packs what is new or changed, refuses careless reports, and stays OPEN until
every page has passed.

usage:
  python3 scripts/visual_review.py plan   <course-src> <app> [--all]
  python3 scripts/visual_review.py record <course-src> <app> found-1.json [...]
  python3 scripts/visual_review.py status <course-src> <app>
  python3 scripts/visual_review.py decide <course-src> <app> "the choice" --by "who decided"       (a choice the owner has made, so reviewers stop raising it)
  python3 scripts/visual_review.py accept <course-src> <app> <item-id> --by "who decided" --why "reason"   (the person's decision, never the agent's)

Reviewing the engine itself: --engine <folder for the records> instead of <course-src>, with the sample app.
Files, in <course-src>/verification/: look.json (every verdict, kept in git) and look-N/ (packets and pictures, delete when done).
exit code 0 = nothing open, 1 = something open or refused, 2 = could not run.  Guide and rules: references/visual-review.md
"""
import argparse
import base64
import hashlib
import io
import json
import re
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_loop import fp, load_course, plain

KIT = Path(__file__).resolve().parent.parent
MAX_ROUNDS, PACK, TALL = 3, 10, 2600
VIEWS = {'computer': dict(w=1440, h=900, theme='light'), 'phone': dict(w=390, h=844, theme='dark')}
RULES = KIT / 'references' / 'visual-review.md'


# ── what there is to look at ────────────────────────────────────────────────
def course_items(C):
    """[(id, what it is, address, content that decides whether it must be looked at again)]"""
    out, notes = [], C.get('notes') or {}
    off = {c.get('id') for c in C.get('chapters') or [] if c.get('defaultOff')}
    secs = [s for s in C.get('sections') or [] if s.get('ch') not in off]
    names = [C.get('title'), C.get('subtitle'), C.get('credits'), [[c.get('title'), c.get('short')] for c in C.get('chapters') or []], [s.get('title') for s in C.get('sections') or []]]
    out.append(('cover', 'The first thing a new student sees', None, names))
    for p, what in (('home', 'Home, part-way through the course'), ('sections', 'The list of sections'), ('practise', 'Where practice starts')):
        out.append((p, what, f'#/{p}', names + [p]))
    qs = {q['id']: q for q in C.get('questions') or []}
    for s in secs:
        m = re.search(rf'<h3[^>]*\bid="s-{re.escape(s["id"])}"[^>]*>.*?(?=<h3[^>]*\bid="s-|\Z)', notes.get(s['ch'], ''), re.S)
        out.append((f'read:{s["id"]}', f'Reading section {s["id"].replace("-", ".")}, {plain(s.get("title"))}', f'#/read/{s["id"]}', [m[0] if m else '', [qs.get(i) for i in s.get('checks') or []]]))
    keep = lambda l: [x for x in l or [] if x.get('ch') not in off]
    if C.get('cards'):
        out.append(('cards', 'Flashcards', '#/cards', keep(C['cards'])[:12]))
    f = C.get('formulas') or {}
    if f.get('items'):
        out.append(('formulas', 'Reference: formulas', '#/formulas', keep(f['items'])))
    if f.get('symbols'):
        out.append(('symbols', 'Reference: symbols', '#/formulas/symbols', f['symbols']))
    for m in keep((C.get('frameworks') or {}).get('items')):
        out.append((f'method:{m["id"]}', f'Method page: {plain(m.get("title"))}', f'#/methods/{m["id"]}', m))
    e = C.get('essay') or {}
    if e.get('prompts'):
        big = max(keep(e['prompts']) or e['prompts'], key=lambda p: len(json.dumps(p)))
        out.append(('written', 'Written answers: the list', '#/written', [p.get('prompt') for p in e['prompts']]))
        out.append(('written:one', 'Written answers: writing one', f'#/written/prompts/{big["id"]}', big))
        out.append(('written:guide', 'Written answers: how to write it', '#/written/guide', {k: v for k, v in e.items() if k != 'prompts'}))
    if (C.get('papers') or {}).get('items'):
        out.append(('papers', 'Past papers', '#/papers', C['papers']))
    kinds = {}
    for q in keep(C.get('questions')):
        n = len(json.dumps([q.get(k) for k in ('stem', 'o', 'parts', 'pairs', 'items', 'why')]))
        if not q.get('dup') and n > kinds.get(q['type'], (0,))[0]:
            kinds[q['type']] = (n, q)
    for t, (_, q) in sorted(kinds.items()):
        out.append((f'question:{t}', f'The longest question of its kind ({t}), after answering', f'#/one/{q["id"]}', q))
    return out


MID = """()=>{const K=REVISION_LABS._k,E=REVISION._core.Events,d=new Date();E.list().forEach(e=>E.remove(e.id));d.setDate(d.getDate()+16);E.add({kind:'final',date:K.dkey(d)});
K.QS.filter(q=>q.type==='mcq'&&K.inScope(q.ch)).slice(0,60).forEach((q,i)=>K.record(q,i%4?q.a:(q.a+1)%q.o.length,i%4?1:0,i%9===0));K.touch(true)}"""
DAY = "n=>{const E=REVISION._core.Events,d=new Date();E.list().forEach(e=>E.remove(e.id));if(n!==null){d.setDate(d.getDate()+n);E.add({kind:'final',date:REVISION_LABS._k.dkey(d)})}}"
ANSWER = """()=>{const r=document.querySelector('[data-ctx=run]');if(!r)return;const b=[...r.querySelectorAll('.opt')];if(b[1])b[1].click();r.querySelectorAll('input:not([type=checkbox]),textarea').forEach(i=>{i.value=i.tagName==='TEXTAREA'?'Quantity falls because buyers switch to something else.':'12';i.dispatchEvent(new Event('input',{bubbles:true}))});r.querySelectorAll('select').forEach(s=>{s.selectedIndex=1;s.dispatchEvent(new Event('input',{bubbles:true}));s.dispatchEvent(new Event('change',{bubbles:true}))});const c=document.querySelector('[data-a=check]');if(c)c.click()}"""
OPEN = lambda sel: f"()=>{{const e=[...document.querySelectorAll({json.dumps(sel)})].find(x=>x.offsetParent);if(e)e.click()}}"
PANE = lambda g: f"()=>{{[...document.querySelectorAll('[data-a=settings]')].find(b=>b.offsetParent).click();const b=document.querySelector('#set [data-a=setgo][data-v={g}]');if(b)b.click()}}"


def engine_items():
    """Every screen of the engine, and the moments that are easy to forget. (id, what, address, [steps], new student?, text size)"""
    I = [('cover', 'The first thing a new student sees', None, [], True, 100)]
    I += [(f'setup:{n}', f'Setup, step {n} of 5', None, [n], True, 100) for n in range(1, 6)]
    I += [('setup:2:large', 'Setup step 2 with text at 150%', None, [2], True, 150)]
    P = lambda i, what, h, *js, size=100: I.append((i, what, h, list(js), False, size))
    P('home', 'Home, part-way through the course', '#/home')
    P('home:tomorrow', 'Home the day before the exam', '#/home', (DAY, 1))
    P('home:today', 'Home on exam day', '#/home', (DAY, 0))
    P('home:passed', 'Home after the exam', '#/home', (DAY, -5))
    P('home:nodate', 'Home without an exam date', '#/home', (DAY, None))
    P('home:nogoal', 'Home with no daily goal', '#/home', "()=>{REVISION._core.Pace.setGoal('off');REVISION_LABS._k.touch()}")
    P('home:left-out', 'Home with some chapters left out', '#/home', "()=>{REVISION._core.U().off=[REVISION._core.C.chapters[0].id];REVISION_LABS._k.touch(true)}")
    P('home:done', 'Home with everything answered', '#/home', "()=>{const K=REVISION_LABS._k;K.QS.forEach(q=>K.record(q,q.a||'x',1,false));K.touch(true)}")
    P('home:large', 'Home with text at 150%', '#/home', size=150)
    P('sections', 'The list of sections', '#/sections')
    P('sections:left-out', 'The list with some chapters left out, and that group opened', '#/sections', "()=>{REVISION._core.U().off=[REVISION._core.C.chapters[0].id];REVISION_LABS._k.touch(true)}", "()=>{const d=document.querySelector('#main .restd');if(d)d.open=true}")
    P('read:1', 'Reading a section', '#/read/@0')
    P('read:2', 'Reading a section with a chart', '#/read/@4')
    P('practise', 'Where practice starts', '#/practise')
    P('practise:build', 'Building your own set', '#/practise', OPEN('[data-a=build]'))
    for t in ('mcq', 'num', 'match', 'order', 'cloze', 'short'):
        P(f'question:{t}', f'A question ({t}), after answering', f'#/one/%{t}', ANSWER)
    P('question:before', 'A question before answering', '#/one/%multi')
    P('mock', 'A mock exam, just started', '#/practise', OPEN('[data-a=mock]'), OPEN('dialog[open] .btn.pri'))
    P('cards', 'Flashcards', '#/cards')
    P('papers', 'Past papers', '#/papers')
    P('written', 'Written answers: the list', '#/written')
    P('written:one', 'Written answers: writing one', '#/written', OPEN('.wq'))
    P('written:marked', 'Written answers: marking it', '#/written', OPEN('.wq'), "()=>{const t=document.querySelector('#dskb textarea');t.value='The kiosk has the highest expected value, so a risk-neutral manager opens it.';t.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('[data-a=wdone]').click()}")
    P('written:guide', 'Written answers: how to write it', '#/written/guide')
    P('methods', 'A method page', '#/methods')
    for t, n in (('', 'formulas'), ('/symbols', 'symbols'), ('/ideas', 'key ideas'), ('/traps', 'traps')):
        P('ref:' + n.replace(' ', '-'), 'Reference: ' + n, '#/formulas' + t)
    P('search', 'Search, with results', '#/home', OPEN('[data-a=search]'), "()=>{const i=document.querySelector('#fq');i.value='value';i.dispatchEvent(new Event('input',{bubbles:true}))}")
    P('search:none', 'Search that finds nothing', '#/home', OPEN('[data-a=search]'), "()=>{const i=document.querySelector('#fq');i.value='zzqxv';i.dispatchEvent(new Event('input',{bubbles:true}))}")
    for g in ('exam', 'scope', 'look', 'study', 'data', 'about'):
        P(f'settings:{g}', f'Settings: {g}', '#/home', PANE(g))
    return I


# ── taking the pictures ─────────────────────────────────────────────────────
SEE = r"""()=>{const top=document.querySelector('dialog[open]')||document.querySelector('#setupOv')||document.querySelector('#app')||document.body,vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>1&&r.height>1&&s.visibility!=='hidden'&&s.display!=='none'};
const t=[];const w=document.createTreeWalker(top,4);let n;while(n=w.nextNode()){const e=n.parentElement;if(n.data.trim()&&vis(e)&&!e.closest('script,style'))t.push(n.data.trim())}
const words=s=>(s.match(/\S+/g)||[]).length,ps=[...top.querySelectorAll('p,li,dd,td')].filter(e=>vis(e)&&!e.querySelector('p,li,table')).map(e=>words(e.innerText||'')),f=[];
const long=Math.max(0,...ps);if(long>75)f.push('the longest paragraph has '+long+' words');
top.querySelectorAll('[placeholder],select').forEach(e=>{if(vis(e))t.push(e.placeholder||(e.selectedOptions&&e.selectedOptions[0]||{}).text||'')});return{text:t.join(' '),flags:f}}"""


def signature(png):
    """the picture in 24 px squares of grey, small enough to keep"""
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert('L')
    w, h = im.size
    return f'{w}x{h}:' + base64.b64encode(zlib.compress(im.resize((w // 24, h // 24), Image.BOX).tobytes(), 9)).decode()


def alike(a, b):
    """Browsers smooth edges a little differently each time. That isn't a change; a moved line or another word is."""
    if not a or not b or a.split(':')[0] != b.split(':')[0]:
        return False
    x, y = (zlib.decompress(base64.b64decode(t.split(':')[1])) for t in (a, b))
    return max((abs(i - j) for i, j in zip(x, y)), default=0) <= 2


def shoot(app, items, out, engine):
    """One picture per item and view. Everything that varies (the date, chance, motion) is held still, so the same page gives the same picture."""
    from playwright.sync_api import sync_playwright
    sys.path.insert(0, str(KIT / 'tests'))
    from testutil import http_server
    font_dir = KIT / 'tests' / 'fonts'
    css = (font_dir / 'local.css').read_text(encoding='utf-8')

    def one(job):
        view, items = job
        v, got = VIEWS[view], {}
        with http_server(Path(app)) as (_, base), sync_playwright() as p:
            b = p.chromium.launch()

            def page(new, size):
                cx = b.new_context(viewport={'width': v['w'], 'height': v['h']}, is_mobile=view == 'phone', has_touch=view == 'phone', color_scheme=v['theme'], reduced_motion='reduce', service_workers='block')
                cx.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(content_type='text/css', body=css))
                cx.route('http://fonts.local/**', lambda r: r.fulfill(path=str(font_dir / r.request.url.split('/')[-1]), headers={'Access-Control-Allow-Origin': '*', 'Content-Type': 'font/woff2'}))
                cx.add_init_script(f"let _s=7;Math.random=()=>(_s=_s*16807%2147483647)/2147483647;try{{localStorage['rev-fs']='{size}'{'' if new else ';localStorage[' + chr(39) + 'rev-tour-v1' + chr(39) + ']=' + chr(39) + 'done' + chr(39)}}}catch(e){{}}")
                pg = cx.new_page()
                if engine:                              # pictures are compared, so the date stands still; a course is shown as it is today
                    pg.clock.set_fixed_time('2026-03-02T10:00:00')
                pg.goto(base + '/index.html')
                pg.wait_for_function("window.REVISION_LABS&&document.querySelector(%s)" % json.dumps('#cover' if new else '#main h1'))
                pg.evaluate('document.fonts.ready')
                return cx, pg

            def snap(pg, key):
                pg.evaluate("()=>{document.querySelectorAll('.fig-anim').forEach(e=>e.classList.add('fig-in'));document.activeElement&&document.activeElement.blur()}")
                pg.wait_for_timeout(350)
                H = pg.evaluate("()=>{const s=document.querySelector('#setupOv');if(s)return innerHeight+Math.max(0,s.scrollHeight-s.clientHeight);const d=document.querySelector('dialog[open]');if(d)return innerWidth<720?innerHeight+Math.max(0,...[d,...d.querySelectorAll('*')].filter(e=>/auto|scroll/.test(getComputedStyle(e).overflowY)).map(e=>e.scrollHeight-e.clientHeight)):innerHeight;return Math.max(innerHeight,document.documentElement.scrollHeight)}")
                pg.evaluate("()=>document.querySelectorAll('textarea').forEach(t=>{t.style.height=t.style.minHeight=t.offsetHeight+'px'})")
                for _ in range(2 if H > v['h'] else 0):   # twice: a page may grow with its window. A real viewport of that height, so bars that stick to an edge sit where they belong
                    pg.set_viewport_size({'width': v['w'], 'height': min(H, TALL)})
                    pg.wait_for_timeout(120)
                    H = max(H, pg.evaluate("()=>document.documentElement.scrollHeight"))
                name = re.sub(r'[^\w.-]+', '-', key) + f'.{view}.png'
                png = pg.screenshot(path=str(out / name), animations='disabled', caret='hide')
                info = pg.evaluate(SEE)
                got[key] = dict(image=name, sig=signature(png), **info)
                if H > v['h']:
                    pg.set_viewport_size({'width': v['w'], 'height': v['h']})

            shared = None
            for it in items:
                key, _, h, *rest = it
                steps, new, size = (rest if engine else ([ANSWER] if key.startswith('question:') else [], key == 'cover', 100))
                if engine or new:
                    cx, pg = page(new, size)
                elif shared:
                    cx, pg = shared
                else:
                    cx, pg = shared = page(False, 100)
                    pg.evaluate(MID)
                if new:
                    for n in range(steps[0] if steps else 0):
                        pg.wait_for_timeout(420)
                        pg.evaluate("n=>{const b=n?[...document.querySelectorAll('#setupOv button')].filter(b=>b.offsetParent&&/Continue|Next/.test(b.textContent)).pop():document.querySelector('#cover [data-act=next]');if(b)b.click()}", n)
                    pg.wait_for_timeout(500)
                else:
                    if engine:
                        pg.evaluate(MID)
                    if '@' in h:
                        h = h.split('@')[0] + pg.evaluate("n=>{const l=REVISION_LABS._k.mine();return l[Math.min(n,l.length-1)].id}", int(h.split('@')[1]))
                    if '%' in h:
                        h = h.split('%')[0] + (pg.evaluate("t=>{const l=REVISION_LABS._k.QS;return (l.find(q=>q.type===t)||l[0]).id}", h.split('%')[1]))
                    for s in steps:                     # the state first, then the page, then what happens on it
                        if isinstance(s, tuple):
                            pg.evaluate(*s)
                        elif '_k.touch' in s or 'K.touch' in s:
                            pg.evaluate(s)
                    pg.evaluate("h=>{location.hash='#/none';location.hash=h;scrollTo(0,0)}", h)
                    pg.wait_for_timeout(260)
                    pg.evaluate("()=>{const t=document.querySelector('#toast');if(t)t.classList.remove('on')}")
                    for s in steps:
                        if isinstance(s, str) and '_k.touch' not in s and 'K.touch' not in s:
                            pg.evaluate(s)
                            pg.wait_for_timeout(260)
                snap(pg, key)
                if engine or new:
                    cx.close()
            b.close()
        return got

    jobs = [(v, items[i::2]) for v in VIEWS for i in (0, 1)]
    done = {v: {} for v in VIEWS}
    with ThreadPoolExecutor(4) as ex:
        for (v, _), got in zip(jobs, ex.map(one, jobs)):
            done[v].update(got)
    return done


# ── the record ──────────────────────────────────────────────────────────────
class Review:
    def __init__(self, folder, app, engine):
        self.dir, self.app, self.engine = Path(folder), Path(app), engine
        self.path = self.dir / 'look.json'
        self.led = json.loads(self.path.read_text(encoding='utf-8')) if self.path.is_file() else {'required': False, 'round': 0, 'items': {}}

    def save(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.led, indent=1, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf-8')

    def files_fp(self):
        """the engine and sample course as one number: cheap to compare at release time"""
        h = hashlib.sha256()
        for f in sorted([*self.app.glob('engine/*.js'), *self.app.glob('engine/*.css'), self.app / 'course/course.js']):
            h.update(f.name.encode() + re.sub(rb'\d+\.\d+\.\d+', b'', f.read_bytes()))       # a version number changes nothing you can see
        return h.hexdigest()[:16]

    def items(self):
        return engine_items() if self.engine else course_items(load_course(self.app / 'course' / 'course.js'))

    def want(self):
        """{id: fingerprint}. For the engine the fingerprint is the picture itself, known only after plan."""
        if self.engine:
            return {i[0]: self.led['items'].get(i[0], {}).get('fp') for i in self.items()}
        return {i[0]: fp(i[0], i[3]) for i in self.items()}

    def last(self, key, f):
        v = [x for x in self.led['items'].get(key, {}).get('verdicts', []) if x['fp'] == f]
        return v[-1] if v else None

    def open(self):
        return [k for k, f in self.want().items() if not f or (self.last(k, f) or {}).get('verdict') != 'ok']

    def stale(self):
        return self.engine and self.led.get('files') != self.files_fp()

    def passed(self):
        return bool(self.led['items']) and not self.stale() and not self.open()


def summary(folder, app, engine=False):
    """(passed, required, one line) for the build and the release"""
    r = Review(folder, app, engine)
    n = len(r.want())
    if r.passed():
        return True, r.led['required'], f'visual review: PASS, {n} pages looked at'
    left = r.open()
    why = 'the engine has changed since the last review' if r.stale() and r.led['items'] else f'{len(left)} of {n} pages have not passed'
    return False, r.led['required'], f'visual review: OPEN, {why}. Run scripts/visual_review.py plan (references/visual-review.md)'


HOW = {
    'you': 'You are a student opening this app for the first time, and a designer with high standards. You did not build it. Open every picture. Judge only what you see.',
    'ask': ['Is it obvious what this page is for and what to do first?',
            'Could you take it in at a glance, or is it a wall of text?',
            'Do the words help? Look for blame, alarm, filler and anything you would not say to a friend.',
            'Does it look finished: spacing, alignment, sizes, nothing cut off, nothing empty, nothing that looks broken?',
            'On a reading page: does the picture explain the idea before the words do? Say to yourself what it claims.',
            'Is the phone version as good as the computer version?'],
    'verdict': 'Mark each problem "must" true or false. must = a student would be confused, misled, worried or slowed down, would think something is broken, or would call it careless. Not must = polish: it would be nicer another way. fix = at least one must. ok = none. When you hesitate about whether a student would notice, it is a must; when you only prefer it another way, it is polish.',
    'already_decided': 'Choices the owner has made. Do not report them again.',
    'reply': 'Write one JSON file in the shape of "reply_with". "seen": three phrases of two or more words copied exactly from the pictures. "first": what a student would do first here. "weakest": the weakest thing on the page, even when the verdict is ok. For each problem: the rule it breaks (or "other"), whether it is a must, where it is, what is wrong, and what would be better. A fault you see on several pages: report it in full once and name the other pages there.',
}
REPLY = {'reviewer': 'your name or model', 'built_this': False, 'items': [{'id': '…', 'verdict': 'ok | fix', 'first': '…', 'seen': ['…', '…', '…'], 'weakest': '…', 'problems': [{'rule': 'V3', 'must': True, 'where': '…', 'what': '…', 'better': '…'}]}]}


def rules():
    return re.findall(r'^\*\*(V\d+) · (.+?)\*\*', RULES.read_text(encoding='utf-8'), re.M) if RULES.is_file() else []


def plan(r, everything):
    items = r.items()
    if r.led['round'] and not r.engine and not r.open() and not everything:
        print(f'nothing to look at: all {len(items)} pages have passed')
        return 0
    n = r.led['round'] + 1
    out = r.dir / f'look-{n}'
    out.mkdir(parents=True, exist_ok=True)
    todo = items if r.engine or everything else [i for i in items if i[0] in set(r.open())]
    print(f'taking pictures of {len(todo)} pages, on a computer and a phone …', flush=True)
    shots = shoot(r.app, todo, out, r.engine)
    known = {i[0] for i in items}
    r.led['items'] = {k: v for k, v in r.led['items'].items() if k in known}
    want = {} if r.engine else r.want()
    for i in todo:
        rec = r.led['items'].setdefault(i[0], {'verdicts': []})
        if r.engine:
            now = [shots[v][i[0]]['sig'] for v in VIEWS]
            if not (rec.get('pic') and all(map(alike, rec['pic'], now))):
                rec['fp'], rec['pic'] = fp(now), now
        else:
            rec['fp'] = want[i[0]]
    r.led['files'] = r.files_fp() if r.engine else r.led.get('files')
    left = set(k for k in r.open()) if not everything else {i[0] for i in todo}
    pack = [i for i in todo if i[0] in left]
    for i in todo:
        if i[0] not in left:
            for v in VIEWS:
                (out / shots[v][i[0]]['image']).unlink()
    if not pack:
        r.save()
        out.rmdir()
        print(f'nothing to look at: all {len(items)} pages look the way they did when they passed')
        return 0
    r.led['round'] = n
    r.save()
    (out / 'key.json').write_text(json.dumps({i[0]: ' '.join(shots[v][i[0]]['text'] for v in VIEWS) for i in pack}, ensure_ascii=False), encoding='utf-8')
    names = []
    for k in range(0, len(pack), PACK):
        part = pack[k:k + PACK]
        body = []
        for i in part:
            old = [x for x in r.led['items'][i[0]]['verdicts'] if x['verdict'] == 'fix'][-1:]
            body.append({'id': i[0], 'page': i[1], 'images': {v: str((out / shots[v][i[0]]['image']).resolve()) for v in VIEWS},
                         'measured': sorted({f for v in VIEWS for f in shots[v][i[0]]['flags']}),
                         **({'last_time': old[0]['problems']} if old else {})})
        f = out / f'packet-{k // PACK + 1}.json'
        f.write_text(json.dumps({'how': HOW, 'rules': dict(rules()), 'already_decided': r.led.get('decisions', []), 'reply_with': REPLY, 'items': body}, indent=1, ensure_ascii=False), encoding='utf-8')
        names.append(str(f))
    print(f'round {n}: {len(pack)} pages to look at. Give each packet to a reviewer who did not build this:')
    print('\n'.join('  ' + x for x in names))
    if n > MAX_ROUNDS:
        print(f'this is round {n}. Show the person what is still open before going on.')
    return 1


def record(r, files):
    out = r.dir / f'look-{r.led["round"]}'
    if not (out / 'key.json').is_file():
        raise SystemExit('error: nothing was planned. Run plan first')
    norm = lambda t: re.sub(r'[\W_]+', '', str(t)).lower()
    key = {k: norm(v) for k, v in json.loads((out / 'key.json').read_text(encoding='utf-8')).items()}
    ids, refused, took, want = {x for x, _ in rules()} | {'other'}, [], 0, r.want()
    for f in files:
        d = json.loads(Path(f).read_text(encoding='utf-8'))
        who = str(d.get('reviewer') or '').strip()
        if not who or who == REPLY['reviewer'] or d.get('built_this') is not False:
            refused.append(f'{f}: say who reviewed it ("reviewer") and that they did not build it ("built_this": false)')
            continue
        for it in d.get('items') or []:
            k, v = it.get('id'), it.get('verdict')
            seen, probs = it.get('seen') or [], it.get('problems') or []
            no = lambda m: refused.append(f'{k}: {m}')
            if k not in key:
                no('was not in this round')
                continue
            false = [s for s in seen if len(re.findall(r'\w+', str(s))) < 2 or norm(s) not in key[k]]
            prev = r.last(k, want[k])
            if v not in ('ok', 'fix'):
                no(f'the verdict is {v!r}, not ok or fix')
            elif len(seen) < 3 or false:
                no(f'"seen" needs three phrases that are on the page' + (f'; not found: {false}' if false else ''))
            elif len(str(it.get('first') or '')) < 8 or len(str(it.get('weakest') or '')) < 8:
                no('say what a student would do first, and what is weakest')
            elif any(not isinstance(p.get('must'), bool) for p in probs):
                no('say for each problem whether it is a must (true or false)')
            elif v == 'ok' and any(p['must'] for p in probs):
                no('is ok but lists a must. Then it is a fix')
            elif v == 'fix' and not any(p['must'] for p in probs):
                no('is a fix without a must. Say what has to change, or call it ok and leave the rest as polish')
            elif any(p.get('rule') not in ids or not p.get('what') or not p.get('better') for p in probs):
                no(f'each problem needs a rule ({", ".join(sorted(ids))}), what is wrong and what would be better')
            elif v == 'ok' and prev and prev['verdict'] == 'fix' and prev['by'] == who:
                no(f'{who} called this a fix and it has not changed. Change the page, or ask a different reviewer')
            else:
                r.led['items'][k]['verdicts'].append({'fp': want[k], 'by': who, 'round': r.led['round'], 'verdict': v, 'weakest': it['weakest'], 'problems': probs})
                took += 1
    if took and not r.engine:
        r.led['required'] = True        # once a course has been reviewed, it stays reviewed
    r.save()
    print(f'recorded {took}')
    for x in refused:
        print('refused', x)
    return max(1 if refused else 0, status(r))


def status(r):
    ok, _, line = summary(r.dir, r.app, r.engine)
    r.__init__(r.dir, r.app, r.engine)
    print(line)
    if not ok:
        want = r.want()
        for k in r.open():
            v = r.last(k, want[k]) if want[k] else None
            if v:
                print(f'  fix {k}')
                for p in sorted(v['problems'], key=lambda p: not p.get('must')):
                    print(('' if p.get('must') else '      polish') + f'      [{p["rule"]}] {p.get("where", "")}: {p["what"]} → {p["better"]}')
        rest = [k for k in r.open() if not (want[k] and r.last(k, want[k]))]
        if rest:
            print(f'  not looked at yet: {", ".join(rest)}')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description='Visual review loop. Guide: references/visual-review.md')
    ap.add_argument('do', choices=['plan', 'record', 'status', 'accept', 'decide'])
    ap.add_argument('args', nargs='+', help='<course-src> <app> and, for record, the reports; with --engine only <app> and the rest')
    ap.add_argument('--engine', metavar='FOLDER', help='Review the engine itself and keep the records in FOLDER')
    ap.add_argument('--all', action='store_true', help='Look at every page again')
    ap.add_argument('--by')
    ap.add_argument('--why')
    a = ap.parse_args()
    rest = a.args if a.engine else a.args[1:]
    if not rest:
        ap.error('which app?')
    app, more = Path(rest[0]), rest[1:]
    app = app.parent.parent if app.name == 'course.js' else app
    if not (app / 'course' / 'course.js').is_file():
        print(f'error: {app} has no course/course.js', file=sys.stderr)
        return 2
    r = Review(a.engine or Path(a.args[0]) / 'verification', app, bool(a.engine))
    if a.do == 'plan':
        return plan(r, a.all)
    if a.do == 'record':
        return record(r, more)
    if a.do == 'decide':
        if not (more and a.by):
            ap.error('decide needs the choice and --by')
        r.led.setdefault('decisions', []).append(f'{more[0]} ({a.by})')
        r.save()
    if a.do == 'accept':
        want = r.want()
        if not (more and a.by and a.why) or more[0] not in want:
            ap.error('accept needs an item id, --by and --why')
        r.led['items'].setdefault(more[0], {'verdicts': []})['verdicts'].append({'fp': want[more[0]], 'by': a.by, 'round': r.led['round'], 'verdict': 'ok', 'weakest': 'accepted: ' + a.why, 'problems': []})
        r.save()
    return status(r)


if __name__ == '__main__':
    sys.exit(main())

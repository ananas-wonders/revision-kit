#!/usr/bin/env python3
"""Independent verification loop: does the built app say what the sources say?

A verifier (someone, or an agent, that did NOT write the course) gets packets without the app's
answers, reads the sources and the rendered figures, and reports what they found. This script picks
what must be checked, compares the reports with the app, and keeps going until nothing is open.

usage:
  python3 scripts/verify_loop.py plan   <course-src> <app>/course/course.js [--ch ch4] [--no-render] [--all]
  python3 scripts/verify_loop.py record <course-src> <app>/course/course.js findings.json [...]
  python3 scripts/verify_loop.py status <course-src> <app>/course/course.js [--ch ch4]
  python3 scripts/verify_loop.py lint   <app>/course/course.js          (automatic figure and table checks only)

Files, all in <course-src>/verification/: ledger.json (every verdict, kept in git), round-N/ (packets and figure images).
Findings file: {"verifier": "name", "items": [{"id", "verdict": "ok|wrong|unsure", "answer", "seen", "evidence", "note"}]}
exit code 0 = nothing open, 1 = something still open or refused, 2 = could not run.
Full guide: references/verification.md
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

SAMPLE_SHARE, SAMPLE_MIN, MAX_ROUNDS = .10, 5, 3
TICK = {'c-3'}                                   # figkit gives axis ticks the classes "m c-3"
LETTERS = 'ABCDEFGHIJ'


# ── reading the course ──────────────────────────────────────────────────────
def load_course(path):
    text = Path(path).read_text(encoding='utf-8')
    m = re.search(r'window\.COURSE\s*=\s*', text)
    if not m:
        raise SystemExit(f'error: {path} has no window.COURSE')
    try:
        return json.loads(text[m.end():].strip().rstrip(';'))
    except json.JSONDecodeError:
        with tempfile.TemporaryDirectory() as td:
            js = Path(td) / 'c.js'
            js.write_text('var window={};\n' + text + '\nprocess.stdout.write(JSON.stringify(window.COURSE));', encoding='utf-8')
            r = subprocess.run(['node', str(js)], capture_output=True, text=True, encoding='utf-8')
        if r.returncode:
            raise SystemExit(f'error: could not read {path}: {r.stderr.strip()[:300]}')
        return json.loads(r.stdout)


def plain(html):
    t = re.sub(r'<(br|/p|/li|/tr|/td|/th|/h\d|/div|/text|/tspan)\b[^>]*>', ' ', str(html or ''), flags=re.I)
    t = re.sub(r'<[^>]+>', '', t)
    for a, b in (('&nbsp;', ' '), ('&lt;', '<'), ('&gt;', '>'), ('&quot;', '"'), ('&#39;', "'"), ('&amp;', '&')):
        t = t.replace(a, b)
    return re.sub(r'\s+', ' ', t).strip()


def numbers(text):
    """Numbers as written on the page: 1,200 = 1200, a true minus = a hyphen minus. Subscripts (D₁) don't count."""
    t = str(text).replace('−', '-').replace('–', '-')
    out = set()
    for m in re.finditer(r'(?<![A-Za-z\d.,])([-+]?)\s?[$£€]?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)', t):
        before = t[:m.start()].rstrip()[-1:]
        sign = '-' if m[1] == '-' and not re.match(r'[\w)%]', before or ' ') else ''   # "10 - 3" is a subtraction
        v = float(sign + m[2].replace(',', ''))
        out.add(0.0 if v == 0 else v)
    return out


def fp(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def svg_texts(svg):
    """[(text, is_axis_tick)] for every label in a drawing."""
    out = []
    for m in re.finditer(r'<text\b([^>]*)>(.*?)</text>', svg, re.S):
        cls = re.search(r'class="([^"]*)"', m[1])
        cls = set(cls[1].split()) if cls else set()
        t = plain(m[2])
        if t:
            out.append((t, bool(TICK & cls) and 'm' in cls))
    return out


def split_figure(html):
    svgs = re.findall(r'<svg\b[^>]*>.*?</svg>', html, re.S)
    head = lambda s: s.split('>', 1)[0]
    wide = next((s for s in svgs if 'fig-w' in head(s)), svgs[0] if svgs else '')
    phone = next((s for s in svgs if 'fig-n' in head(s)), '')
    cap = re.search(r'<figcaption\b[^>]*>(.*?)</figcaption>', html, re.S)
    cap = re.sub(r'<span\s+class="fn">.*?</span>', '', cap[1], flags=re.S) if cap else ''
    return wide, phone, plain(cap)


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.span = [], {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'tr':
            self.rows.append(0)
            r = len(self.rows) - 1
            self.rows[r] += self.span.pop(r, 0)
        elif tag in ('td', 'th') and self.rows:
            n, r = int(a.get('colspan') or 1), len(self.rows) - 1
            self.rows[r] += n
            for k in range(1, int(a.get('rowspan') or 1)):
                self.span[r + k] = self.span.get(r + k, 0) + n


# ── automatic checks: cheap, no verifier needed ─────────────────────────────
def show(vals):
    return ', '.join(f'{v:g}' for v in sorted(vals)[:8]) + (' …' if len(vals) > 8 else '')


def figure_flags(wide, phone, cap, prose):
    flags = []
    if not wide:
        return ['no drawing found']
    if 'aria-label=' not in wide.split('>', 1)[0]:
        flags.append('no aria-label')
    # ticks may differ between layouts; every other number must be in both
    every = lambda s: set().union(set(), *(numbers(t) for t, _ in svg_texts(s)))
    key = lambda s: set().union(set(), *(numbers(t) for t, tick in svg_texts(s) if not tick))
    if phone:
        a, b = key(wide) - every(phone), key(phone) - every(wide)
        if a:
            flags.append(f'only in the desktop drawing: {show(a)}')
        if b:
            flags.append(f'only in the phone drawing: {show(b)}')
    else:
        flags.append('no phone drawing')
    lost = {v for v in numbers(cap) if v > 12 or v != int(v)} - every(wide) - every(phone) - numbers(prose)
    if lost:
        flags.append(f'in the caption but not in the drawing or the text: {show(lost)}')
    return flags


def table_flags(html):
    p = _Rows()
    p.feed(html)
    widths = sorted({n for n in p.rows if n})
    return [f'rows have different numbers of cells: {", ".join(map(str, widths))}'] if len(widths) > 1 else []


# ── what there is to check ──────────────────────────────────────────────────
def sections_html(C):
    """{section id: its part of the chapter notes}. A course without sections is checked one chapter at a time."""
    out, ids = {}, {s['id'] for s in C.get('sections') or []}
    for ch, html in (C.get('notes') or {}).items():
        cuts = [(m.start(), m[1]) for m in re.finditer(r'<h3\b[^>]*\bid="s-([^"]+)"', html) if m[1] in ids]
        if not cuts:
            out['ch:' + ch] = html
            continue
        for i, (at, sid) in enumerate(cuts):
            out[sid] = html[(0 if i == 0 else at):(cuts[i + 1][0] if i + 1 < len(cuts) else None)]
    return out


def queue_ids(src):
    ids = set()
    for f in Path(src).glob('bank/**/review_queue.json'):
        data = json.loads(f.read_text(encoding='utf-8'))
        for e in data if isinstance(data, list) else data.get('items', []):
            if isinstance(e, dict) and e.get('id'):
                ids.add(e['id'])
    return ids


def ref_text(ref):
    refs = ref if isinstance(ref, list) else [ref] if ref else []
    return '; '.join(', '.join(str(x) for x in (r.get('file'), r.get('page') and f"p. {r['page']}", r.get('item')) if x) for r in refs if isinstance(r, dict))


def collect(C, queue=frozenset()):
    """Every checkable item: id, ch, kind, fingerprint, must (reason, or '' when sampled), stratum, show, flags."""
    items = []
    sec_ch = {s['id']: s['ch'] for s in C.get('sections') or []}
    add = lambda **k: items.append({'must': '', 'stratum': '', 'flags': [], 'ref': '', **k})

    for q in C.get('questions') or []:
        if q.get('dup'):
            continue
        t, qid = q.get('type') or 'mcq', q['id']
        body = {k: q.get(k) for k in ('type', 'stem', 'o', 'a', 'parts', 'items', 'pairs', 'model', 'points', 'ex', 'work', 'steps')}
        ask = {'type': t, 'stem': plain(re.sub(r'\{\{(\d+)\}\}', r'[gap \1]', q.get('stem', '')))}
        if t in ('mcq', 'multi'):
            ask['options'] = {LETTERS[i]: plain(o) for i, o in enumerate(q.get('o') or [])}
        elif t == 'num':
            ask['parts'] = [f"{plain(p.get('label'))}{' (' + p['unit'] + ')' if p.get('unit') else ''}" for p in q.get('parts') or []]
        elif t == 'order':
            ask['items_unordered'] = sorted(plain(x) for x in q.get('items') or [])
        elif t == 'match':
            ask['left'] = [plain(p[0]) for p in q.get('pairs') or []]
            ask['right_unordered'] = sorted({plain(p[1]) for p in q.get('pairs') or []})
        elif t in ('short', 'essay'):
            ask['model_in_app'] = plain(q.get('model'))
            ask['points_in_app'] = [plain(p) for p in q.get('points') or []]
        ask['origin'] = q.get('origin') or C.get('defaultOrigin') or 'not stated'
        exs = [(C.get('exhibits') or {}).get(x) or {} for x in (q['ex'] if isinstance(q['ex'], list) else [q['ex']])] if q.get('ex') else []
        if exs:
            ask['exhibit'] = [plain(x.get('html')) or f"image {x.get('img')}: {x.get('alt', '')}" for x in exs]
        must = 'in the review queue' if qid in queue else 'calculated answer' if t == 'num' else 'uses an exhibit' if q.get('ex') else 'written answer with a model' if t in ('short', 'essay') else ''
        ref = q.get('ref')
        first = (ref[0] if isinstance(ref, list) and ref else ref) or {}
        add(id='q:' + qid, ch=q.get('ch'), kind='question', fp=fp('q', body), must=must, ref=ref_text(ref), show=ask,
            stratum=f"{q.get('ch')}|{first.get('file', '') if isinstance(first, dict) else ''}")

    used = {}
    for q in C.get('questions') or []:
        for x in (q.get('ex') if isinstance(q.get('ex'), list) else [q.get('ex')]) if q.get('ex') else []:
            used.setdefault(x, q)
    for xid, x in (C.get('exhibits') or {}).items():
        q = used.get(xid) or {}
        add(id='x:' + xid, ch=q.get('ch'), kind='exhibit', fp=fp('x', x), must='exhibit', ref=ref_text(q.get('ref')), flags=table_flags(x.get('html') or '') if x.get('html') else [],
            show={k: v for k, v in {'label': x.get('label'), 'text': plain(x.get('html')), 'image_in_app': x.get('img'), 'alt': x.get('alt')}.items() if v})

    for sid, html in sections_html(C).items():
        ch = sid[3:] if sid.startswith('ch:') else sec_ch.get(sid)
        figs = re.findall(r'<figure\b[^>]*>.*?</figure>', html, re.S)
        rest = re.sub(r'<figure\b[^>]*>.*?</figure>', ' ', html, flags=re.S)
        src = re.search(r'<footer\b[^>]*class="src"[^>]*>(.*?)</footer>', html, re.S)
        ref, prose = plain(src[1]) if src else '', plain(rest)
        for i, f in enumerate(figs, 1):
            wide, phone, cap = split_figure(f)
            add(id=f'f:{sid}:{i}', ch=ch, kind='figure', fp=fp('f', wide, phone, cap), must='figure', ref=ref, flags=figure_flags(wide, phone, cap, prose), show={'caption': cap}, _svg=(wide, phone))
        for i, t in enumerate(re.findall(r'<table\b.*?</table>', rest, re.S), 1):
            add(id=f't:{sid}:{i}', ch=ch, kind='table', fp=fp('t', t), must='table', ref=ref, flags=table_flags(t), show={'rows': [plain(r) for r in re.findall(r'<tr\b.*?</tr>', t, re.S)]})
        cards = [(plain(c.get('front')), plain(c.get('back'))) for c in C.get('cards') or [] if c.get('sec') == sid]
        text = plain(re.sub(r'<table\b.*?</table>', ' ', rest, flags=re.S))
        add(id='n:' + sid, ch=ch, kind='notes', fp=fp('n', text, cards), must='notes and cards', ref=ref, show={'text': text, 'cards': cards})

    for f in (C.get('formulas') or {}).get('items') or []:
        body = {k: plain(f.get(k)) for k in ('name', 'f', 'say', 'when', 'example', 'trap')}
        body['symbols'] = [[plain(a) for a in s] for s in f.get('symbols') or []]
        add(id='m:' + f['id'], ch=f.get('ch'), kind='formula', fp=fp('m', body), must='formula', ref=ref_text(f.get('ref')), show=body)
    for f in (C.get('frameworks') or {}).get('items') or []:
        add(id='w:' + f['id'], ch=f.get('ch'), kind='method', fp=fp('w', f.get('title'), f.get('summary'), f.get('body')), must='method', ref=ref_text(f.get('ref')), show={'title': plain(f.get('title')), 'text': plain(f.get('body'))})
    return items


# ── the ledger ──────────────────────────────────────────────────────────────
def ledger_path(src):
    return Path(src) / 'verification' / 'ledger.json'


def load_ledger(src):
    p = ledger_path(src)
    if not p.is_file():
        return {'round': 0, 'items': {}, 'packed': {}}
    try:
        d = json.loads(p.read_text(encoding='utf-8'))
        return {'round': d['round'], 'items': d['items'], 'packed': d.get('packed', {})}
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise SystemExit(f'error: {p} is damaged ({e}). Restore it from git; do not delete it, it holds every verdict.')


def save_ledger(src, led):
    p = ledger_path(src)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(led, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    os.replace(tmp, p)


def required(items, led, everything=False):
    """All 'must' items, plus a sample of the rest. One wrong question makes its whole file (per chapter) required."""
    strata, bad = {}, set()
    for it in items:
        if it['kind'] == 'question':
            hist = led['items'].get(it['id'], [])
            overruled = {h['fp'] for h in hist if h['verdict'] == 'ok'}      # a second verifier sided with the app
            if any(h['verdict'] == 'wrong' and h['fp'] not in overruled for h in hist):
                bad.add(it['stratum'])
            if not it['must'] and not it['flags']:
                strata.setdefault(it['stratum'], []).append(it)
    need = {it['id']: it['must'] or 'automatic check' for it in items if it['must'] or it['flags']}
    for name, group in strata.items():
        if everything or name in bad:
            pick, why = group, 'another question from this file was wrong' if name in bad else 'everything asked for'
        else:
            n = max(SAMPLE_MIN, math.ceil(len(group) * SAMPLE_SHARE))
            pick, why = sorted(group, key=lambda i: hashlib.sha256(i['id'].encode()).hexdigest())[:n], 'sample'
        need.update({i['id']: why for i in pick})
    return need


def state(it, led):
    """ok | new | changed | wrong | unsure, for the item as it is now."""
    hist = led['items'].get(it['id'], [])
    now = [h for h in hist if h['fp'] == it['fp']]
    return now[-1]['verdict'] if now else 'changed' if hist else 'new'


def expected_answer(q):
    t = q.get('type') or 'mcq'
    if t == 'mcq':
        return LETTERS[q['a']]
    if t == 'multi':
        return sorted(LETTERS[i] for i in q['a'])
    if t == 'tf':
        return bool(q['a'])
    if t == 'num':
        return [p['a'] for p in q['parts']]
    if t == 'cloze':
        return q['a']
    if t == 'order':
        return [plain(x) for x in q['items']]
    if t == 'match':
        return {plain(a): plain(b) for a, b in q['pairs']}
    return None                                   # short, essay: read, not compared


def same_answer(q, got):
    """True/False, or a string saying what is wrong with the shape of the answer."""
    t, want = q.get('type') or 'mcq', expected_answer(q)
    norm = lambda s: re.sub(r'[^\w.%+-]+', ' ', plain(s).replace('−', '-')).strip().lower()
    if t == 'mcq':
        return str(got).strip().upper() == want
    if t == 'multi':
        got = re.findall(r'[A-J]', got.upper()) if isinstance(got, str) else got
        return sorted(str(x).strip().upper() for x in got) == want if isinstance(got, list) else 'give a list of letters'
    if t == 'tf':
        g = got if isinstance(got, bool) else {'true': True, 'false': False}.get(str(got).strip().lower())
        return 'give true or false' if g is None else g == want
    if t == 'num':
        got = got if isinstance(got, list) else [got]
        if len(got) != len(want):
            return f'give {len(want)} numbers, one per part'
        for g, p in zip(got, q['parts']):
            try:
                g = float(str(g).replace(',', '').replace('−', '-').strip(' $£€%'))
            except ValueError:
                return f'"{g}" is not a number'
            tol = p['tol'] if p.get('tol') is not None else max(abs(p['a']) * .01, .005)
            if abs(g - p['a']) > tol + 1e-12:
                return False
        return True
    if t == 'cloze':
        got = got if isinstance(got, list) else [got]
        return f'give {len(want)} words, one per gap' if len(got) != len(want) else all(norm(g) in {norm(x) for x in (w if isinstance(w, list) else [w])} for g, w in zip(got, want))
    if t == 'order':
        return [norm(x) for x in got] == [norm(x) for x in want] if isinstance(got, list) else 'give the items in order, as a list'
    if t == 'match':
        return {norm(k): norm(v) for k, v in got.items()} == {norm(k): norm(v) for k, v in want.items()} if isinstance(got, dict) else 'give {left: right}'
    return True


# ── commands ────────────────────────────────────────────────────────────────
ASK = {
    'question': 'Open the source at the ref. Check that the stem and options match it word for word (not when origin is ai: then check that the facts are in the cited page). Wrong if a student could not answer from the stem and exhibit alone. Then give YOUR answer: from the answer key if there is one, otherwise work it out. Do not guess what the app says.',
    'exhibit': 'Compare every number, label and row with the source page.',
    'figure': 'First read the source and note what the figure must show. Then open image_wide and image_phone and list in "seen" every number and label you read off the DESKTOP drawing. Check direction of shifts and arrows, which curve is which, that points sit where their labels say, and that both drawings and the caption agree. An example that is not in the source is wrong if the app credits the source for it, and ok if the caption calls it illustrative.',
    'table': 'Compare every cell with the source.',
    'notes': 'Check every definition, number, name and claim against the source. Mark anything the source does not say.',
    'formula': 'Compare the formula and every symbol with the source, and redo the example.',
    'method': 'Compare the steps and their order with the source, and redo any worked numbers.',
}


def render(figs, out):
    """PNG of each figure in both layouts, drawn with the engine's own CSS. Returns a problem, or None."""
    try:
        import asyncio
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import figprev
    except ImportError as e:
        return f'figures not rendered ({e}); run: pip install -r requirements.txt && playwright install chromium'
    css = (Path(figprev.REPO) / 'assets' / 'template' / 'engine' / 'app.css').read_text(encoding='utf-8')
    wrap = lambda svg: '<figure class="fig"><div class="fig-scroll">' + re.sub(r'\sclass="[^"]*"', '', svg, count=1) + '</div></figure>'
    name = lambda i: i.replace(':', '_')
    log = open(out / 'figprev.log', 'w', encoding='utf-8')
    so, sys.stdout = sys.stdout, log
    try:
        for wide, k in ((True, 0), (False, 1)):
            batch = [(name(it['id']), '', wrap(it['_svg'][k])) for it in figs if it['_svg'][k]]
            if batch:
                asyncio.run(figprev._run(batch, css, str(out), wide, False))
    except Exception as e:                        # a missing browser must not stop the round
        return f'figures not rendered ({str(e).splitlines()[0][:160]})'
    finally:
        sys.stdout = so
        log.close()
    return None


def cmd_plan(a):
    C, led = load_course(a.course), load_ledger(a.src)
    items = collect(C, queue_ids(a.src))
    need = required(items, led, a.all)
    todo = [it for it in items if it['id'] in need and state(it, led) != 'ok' and (not a.ch or it['ch'] == a.ch)]
    if not todo:
        print('Nothing to verify: every required item is ok in its current form.')
        return 0
    led['round'] += 1
    out = Path(a.src) / 'verification' / f"round-{led['round']}"
    out.mkdir(parents=True, exist_ok=True)
    figs = [it for it in todo if it['kind'] == 'figure']
    if figs and not a.no_render:
        why = render(figs, out)
        if why:
            print('  !', why)
    by = {}
    for it in todo:
        prev = [h for h in led['items'].get(it['id'], []) if h['verdict'] != 'ok']
        e = {'id': it['id'], 'kind': it['kind'], 'why_checked': need[it['id']], 'ref': it['ref'] or 'no ref: find the source, or say so', 'in_app': it['show']}
        if it['flags']:
            e['automatic_flags'] = it['flags']
        if it['kind'] == 'figure':
            for k, suffix in (('image_wide', '_wide'), ('image_phone', '')):
                f = out / (it['id'].replace(':', '_') + suffix + '.png')
                if f.is_file():
                    e[k] = f.name
        if state(it, led) in ('wrong', 'unsure'):
            e['disputed'] = f"{prev[-1]['by']} said {prev[-1]['verdict']} and the content did not change. A DIFFERENT verifier must decide this one."
        by.setdefault(it['ch'] or 'course', []).append(e)
        led['packed'][it['id']] = it['fp']
    for ch, entries in by.items():
        packet = {'round': led['round'], 'chapter': ch, 'how': ASK, 'reply_with': {'verifier': 'your name or model', 'items': [{'id': 'q:…', 'verdict': 'ok | wrong | unsure', 'answer': 'questions: your own answer', 'seen': 'figures: what you read in the image', 'evidence': 'file and page you opened', 'note': 'what is wrong, and what the source says'}]}, 'items': entries}
        (out / f'packet-{ch}.json').write_text(json.dumps(packet, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        kinds = {}
        for e in entries:
            kinds[e['kind']] = kinds.get(e['kind'], 0) + 1
        print(f"  packet-{ch}.json: {len(entries)} items ({', '.join(f'{n} {k}' for k, n in kinds.items())})")
    save_ledger(a.src, led)
    print(f"Round {led['round']}: {len(todo)} items to verify, in {out}")
    print('Give each packet to a verifier who did not write that chapter. Then: verify_loop.py record …')
    if led['round'] > MAX_ROUNDS:
        print(f'  ! This is round {led["round"]}. Stop and show the person what is still open instead of looping again.')
    return 0


def cmd_record(a):
    C, led = load_course(a.course), load_ledger(a.src)
    items = {it['id']: it for it in collect(C, queue_ids(a.src))}
    Q = {'q:' + q['id']: q for q in C.get('questions') or []}
    refused, took = [], {'ok': 0, 'wrong': 0, 'unsure': 0}
    for path in a.findings:
        try:
            data = json.loads(Path(path).read_text(encoding='utf-8'))
            who, found = str(data['verifier']).strip(), data['items']
        except (OSError, json.JSONDecodeError, KeyError, TypeError) as e:
            raise SystemExit(f'error: {path} is not a findings file ({type(e).__name__}: {e})')
        if not who:
            raise SystemExit(f'error: {path} has no verifier name')
        for f in found:
            iid = f.get('id') if isinstance(f, dict) else None
            it, no = items.get(iid), lambda why: refused.append(f'{iid}: {why}')
            if not it or iid not in led['packed']:
                no('not in any packet')
                continue
            verdict, note, evidence = str(f.get('verdict', '')).lower(), str(f.get('note') or '').strip(), str(f.get('evidence') or '').strip()
            if verdict not in took:
                no('verdict must be ok, wrong or unsure')
                continue
            if verdict != 'ok' and not note:
                no('say what is wrong, and what the source says')
                continue
            if verdict == 'ok' and not evidence:
                no('an ok needs evidence: the file and page you opened')
                continue
            q = Q.get(iid)
            if q and verdict == 'ok' and expected_answer(q) is not None:
                if f.get('answer') in (None, '', [], {}):
                    no('give your own answer; the script compares it')
                    continue
                same = same_answer(q, f['answer'])
                if isinstance(same, str):
                    no(same)
                    continue
                if not same:
                    verdict = 'wrong'
                    note = f"Verifier answered {json.dumps(f['answer'], ensure_ascii=False)}, the app says {json.dumps(expected_answer(q), ensure_ascii=False)}. {note}".strip()
            if it['kind'] == 'figure' and verdict == 'ok':
                seen = f.get('seen')
                text = ' '.join(map(str, seen)) if isinstance(seen, list) else str(seen or '')
                labels = [t for t, tick in svg_texts(it['_svg'][0]) if not tick]
                miss = set().union(set(), *(numbers(t) for t in labels)) - numbers(text)
                words = {w for t in labels for w in re.findall(r'[^\W\d_]{3,}', t.lower())}
                if miss:
                    no(f"the image also shows {show(miss)}, missing from 'seen'. Look again")
                    continue
                if words and len(words & set(re.findall(r'[^\W\d_]{3,}', text.lower()))) * 3 < len(words):
                    no("'seen' has too few of the labels. Open the image and list what it shows")
                    continue
            hist = led['items'].setdefault(iid, [])
            packed = led['packed'][iid]
            last = [h for h in hist if h['fp'] == packed]
            if verdict == 'ok' and last and last[-1]['verdict'] != 'ok' and last[-1]['by'] == who:
                no(f'{who} said {last[-1]["verdict"]} before and nothing changed. A different verifier must decide')
                continue
            hist.append({'fp': packed, 'verdict': verdict, 'by': who, 'round': led['round'], 'evidence': evidence, 'note': note})
            took[verdict] += 1
    save_ledger(a.src, led)
    print(f"Recorded: {took['ok']} ok, {took['wrong']} wrong, {took['unsure']} unsure")
    for r in refused:
        print('  ! refused', r)
    still = report(items.values(), led, required(items.values(), led))
    return 1 if refused or still else 0


def report(items, led, need, ch=None):
    left, ok = {}, 0
    for it in items:
        if it['id'] in need and (not ch or it['ch'] == ch):
            s = state(it, led)
            if s == 'ok':
                ok += 1
            else:
                left.setdefault(s, []).append(it)
    n = sum(map(len, left.values()))
    for s, text in (('wrong', 'WRONG: fix in course-src/ and rebuild'), ('unsure', 'UNSURE: find a better source or ask the person'), ('changed', 'changed since it was verified'), ('new', 'not verified yet')):
        if left.get(s):
            print(f'  {len(left[s])} {text}')
            for it in left[s] if s in ('wrong', 'unsure') else []:
                h = led['items'][it['id']][-1]
                print(f"    {it['id']} [{h['by']}] {h['note'][:300]}" + (f" ({h['evidence']})" if h['evidence'] else ''))
    print(f"verification: {'PASS' if not n else 'OPEN'} ({ok} ok, {n} open, round {led['round']})")
    return 1 if n else 0


def cmd_status(a):
    items, led = collect(load_course(a.course), queue_ids(a.src)), load_ledger(a.src)
    return report(items, led, required(items, led), a.ch)


def cmd_lint(a):
    items = [it for it in collect(load_course(a.course)) if it['flags']]
    for it in items:
        print(f"  {it['id']}: " + '; '.join(it['flags']))
    print(f'{len(items)} flagged. A flag is a reason to look, not proof of a mistake.')
    return 1 if items else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name, fn in (('plan', cmd_plan), ('record', cmd_record), ('status', cmd_status), ('lint', cmd_lint)):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        if name != 'lint':
            p.add_argument('src', help='course-src folder')
        p.add_argument('course', help='<app>/course/course.js')
        if name in ('plan', 'status'):
            p.add_argument('--ch', help='one chapter only')
        if name == 'plan':
            p.add_argument('--no-render', action='store_true', help="don't draw the figures")
            p.add_argument('--all', action='store_true', help='every question, not a sample')
        if name == 'record':
            p.add_argument('findings', nargs='+')
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == '__main__':
    sys.exit(main())

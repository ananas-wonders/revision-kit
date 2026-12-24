#!/usr/bin/env python3
"""General course builder: <course>-src/ -> <app>/course/course.js (+ strict check & stamp).

Supports modular declarative courses (course.yaml / course.json, notes/*.html,
bank/*.json, why/*.json, questions/*.json, figures/*.py, formulas.json) as well as
authored Python modules (authored.py, formulas_<course>.py, figs*.py).
"""
import argparse
import datetime
import html as _html
import importlib.util
import json
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

META_RE = re.compile(r'\s*\b(?:ANS|PTS|DIF|REF|NAT|LOC|TOP|MSC|KEY):.*$', re.S)
HYPHEN_RE = re.compile(r'([a-z]+)- ([a-z]+)')
DEFAULT_RANK = {'slides': 0, 'notes': 1, 'past': 2, 'ai': 3, 'bank': 4}
CONFIG_KEYS = {
    'pipeline', 'comment', 'scope', 'bankPdf', 'originRank', 'cardIdMode',
    'exhibitsReport', 'whyTypes', 'whyGlobs', 'cleanExhibits', 'joinHyphens',
    'dropEmptyMcq', 'dedup', 'figures',
}


# --------------------------------------------------------------------------- YAML loader (PyYAML or stdlib fallback)
def _strip_yaml_comment(line):
    in_s = in_d = False
    i = 0
    while i < len(line):
        c = line[i]
        if c == "'" and not in_d:
            if in_s and i + 1 < len(line) and line[i + 1] == "'":
                i += 2
                continue
            in_s = not in_s
        elif c == '"' and not in_s:
            if c == '"' and (i == 0 or line[i - 1] != '\\'):
                in_d = not in_d
            elif in_d and i > 0 and line[i - 1] == '\\':
                pass
        elif c == '#' and not in_s and not in_d and (i == 0 or line[i - 1].isspace()):
            return line[:i].rstrip()
        i += 1
    return line.rstrip()


def _split_top(text, sep=','):
    parts, cur = [], []
    depth = 0
    in_s = in_d = False
    i = 0
    while i < len(text):
        c = text[i]
        if c == "'" and not in_d:
            in_s = not in_s
        elif c == '"' and not in_s and (i == 0 or text[i - 1] != '\\'):
            in_d = not in_d
        elif not in_s and not in_d:
            if c in '[{':
                depth += 1
            elif c in ']}':
                depth -= 1
            elif c == sep and depth == 0:
                parts.append(''.join(cur).strip())
                cur = []
                i += 1
                continue
        cur.append(c)
        i += 1
    tail = ''.join(cur).strip()
    if tail:
        parts.append(tail)
    return parts


def _parse_yaml_scalar(val):
    s = val.strip()
    if not s or s in ('null', 'Null', 'NULL', '~'):
        return None
    if s in ('true', 'True', 'TRUE'):
        return True
    if s in ('false', 'False', 'FALSE'):
        return False
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        if s.startswith("'"):
            return s[1:-1].replace("''", "'")
        return json.loads(s)
    if s.startswith('[') and s.endswith(']'):
        inner = s[1:-1].strip()
        return [_parse_yaml_scalar(p) for p in _split_top(inner)] if inner else []
    if s.startswith('{') and s.endswith('}'):
        inner = s[1:-1].strip()
        out = {}
        for item in _split_top(inner):
            k, v = item.split(':', 1)
            out[str(_parse_yaml_scalar(k.strip()))] = _parse_yaml_scalar(v.strip())
        return out
    if re.fullmatch(r'-?[0-9]+', s):
        return int(s)
    if re.fullmatch(r'-?(?:[0-9]+\.[0-9]*|\.[0-9]+)', s):
        return float(s)
    return s


def _split_yaml_kv(text):
    in_s = in_d = False
    depth = 0
    for i, c in enumerate(text):
        if c == "'" and not in_d:
            in_s = not in_s
        elif c == '"' and not in_s and (i == 0 or text[i - 1] != '\\'):
            in_d = not in_d
        elif not in_s and not in_d:
            if c in '[{':
                depth += 1
            elif c in ']}':
                depth -= 1
            elif c == ':' and depth == 0 and (i + 1 == len(text) or text[i + 1].isspace()):
                k = text[:i].strip()
                if (k.startswith('"') and k.endswith('"')) or (k.startswith("'") and k.endswith("'")):
                    k = _parse_yaml_scalar(k)
                return str(k), text[i + 1:].strip()
    return None, None


def _parse_yaml_stdlib(raw_text):
    lines = []
    for raw in raw_text.splitlines():
        cleaned = _strip_yaml_comment(raw.rstrip('\r'))
        if cleaned.strip():
            indent = len(cleaned) - len(cleaned.lstrip(' '))
            lines.append((indent, cleaned.strip()))

    def parse_block(idx, min_indent):
        if idx >= len(lines):
            return {}, idx
        if lines[idx][1].startswith('- ') or lines[idx][1] == '-':
            return parse_list(idx, lines[idx][0])
        return parse_map(idx, lines[idx][0])

    def parse_list(idx, indent):
        arr = []
        while idx < len(lines):
            ind, txt = lines[idx]
            if ind < indent or not (txt.startswith('- ') or txt == '-'):
                break
            if ind > indent:
                break
            rest = txt[1:].strip()
            if not rest:
                idx += 1
                if idx < len(lines) and lines[idx][0] > indent:
                    val, idx = parse_block(idx, indent + 1)
                else:
                    val = None
                arr.append(val)
                continue
            k, v = _split_yaml_kv(rest)
            if k is not None:
                item_indent = indent + 2
                item = {}
                if v == '' or v is None:
                    idx += 1
                    if idx < len(lines) and (
                        lines[idx][0] > indent
                        or (lines[idx][0] == indent and (lines[idx][1].startswith('- ') or lines[idx][1] == '-'))
                    ):
                        val, idx = parse_block(idx, lines[idx][0])
                    else:
                        val = None
                    item[k] = val
                elif v in ('|', '>', '|-', '|+', '>-', '>+'):
                    idx += 1
                    sub = []
                    base = lines[idx][0] if idx < len(lines) and lines[idx][0] > indent else indent + 2
                    while idx < len(lines) and lines[idx][0] >= base:
                        sub.append(lines[idx][1])
                        idx += 1
                    item[k] = (' ' if v.startswith('>') else '\n').join(sub)
                else:
                    item[k] = _parse_yaml_scalar(v)
                    idx += 1
                if idx < len(lines) and lines[idx][0] >= item_indent and not lines[idx][1].startswith('- '):
                    more, idx = parse_map(idx, lines[idx][0])
                    item.update(more)
                arr.append(item)
            else:
                arr.append(_parse_yaml_scalar(rest))
                idx += 1
        return arr, idx

    def parse_map(idx, indent):
        obj = {}
        while idx < len(lines):
            ind, txt = lines[idx]
            if ind < indent or txt.startswith('- ') or txt == '-':
                break
            k, v = _split_yaml_kv(txt)
            if k is None:
                raise ValueError(f'Invalid YAML line: {txt!r}')
            if v == '' or v is None:
                idx += 1
                if idx < len(lines) and (
                    lines[idx][0] > ind
                    or (lines[idx][0] == ind and (lines[idx][1].startswith('- ') or lines[idx][1] == '-'))
                ):
                    val, idx = parse_block(idx, lines[idx][0])
                else:
                    val = None
                obj[k] = val
            elif v in ('|', '>', '|-', '|+', '>-', '>+'):
                idx += 1
                sub = []
                base = lines[idx][0] if idx < len(lines) and lines[idx][0] > ind else ind + 2
                while idx < len(lines) and lines[idx][0] >= base:
                    sub.append(lines[idx][1])
                    idx += 1
                obj[k] = (' ' if v.startswith('>') else '\n').join(sub)
            else:
                obj[k] = _parse_yaml_scalar(v)
                idx += 1
        return obj, idx

    if not lines:
        return {}
    val, _ = parse_block(0, 0)
    return val


def _json_safe(obj):
    """Convert YAML date/datetime values to ISO strings so course.js json.dumps succeeds."""
    if isinstance(obj, (datetime.datetime, datetime.date, datetime.time)):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    return obj


def load_yaml_or_json(src_dir):
    yml = src_dir / 'course.yaml'
    if not yml.exists():
        yml = src_dir / 'course.yml'
    if yml.exists():
        raw = yml.read_text(encoding='utf-8')
        try:
            import yaml
            return _json_safe(yaml.safe_load(raw) or {})
        except ImportError:
            return _json_safe(_parse_yaml_stdlib(raw))
    jsn = src_dir / 'course.json'
    if jsn.exists():
        return json.loads(jsn.read_text(encoding='utf-8'))
    raise FileNotFoundError(f'No course.yaml or course.json found in {src_dir}')


# --------------------------------------------------------------------------- Text & hash helpers
def _plain_text(s):
    t = _html.unescape(re.sub(r'<[^>]+>', ' ', str(s or '')))
    return re.sub(r'\s+', ' ', t).strip()


def _strip_for_hash(h):
    t = str(h or '')
    t = re.sub(r'<[^>]+>', ' ', t)
    for ent, ch in (('&nbsp;', ' '), ('&amp;', '&'), ('&lt;', '<'), ('&gt;', '>'), ('&#39;', "'"), ('&quot;', '"')):
        t = t.replace(ent, ch)
    return re.sub(r'\s+', ' ', t).strip()


def _fnv1a_js_b36(s):
    """Exact match for engine/app.js FNV-1a UTF-16 code-unit hash in base36."""
    h = 2166136261
    raw = s.encode('utf-16-le')
    for i in range(0, len(raw), 2):
        h ^= raw[i] | (raw[i + 1] << 8)
        h = (h * 16777619) & 0xFFFFFFFF
    if h == 0:
        return '0'
    alpha = '0123456789abcdefghijklmnopqrstuvwxyz'
    out = []
    while h:
        out.append(alpha[h % 36])
        h //= 36
    return ''.join(reversed(out))


_PROSE_STRIP_RES = (
    re.compile(r'<figure\b.*?</figure>', re.S | re.I),
    re.compile(r'<table\b.*?</table>', re.S | re.I),
    re.compile(r'<details\b.*?</details>', re.S | re.I),
    re.compile(r'<footer\b.*?</footer>', re.S | re.I),
)
_H4_RE = re.compile(r'<h4\b[^>]*\bid\s*=\s*["\']([^"\']+)["\'][^>]*>(.*?)</h4>', re.S | re.I)
_CHECK_RE = re.compile(r'<!--check:([\w-]+)-->')


def _section_span(html_text, sid):
    """(start, end) of the <h3 id="s-<sid>"> section, up to the next <h3>."""
    m = re.search(r'<h3\b[^>]*\bid\s*=\s*["\']s-' + re.escape(str(sid)) + r'["\'][^>]*>', html_text, re.I)
    if not m:
        return None
    nxt = re.search(r'<h3\b', html_text[m.end():], re.I)
    return m.start(), (m.end() + nxt.start()) if nxt else len(html_text)


def _prose_words(fragment):
    """Words outside figures, tables, details and footers (the warnings' definition)."""
    txt = fragment or ''
    for rx in _PROSE_STRIP_RES:
        txt = rx.sub(' ', txt)
    return len(_plain_text(txt).split())


_STOP = frozenset("""a an the and or but if then than so of to in on at by for from with without into onto over under
about as is are was were be been being am do does did done have has had having it its this that these those there
here which who whom whose what when where why how not no nor can could may might must shall should will would
also any all each every some such only very more most less least many much other another same own both either
neither one two three four five first second third example following correct incorrect true false best
statement statements answer question choose likely because their they them he she his her we our you your""".split())


def _stem(w):
    for suf in ('ingly', 'ing', 'edly', 'ed', 'ies', 'es', 'ly', 's'):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[:-len(suf)] + ('y' if suf == 'ies' else '')
    return w


def _terms(text):
    return [_stem(w) for w in re.findall(r"[a-z]{3,}", _plain_text(text).lower())
            if w not in _STOP]


def _correct_text(q):
    o, a = q.get('o') or [], q.get('a')
    idx = a if isinstance(a, list) else ([a] if isinstance(a, int) and not isinstance(a, bool) else [])
    return ' '.join(str(o[i]) for i in idx if isinstance(i, int) and 0 <= i < len(o))


def _infer_beats(beat_texts, questions, ratio=1.3):
    """Assign q.beat for questions without one; returns (assigned, ambiguous).

    beat_texts: [(beat_id, title, body_html)] in document order.
    A beat is assigned only if it scores > 0 and >= ratio x the runner-up.
    """
    if not beat_texts:
        return 0, 0
    docs = []
    for bid, title, body in beat_texts:
        bt = _terms(body)
        docs.append((bid, set(_terms(title)), {w: bt.count(w) for w in set(bt)}))
    n = len(docs)
    df = {}
    for _, tset, tf in docs:
        for w in set(tf) | tset:
            df[w] = df.get(w, 0) + 1
    assigned = ambiguous = 0
    for q in questions:
        if q.get('beat'):
            continue
        qt = set(_terms(' '.join([str(q.get('stem') or ''), _correct_text(q), str(q.get('why') or '')])))
        scores = []
        for bid, tset, tf in docs:
            sc = 0.0
            for w in qt:
                if w not in df:
                    continue
                idf = math.log(1 + n / df[w])
                if w in tf:
                    sc += idf * (1 + math.log(tf[w]))
                if w in tset:
                    sc += idf * 3
            scores.append(sc)
        order = sorted(range(n), key=lambda i: (-scores[i], i))
        top = scores[order[0]]
        second = scores[order[1]] if n > 1 else 0.0
        if top > 0 and top >= ratio * second:
            q['beat'] = docs[order[0]][0]
            assigned += 1
        else:
            ambiguous += 1
    return assigned, ambiguous


def _apply_sections(course):
    """Beats, lede, inline checks, minutes, kind; apply merged -> secAlias."""
    secs = course.get('sections')
    if not isinstance(secs, list) or not secs:
        return
    alias = {}
    for s in secs:
        merged = s.get('merged') or []
        for old in ([merged] if isinstance(merged, str) else merged):
            alias[str(old)] = s['id']
    if alias:
        secs = [s for s in secs if s.get('id') not in alias]
        for q in course['questions']:
            if q.get('sec') in alias:
                q['sec'] = alias[q['sec']]
        for c in course.get('cards') or []:
            if c.get('sec') in alias:
                c['sec'] = alias[c['sec']]
        for x in (course.get('formulas') or {}).get('items') or []:
            if x.get('sec') in alias:
                x['sec'] = alias[x['sec']]
        course['secAlias'] = alias
    by_id = {q['id']: q for q in course['questions'] if q.get('id')}
    notes = course.get('notes') or {}
    inf_total = [0, 0]
    for s in secs:
        sid = s.get('id')
        html_text = notes.get(s.get('ch'), '')
        span = _section_span(html_text, sid) if html_text else None
        if not span:
            continue
        start, end = span
        body = html_text[start:end]
        lm = re.search(r'<p\b[^>]*\bclass\s*=\s*["\'][^"\']*\blede\b[^"\']*["\'][^>]*>(.*?)</p>', body, re.S | re.I)
        if lm:
            s['lede'] = _plain_text(lm.group(1))
        beats, h4_positions = [], []
        for hm in _H4_RE.finditer(body):
            title = re.sub(r'<span\b[^>]*\bclass\s*=\s*["\'][^"\']*\bref\b[^"\']*["\'][^>]*>.*?</span>',
                           '', hm.group(2), flags=re.S | re.I)
            beats.append({'id': hm.group(1), 'title': _plain_text(title)})
            h4_positions.append((hm.start(), hm.group(1)))
        checks, seen = [], set()

        def rep_check(m):
            qid = m.group(1)
            q = by_id.get(qid)
            if q is None:
                raise SystemExit(f'error: section {sid}: inline check {qid!r} is not a question in this course')
            if q.get('sec') != sid:
                raise SystemExit(f'error: section {sid}: inline check {qid!r} belongs to section {q.get("sec")!r} (after merges)')
            if qid in seen:
                raise SystemExit(f'error: section {sid}: inline check {qid!r} appears twice')
            seen.add(qid)
            checks.append(qid)
            beat = None
            for pos, bid in h4_positions:
                if pos < m.start():
                    beat = bid
            if beat:
                q['beat'] = beat
            return f'<div class="qcheck" data-q="{qid}"></div>'

        new_body = _CHECK_RE.sub(rep_check, body)
        if new_body != body:
            notes[s['ch']] = html_text[:start] + new_body + html_text[end:]
        if beats:
            s['beats'] = beats
            # infer q.beat for the section's other questions (never overwrites a check's beat)
            hs = list(_H4_RE.finditer(new_body))
            texts = []
            for i, hm in enumerate(hs):
                seg = new_body[hm.end():(hs[i + 1].start() if i + 1 < len(hs) else len(new_body))]
                texts.append((hm.group(1), beats[i]['title'], seg))
            a_, b_ = _infer_beats(texts, [q for q in course['questions'] if q.get('sec') == sid])
            inf_total[0] += a_
            inf_total[1] += b_
        if checks:
            s['checks'] = checks
        s['minutes'] = math.ceil(_prose_words(new_body) / 200 + len(checks))
        if str(s.get('title') or '').startswith('From'):
            s['kind'] = 'class'
    if inf_total[0] or inf_total[1]:
        print(f'beats inferred: {inf_total[0]} assigned, {inf_total[1]} ambiguous (left unset)')
    if '<!--check:' in json.dumps(notes):
        raise SystemExit('error: unresolved <!--check:--> placeholder: its section is not in sections[]')
    course['sections'] = secs


def _clean_exhibit(ex):
    """For exhibits with an img, drop PDF-extracted junk unless table or real intro sentence."""
    raw = ex.get('html') or ''
    if not ex.get('img') or not raw:
        return 'table/text' if raw else 'none', raw, raw
    if '<table' in raw.lower():
        return 'kept (table)', raw, raw
    txt = _plain_text(raw)
    cleaned = re.sub(r'^[a-z]+(?=[A-Z])', '', txt).strip()
    is_sentence = (
        bool(re.match(r'^[A-Z]', cleaned))
        and len(cleaned.split()) >= 6
        and not re.search(r'[a-z][A-Z]|[0-9][A-Z]{2,}|[A-Z]{2}[a-z]', cleaned)
    )
    if is_sentence:
        new_html = f'<p>{_html.escape(cleaned, quote=False)}</p>'
        action = 'kept (stripped leading junk)' if cleaned != txt else 'kept (sentence)'
        ex['html'] = new_html
        return action, raw, new_html
    ex.pop('html', None)
    return 'dropped (junk)', raw, ''


def _write_exhibits_report(rows, path, label):
    def cell(s):
        if not s:
            return '*(empty)*'
        t = _plain_text(s) if '<table' in s.lower() else s
        return t.replace('\n', ' ').replace('|', '\\|')

    counts = Counter(act for _, _, act, _, _ in rows)
    lines = [
        f'# {label} Exhibits Text Before / After Report',
        '',
        f'Scope: **{len(rows)} exhibits** used by scoped questions. '
        f"Kept tables/text: **{counts['table/text']}** · Kept sentence: **{counts['kept (sentence)']}** · "
        f"Stripped leading junk + kept: **{counts['kept (stripped leading junk)']}** · "
        f"Dropped junk alongside img: **{counts['dropped (junk)']}** · Empty: **{counts['none']}**.",
        '',
        '| Exhibit ID | Image | Action | Before (`html`) | After (`html`) |',
        '| --- | --- | --- | --- | --- |',
    ]
    for xid, img, act, before, after in rows:
        lines.append(f'| `{xid}` | `{img or "—"}` | {act} | {cell(before)} | {cell(after)} |')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _import_path(mod_name, file_path):
    spec = importlib.util.spec_from_file_location(mod_name, str(file_path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _norm_cards(raw_cards):
    out = []
    for c in raw_cards:
        if isinstance(c, dict):
            out.append(dict(c))
        elif isinstance(c, (list, tuple)) and len(c) == 4:
            out.append({'ch': c[0], 'kind': c[1], 'front': c[2], 'back': c[3]})
        else:
            raise ValueError(f'Unsupported card entry: {c!r}')
    return out


# --------------------------------------------------------------------------- Main build
def build_course(src_dir, app_or_out, kit_dir, tz=None, run_checks=True, run_stamp=True):
    src_dir = Path(src_dir).resolve()
    target = Path(app_or_out).resolve()
    kit_dir = Path(kit_dir).resolve()

    if target.suffix.lower() == '.js':
        out_path = target
        app_dir = target.parent.parent if target.parent.name == 'course' else None
    else:
        app_dir = target
        out_path = app_dir / 'course' / 'course.js'

    raw_cfg = load_yaml_or_json(src_dir)
    pipe = dict(raw_cfg.get('pipeline') or {})
    for k in CONFIG_KEYS - {'pipeline'}:
        if k in raw_cfg and k not in pipe:
            pipe[k] = raw_cfg[k]

    course = {k: v for k, v in raw_cfg.items() if k not in CONFIG_KEYS}
    course.setdefault('updated', '')
    course.setdefault('build', '')

    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
    if kit_dir.is_dir() and str(kit_dir) not in sys.path:
        sys.path.insert(0, str(kit_dir))

    # ---- notes/*.html
    notes_dir = src_dir / 'notes'
    notes = {}
    if notes_dir.is_dir():
        note_files = {p.stem: p for p in sorted(notes_dir.glob('*.html'))}
        for ch_obj in course.get('chapters', []):
            cid = ch_obj['id']
            if cid in note_files:
                notes[cid] = note_files[cid].read_text(encoding='utf-8')
        for cid, p in note_files.items():
            if cid not in notes:
                notes[cid] = p.read_text(encoding='utf-8')
    if 'notes' in course and isinstance(course['notes'], dict):
        notes.update(course['notes'])
    course['notes'] = notes

    # ---- authored cards + questions (authored.py and/or cards.json + questions/*.json)
    raw_cards = list(course.get('cards') or [])
    authored_qs = []
    origin_of = None
    authored_py = src_dir / 'authored.py'
    if authored_py.exists():
        amod = _import_path('authored', authored_py)
        raw_cards.extend(getattr(amod, 'CARDS', []))
        authored_qs.extend(dict(q) for q in getattr(amod, 'Q', []))
        origin_of = getattr(amod, 'origin_of', None)

    cards_json = src_dir / 'cards.json'
    if cards_json.exists():
        raw_cards.extend(json.loads(cards_json.read_text(encoding='utf-8')))
    if (src_dir / 'cards').is_dir():
        for jf in sorted((src_dir / 'cards').glob('*.json')):
            raw_cards.extend(json.loads(jf.read_text(encoding='utf-8')))

    q_dir = src_dir / 'questions'
    if q_dir.is_dir():
        for jf in sorted(q_dir.glob('*.json')):
            data = json.loads(jf.read_text(encoding='utf-8'))
            authored_qs.extend(data if isinstance(data, list) else data.get('q', []))

    default_origin = course.get('defaultOrigin', 'ai')
    for q in authored_qs:
        if 'origin' not in q:
            if callable(origin_of):
                o, r = origin_of(q)
                q['origin'] = o
                if r:
                    q['ref'] = r
            else:
                q['origin'] = default_origin
        q.pop('src', None)

    # ---- bank/*.json (or bank.json) + bank_refs.json + exhibits
    bank_qs = list(course.get('questions') or [])
    exhibits = dict(course.get('exhibits') or {})
    bank_pdfs = dict(pipe.get('bankPdf') or {})

    refs = {}
    refs_file = src_dir / 'bank_refs.json'
    if refs_file.exists():
        refs.update(json.loads(refs_file.read_text(encoding='utf-8')))

    bank_files = []
    if (src_dir / 'bank.json').exists():
        bank_files.append(src_dir / 'bank.json')
    if (src_dir / 'bank').is_dir():
        for p in sorted((src_dir / 'bank').glob('*.json')):
            if p.stem.endswith('_refs') or p.stem == 'refs':
                refs.update(json.loads(p.read_text(encoding='utf-8')))
            else:
                bank_files.append(p)

    for bf in bank_files:
        bdata = json.loads(bf.read_text(encoding='utf-8'))
        if isinstance(bdata, list):
            bank_qs.extend(dict(q) for q in bdata)
        else:
            bank_qs.extend(dict(q) for q in bdata.get('q', []))
            exhibits.update(bdata.get('x', {}))

    if (src_dir / 'exhibits.json').exists():
        exhibits.update(json.loads((src_dir / 'exhibits.json').read_text(encoding='utf-8')))

    for q in bank_qs:
        if q.get('stem'):
            q['stem'] = META_RE.sub('', q['stem']).strip()
        if q.get('o'):
            q['o'] = [META_RE.sub('', str(o)).strip() for o in q['o']]
        q.setdefault('origin', 'bank')
        if q['origin'] == 'bank' and q.get('id') in refs and 'ref' not in q:
            r = refs[q['id']]
            if isinstance(r, dict):
                q['ref'] = {
                    'file': bank_pdfs.get(q['ch'], r.get('file', '')),
                    'page': str(r.get('page', '')),
                    'item': ('Q' + str(r['num'])) if r.get('num') else r.get('item', ''),
                }
        elif q['origin'] == 'bank' and q.get('ch') in bank_pdfs and 'ref' not in q:
            r = refs.get(q.get('id'), {})
            q['ref'] = {
                'file': bank_pdfs[q['ch']],
                'page': str(r.get('page', '')),
                'item': ('Q' + str(r['num'])) if r.get('num') else '',
            }
        q.pop('src', None)

    cards = _norm_cards(raw_cards)
    course['cards'] = cards
    course['exhibits'] = exhibits

    # ---- question ordering
    order = {c['id']: i for i, c in enumerate(course.get('chapters', []))}
    rank = dict(DEFAULT_RANK)
    if pipe.get('originRank'):
        rank = {o: i for i, o in enumerate(pipe['originRank'])}

    qs = authored_qs + bank_qs
    qs.sort(key=lambda q: (order.get(q.get('ch'), 999), rank.get(q.get('origin', default_origin), 999)))

    # ---- merge explanations from why/*.json
    why_map = {}
    why_globs = pipe.get('whyGlobs') or ['why/*.json']
    if isinstance(why_globs, str):
        why_globs = [why_globs]
    for pat in why_globs:
        for f in sorted(src_dir.glob(pat)):
            why_map.update(json.loads(f.read_text(encoding='utf-8')))
    why_types = set(pipe.get('whyTypes') or ['mcq'])
    nwhy = 0
    for q in qs:
        w = why_map.get(q.get('id'))
        if not w:
            continue
        if w.get('why') and not q.get('why') and q.get('type') in why_types:
            q['why'] = w['why']
            q['whyBy'] = 'ai'
            nwhy += 1
        if w.get('sec') and not q.get('sec'):
            q['sec'] = w['sec']
        if w.get('dup') and w['dup'] != q.get('id'):
            q['dup'] = w['dup']
    print('explanations merged', nwhy)

    # ---- join PDF hyphenation splits ([a-z]- [a-z]) using course vocabulary
    if pipe.get('joinHyphens', True):
        words = set()
        for ch_html in notes.values():
            words.update(re.findall(r'[a-z]+', _plain_text(ch_html).lower()))
        for c in cards:
            words.update(re.findall(r'[a-z]+', _plain_text(f"{c.get('front', '')} {c.get('back', '')}").lower()))
        for q in qs:
            parts = [q.get('stem', ''), q.get('why', '')] + [str(o) for o in (q.get('o') or [])]
            words.update(re.findall(r'[a-z]+', _plain_text(' '.join(parts)).lower()))

        def _join_hyphens(qid, loc, txt):
            if not txt or '- ' not in txt:
                return txt

            def _sub(m):
                joined = m.group(1) + m.group(2)
                if joined in words:
                    print(f'hyphen join: {qid} {loc}: {m.group(0)!r} -> {joined!r}')
                    return joined
                return m.group(0)

            return HYPHEN_RE.sub(_sub, txt)

        for q in qs:
            if q.get('stem'):
                q['stem'] = _join_hyphens(q['id'], 'stem', q['stem'])
            if q.get('o'):
                q['o'] = [_join_hyphens(q['id'], f'o[{i}]', str(o)) for i, o in enumerate(q['o'])]
            if q.get('why'):
                q['why'] = _join_hyphens(q['id'], 'why', q['why'])

    # ---- drop empty-option MCQs
    if pipe.get('dropEmptyMcq', True):
        nb = len(qs)
        qs = [
            q for q in qs
            if not (q.get('type') == 'mcq' and all(re.sub(r'[^A-Za-z0-9]', '', re.sub(r'<[^>]+>', '', str(o))) == '' for o in (q.get('o') or [])))
        ]
        print('dropped (no option text)', nb - len(qs))

    scope = set(pipe['scope']) if pipe.get('scope') else {c['id'] for c in course.get('chapters', [])}

    # ---- deduplicate MCQs
    def _ex_key(ex):
        if isinstance(ex, (list, tuple)):
            return tuple(sorted(str(x) for x in ex))
        return ex

    if pipe.get('dedup', True):
        def _norm(x):
            return re.sub(r'[^a-z0-9]', '', re.sub(r'<[^>]+>', '', str(x)).lower())

        seen = {}
        ndup = 0
        for q in qs:
            if q.get('type') != 'mcq' or q.get('ch') not in scope:
                continue
            key = (q['ch'], _norm(q['stem']), tuple(sorted(_norm(o) for o in q['o'])), _ex_key(q.get('ex')))
            if q.get('dup'):
                ndup += 1
            elif key in seen:
                q['dup'] = seen[key]
                ndup += 1
            else:
                seen[key] = q['id']
        print('duplicates tagged', ndup)

    # ---- scope filter
    if pipe.get('scope'):
        course['chapters'] = [c for c in course.get('chapters', []) if c['id'] in scope]
        course['sections'] = [x for x in course.get('sections', []) if x.get('ch') in scope]
        course['notes'] = {k: v for k, v in course['notes'].items() if k in scope}
        course['cards'] = [x for x in course['cards'] if x.get('ch') in scope]
        qs = [q for q in qs if q.get('ch') in scope]
    course['questions'] = qs

    # ---- deterministic card IDs + FNV-1a alias preservation
    card_mode = pipe.get('cardIdMode', 'auto')
    if card_mode != 'keep':
        renumber = card_mode == 'renumber'
        used_ids = set() if renumber else {str(c['id']) for c in course['cards'] if c.get('id')}
        ch_seq = {}
        for c in course['cards']:
            ch = c['ch']
            if renumber or not c.get('id'):
                while True:
                    ch_seq[ch] = ch_seq.get(ch, 0) + 1
                    cand = f'k-{ch}-{ch_seq[ch]:02d}'
                    if renumber or cand not in used_ids:
                        break
                c['id'] = cand
                used_ids.add(cand)
            else:
                used_ids.add(str(c['id']))
            if not c.get('aliases'):
                c['aliases'] = [f"k-{ch}-{_fnv1a_js_b36(_strip_for_hash(c['front']))}"]

    # ---- filter used exhibits + clean junk PDF text
    used = set()
    for q in course['questions']:
        ex = q.get('ex')
        if isinstance(ex, (list, tuple)):
            used.update(x for x in ex if x)
        elif ex:
            used.add(ex)
    course['exhibits'] = {k: dict(v) for k, v in course['exhibits'].items() if k in used}
    if pipe.get('cleanExhibits', True):
        exhibit_rows = []
        for xid in sorted(course['exhibits']):
            ex = course['exhibits'][xid]
            act, before, after = _clean_exhibit(ex)
            exhibit_rows.append((xid, ex.get('img') or '', act, before, after))
        rep_rel = pipe.get('exhibitsReport')
        if rep_rel:
            _write_exhibits_report(exhibit_rows, src_dir / rep_rel, course.get('code', course.get('id', 'Course')))

    # ---- formulas & search config (formulas*.py or formulas.json / search.json)
    fmod = None
    f_candidates = []
    if (src_dir / 'formulas.py').exists():
        f_candidates.append(src_dir / 'formulas.py')
    f_candidates.extend(sorted(p for p in src_dir.glob('formulas_*.py')))
    if f_candidates:
        fmod = _import_path(f_candidates[0].stem, f_candidates[0])
        if hasattr(fmod, 'FORMULAS') and 'formulas' not in course:
            course['formulas'] = fmod.FORMULAS
        if hasattr(fmod, 'SEARCH_ALIASES') and 'searchAliases' not in course:
            course['searchAliases'] = fmod.SEARCH_ALIASES
        if hasattr(fmod, 'SEARCH_TESTS') and 'searchTests' not in course:
            course['searchTests'] = fmod.SEARCH_TESTS

    for fname, key in (('formulas.json', 'formulas'), ('papers.json', 'papers'),
                       ('frameworks.json', 'frameworks'), ('essay.json', 'essay')):
        fp = src_dir / fname
        if fp.exists() and key not in course:
            course[key] = json.loads(fp.read_text(encoding='utf-8'))

    if (src_dir / 'search.json').exists():
        sdata = json.loads((src_dir / 'search.json').read_text(encoding='utf-8'))
        for sk in ('searchAliases', 'searchTests'):
            if sk in sdata and sk not in course:
                course[sk] = sdata[sk]

    # ---- figures: <!--fig:id--> placeholders in notes
    figs_all = {}
    figs_n_all = {}
    fig_paths = []
    if pipe.get('figures'):
        for item in pipe['figures']:
            p = src_dir / (item if item.endswith('.py') else f'{item}.py')
            fig_paths.append(p)
    else:
        fig_paths.extend(sorted(src_dir.glob('figs*.py')))
        if (src_dir / 'figures').is_dir():
            fig_paths.extend(sorted((src_dir / 'figures').glob('*.py')))

    fig_mods = [_import_path(fp.stem, fp) for fp in fig_paths]
    for mod in fig_mods:
        if hasattr(mod, 'FIGS'):
            figs_all.update(mod.FIGS)
        if hasattr(mod, 'FIGS_N'):
            figs_n_all.update(mod.FIGS_N)

    has_fig_notes = any('<!--fig:' in html for html in course['notes'].values())
    fw_items = (course.get('frameworks') or {}).get('items') or []
    has_fig_fw = any('<!--fig:' in (it.get('body') or '') for it in fw_items)
    if has_fig_notes or has_fig_fw:
        from figkit import figure
        ch_num = {c['id']: c.get('n', c['id']) for c in course.get('chapters', [])}
        nfig = 0
        for ch in list(course['notes']):
            num = ch_num.get(ch, ch)
            k = [0]

            def rep(m):
                fid = m.group(1)
                if fid not in figs_all:
                    raise KeyError(f'Missing figure {fid!r} referenced in notes/{ch}.html')
                fn, cap = figs_all[fid]
                k[0] += 1
                nf = figs_n_all.get(fid)
                wide_svg = fn() if callable(fn) else fn
                narrow_svg = (nf() if callable(nf) else nf) if nf else None
                return figure(wide_svg, f'Figure {num}.{k[0]}', cap, narrow_svg)

            course['notes'][ch] = re.sub(r'<!--fig:([\w-]+)-->', rep, course['notes'][ch])
            nfig += k[0]
        for it in fw_items:
            body = it.get('body') or ''
            if '<!--fig:' not in body:
                continue
            fk = [0]

            def rep_fw(m):
                fid = m.group(1)
                if fid not in figs_all:
                    raise KeyError(f"Missing figure {fid!r} referenced in framework {it.get('id', '?')}")
                fn, cap = figs_all[fid]
                fk[0] += 1
                nf = figs_n_all.get(fid)
                wide_svg = fn() if callable(fn) else fn
                narrow_svg = (nf() if callable(nf) else nf) if nf else None
                return figure(wide_svg, f'Figure {fk[0]}', cap, narrow_svg)

            it['body'] = re.sub(r'<!--fig:([\w-]+)-->', rep_fw, body)
            nfig += fk[0]
        assert '<!--fig:' not in json.dumps(course['notes']), 'Unresolved <!--fig:--> placeholder in notes'
        assert '<!--fig:' not in json.dumps(fw_items), 'Unresolved <!--fig:--> placeholder in frameworks'
        print('figures', nfig)

    # ---- figures inside questions (stem, work, model, why, steps[]) and essay strings
    fig_re = re.compile(r'<!--fig:([\w-]+)-->')

    def _expand_any(val, where):
        if isinstance(val, str):
            if '<!--fig:' not in val:
                return val
            from figkit import figure

            def rep_any(m):
                fid = m.group(1)
                if fid not in figs_all:
                    raise KeyError(f'Missing figure {fid!r} referenced in {where}')
                fn, cap = figs_all[fid]
                nf = figs_n_all.get(fid)
                wide_svg = fn() if callable(fn) else fn
                narrow_svg = (nf() if callable(nf) else nf) if nf else None
                return figure(wide_svg, 'Figure', cap, narrow_svg)
            return fig_re.sub(rep_any, val)
        if isinstance(val, list):
            return [_expand_any(v, where) for v in val]
        if isinstance(val, dict):
            return {k: _expand_any(v, where) for k, v in val.items()}
        return val

    for q in course['questions']:
        for fld in ('stem', 'work', 'model', 'why', 'steps'):
            if fld in q:
                q[fld] = _expand_any(q[fld], f"question {q.get('id', '?')}.{fld}")
    if course.get('essay'):
        course['essay'] = _expand_any(course['essay'], 'essay')
    assert '<!--fig:' not in json.dumps(course['questions']), 'Unresolved <!--fig:--> placeholder in questions'

    # ---- sections: beats, lede, inline checks, minutes, kind; merged -> secAlias
    _apply_sections(course)

    comment = pipe.get('comment') or f"/* {course.get('code', course.get('id', 'Course'))} — {course.get('title', 'Course')}. Generated by build_course.py. */"
    js = comment.rstrip() + '\nwindow.COURSE = ' + json.dumps(course, ensure_ascii=False, indent=1) + ';\n'
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(js, encoding='utf-8')
    print('wrote', out_path, 'questions', len(course['questions']), 'cards', len(course['cards']),
          'exhibits', len(course['exhibits']), 'bytes', len(js))

    # ---- stamp + strict check
    if run_stamp and app_dir and (app_dir / 'engine' / 'app.js').exists():
        scmd = [sys.executable, str(kit_dir / 'stamp.py'), str(app_dir)]
        if tz:
            scmd.extend(['--tz', tz])
        sr = subprocess.run(scmd, check=False)
        if sr.returncode != 0:
            return sr.returncode

    if run_checks:
        ccmd = [sys.executable, str(kit_dir / 'check_course.py'), str(out_path), '--strict']
        cr = subprocess.run(ccmd, check=False)
        if cr.returncode != 0:
            return cr.returncode

    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('src', help='Course source folder (<course>-src)')
    ap.add_argument('out', help='App folder (writes <app>/course/course.js) or direct .js path')
    ap.add_argument('--kit', default=str(Path(__file__).resolve().parent), help="Path to the kit's scripts folder")
    ap.add_argument('--tz', default=None, help='IANA timezone passed to stamp.py')
    ap.add_argument('--no-check', action='store_true', help='Skip check_course.py --strict')
    ap.add_argument('--no-stamp', action='store_true', help='Skip stamp.py')
    args = ap.parse_args()
    rc = build_course(args.src, args.out, args.kit, tz=args.tz, run_checks=not args.no_check, run_stamp=not args.no_stamp)
    raise SystemExit(rc)


if __name__ == '__main__':
    main()

"""Parse a Cengage/ExamView-style test-bank .docx (stem / a. b. c. d. / ANS: … metadata)
into questions + exhibits. Exhibits = 'Figure X-Y' / 'Table X-Y' blocks; questions that say
'Refer to …' are linked to the most recent exhibit."""
import html
import json
import re
import sys
import zipfile
from lxml import etree

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def ptext(p):
    parts = []
    for node in p.iter():
        if node.tag == W + 't':
            t = html.escape(node.text or '', quote=False)
            rpr = node.getparent().find(W + 'rPr')
            va = None
            if rpr is not None:
                v = rpr.find(W + 'vertAlign')
                if v is not None:
                    va = v.get(W + 'val')
            if va == 'superscript' and t.strip():
                t = '<sup>' + t + '</sup>'
            elif va == 'subscript' and t.strip():
                t = '<sub>' + t + '</sub>'
            parts.append(t)
        elif node.tag in (W + 'tab', W + 'br'):
            parts.append(' ')
    s = ''.join(parts).replace('</sup><sup>', '').replace('</sub><sub>', '')
    return re.sub(r'\s+', ' ', s).strip()


def has_img(el):
    return len(el.findall('.//' + W + 'drawing')) + len(el.findall('.//' + W + 'pict')) > 0


def tbl_rows(t):
    rows = []
    for tr in t.findall(W + 'tr'):
        row = []
        for tc in tr.findall(W + 'tc'):
            span = tc.find(f'{W}tcPr/{W}gridSpan')
            span = int(span.get(W + 'val')) if span is not None else 1
            row.append((' '.join(ptext(p) for p in tc.iter(W + 'p') if ptext(p)), span))
        rows.append(row)
    return rows


def tbl_html(t):
    rows = [r for r in tbl_rows(t) if any(c for c, _ in r)]
    h = '<table class="xt">'
    for i, r in enumerate(rows):
        tag = 'th' if i == 0 else 'td'
        h += '<tr>' + ''.join(f'<{tag}' + (f' colspan="{s}"' if s > 1 else '') + f'>{c}</{tag}>' for c, s in r) + '</tr>'
    return h + '</table>'


def is_option_tbl(t):
    cells = [c for r in tbl_rows(t) for c, _ in r]
    return any(re.fullmatch(r'[a-e]\.', c) for c in cells)


CAP = re.compile(r'^(Figure|Table|Scenario|Exhibit)\s+\d+-\d+\b', re.I)
ANS_RE = re.compile(r'ANS:\s*(True|False|[A-ETFa-etf])\b')


def _parse_ans(t):
    m = ANS_RE.match(t)
    if not m:
        return None
    tok = m.group(1).upper()
    return tok[0]  # 'T', 'F', or 'A'..'E'


def parse(path, chap):
    root = etree.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    body = root.find(W + 'body')
    blocks = []
    for ch in body:
        if ch.tag == W + 'sdt':
            c = ch.find(W + 'sdtContent')
            kids = list(c) if c is not None else []
        else:
            kids = [ch]
        for k in kids:
            if k.tag in (W + 'p', W + 'tbl'):
                blocks.append(k)
    Q, X = [], []
    ex = None
    state = 'idle'   # idle | exhibit | stem | opts | meta
    q = None
    for b in blocks:
        if b.tag == W + 'p':
            t = ptext(b)
            num = b.find(f'{W}pPr/{W}numPr') is not None
            if not t and not has_img(b):
                continue
            if state in ('opts', 'stem') and re.match(r'^([A-E]|T|F)\s+(PTS|DIF):', t):
                t = 'ANS: ' + t
            if re.match(r'^ANS:', t) and q is not None:
                q['ans'] = _parse_ans(t)
                for k, v in re.findall(r'(DIF|REF|PTS):\s*([\w\-\.]+)', t):
                    q['meta'][k] = v
                state = 'meta'
                continue
            if state == 'meta' and q is not None and re.match(r'^(NAT|LOC|TOP|MSC|DIF|REF)\s*:', t):
                for k, v in re.findall(r'(NAT|LOC|TOP|MSC|DIF|REF):\s*(.*?)(?=\s+(?:NAT|LOC|TOP|MSC|DIF|REF):|$)', t):
                    q['meta'][k] = v.strip()
                continue
            capm = CAP.match(t) or (re.search(r'(Figure|Table)\s+\d+-\d+\s*$', t) if (has_img(b) or state in ('idle', 'meta')) else None)
            if capm and not num:
                lab = re.search(r'(Figure|Table|Scenario|Exhibit)\s+\d+-\d+', t).group(0)
                if state == 'exhibit' and ex and not ex['label']:
                    ex['label'] = lab
                else:
                    ex = {'id': f'{chap}-x{len(X)+1:02d}', 'label': lab, 'parts': [], 'img': has_img(b)}
                    X.append(ex)
                rest = t.replace(lab, '').strip() if CAP.match(t) else ''
                if rest:
                    ex['parts'].append(('p', rest))
                state = 'exhibit'
                continue
            if has_img(b) and state in ('idle', 'meta') and not num:
                ex = {'id': f'{chap}-x{len(X)+1:02d}', 'label': '', 'parts': [], 'img': True}
                X.append(ex)
                state = 'exhibit'
                continue
            if num:
                q = {'stem': [t], 'opts': [], 'meta': {}, 'ex': None}
                Q.append(q)
                state = 'stem'
                if re.search(r'\bRefer to\b|\bSee (Figure|Table)\b', t, re.I) and X:
                    q['ex'] = X[-1]['id']
                continue
            if state == 'exhibit':
                if has_img(b):
                    ex['img'] = True
                if t:
                    ex['parts'].append(('p', t))
                continue
            if state == 'stem':
                if re.fullmatch(r'[a-e]\.', t):
                    state = 'opts'
                    q['opts'].append('')
                    continue
                q['stem'].append(t)
                continue
            if state == 'opts':
                if re.fullmatch(r'[a-e]\.', t):
                    q['opts'].append('')
                    continue
                q['opts'][-1] = (q['opts'][-1] + ' ' + t).strip()
                continue
            if state in ('idle', 'meta') and t and not re.match(r'^(Chapter|MULTIPLE CHOICE|TRUE/FALSE|SHORT ANSWER|Measuring)', t, re.I):
                print('  [unplaced]', chap, repr(t[:80]), file=sys.stderr)
        else:  # table
            if state == 'exhibit' and not is_option_tbl(b):
                if has_img(b):
                    ex['img'] = True
                ex['parts'].append(('tbl', tbl_html(b)))
                continue
            if q is not None and state in ('stem', 'opts', 'meta') and (state != 'meta' or 'ANS' in ''.join(ptext(p) for p in b.iter(W + 'p'))):
                # options table: walk cell paragraphs
                for p in b.iter(W + 'p'):
                    t = ptext(p)
                    if not t:
                        continue
                    if re.match(r'^ANS:', t) or (state == 'meta' and re.match(r'^(NAT|LOC|TOP|MSC)\s*:', t)):
                        ans = _parse_ans(t)
                        if ans:
                            q['ans'] = ans
                        for k, v in re.findall(r'(NAT|LOC|TOP|MSC|DIF|REF|PTS):\s*(.*?)(?=\s+(?:NAT|LOC|TOP|MSC|DIF|REF|PTS):|$)', t):
                            q['meta'][k] = v.strip()
                        state = 'meta'
                        continue
                    if re.fullmatch(r'[a-e]\.', t):
                        q['opts'].append('')
                        state = 'opts'
                    elif state == 'opts':
                        q['opts'][-1] = (q['opts'][-1] + ' ' + t).strip()
                    else:
                        q['stem'].append(t)
                    if has_img(p):
                        q['img'] = True
                continue
            if state == 'exhibit':
                ex['parts'].append(('tbl', tbl_html(b)))
                continue
            print('  [stray table]', chap, file=sys.stderr)
    out = []
    for n, q in enumerate(Q, 1):
        a = q.get('ans')
        if a in ('T', 'F'):
            item = {
                'id': f'{chap}-tb{n:03d}',
                'n': n,
                'type': 'tf',
                'stem': ' '.join(q['stem']).strip(),
                'a': (a == 'T'),
                'ex': q['ex'],
                'meta': q['meta'],
                'img': q.get('img', False),
            }
            if q['opts']:
                item['o'] = q['opts']
        else:
            item = {
                'id': f'{chap}-tb{n:03d}',
                'n': n,
                'type': 'mcq',
                'stem': ' '.join(q['stem']).strip(),
                'o': q['opts'],
                'a': 'ABCDE'.index(a) if a and a in 'ABCDE' else None,
                'ex': q['ex'],
                'meta': q['meta'],
                'img': q.get('img', False),
            }
        out.append(item)
    return out, X


def _is_bad(q):
    if q.get('type') == 'tf':
        return not isinstance(q.get('a'), bool)
    o = q.get('o') or []
    a = q.get('a')
    return a is None or isinstance(a, bool) or not isinstance(a, int) or len(o) < 2 or not (0 <= a < len(o))


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit('usage: parse_bank.py <bank.docx> <chap-id> <out.json>')
    path, chap, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    Q, X = parse(path, chap)
    bad = [q for q in Q if _is_bad(q)]
    print(
        chap,
        'questions', len(Q),
        'exhibits', len(X),
        'img-exhibits', sum(x['img'] for x in X),
        'bad', len(bad),
        'linked', sum(1 for q in Q if q['ex']),
        'refer-unlinked', sum(1 for q in Q if not q['ex'] and re.search('Refer to', q['stem'])),
    )
    for b in bad[:8]:
        print('  BAD', b['n'], b['stem'][:80], b.get('o'), b['a'])
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump({'q': Q, 'x': X}, f, ensure_ascii=False, indent=0)

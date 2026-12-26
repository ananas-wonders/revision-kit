"""pictokit: whiteboard-style pictures for revision-app notes (engine >= 5.2.0).

A lecturer explains a new idea with a quick drawing first: a balance, two scenes side by side, a row of
people, a chain of small pictures. These builders make those drawings from data. Each returns
(wide_fig, phone_fig), so they work with figkit's @fig_pair exactly like chain() or bars().

    from figkit import fig_pair
    import pictokit as pic

    @fig_pair('ch2-tradeoff', 'Everything on one pan has to come off the other.')
    def _():
        return pic.balance('A budget balances housing against everything else',
                           left=dict(icons=['house-line'], head='Rent', body='$900 a month', tone='a'),
                           right=dict(icons=['hamburger', 'bus', 'film-strip'], head='Everything else', body='$600 a month', tone='br'),
                           tilt=-0.6)

Pick the picture by the shape of the idea:
    balance   two forces weighed against each other          tilt says which side wins
    versus    two cases a student mixes up                   same slots on both sides
    change    the same thing before and after                the middle says what happened
    flow      cause, then effect, then effect (loop=True for a cycle, arrows=False for a set of kinds)
    sorter    one question that decides which case you have
    spectrum  cases between two extremes
    hub       one idea and the parts that feed it
    crowd     "35 of 100 people": shares as people
    piles     how much each extra step adds
    stack     parts of a total, drawn to scale
    story     events in time order
    response  how strongly one thing answers another

tone: '' neutral, 'a' course accent, 'g' good, 'r' bad, 'br' amber. Meaning first: do not tone for decoration.
Icon names: `python scripts/pictokit.py --icons`. An unknown name raises, with close matches.
Numbers drawn to scale (crowd, piles, stack, response) must be the course's own numbers.
"""
import difflib, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import Fig, esc, num, wrap_text  # noqa: E402

ICONS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'picto_icons.json'), encoding='utf-8'))
TONES = ('', 'a', 'g', 'r', 'br')
#        size  line  average glyph width in em
_KIND = {'n': (28, 35, .56), 'h': (16, 20, .53), 'b': (13.5, 18, .52), 'k': (12.5, 16, .55)}
# the wide drawing is shown a little smaller than its own units, so its small text is set larger
_WIDE = {'n': (30, 37, .56), 'h': (17.5, 21, .53), 'b': (15, 19, .52), 'k': (14, 17, .55)}
_size = [_KIND]


# ------------------------------------------------------------------ marks
def icon(f, name, cx, cy, size=48, tone='', cls=''):
    """draw an icon centred on (cx, cy)"""
    if name not in ICONS:
        near = difflib.get_close_matches(name, ICONS, 4, .4)
        raise KeyError(f"no icon called {name!r}" + (f"; close: {', '.join(near)}" if near else '; run pictokit.py --icons'))
    k = size / 256
    return f.add(f'<g class="pic-i {_tone(tone)} {cls}" transform="translate({cx - size / 2:.1f} {cy - size / 2:.1f}) scale({k:.4f})">{ICONS[name]}</g>')

def disc(f, name, cx, cy, r=36, tone=''):
    """an icon on a tinted round"""
    f.circle(cx, cy, r, f'fig-box {_tone(tone) or "n"}')
    return icon(f, name, cx, cy, r * 1.2, tone)

def _tone(t):
    t = t or ''
    if t not in TONES: raise ValueError(f'tone {t!r}: use one of {TONES}')
    return t

def rows_of(s, kind, width):
    fs, _, em = _size[0][kind]
    return wrap_text(s, width, fs * em / .56) if s else []

def put(f, x, y, s, kind='b', width=200, anchor='middle', tone=''):
    """wrapped text whose top edge is y; returns the y below it"""
    if not s: return y
    fs, lh, em = _size[0][kind]
    if kind == 'n' and len(str(s)) * fs * em > width: return put(f, x, y + 4, s, 'h', width, anchor, tone)
    rows = rows_of(s, kind, width); a = f' text-anchor="{anchor}"' if anchor != 'start' else ''
    t = ''.join(f'<tspan x="{x:.1f}" dy="{0 if i == 0 else lh}">{esc(r)}</tspan>' for i, r in enumerate(rows))
    f.add(f'<text class="pic-t {kind}{" w" if _size[0] is _WIDE else ""} {_tone(tone)}" x="{x:.1f}" y="{y + fs * .86:.1f}"{a}>{t}</text>')
    return y + len(rows) * lh

def tall(s, kind, width):
    if not s: return 0
    fs, lh, em = _size[0][kind]
    if kind == 'n' and len(str(s)) * fs * em > width: return tall(s, 'h', width) + 4
    return len(rows_of(s, kind, width)) * lh

def _block(f, x, y, d, width, anchor='middle'):
    """number, heading, body: the text slots every picture shares"""
    t = d.get('tone', '')
    y = put(f, x, y, d.get('num'), 'n', width, anchor, t)
    if d.get('num') and (d.get('head') or d.get('body')): y += 3
    y = put(f, x, y, d.get('head'), 'h', width, anchor)
    if d.get('head') and d.get('body'): y += 3
    return put(f, x, y, d.get('body'), 'b', width, anchor)

def _tall(d, width):
    n, h, b = d.get('num'), d.get('head'), d.get('body')
    return tall(n, 'n', width) + tall(h, 'h', width) + tall(b, 'b', width) + (3 if n and (h or b) else 0) + (3 if h and b else 0)

def _item(it, keys=('icon', 'head', 'body', 'tone')):
    return dict(it) if isinstance(it, dict) else dict(zip(keys, it))

def _two(draw, title):
    """run one drawing function for both layouts"""
    out = []
    for w in (720, 340):
        f = Fig(w, 10, title); _size[0] = _KIND if w == 340 else _WIDE
        try: h = math.ceil(draw(f, w, w == 340))
        finally: _size[0] = _KIND
        px, py = (6, 6) if w == 340 else (14, 12)
        f.el = [f'<g transform="translate({px} {py})">' + ''.join(f.el) + '</g>']; f.w, f.h = w + 2 * px, h + 2 * py; out.append(f)
    return tuple(out)

def _limit(xs, lo, hi, what):
    if not lo <= len(xs) <= hi: raise ValueError(f'{what}: {len(xs)} given, use {lo} to {hi}. Split the picture or pick another one.')
    return xs

def _block_arrow(f, x, y, length, thick, tone='', down=False):
    """a chunky arrow, tip at the far end; y is its middle"""
    h = thick; head = min(thick * .75, length * .5)
    p = [(0, -h * .3), (length - head, -h * .3), (length - head, -h / 2), (length, 0), (length - head, h / 2), (length - head, h * .3), (0, h * .3)]
    f.poly([(x + b, y + a) if down else (x + a, y + b) for a, b in p], f'pic-arrow {_tone(tone)}')

def person(x, y, h):
    """path data for a small standing figure whose top-left is (x, y)"""
    r = h * .19; w = h * .62; cx = x + w / 2
    return (f'M{cx - r:.1f} {y + r:.1f}a{r:.1f} {r:.1f} 0 1 0 {2 * r:.1f} 0a{r:.1f} {r:.1f} 0 1 0 -{2 * r:.1f} 0z'
            f'M{x:.1f} {y + h:.1f}v-{h * .22:.1f}a{w / 2:.1f} {w / 2:.1f} 0 0 1 {w:.1f} 0v{h * .22:.1f}z')


# ------------------------------------------------------------------ pictures
def balance(title, left, right, tilt=0, verdict=None):
    """A pair of scales. Each side: dict(icons=[...], num, head, body, tone). tilt -1..1: below zero the left side is heavier."""
    for s in (left, right): _limit(s.get('icons') or [], 1, 6, 'icons on one pan')
    tilt = max(-1, min(1, tilt))
    def draw(f, W, nar):
        cx, half, top, ic = W / 2, (84 if nar else 190), 40, (30 if nar else 44)
        ang = math.radians(tilt * (11 if nar else 8)); drop = 78 if nar else 92; base = top + drop + 74
        tw = 152 if nar else 250; low = 0
        f.add(f'<path class="pic-beam" d="M{cx:.1f} {top:.1f}V{base:.1f}M{cx - 34:.1f} {base:.1f}h68"/>')
        for sgn, s in ((-1, left), (1, right)):
            ex, ey = cx + sgn * half * math.cos(ang), top + sgn * half * math.sin(ang)
            pw = 62 if nar else 92; py = ey + drop
            f.add(f'<path class="pic-cord" d="M{ex:.1f} {ey:.1f}L{ex - pw:.1f} {py:.1f}M{ex:.1f} {ey:.1f}L{ex + pw:.1f} {py:.1f}"/>')
            names = s['icons']; per = 3
            groups = [names[i:i + per] for i in range(0, len(names), per)]
            for r, g in enumerate(groups):
                for i, nm in enumerate(g):
                    icon(f, nm, ex + (i - (len(g) - 1) / 2) * (ic + 2), py - ic / 2 - 1 - r * (ic - 2), ic, s.get('tone', ''))
            f.add(f'<path class="pic-pan {_tone(s.get("tone"))}" d="M{ex - pw - 6:.1f} {py:.1f}h{2 * pw + 12}q-10 15 -{pw + 6} 15t-{pw + 6} -15z"/>')
            low = max(low, py)
        f.add(f'<path class="pic-beam b" d="M{cx - half * math.cos(ang):.1f} {top - half * math.sin(ang):.1f}L{cx + half * math.cos(ang):.1f} {top + half * math.sin(ang):.1f}"/>')
        f.circle(cx, top, 6, 'pic-pivot')
        ty = max(low + 24, base + 14) if nar else low + 24; tx = 85
        y = max(_block(f, (tx if nar else cx - half), ty, left, tw), _block(f, (W - tx if nar else cx + half), ty, right, tw), base + 6)
        if verdict: y = put(f, cx, y + 10, verdict, 'h', W - 40)
        return y + 10
    return _two(draw, title)


def _pair(title, a, b, mid):
    def draw(f, W, nar):
        if nar:
            y = 8
            for i, s in enumerate((a, b)):
                h = max(84, _tall(s, 216) + 28)
                f.rect(8, y, 324, h, f'pic-panel {_tone(s.get("tone"))}', 14); icon(f, s['icon'], 50, y + h / 2, 56, s.get('tone', ''))
                _block(f, 92, y + (h - _tall(s, 216)) / 2, s, 216, 'start'); y += h
                if not i: y = mid(f, 170, y, 0, True)
            return y + 8
        gap = 56 if mid is _vs else 150; pw = (720 - 16 - gap) / 2; tw = pw - 40
        ht = max(_tall(a, tw), _tall(b, tw)); h = 22 + 76 + 12 + ht + 20
        for x, s in ((8, a), (8 + pw + gap, b)):
            f.rect(x, 8, pw, h, f'pic-panel {_tone(s.get("tone"))}', 16); icon(f, s['icon'], x + pw / 2, 8 + 22 + 38, 76, s.get('tone', ''))
            _block(f, x + pw / 2, 8 + 22 + 76 + 12, s, tw)
        mid(f, 360, 8 + h / 2, gap, False)
        return h + 16
    return _two(draw, title)

def _vs(f, x, y, gap, nar):
    if nar: y += 17
    f.circle(x, y, 15, 'fig-box'); f.add(f'<text class="pic-t k" x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle">vs</text>')
    return y + 17

def versus(title, a, b):
    """Two cases side by side. Each: dict(icon, num, head, body, tone). Fill the same slots on both sides."""
    return _pair(title, a, b, _vs)

def change(title, before, after, what, tone=''):
    """The same thing before and after; `what` is the short label on the arrow between them."""
    def mid(f, x, y, gap, nar):
        if nar:
            h = max(40, tall(what, 'k', 200) + 16); _block_arrow(f, 50, y + 4, h - 8, 26, tone, True)
            put(f, 92, y + (h - tall(what, 'k', 220)) / 2, what, 'k', 220, 'start'); return y + h
        _block_arrow(f, x - gap / 2 + 14, y + 10, gap - 28, 36, tone)
        put(f, x, y - 12 - tall(what, 'k', gap - 16), what, 'k', gap - 16)
    return _pair(title, before, after, mid)


def flow(title, steps, loop=None, arrows=True):
    """Small pictures in a row, each leading to the next. steps: (icon, head, body, tone) or dicts.
    loop: text for an arrow from the last back to the first (a cycle). arrows=False shows a set of kinds."""
    st = _limit([_item(s) for s in steps], 2, 6, 'steps')
    def draw(f, W, nar):
        n = len(st)
        if nar:
            y, xs = 8, 38; tw = 340 - 84 - (34 if loop else 12)
            for i, s in enumerate(st):
                h = max(60, _tall(s, tw) + 6); cy = y + 30
                if arrows and i < n - 1: f.arrow(xs, cy + 32, xs, y + h + 15, 'fig-ink', 'fig-inkhead', 8)
                disc(f, s['icon'], xs, cy, 28, s.get('tone', '')); th = _tall(s, tw)
                _block(f, 82, y + max(4, (60 - th) / 2), s, tw, 'start'); last = cy; y += h + (18 if arrows else 10)
            if loop:
                f.route([(xs, last + 32), (xs, y + 4), (326, y + 4), (326, 38), (300, 38)], 'pic-loop', 'fig-inkhead', 14, 8)
                y = put(f, 182, y + 12, loop, 'k', 270)
            return y + 4
        cols = n; cw = 704 / cols; r = 38 if n <= 4 else 33; tw = cw - 18; y = 8; low = 0
        for i, s in enumerate(st):
            cx = 8 + cw * (i + .5); disc(f, s['icon'], cx, y + r, r, s.get('tone', ''))
            if arrows and i < n - 1: f.arrow(cx + r + 10, y + r, cx + cw - r - 10, y + r, 'fig-ink', 'fig-inkhead', 9)
            low = max(low, _block(f, cx, y + 2 * r + 12, s, tw))
        if loop:
            x1, x2 = 8 + cw / 2, 8 + cw * (n - .5); yy = low + 26; lw = len(loop) * 12.5 * .55 + 24
            f.route([(x2, low + 6), (x2, yy), (x1, yy), (x1, low + 6)], 'pic-loop', 'fig-inkhead', 14, 9)
            f.rect(360 - lw / 2, yy - 11, lw, 22, 'pic-gap', 0); put(f, 360, yy - 8, loop, 'k', 420); low = yy + 12
        return low + 8
    return _two(draw, title)


def sorter(title, question, branches):
    """One question, then where each answer leads. branches: dict(when, icon, num, head, body, tone)."""
    br = _limit([_item(b, ('when', 'icon', 'head', 'body', 'tone')) for b in branches], 2, 4, 'branches')
    def draw(f, W, nar):
        qw = 300 if nar else 460; qh = tall(question, 'h', qw - 30) + 22
        n = len(br)
        if nar:
            f.rect(8, 8, 324, qh, 'pic-ask', 14); put(f, 170, 19, question, 'h', qw - 30); y = 8 + qh; x0 = 24; tops = []
            for b in br:
                y += 16; put(f, 50, y, b['when'], 'k', 270, 'start', b.get('tone', '')); tops.append(y + 7); y += tall(b['when'], 'k', 270) + 6
                th = _tall(b, 220); h = max(56, th); icon(f, b['icon'], 72, y + h / 2, 44, b.get('tone', '')); _block(f, 106, y + (h - th) / 2, b, 220, 'start'); y += h
            for t in tops: f.route([(x0, 8 + qh), (x0, t), (44, t)], 'fig-ink', 'fig-inkhead', 8, 7)
            return y + 10
        f.rect(360 - qw / 2, 8, qw, qh, 'pic-ask', 14); put(f, 360, 19, question, 'h', qw - 30)
        cw = 704 / n; tw = cw - 24; y0 = 8 + qh; y1 = y0 + 46; low = 0; wh = max(tall(b['when'], 'k', tw) for b in br)
        for i, b in enumerate(br):
            cx = 8 + cw * (i + .5)
            if abs(cx - 360) < 2: f.arrow(cx, y0, cx, y1, 'fig-ink', 'fig-inkhead', 8)
            else: f.route([(360, y0), (360, y0 + 20), (cx, y0 + 20), (cx, y1)], 'fig-ink', 'fig-inkhead', 10, 8)
            put(f, cx, y1 + 8, b['when'], 'k', tw, 'middle', b.get('tone', ''))
            disc(f, b['icon'], cx, y1 + 8 + wh + 8 + 34, 34, b.get('tone', '')); low = max(low, _block(f, cx, y1 + 8 + wh + 8 + 68 + 10, b, tw))
        return low + 8
    return _two(draw, title)


def spectrum(title, ends, stops, wedge=True):
    """Cases between two extremes. ends: (low, high) words; stops in order: (icon, head, body, tone). wedge: a band that grows towards the high end."""
    st = _limit([_item(s) for s in stops], 2, 5, 'stops')
    def draw(f, W, nar):
        n = len(st)
        if nar:
            y = put(f, 8, 6, ends[0], 'k', 320, 'start') + 6; y0 = y; pos = []
            for s in st:
                h = max(56, _tall(s, 216)) + 14; pos.append((y + h / 2, s, h)); y += h
            f.poly([(14, y0), (18, y0), (30 if wedge else 18, y), (2 if wedge else 14, y)], 'pic-band')
            for cy, s, h in pos:
                disc(f, s['icon'], 66, cy, 25, s.get('tone', '')); f.line(20, cy, 41, cy, 'fig-ink'); _block(f, 106, cy - _tall(s, 216) / 2, s, 216, 'start')
            return put(f, 8, y + 8, ends[1], 'k', 320, 'start') + 6
        cw = 704 / n; r = 34; y = 8; low = 0; by = y + 2 * r + 24
        f.poly([(12, by - 1.5), (708, by - (11 if wedge else 1.5)), (708, by + (11 if wedge else 1.5)), (12, by + 1.5)], 'pic-band')
        for i, s in enumerate(st):
            cx = 8 + cw * (i + .5); disc(f, s['icon'], cx, y + r, r, s.get('tone', '')); f.line(cx, y + 2 * r, cx, by, 'fig-ink'); f.circle(cx, by, 5, 'fig-pt')
            low = max(low, _block(f, cx, by + 40, s, cw - 20))
        put(f, 12, by + 15, ends[0], 'k', 240, 'start'); put(f, 708, by + 15, ends[1], 'k', 240, 'end')
        return low + 8
    return _two(draw, title)


def hub(title, centre, spokes, inward=True):
    """One idea and the parts around it. centre: (icon, head, body, tone). inward=True: the parts feed it; False: it leads to them."""
    c = _item(centre); sp = _limit([_item(s) for s in spokes], 2, 6, 'spokes')
    def draw(f, W, nar):
        if nar:
            tw = 230; h = max(68, _tall(c, tw) + 20); f.rect(8, 8, 324, h, f'pic-panel {_tone(c.get("tone")) or "a"}', 14)
            icon(f, c['icon'], 46, 8 + h / 2, 48, c.get('tone') or 'a'); _block(f, 84, 8 + (h - _tall(c, tw)) / 2, c, tw, 'start'); y = 8 + h; ys = []
            for s in sp:
                th = _tall(s, 212); hh = max(54, th); y += 14; disc(f, s['icon'], 74, y + hh / 2, 25, s.get('tone', '')); _block(f, 112, y + (hh - th) / 2, s, 212, 'start'); ys.append(y + hh / 2); y += hh
            f.line(24, 8 + h + (9 if inward else 0), 24, ys[-1], 'fig-ink')
            if inward: f.head(24, 8 + h + 2, -math.pi / 2, 'fig-inkhead', 8)
            for yy in ys: f.line(24, yy, 49, yy, 'fig-ink') if inward else f.arrow(24, yy, 46, yy, 'fig-ink', 'fig-inkhead', 7)
            return y + 8
        L, R = sp[:(len(sp) + 1) // 2], sp[(len(sp) + 1) // 2:]; tw = 158; gap = 18
        def col(xs): hs = [max(60, _tall(s, tw)) for s in xs]; return hs, sum(hs) + gap * (len(hs) - 1)
        (hl, tl), (hr, tr) = col(L), col(R); cr = 50; H = max(tl, tr, 2 * cr + 16 + _tall(c, 170)); cy = 8 + (H - 16 - _tall(c, 170)) / 2
        for xs, hs, t, sg in ((L, hl, tl, -1), (R, hr, tr, 1)):
            y = 8 + (H - t) / 2
            for s, h in zip(xs, hs):
                dx = 360 + sg * 158; yy = y + h / 2; disc(f, s['icon'], dx, yy, 27, s.get('tone', ''))
                _block(f, dx + sg * 38, y + (h - _tall(s, tw)) / 2, s, tw, 'end' if sg < 0 else 'start')
                ang = math.atan2(cy - yy, 360 - dx); p1 = (dx + 33 * math.cos(ang), yy + 33 * math.sin(ang)); p2 = (360 - (cr + 7) * math.cos(ang), cy - (cr + 7) * math.sin(ang))
                f.arrow(*(p1 + p2 if inward else p2 + p1), 'fig-ink', 'fig-inkhead', 8); y += h + gap
        disc(f, c['icon'], 360, cy, cr, c.get('tone') or 'a'); _block(f, 360, cy + cr + 12, c, 170)
        return H + 16
    return _two(draw, title)


def crowd(title, groups, per_row=None):
    """Shares as people. groups: dict(label, on, of, body, tone): `on` of `of` figures are filled.
    per_row defaults to 10, or 20 for a crowd over 40."""
    gs = _limit([_item(g, ('label', 'on', 'of', 'body', 'tone')) for g in groups], 1, 3, 'groups')
    for g in gs:
        if not (0 <= g['on'] <= g['of'] <= 100 and g['on'] == int(g['on'])): raise ValueError(f"crowd: {g['on']} of {g['of']} people; use whole people, 100 at most")
    per_row = per_row or (20 if max(g['of'] for g in gs) > 40 else 10)
    def draw(f, W, nar):
        n = 1 if nar else len(gs); cw = (W - 16) / n; y = 8; low = 0
        for i, g in enumerate(gs):
            x = 8 + (0 if nar else i * cw); iw = min(cw - 28, 420); cell = iw / per_row; h = min(cell * 1.32, 40); rh = h + 6; t = g.get('tone') or 'a'
            yy = put(f, x + 2, y, f"{g['on']} of {g['of']}", 'n', iw, 'start', t); yy = put(f, x + 2, yy + 2, g['label'], 'h', iw, 'start') + 10
            d = {True: '', False: ''}
            for k in range(int(g['of'])): d[k < g['on']] += person(x + (k % per_row) * cell + 2, yy + (k // per_row) * rh, h)
            if d[False]: f.path(d[False], 'pic-who off')
            if d[True]: f.path(d[True], f'pic-who {_tone(t)}')
            yy += math.ceil(g['of'] / per_row) * rh + 4; yy = put(f, x + 2, yy, g.get('body'), 'b', iw, 'start')
            if nar: y = yy + 18
            low = max(low, yy)
        return low + 8
    return _two(draw, title)


def piles(title, items, unit=1, unit_label='', top=None, fmt='{:g}'):
    """How much each step adds, as piles drawn to scale. items: (label, value, note, tone); one disc stands for `unit`."""
    it = _limit([_item(i, ('label', 'value', 'body', 'tone')) for i in items], 2, 8, 'piles'); vm = max(i['value'] for i in it)
    if vm / unit > 24: raise ValueError(f'piles: the tallest pile has {vm / unit:.0f} discs; use a larger unit')
    if min(i['value'] for i in it) < 0: raise ValueError('piles: values cannot be negative; use change() or a chart')
    def draw(f, W, nar):
        n = len(it); cw = (W - 16) / n; dw = min(cw - (8 if nar else 22), 64); dh = 9 if vm / unit > 12 else 12; H = vm / unit * dh; y = 8
        if top: y = put(f, 8, y, top, 'k', W - 16, 'start') + 10
        base = y + 24 + H; low = base
        f.line(8, base + 2, W - 8, base + 2, 'fig-ax')
        for i, p in enumerate(it):
            cx = 8 + cw * (i + .5); t = p.get('tone') or 'a'; k = p['value'] / unit; yy = base
            for j in range(math.ceil(k - 1e-9)):
                part = min(1, k - j); hh = max(2.5, dh * part - 1.6); f.rect(cx - dw / 2, yy - hh, dw, hh, f'pic-disc {_tone(t)}', min(4, hh / 2)); yy -= dh * part
            put(f, cx, yy - 23, num(p['value'], fmt), 'h', cw); yl = put(f, cx, base + 10, p['label'], 'k', cw - 4); low = max(low, put(f, cx, yl + 2, p.get('body'), 'b', cw - 6) if p.get('body') and not nar else yl)
        if unit_label:
            f.rect(8, low + 12, 24, dh - 1.6, 'pic-disc a', 4); low = put(f, 40, low + 9, f'= {unit_label}', 'k', W - 60, 'start')
        return low + 8
    return _two(draw, title)


def stack(title, columns, fmt='{:,}'):
    """Parts of a total, to scale. columns: dict(head, parts=[(label, value, tone)], body). Parts are listed from the bottom up."""
    cs = _limit([dict(c) for c in columns], 1, 3, 'columns'); vm = max(sum(p[1] for p in c['parts']) for c in cs)
    if any(p[1] < 0 for c in cs for p in c['parts']): raise ValueError('stack: a part cannot be negative')
    def draw(f, W, nar):
        n = len(cs); cw = (W - 16) / n; H = 190 if nar else 220; bw = {1: 96, 2: 62, 3: 34}[n] if nar else {1: 150, 2: 120, 3: 84}[n]; tw = cw - bw - (16 if nar else 30); low = 0
        def place(c):
            """label tops, nudged upwards so that they never touch"""
            y, prev, out = H, H + 40, []
            for p in c['parts']:
                h = p[1] / vm * H; th = tall(num(p[1], fmt), 'h', tw) + tall(p[0], 'k', tw); prev = min(y - h / 2 - th / 2, prev - th - 6); out.append(prev); y -= h
            return out
        off = 8 + max(0, -min(min(place(c)) for c in cs))
        for i, c in enumerate(cs):
            x = 8 + cw * i + (0 if nar else 8); y = off + H
            for (lab, v, tone), ty in zip([(tuple(p) + ('',))[:3] for p in c['parts']], place(c)):
                h = v / vm * H; ty += off
                if h > 0: f.rect(x, y - h + 1, bw, max(1.5, h - 2), f'pic-part {_tone(tone)}', 5)
                else: f.line(x, y, x + bw, y, 'fig-ax')
                put(f, x + bw + 10, put(f, x + bw + 10, ty, num(v, fmt), 'h', tw, 'start', tone), lab, 'k', tw, 'start'); y -= h
            low = max(low, _block(f, x, off + H + 12, {'head': c.get('head'), 'body': c.get('body')}, cw - 16, 'start'))
        return low + 8
    return _two(draw, title)


def story(title, events):
    """Events in time order. events: (when, icon, head, body, tone)."""
    ev = _limit([_item(e, ('when', 'icon', 'head', 'body', 'tone')) for e in events], 2, 6, 'events')
    def draw(f, W, nar):
        n = len(ev)
        if nar:
            y = 8; ys = []; tw = 244; body = []
            for e in ev:
                th = 18 + _tall(e, tw); h = max(58, th); ys.append(y + 27); body.append((e, y)); y += h + 16
            f.line(36, ys[0], 36, ys[-1], 'pic-track')
            for e, yy in body: disc(f, e['icon'], 36, yy + 27, 26, e.get('tone', '')); _block(f, 78, put(f, 78, yy + 2, e['when'], 'k', tw, 'start', e.get('tone') or 'a') + 1, e, tw, 'start')
            return y - 6
        cw = 704 / n; r = 32; wy = max(tall(e['when'], 'k', cw - 12) for e in ev); cy = 8 + wy + 8 + r; low = 0
        f.line(8, cy, 700, cy, 'pic-track'); f.head(712, cy, 0, 'fig-inkhead', 10)
        for i, e in enumerate(ev):
            cx = 8 + cw * (i + .5); put(f, cx, 8, e['when'], 'k', cw - 12, 'middle', e.get('tone') or 'a'); disc(f, e['icon'], cx, cy, r, e.get('tone', '')); low = max(low, _block(f, cx, cy + r + 12, e, cw - 18))
        return low + 8
    return _two(draw, title)


def response(title, rows, push='Push', answer='Answer', fmt='{:+g}%'):
    """How strongly one thing answers another. rows: dict(icon, head, body, push, answer, tone). Arrow lengths are to scale across the picture."""
    rs = _limit([_item(r, ('icon', 'head', 'push', 'answer', 'body', 'tone')) for r in rows], 1, 4, 'rows'); vm = max(max(abs(r['push']), abs(r['answer'])) for r in rs) or 1
    def draw(f, W, nar):
        y = 8; ln = lambda v, span: 26 + abs(v) / vm * (span - 26)
        if not nar:
            put(f, 262, y, push, 'k', 170, 'start'); put(f, 446, y, answer, 'k', 250, 'start'); y += 24
        for i, r in enumerate(rs):
            if i: f.line(8, y - 8, W - 8, y - 8, 'fig-grid')
            t = r.get('tone') or 'a'
            if nar:
                th = _tall(r, 250); h = max(48, th); icon(f, r['icon'], 32, y + h / 2, 46, t); _block(f, 66, y + (h - th) / 2, r, 250, 'start'); y += h + 8
                for lab, v, tt in ((push, r['push'], ''), (answer, r['answer'], t)):
                    put(f, 8, y, f'{lab} {num(v, fmt)}', 'k', 320, 'start'); L = ln(v, 316); _block_arrow(f, 8, y + 30, L, 24, tt); y += 48
                y += 14; continue
            th = _tall(r, 168); h = max(74, th + 8); icon(f, r['icon'], 40, y + h / 2, 58, t); _block(f, 78, y + (h - th) / 2, r, 168, 'start')
            for x, span, v, tt in ((262, 160, r['push'], ''), (446, 262, r['answer'], t)):
                sp = (ln(v, 262)) if x == 446 else min(160, ln(v, 262)); put(f, x, y + h / 2 - 32, num(v, fmt), 'h', 160, 'start', tt); _block_arrow(f, x, y + h / 2 + 8, sp, 34, tt)
            y += h + 16
        return y - 6
    return _two(draw, title)


BUILDERS = dict(balance=balance, versus=versus, change=change, flow=flow, sorter=sorter, spectrum=spectrum, hub=hub, crowd=crowd, piles=piles, stack=stack, story=story, response=response)

if __name__ == '__main__':
    if '--icons' in sys.argv: print('\n'.join(sorted(ICONS)))
    else: print(__doc__)

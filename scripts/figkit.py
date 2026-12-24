"""figkit: theme-aware SVG figures for revision-app notes (engine >= 3.0.0).

Every figure is plain SVG that uses the engine's .fig-* CSS classes, so it
follows the app's light/dark theme and the course accent automatically.
Geometry is computed (intersections, shifts, areas), never eyeballed.

    from figkit import Fig, Chart, figure
    f = Fig(560, 300, "Supply and demand cross at the equilibrium")
    c = Chart(f, x=60, y=24, w=440, h=230, xmax=12, ymax=3, xlabel="Quantity", ylabel="Price ($)")
    c.axes(xticks=range(0,13,2), yticks=[0,1,2,3], ytick_fmt="${:.0f}")
    c.line([(0,3),(12,0)], "d", label="D")
    html = figure(f, "Figure 4.1", "Caption that says what to notice.")

All text is escaped for you: pass plain strings. Text width is estimated (Archivo ~0.56em per char); keep labels short.
"""
import math, html as _h

def esc(s): return _h.escape(str(s), quote=True)
def num(v, fmt="{:,}"):
    """format a number with a true minus sign"""
    return fmt.format(v).replace("-", "\u2212")

# ------------------------------------------------------------------ canvas
class Fig:
    def __init__(self, w, h, label):
        self.w, self.h, self.label, self.el = w, h, label, []
    def add(self, s): self.el.append(s); return self
    # text: cls = space separated modifiers from: s xs b l m i c-d c-s c-new c-warn c-old c-brass c-3 c-inv
    def text(self, x, y, s, cls="", anchor="start", rotate=None, baseline=None):
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        r = f' transform="rotate({rotate} {x:.1f} {y:.1f})"' if rotate else ""
        b = f' dominant-baseline="{baseline}"' if baseline else ""
        return self.add(f'<text class="fig-t {cls}" x="{x:.1f}" y="{y:.1f}"{a}{r}{b}>{esc(s)}</text>')
    def lines(self, x, y, rows, cls="", anchor="start", lh=None):
        """multi-line text; rows = list of plain strings (escaped here)"""
        fs = 10.5 if " s" in f" {cls}" else 9.5 if " xs" in f" {cls}" else 13.5 if " l" in f" {cls}" else 12
        lh = lh or fs * 1.32
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        t = "".join(f'<tspan x="{x:.1f}" dy="{0 if i == 0 else lh:.1f}">{esc(r)}</tspan>' for i, r in enumerate(rows))
        return self.add(f'<text class="fig-t {cls}" x="{x:.1f}" y="{y:.1f}"{a}>{t}</text>')
    def wrap(self, x, y, s, width, cls="", anchor="start", lh=None):
        fs = 10.5 if " s" in f" {cls}" else 9.5 if " xs" in f" {cls}" else 13.5 if " l" in f" {cls}" else 12
        return self.lines(x, y, wrap_text(s, width, fs), cls, anchor, lh)
    def line(self, x1, y1, x2, y2, cls="fig-ink"):
        return self.add(f'<line class="{cls}" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>')
    def path(self, d, cls="fig-ink"): return self.add(f'<path class="{cls}" d="{d}"/>')
    def poly(self, pts, cls="fig-fill a"):
        return self.add(f'<polygon class="{cls}" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/>')
    def rect(self, x, y, w, h, cls="fig-box", r=8):
        return self.add(f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}"/>')
    def circle(self, x, y, r=4.5, cls="fig-pt"):
        return self.add(f'<circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="{r}"/>')
    def head(self, x, y, ang, cls="fig-arrowhead", size=8):
        a1, a2 = ang + math.radians(152), ang - math.radians(152)
        p = [(x, y), (x + size * math.cos(a1), y + size * math.sin(a1)), (x + size * math.cos(a2), y + size * math.sin(a2))]
        return self.poly(p, cls)
    def arrow(self, x1, y1, x2, y2, cls="fig-arrow", headcls="fig-arrowhead", size=8, curve=0):
        """straight (curve=0) or bowed arrow; curve = perpendicular bow in px"""
        if curve:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy) or 1
            cx, cy = mx - dy / L * curve, my + dx / L * curve
            self.path(f"M{x1:.1f} {y1:.1f} Q{cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}", cls)
            ang = math.atan2(y2 - cy, x2 - cx)
        else:
            self.line(x1, y1, x2, y2, cls); ang = math.atan2(y2 - y1, x2 - x1)
        return self.head(x2, y2, ang, headcls, size)
    def box(self, x, y, w, h, title=None, body=None, cls="fig-box", tcls="b", bcls="s", r=10, align="center", pad=12):
        """rounded box with a bold title and wrapped body text"""
        self.rect(x, y, w, h, cls, r)
        ax = x + w / 2 if align == "center" else x + pad
        anc = "middle" if align == "center" else "start"
        rows_t = wrap_text(title, w - 2 * pad, 12.5) if title else []
        rows_b = wrap_text(body, w - 2 * pad, 10.5) if body else []
        total = len(rows_t) * 15.5 + (6 if rows_t and rows_b else 0) + len(rows_b) * 13.8
        ty = y + (h - total) / 2 + 11
        if rows_t: self.lines(ax, ty, rows_t, tcls, anc, 15.5); ty += len(rows_t) * 15.5 + 6
        if rows_b: self.lines(ax, ty + 1, rows_b, bcls, anc, 13.8)
        return self
    def cell(self, x, y, w, h, text, cls="fig-box", tcls="s", r=8, pad=12, anchor="start"):
        """a table cell: rounded rect with wrapped text centred vertically"""
        self.rect(x, y, w, h, cls, r)
        fs = 10.5 if " s" in f" {tcls}" else 9.5 if " xs" in f" {tcls}" else 13.5 if " l" in f" {tcls}" else 12
        rows = wrap_text(text, w - 2 * pad, fs); lh = fs * 1.32
        ty = y + h / 2 - (len(rows) - 1) * lh / 2 + fs * 0.36
        tx = x + pad if anchor == "start" else x + w / 2
        return self.lines(tx, ty, rows, tcls, anchor, lh)
    def route(self, pts, cls="fig-ink", headcls="fig-inkhead", r=10, size=7):
        """orthogonal path through pts with rounded corners and an arrowhead at the end"""
        d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
        for i in range(1, len(pts) - 1):
            (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[i + 1]
            l1 = math.hypot(bx - ax, by - ay) or 1; l2 = math.hypot(cx - bx, cy - by) or 1
            rr = min(r, l1 / 2, l2 / 2)
            p1 = (bx - (bx - ax) / l1 * rr, by - (by - ay) / l1 * rr); p2 = (bx + (cx - bx) / l2 * rr, by + (cy - by) / l2 * rr)
            d += f" L{p1[0]:.1f} {p1[1]:.1f} Q{bx:.1f} {by:.1f} {p2[0]:.1f} {p2[1]:.1f}"
        (ax, ay), (bx, by) = pts[-2], pts[-1]
        d += f" L{bx:.1f} {by:.1f}"
        self.path(d, cls)
        return self.head(bx, by, math.atan2(by - ay, bx - ax), headcls, size)
    def svg(self, cls=""):
        c = f' class="{cls}"' if cls else ""
        return (f'<svg{c} viewBox="0 0 {self.w} {self.h}" xmlns="http://www.w3.org/2000/svg" role="img" '
                f'aria-label="{esc(self.label)}">' + "".join(self.el) + "</svg>")

def wrap_text(s, width, fs=12):
    if not s: return []
    cw = fs * 0.56; maxc = max(4, int(width / cw)); out = []
    for para in str(s).split("\n"):
        cur = ""
        for w in para.split(" "):
            if len(cur) + len(w) + (1 if cur else 0) > maxc and cur: out.append(cur); cur = w
            else: cur = (cur + " " + w) if cur else w
        out.append(cur)
    return out

def figure(f, num, caption, narrow=None):
    """narrow: an optional second Fig drawn for phones (about 360 units wide, taller, same content).
    The engine (>= 3.2) shows the narrow one under 700 px and the wide one above; with no narrow
    figure the wide one scrolls sideways on phones."""
    if narrow is None:
        return (f'<figure class="fig"><div class="fig-scroll">{f.svg()}</div><figcaption><span class="fn">{esc(num)}</span>{caption}</figcaption></figure>')
    return (f'<figure class="fig has-n"><div class="fig-scroll">{f.svg("fig-w")}{narrow.svg("fig-n")}</div>'
            f'<figcaption><span class="fn">{esc(num)}</span>{caption}</figcaption></figure>')

# ------------------------------------------------------------------ chart
class Chart:
    """a data-coordinate plot area inside a Fig"""
    def __init__(self, f, x, y, w, h, xmax, ymax, xmin=0, ymin=0, xlabel="Q", ylabel="P"):
        self.f, self.x, self.y, self.w, self.h = f, x, y, w, h
        self.xmin, self.xmax, self.ymin, self.ymax = xmin, xmax, ymin, ymax
        self.xlabel, self.ylabel = xlabel, ylabel
    def X(self, v): return self.x + (v - self.xmin) / (self.xmax - self.xmin) * self.w
    def Y(self, v): return self.y + self.h - (v - self.ymin) / (self.ymax - self.ymin) * self.h
    def P(self, p): return (self.X(p[0]), self.Y(p[1]))
    def axes(self, xticks=(), yticks=(), xtick_fmt="{:g}", ytick_fmt="{:g}", grid=False, arrows=True):
        f = self.f; x0, y0 = self.x, self.y + self.h
        if grid:
            for t in yticks:
                if t != self.ymin: f.line(x0, self.Y(t), x0 + self.w, self.Y(t), "fig-grid")
        f.line(x0, y0, x0 + self.w + 8, y0, "fig-ax"); f.line(x0, y0, x0, self.y - 8, "fig-ax")
        if arrows:
            f.head(x0 + self.w + 12, y0, 0, "fig-inkhead", 7); f.head(x0, self.y - 12, -math.pi / 2, "fig-inkhead", 7)
        for t in xticks:
            f.line(self.X(t), y0, self.X(t), y0 + 4, "fig-ax"); f.text(self.X(t), y0 + 16, num(t, xtick_fmt), "m c-3", "middle")
        for t in yticks:
            f.line(x0 - 4, self.Y(t), x0, self.Y(t), "fig-ax"); f.text(x0 - 8, self.Y(t) + 3.5, num(t, ytick_fmt), "m c-3", "end")
        f.text(x0 + self.w + 12, y0 + 30 if (xticks or not arrows) else y0 + 18, self.xlabel, "s b", "end")
        f.text(x0 - 4, self.y - 18, self.ylabel, "s b", "start")
        return self
    def line(self, pts, kind="d", label=None, label_at="end", dx=6, dy=0, lcls=None):
        """kind: d (demand colour) · s (supply) · new · old (dashed) · ink"""
        cls = {"d": "fig-d", "s": "fig-s", "new": "fig-new", "old": "fig-old", "ink": "fig-ink"}[kind]
        d = "M" + " L".join(f"{self.X(a):.1f} {self.Y(b):.1f}" for a, b in pts)
        self.f.path(d, cls)
        if label:
            px, py = self.P(pts[-1] if label_at == "end" else pts[0])
            c = lcls or {"d": "b c-d", "s": "b c-s", "new": "b c-new", "old": "b c-old", "ink": "b"}[kind]
            self.f.text(px + dx, py + dy + 4, label, c)
        return self
    def curve(self, fn, x1, x2, kind="d", n=60, label=None, dx=6, dy=0):
        pts = [(x1 + (x2 - x1) * i / n, fn(x1 + (x2 - x1) * i / n)) for i in range(n + 1)]
        return self.line(pts, kind, label, "end", dx, dy)
    def point(self, p, label=None, dx=8, dy=-8, open_=False, cls="b", anchor="start"):
        x, y = self.P(p); self.f.circle(x, y, 4.5, "fig-pt o" if open_ else "fig-pt")
        if label: self.f.text(x + dx, y + dy, label, cls, anchor)
        return self
    def guides(self, p, xlabel=None, ylabel=None, xcls="m b", ycls="m b"):
        x, y = self.P(p)
        self.f.path(f"M{self.x:.1f} {y:.1f} H{x:.1f} V{self.y + self.h:.1f}", "fig-guide")
        if ylabel is not None: self.f.text(self.x - 8, y + 3.5, ylabel, ycls, "end")
        if xlabel is not None: self.f.text(x, self.y + self.h + 16, xlabel, xcls, "middle")
        return self
    def hgap(self, yv, xa, xb, cls="fig-fill r", label=None, lcls="xs b c-warn", above=True):
        """highlight a horizontal gap (e.g. surplus/shortage) at price yv between quantities xa..xb"""
        y = self.Y(yv); x1, x2 = self.X(xa), self.X(xb)
        self.f.rect(min(x1, x2), y - 5, abs(x2 - x1), 10, cls, 3)
        if label: self.f.text((x1 + x2) / 2, y - 10 if above else y + 20, label, lcls, "middle")
        return self
    def shift(self, p_from, p_to, curve=0):
        a, b = self.P(p_from), self.P(p_to)
        return self.f.arrow(a[0], a[1], b[0], b[1], curve=curve)
    def area(self, pts, cls="fig-fill a"):
        return self.f.poly([self.P(p) for p in pts], cls)

def intersect(l1, l2):
    """intersection of two straight lines given as ((x1,y1),(x2,y2))"""
    (x1, y1), (x2, y2) = l1; (x3, y3), (x4, y4) = l2
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / d
    py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / d
    return (px, py)

def offset(line, dx=0, dy=0):
    return tuple((x + dx, y + dy) for x, y in line)

# ------------------------------------------------------------------ bars
def hbars(f, x, y, w, rows, vmax, bar_h=22, gap=12, label_w=150, fmt="{:,}", cls="fig-bar"):
    """rows: list of (label, value, cls_suffix or None, note or None)"""
    for i, (lab, v, c, note) in enumerate(rows):
        yy = y + i * (bar_h + gap)
        f.text(x + label_w - 10, yy + bar_h / 2 + 4, lab, "s b", "end")
        bw = max(1.5, (w - label_w) * abs(v) / vmax)
        f.rect(x + label_w, yy, bw, bar_h, f"{cls} {c or ''}".strip(), 4)
        f.text(x + label_w + bw + 8, yy + bar_h / 2 + 4, num(v, fmt), "m b")
        if note: f.text(x + label_w + bw + 8 + 7 * len(fmt.format(v)) + 10, yy + bar_h / 2 + 4, note, "xs")
    return f

# ------------------------------------------------------------------ notes
def inject_figures(html, figs, chapter_num, narrow=None):
    """replace <!--fig:id--> placeholders with numbered figures.
    figs: {id: (fn, caption)} registry; narrow: optional {id: fn} of phone layouts; numbering is per chapter in reading order.
    Returns (html, ids_used). Raises KeyError for an unknown id."""
    import re
    used = []
    def rep(m):
        fid = m.group(1); fn, cap = figs[fid]; used.append(fid)
        nf = (narrow or {}).get(fid)
        return figure(fn(), f"Figure {chapter_num}.{len(used)}", cap, nf() if nf else None)
    return re.sub(r'<!--fig:([\w-]+)-->', rep, html), used


# ------------------------------------------------------------------ responsive pair builders
def fig_pair(fid, caption, figs=None, figs_n=None):
    """Decorator for functions returning (wide_fig, narrow_fig).
    Registers wide builder in FIGS and narrow builder in FIGS_N (in the function's module globals by default)."""
    def deco(fn):
        g = fn.__globals__
        wmap = g.setdefault('FIGS', {}) if figs is None else figs
        nmap = g.setdefault('FIGS_N', {}) if figs_n is None else figs_n
        wmap[fid] = (lambda f=fn: f()[0], caption)
        nmap[fid] = (lambda f=fn: f()[1])
        return fn
    return deco


def _cls_at(classes, i, default='fig-box'):
    if not classes:
        return default
    return classes[i % len(classes)]


def chain(title, items, classes=None, header=None, footer=None, numbered=False):
    """Responsive causal/step chain returning (wide_fig, narrow_fig).
    items: list of (heading, body) tuples (or plain heading strings)."""
    norm = [(it[0], it[1]) if isinstance(it, (tuple, list)) else (str(it), '') for it in items]
    n = len(norm)
    w = Fig(720, 10, title)
    y0 = 14
    if header:
        hrows = wrap_text(header, 692, 10.5)
        w.lines(14, 24, hrows, 's b')
        y0 = 24 + len(hrows) * 14 + 10

    cols = n if n <= 5 else min(4, math.ceil(n / 2))
    gap = 26 if cols <= 3 else 18
    bw = (720 - 28 - gap * (cols - 1)) / cols
    row_cnt = math.ceil(n / cols)
    row_heights = []
    for r in range(row_cnt):
        mh = 78
        for c in range(cols):
            idx = r * cols + c
            if idx >= n:
                break
            hd, bd = norm[idx]
            prefix = f'{idx + 1}. ' if numbered else ''
            th = len(wrap_text(prefix + hd, bw - 20, 12.5)) * 15.5
            bh = len(wrap_text(bd, bw - 20, 10.5)) * 13.8
            mh = max(mh, 22 + th + (6 if bd else 0) + bh)
        row_heights.append(mh)

    row_gap = 28
    ry = y0
    for r in range(row_cnt):
        bh = row_heights[r]
        in_row = min(cols, n - r * cols)
        x_off = 14 + ((cols - in_row) * (bw + gap) / 2 if r > 0 and in_row < cols else 0)
        for c in range(in_row):
            idx = r * cols + c
            hd, bd = norm[idx]
            x = x_off + c * (bw + gap)
            cls = _cls_at(classes, idx)
            if numbered:
                w.rect(x, ry, bw, bh, cls, 10)
                w.text(x + 10, ry + 22, str(idx + 1), 'm b c-3')
                w.wrap(x + 26, ry + 22, hd, bw - 36, 'b')
                if bd:
                    trows = len(wrap_text(hd, bw - 36, 12.5))
                    w.wrap(x + 10, ry + 22 + trows * 15.5 + 4, bd, bw - 20, 's')
            else:
                w.box(x, ry, bw, bh, hd, bd or None, cls)
            if c < in_row - 1:
                w.arrow(x + bw + 2, ry + bh / 2, x + bw + gap - 2, ry + bh / 2, 'fig-ink', 'fig-inkhead', 7)
        if r < row_cnt - 1:
            end_x = x_off + (in_row - 0.5) * bw + (in_row - 1) * gap
            next_in = min(cols, n - (r + 1) * cols)
            nx_off = 14 + ((cols - next_in) * (bw + gap) / 2 if next_in < cols else 0)
            start_x = nx_off + bw / 2
            mid_y = ry + bh + row_gap / 2
            w.route([(end_x, ry + bh + 2), (end_x, mid_y), (start_x, mid_y), (start_x, ry + bh + row_gap - 2)])
        ry += bh + row_gap

    wy = ry - row_gap + 14
    if footer:
        frows = wrap_text(footer, 692, 10.5)
        w.lines(14, wy + 8, frows, 's c-3')
        wy += 8 + len(frows) * 14 + 6
    w.h = math.ceil(wy)

    # Narrow (340px vertical stack; minimum font class 's' = 10.5px -> >=10px at 375px)
    nf = Fig(340, 10, title)
    y = 14
    if header:
        hw = 260 if sum(ch.isupper() for ch in header) > len(header) * 0.4 else 304
        hrows = wrap_text(header, hw, 10.5)
        nf.lines(12, 22, hrows, 's b')
        y = 22 + len(hrows) * 14 + 8
    ncw = 316
    ngap = 22
    for idx, (hd, bd) in enumerate(norm):
        cls = _cls_at(classes, idx)
        title_txt = f'{idx + 1}. {hd}' if numbered else hd
        th = len(wrap_text(title_txt, ncw - 24, 12.5)) * 16
        bh = len(wrap_text(bd, ncw - 24, 10.5)) * 14
        box_h = max(48, 22 + th + (6 if bd else 0) + bh)
        nf.box(12, y, ncw, box_h, title_txt, bd or None, cls, r=10)
        y += box_h
        if idx < n - 1:
            nf.arrow(170, y + 3, 170, y + ngap - 3, 'fig-ink', 'fig-inkhead', 7)
            y += ngap
    y += 14
    if footer:
        frows = wrap_text(footer, 304, 10.5)
        nf.lines(12, y + 6, frows, 's c-3')
        y += 6 + len(frows) * 14 + 6
    nf.h = math.ceil(y)
    return w, nf


def compare(title, panels, classes=None, footer=None):
    """Responsive side-by-side comparison panels returning (wide_fig, narrow_fig).
    panels: list of dicts {'title', 'items'/'body', 'cls', 'foot'} or (title, items_or_body[, cls[, foot]])."""
    norm = []
    for i, p in enumerate(panels):
        if isinstance(p, dict):
            d = dict(p)
        else:
            d = {'title': p[0], 'items': p[1] if len(p) > 1 else [], 'cls': p[2] if len(p) > 2 else None, 'foot': p[3] if len(p) > 3 else None}
        d.setdefault('cls', _cls_at(classes, i))
        norm.append(d)

    def _panel_rows(p, inner_w):
        raw = p.get('items') if p.get('items') is not None else ([p['body']] if p.get('body') else [])
        parsed = []
        for item in raw:
            if isinstance(item, (tuple, list)) and len(item) == 2:
                tag, txt = str(item[0]), str(item[1])
                parsed.append((tag, wrap_text(txt, inner_w - 32, 11.8)))
            else:
                parsed.append((None, wrap_text(str(item), inner_w, 11.8)))
        return parsed

    # Wide (up to 3 columns per row)
    n = len(norm)
    cols = n if n <= 3 else 2
    gap = 16
    pw = (720 - 28 - gap * (cols - 1)) / cols
    w = Fig(720, 10, title)
    y = 14
    for r0 in range(0, n, cols):
        row_panels = norm[r0:r0 + cols]
        heights = []
        parsed_list = []
        for p in row_panels:
            trows = wrap_text(p.get('title', ''), pw - 28, 12)
            prows = _panel_rows(p, pw - 28)
            frows = wrap_text(p.get('foot', ''), pw - 28, 10.5) if p.get('foot') else []
            body_h = sum(len(lines) * 16 + 8 for _, lines in prows)
            h = 18 + len(trows) * 15 + (8 if prows else 0) + body_h + (len(frows) * 14 + 8 if frows else 10)
            heights.append(max(92, h))
            parsed_list.append((trows, prows, frows))
        rh = max(heights)
        for j, p in enumerate(row_panels):
            x = 14 + j * (pw + gap)
            trows, prows, frows = parsed_list[j]
            w.rect(x, y, pw, rh, p['cls'], 12)
            yy = y + 24
            if trows:
                w.lines(x + 14, yy, trows, 's b')
                yy += len(trows) * 15 + 8
            for tag, lines in prows:
                if tag is not None:
                    w.text(x + 14, yy, tag, 'm b c-3')
                    w.lines(x + 42, yy, lines, 'b', lh=16)
                else:
                    w.lines(x + 14, yy, lines, 's', lh=15.5)
                yy += len(lines) * 16 + 8
            if frows:
                w.lines(x + 14, y + rh - 14 - (len(frows) - 1) * 14, frows, 's c-3')
        y += rh + 14
    if footer:
        frows = wrap_text(footer, 692, 10.5)
        w.lines(14, y + 4, frows, 's c-3')
        y += len(frows) * 14 + 10
    w.h = math.ceil(y)

    # Narrow (single column 316px cards)
    nf = Fig(340, 10, title)
    y = 12
    ncw = 316
    for p in norm:
        trows = wrap_text(p.get('title', ''), ncw - 28, 12)
        prows = _panel_rows(p, ncw - 28)
        frows = wrap_text(p.get('foot', ''), ncw - 28, 10.5) if p.get('foot') else []
        body_h = sum(len(lines) * 16 + 8 for _, lines in prows)
        rh = max(76, 18 + len(trows) * 15 + (8 if prows else 0) + body_h + (len(frows) * 14 + 10 if frows else 10))
        nf.rect(12, y, ncw, rh, p['cls'], 12)
        yy = y + 24
        if trows:
            nf.lines(26, yy, trows, 's b')
            yy += len(trows) * 15 + 8
        for tag, lines in prows:
            if tag is not None:
                nf.text(26, yy, tag, 'm b c-3')
                nf.lines(56, yy, lines, 'b', lh=16)
            else:
                nf.lines(26, yy, lines, 's', lh=15.5)
            yy += len(lines) * 16 + 8
        if frows:
            nf.lines(26, y + rh - 14 - (len(frows) - 1) * 14, frows, 's c-3')
        y += rh + 12
    if footer:
        frows = wrap_text(footer, ncw, 10.5)
        nf.lines(12, y + 6, frows, 's c-3')
        y += len(frows) * 14 + 10
    nf.h = math.ceil(y)
    return w, nf


def bars(title, rows, vmax=None, fmt='{:,}', header=None, footer=None, cls='fig-bar'):
    """Responsive horizontal bar comparison returning (wide_fig, narrow_fig).
    rows: list of (label, value, cls_suffix_or_None, note_or_None)."""
    if vmax is None:
        vmax = max((abs(v) for _, v, _, _ in rows), default=1) or 1
    bar_h, gap = 26, 14

    # Wide
    w = Fig(720, 10, title)
    y = 14
    if header:
        w.text(14, 24, header, 's b')
        y = 38
    label_w = min(220, max(120, max((len(str(r[0])) for r in rows), default=10) * 7 + 16))
    max_val_len = max((len(num(r[1], fmt)) for r in rows), default=4)
    has_notes = any(r[3] for r in rows)
    bar_span = 720 - 28 - label_w - max_val_len * 8 - (180 if has_notes else 28)
    bar_span = max(160, bar_span)
    for i, (lab, v, c, note) in enumerate(rows):
        yy = y + i * (bar_h + gap)
        w.text(14 + label_w - 10, yy + bar_h / 2 + 4, lab, 's b', 'end')
        bw = max(2.0, bar_span * abs(v) / vmax)
        w.rect(14 + label_w, yy, bw, bar_h, f'{cls} {c or ""}'.strip(), 4)
        vx = 14 + label_w + bw + 8
        vtxt = num(v, fmt)
        w.text(vx, yy + bar_h / 2 + 4, vtxt, 'm b')
        if note:
            nx = vx + len(vtxt) * 7.6 + 10
            avail = 706 - nx
            if avail >= 60:
                w.text(nx, yy + bar_h / 2 + 4, note, 's c-3')
            else:
                w.text(14 + label_w, yy + bar_h + 13, note, 's c-3')
    wy = y + len(rows) * (bar_h + gap) + 6
    if footer:
        frows = wrap_text(footer, 692, 10.5)
        w.lines(14, wy + 8, frows, 's c-3')
        wy += len(frows) * 14 + 12
    w.h = math.ceil(wy)

    # Narrow (label on top, bar + value + wrapped note below)
    nf = Fig(340, 10, title)
    y = 14
    if header:
        hw = 260 if sum(ch.isupper() for ch in header) > len(header) * 0.4 else 304
        hrows = wrap_text(header, hw, 10.5)
        nf.lines(12, 22, hrows, 's b')
        y = 22 + len(hrows) * 14 + 8
    max_vtxt = max((len(num(r[1], fmt)) for r in rows), default=4)
    n_span = max(120, 316 - max_vtxt * 8 - 18)
    for lab, v, c, note in rows:
        nf.text(12, y + 12, lab, 'b')
        by = y + 18
        bw = max(2.0, n_span * abs(v) / vmax)
        nf.rect(12, by, bw, 22, f'{cls} {c or ""}'.strip(), 4)
        nf.text(12 + bw + 8, by + 15, num(v, fmt), 'm b')
        y = by + 28
        if note:
            nrows = wrap_text(note, 316, 10.5)
            nf.lines(12, y + 6, nrows, 's c-3')
            y += len(nrows) * 14 + 4
        y += 8
    if footer:
        frows = wrap_text(footer, 316, 10.5)
        nf.lines(12, y + 6, frows, 's c-3')
        y += len(frows) * 14 + 10
    nf.h = math.ceil(y + 4)
    return w, nf


def timeline(title, events, header=None, note=None):
    """Responsive milestone timeline returning (wide_fig, narrow_fig).
    events: list of (date_label, heading, detail[, highlight_bool])."""
    norm = [
        (e[0], e[1], e[2], bool(e[3]) if len(e) > 3 else False)
        for e in events
    ]
    n = len(norm)

    # Wide horizontal timeline
    w = Fig(720, 10, title)
    hy = 22 if header else 10
    if header:
        w.text(24, hy, header, 's b')
    axis_y = hy + 48
    x_start, x_end = 60, 654
    step = (x_end - x_start) / max(1, n - 1) if n > 1 else 0
    col_w = min(112, max(72, (x_end - x_start) / max(1, n) + 10))
    w.line(30, axis_y, 690, axis_y, 'fig-ax')
    max_det_rows = 1
    for i, (dt, hd, det, hi) in enumerate(norm):
        x = (x_start + x_end) / 2 if n == 1 else x_start + i * step
        w.circle(x, axis_y, 7 if hi else 5, 'fig-pt')
        w.text(x, axis_y - 16, dt, 'm b' + (' c-warn' if hi else ''), 'middle')
        hrows = wrap_text(hd, col_w, 12)
        drows = wrap_text(det, col_w, 10.5)
        w.lines(x, axis_y + 26, hrows, 'b', 'middle', 15)
        if drows:
            w.lines(x, axis_y + 26 + len(hrows) * 15 + 4, drows, 's', 'middle', 14)
        max_det_rows = max(max_det_rows, len(hrows) * 15 + len(drows) * 14 + 8)
    wy = axis_y + 28 + max_det_rows + 8
    if note:
        nrows = wrap_text(note, 640, 10.5)
        bh = len(nrows) * 14 + 12
        w.rect(24, wy, 672, bh, 'fig-box r', 10)
        w.lines(360, wy + 16, nrows, 's b c-warn', 'middle', 14)
        wy += bh + 12
    w.h = math.ceil(wy)

    # Narrow vertical spine timeline
    nf = Fig(340, 10, title)
    y = 14
    if header:
        hw = 260 if sum(ch.isupper() for ch in header) > len(header) * 0.4 else 304
        hrows = wrap_text(header, hw, 10.5)
        nf.lines(12, 22, hrows, 's b')
        y = 22 + len(hrows) * 14 + 8
    spine_x = 24
    spine_top = y + 12
    node_ys = []
    cy = y
    for dt, hd, det, hi in norm:
        node_ys.append((cy + 14, dt, hd, det, hi))
        hrows = wrap_text(hd, 276, 12)
        drows = wrap_text(det, 276, 10.5)
        cy += 20 + len(hrows) * 15.5 + len(drows) * 14 + 14
    if len(node_ys) > 1:
        nf.line(spine_x, spine_top, spine_x, node_ys[-1][0], 'fig-ax')
    for ny, dt, hd, det, hi in node_ys:
        nf.circle(spine_x, ny, 7 if hi else 5, 'fig-pt')
        nf.text(44, ny + 4, dt, 'm b' + (' c-warn' if hi else ''))
        hrows = wrap_text(hd, 276, 12)
        drows = wrap_text(det, 276, 10.5)
        nf.lines(44, ny + 22, hrows, 'b', lh=15.5)
        if drows:
            nf.lines(44, ny + 22 + len(hrows) * 15.5 + 3, drows, 's', lh=14)
    if note:
        nrows = wrap_text(note, 292, 10.5)
        bh = len(nrows) * 14 + 14
        nf.rect(12, cy + 4, 316, bh, 'fig-box r', 10)
        nf.lines(24, cy + 20, nrows, 's b c-warn', lh=14)
        cy += bh + 14
    nf.h = math.ceil(cy + 4)
    return w, nf


def sd_figure(
    title,
    curves,
    points=(),
    guides=(),
    shifts=(),
    hgaps=(),
    boxes=(),
    xlabel='Quantity',
    ylabel='Price',
    xlim=(0, 20),
    ylim=(0, 3.4),
    xticks=(),
    yticks=(),
    xtick_fmt='{:g}',
    ytick_fmt='{:g}',
    grid=True,
):
    """Responsive supply & demand / curve diagram returning (wide_fig, narrow_fig).
    curves: list of dicts {'pts': [...], 'kind': 'd'|'s'|'new'|'old'|'ink', 'label': ..., ...}.
    boxes: list of (heading, body, cls) or dicts placed right of chart (wide) and stacked below (narrow)."""
    xmin, xmax = xlim
    ymin, ymax = ylim

    def _draw_on(fig_obj, c, is_narrow):
        c.axes(xticks=xticks, yticks=yticks, xtick_fmt=xtick_fmt, ytick_fmt=ytick_fmt, grid=grid)
        for h in hgaps:
            if isinstance(h, dict):
                place = h.get('place', 'above')
                lab = None if is_narrow else (h.get('label') if place != 'right' else None)
                c.hgap(h['y'], h['xa'], h['xb'], h.get('cls', 'fig-fill r'), lab, h.get('lcls', 's b c-warn'), h.get('above', True))
                if not is_narrow and place == 'right' and h.get('label'):
                    fig_obj.text(c.X(max(h['xa'], h['xb'])) + 10, c.Y(h['y']) - 6, h['label'], h.get('lcls', 's b c-warn'))
            else:
                yv, xa, xb, hcls, lab = (h + (None,))[:5]
                c.hgap(yv, xa, xb, hcls, None if is_narrow else lab, 's b c-warn')
        for cv in curves:
            if isinstance(cv, dict):
                pts = cv['pts']
                kind = cv.get('kind', 'd')
                lab = cv.get('label')
                lat = cv.get('nlabel_at' if is_narrow and 'nlabel_at' in cv else 'label_at', 'end')
                dx = cv.get('ndx' if is_narrow and 'ndx' in cv else 'dx', 6)
                dy = cv.get('ndy' if is_narrow and 'ndy' in cv else 'dy', 0)
                c.line(pts, kind, lab, lat, dx, dy, cv.get('lcls'))
            else:
                pts, kind, lab = (cv + (None,))[:3]
                c.line(pts, kind, lab)
        for g in guides:
            pt, xl, yl = g
            c.guides(pt, xl, yl)
        for sh in shifts:
            if len(sh) >= 3:
                c.shift(sh[0], sh[1], curve=sh[2])
            else:
                c.shift(sh[0], sh[1])
        for pt in points:
            if isinstance(pt, dict):
                c.point(pt['p'], pt.get('label'), pt.get('dx', 8), pt.get('dy', -8), pt.get('open', False), pt.get('cls', 'b'), pt.get('anchor', 'start'))
            elif isinstance(pt, (tuple, list)) and len(pt) == 2 and isinstance(pt[1], bool):
                c.point(pt[0], open_=pt[1])
            elif isinstance(pt, (tuple, list)) and len(pt) == 2 and isinstance(pt[0], (tuple, list)):
                c.point(pt[0], **pt[1])
            else:
                c.point(pt)

    # Wide (720px: chart left, summary boxes stacked right)
    has_boxes = bool(boxes)
    wf = Fig(720, 306, title)
    cw_w = 420 if has_boxes else 540
    cw = Chart(wf, 82, 36, cw_w, 220, xmax, ymax, xmin, ymin, xlabel, ylabel)
    _draw_on(wf, cw, False)
    if boxes:
        by = 54
        bx, bw = 528, 178
        for bx_spec in boxes:
            if isinstance(bx_spec, dict):
                hd, bd, bcls = bx_spec.get('title'), bx_spec.get('body'), bx_spec.get('cls', 'fig-box')
            else:
                hd, bd, bcls = (bx_spec + ('fig-box',))[:3]
            th = len(wrap_text(hd, bw - 24, 12.5)) * 15.5 if hd else 0
            bh_txt = len(wrap_text(bd, bw - 24, 10.5)) * 14 if bd else 0
            bh = max(72, 26 + th + bh_txt + (8 if hd and bd else 0))
            wf.box(bx, by, bw, bh, hd, bd, bcls, r=10)
            by += bh + 14
        wf.h = max(306, math.ceil(by + 6))

    # Narrow (340px: full-width chart top, optional hgap legend + stacked boxes below)
    nf = Fig(340, 10, title)
    nc = Chart(nf, 62, 36, 250, 200, xmax, ymax, xmin, ymin, xlabel, ylabel)
    _draw_on(nf, nc, True)
    ny = 286
    for h in hgaps:
        lab = h.get('label') if isinstance(h, dict) else (h[4] if len(h) > 4 else None)
        hcls = h.get('cls', 'fig-fill r') if isinstance(h, dict) else h[3]
        if lab:
            nf.rect(62, ny - 9, 20, 11, hcls, 3)
            nf.text(88, ny, lab, 's b c-warn')
            ny += 22
    for bx_spec in boxes:
        if isinstance(bx_spec, dict):
            hd, bd, bcls = bx_spec.get('title'), bx_spec.get('body'), bx_spec.get('cls', 'fig-box')
        else:
            hd, bd, bcls = (bx_spec + ('fig-box',))[:3]
        th = len(wrap_text(hd, 292, 12.5)) * 15.5 if hd else 0
        bh_txt = len(wrap_text(bd, 292, 10.5)) * 14 if bd else 0
        bh = max(56, 24 + th + bh_txt + (8 if hd and bd else 0))
        nf.box(12, ny, 316, bh, hd, bd, bcls, r=12)
        ny += bh + 12
    nf.h = math.ceil(ny + 8)
    return wf, nf


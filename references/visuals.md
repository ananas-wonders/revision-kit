# Figures for revision notes

> **Design tokens and the reading surface:** see [`assets/template/DESIGN.md`](../assets/template/DESIGN.md) for spacing, typography (`Literata` reading prose at ~68 ch), reduced-motion rules, and light/dark tokens.

The figures are half of the notes, not decoration. The standard:

* **One beat, one visual.** A section is split into beats (`<h4 id="b-…">`); each beat carries **one table OR one figure** — never two figures in a row, and never a table and a figure for the same idea. Use diagrams for curves, flows and geometry; tables for rules, shifters and lists. If a table already shows the numbers, don't draw them again. A table-led beat needs no chart. The opening picture (next section) comes on top of this. (Courses built before the beat model keep the old rule: at least one figure per `<h3>` section. For a beat section, `check_course.py --strict` asks only for at least one figure or table across the section.)
* **Built from the course's own numbers.** Use the lecturer's schedule, the slide's example, the class notes' figures. If a curve is only illustrative, say so in the caption.
* **Computed, never eyeballed.** Intersections, shifts, bars and growth rates come from the numbers, so a point labelled "$2.50, 10 cones" sits exactly there.
* **One idea per figure, and a caption that says what to notice**, with the source: "Figure 4.6 · At $2.50 sellers offer 10 but buyers want 4: a surplus of 6 pushes the price down (slide numbers)."
* **Theme-aware.** Figures use the engine's `.fig-*` classes, so they follow light/dark mode and the course accent. Never hard-code colours.

## Pictures first: `scripts/pictokit.py`

A lecturer explains a new idea with a quick drawing before the definition. The notes do the same: **every section opens with one picture, right after the lede**, and a later beat gets another when it brings in a new idea. A picture shows what something *is* or *does*. A chart shows the numbers.

Pick the picture by the shape of the idea:

| The idea is… | Builder | Example |
|---|---|---|
| Two forces, and one wins | `balance(left, right, tilt)` | Output effect against price effect |
| Two cases people mix up | `versus(a, b)` | Explicit cost, implicit cost |
| The same thing before and after | `change(before, after, what)` | A better seed, a poorer farmer |
| One thing leads to the next | `flow(steps)`, with `loop="…"` for a cycle | Scale lowers cost, cost lowers price |
| A set of kinds, in no order | `flow(steps, arrows=False)` | Three barriers to entry |
| A question that decides the case | `sorter(question, branches)` | Income rises: what happens to purchases? |
| Cases between two extremes | `spectrum(ends, stops)` | No power over price … sets the price |
| Parts that feed one idea | `hub(centre, spokes)` | Five forces around one industry |
| A share of people | `crowd(groups)` | 65 of 100 buyers stay |
| Each extra step adds less, or more | `piles(items, unit)` | 50, 40, 30 cookies per extra worker |
| A total and its parts | `stack(columns)` | Revenue split into costs and profit |
| Events in order | `story(events)` | 1890, 1914, 1998 |
| How strongly one thing answers another | `response(rows)` | Price +20%, quantity −45% or −5% |

```python
from figkit import fig_pair
import pictokit as pic

@fig_pair("ch5-reaction", "The same <b>20%</b> price rise, two very different reactions.")
def _():
    return pic.response("A 20% price rise cuts quantity 45% or 5%", [
        dict(icon="storefront", head="Elastic", body="Close substitutes", push=20, answer=-45, tone="br"),
        dict(icon="first-aid-kit", head="Inelastic", body="No close substitute", push=20, answer=-5, tone="a"),
    ], push="Price", answer="Quantity demanded")
```

The first argument is always the sentence a screen reader says. Every builder returns the wide and the phone drawing. The docstrings give the slots; `python3 scripts/pictokit.py --icons` lists the icons.

* **One idea, readable in three seconds.** A head of one to three words and a body of at most ten. If it needs a paragraph, it's the notes' job.
* **The icon means the thing.** A petrol pump for oil, not a light bulb for "idea". If no icon fits, choose a concrete example from the course that has one.
* **Numbers come from the course.** `crowd`, `piles`, `stack` and `response` are drawn to scale, so an invented number is an invented fact. A picture without numbers is fine.
* **Tone carries meaning:** green for better, red for worse, amber for the case to watch, the course colour for the one being taught. Leave the rest neutral.
* **Don't repeat a picture or a table.** Five sections that all open with three round icons teach nothing. Vary the builder with the idea. A picture may sit in a beat that has a table when it shows the idea and the table holds the detail.
* **Draw your own when none fits.** `pic.icon`, `pic.disc` and `pic.put` work on any `Fig`: five small demand curves from vertical to horizontal beat five boxes that describe them.

## The tool: `scripts/figkit.py`

```python
import sys; sys.path.insert(0, "<kit>/scripts")
from figkit import Fig, Chart, figure, intersect, offset, hbars, num

f = Fig(720, 300, "Market equilibrium")             # canvas, aria label
c = Chart(f, 80, 34, 420, 220, xmax=20, ymax=3.4, xlabel="Cones", ylabel="Price")
c.axes([0, 4, 7, 10, 13, 16, 20], [0, 1, 1.5, 2, 2.5, 3], ytick_fmt="${:.2f}", grid=True)
D, S = ((1, 3), (19, 0)), ((1, 1), (13, 3))
c.line(D, "d", "Demand", dx=-6, dy=-26); c.line(S, "s", "Supply", dx=-40, dy=-10)
e = intersect(D, S); c.guides(e); c.point(e)
f.box(530, 50, 176, 170, "Equilibrium: $2.00 · 7 cones", "quantity supplied = quantity demanded", "fig-box a")
html = figure(f, "Figure 4.9", "Supply and demand cross at <b>$2.00 and 7 cones</b> …")
```

The canvas is always 720 wide (height as needed). Keep a 34 px top margin on charts so the y-axis label fits.

| Call | Draws |
|---|---|
| `Fig.text / lines / wrap` | Text. Classes: `s` small, `xs` label caps, `b` bold, `l` large, `m` mono numbers; colours `c-d c-s c-new c-old c-warn c-brass c-3 c-inv` |
| `Fig.box(x,y,w,h,title,body,cls)` | Rounded card with a centred title and wrapped body. `cls`: `fig-box`, plus `a` accent, `g` good, `r` bad, `br` brass, `n` neutral, `k` solid accent |
| `Fig.cell(x,y,w,h,text,cls)` | Table cell with vertically centred wrapped text (for counts / doesn't-count grids) |
| `Fig.arrow(…, curve=)` / `Fig.route(points)` | Straight or bowed arrow / orthogonal path with rounded corners (flows, loops) |
| `Chart(...)` | Data coordinates: `axes`, `line` (kind `d`/`s`/`new`/`old`/`ink`), `curve(fn)`, `point`, `guides`, `hgap` (surplus/shortage band), `shift`, `area` |
| `hbars(f, …)` | Labelled horizontal bars with values (comparisons, before/after) |
| `figure(f, num, caption)` | The final `<figure class="fig">` HTML. Captions may contain `<b>` and `<i>` |

All text is escaped for you. `num()` formats numbers with a true minus sign.

## Wiring figures into notes

Each beat's visual goes immediately after the beat's rule, before its check or worked example.

Keep the figure code in `course-src/figures/`, one module per course or chapter, and write the notes with placeholders where each figure belongs. `@fig_pair` registers a figure with both its layouts:

```python
from figkit import fig_pair, sd_figure

@fig_pair("ch4-eq", "Supply and demand cross at <b>$2.00 and 7 cones</b> …")
def _():
    return sd_figure("Market equilibrium", curves=[…], points=[…])   # returns (wide, phone)
```

```html
<h3 id="s-4-4">Supply and demand together</h3>
<p>…</p>
<!--fig:ch4-eq-->
```

The build step replaces each `<!--fig:id-->` with a numbered figure: `html, used = inject_figures(notes_html, FIGS, chapter_num, narrow=FIGS_N)` (in figkit) gives "Figure 4.1", "Figure 4.2"… in reading order. Afterwards, check that no placeholder is left and that every registered figure is used exactly once.

## Pattern library

| Pattern | Use it for | Built with |
|---|---|---|
| Two curves crossing, guides to the axes | Any equilibrium | `Chart.line` ×2, `intersect`, `guides` |
| Shift with ghost curve | One event moves one curve | old curve `"old"`, new `"new"`, `shift` arrow |
| Surplus / shortage band | Price above/below equilibrium | `hgap` at the price, guides from both points |
| Four mini panels | Both curves shift (certain vs ambiguous) | a helper that draws one panel, ×4 |
| Movement vs shift, two panels | "Change in quantity demanded" vs "change in demand" | two `Chart`s side by side |
| Horizontal sum, three panels | Individual → market demand/supply | `+` and `=` between panels |
| Schedule + curve | A table from the slides, plotted | table of `rect` + `text` beside a `Chart` |
| Bars against a threshold | Marginal cost vs marginal benefit | bars coloured by decision, threshold line |
| Waterfall | Components adding to a total (C + I + G + NX) | stacked `rect`s with dashed connectors |
| Index levels with rate pills | Index vs rate (deflator, CPI) | `Chart.line` + pills between points |
| Log-scale bars | Values 300× apart | log ticks drawn by hand |
| Circular flow | Real flow inside, money outside | `Fig.route` ×8, boxes on the four sides |
| Leaks and injections | S/T/M out, I/G/X in | boxes either side, curved arrows |
| Counts / doesn't-count grid | Definitions with edges (GDP phrase by phrase) | `Fig.cell` rows |
| Decision tree | Classifying a purchase | stacked question boxes → answer cells |
| Shifter table with monogram | BITER, STONER | letter tile + `cell`s in right/left columns |
| Thermometer / spectrum | Market structures, inflation zones | gradient bar + stops + threshold line |
| Process strip | 3–7 steps | `box` chain with arrows; two rows for 7 |
| Timeline | History of money | axis + evenly spaced stops, the turning point highlighted |
| Venn | CPI vs deflator coverage | two `ellipse`s with `fill-opacity` |
| Signed bars | Real income up/down | bars from a zero line, green/red |

## Procedural answer formats

In a procedural (numeric) course the visual is often the answer the exam marks, so draw the exam's own layout:

| Pattern | Use it for | Built with |
|---|---|---|
| LP feasible region | Formulate, then solve graphically: each constraint line, the shaded region, every corner labelled with `(x, y)` and `Z` | `Chart.area` for the region, `Chart.line` per constraint, `intersect` for the corners, `point` for the labels, inside `@fig_pair` (full recipe below) |
| Actual vs forecasts | Method comparison for forecasting; the series the student reproduces in the error table | `sd_figure(...)`: one curve per series (`kind: "ink"` for actual, `"d"` for forecast), a tick per period, a box naming the largest error |
| Decision tree | EMV, EVPI and two-stage survey trees: squares for decisions, circles for states, rollback values beside the nodes | your own helper that draws one tree on any `Fig`: `Fig.rect` (decision), `Fig.circle` (state), `Fig.line` (branches), `Fig.text` (labels), called twice inside `@fig_pair` |

Two of the four answer formats are tables, not figures — write them as `<table class="xt">` in the notes and in a `short` question's `model`:

* **Payoff and regret table** — alternatives × states of nature, then the row summary column (max, min, average, Hurwicz) or the regret table (column best − payoff, then that row's maximum). The exam's layout is the point; no extra styling.
* **Forecast error table** — Period | Actual | Forecast | Error | \|Error\|, one row per period, with the division (`Σ|e| ÷ n`) shown beneath it. Add Error² and \|%Error\| only when the question asks.

### Recipe: any custom figure, both layouts

When no ready-made builder fits, write one helper that draws on whatever canvas it is given, and call it twice. `@fig_pair` takes a function that returns `(wide, phone)`. This one draws a feasible region and works out its corner from the constraints:

```python
from figkit import Fig, Chart, fig_pair, intersect, num

def region(title, wood, labour, corners, profit, narrow=False):
    f = Fig(340, 360, title) if narrow else Fig(720, 320, title)
    x, w, h = (46, 270, 250) if narrow else (60, 400, 236)
    c = Chart(f, x, 34, w, h, xmax=8, ymax=8, xlabel="Tables", ylabel="Chairs")
    c.axes(range(0, 9, 2), range(0, 9, 2), grid=True)
    c.area(corners)                                              # shade first, so lines sit on top
    c.line(wood, "d", "Wood", label_at="start", dx=12)
    c.line(labour, "s", "Labour", dx=-44, dy=-26)
    rows = []
    for name, (px, py) in zip("ABCD", corners):
        c.point((px, py), name)
        rows.append(f"{name} ({px:g}, {py:g})  Z = {num(profit(px, py))}")
    if narrow:                                                   # the corner table moves under the plot
        f.lines(46, 320, [" · ".join(rows[:2]), " · ".join(rows[2:])], "s", lh=16)
    else:
        f.lines(500, 80, rows, "m", lh=24)
    return f

@fig_pair("ch3-region", "Corner <b>C (3, 3)</b> gives the highest profit, <b>Z = 210</b>.")
def _():
    wood, labour = ((0, 6), (6, 0)), ((0, 4), (8, 4 - 8 / 3))    # x + y = 6 and x + 3y = 12
    corners = [(0, 0), (0, 4), intersect(wood, labour), (6, 0)]
    args = ("Feasible region with four corners", wood, labour, corners, lambda x, y: round(30 * x + 40 * y))
    return region(*args), region(*args, narrow=True)
```

Use the same shape for a decision tree, a Venn diagram or anything else: compute positions from the data, take the canvas as an argument, and let `narrow` re-flow the parts that don't fit.

## Phone layouts (required since engine 3.2)

Phones are where people revise, and a 720-wide drawing shrunk to a 375 px screen puts labels at about 9 px. So every figure gets a second drawing for phones:

* Register both together: `@fig_pair("ch4-eq", caption)` on a function that returns `(Fig(720, …), Fig(340, …))`. It fills the `FIGS` and `FIGS_N` registries for you. `figure(wide, num, caption, narrow)` (or `inject_figures(..., narrow=FIGS_N)`) emits `<figure class="fig has-n">` with both; the engine shows the phone one under 700 px and the wide one above, and the full-screen viewer shows whichever fits the way the phone is held.
* For the common shapes, return a **ready-made pair builder** from that function. Each one already gives both layouts, so there are no phone coordinates to position:
  * `sd_figure(title, curves, points=(), guides=(), shifts=(), hgaps=(), boxes=(), ...)` — chart left + boxes right (wide), full-width chart + stacked boxes below (narrow).
  * `chain(title, items, classes=None, header=None, footer=None, numbered=False)` — 1–2 rows horizontally (wide), vertical arrow stack (narrow).
  * `compare(title, panels, classes=None, footer=None)` — multi-column comparison cards (wide), single-column stack (narrow).
  * `bars(title, rows, vmax=None, fmt="{:,}", header=None, footer=None)` — label-left horizontal bars (wide), label-above bar cards (narrow).
  * `timeline(title, events, header=None, note=None)` — horizontal axis (wide), vertical timeline spine (narrow).
* Same content and numbers as the wide one. Re-flow, don't cut: side-by-side panels stack, a left-to-right chain runs top to bottom, legends and notes go under the plot, a table beside a chart moves under it. Charts keep a plot area about 250 to 270 wide.
* No `xs` text in a phone layout; `s` is the minimum and the base size is the default for anything a student must read.
* Preview with `python3 scripts/figprev.py --figs ../ECON101/course-src/figures/figs_ch3.py <id> ...` (or `--course <app>/course/course.js` for a built course; no ids means all of them). It renders each phone drawing at 375 px, prints the smallest label size and any text outside the canvas, and must print `ok`. It can't see two labels overlapping *inside* the canvas, or a label sitting on a line. `--wide` renders the desktop drawing, `--dark` dark mode. Look at every render.
* Phone layouts parallelise well: one agent per chapter, each writing its own `figs_<ch>.py`.

## Quality check (every time)

1. Render every figure through the engine CSS with the real fonts (Archivo, Literata, Chivo Mono) and **look at a contact sheet**, light and dark, at desktop width. In an early build the first pass had overlapping labels, clipped boxes and a misplaced highlight band; only looking caught them.
2. Fix labels sitting on lines, text past a box edge, axis labels clipped at the top, tick labels duplicated by guide labels, ASCII hyphens used as minus signs, and empty space at the bottom of the canvas.
3. On phones, check that each figure shows its phone drawing, fits the screen width without scrolling sideways, and has no label under 10 px. (A figure with *no* phone layout falls back to a 560 px drawing that scrolls sideways. That is a safety net for old courses, not a finished figure.)
4. Read the pictures without the notes. Someone who hasn't taken the course should be able to say what each one claims.
5. Run `python3 scripts/verify_loop.py lint <app>/course/course.js`: it flags numbers that appear in only one of the two drawings, or only in the caption.
6. Then let someone else check it. The verification loop ([`verification.md`](verification.md)) gives a fresh reader the rendered images and the source, and compares what they read with what you drew.

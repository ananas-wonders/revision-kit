# Revision engine — design system (DESIGN.md)

**Status: approved design snapshot (2026-11-15)** — all six §9 items accepted: spine 304 px, 18 px / ~68 ch desktop reading, bottom bar through 1023 px, 2.75 rem targets, no option stripe, paper grain as demoed, toast 3.2 s.

**Engine 5.0 signed off (2026-12-27):** the Studio layout in §12. It replaces the layout, Home, Sections, Practise, reading, Formulas and Settings described in §4 to §9 and in §10.5 and §10.6. Tokens (§1), type, icons (§1.10), the Cover and setup (§10.1 to §10.4) and the tilt (§10.7) still stand.

**Engine 4.3 additions signed off (2026-12-24):** the calm accent palette (§1.2.1), the Phosphor Duotone icons (§1.10), and the Cover, setup, single-screen Home, Settings sheet and flashcard tilt (§10). Where an older section describes an earlier Cover, tour, Home or icon set, §10 and §1.10 win.

Status: **approved** — written 2026-11-15. Nothing here is invented: every value is taken from `engine/app.css`, `engine/app.js`, the approved layout prototype styles and behaviour, the agreed design decisions and the engine CHANGELOG 3.2.0–3.5.0. Where Classic (the current app) and the approved new layout differ, both are stated and the difference is flagged.

**How to read this document**

- **Classic** = the layout that ships today (`app.css` / `app.js`, engine 3.5.0).
- **New layout** = the approved section-spine design, built as `labs.css` / `labs.js` behind the Labs switch.
- Section 9 ("Added in 3.6") lists everything the new layout adds or changes. The standing rule applies while building it: *new design values go into DESIGN.md first, then into the CSS*.
- Sources of truth: `app.css` §1 (tokens) is authoritative for Classic; the layout prototype's token block copies it. When the two disagree, this document says which one the new layout uses.

---

## 1. Tokens

### 1.1 Colour tokens — light

From `app.css` §1 `:root` (identical values in `prototype CSS` §1). One theme, light and dark, switched by `html[data-theme="dark"]`.

| Token | Light value | Role |
| --- | --- | --- |
| `--bg` | `#F8F4EC` | Warm cream paper. Page background; also the resting fill of options, order rows, isteps. |
| `--surface` | `#FFFDF8` | Raised paper: cards, question cards, sheets, bottom bar, rail. |
| `--surface2` | `#F1EADE` | One step up: hover fills, seg tracks, chips at rest, `.k` letter badges, table heads. |
| `--surface3` | `#E9E0D0` | Two steps up: pressed fills, meter tracks, ring track, inactive ticks. |
| `--ink` | `#241F1A` | Primary text; also toast background (inverted pairing with `--bg`). |
| `--ink2` | `#574F44` | Secondary text: ledes, captions, quiet titles. |
| `--ink3` | `#6F6659` | Tertiary text: labels, meta, muted, icon resting colour, source lines. |
| `--line` | `#E3D9C9` | The 1 px border: cards, options, inputs, table rules, section dividers. |
| `--line2` | `#EEE6D9` | The lighter rule: inner row dividers (`setrow`, `kv`, `wrow`, beat separators). |
| `--course-acc` | set per course (`COURSE.theme.accent`, applied by `app.js` as an inline var; a course may also set `theme.accentInk` → `--course-acc-ink`) | The colour a course may set. Everything accent-derived hangs off it. |
| `--accent` | `var(--course-acc, #0F5C58)` | One voice: primary actions, selection, current state, links, fill bars. |
| `--accent-h` | `color-mix(in srgb, var(--accent) 82%, #000)` | Hover shade for filled primaries. |
| `--accent-ink` | `#FFFDF8` | Text/icon colour on accent fills (light theme). |
| `--accent-soft` | `color-mix(in srgb, var(--accent) 12%, var(--surface))` | Selection tint, callout background, pressed toggles. |
| `--accent-line` | `color-mix(in srgb, var(--accent) 34%, var(--surface))` | Quiet accent border: callouts, current rows, focus outlines on cards. |
| `--good` / `--good-bg` / `--good-line` | `#2E6B45` / `#E5EFE5` / `#B2CDB6` | Right answers, Solid status, done states. |
| `--bad` / `--bad-bg` / `--bad-line` | `#A03A2B` / `#F8E9E3` / `#E5BEB2` | Wrong answers, traps, destructive rows, error banners. |
| `--brass` / `--brass-bg` / `--brass-line` | `#87600F` / `#F6ECD6` / `#E1CB9A` | Flags, "I guessed", Partly, warnings, exam countdown, `mark` highlights. |

### 1.2 Colour tokens — dark

Same names under `html[data-theme="dark"]`; the accent is remixed toward ink for contrast ("The dark-mode accent colour is warmer and easier to read", 3.4.0):

| Token | Dark value |
| --- | --- |
| `--bg` | `#17140F` |
| `--surface` | `#1F1B15` |
| `--surface2` | `#29231A` |
| `--surface3` | `#332C21` |
| `--ink` | `#F0E9DD` |
| `--ink2` | `#B5AA97` |
| `--ink3` | `#968B78` |
| `--line` | `#372F24` |
| `--line2` | `#2B251C` |
| `--accent` | `color-mix(in srgb, var(--course-acc, #0F5C58) 45%, var(--ink))` |
| `--accent-h` | `color-mix(in srgb, var(--accent) 85%, var(--ink))` |
| `--accent-ink` | `var(--bg)` |
| `--accent-soft` | `color-mix(in srgb, var(--accent) 16%, var(--surface))` |
| `--accent-line` | `color-mix(in srgb, var(--accent) 38%, var(--surface))` |
| `--good` / `--good-bg` / `--good-line` | `#7EC492` / `#182F1F` / `#2E5739` |
| `--bad` / `--bad-bg` / `--bad-line` | `#E79B8B` / `#331C17` / `#68382C` |
| `--brass` / `--brass-bg` / `--brass-line` | `#D6AC5A` / `#2F2415` / `#57452A` |

Derivations that stay derived (`color-mix`) are re-mixed automatically when `--course-acc` changes. **Named rule — The One Accent Rule.** One accent is on screen at a time. The course sets it, and each student may swap it for one of the six palette colours in §1.2.1; everything accent-derived follows. No course or screen may introduce a second brand colour. Status colours (`--good/--bad/--brass`) and the figure palette are fixed by the engine.

### 1.2.1 Calm accent palette (4.3)

Students choose the app colour in setup (step 2) or Settings. There are seven choices: the course's own colour, first and selected by default, then six palette colours. The choice is stored on the device as `U.accent`; no value means the course colour.

| Swatch | `--course-acc` | Dark `--accent` (derived) | Lowest contrast, light | Lowest contrast, dark |
| --- | --- | --- | --- | --- |
| **Course colour** | `COURSE.theme.accent` | derived | guarded, see below | guarded |
| **Pine** | `#0F5E56` | `#8BAAA0` | 6.21 | 5.18 |
| **Oxford** | `#2B4C7E` | `#97A2B2` | 6.99 | 5.07 |
| **Terracotta** | `#9A4A32` | `#C9A190` | 5.11 | 5.49 |
| **Fig** | `#6B3E5E` | `#B49CA4` | 6.90 | 5.10 |
| **Moss** | `#3F623B` | `#A0AC94` | 5.74 | 5.41 |
| **Slate** | `#3F5568` | `#A0A6A8` | 6.35 | 5.26 |

- "Lowest contrast" is the worst of five pairs: `--accent` as text on `--surface`, `--bg`, `--surface2` and `--accent-soft`, and `--accent-ink` on an `--accent` fill. All are at least 4.5:1. The tightest is accent text on `--accent-soft`.
- **Dark is derived, never picked by hand:** `color-mix(in srgb, var(--course-acc) 45%, var(--ink))`, as in §1.2. Don't add a second hex per colour.
- **The guard covers any course colour.** `guardAccent()` darkens accent text (light) or moves it towards `--ink` (dark) until it reaches 4.5:1. It calculates from the colour being applied, never from a computed style, which is wrong while the colour is still fading.
- The engine's fallback accent stays `#0F5C58`, for a course that sets none. It isn't a swatch.
- **Swatch anatomy:** a 1.75rem disc in the raw colour, its name beside it, and a 2.75rem target. Selected = a tick in the disc, a 2 px ring offset by 2 px, and a 600-weight name (§3: a shape, never colour alone).
- A new palette colour needs these ten ratios measured and a row here first.

### 1.3 Radii

| Token | Value | Used on |
| --- | --- | --- |
| `--r` | `14px` | Cards, question cards, sheet panels, viewer card, kcards, fcards, big CTAs. |
| `--r2` | `10px` | Options, callouts, formulas, inner boxes, peeks, list rows, `.dmeter`-adjacent boxes. |
| `--r3` | `7px` | Small controls: buttons, segs, inputs, selects, icon buttons, nav rows, code chips. |
| (fixed `99px`) | pill | Chips, pills, toggle track, toast, countdown, `qfilter`, `dayschip`, `exam-date`. |
| (fixed `5px`) | inner | Seg buttons, `.k` letter badges, `.bk` inline marks, blank inputs, order-list move buttons. |

### 1.4 Lines and shadows

- Borders are 1 px `--line` (or `--line2` for inner rules) — always a real border, never a tint-only separation between siblings.
- `--shadow-pop` = `0 4px 10px -2px rgba(60,45,25,.10), 0 12px 28px -6px rgba(60,45,25,.14)` (light). The only floating shadow: sheets, toasts, FABs, viewer, drawers, hover-lift cards. Dark: `0 4px 10px -2px rgba(0,0,0,.4), 0 14px 30px -8px rgba(0,0,0,.55)`.
- `--shadow-bar` = `0 1px 2px rgba(60,45,25,.10)` (light). Grounding shadow: the pressed seg segment, the switch knob, sticky bars. Dark: `0 1px 2px rgba(0,0,0,.35)`.
- Scrim: `rgba(36,28,16,.34)` light / `rgba(0,0,0,.6)` dark (demo `.62`) for overlay backdrops; the figure viewer's backdrop is darker: `rgba(12,9,5,.84)`.
- Overlay paper: scanned exhibits and raster figures sit on a fixed paper panel `#F5EFE4` with `mix-blend-mode: multiply` in dark mode (both files), so scans never invert.

### 1.5 Spacing

There is no spacing scale token; the rhythm is in rem and the base rem scales with text size (`html{font-size:calc(100% * var(--scale,1))}` — text-size settings rescale the whole layout). Observed rhythm (both files unless noted):

- Card padding: `.9375rem` phone → `1rem 1.125rem` ≥480 px → `1.25rem 1.375rem` ≥1000 px (Classic); demo question cards `0.875rem → 1rem 1.125rem`.
- Default gap in `.row` / controls: `.5rem`; chips and small controls: `.375rem`; dense grids: `.4375–.75rem`.
- Vertical: `1rem` between cards; prose paragraph margin `.7–.82em`; notes `h3` top margin `2.125rem`; beat spacing `2.25rem`; keep-zone `3rem/2rem` (demo).
- Page padding: Classic `main` `1rem .75rem` (+480: `.875rem`; +1000: `2rem 2.125rem` after the rail); demo `.page` `1.25rem .875rem` → `1.75rem 1.5rem` ≥700 → `2.25rem clamp(1.5rem,3.6vw,4.5rem)` ≥1024.
- Bottom clearance: Classic `main` pads `calc(env(safe-area-inset-bottom) + 12rem)` for the bottom bar, FAB stack and toast; demo `+ 6.5rem` (drawer/desktop variants listed in §7).
- Safe areas: `env(safe-area-inset-*)` honoured on the top bar, bottom bar, FAB stack, toast, sheet, viewer and update bar.

### 1.6 Type scale and text size (`--scale`)

All sizes below are at `--scale: 1`. `--scale` is the text-size setting, set from `html[data-fs]` / `html[data-scale]`: `90 → .9`, `100 → 1`, `115 → 1.15`, `130 → 1.3`, `150 → 1.5`. It multiplies the root font size, so every rem value in the app scales with it.

| Role | Size / line-height | Family |
| --- | --- | --- |
| Body / UI default | `.9375rem` / 1.58 | Archivo (`--ui`) |
| `h1` (card) | `1.625rem` / 1.18 | Literata (`--prose`) |
| `h1` (hero) | `1.875rem` | Literata |
| `h2` / `h3` | `1.125rem` / `.96875rem` | Archivo, weight 600, `-.015em` |
| Notes prose | `.975rem` / 1.68 | Literata |
| Question stem | `1rem` / 1.62 | Literata |
| Explanation (`.why`) | `.9125rem` / 1.62 | Literata |
| `.sub` / `.note` | `.8125rem` / `.78125rem` | Archivo |
| `.lbl` (label) | `.65625rem` / 600 / `.07em` / uppercase | Archivo |
| Data figures (`.qn`, `.timer`, `.stats .n`, counts) | `.6875–1.375rem`, weight 600, tabular numerals | Chivo Mono (`--mono`) |

New-layout reading scale (prototype CSS): `.prose` is `1.0625rem` / 1.72 on phones and **`1.125rem` (18 px) / 1.7 from 1024 px**; stems `1.03125rem → 1.125rem` in Practise; display sizes are clamps: page `h1` `clamp(1.9rem, 1.4rem + 2vw, 2.75rem)`, section title `clamp(2rem, 1.4rem + 2.6vw, 3.1rem)`, beat `h2` `clamp(1.3125rem, 1.1rem + .9vw, 1.75rem)`, cover `h1` `clamp(2.75rem, 1.2rem + 7vw, 5.6rem)`. Large display headings set `text-wrap: balance`.

### 1.7 Motion tokens

| Token | Value | Meaning |
| --- | --- | --- |
| `--d1` | `120ms` | Press and small state change (§5). |
| `--d2` | `200ms` | Screen/tab change, fades, backdrop, toast in. |
| `--d3` | `320ms` | Sheets, viewer, 3D flip, explanation open, drawer. |
| `--ease` | `cubic-bezier(.2,.7,.3,1)` | The app's only easing. |
| `--fold` | `640ms` | 4.3, Cover and setup only: a ledger step folding open or shut. |
| `--jacket` | `900ms` | 4.3, Cover only: the jacket lifting away. |
| `--ease-fold` | `cubic-bezier(.22,1,.36,1)` | 4.3, Cover, setup and flashcard tilt only: a longer settle for large surfaces. |

The last three belong to the once-per-course setup and the tilt (§10). Everyday screens use `--d1/--d2/--d3` and `--ease`.

Two long-duration exceptions, deliberately outside the scale: progress ring fill and figure line draw-in (`600ms`), and the distinction seal (`650ms` + `850ms` delays after the count-up).

### 1.8 Marks (SVG masks) and the figure palette

- `--tick`, `--cross`: inline SVG masks (stroke width 3.2, round caps) used by chips, `.bk`, order lists, grid-nav, answer markers, viewer Dim. Recolour by setting `background`/`color` on the element that masks them.
- Figure palette for `figkit` SVGs: `--f-d` (accent), `--f-s` `#B4602A`, `--f-new` `#2E6B45`, `--f-old` `#A79C8A`, `--f-warn` `#A03A2B`; dark values in §1.2's file block (`--f-s` `#E39A68`, `--f-new` `#7EC492`, `--f-old` `#6E6556`, `--f-warn` `#E79B8B`).
- Ring internals (set per element, not theme tokens): `--p` / `--p2` are registered `@property` numbers (0–100) animated by `transition: --p 600ms var(--ease)`; `--rc` chooses the ring colour (`--good` default, `.warn` → `--brass`, `.bad` → `--bad`); `--lc` mixes the likely track.

### 1.9 Local and inline variables (not theme tokens)

Set by markup/JS at runtime; do not restyle them globally:

- `--n` — number of bottom-bar columns (inline on `.bnav`, both apps).
- `--i` — index for the sliding bottom-bar indicator and demo staggered ticks/beats.
- `--fab-shift` — px the FAB stack lifts to clear an answer row (JS measures overlap; `translateY(calc(var(--fab-shift,0px) * -1))`).
- `--rail` — Classic `248px`; **new layout spine `304px`** (see §9).
- `--cream`, `--cream2`, `--crule` — text, quiet text and hairlines on a solid course-colour surface (§10.2). Set on the Cover and `.slab` tiles only.
- `--rx`, `--ry`, `--lz`, `--mx`, `--my`, `--sh` — flashcard tilt angles, lift, sheen position and sheen strength (§10.7). Set per card by JS.

### 1.10 Icons: Phosphor Duotone (4.3)

**One family: the official Phosphor Duotone set** (`@phosphor-icons/core`, MIT licence). It replaces both earlier sets, `ICO` in `app.js` and the 1.75-stroke `ICON` in `labs.js`.

- **Source.** Path data is copied unchanged from the package and inlined once, in `app.js`; `labs.js` reads the same registry. No icon font, no extra file, no network request. Never redraw an icon or mix in another family. The MIT notice sits in a comment above the registry and stays there even when a course sets `attribution: false`.
- **Two layers.** `viewBox="0 0 256 256"`, filled with `currentColor`. The background shape carries `.ph-duotone-bg` at **0.18–0.26 opacity** (0.2 by default); the line layer is solid. State may move the background within that range or tint it `--brass`; nothing else changes.
- **Sizes.** 1.25rem by default, 1.5rem in headings and rows, up to 2.75rem on setup tiles. Below 1rem, hide the background layer: it only blurs the shape.
- **Stroked micro-marks stay.** The 7–9 px Seen / Checked / Solid dots in the spine, and any tick that draws itself, keep their simple stroked paths. Duotone turns to mud at that size, and the draw animation needs a stroke. The `--tick` and `--cross` masks use the solid layer only.
- **Accessibility.** An icon beside words is `aria-hidden`. An icon-only button has an `aria-label`, a `title` and a 2.75rem target. An icon never carries meaning alone.
- **Icon with text where words help:** Knew it, Not yet, Show solution, Done reading, Expand all, Regrade, New mock, Finish.

---

## 2. Typography roles

Fonts are loaded once from Google Fonts (template and demo `index.html`): Archivo 400/500/600/700, Literata opsz 400–700 + italic 400–600, Chivo Mono 400/500/600 (4.3 adds the 500 weights used by the Cover and setup). Stacks (with system fallbacks) live in `--prose`, `--ui`, `--mono`.

| Family | Role | Where |
| --- | --- | --- |
| **Literata** (`--prose`) | Reading voice. | `h1`, notes prose, question stems, explanations, model answers, ledes, flashcard fronts/backs, empty states, display headings in the new layout. Never used for controls. |
| **Archivo** (`--ui`) | UI voice. | Everything interactive: buttons, chips, segs, tables, settings rows, `h2`–`h4` inside notes, pills, `.lbl` labels. |
| **Chivo Mono** (`--mono`) | Data voice. | Question numbers, timer, counters, progress numbers, sync code, section numbers (`s-4.2`), kbd hints, source lines, figure code labels. Always `font-variant-numeric: tabular-nums lining-nums` when figures appear (`.mono` does this). |

**The 18 px Rule.** Desktop reading text is 18 px (`1.125rem` from 1024 px, demo `.prose`) in a column of **65–75ch** — `max-width: 68ch` in the demo, `70ch` for Classic notes, `68ch` for Classic ledes; captions and explanation prose run `46–72ch` where set. This exists because the layout was tested at 100% zoom without browser scaling; the 15 px Classic body is why 150% zoom was needed. On phones the same prose drops to `1.0625rem` and the column widens naturally.

Other standing rules: headings are Archivo 600 with `-.015em` tracking except Literata display (`h1`, new-layout titles); `.lbl` is the only uppercase micro-label style (`.65625rem`/600/`.07em`, `--ink3`); links are `--accent` with `text-underline-offset: 2px`; `b/strong` is 600 (Literata keeps its own weight on the page). The new layout adds `::selection` in `--accent-soft`, `caret-color: var(--accent)`, smooth scrolling, and thin scrollbars (`scrollbar-width: thin; scrollbar-color: var(--line) transparent`) — see §9.

---

## 3. The selection rule

**The Shape Rule. A selected (or current) state always changes a shape — a marker appears, a border style changes, or a bar is added — never colour alone.** Every "on" state in both files pairs a colour change with one of: a filled/outlined marker, a tick or cross icon, a solid↔dashed border swap, or an underline/edge bar. The full marker catalogue:

| Control | Shape that changes | Colour pair | File(s) |
| --- | --- | --- | --- |
| Option, single | `.ind` round marker: 1.5 px ink outline → 2 px `--accent` ring; inner dot appears on pick | accent border + `--accent-soft` fill | both |
| Option, multi | `.ind` becomes square (5 px radius), fills solid accent when picked | same | both |
| Option, after checking — right | marker fills `--good`, tick SVG pops/draws in | `--good-line` border + `--good-bg` fill | both |
| Option, after checking — wrong pick | marker fills `--bad`, cross SVG, card shakes once | `--bad-line` border + `--bad-bg` fill | both |
| Option, after checking — missed | marker is a **dashed** `--good` outline (should-have-picked) | dashed `--good-line` border | both |
| Option, Classic only | `box-shadow: inset 4px 0 0` stripe on sel/right/wrong | matches state colour | app.css only — **dropped in the new layout** (marker + tint carry the state) |
| Chip | tick icon grows from `width:0` to `.75rem` (d1); on = solid border, off = **dashed** border | `--accent-soft`/`--accent` vs dashed `--line`, `--ink3` | both |
| `.btn[aria-pressed]` | border turns solid accent | `--accent-soft` fill | both |
| Seg button | 2 px `--accent` underline bar (`::after`) inside the pressed segment + raised `--surface` fill with `--shadow-bar` | — | both |
| Switch (`.tgl`) | knob slides (`translateX`), track fills accent | — | both |
| Bottom bar | 3 px accent indicator bar slides between tabs (`--n`/`--i`) | accent label + 600 | both |
| Rail / spine nav | 3 px accent edge bar (Classic) / 5 px accent dot (demo) + filled `--surface2` row | — | app.css / prototype CSS |
| `chapnav` current | filled accent chip (bg + border + `--accent-ink` text) | — | app.css |
| Grid nav (mock) | `on`: 2 px accent underline; `ok`/`no`: tick/cross corner marks (9 px); `fl`: 5 px brass dot; demo adds `ans` tint | — | both |
| Search results | inset 3 px accent bar (Classic) / accent border + tint (demo) on `aria-selected` | `--surface2` | both |
| More sheet item | inset 3 px accent bar | accent label | app.css |
| Filter-sheet row (`.frow`) | `aria-current` → solid `--accent-line` border + tint + 600 | — | prototype CSS |
| Practise door (`.door`) | 2 px accent bottom bar + solid accent border + tint | — | prototype CSS |
| Spine row (`.srow`) | current: bordered `--r2` rounded block (was a full-width row) | `--accent-soft` + `--accent-line` | prototype CSS |
| Spine row "from search" | **dashed** brass border + tint | `--brass-*` | prototype CSS |
| Section marks (`.mk`) | seen: accent ring + soft fill + centre dot; checked: accent ring + tick; solid: solid `--good` fill + tick; partial: dashed border (`off.checked`) | — | prototype CSS |
| Tick row (`.tickrow`) | per-section bar: seen = 42% accent mix, checked = accent, solid = good | — | prototype CSS |
| Status pills | `likely` is the dashed good pill (shape = dashed); `pillx` cross-fades old/new badge with a 700 ms accent ring pulse on arrival | — | both |
| Flag | flag icon swaps outline→filled + brass label | `--brass` | both |
| "I guessed" / "Not sure" | dashed→solid brass border swap | `--brass-*` | both |
| Difficulty (`.dmeter`) | dots fill from outline to solid | `--ink3` | both |
| Viewer "Dim" | tick appears before the label | accent border + 600 | both |
| Fill-in (`bk`/`blank`/`numrow`) | tick/cross inline marks; correct value shown as a separate `fix` chip; demo also tints the input border | good/bad | both |
| Order list | tick/cross appear after each row on check | good/bad borders + tint | both |
| `details.try` / `qdetails` / `sources` / `peek` | chevron rotates 45°→225°; try-dot fills brass when open | — | prototype CSS |
| Settings item (new layout) | current row gets border + tint + icon tile fills accent (bad rows: bad) | — | prototype CSS |
| Keep rate buttons | pressed = accent tint/border; "not yet" variant = brass | — | prototype CSS |
| Done-reading block | `isseen` → good border + good tint + badge | — | prototype CSS |

Focus is not a selection state but is also a shape: `:focus-visible` = 2 px `--accent` outline, offset 2 px, 4 px radius (flashcards offset 3 px).

---

## 4. Motion catalogue

One easing (`--ease`), three durations (the Cover, setup and tilt have their own, §1.7 and §10), and a rule: **motion explains where something came from or what changed — it never decorates.** What moves, why, how long:

| What | Why | How long |
| --- | --- | --- |
| Press feedback on every control (buttons, options, chips, segs, rows, FABs, toggles, bottom bar) | confirms the touch registered | `transform: scale(.98)` (seg .97, fig-exp .94, fabtop .96) at `--d1` |
| Hover colour/border shifts | affordance | `--d1` |
| Chip tick grows, marker border thickens | the selection rule, animated | `--d1` |
| Answer marker pops in (`pop`) | chosen answer becomes the focus | `--d2` |
| Right tick draws its stroke (`draw`); wrong card shakes once (`shake`) | the result lands after grading, not with it | `--d3` (60 ms delay) / `250ms` once |
| Explanation/feedback opens (`fbopen`, grid-rows 0fr→1fr) | reveals without a layout jump | `--d3` |
| Status badge cross-fade (`pillo`/`pilln` + `pring`) | a status change you can see twice: fade out, scale in, ring | `--d2` / `--d3` / `700ms` |
| Practice card slide (`slideIn` on `.fbar+.q/.flip`) | position change in the deck | `--d2` |
| Tab change (`tabin` fade+6 px rise; View Transitions where supported) | screen change, same session | `--d2` |
| Bottom-bar indicator slide | current tab moved | `--d3` |
| Sheets: backdrop fades, panel slides up (phone) / rises+unfades (desktop) | layer established | `--d3` panel, `--d2` backdrop |
| Toast slides up 16 px and fades | appears from the bottom edge | `--d2` opacity / `--d3` move; auto-hide after 2.2 s (Classic) / 3.2 s (demo) |
| Flashcards 3D flip (`rotateY(180deg)`, `perspective:1400px`) | two-sided object | `--d3` |
| Progress ring (`--p`/`--p2` transition) and meters (`width`) | value changed from its previous value (`LASTW` remembers the last shown number) | `600ms` / `--d3` |
| Count-ups (`data-go`, rAF) | first-view figures arrive from zero | ~1 s, skipped when reduced |
| Figure draw-in (`fig-anim`): strokes draw 600 ms, points/labels fade 300 ms at 520 ms | figures are diagrams being read, once, on first scroll into view | 600 ms + 300 ms, once |
| Distinction seal (≥80% mock) | reward after the count-up | `sealin` `--d3` at 650 ms + path `draw` `--d3` at 850 ms |
| Install card enter/leave (`unfold` / fade-rise) | appears once, politely | `--d3` / `--d2` |
| Update bar, FAB hide/show, fab-shift lift | state changed outside the tap | `--d2` |
| Demo-only: beat stagger (`beatIn`, 46 ms per beat, `--i`), spine tick stagger (`tickin`, 28 ms), settings drill-in slides (`setfwd`/`setback` `--d2`), sync dot pulse (`syncpulse` 1 s), peek open (`peekin` `--d3`), section-title View Transition (`sec-title`, `--d3`), mark pop (`markpop` 460 ms), beat flash / row flash (1.6–1.8 s brass highlight used by search hits and resume) | the new screens' own entrances | as listed |
| Buzz (`navigator.vibrate`) | haptic on check: right = one short, wrong = triple pattern | 8 ms / `[8,40,8]` Classic (Settings "Vibration"); demo `10` / `[16,40,22]` |

**Reduced motion** — the block is identical in both files and keeps every end state while dropping every movement:

```css
@media (prefers-reduced-motion: reduce){
  *,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}
  ::view-transition-group(*),::view-transition-old(*),::view-transition-new(*){animation:none!important}
}
```

JS honours it too, per feature: Classic's `REDUCE` constant skips count-ups, the pill cross-fade, `tabin`, View Transitions, the shuffle spin, viewer animation classes, figure draw-in and the seal; the demo gates its staggers and View Transitions behind `motionOK()`. States still flip instantly (marker still fills, sheet still opens).

---

## 5. Components

State anatomy for each component; tokens from §1. All interactive elements: `touch-action: manipulation`, `-webkit-tap-highlight-color: transparent`, visible `:focus-visible`.

### 5.1 Option (answer choice)
`button.opt` in `.opts` (`role="radiogroup"`, multi = `role="group"` + `role="checkbox"`). Anatomy: `.ind` marker (1.25rem circle, 1.5 px `--ink3` border, `--surface` fill; square 5 px in multi) + `.k` letter/TF badge (1.375rem, 5 px radius, mono, `--surface2`) + `.ot` text (option text, reading size). Resting: `--bg` fill, 1 px `--line`, `--r2`, min-height `2.75rem`. Hover: `--ink3` border. Active: `--accent` border + scale .98. Selected/right/wrong/missed/dim per §3. Disabled (after check): full opacity, no cursor. Post-check the correct option shows its `.k` filled with the state colour. Letters follow the displayed (shuffled) order; grading uses original indices.

### 5.2 Chip
Pill (99 px), 1 px `--line`, `--surface2` fill, `.78125rem`/500, `--ink2`; demo adds `min-height: 2.375rem` and `.25rem` gap for a leading icon. `aria-pressed` chips: off = dashed border, transparent, `--ink3`; on = solid `--accent` border, `--accent-soft`, 600, `--ink`, tick grows in (§3). Counts sit in a mono `.n` (`--ink3`). Used for filters, statuses in sheets, cram filters; the filter button in Classic shows a count badge (`.btn .badge`: mono, accent pill).

### 5.3 Switch (`.tgl`)
2.875 × 1.625rem track, 99 px, 1 px `--line`, `--surface3`; knob 1.125rem `--surface` circle with `--shadow-bar`, slides 1.25rem on on. On: accent track + accent border. Drives `aria-pressed` rows in Settings (List/One by one, theme, shuffle, vibration, bring-solid-back, Labs).

### 5.4 Seg (segmented control)
`--surface2` track, `--r3`, `.1875rem` padding, `.125rem` gap; buttons 5 px radius, `.78125rem`, min-height `2rem` (demo `2.375rem`). Pressed: `--surface` fill, 700, `--shadow-bar`, 2 px accent underline. Counts in mono `.n`. Wraps (`.wrapseg`).

### 5.5 Sheet (`.ov` / `.panel` / `.sheetp`)
Fixed overlay z-150: scrim §1.4 + panel. Phone: bottom sheet, 16 px top radius, slides from 102%, max-height 86vh, safe-area bottom pad; demo adds a `.sheetgrab` handle, `overscroll-behavior: contain` and full-bleed rows. ≥700 px: centred modal `min(520px,92vw)` Classic / `min(560px,92vw)` demo, `--r`, rises from `-47%` to `-50%` + fades. Inside: uppercase `h3` section labels, `.setrow`/chip groups; the filter sheet uses chips with counts; the mock-question sheet uses `.grid-nav`. Close: backdrop tap, Escape (Classic `app.js` closeOv), Android back gesture (3.4.0). Specialisations: `searchp` (§5.9), `setp` (§5.13), viewer `#ovView` (§5.9), More sheet (Classic, `.morep`).

### 5.6 Toast (`.toast`)
One reused element, fixed bottom-centre (above bottom bar: safe-area + 6rem Classic / 5.5rem demo; desktop bottom 1.75rem), `--ink` bg, `--bg` text, 99 px, `--shadow-pop`, z-160, single-line ellipsis, max-width `calc(100vw - 32px)`. In: fade `--d2` + rise `--d3`; auto-hide 2.2 s (Classic) / 3.2 s (demo). Used for "Answer first", copy links, sync errors, resets.

### 5.7 FAB stack (`.fabs`)
Fixed right (1.125rem desktop; phone: `.875rem`, bottom safe-area + 4.875rem above the bottom bar), column of 2.75rem circles: `--surface`, 1 px `--line`, `--shadow-pop`, 1.25rem SVG icon. Members: Search (hidden ≥900 px Classic / ≥1024 demo) and Back-to-top (`.fabtop`, appears `.on` after scrolling). Behaviour: hide while scrolling down, return scrolling up (`.away/.ohide`, `--d2`); `--fab-shift` lifts the stack over an answer row; hidden during the tour and on the cover. Press scale .96.

### 5.8 Viewer (`#ovView`)
Full-screen overlay, darker scrim `rgba(12,9,5,.84)`. `.vw-card`: `--bg` fill, 1 px `--line`, `--r`, inset with safe areas (10 px margins), rises 18 px + fades (`--d3`/`--d2`); ≥900 px: `4vh 5vw`, max-width 1280px. Bar: hint text (rotation-aware: `hp`/`hl` swap), Dim toggle (§3), zoom −/+, close. Stage: `touch-action:none`, pinch / drag / double-tap / wheel / buttons, `grab/grabbing` cursors; `.vw-c` moves with `--d2` when animating, freely otherwise. Caption strip under, mono figure number + prose caption. Dark-mode raster figures sit on the paper panel (§1.4) and Dim is `brightness(.85)`. Any notes figure or exhibit image opens it; a 1.875rem expand corner (`.fig-exp`) marks tappable figures (demo widens its hit area with a −7 px pseudo-element and reveals it on figure hover only, `@media(hover:hover)`).

### 5.9 Ring, meter, marks
- **Ring**: 5.25rem (demo 5.5rem) conic-gradient disc, `--surface` inner disc (4.25rem), mono % + `.cu` count-up, `--rc` colour by standing, 600 ms fill from previous value; legend row (`.ring-leg`) with good/likely/new/shaky swatches; seal at ≥80% (§4). Used on Overview and mock results.
- **Meter**: 5 px track (`--surface3`, 99 px), `i` fills `--accent`; state fills: `good`, `likely` (`color-mix(good 52%, surface3)`), `warn` brass, `bad`. Width animates `--d3` from `LASTW`. Variants: Today 6 px, weak-spots 4 px, queuebar/mockbar 5 px, demo `p3bar`/`bankbar`/`tickrow` 2–3 px coverage bars.
- **Difficulty `dmeter`**: 3 dots, 6 px, 1.4 px `--ink3` outline, filled when on.
- **Status pills**: `.pill` 99 px, `.625–.6875rem`/600/uppercase; `good`, `likely` (dashed), `bad`, `warn`, `acc`, `ghost` (demo, dashed), plus source pills (`src-bank/slides/notes/ai/past`). `pillx` cross-fade per §4.

### 5.10 Spine row (`.srow`, new layout; Classic has no spine rows)
Full-width button row, bottom 1 px `--line2` rule. Top grid: `.snum` (mono accent number) / `.stitle` (Literata 600, `.96875rem` → `1.03125rem` ≥700, optional mono brass `.classtag`) / `.marks` (Seen/Checked/Solid, 15 px circles, §3). Bottom row (indented to the title): `.bankbar` (2 px coverage bar, max 9rem/12rem) + `.bankn` (mono count) + compact status pill. Hover: pad out + `--surface` fill. Current: bordered rounded block (§3). `.from` (arrived from a deep link): dashed brass. Spine-list compact variant (inside the desktop spine): 11 px marks, `.78125rem` title, no classtag, 5.5rem bankbar. Legend row (`.legend`) explains the three marks, with a details block for the full rule.

### 5.11 Section header (`.sechead`, new layout)
Sticky top, `--bg`, 1 px `--line` bottom. Row: back `iconbtn` (2.75rem) · `.sechead-id` (mono accent, e.g. `4.4`) · `.sechead-title` (Literata 600, ellipsis) · spacer · drawer button (≥1440 only). Below: `.progress3` — three columns Read/Check/Keep, each a mono uppercase label + count (`p3lab`) over a 3 px `p3bar` (accent; green when done). ≥1024: title 1rem, progress max 32rem. The section hero under it: `--r`-less display title (§1.6 clamp), lede, meta row (mono counts, pills), inline marks + mini legend.

### 5.12 Classic headers for reference
Classic phone: `.top` (brand code + two-line name + actions) + `.bnav` bottom bar (§3 indicator). Classic desktop: `.rail` with `.nav` rows (dot + edge bar), search field, icon buttons, sync dot (`.syncdot.ok/busy/err`). These are replaced by the spine/top bar/drawer in the new layout; they stay in app.css for Classic.

### 5.13 Settings rows
- **Classic `.setrow`**: flex row, `.6875rem 0` vertical padding, 1 px `--line2` bottom rule; `.st` `.875rem`/500 + `.sd` `.78125rem`/`--ink3`; control right (`tgl`/`seg`/`select`); `.off` dims the title; `.stack` wraps the control to its own line; `.fsprev` "Aa" preview; `.exrow` date input row. Sections under uppercase `h3` in the sheet.
- **New layout `.setp` drill-in** (demo): a summary `.setlist` of full-width `.setitem` buttons (min-height 3.25rem): `.setitem-ic` 2rem icon tile (accent on `--surface2`; danger rows bad), `.setitem-t` 600 + live value or `.setitem-s` sub-line, state `.setitem-dot` (good/accent-pulse/bad), chevron. Mono `.setsep-lbl` group dividers. Phone: tapping slides the detail in (`data-sub`, `setfwd`/`setback`, back chevron); ≥700 px: two-column modal `min(860px,94vw) × min(640px,84vh)`, 18.5rem rail tinted `--bg`, current row marked per §3, detail pane `.setbody` scrolls independently. Content pieces: `.planline` (accent-soft), `.syncbox` (state-tinted: on good / error bad / busy accent dot), `.synccode`, `.aboutmeta` key-value list, `.dangerbox`, `.fspreview-card`, `.notice` (brass top/bottom rules).
- Rows are never cards: the divider rules and drill-in pattern keep Settings flat. Demo tools (reset-arm, fake sync) are dropped when wired to the real engine (engine implementation).

### 5.14 Supporting set (shared)
`.card` (`--surface`, 1 px `--line`, `--r`, §1.5 padding; `.flat` transparent, `.tight` denser), `.callout` (accent/trap/tip variants — tinted fill + tinted border + uppercase `.lbl`, no stripes), `.formula` (mono box), `.ex` exhibit box + `.ximg` (paper panel in dark), `.table`/`.kv` ledger rows, `.kbd`, `.iconbtn` (2.375rem Classic / 2.75rem demo), `.skip` link, `.banner`, `.note`, `.hero`/`.lede`, buttons (`.btn` with `.pri`, `.ghost`, `.sm`, `.good`, `.bad`/`.warnbtn`, min-height 2.25rem Classic / 2.75rem demo), `.linkbtn`, `.synccode`, `.qsrc` source line (mono, uppercase `lbl` prefix), `.steps` numbered prose list, `.empty` states (Literata, centred; demo `.empty-inline`/`.zero`/`.pract-empty` are left-aligned dashed boxes).

---

## 6. Layout

### 6.1 Breakpoints (as built)

| Width | Classic | New layout |
| --- | --- | --- |
| < 480 px | tighter paddings, brand code hidden, smaller flag buttons | cover `h1` clamp shrinks ≤420; mockbar labels hidden ≤430; `numrow`/`rrow`/`fitem` stack ≤520–560 |
| < 599 px | `.mrow`/`.kv` stack to one column | cram filter stacks ≤600 |
| < 700 px | phone: `mkbar` compact, practice filter row, figures show `fig-n` | **Phone layout**: bottom bar + sticky section header; settings sheet drill-in ≤699 |
| ≥ 700 px | sheets become centred modals | wider paddings; srows grow; sheets centred (560 px); keep-grid 2-col ≥860; exam grid 2-col ≥820; cram grids 2-col ≥760 |
| ≥ 900 px | viewer widens; fabsearch hidden | viewer widens; cover 2-col |
| ≥ 1000/1024 px | **rail appears** (248 px), top+bottom bar hide, toast/update-bar move right | **Two panes**: spine (304 px) + reading column (max 860 px, left-aligned under `clamp(1.5rem,3.6vw,4.5rem)` padding); top+bottom bar hide; prose → 18 px; keyboard buttons appear |
| ≥ 1440 px | — | **Right drawer** (380 px, Keep + this section's mistakes) slides in over `--d3`; content column pads right by drawer width; drawer push-button appears in the section header |

The agreed rule is: phone below 700 with the bottom bar; two panes from 1024; drawer from 1440. As built, the layout keeps the bottom bar through 700–1023 (the spine only takes over at 1024) — a tablet treatment for that mid band remains open.

### 6.2 The three zones

- **Phone (below 700):** sticky `.top` (brand badge + code + name, days-chip, actions) → page → fixed `.bnav` bottom bar (5 columns + indicator). Thumb reach governs: primary actions in the flow, filters as bottom sheets, FABs above the bar. Reading column is full width minus page padding; prose 17 px.
- **Two panes (1024–1439):** fixed left spine 304 px (brand, section nav with dots + kbd hints, course summary with tick row, exam countdown card, action row) + one reading column, 18 px / 68ch, no max-width centring (left-aligned on the spine). Bottom bar and top bar gone; search stays reachable (spine button / `Ctrl K`).
- **Three panes with drawer (≥1440):** spine + reading column + fixed right drawer 380 px (`--surface`, 1 px left `--line`, `--shadow-pop`) holding Keep (cards, formulas, traps) and the section's mistakes; opens by default on section pages, `body.drawer-open` pads the content column so text never underlaps.

### 6.3 Density, stacking and print

`main { overflow-x: clip }` — slide-ins never widen the page. Figures/table handling on phones: `fig has-n` swaps to the narrow drawing below 700; plain wide figures get a 560 px min-width in a `fig-scroll` box; tables scroll in `.tscroll`/`.scrollx`. Z-index ladder (do not freelance): top bar/spine 40–50 · drawer 45 · FABs 35 · readbar/updbar 60 · `.ov` 150 · toast 160 · tour 170 (Classic) / `tourov` 180 (demo). Print: nav, FABs, action rows and bars are hidden; cards avoid breaking across pages.

---

## 7. Banned list

Hard bans for the new layout (and for any new Classic work — the design ground rules):

1. **No eyebrows/kickers.** No uppercase accent micro-heading above a card or section title. Classic's `.eyebrow` class exists and stays in Classic; the new layout uses none (labels are inline, mono, `--ink3`, or in the header row).
2. **No gradient text.** Text is never filled with a gradient. The system has three gradients and no others: the progress ring's conic fill, the hard light/dark split on the "Match Device" theme preview, and the faint sheen on a tilted flashcard (§10.7). None of them is type.
3. **No side stripes over 1 px on cards or callouts.** Callouts are tint-fill + tint-border. Two documented Classic-only exceptions, neither carried into the new layout: the answer option's 4 px inset state stripe (dropped — the marker carries it, §3) and Classic's `.updbar` 3 px left accent (the demo's update bar uses a 1 px accent border).
4. **No nested cards.** No `card` inside `card`. Bordered inner rows that belong to a parent's anatomy (`.ex` exhibit, `.isteps` steps, kcards, fitems, `.peek`) are parts of the parent, not stacked surfaces; when a row needs emphasis inside a card, use a tint + border, not a second elevation.
5. **No emoji icons and no second icon family.** Phosphor Duotone only (§1.10), plus the stroked micro-marks, the `--tick`/`--cross` masks and figure glyphs. Emoji appear in user content, never as UI.
6. **No decorative glass.** No backdrop blur/frosting; overlay scrims are flat rgba. (The demo's 3.5% paper-grain overlay is a texture proposal, not glass — listed in §9 for sign-off.)
7. **No new colours, fonts, gradients or glows.** New controls reuse `--accent`, `--line`, `--r2`, `--d1/--d2/--d3` (ground rules). A genuinely new value goes into this document first (§9, §10).
8. **No colour-only selection** (§3) and no invented shadows outside `--shadow-pop`/`--shadow-bar`.

---

## 8. Sources

- `assets/template/engine/app.css` (3.5.0) — Classic tokens, components, motion, reduced-motion.
- `assets/template/engine/app.js` — option/chip/switch/seg/sheet/toast/FAB/viewer/ring/meter/settings markup, `REDUCE`, `buzz`, `LASTW` meter animation.
- `assets/template/CHANGELOG.md` 3.2.0–3.5.0 — selection-shapes system, motion system, Likely, phone/desktop behaviour, the notes markup.
- The approved new-layout prototype — structure, spine, marks, doors, drawer, settings drill-in, staggers.
- Agreed design decisions (verbs, Seen, 18 px/68ch, no tour, marks vs bank coverage).
- Design ground rules ("Keep the look", selection rule) and the standard check suite.

---

## 9. Added in 3.6

Everything the new layout introduces or changes, so that every token named in this document exists in `app.css` or is listed here. **No new theme tokens are created** — the demo reuses the engine token block unchanged except for one value:

### 9.1 Token changes
| Token | Classic | New layout | Note |
| --- | --- | --- | --- |
| `--rail` | `248px` (side nav) | `304px` (spine) | Same token, new width. |
| `--scale` | unchanged | unchanged | Text-size setting carries over; the 18 px reading comes from fixed component sizes, not from `--scale`. |
| `--course-acc-ink` | runtime-set by `app.js` from `COURSE.theme.accentInk` (already possible in 3.4) | unchanged | Listed here only so the token audit is complete; not a new value. |

### 9.2 New base-layer details (prototype CSS only; adopt intentionally)
- `::selection { background: var(--accent-soft); color: var(--ink) }` and `caret-color: var(--accent)` on body/inputs.
- `html { scroll-behavior: smooth }` (killed under reduced motion by the shared block).
- Thin scrollbars (`scrollbar-width: thin; scrollbar-color: var(--line) transparent`) on scroll panes.
- `.sr` screen-reader-only utility.
- `.app::before` paper-grain noise overlay (inline SVG turbulence, 3.5% opacity; 4.5% dark). **Open question:** decorative texture, prototype-only, not yet engine policy.
- Named View Transition `sec-title` (`--d3`) for the section title swap.
- Extended hit-area pseudo-elements on small targets: `.fig-exp` (−7 px), `.flagbtn` (−3 px), order-move buttons (−4 px).

### 9.3 New components / classes (prototype CSS → to become `labs.css`)
Spine & chrome: `.brand-badge`, `.dayschip`, `.spine` (`.spine-brand/-nav/-body/-sum/-list/-foot`, `.sf-exam`, `.sf-row`), `.drawer` (`.drawer-head/-body`, `body.drawer-open`), `.sheetgrab`.
Progress language: `.marks`/`.mk` (seen/checked/solid/off/pop), `.tickrow`, `.legend`, `.bankbar`/`.bankn`, `.progress3`/`.p3*`.
Screens: `.cover` (first open: `cover-cta`, `cover-quick`, `cover-spine`, `cover-notice`, `cover-foot`), `.page-head`, `.zero`, `.chaphead` (`.chstat/.chintro/.chtick`), `.srow` family (§5.10), `.sechead` + `.section-hero` + `.hero-meta` + `.head-marks` (§5.11), `.beat` (+`.flashbeat`, `.section-enter` stagger), `.checkblock`/`.checkhead`, `.nextcard`/`.next-*`, `.quietrow`/`.quiet-stack`/`.home-foot`.
- C3 engine names (`labs.css`): body screen classes `body.labs-on`, `body.labs-cover`, `body.labs-home`, `body.labs-sections`, `body.labs-section`; Labs 5-slot `.bnav` (kept `<= 1023px`: Home · Sections · Practise · Exam · Settings) and desktop spine header `.labs-spnav` (same 5 destinations); `.labs-notice` (dismissible in-app browser banner); `.labs-cover*`; `.labs-home`, `.labs-nextcard` (with `.labs-why`), `.labs-quick5` (`.labs-q5-head`, `.labs-q5-nav` wrapping inline `.qcard`), `.labs-quietrow`; `.labs-sections`, `.labs-chaphead`, `.labs-bankbar`/`.labs-bankfill`, `.labs-band-head`, `.labs-srow.is-class`/`.labs-classtag`, `.labs-tickrow`, `.labs-legend`.
- C4 engine names (`labs.css`): `body.labs-practice` (desktop two-pane spine layout via `--rail: 304px`, hiding `.rail`/`.top`/`.bnav`); `.pract-page`, `.pract-wrap`, `.pract-head`; `.qtop`, `.qno`, `.qspacer`, `.flagbtn`, `.qlast`, `.qdetails`, `.qdetail-grid`, `.qcard .ex`; `.labs-filtsheet` (scoped on `#ovFilt` for the section/chapter filter sheet on Practise); `.frow` rows inside `#filtBody` with shaped checkmarks and section/chapter item counts.
- C5 engine names (`labs.css`): `body.labs-exam`, `body.labs-mock` (desktop two-pane spine layout via `--rail: 304px`, hiding `.rail`/`.top`/`.bnav`); `.exam-page`, `.exam-setup`, `.exam-custom-num`, `.mock-page`, `.mockfoot`, `.mk-sec-list`, `.mk-sec-row`, `.cram-page`, `.cram-head`, `.cram-syms`, `.subview-head`, `.pp-list`, `.fw-list`, `.es-wrap`.
- C6 engine names (`labs.css`): `#setBody.labs-setp` (scoped on `#ovSet` so Classic `.sheetp` stays untouched when Labs is off), `.labs-set-labs` (Labs switch row inside `.setlist`).
- C7 engine names (`labs.css`): `.labs-head-search` (compact header search trigger on Labs Home at `< 1024 px`, hidden at `≥ 1024 px`), `body.labs-on #ovSearch` / `.searchp` / `.sres` / `.sfoot` (full-screen `< 700 px`, centred `≥ 700 px`, shape-rule `aria-selected="true"`), `body.labs-on #instCard` (clean install card in `#instSlot` on Home & Exam without `.eyebrow`), `body.labs-on .updbar` (1 px `--accent-line` border, no left stripe; positioned above `.bnav` through `1023 px` and bottom-right `≥ 1024 px`), and `@media (max-width: 1023px)` rules extending `.fabsearch` and `.fabs` bottom clearance through `1023 px` (hiding `.fabs` on `body.labs-cover` and on `< 1440 px` `body.labs-section.drawer-open`).
- Question card: `.qcard` (renamed from `.q`), `.qno`/`.qtop`/`.qspacer`, `.flagbtn` (renamed from `.flagb`), `.qlast`, `.qmsg`, `.answerline`, `.selfrate`, `.qdetails`/`.qdetail-grid`/`.qref`, `.qfb` (renamed from `.fb`), `.peek`/`.peekbtn`/`.peekbody`/`.peek-content` (wrong-answer note peek), `.numgrid`, `.matchgrid`/`.matchrow` (from `.mrow`), `.orderlist` (from `.olist`), `.modelbox` (from `.model`), `.blank.ok/.no` input states.
Keep & cram: `.doneblock` (+`.isseen`, `.seenbadge`), `.keepzone`/`.zone-h`/`.keep-grid`/`.keep-col`, `.kdeck`/`.kcard`/`.kflipper`/`.kface`/`.kkind`/`.kreveal`/`.kfront`/`.khint`/`.kback`/`.krate`/`.kratep`, `.fitems`/`.fitem`/`.fbody`/`.fsym`/`.ftrap`, `.traps`/`.trapitem`, `.sources`/`.sourcebody`, `.nextsec`, `.cramfilter`, `.cramsec`, `.fgrid`/`.ideagrid`/`.trapgrid`/`.empty-cram`.
Practise & exam: `.doors`/`.door`/`.doorwhy`, `.queuebar` (`.qpos/.qstat/.qfilter`), `.qwrap`, `.practfoot`/`.pract-empty`/`.queueend`, `.exam-head`/`.exam-date`/`.exam-grid`/`.examdoor`/`.lastscore`/`.examnote`, `.mockbar` (from `.mkbar`, sticky at top 0, z-35), `.rrow`/`.resultlist`/`.resulthead`/`.mkstats`.
Settings: `.setp`/`.set-cols`/`.set-rail`/`.set-detail`/`.set-head`/`.setlist`/`.setbody`/`.setitem*`/`.setsep`/`.setsub`/`.setnote`, `.fspreview-card`, `.planline`, `.syncbox`/`.synccoderow`/`.syncacts`/`.syncjoin`/`.sjl`, `.aboutmeta`, `.dangerbox`, `.setrow .st` weight 600 (Classic 500).
Search: full-screen `searchp` on phones (centred panel ≥700), `.sico` result tiles, `.sfoot` kbd, `.search-hint`/`.search-sugs`.
Filter sheet: `.frow` rows (§3).

### 9.4 Keyframes added (prototype CSS)
`markpop`, `tickin`, `beatIn`, `beatflash`, `setfwd`, `setback`, `syncpulse`, `peekin`, `fadein` (renamed from Classic's `fade`), plus the `sec-title` View Transition group. Shared ones reused unchanged: `pop`, `draw`, `shake`, `fbopen`, `pfade`/`pin`/`pring`, `sealin`, `flashhit`, `unfold`, `tabin`, `spin`.

### 9.5 Value changes worth knowing (Classic → new layout)
Touch targets: `.btn` 2.25 → 2.75rem; `.btn.sm` 2 → 2.375rem; `.seg button` 2 → 2.375rem; chips/selects gain `min-height: 2.375–2.75rem`; `.linkbtn` 2.75rem. `.lbl` `.65625` → `.6875rem`. Ring 5.25 → 5.5rem. Sheet modal 520 → 560 px. Toast auto-hide 2.2 → 3.2 s, bottom 6 → 5.5rem. Buzz `8/[8,40,8]` → `10/[16,40,22]`. Prose `.975rem` (one size) → `1.0625rem` phone / `1.125rem` desktop. Option inset stripe removed (§7.3). Update bar restyled to a 1 px accent border (no left stripe). Search overlay becomes full-screen on phones.

### 9.6 Classic notes markup (3.5)

`app.css` now styles the section model for Classic Notes: `p.lede`, `h4[id^="b-"]` beat headings, `details.try` (accent-tinted callout with a chevron summary), `footer.src` and inline `span.src` (mono, `--ink3`), and `.qcheck` — a dashed pill button that opens that question in Practice. The new layout renders the same course data through its own `.beat`, `.doneblock` and section-header components (C1); these Classic classes are not reused there.

### 9.7 Classic-only pieces the new layout does not use
`.eyebrow` (banned, §7.1) · 12-step tour (`.tour-hole/.tour-card`, replaced by the first-open cover; the demo keeps a small spotlight tour utility for its own onboarding demo) · Today/Revisit tabs (folded into Practise doors) · `.mkbar` phone variant and `.chapnav` chips (replaced by the spine and section header) · Classic's `fabsearch` ≥900 px hiding changes to ≥1024.

### 9.8 Fidelity re-port alignment (4.0.0)
- Scopes the approved prototype CSS verbatim under `body.labs-on`: `body.on-cover` (cover chrome hiding), `body.labs-on::before` (paper-grain overlay mapped from `.app::before`), `.top` (`.top-in`, `.brand-badge`), `#spine` (`.spine`), `#drawer` (`.drawer`), `.bnav` (5 items: Home, Sections, Practise, Exam, Search + `.bnind`), `.setp` on `#setBody`, `.searchp` on `#ovSearch`, `.updbar`, `.install`.
- Drops C3–C7 reinterpreted wrapper classes (`.labs-bnav`, `#labs-spine`, `.labs-cover`, `.labs-srow`, `.labs-nextcard`, `.labs-head-search`, `.labs-filtsheet`); retains real-engine extension classes already listed above (`.exam-setup`, `.exam-custom-num`, `.mk-sec-list`, `.mk-sec-row`, `.cram-syms`, `.subview-head`, `.pp-list`, `.fw-list`, `.es-wrap`, `.labs-set-classic`).
- 390 px overflow guards (zero new palette/type tokens): `min-width: 0` and wrapping (`overflow-wrap: break-word`) on `.sechead-id`/`.sechead-title`, `.exam-date`, `.section-title`, `.qtop`, `.next-title`, `.exam-head h1`, and `.cram-page .page-in` / `.exam-page .page-in` horizontal safety so nothing clips at 320–390 px.

---

### 9.x New-layout polish (engine 4.0.1)
- **Switch, new layout**: the control is a 3 × 2.75rem hit area (the 2.75rem touch rule); the visible track is 3 × 1.625rem with a 1.5 px `--ink3` outline and `--surface3` fill, the knob is 1.0625rem `--ink3` (off, left) and `--accent-ink` on an `--accent` track (on, knob 1.3125rem right). Reads `aria-pressed`, `aria-checked` or `.on`. Shape (knob position) and fill both change, so it passes the Shape Rule in both themes.
- **Hollow progress marks** (Seen/Checked/Solid, off state) use a `--ink3` outline (was `--line`, invisible on dark); off Checked/Solid also show the tick at 55% opacity so the three shapes differ at rest.
- **Status chips** (`.pill.st`: New/Shaky/Likely/Solid/Flagged) are dashed-outline, transparent fill; colour only says which status.
- **Spine row**: 2.375rem number column; the bank bar runs from the title start to the count, count right-aligned under the marks.
- **Keep deck**: cards size to their visible face; `auto-fill, minmax(13.5rem, 1fr)` grid from 560 px. Formula strips wrap the full formula.
- **Mock runner**: timer chip (pill, mono), 5 px meter, `n / total` count, Grid / Abandon (ghost) / Finish (primary) in one row; bottom nav hidden on phone while a mock runs. No floating search FAB at any width (bottom nav / spine carry Search).

### 9.y New-layout polish pass 2
No new colours, fonts, gradients or theme tokens. Everything below reuses `--line/--surface*/--accent*/--bad/--r*/--d*` and the two shadows. Local, element-scoped custom properties only: `--dw` (drawer column width on `body.labs-section`) and `--cram-bar-h` (measured height of the sticky cram toolbar, set by JS).

- **Sections map.** Class notes use the same row as book sections inside a quiet band (`--surface` fill, 1 px `--line`, `--r`), one mono label "From class" in the band header; no dashed outlines, no per-row pill. The chapter/band tick row is drawn only when at least one section has a mark; the spine summary and Home foot follow the same rule (the first-open cover keeps its decorative row). A section row with nothing answered in the bank shows no count and no hairline (its tooltip still says "0 of N answered"); the line appears once the count is above 0.
- **Marks and legend.** Seen / Checked / Solid are drawn once with their legend on the Sections map. Elsewhere each mark carries a `title` and the group an `aria-label`; the section hero no longer repeats the legend text.
- **Drawer (Keep · mistakes).** `>= 1440 px`: an integrated third column (fixed `380px` panel; the page's right padding becomes `--dw + 1.5rem`), open by default, collapsible to a `3.25rem` rail with the toggle and a vertical label. State in `U.drawer` (`false` = collapsed). `1024-1439 px`: overlay (`--shadow-pop`), closed by default, opened from the header button; `Esc` closes. Reading column keeps ~68ch (~680 px at 1440). The drawer holds the Keep Stack only.
- **Keep.** Real 3D flip: faces share one grid cell, the back is pre-rotated 180deg, both use `backface-visibility: hidden`, the deck sits in its own stacking context (`isolation: isolate`) so nothing paints over the sticky header. Two modes in a small `Stack | Grid` segmented control, remembered in `U.keepMode` (default Stack under 700 px, Grid above). *Stack*: stage height `clamp(14rem, 36vh, 18rem)` (drawer `13.5rem`), two ghost cards behind (`translateY .5rem / scale .96`, `1rem / .92`, `--surface2/--surface3`), "n / total" progress, `Not yet` / `Knew it` below the card, swipe right/left (90 px threshold) or `←` / `→`, `Space` flips, rated card leaves at `translateX(+-130%) rotate(+-14deg)` over `--d3`; end summary with "Go again (not yet only)". *Grid*: `repeat(auto-fill, minmax(min(100%, 16.25rem), 1fr))`, height fits the content, flip in place. `prefers-reduced-motion`: no rotation or fly-off; faces and rated cards cross-fade over `--d2`.
- **Traps.** One quiet row: a single 1 rem warning glyph in `--bad`, text in `--ink2`; no red box or border. Red is the glyph only.
- **Practise.** One column, `max-width: 760px`, centred in the main area, shared by header, doors, filter bar, card and footer (the card's 68ch cap is gone). Doors: Continue / Weak spots / Mistakes ("Wrong or not sure"). Question cards no longer carry a Flag button; the one **Not sure** toggle (before or after answering) sets the unsure flag `g` and the review flag `f` (the path Flag always used). Pressed when either is set, so older flagged questions read as marked and still appear in the Mistakes door (`r === 0` or `f`). `F` and `G` both drive it. Mock runs keep their own per-mock Flag.
- **Filter bar.** Inline row of dropdown buttons (`.fbtn`: `--r3`, `2.375rem` high, `2.75rem` on phones; label summarises the selection, e.g. "Ch 1 · 3 sections", "2 types"; filtered = accent outline + `--accent-soft`). Popover on `<body>` (`z-index: 90`), `22rem` wide, `max-height: min(30rem, 72vh)`, `--shadow-pop`: search, Select all / Clear, grouped checkboxes (chapter group box with n/n), footer "n of N selected" + Done; ticks apply to the queue live. Phones: the row scrolls horizontally and the popover becomes a bottom sheet (`80vh`, `--r` top corners, flat scrim as for sheets). Selections are Practise-local (`U.prf`); `U.off/offT/offS` are never touched.
- **Formulas (#formulas; was "Cram sheet").** In the spine nav between Practise and Exam (Σ icon); phones reach it from the Exam hub's Formulas card and from Search. Symbols list is a two-column glossary: mono symbol column (`max-content`, min 3.5rem) and meaning on the same baseline; entries without a name word have no leading dash. `Formulas n · Key ideas n · Traps n` segmented tabs, chapter chips + Weak chapters, live search, sticky below the page header (phones: only the tab row sticks). Formulas: two columns from 900 px, row = name, mono formula (wraps), one-line meaning; symbols / When / trap behind a `details` per row; "§2.4 →" link. Key ideas: term / definition list under sticky chapter headers (term column `minmax(7rem, 12rem)`). Traps: quiet rows as above. `@media print`: toolbar hidden, all three panels shown, every row expanded.
- **Labels.** Question cards say "Check 2 of 5" (or "Question 3 of 12"), never an internal id; ids stay in the "Question details" disclosure.

---

## 10. Cover, setup, Home and tilt (engine 4.3)

A student's first visit opens like a book: a jacket, five short choices, then Home. It runs once per course and never returns uninvited.

### 10.1 When it shows

- **First visit only.** Anyone with saved progress, or who has already started the course or taken the old tour, goes straight to Home. A course can turn it off with `tour: false`.
- **Skip is always one tap away:** on the Cover and in the header of every step. Skipping keeps the choices made so far.
- A reload returns to the same step. **Replay setup tour** in Settings opens it again and changes nothing until the student does.
- Cover and setup live in their own root above the app, which is `inert` underneath. A sync or an update must never move the student out of setup.

### 10.2 The Cover: book-jacket rules

- **Cloth.** The whole screen is the raw course colour (`--course-acc`), the same in light and dark. No image, gradient, pattern, card or shadow.
- **Ink.** `--cream` (`#FFFDF8`) for text; `--cream2` (84% cream mixed into the cloth) for quiet text; `--crule` (28%) for hairlines. The primary button is cream with darkened cloth-colour text.
- **Contrast.** `--cream2` on the cloth is the tightest pair: at least 4.81:1 for the six palette colours. For a lighter course colour, darken the cloth towards black in small steps until `--cream2` reaches 4.5:1.
- **Contents, top to bottom:** the course badge (3.25rem, 4rem from 700 px) with the title and code; three display lines between full-width hairlines, each with one icon: **Read clearly. / Practise what counts. / Walk in ready.**; one mono row of real counts; the credits byline in italic Literata; **Personalise my study plan** and a quiet **Skip setup**.
- **Display type.** Literata 500, `clamp(2.5rem, min(.9rem + 6.6vw, 12.2vh), 6.25rem)` / 1.05, `-.028em`. The `vh` term keeps the whole jacket on one screen.
- **Real numbers only.** Leave out a count the course doesn't have. With no exam date, say "No exam date". With no credits, there is no byline.
- **No colour picker on the Cover.** Colour belongs to step 2.
- **Motion.** On arrival, hairlines draw and lines rise from behind them, 90 ms apart. On leaving, the jacket lifts away over `--jacket`.

### 10.3 The folding ledger

Setup is one page with five rows: **Scope · Appearance · Exam and pace · Backup · Rhythm**. One row is open at a time.

- **Open:** a display heading, one sentence, and one **bento** frame: a single 1 px border with `--r` corners, tiles split by 1 px `--line` joints. Tiles are regions of one surface, not cards, so the nested-card ban (§7.4) holds.
- **Finished:** the row folds into a **receipt**, one line that states the choice ("4 chapters · 180 questions") with **Edit**. It shows the real values, never just "Done".
- **To come:** a dashed ring, the name and a short hint, in `--ink3`.
- **Three or more finished steps above the open one fold into a single strip of chips.** Each chip names its choice and is a button that edits it. This keeps steps 4 and 5 clear of the bottom bar.
- **Movement.** Rows fold over `--fold` (`grid-template-rows` 0fr↔1fr) and tiles rise 45 ms apart. Focus moves to the open step's heading, and "Step 3 of 5" is announced. If a step doesn't fit, its heading scrolls to just under the header.
- **Bottom bar:** Back, a short summary (700 px and up), and **Continue**, which becomes **Start studying** on step 5.
- **Every control previews live.** Colour, theme and text size change the page as they are touched.

### 10.4 Setup cues

- At most **one** cue per step, on the control most people want first: a 3 px ring at 24% accent that breathes outward every 2.4 s.
- It retires for good the first time anything in that step is used. It never blocks, moves or covers anything, and there is no tooltip, arrow or spotlight.
- Under reduced motion it is a still ring.
- Cues exist only in setup. Everyday screens never pulse.

### 10.5 Home: one screen, no more

- **At 100% text on a desktop (1280×720 and up), Home fits one screen without scrolling.** On phones, and at larger text sizes, it scrolls naturally. Never shrink type, clip content or trap scroll to force the fit.
- **Order:** the next step on a `.slab` tile in the course colour, with **Quick 5** joined beneath it; the exam countdown with today's count ("6 of 14 today") and the pacing chart; a strip of sections; then one quiet line with the credits and the Revision Kit link.
- **One solid colour block per screen.** The next step is the only `.slab` on Home; in setup, only the Revision Kit tile is.
- No "Your setup" card. Choices live in Settings.
- **Navigation is unchanged:** Home · Sections · Practise · Search.
- **Pacing chart.** One bar per day (per week beyond 45 days), from zero, with a dashed line at the daily goal. Free days are outlined in brass; days past the exam are `--bad`. A sentence says the same thing in words, so colour is never the only signal.

### 10.6 Settings sheet

- From 700 px, a 26.5rem sheet from the right edge, full height. On phones, a bottom sheet up to 88dvh. Same overlay, scrim, focus trap and Back behaviour as every other sheet (§5.5).
- **On top, live:** app colour, theme, text size, **Your plan** (scope, exam and pace, sync or backup, each with a Change button) and **Replay setup tour**.
- **Below:** sync and backup, study and shuffle, question types, install, about with credits, Classic layout, reset. These keep the drill-in pattern (§5.13).
- Changing one plan row opens that step alone, and **Done** returns to Settings.

### 10.7 Flashcard tilt

- **Pointer:** the card leans up to 7° towards the cursor and lifts 16 px, with a soft paper sheen under the pointer. It settles flat over 560 ms when the pointer leaves.
- **Touch:** the card leans up to 5° with the scroll and gives one small peek the first time it reaches the middle of the screen.
- The tilt sits on a wrapper *outside* the element that flips, so the two transforms never fight. Only cards on screen are observed.
- It is decoration on an accessible card: both faces stay readable by a screen reader, and flipping and rating work the same from the keyboard.
- **Off under `prefers-reduced-motion`,** together with the peek and the sheen. The flip becomes a cross-fade (§9.y).
- Flashcards only. Nothing else in the app tilts.

### 10.8 Credits

- People appear in three quiet places: the Cover byline and Home's last line (italic Literata), and a two-column list (name, role) in setup step 5 and Settings → About.
- The byline reads well with any mix: "Prof. X · notes with A, B & C", "Prof. X", or "Notes by A & B".
- "Built with Revision Kit" is one tile in setup and one small link on Home and in About. `attribution: false` removes all three.

### 10.9 Reduced motion

The shared block in §4 covers everything here: the jacket, folds, cues and bars change at once, and every end state is identical.

---

## Appendix A — token audit

Every custom property named in this document. "app.css" = present in the engine token/theme blocks (§1 lines and their dark-theme block); "§9" = listed above as a 3.6 addition/change.

| Token | Defined |
| --- | --- |
| `--bg` `--surface` `--surface2` `--surface3` `--ink` `--ink2` `--ink3` `--line` `--line2` `--course-acc` `--accent` `--accent-h` `--accent-ink` `--accent-soft` `--accent-line` `--good` `--good-bg` `--good-line` `--bad` `--bad-bg` `--bad-line` `--brass` `--brass-bg` `--brass-line` | app.css §1 (light + dark blocks) |
| `--r` `--r2` `--r3` | app.css §1 |
| `--shadow-pop` `--shadow-bar` | app.css §1 |
| `--ui` `--prose` `--mono` | app.css §1 |
| `--rail` `--ease` `--scale` `--d1` `--d2` `--d3` | app.css §1 (`--rail` value changed in §9.1) |
| `--tick` `--cross` | app.css §1 |
| `--f-d` `--f-s` `--f-new` `--f-old` `--f-warn` | app.css §1 |
| `--p` `--p2` `--rc` `--lc` | app.css `@property` + `.ring` locals (§1.8 documents them as element-scoped) |
| `--fold` `--jacket` `--ease-fold` | §1.7, added in 4.3; Cover, setup and tilt only |
| `--cream` `--cream2` `--crule` | §1.9, added in 4.3; element-scoped to the Cover and `.slab` tiles |
| `--rx` `--ry` `--lz` `--mx` `--my` `--sh` | §1.9, added in 4.3; element-scoped to the flashcard tilt |
| `--n` `--i` `--fab-shift` | set at runtime in `app.js`/`prototype JS` (§1.9) |
| `--course-acc` variants | per-course, `COURSE.theme.accent` |
| `--course-acc-ink` | runtime-set by `app.js` (line ~1047) from `COURSE.theme.accentInk`; not declared in app.css — listed here per the audit rule |
| `--accent-text` | runtime-set by `guardAccent()` in `app.js` when accent text needs a stronger mix (§1.2.1) |
| `--dw` `--cram-bar-h` | element-scoped, §9.y |
| — nothing else — | No other `--` token is named in this document. |


### §9 addendum — 4.1 exam events and icons
- **Exam events.** `U.events` list + `U.eventsOff`; next event = soonest today or later; none upcoming or dates off → no chip, no spine button, no Exam-hub line, no cover date, flat daily target. Settings → Exam dates: kind seg (Quiz / Midterm / Final / Other), optional name, date, optional chapter chips ("All chapters" default); upcoming sorted ascending, "Past" group dashed and in `--ink3`.
- **Icons.** Replaced in 4.3 by Phosphor Duotone (§1.10). Still true from 4.1: the Mock options cog and the Keep Stack / Grid switch collapse to icons below 700 px.

### 9.z New-layout polish pass 3
No new colours, fonts, gradients or theme tokens; every value below is an existing one.

- **Next card (Home).** No eyebrow above the title: marks sit top-right, the status is a dashed `.pill.st` at the start of the sub-line ("In progress · You were at …").
- **Muted text on tinted fills.** 11 px `--ink3` text measured 3.9:1 on `--accent-soft` in dark. Inside current/pressed tinted states (`.srow[aria-current]` count, `.door[aria-pressed]` sub-line, pressed chip counts) it uses `--ink2`.
- **Mock results.** One outcome per question: Right / Partly / Wrong / Skipped (Unmarked for written answers awaiting a mark). The four counts add up to the paper; filter tabs are All / Wrong / Skipped / Flagged. Scoring is untouched. Skipped rows use the neutral brass label, never the red Wrong. No "plenty to work with" line when nothing was answered.
- **Mock runner.** Previous / Next stay on one row at every width; the position is shown once in the bar and once on the card. Runner buttons and the flag are 2.75rem.
- **Toast on phones.** Wraps to two lines (`--r` corners) instead of clipping; on the cover it sits at the top so the coverage row and footer stay clear.
- **Cover.** The decorative tick row is drawn even before anything is marked (as §9.y says).
- **Sections map.** Section numbers share the chapter heading's left edge; marks share the count's right edge; row hover grows outward (negative margin) so text never shifts.
- **Keep grid.** Cards in a row share one height (the visible border follows the grid row).
- **Drawer head.** One quiet title, "Keep and mistakes"; the section title is not repeated. Mistake stems that end mid-sentence show a trailing "…".
- **Practise.** The queue strip is hidden when the queue is empty; the Continue door's sub-line reads "Pick up in order".
- **Phones.** Filter and Formulas chip rows fade their right edge; the Formulas header puts the back button above the title; touch targets for the filter-sheet tools, Settings Back, "Show all" and the flag are 2.75rem. The update bar puts its buttons under the message at ≤430 px.
- **Home foot.** With no section marks but answers recorded it reads "No sections marked yet · N questions answered."

## 12. Studio layout (engine 5.0)

One calm frame for every course. The course decides which modules exist; the layout never leaves a gap where one is missing.

### 12.1 Frame
- **Rail (from 720 px):** 72 px, `--bg`, one hairline. Course letter, then **Home, Sections, Practise**, a short rule, then the course's own modules in this order: **Flashcards, Papers, Written answers, Methods, Reference**. A module the course doesn't have is not shown. Search, theme and Settings sit at the foot. Icons only, 48 px targets, name and shortcut in a tooltip. Under 700 px of height the targets shrink to 40 px; if they still don't fit, the middle scrolls.
- **Current item:** an ink pill that glides. The leading edge lands in 200 ms, the trailing edge in 500 ms.
- **Phones:** a top bar (title, Search, Settings) and four tabs: Home, Sections, Practise, Reference. Other modules open from Practise. Both bars hide during a set or a mock, and Check / Next sit in a bar at the thumb.
- **Content:** at most 72rem, one left edge per page. Joined surfaces share a border and split with hairlines; cards never sit inside cards.

### 12.2 Pages
- **Home:** what to do next on the course colour, the last seven days against the goal with the plan ahead, and a map of every section (width = questions, fill = answered). The outlined block is where the student is: 2 px clear of its fill, 8 px between blocks.
- **Sections:** a ledger by chapter. A bar's length is the size of the section, its fill is what has been answered.
- **Reading:** contents on the left (`[` hides it), one column of text, this page's parts and one card at a time on the right from 1240 px.
- **Practise:** the next set, four counts that each start a set, a mock, then a tile for each study module.
- **A set:** one question at a time. Its table or figure sits beside it on wide screens. The strip shows every question and its result.
- **Settings:** a centred window, 860 × 640 at most, with its own side menu showing live values (§5.13). Phones drill in from a list.

### 12.3 Rules
- One filled button per view. Selected states never change weight or size.
- Each fact appears once per page. No metadata chained with dots, no eyebrow labels, no decorative icons.
- Section and group headings carry a small duotone icon with a warm back layer; page titles don't.
- **Motion:** `cubic-bezier(.22,1,.36,1)`. Rows arrive 20 ms apart, eight at most. Search grows from its button. Ordered rows slide past each other (220 ms). A wrong answer shakes once, dying away: 16, 12, 8, 5, 2 px over 500 ms. All of it is off under reduced motion.
- Every state has words: no exam date, exam passed, tomorrow, today, too little time, nothing due, all done, no results, offline.

## 13. Pictures, equations and calmer pages (engine 5.2)

### 13.1 Equations
- **Typeface:** `--math` = STIX Two Text. Single-letter variables are italic; abbreviations (TR, MC) and words are upright; numbers use lining figures.
- `÷` between short terms becomes a stacked fraction. Deeper nesting stays on one line. The original characters stay in the text for search and screen readers.
- A long line breaks before a sign and indents 1.2em. It is never cut off or scrolled.
- Sizes: 1.375rem on a formula plate, 1.125rem beside a method step, 1.18em inside notes.

### 13.2 Pictures (`.pic-*`)
Drawn by `scripts/pictokit.py`. The styles are in both stylesheets, because previews and Classic use `app.css`.

| Part | Style |
| --- | --- |
| Numbers | Literata 600, 28 px (30 wide) |
| Heads | Literata 600, 16 px (17.5 wide) |
| Text | Archivo 400, 13.5 px (15 wide), `--ink2` |
| Labels | Archivo 600, 12.5 px (14 wide) |
| Icons | Phosphor Duotone: outline in `--ink`, back layer in the tone at 50% (35% when neutral) |
| Panels | Tone background, no border, radius 14 to 16 |
| Marks to scale | People, discs, blocks and arrows in the solid tone; people left out in `--ink3` at 30% |

Five tones only: neutral, accent, good, bad, brass. Every tone also has a word or a sign beside it.

### 13.3 Charts
Curves are 3 px, area fills 22 to 26%, labels 11.5 px in Archivo with tabular numbers. No mono type in figures.

### 13.4 Scope and pace
- A chapter left out appears in one place: a closed group at the end of Sections and of Contents. Home adds one line with a link to change it.
- Auto-pace divides what is left by the days before the exam, not counting the day before it. The chart never draws a day after the exam.
- No goal is a normal choice: no bars, no target line, only today's count.
- Say what is possible. Never tell students they are late, behind or out of time.

### 13.5 Loading
`app.js` writes the Classic shell hidden when the Studio layout is on its way, and reveals it only if `labs.js` never arrives.

## 14. After the first visual review (engine 5.3)

- **Numbers agree everywhere.** The finish day on Home, in setup and in Settings comes from the same sum: questions left divided by the daily goal. Nothing is planned after it.
- **The last two days** have no goal, no chart, no map and no Quick 5. One action, one calm sentence, three traps.
- **Red means wrong, and only that.** A row that moved, a trap and a warning are not red.
- **After an answer, the right one is on the page**, whole and in place: the word in its gap, the rows in order, the amount with its unit where people write it.
- **Judging comes after seeing.** A card is turned before it is rated, and marking points come after writing.
- **One bar length** in the Sections list. The count beside it gives the size.
- **Small groups share one grid**, with the chapter on each card, so a page is never a narrow strip.
- **Menus** draw their own arrow with the same margin as the text. Dialogs dim the scrollbar strip too.
- **A list that scrolls fades at its end.**
- The rules reviewers use are in `references/visual-review.md`. The side menu on computers stays icons only, with names on hover and focus.

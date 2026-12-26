# course.js reference

Everything about a subject lives in `course/course.js` as one object: `window.COURSE = { … }`.
The engine (`engine/`) never changes between subjects.

If something in the content is wrong (unknown chapter, bad answer index, missing exhibit…), the app shows a red banner at the top listing the problems, and the console lists them all. Fix them rather than hiding them; `showIssues: false` hides the banner.

---

## Course settings

| Field | Required | Notes |
|---|---|---|
| `id` | yes | Short, lowercase, unique per subject (e.g. `econ101`). Progress and sync are stored under it. **Never change it after people start using the app.** |
| `code` | yes | Shown in the sidebar, e.g. `ECON101`. |
| `title` | yes | Full course name. |
| `shortTitle` | no | Shorter name for the sidebar and phone header. |
| `subtitle` | no | One line describing the course. Shown under the title on the Classic Overview. |
| `term` | no | Small label beside the course code: programme, term or year. The lecturer goes in `credits`, not here. |
| `credits` | no | Who the material comes from: `{ lecturer, contributors, note }`. See [credits](#credits-and-attribution). |
| `attribution` | no | `true` by default: shows a small "Built with Revision Kit" link. Set the boolean `false` to hide it. |
| `updated` | no | Date and time of the build (`YYYY-MM-DD HH:MM`), shown in Settings. Written by `scripts/stamp.py`; never set it by hand. |
| `build` | no | Short code that changes only when the content changes, shown in Settings. Written by `scripts/stamp.py`. |
| `theme` (`theme.accent`) | no | One hex colour per subject (`theme: { accent: "#..." }`). The Cover, buttons, links, the active nav item and figure highlights derive from it. Use the same colour for `make_icons.py`. It is the **Course colour** swatch, selected by default; a student can switch to one of six calm colours on their own device (`U.accent`, below). |
| `theme.accentInk` | no | Text colour on accent-filled buttons in the light theme. Leave it out unless the default cream (`#FFFDF8`) is hard to read on your accent. Ignored while a student uses one of the six calm colours. |
| `sources` | no | The source categories questions can come from (see below). |
| `defaultOrigin` | no | Source id for questions with no `origin`. |
| `tour` | no | `false` turns off the first-visit experience: the full-screen Cover and five-step setup, and the guided tour in Classic. Students then land straight on Home and can still open it from Settings → Replay setup tour. |
| `layout` | no | Set `"classic"` to keep a course on the old Classic layout. `?classic=1` opens it once. Omit on all new courses. |
| `labs` | no | Legacy 3.x flag (ignored since 4.0; replaced by `layout: "classic"`). |
| `exam` | no | `{ id: "final-2027-01-18", label: "Final", date: "2027-01-18", time: "6:30 PM – 8:00 PM", chapters: ["ch5", "ch13"] }`. `exam.date` must be `YYYY-MM-DD`; `exam.label` names the exam (`"12 days to the final"`); optional `exam.time` is a short plain-text time shown beside the date; optional `exam.chapters` limits the seeded event to those chapter ids (`null` = all active chapters). On a brand-new device this becomes the first **exam event** (`U.events`). When a course sets an explicit `exam.id` for an upcoming exam, devices that have not yet seen that `exam.id` (recorded in `U.seenExamIds`) receive it automatically too — so adding a final exam mid-semester reaches existing students without overwriting edits or bringing back an event they deleted. From then on events live on the device in `U.events = [{ id, kind: "quiz"\|"midterm"\|"final"\|"other", label, date: "YYYY-MM-DD", time?, chapters: [chapterId]\|null }]` and `U.eventsOff`. The soonest event today or later is the *next event*: it drives the countdown, the auto-paced daily goal, the mock's default chapters, and Home's next step. Leave `date: ""` (or omit `exam`) for no starting event. |
| `mock` | no | Defaults for the mock-exam form: `{ n: 30, time: "auto", written: false, perQuestion: 1.2 }`. `n` can be a number or `"all"`. `time` is `"auto"`, `"custom"` or `"none"`. `mock.perQuestion` is the suggested minutes per question. |
| `sync` | no | `{ endpoint: "engine/sync.php" }` turns on code sync when hosted. `sync.endpoint: false` hides it. |
| `chapterWord` | no | `"Ch"` by default. Use `"Lecture"`, `"Unit"`, `"Week"`… |
| `cardsLabel` / `cardsShort` | no | Rename "Key ideas" / "Ideas" (e.g. "Formulas"). |
| `cardKinds` | no | Map of extra flashcard `kind` id → display label (e.g. `{ case: "Case" }`). |
| `howto` | no | HTML for the "How to use this" card. A sensible default is used otherwise. |
| `essayMinutes` | no | Default essay timer (15). |
| `figures` | no | Folder for images, default `course/figures/`. |
| `showIssues` | no | Set `false` to hide the red content-problems banner in the app (`check_course.py` still reports them). |

## credits and attribution

```js
credits: {
  lecturer: { name: "Prof. Elena Vance", role: "Course lectures" },
  contributors: [
    { name: "Samira P.", role: "Class notes · Sessions 1–6" },
    { name: "David C.", role: "Past-paper transcription" }
  ],
  note: "Compiled for private revision."
},
attribution: true
```

| Field | Notes |
|---|---|
| `credits.lecturer` | `{ name, role }`. `name` is required when the object is present; `role` is optional. |
| `credits.contributors` | An array of `{ name, role }`, in the order to show them. No duplicates. |
| `credits.note` | Optional one-line note under the list. Nothing is shown when it is missing. |
| `attribution` | A real boolean, not the string `"false"`. `false` hides the Revision Kit link; the licence notices inside the engine files stay. |

- Every part is optional, and so is `credits` itself. The Cover, the last setup step, Home and Settings → About show whatever is there.
- Names and roles are plain text: no HTML, email addresses or phone numbers.
- **Ask before naming anyone.** Everyone with the link can read these names. Use the names as written in the material, and offer "first names" or "none".
- Keep names out of `term`, section footers, the page title and the link-preview tags.

## Settings that belong to the student (never in `course.js`)

These live in the browser under `rev:<id>:ui` (`U`), separately for each course. You don't write them; they are listed so you know what a student can change.

| Setting | Value | What it does |
|---|---|---|
| `U.setup` | `{ v: 1, done: true, step: 5 }` | Whether the Cover and setup are finished, and the step to resume at (`0` is the Cover). Students who already have progress count as done. |
| `U.accent` | `"#0F5E56"` Pine, `"#2B4C7E"` Oxford, `"#9A4A32"` Terracotta, `"#6B3E5E"` Fig, `"#3F623B"` Moss, `"#3F5568"` Slate | The app colour the student chose. Not set means the course's `theme.accent`. |
| `U.dailyGoal` | `{ mode: "auto" \| "light" \| "sprint" \| "custom", n: 20 }` | Questions a day. `auto` spreads the unsolved questions over the days to the next exam event, `light` is 10, `sprint` is 35, `custom` uses `n` (5–100). Not set means `auto`. |
| `U.events`, `U.eventsOff` | see `exam` above | The student's exam dates, and the "No exam dates" switch. |
| `U.off`, `U.offT`, `U.offS`, `U.defOffSig`, `U.seenExamIds` | arrays / string | Chapters, question types and sources switched **off**, plus internal signatures tracking which `chapters[].defaultOff` set and `exam.id` announcements have already been applied on this device so student overrides stay respected. |

**Settings stay on the device.** Sync codes carry progress only. A backup file (Settings → Sync & backup) carries progress *and* settings, so it is the way to move them to another device. The sync code itself is never written into a backup.

## chapters

```js
chapters: [
  { id: "ch1", n: "1", title: "Ten Principles of Economics", short: "Ten principles", src: "Lecture 1 slides" }
]
```
`id` is what questions, cards and notes point to. `n` is the label you see ("1", "4", "W3"…). The order of this list is the order everywhere.

Optional per chapter: `src` (where the chapter comes from, shown under the notes title), `pages` (e.g. `"pp. 2–20"` or `"43 slides"`, shown in Settings and the notes header), and `defaultOff: true` (starts this chapter switched **off** by default for all users—both in Setup step 1 and on existing devices when newly marked `defaultOff`—while keeping it readable and allowing any student to turn it back on). Always keep at least one chapter without `defaultOff`.

## sections (optional, but worth it)

```js
sections: [
  { id: "4-4", ch: "ch4", title: "Supply and demand together",
    lede: "How a market settles on one price…",
    beats: [{ id: "b-4-4-1", title: "Where the curves meet" }],
    checks: ["ch4-sl01", "ch4-a02"],
    minutes: 9 }
]
```
A question with `sec: "4-4"` gets a **"Notes: Supply and demand together →"** link after it's answered. The link jumps to the heading `<h3 id="s-4-4">` in that chapter's notes. The id is `s-` + the section id.

The fields after `title` are written by `scripts/build_course.py` from the notes markup (a hand-written `course.js` may set them directly):

- `lede`: the section's opening line, from `<p class="lede">`; at most 30 words.
- `beats`: the `<h4 id="b-<section>-<n>">` headings in order, as `{ id, title }`. Content before the first `<h4>` is the section intro (beat 0).
- `checks`: the question ids placed by `<!--check:id-->`, in reading order; 3–5 per section.
- `minutes`: reading time, estimated at 200 words a minute plus one minute per check, rounded up.
- `kind`: set `kind: "class"` on the section in `course.yaml`, or put `data-kind="class"` on its heading, for a class-notes section that covers a genuinely new topic and was not folded into another: `<h3 id="s-4-9" data-kind="class">Pricing case from Session 6</h3>`. The Sections map lists it in the class-notes band. Always say it explicitly; don't rely on the title. (Older titles such as "From class: …" or "From session 3: …" are still recognised. Any other title that starts with "From", like "From costs to profit", is an ordinary section.)
- `merged`: section ids folded into this one. The build removes them from `sections`, moves their questions (and retags their cards and formulas) to this section, and writes `secAlias` below.

`C.secAlias` maps a folded-in section id to the one that absorbed it, e.g. `{ "4-7": "4-4" }`. The engine follows it in notes links, the section filter and `#notes/` hashes, so old links keep working. Never delete or rename a question id when folding.

## notes

```js
notes: { ch1: `…html…`, ch4: `…html…` }
```
Plain HTML in a template string. Every `<h3>` becomes a chip in the chapter's table of contents and an entry in search. Building blocks that are already styled:

```html
<h3 id="s-4-2">Demand <span class="ref">§4-2</span></h3>
<h4>Sub-heading</h4>
<div class="callout"><span class="lbl">Key idea</span>…</div>
<div class="callout trap"><span class="lbl">Exam trap</span>…</div>
<div class="callout tip"><span class="lbl">Memory hook</span>…</div>
<div class="formula">GDP = C + I + G + NX</div>
<table>…</table>
<figure class="fig"><div class="fig-scroll"><svg>…</svg></div><figcaption><span class="fn">Figure 4.3</span>What to notice…</figcaption></figure>   (generated by figkit.figure(); or <img src="course/figures/x.png"> inside the figure)
<p class="note">small grey aside</p>
```
Diagrams sit on a white panel, so black-on-white images and SVGs look right in dark mode too.

Two-layout figures: `<figure class="fig has-n"><div class="fig-scroll"><svg class="fig-w">…</svg><svg class="fig-n">…</svg></div><figcaption>…</figcaption></figure>`. `fig-w` is the wide drawing, `fig-n` a phone drawing about 340 wide. Below 700 px the page shows `fig-n`; the full-screen viewer shows `fig-n` on an upright phone and `fig-w` sideways or on wide screens. `figkit.figure(wide, num, caption, narrow=…)` (or `@fig_pair` / the responsive builders in `figkit.py`) writes this markup.

### The section model markup

The build reads five marks inside a section; they are plain HTML, so authors keep editing the notes as usual:

| Mark | Example | What the build does |
| --- | --- | --- |
| Lede | `<p class="lede">How to predict what happens…</p>` | `sections[].lede` (the first paragraph of the section) |
| Beat | `<h4 id="b-4-4-1">Where the curves meet</h4>` | Adds `{ id, title }` to `sections[].beats`, in order |
| Inline check | `<!--check:ch4-sl01-->` | Replaces it with `<div class="qcheck" data-q="ch4-sl01"></div>`, adds the id to `sections[].checks`, and sets `q.beat` to the enclosing beat; other questions get an inferred `q.beat` when one beat clearly matches |
| Prediction prompt | `<details class="try"><summary>Predict: …</summary><div>…</div></details>` | Passed through; the engine hides the answer until the reader opens it |
| Sources footer | `<footer class="src">Slides 54–63 · Session 5</footer>` | Passed through; shown quietly at the end of the section |

A check placeholder must sit directly after a paragraph, list, table, figure or `details.try`, after the beat that teaches it — not all at the end. The build fails if the question id does not exist or belongs to another section (after merges). Class-notes material folded into a section is tagged inline: `<span class="src">Session 5</span>`.

## cards (Key ideas)

```js
cards: [ { id: "k-ch1-01", ch: "ch1", kind: "term", front: "Opportunity cost", back: "The next-best alternative given up." } ]
```
- `id`: **Required, unique, stable.** Write it yourself on every card. Progress (`P.cards`) is keyed by it. Convention: `k-<ch>-<NN>` (e.g. `k-ch1-01`). `check_course.py` fails on missing or duplicate card IDs. For a course students already use, append new ids after the highest one, never reuse a retired id, and run `check_course.py … --strict --baseline <live course.js>`: it compares the new build with the live one and fails on ids that disappeared, answers that changed and card ids that now hold another card. Allow a deliberate change by name with `--allow-remove ID`, `--allow-answer-fix ID` or `--allow-card-change ID`.
- `aliases`: Optional array of previous card IDs (e.g. legacy text-hash IDs) migrated automatically by the engine so renaming or renumbering cards preserves student progress.
- `ch`, `front`, `back`: Required chapter id and HTML front/back text.
- `kind`: Optional: `term`, `formula`, `rule`, `trap`, `compare`, `example` (add custom labels via `cardKinds: { case: "Case" }`).
- `sec`: Required once the course has `sections`. The section this card belongs to; Keep shows it there, and it counts towards that section's Solid mark. A folded-in section must use the absorbing section's id (the build retags cards listed under `merged`).

## sources

```js
sources: [
  { id: "bank",   label: "Question bank",  short: "Bank",   desc: "Publisher test bank" },
  { id: "slides", label: "Lecture slides", short: "Slides" },
  { id: "notes",  label: "Class notes",    short: "Notes",  desc: "A colleague's minutes" },
  { id: "past",   label: "Past papers",    short: "Past" },
  { id: "ai",     label: "AI-suggested",   short: "AI",     desc: "Written by the AI from the course material" }
]
```
Those five ids get their own colours. Add more if needed; unknown ids still work, just with a neutral pill. Leave `sources` out to use this default list.

## exhibits

Figures and tables that questions refer to. One exhibit can serve many questions.

```js
exhibits: {
  "ch4-figure-4-1": { label: "Figure 4-1", img: "ch4-figure-4-1.png", alt: "Demand curve with points A and B" },
  "ch2-table-10-4": { label: "Table 10-4", html: "<p>Intro text…</p><table class='xt'>…</table>" }
}
```
`img` (file in `course/figures/`), `html`, or both (`html` shows above the image; `after` shows below it). Images get an Enlarge button.

---

## questions

Fields every question can have:

| Field | Notes |
|---|---|
| `id` | **Required, unique, stable.** Progress is keyed by it. Convention: `ch4-tb043` (test bank), `ch4-sl01` (slides), `ch4-a05` (authored). |
| `ch` | **Required.** A chapter id. |
| `type` | `mcq` (default), `tf`, `multi`, `num`, `cloze`, `match`, `order`, `short`, `essay`. |
| `stem` | **Required.** HTML. |
| `ex` | Exhibit id, or an array of ids, shown above the stem. |
| `sec` | Section id → notes link. The engine follows `C.secAlias`, so a folded-in section's old id still lands. |
| `beat` | Set by the build. Inline checks get the enclosing beat id (`b-4-4-1`; unset for a check in the section intro). Every other question with a `sec` gets the best-matching beat of its section, inferred from term overlap between the question (stem, correct option, `why`) and each beat (title weighted higher, then prose); it is assigned only when one beat clearly wins (≥ 1.3× the runner-up), otherwise left unset. A beat set by an inline check is never overwritten. The new layout's "Show me in the notes" peek uses it; with no `beat` it shows the section only. Don't set it by hand. |
| `diff` | `1` Easy · `2` Medium · `3` Hard. Drives the Difficulty filter and a 1–3 dot meter on the card. |
| `why` | Explanation shown after answering (HTML). |
| `steps` | Optional hint ladder for any question type: an array of HTML strings, revealed one at a time by **Show a step (1 of N)** before the student checks. Never graded and never stored. After checking, or after **Show solution**, the whole list appears as **Step by step** above `work`. Hidden while a timed mock is running. |
| `whyBy` | Set `"ai"` when the explanation was written by AI (shows `"Explanation written by AI, checked against the slides"`), or `"teacher"` / omit for teacher-written explanations. |
| `dup` | Id of the original question this one duplicates. Shows `"Duplicate of Q…"` with a link to the original; left out of mock exams unless the student turns off `"Skip duplicate questions"`. |
| `fixed` | Set `true` to keep option order fixed even when `"Shuffle answer options"` is turned on (use for `"All of the above"` / `"Both A and B"`). |
| `origin` | **Strongly recommended.** Source id: `bank`, `slides`, `notes`, `past`, `ai`… (must exist in `sources`). Settings lets people switch a source off and shows counts per source. |
| `ref` | **Strongly recommended.** `{ file, page, item, note }`: the exact file (path relative to the course folder), page or slide (`"41"`, `"30–31"`), item (`"Q12"`, `"MCQ 3"`) and an optional note (`ref.file`, `ref.page`, `ref.item`, `ref.note`). Shown under every question as the Source line, so a wrong or confusing question can be traced. For `ai` questions, `ref` says what the question is *based on*. |
| `src` | Legacy plain-string source fallback shown only when `ref` is omitted. Prefer `ref`. |
| `noPairWith` | Optional array of question ids that must not appear in the same random mock as this one, e.g. `["ch4-a12"]`, because one gives away the other's answer. Works in both directions, so set it on one of the two. Past papers keep every question. |
| `skill` | Free label, e.g. `"Definition"`, `"Interpretation"`, `"Application"`, `"Analysis"`. Becomes a Skill filter chip when 2+ values exist. |

### mcq — one right answer
```js
{ id:"ch1-a01", ch:"ch1", type:"mcq", stem:"…", o:["…","…","…","…"], a:2,
  ox:["why A is wrong", "…", "why C is right", "…"] }
```
- `o`: array of option strings (HTML).
- `a`: **0-based index** of the right option (`0` = A).
- `ox`: optional array of per-option explanations matching `o`.

### tf
```js
{ type:"tf", stem:"…", a:false }
```
- `a`: boolean `true` or `false` (no `o` needed).

### multi — select all that apply
```js
{ type:"multi", stem:"…", o:["…","…","…","…"], a:[0,2] }
```
Graded all-or-nothing. `o` is the option list, `a` is an array of 0-based right indices, and optional `ox` gives per-option notes.

### num — calculation, one or more answer boxes
```js
{ type:"num", stem:"…",
  parts:[ { label:"Real GDP", a:240, unit:"$" },
          { label:"Growth", a:20, unit:"%", tol:0.1 } ],
  steps:["Subtract the base-year value.", "Divide by the base-year value and multiply by 100."],
  work:"Step-by-step working (HTML)" }
```
Accepts `1,200`, `$5`, `12%`, `(32)` and `-32`. Default tolerance is ±1% of the answer. Set `tol` for exact work. `show:"…"` changes how the correct value is displayed. **Partly right = half credit when at least half the boxes are right** (2 of 3, 3 of 5); below that it scores 0. After checking, each box shows ✓ or ✗ with its correct value and unit, and the answer line lists `label: value unit` pairs. Uses `parts` (or single-box `a` + optional `unit`/`tol`), optional `steps` and optional `work` HTML.

### cloze — fill in the blanks
```js
{ type:"cloze", stem:"GDP is the {{1}} value of all {{2}} goods…", a:[["market"],["final"]] }
```
Each blank `{{1}}`, `{{2}}`… takes a list of accepted answers in `a` (case and punctuation ignored).

### match
```js
{ type:"match", stem:"Match…", pairs:[["Left 1","Right 1"],["Left 2","Right 2"]] }
```
Write `pairs` correctly; the app shuffles the right-hand side. Half credit when at least half are right.

### order
```js
{ type:"order", stem:"Put in order…", items:["first","second","third"] }
```
Write `items` in the correct order; the app shuffles them.

### short / essay — self-marked
```js
{ type:"essay", minutes:20, stem:"…",
  plan:"Define → apply → evaluate → conclude",   // optional hint shown before answering
  model:"<p>Model answer…</p>",
  points:["Point the marker looks for", "…"],    // checklist shown with the model
  why:"Optional extra commentary" }
```
- `plan`: optional hint shown before revealing the answer.
- `model`: **required** HTML model answer.
- `points`: optional checklist items shown below `model`.
- `minutes`: optional essay timer override (defaults to `essayMinutes`).

You write (or just think), reveal the model answer, then mark yourself **Got it / Partly / Missed it**. Essays get a timer button. In mock exams written questions are optional and marked at the end.

---

## search (optional)

```js
searchAliases: { mc: ["marginal cost"], nx: ["net exports"] },
searchTests: [ { q: "MC", expect: "Marginal cost" }, { q: "shortages", expect: "shortage" } ]
```
Search matches whole words with plural/verb endings ("shortages" finds "shortage"), ranks rare words and focused passages higher, groups results, and forgives one typo when nothing matches exactly. Pairs written like `marginal cost (MC)` in notes or cards are picked up automatically; `searchAliases` adds the rest. `searchTests` is not shown in the app: `scripts/search_check.py <app>` runs each query through the real search and fails if no top-3 result title contains `expect`.

## Optional sections

Each gets its own item in the side menu and a tile in the **Practise** hub, only when it is defined: `papers.items`, `essay.prompts`, `frameworks.items`, and Reference for `formulas.items` with `formulas.groups` and `formulas.symbols`. Include one only when the material supports it (see SKILL.md, phase 2). All four can take a `label` to rename the section (`papers.label`, `formulas.label`, `frameworks.label`, `essay.label`) and an `intro` line.

### papers: past papers and quizzes
```js
papers: { label: "Past papers", items: [
  { id: "q1a", group: "Quiz 1", title: "Model A", by: "Dr. X", date: "17 Jul 2026", minutes: 45, marks: 20,
    note: "Covers Topics 1–5 only.", qs: ["q1a-01", "q1a-02", …] }
]}
```
The questions themselves go in `questions[]` like any other (usually `origin: "past"`, with `ref` to the paper's file and page), in the paper's order. The tab lists papers by `group` with progress; a paper opens with its details, a coverage `note`, **Sit it timed** (a mock exam of exactly those questions, `minutes` long), **Check all answered** and **Reset this paper**.

### formulas: decoded formulas and a symbol drill
```js
formulas: { groups: [ { id: "rates", title: "Rates of change" } ],
  items: [ { id: "pct", ch: "ch2", sec: "2-3", group: "rates", name: "Percentage change",
    f: "%Δ = (new − old) ÷ old × 100", say: "The change as a share of where you started.",
    symbols: [["Δ", "change"], ["old", "the starting value"]], when: "Any growth or inflation question.",
    example: "200 → 250: 50 ÷ 200 = <b>25%</b>", trap: "Dividing by the new value.", ref: { file: "…", page: "6" } } ],
  symbols: [ { sym: "Δ", name: "delta", means: "change in", note: "" } ] }
```
Three views: **Formulas** (each one with its symbols, when to use it, a worked example and the trap), **Symbols** (find a symbol, or hide meanings and reveal one at a time as a drill), **Cram sheet** (name → formula table). Formula cards in `cards[]` can stay; this section is the deeper version. `sec` is required once the course has `sections`; the build retags items listed under a section's `merged`.

### frameworks: named models, one page each
```js
frameworks: { label: "Rules & theories", items: [
  { id: "bcg", ch: "ch6", title: "BCG matrix", summary: "Market growth × relative share → four cells.",
    cue: "“cash cow”, “question mark”, “portfolio”", body: "<p>…</p><!-- figures allowed -->", ref: { … } } ] }
```
An index, a page per framework (with previous/next) and a **cram sheet** of cue → framework. Use it for subjects built on models and matrices (strategy, marketing, HR). Bodies take the same HTML and figures as notes.

### essay: essay preparation
```js
essay: { minutes: 20,
  blueprint: [ { t: "Decode the verb", d: "…" } ],          // the answer method, as numbered steps
  verbs:     [ { verb: "Discuss", means: "…", how: "…" } ],
  prompts:   [ { id: "e1", ch: "ch2", prompt: "…", plan: "…", points: ["…"], ex: "exhibit id, when the question needs a table or chart", minutes: 20, ref: {…} },
               { id: "x1", kind: "cross", prompt: "…", plan: "…" } ],
  mistakes:  [ { t: "Listing without applying", d: "…" } ],
  routine:   [ { t: "Read all prompts first (3 min)" } ],
  rubric:    [ { level: "Full", d: "…" }, { level: "Partial", d: "…" }, { level: "None", d: "…" } ] }
```
Tabs for each part that exists. Prompts are grouped by chapter, then cross-chapter; each reveals its plan and checklist and is self-marked **Full / Partial / None**. **Drill** picks a prompt not yet marked Full, with a timer and a writing box. Marks sync like answers. Essay questions in `questions[]` still work in Practice and mock exams; this section is for preparing the method.

## How progress works (so content edits don't break it)

* Each question remembers its last answer, result and a level: **New → Shaky → Solid**.
  Correct without "Not sure?" → Solid (or up a level). Wrong, partly right, or a lucky guess → Shaky.
* **Practise** offers a mixed set (some mistakes, some due, then new ones from where the student is reading) and four sets of its own: Mistakes and guesses, Sections that need work, Due for review, Not seen yet. Old links such as `#revisit`, `#practice`, `#keys` and `#s/2-4` still open the right page.
* Editing a question's text keeps its progress. Changing its **id** starts it fresh. Deleting a question just drops it.
* **Section marks are derived, never stored.** **Seen** = `P.seen[<sec>]` (set by "Done reading" or by answering every check in the section); **Checked** = every check in `sections[].checks` answered; **Solid** = every check Solid and every card tagged to the section rated "Knew it". `P.seen` syncs between devices and is cleared when it is older than `resetAt`.
* Progress lives in the browser (`localStorage`, key `rev:<id>:progress`). Per-device preferences live in `rev:<id>:ui` (`U`), including `U.classic` (`true`/`false`/`null` — set by Settings → **Classic layout**; legacy `U.labs === true` migrates to `U.classic = false` cleanly). Sync carries progress only; a backup file carries progress and settings.

---

## Building from a source folder (`scripts/build_course.py`)

Instead of maintaining a single generated `course/course.js` by hand, store sources in a `course-src/` folder beside the app and run, from the kit's root folder:

```
python3 scripts/build_course.py ../ECON101/course-src ../ECON101/app --tz UTC
```

Standard `course-src/` layout (the folder name is up to you; the script takes the path):

* `course.yaml` (or `course.json`) — top-level course settings, `credits`, `sources`, `chapters`, `sections`, and an optional `pipeline:` section (`scope`, `originRank`, `whyTypes`, `bankPdf`, `exhibitsReport`, `figures`).
* `notes/<ch>.html` — chapter HTML notes with `<!--fig:id-->` placeholders.
* `figures/*.py` or `figs*.py` — figure modules using `figkit.py` and `pictokit.py` (`@fig_pair` / `@fig` / `FIGS` + `FIGS_N`).
* `cards.json` and `questions/*.json` (or an `authored.py` module exporting `CARDS`, `Q`, and optional `origin_of`), plus optional `formulas.json` / `formulas_*.py`, `papers.json`, `frameworks.json`, `essay.json`, `search.json`.
* `bank/<name>/questions.json` + `exhibits.json`, one folder per bank as `scripts/import_bank.py` writes it, and `why/*.json`. The older flat layout still works: `bank/*.json` + `bank/*_refs.json`, or `bank.json` + `bank_refs.json`, with one `exhibits.json`. Each `why` entry is `{ why, sec, dup, doubt }`, keyed by question id; use the optional doubt note when an answer key looks wrong.
* `verify/*.py` — saved calculation checks, one script per chapter or paper. The build runs them first and stops before writing anything if one fails (`references/procedural.md`). A file whose name starts with `_` is a shared helper and isn't run.

Four more files in this folder are **for the agent only**. They never become course fields and never reach the app:

* `sources.json` — the ledger of source files: hash, pages, chapter, status and the page ranges already used (`references/extraction.md`). The build checks it and prints the coverage. It is not the `sources` list of question origins.
* `lecturer.md` — the Lecturer Brief: notation, rounding, phrases, traps and known slide errors (`SKILL.md`, phase 1).
* `digests/<ch>.md` — page-referenced reading notes for large decks (`references/chunking.md`).
* `review_log.json` — written by the build when there is something to look at: dropped questions, doubted answer keys, and duplicates whose keys disagree. Read it after every build.

Add `strictCardIds: true` to `course.yaml` (or pass `--require-card-ids`) to fail the build when a card has no `id`. Do it on every new course.

`build_course.py` merges `why/*.json` (`whyBy: "ai"`), strips bank metadata tags (`ANS:`/`PTS:`/`DIF:`/…), rejoins split PDF hyphenations, drops empty-option MCQs, tags duplicate MCQs (`dup`), keeps every card `id` you wrote and gives a card without one the next free `k-<ch>-<NN>` as a fallback (with FNV-1a `aliases`), filters and cleans `exhibits`, injects numbered figures, parses the section model (lede, beats, `<!--check:-->` placeholders, `minutes`, `kind`, `merged` → `secAlias`), stamps the app, and runs the `verify/` scripts and `check_course.py --strict`, and says whether the visual review has passed (`verification/look.json`).

`check_course.py` enforces the section model when the course has `sections`: every card and formula has a valid `sec`; every check exists and belongs to its section; sections with questions carry 1–5 checks; beat ids are `b-<sec>-<n>` and unique; a `qcheck` sits directly after a paragraph, list, table, figure or `details.try`. It warns about over-long sections (450 words) or beats (200), two figures in a row, a beat with both a table and a figure, source chatter in the body, a lede over 30 words, and sections with no illustration. A pictokit picture may share a beat with a table.

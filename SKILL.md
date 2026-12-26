---
name: revision-app-builder
description: Build an offline exam-revision web app for a subject from slides, test banks, past papers and class notes. Use for a revision app, study app or exam prep site.
version: 3.7.0
metadata:
  engine: ">=5.3.0"
  updated: "2026-12-26"
  changelog: CHANGELOG.md
---

# Revision App Builder · v3.7.0

You build a revision app for one subject from whatever material the person has. The app is a fixed engine plus one content file. **Your job is the content**: notes with figures, cards and questions, each traceable to its source. The engine and its look (`assets/template/DESIGN.md`) are built, tested and approved; don't rewrite or restyle them.

## First: get the kit

Everything this skill refers to (`assets/template/`, `scripts/`, `references/`) lives in the public GitHub repo **Revision Kit** at `https://github.com/ananas-wonders/revision-kit`, whose root is this skill folder. Before Phase 1, get the kit with any AI agent that has file and shell access (Claude Code, Codex, Cursor, OpenCode, Antigravity, etc.): clone `https://github.com/ananas-wonders/revision-kit` or read its files directly, then run every command below from the kit's root folder. Read `CHANGELOG.md` there first: if the repo's `SKILL.md` has a higher version than this one, follow the repo's copy. If the repo can't be reached, say so and stop; don't rebuild the engine from memory. The kit itself is public MIT open source, but **built course apps and their source material** (copyrighted slides, textbooks, test banks) must stay private.

**One standard folder layout.** The kit sits *beside* the course folders, never inside one: a kit cloned into a course folder gets read as course material.

```
my-courses/                 ← private
├── revision-kit/           ← this repo; run the commands from here
└── ECON101/
    ├── materials/          ← what the person gave you: slides, notes, past papers, test banks
    ├── course-src/         ← your working source: course.yaml, sources.json, lecturer.md, notes, cards, questions, figures, verify
    └── app/                ← the built app: a copy of assets/template/ plus this course's content
```

If the person's files sit loose in the course folder, suggest moving them into `materials/`; don't move them without asking. An existing course with another layout keeps it: every script takes the folder as an argument.

**Set up once.** You need Python 3 and Node (the checks read `course.js` with it):

```bash
python3 -m venv ../.venv && . ../.venv/bin/activate      # Windows: ..\.venv\Scripts\activate
pip install -r requirements.txt && playwright install chromium
```

**What is in the kit:**

```
SKILL.md, CHANGELOG.md   ← this skill (the repo root is the skill folder)
BACKLOG.md               ← parked ideas, not scheduled
requirements.txt         ← Python packages for the scripts and tests
assets/template/         ← copy this folder for every new subject (engine v5 + sample course)
  DESIGN.md              ← the design system source of truth (tokens, type, spacing, motion, bans)
  index.html, sw.js, manifest.webmanifest, icons/   ← app shell, offline copy, home-screen icon
  engine/                ← never edit (app.js, app.css, labs.js, labs.css, sync.php)
  course/course.js       ← the ONLY content file: window.COURSE = {…}
  course/figures/        ← exhibits cropped from question banks
references/
  course-schema.md       ← every field, layout options, and question type (read before writing course.js)
  extraction.md          ← getting text, questions, figures and tables out of each file type
  chunking.md            ← large courses (5+ chapters or 200+ questions): digests, one author per chapter, one integrator
  procedural.md          ← numeric/procedural courses: methods, worked examples, written papers
  verification.md        ← the independent verification loop: who checks, what, and when it passes
  visual-review.md       ← looking before handing over: who looks, the rules, must or polish, when it passes
  visuals.md             ← the figure standard, pictures that explain an idea, figkit, phone layouts, pattern library, quality check
  sharing.md             ← icons, favicon, page title and the WhatsApp/chat link preview (Open Graph, share image)
scripts/
  preflight.py           ← run first: lists missing tools (LibreOffice, Poppler, Python packages) in one go
  import_bank.py         ← DOCX test bank or plain JSON → questions, exhibits, why template and review queue
  figkit.py              ← theme-aware SVG figures with computed geometry (@fig_pair with chain/compare/bars/timeline/sd_figure)
  pictokit.py            ← whiteboard-style pictures that open a section: balance, versus, change, flow, sorter, spectrum, hub, crowd, piles, stack, story, response
  figprev.py             ← render phone figures at 375 px (or --wide at 900 px) and check label sizes and clipping
  make_icons.py          ← favicon, app icons and manifest from a letter and the accent; --share also draws the link-preview image
  visual_review.py       ← pictures of every page, packets for a fresh reviewer, and the record of what has passed
  build_course.py        ← assemble course-src/ (course.yaml, notes, cards, questions, why, figures) into course.js; runs verify/
  update_courses.py      ← update one or more course apps from template engine, stamp, test, and build upload zips
  stamp.py               ← last step of every build: content date + build code, cache-proof file links, .htaccess
  check_course.py        ← validate course.js (run with --strict until 0 problems; --baseline protects a live course)
  verify_loop.py         ← independent verification: packets for a second reader, compares their answers, PASS when nothing is open
  check_why.py           ← validate written explanations for bank questions
  search_check.py        ← run the course's searchTests through the real search (Playwright)
  phone_check.py         ← walk every screen and mode at 320 and 375 px; report overflow or overlapping buttons
  check_schema_docs.py   ← check references/course-schema.md & SCHEMA.md match the fields the engine reads
  check_versions.py      ← check skill and engine versions align across repo files
  parse_bank.py, crops.py, fixvml.py   ← single steps behind import_bank.py, for repairs by hand (see extraction.md)
  check_contrast.js      ← dark-mode accent contrast for a course colour (node)
tests/run_all.py         ← full Playwright + PWA + sync test suite against any built app folder
tests/                   ← one t_*.py per area (progress migration, sync, updates, each screen) + fixtures
```

## The app's layout and screens

Every new course runs on **engine 5**. This is what the student sees, so you can write content that fits it and describe it correctly. Visual rules live in `assets/template/DESIGN.md`.

* **First visit: Cover, then setup.** A full-screen Cover in the course colour shows the title, real counts and the credits. **Personalise my study plan** opens five steps, each with sensible defaults:
  1. **Scope:** which chapters and question sources are in. A chapter left out disappears from Home, lists and menus, and waits in one closed group in Sections.
  2. **Appearance:** theme, text size and app colour (the course's own colour or one of six calm ones: Pine, Oxford, Terracotta, Fig, Moss, Slate).
  3. **Exam and pace:** exam dates and a daily goal (auto-paced to leave the day before the exam free, light, medium, custom, or none), with a chart of the days ahead.
  4. **Backup:** a sync code when the site supports it, otherwise a backup file.
  5. **Rhythm:** try Read, Check and Keep once, see how to install the app, and read the course credits.

  Setup can be skipped at any point, runs once per course, and never appears for someone who already has progress. `tour: false` turns it off.
* **Side menu (phones: a bottom bar):** Home, Sections, Practise, then **the modules this course has**: Flashcards, Papers, Written answers, Methods, Reference. A module appears only when its content exists, so an economics course and a quantitative one show different menus in the same layout. Don't pad a course to fill the menu.
* **Methods:** each step sits beside the same step with numbers. That works when the example's lines start with `Step 1:`, `Step 2:` and so on, matching the numbered list. Write them that way.
* **Written answers:** a card for each question, then a writing page with a timer, lined paper and the plan. The marking points appear once the student has written.
* **Home:** what to do next, today's count against the daily goal with the last week and the days ahead, a **map of every section** (width = questions, fill = answered), and the credits. It changes with the situation: no date, exam passed, tomorrow, today, or everything covered.
* **Sections and reading:** a ledger by chapter with each section's status (Solid, Started, Needs work, Not started) and how much of it has been answered. A section opens with its lede and numbered beats, **inline checks** right after the beat that teaches them, this page's parts and its **cards to keep** alongside, and what to do next at the end. `J` / `K` move between sections; `[` hides the contents.
* **Practise:** a mixed set of 20, four sets that start in one tap (**Mistakes and guesses, Sections that need work, Due for review, Not seen yet**), **Build your own set**, a timed **mock**, and a tile for each module.
* **A set:** one question at a time, with its table or figure beside it. *I'm guessing* sends a lucky answer back later, *Show a step* reveals `steps` one by one, and every answer ends with the explanation, the source and a link to the beat.
* **Reference:** formulas with worked examples and traps, symbols, key ideas and traps, with a filter.
* **Search:** notes, cards, formulas, methods and questions, offline, tolerant of spelling. A section number jumps straight there.
* **Settings:** a window with its own side menu: Exam and pace, What's included, Appearance, Practice, Sync and backup, About.
* **Exam dates:** each student keeps their own list on their device (quiz, midterm, final or other, each optionally limited to some chapters). The next one drives the countdown, the daily goal and what Home suggests. The course's `exam` only fills in the first one.
* **Settings stay on the device.** Sync carries progress only. A backup file carries both, so it is the way to move settings to a new phone.
* **Icons:** Phosphor Duotone, built into the engine. Don't add other icons or emoji to the interface.
* **Updates:** a published update applies by itself when nobody would notice; otherwise a small bar offers Update / Later. It never interrupts a mock exam, a half-written answer or setup.

Works in any agent with file and shell access. Where this says "ask the person", use whatever question tool you have, or plain text.

---

## The five phases

Work in order. Phase 2 ends in a **checkpoint**: don't build before the person has answered it, unless they told you to decide everything yourself. If the course is already live and new material arrived, go to **Adding material mid-semester** instead.

### 0 · Preflight (before opening any file)

Run `python3 scripts/preflight.py`. It reports every missing tool at once, with the commands that install it: LibreOffice for `.doc` files, Poppler for PDFs, `python-pptx`, `lxml` and the rest. Install what you can, and put everything the person must install into **one message**. Don't discover a missing tool halfway through extraction.

### 1 · Inventory (read everything, decide nothing)

1. List every file in scope and classify it:

   | Kind | Typical files | What it gives you |
   |---|---|---|
   | Slides | PDF/PPTX lecture decks | Structure, definitions, examples, "assess yourself" questions |
   | Question bank | DOCX/PDF test banks | Hundreds of MCQs, often with figures and tables |
   | Past papers / quizzes | PDF, photos | The real exam format: the most valuable signal |
   | Class notes | Colleagues' minutes, transcripts | What was emphasised verbally, class examples, corrections |
   | Textbook | PDF chapters | Depth and correct definitions |
   | Scans / photos | JPG/PNG, scanned PDF | Needs OCR, or reading the image yourself |

2. Extract text from each one (recipes in `references/extraction.md`), **keeping page numbers**. Every later reference depends on them.
3. Count what you found: chapters/lectures, questions per file, figures, tables. Note gaps (a chapter with a bank but no slides, empty or corrupt files, missing answer keys).
4. **Map sessions to material.** Class notes are usually per session, and session numbers rarely match lecture or chapter numbers (an introduction session, two sessions on one chapter). Build a small table: session → slide deck → chapter → notes file → author, as written in the file. Ask if it is unclear. Never take a name from PDF metadata, a file property or a chat filename without asking: it may be the wrong person, or someone who doesn't want to be named.
5. Find the **exam scope and format**: syllabus slides, the lecturer's remarks, past papers.
6. **Classify the subject** from what the material contains, not from the course name:

   | Class | Evidence to count | What you build |
   |---|---|---|
   | Reading | definitions, named models, MCQ test banks, essays | the reading course described in this file |
   | Procedural | worked problems, past papers that say "show workings" or "include a graph", formulas applied to numbers, tables and graphs to draw | methods, worked examples and written papers (`references/procedural.md`) |
   | Mixed | chapters differ: theory early, calculations later | classify chapter by chapter; each chapter gets its own treatment |

   Counts, not impressions: "6 of 8 past-paper problems ask for a graph or full workings → procedural".
7. **Start the ledger, `course-src/sources.json`:** one entry per file with its hash, pages, chapter, status and the page ranges you've turned into something (fields in `references/extraction.md`). Keep it current through every phase. It lets a stopped build resume, shows slides nobody used, and tells a later update which files are new.
8. **Write the Lecturer Brief, `course-src/lecturer.md`, before drafting any notes.** Every agent that writes for this course reads it first, so the app sounds like this lecturer and not like a generic textbook. One line per item, **each with file and page**:
   * **Notation:** the symbols, variable names and units they use.
   * **Rounding:** decimals, when they round, and conventions such as 20 working days in a month.
   * **Phrases** they repeat, in their own words.
   * **Signature worked examples:** the ones they return to, with the numbers.
   * **Exam traps** they warn about, and the **exam verbs** they use (calculate, justify, discuss…).
   * **Known errors** on slides or handouts, with the verified value.

   Leave a heading empty rather than guess. The brief stays in `course-src/` and is never uploaded.
9. **Collect evidence for the optional sections** while you read (counts, not impressions):

   | Section | Evidence to count | Offer it when |
   |---|---|---|
   | `papers` Past papers | past papers, quizzes, model exams (with or without answer keys) | at least one paper exists |
   | `formulas` Formulas | distinct formulas and symbols in slides, notes and bank solutions | about 6+ formulas, or a symbol-heavy subject (finance, statistics, economics) |
   | `frameworks` Frameworks | named models, matrices, theories people must name, draw or apply | about 8+ named frameworks (strategy, marketing, HR, management) |
   | `essay` Essay prep | essay or written questions in past papers, the exam format, or the lecturer's remarks | the exam has written answers |

**Scope rule:** include only chapters the person confirms they have studied or that the exam covers. A question bank or a slide deck existing for a chapter is not evidence it was taught. If unsure, ask; never fill the app with a chapter "to be complete".

### 2 · Outline and decisions (checkpoint)

Send **one message** with two parts: lines to confirm, then at most five questions. Give every item a default, so the person can just say "go".

**Part 1: confirm lines.** State what you will do. The person only replies if something is wrong.

* **Found**: for each chapter, what the material holds (slides ✓, bank 296 questions, notes p. 7–11) and the session map. Flag gaps and broken files ("two class-note PDFs won't open; re-upload?").
* **Class**: "reading course", or "procedural: 6 of 8 past-paper problems ask for workings or a graph", and what that changes. For procedural chapters, name the **method set** (one page per repeatable procedure, `frameworks` with `label: "Methods"`) and say that practice papers keep every sub-part: formulate, graph, calculate and explain (`references/procedural.md`).
* **Sources**: which files are in, and any you plan to leave out.
* **Credits**: "Credits: Lecturer X; notes by Y (Sessions 1–6). OK to show these names to anyone with the link? Default: names as shown; say 'first names' or 'none'." Use only names written in the material or given by the person.
* **Look**: the accent colour and icon letter (different from the person's other subjects), and the title and one-line description a shared link will show. The design itself isn't a choice: every subject shares it.

**Part 2: questions (at most five).** Drop any the material already answers.

1. **Scope**: which of these chapters were taught, or are on the exam?
2. **Exams**: what is coming (quiz, midterm, final), when, which chapters does each cover, and what is the format (MCQ, calculations, essays, length)? The nearest one becomes `exam: {date, label}`. A best guess is fine: every student can change dates in the app. If the midterm and final cover different chapters, say which are built now and which come later.
3. **Optional sections**: list all four with what you found and a recommendation, e.g. "Past papers: 6 models of Quiz 1–2 → recommend. Formulas: 19 → recommend. Frameworks: 3 named models → not needed. Essay prep: MCQ-only exam → not needed." A multi-select question works well. Never add a section the person didn't choose, and never invent content to fill one.
4. **AI writing**: may you write explanations for the bank questions that have none (say how many), and extra questions to fill gaps? Both are labelled as AI-written. Explanations are the biggest learning gain in the build, and the largest job.
5. **Hosting**: what public https address will it live at? Link previews need it. "Not yet" is fine.

### 3 · Extract and import

* **Question banks**: run `scripts/import_bank.py`. One command per chapter (`import_bank.py bank.docx --ch ch4 --out ../ECON101/course-src/bank/ch4`, or `--from-json questions.json`) writes `questions.json`, `exhibits.json`, `why_template.json` and `review_queue.json`, ready for `build_course.py` (recipe and options in `references/extraction.md`). Import every question verbatim. The **review queue** lists what the import wasn't sure of; add anything you repair by hand, because Phase 5 checks all of it. For a key that looks wrong, follow the authority order in `references/extraction.md`. Repair what parsing breaks (metadata stuck to stems, options that are graphs, sub-tables) by hand, and check with `check_course.py`.
* **Figures and tables** the questions refer to become `exhibits`. Tables become HTML (`<table class="xt">`); graphs become cropped PNGs at 200 dpi. **Look at the crops**: renderers sometimes draw curves wrong (see `fixvml.py`).
* **Slides**: lift every "assess yourself" or worked example as a question with `origin:"slides"`.
* **Class notes**: lift worked examples and the lecturer's "remember this" points as questions with `origin:"notes"`. Prefer the notes' corrections sections, because they show where people go wrong.
* **Past papers and written problems**: transcribe each problem whole — the raw scenario, the data table, every sub-part `(a)`, `(b)`, `(c)` in order. Never a stem that already contains the model (the constraints, the payoff table, the equation): that is the answer, not the question. Recipes in `references/extraction.md`.
* **Calculations**: save the Python that checks them in `course-src/verify/`, one small script per chapter or paper. `build_course.py` runs them on every build, so a later edit can't quietly break a number (`references/procedural.md`).
* **Mark unreadable words and numbers with `[?]`** and resolve every one before building. The strict check fails while any remain.
* **Every question gets `origin` and `ref`**: `{file, page, item}`. The file path is relative to the course folder (`materials/slides/Lecture 1.pdf`), and the page is the page in *that* file. If you render a DOCX to PDF to get page numbers, ship the PDF next to the original and point `ref.file` at the PDF.

### 4 · Write notes, figures, cards and extra questions

**Before writing anything, read `course-src/lecturer.md`.** Notes, cards and explanations use its notation, rounding, phrases and examples.

**With 5 or more chapters, or 200 or more questions, follow `references/chunking.md`:** read decks in batches of 25 to 30 slides, give each chapter one author with its own files and id range, and let one integrator build.

**Notes** (one HTML string per chapter, `notes.<chapterId>`) are the main deliverable:

* Exam-focused and concise. Follow the order of the slides, with one `<h3 id="s-<section>">` per section so questions can link to it.
* **Every section follows the section model** (markup in `references/course-schema.md`). A section is **250–450 words** of prose, split into **beats of 120–200 words** at existing `<h4>` boundaries. Open with one `<p class="lede">` sentence (**at most 30 words**). Give each beat an id: `<h4 id="b-4-4-1">Where the curves meet</h4>`. One beat = a short rule (2–3 lines), then one table or one figure, then a check or worked example. In a procedural chapter, teaching the algebra a beginner lacks (solving two equations, slope-intercept form, flipping an inequality) may push a section past 450 words: that is a warning, not an error (`references/procedural.md`).
* **Place 3–5 checks (minimum 1, maximum 5) directly after the beat that teaches them**, using `<!--check:question-id-->` placeholders, not one block at the end. Prefer slides and authored questions, mix skills, prefer mcq/tf/num, never a `dup` question. In a procedural chapter the check after a worked example uses **new numbers**: the lecturer's numbers stay in the worked example, and the check must not print its answer above it (`check_course.py` warns "answer appears above it").
* **Turn worked examples into prediction prompts**: `<details class="try"><summary>Predict: …</summary><div>One line of reasoning.</div></details>`.
* **Fold class-notes material into the matching section** with `<span class="src">Session 5</span>`; don't append a standalone "From class" section for a topic already covered. Keep a separate section only for a genuinely new topic, and record the fold with `merged` on the absorbing section.
* **People go in `credits`, sources go in the footer.** Name the lecturer and note-takers once, in the course's `credits`, as agreed at the checkpoint. A section's `<footer class="src">` holds only session and slide ranges ("Slides 54–63 · Session 5"), never a name. Every `card` and `formula` must carry its section id (`sec`).
* Use the lecturer's examples and numbers, not generic textbook ones. Keep class examples from the notes and say which file and pages they came from, using the session map.
* For every concept people get wrong, add a `callout trap`. For memory aids, a `callout tip`. For definitions examiners quote, `callout` with "Definition: memorise every word".
* **Where sources disagree**, follow the authority order in `references/extraction.md` → "When sources disagree". In short: the lecturer decides scope, definitions and grading conventions; a verified calculation beats a slide's typo; and a `Sources disagree` callout always shows the difference.
* Never invent facts, statistics or quotes.

**Every section opens with a picture.** Before the first beat, draw the idea the way the lecturer would on the board: two forces on a balance, the same thing before and after, people out of a hundred, a timeline. Use `scripts/pictokit.py`, pick the picture by the shape of the idea, use the course's own numbers, and put its placeholder right after the lede (`references/visuals.md` → "Pictures first"). Add another where a later beat introduces a new idea. `check_course.py` lists the sections that have none.

**Figures** follow the beat rule in `references/visuals.md`: one table or one figure per beat, never two figures in a row, never a table and a figure for the same idea, no per-section quota. Draw them with `scripts/figkit.py` from the course's own numbers, register them with `@fig_pair` in a module under `course-src/figures/`, and put `<!--fig:id-->` placeholders in the notes. **Render a contact sheet and look at every figure** before moving on; fix overlaps and clipping. Tag every card and formula with its section (`sec`).

**Optional sections** the person chose (schemas in `references/course-schema.md` → Optional sections):

* **Past papers**: import each paper's questions in order, verbatim, into `questions[]` with `origin:"past"` and a `ref` to the paper and page; list them in `papers.items[].qs`. Write the coverage `note` from comparing the paper with the syllabus ("all four models test Topics 1–5 only"). Where the paper has no answer key, solve it and say so in `why`. **For a procedural exam, keep every sub-part**: `num` for numeric checkpoints, `short` with `model` and `points` for formulate, graph, "which option and why" and explain (figures allowed in `model`), and set `mock.written: true`.
* **Formulas**: one entry per formula with `say` (read aloud), every symbol, when to use it, a worked example using the course's numbers, the classic trap and a `ref`. Fill the symbol glossary from every letter that appears.
* **Frameworks**: one page per framework: summary, a `cue` (words in a question that point to it), the body with a figure (figkit), how to apply it and its trap. For a procedural course each page is a **method**: one per repeatable procedure, `label: "Methods"`, with numbered steps, one worked example on the course's numbers shown step by step, the answer layout to write on paper, the trap, and the question ids to practise (`references/procedural.md`).
* **Essay prep**: the answer blueprint and the verbs from the lecturer's guidance if there is any (otherwise a standard method, labelled as such), one or more prompts per chapter plus cross-chapter prompts with plans and checklists, common mistakes, and an exam-day routine timed to the real paper. In a procedural course it carries the written-answer layouts, labelled `Written answers`: a blueprint per problem type, the verbs (formulate, graph, calculate, compare, justify), explanation prompts per chapter, and the mistakes the audits and the lecturer's model answers show.

**Search**: add `searchAliases` for abbreviations the material uses that the notes don't spell out as "phrase (ABBR)", and 15–20 `searchTests` covering terms, abbreviations, plurals and one formula-style query.

**Key-idea cards** (`cards`): 15–25 per chapter. Every definition, formula, rule, comparison and exam trap, in a front/back form a person can drill. **Give every card an explicit, stable `id`** (`k-<ch>-<NN>`, e.g. `k-ch4-07`): students' progress is stored under it, so never leave it to the build and never reuse one. Set `strictCardIds: true` in `course.yaml` to enforce it.

**Explanations for bank questions** (when agreed at the checkpoint): every `mcq` gets a `why` of 1 to 3 short sentences, 70 to 420 characters, plain English: the principle that makes the answer right applied to this question, the arithmetic for calculations, and for the most tempting wrong option why it fails. Refer to options by content, never by letter or position (options are shuffled). Read exhibit images before explaining them.

* **Test every explanation: could this sentence sit under a different question?** If so, rewrite it with this question's own facts, numbers or wrong option. "Demand slopes downward because of the law of demand" fails; "At $3 buyers want 6 but sellers offer 10, so the 4 left over push the price down" passes.
* **Check it against `lecturer.md` and the slides** before setting `whyBy:"ai"` (the build sets it for everything in `why/*.json`). The app then tells students it was "checked against the slides", so that has to be true.
* **When an answer key looks wrong, say so** in the `doubt` field of that entry in `why/*.json`: `{"ch4-tb043": {"why": "…", "doubt": "Key says C; p. 38 gives 60, which is B"}}`. Don't write a convincing explanation for an answer you don't believe. Resolve it with the authority order in `references/extraction.md`, and list it in the final report.

Work chapter by chapter in chunks of about 40, validate each part with `python3 scripts/check_why.py --in <questions>.json --out <explanations>.json --sections ../ECON101/course-src` (it rejects filler and explanations that share nothing with their question; it can't tell whether one is *true*). While writing, fill a missing `sec` and tag clear duplicates with `dup:"<original id>"` (the app keeps them but can skip them in mock exams). Drop a question whose options are unreadable (e.g. lost formula images) and say so.

**Extra questions** (`origin:"ai"`): fill the gaps so every exam format is covered. `num` for any formula, `match`/`order` for frameworks and processes, `cloze` for definitions, `short`/`essay` with model answers and point checklists for written exams, `tf` for classic misconceptions. Give each a `ref` to what it is based on and a `why` or `work` explanation. Check every number by computing it, and save the check in `verify/`. On a multi-step question, add `steps` (one short line per step, ending with the answer) beside the full `work`.

### 5 · Build and verify

1. Copy `assets/template/` to `../ECON101/app/` (called `<folder>` below). Assemble `course/course.js` either from `course-src/` via `python3 scripts/build_course.py ../ECON101/course-src ../ECON101/app --tz <timezone>` (see `references/course-schema.md`; it parses the section model, expands `<!--check:-->` placeholders and applies `merged` → `C.secAlias`) or by writing `course/course.js` directly, and add exhibits. Set `id` (permanent), `code`, `title`, `theme.accent`, `sources` and `exam`, plus `credits` as agreed at the checkpoint (`attribution: false` only if the person asks to hide the Revision Kit link). Every figure needs both layouts: the wide one and a phone one about 340 wide (use `@fig_pair` and the responsive builders in `figkit.py`; see `references/visuals.md`).
2. Icons and link preview: `python3 scripts/make_icons.py <folder> --letter E --accent "#2B4C7E" --name "ECON101 Revision" --short ECON101` writes the favicon, PWA and iPhone icons and the manifest. Add `--share --title "Economics for Managers" --subtitle "Midterm revision" --code ECON101` to draw the 1200 × 630 share image (`icons/share.png`) as well, and look at it. Then write the title, description, Open Graph and Twitter tags into `index.html`, following `references/sharing.md`. Link previews never run JavaScript, so the static `<title>` must be the course's, not the template's. **Keep people's names out of these tags**: chat apps cache and spread them.
3. Run `python3 scripts/check_course.py <folder>/course/course.js --strict` until it reports 0 problems. It checks ids, answers, exhibits, sections, origins, refs, leftover placeholders, the section model (beats, checks, card/formula `sec`, check placement, word limits on sections/beats/ledes) and a visual in every section (a table-led beat section needs no figure). It also warns about a **spoiled check**: an inline `num` check whose answers are printed in the text above it. Fix every one — move the numbers out, or swap in a fresh-number question — before you deliver. Then `python3 scripts/search_check.py <folder>` until every search test passes; when a search returns the wrong thing, fix the aliases or notes and add it as a test.
4. Run `python3 scripts/phone_check.py <folder> --widths 320,375` until it reports 0 problems, and run `tests/run_all.py <folder>` until all tests pass. Then open `index.html` in a browser and inspect the real screens: the Cover and all five setup steps (names and counts correct), Home, Sections map, a Section page (inline checks, cards at 1440 px, `J`/`K`), Practise and a mock, every module in the side menu, Search, Settings, dark mode, and 150% text scale. The red banner at the top lists any content problem the engine finds.
5. **Independent verification loop.** Prove the app against the sources, with a reader who didn't write it. Follow `references/verification.md`:

   ```bash
   python3 scripts/verify_loop.py plan   ../ECON101/course-src <folder>/course/course.js      # packets without the answers + figure images
   python3 scripts/verify_loop.py record ../ECON101/course-src <folder>/course/course.js found-*.json
   python3 scripts/verify_loop.py status ../ECON101/course-src <folder>/course/course.js      # must print PASS
   ```

   Give each packet to a **fresh agent** (or a new session) that hasn't seen `course.js` or `course-src/`. It answers from the sources and reads every chart from the rendered image, and the script compares. Every figure, table, formula, calculation, section and `review_queue.json` item is checked; other questions are sampled, and one mistake makes the whole file required. Fix in `course-src/`, rebuild, and go round again until it passes. After three rounds, ask the person.

   Settle everything in `course-src/review_log.json` (dropped questions, duplicates whose keys disagree) and every `doubt` as well, and confirm that no `[?]` is left in `course-src/` or `course.js`.
6. **Visual review: look before you hand it over.** Tests can't see a wall of text, a frightening sentence or a page that looks unfinished. Follow `references/visual-review.md`:

   ```bash
   python3 scripts/visual_review.py plan   ../ECON101/course-src <folder>                    # pictures of every page, computer and phone
   python3 scripts/visual_review.py record ../ECON101/course-src <folder> found-*.json
   python3 scripts/visual_review.py status ../ECON101/course-src <folder>                    # must print PASS
   ```

   Give each packet to a **fresh agent** that didn't build the course. It judges as a student: is the next step obvious, is it calm, does it look finished, does the picture explain the idea? Fix every *must* in `course-src/`, rebuild and plan again: only changed pages come back. A new course can't be packaged until this passes. If a fault is in the engine, report it upstream. After three rounds, show the person what is still open.
7. Stamp it: `python3 scripts/stamp.py <folder> --tz <the person's time zone>`. It sets `updated` (date and time) and `build` (a code that changes only when content changes) in `course.js`, adds `?v=` to the file links in `index.html`, and adds the `.htaccess` cache rules. Never hand-write `updated`, and never deliver an unstamped build: Settings shows the engine version, content date and build, which is how anyone can tell what a phone is running.
8. Deliver the folder. For web hosting, upload the whole folder; `engine/sync.php` enables code-based sync on any PHP host, and on https the app installs to the home screen and works offline. Upload only the app files (index.html, sw.js, manifest, .htaccess, engine, course, icons), never build sources or `.py` files. To publish an update, upload the changed files over the old ones: open copies of the app notice within minutes (or on next open) and offer **Update**, so tell the person they don't need to ask anyone to reinstall. See **Publishing an update** below.

Final report to the person: what's covered (chapters, counts by source and type, number of figures), the verification result (items checked, mistakes found and fixed, anything still unsure), the visual review (pages looked at, what was fixed, what is left as polish), what's missing or uncertain, conflicts between sources, answer keys you doubt, and anything they should check.

### Adding material mid-semester

New slides, class notes or a past paper arrive while students are already using the app. Add them without disturbing anyone's progress:

1. **Snapshot the live course** before touching anything: `cp ../ECON101/app/course/course.js /tmp/baseline-course.js`. It must be the version students have now. If the hosted copy is different, download that one.
2. **Find what's new.** Compare `materials/` with `course-src/sources.json` by path and hash, and list **only** new or changed files. Don't read the whole course again. If there is no ledger yet, create one from the existing `ref`s first.
3. **Map each new file** to its chapter and section. Add new notation, traps or conventions to `lecturer.md`.
4. **Send a short impact note** and wait for the answer, as at the Phase 2 checkpoint: new chapters or sections, sections that will change, conflicts with the existing notes, and changes to the exam's scope, date or format.
5. **Edit `course-src/` only,** never the generated `course.js`: the next build overwrites it. **Append** new question and card ids after the highest one used. Never renumber, reuse or overwrite an existing id, and never re-import a whole bank over the old one.
6. **Update every surface the material touches:** notes, cards, formulas, questions with `ref`s, papers, `credits` (ask before adding a name), `searchTests`, `verify/` scripts, `exam` if the date or format changed, and `sources.json`.
7. **Rebuild, check and publish:**

   ```bash
   python3 scripts/build_course.py ../ECON101/course-src ../ECON101/app --tz <timezone>      # also stamps
   python3 scripts/check_course.py ../ECON101/app/course/course.js --strict --baseline /tmp/baseline-course.js
   python3 scripts/verify_loop.py plan ../ECON101/course-src ../ECON101/app/course/course.js      # then record, until status prints PASS
   python3 scripts/search_check.py ../ECON101/app
   python3 scripts/phone_check.py ../ECON101/app --widths 320,375
   python3 tests/run_all.py ../ECON101/app
   ```

   `--baseline` fails when an id vanished, an answer changed or a card id now holds another card. If you meant it, allow that one id (`--allow-answer-fix ch4-tb043`, `--allow-remove`, `--allow-card-change`) and say so in the report; never allow a whole list just to get a pass. Run the verification loop (phase 5, step 5): it packs only what is new or changed. Make sure the build is stamped, then follow **Publishing an update**.

**Tell the person what students will notice.** Section marks are worked out from the current checks and cards, so a section that already has a mark can lose it: a new inline check can undo Checked and Solid, and a new card can undo Solid, until the student does the new item. No answers are lost. If that matters close to an exam, add the question to Practise without making it an inline check.

### Publishing an update

Every change after the first delivery (new material, fixes, a new engine) follows the same loop. **Content edits always go through `course-src/`, `build_course.py` and `check_course.py --baseline`** (see the section above), even for a single typo. A course that was written directly in `course.js` and has no `course-src/` is edited there, with the same baseline check.

1. Change the content in `course-src/` and rebuild, or bring in the new engine (run `python3 scripts/update_courses.py assets/template ../ECON101/app ../FIN201/app --tz <timezone>` to sync `engine/`, `sw.js`, `.htaccess`, preserve `engine/sync-data/`, stamp, run checks + `tests/run_all.py`, and write the upload zip, named after the app folder: `../ECON101/app-upload.zip`; or manually copy `engine/`, `sw.js`, `.htaccess` from `assets/template/`).
2. If updating by hand, run the checks (step 3 and 4 above), then **stamp** (step 6). Stamping gives the update a new date and build code; without it phones can't tell anything changed.
3. Zip only the app files, dotfiles included: `index.html sw.js manifest.webmanifest .htaccess engine course icons` (`update_courses.py` builds this zip automatically). The person uploads it and extracts it **over** the old folder (not into a new subfolder).
4. Verify the live site when its address is known: fetch `index.html` and check the `?v=` codes match this build, and fetch `engine/app.js` and check `ENGINE_VERSION`. If the site serves old files, the host is caching: purge the host's CDN/page cache (e.g. any static or PHP host) and check `.htaccess` was uploaded.
5. Tell the person what phones will see. On engine 4 and later the update applies by itself on the next open or when the app comes back to the screen; someone in the middle of studying sees a small **Update / Later** bar instead, and nothing interrupts a mock exam. Phones on 3.3.1–3.x show the Update bar and are moved to 4.x on their next open. A phone older than 3.3.1 switches on the **second** open after the upload; on an installed iPhone app, an "open" means swiping it away and reopening it.
6. Record it: add the change to the course's own notes, bump the engine `CHANGELOG.md` if the engine changed, and bump this skill if the workflow changed (see Versions).

### Working on the engine or this skill

Changes to the engine, the scripts or this file are not course work, and follow the repo's own process:

1. **Plan first.** Write down the change (problem, fix, how to prove it, a Done checklist) before editing, and follow the repo's ground rules and standard check suite.
2. **Design values go into `assets/template/DESIGN.md` before the CSS.** It is signed off; a new token, size or motion needs the person's OK there first. Respect its banned list.
3. **One implementation per pattern.** Both layouts share the engine's progress, grading, sync, search, viewer, toasts and update code. Improve the shared one; never fork it.
4. **Progress is sacred.** No change to stored progress or settings fields without a migration, a fixture in `tests/fixtures/` and a passing `t_progress` and mixed-version sync test.
5. **Prove it.** `tests/run_all.py` on the template and on a real course, `phone_check.py` at 320 and 375 px, `check_versions.py`, `check_schema_docs.py`, then look at screenshots (phone and 1440 px, light and dark, 150% text).
6. **Release.** One engine version per release: bump `ENGINE_VERSION`, `sw.js` `VERSION`, the engine `CHANGELOG.md` in plain English, then `update_courses.py` for every course, then this skill's version.

---

## Rules that matter

* **Scope is the person's call.** Never include an untaught chapter.
* **Match the exam's answer format.** If the exam marks workings, graphs, tables or explanations, the app must practise them: `num` for the numeric checkpoints, `short` with `model` and `points` for the written parts, and method pages with worked examples. Drilling final numbers only trains half the paper (`references/procedural.md`).
* **One rule for conflicts.** The authority order in `references/extraction.md` decides between lecturer, slides, textbook and bank. Never hide a disagreement.
* **Nobody checks their own chapter.** Nothing is published until `verify_loop.py status` prints PASS, or the person has seen what is still open and agreed.
* **Traceability beats volume.** A question without a `ref` is a question nobody can fix. A note without a source for a surprising claim is a liability.
* **Stable ids.** Progress is keyed by question `id`, so never renumber after people start using the app. Convention: `<ch>-tb###` bank, `<ch>-sl##` slides, `<ch>-cn##` class notes, `<ch>-a##` AI-written, `k-<ch>-##` cards. Check new ids against existing ones before adding.
* **Don't touch the engine or its look.** If the engine lacks something, raise it as an engine change (it affects every subject) instead of patching one course's copy. When discussing design, show screenshots of the real app, not invented mockups.
* **Copyrighted material** (test banks, textbooks) stays in the person's private delivery and private repos. Never publish it publicly.
* **Versions.** This skill is v3.7.0 and needs engine ≥ 5.3.0 (shown in Settings and at the top of `engine/app.js`). When you change the skill, bump `version` here and add a line to `CHANGELOG.md`: major for a breaking schema or workflow change, minor for new capability, patch for fixes. **Saved copies do not update themselves.** After every skill change, tell the person to re-pull the kit (or refresh their saved copy from the public repo) so they run the new version. The repo is the source of truth: when a saved copy runs, it reads the repo's `SKILL.md` and follows it if the repo's version is higher.

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/brand/hero-light.svg">
  <img alt="Revision Kit: turn slides, notes and past papers into an offline revision app, with one AI prompt" src="docs/brand/hero-light.svg" width="100%">
</picture>

**Give your AI agent a folder of course files. Get back a calm, offline study app you can install on your phone.**

[![License: MIT](https://img.shields.io/badge/license-MIT-0F5C58?style=flat-square)](LICENSE)
[![Skill v3.7.0](https://img.shields.io/badge/skill-v3.7.0-87600F?style=flat-square)](CHANGELOG.md)
[![Engine v5.3.0](https://img.shields.io/badge/engine-v5.3.0-0F5C58?style=flat-square)](assets/template/CHANGELOG.md)
[![Offline PWA](https://img.shields.io/badge/offline-PWA-574F44?style=flat-square)](#what-you-get)
[![Zero dependencies](https://img.shields.io/badge/app%20dependencies-zero-2E6B45?style=flat-square)](#manual-usage-requirements--repo-map)

**Skill:** `revision-app-builder` v3.7.0 · **Engine:** v5.3.0

</div>

> [!WARNING]
> **Study at your own risk.** We build Revision Kit between classes and patch it before exams. A new feature can break an old one. Export a backup from Settings, and [open an issue](https://github.com/ananas-wonders/revision-kit/issues) if something breaks.

---

## The 30-second way (just give it to your AI agent)

You don't need to code. Revision Kit is a set of instructions (`SKILL.md`) plus a tested app engine. Your AI agent reads the instructions, reads your material and builds the app for you.

**1. Put your course files in a `materials` folder.** Slides, PDFs, class notes, past papers, test banks, even photos of handouts.

```
my-courses/                ← open your AI agent here
└── ECON101/
    └── materials/
        ├── slides/        Lecture 1.pdf, Lecture 2.pptx …
        ├── notes/         class notes, transcripts
        ├── past-papers/   Midterm 2025.pdf …
        └── test-bank/     Chapter 1.docx …
```

**2. Open your AI agent in `my-courses`,** the folder *above* your course (Claude Code, Codex, Cursor, OpenCode, Antigravity, or any agent that can read files and run commands) **and paste a prompt:**

```text
Build me a revision app for ECON101 from the files in ECON101/materials.
Use the Revision Kit skill: clone https://github.com/ananas-wonders/revision-kit
next to the ECON101 folder (not inside it) and follow its SKILL.md step by step.
We've covered chapters 1–4 so far.
```

**3. Answer the agent's short checkpoint questions.** Before building anything it shows you what it found and asks at most five things: which chapters are covered, when the exam is, which optional sections you want (Past papers, Formulas, Methods, Essay prep), whether it may write explanations, and where you'll host the app. It also checks whose names may appear in the credits. Say "go" to accept its defaults.

When it's done, open `ECON101/app/index.html` in a browser, or upload the `app` folder to any static or PHP host and **install it on your phone** from the browser menu. It works offline from then on.

### More prompts to copy

<details open>
<summary><b>New lecture notes arrived mid-semester</b></summary>

```text
I've added lecture 5 slides and this week's class notes to ECON101/materials.
Follow "Adding material mid-semester" in the Revision Kit SKILL.md
(https://github.com/ananas-wonders/revision-kit). Tell me what will change before
you edit anything, and keep everyone's progress.
```

</details>

<details>
<summary><b>Upgrade an existing course app to the latest engine</b></summary>

```text
Pull the latest https://github.com/ananas-wonders/revision-kit and update my
FIN201 and BIO101 apps to the newest engine with scripts/update_courses.py.
Keep everyone's progress, run all the checks, and give me the upload zips.
```

</details>

<details>
<summary><b>A maths-heavy course with written exams</b></summary>

```text
Build a revision app for FIN201 using the Revision Kit SKILL.md from
https://github.com/ananas-wonders/revision-kit. The exam asks for full workings,
so include method pages, numeric questions with steps, and the past papers
with every sub-part. The midterm is on 12 March and covers chapters 1–3.
```

</details>

---

## Screenshots

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/screenshots/desktop-reading-light.png" alt="Desktop reading view: contents on the left, the section with a figure in the middle, this page's parts and a flashcard on the right">
      <br><sub><b>Read.</b> Contents on the left, short beats with a figure and quick checks in the middle, and this page's cards on the right.</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/screenshots/desktop-home-dark.png" alt="Dark mode Home: what to do next, the last week and the days ahead, and a map of every section">
      <br><sub><b>Home, in dark mode.</b> What to do next, your week against the goal with the days ahead, and a map of every section.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <img src="docs/screenshots/mobile-practice.png" alt="Phone view of an answered practice question with its explanation and source" width="300">
      <br><sub><b>Practise on your phone.</b> Every answer comes with the reason and the source, and what you miss or guess comes back.</sub>
    </td>
    <td width="50%" valign="top" align="center">
      <img src="docs/screenshots/mobile-formulas.png" alt="Phone view of the Formulas page with an aligned symbols glossary" width="300">
      <br><sub><b>Formulas and symbols.</b> Every formula with what each symbol means, a worked example and the classic trap.</sub>
    </td>
  </tr>
</table>

---

## What you get

Every course app runs on the same tested engine (v5.3.0). The agent writes only the content.

**A welcome that sets things up for you**
- A full-screen **first-visit tour**: a Cover, then five short steps for what to study, how it looks, your exam dates and daily goal, keeping a copy, and how to study. Skip it any time, or replay it from Settings.
- **Six calm colours** besides the course's own: Pine, Oxford, Terracotta, Fig, Moss and Slate, all easy to read in light and dark.
- A **daily goal** paced to your exam, with the day before it left free, or no goal at all.
- **Course credits** for the lecturer and the classmates whose notes it uses. The agent asks you before it shows any name.

**Reading that sticks**
- A **map of every section** on Home and a clear list by chapter, each showing how much you have answered and what needs work. `J` / `K` move between sections.
- Every section opens with a **picture of the idea**, like a sketch on the whiteboard: a balance, two cases side by side, a timeline, people out of a hundred.
- Each section is split into short **numbered beats**, each with one figure or table, and **inline checks** right after the beat that teaches them. Get one wrong and a link takes you back to the part that explains it.
- **Keep**: flip-and-rate flashcards, formulas and exam traps for the section, inline on phones and beside the text on wide screens.

**Nine question types**
- Multiple choice, true/false, multi-select, ordering, matching, fill-in-the-blank (cloze).
- **Multi-step numeric** answers that accept `1,200`, `$5`, `12%` or `(32)`, with fair partial credit when at least half the boxes are right.
- **Short answer and essay** questions with a model answer and a point checklist you mark yourself.

**Practice that adapts**
- One tap starts a set: **mistakes and guesses, sections that need work, due for review, or not seen yet**. Or **build your own** by chapter, type, source, skill and level, sit a timed **mock**, or do a **Quick 5** from Home.
- Spaced revisit: shaky and guessed questions come back first, then the ones that are due, and a daily goal paces you to your exam date.
- Your own **exam dates** (quiz, midterm, final) drive the countdown, the mock's chapters and what Home suggests next.

**Course extras, when your material has them** (each gets its own place in the side menu)
- **Formulas & Symbols** set in proper maths type, with an aligned glossary · **Methods** or **Frameworks** pages with worked examples · **Past papers** in exam order · **Essay prep** or **Written answers** with blueprints, prompts and timed drills.

**Looked at, not only tested**
- Before anything is handed over, a reviewer who didn't build it looks at every page on a computer and a phone, as a student would. New courses can't be packaged until every page has passed.

**Built to just work**
- Instant **offline search** across notes, cards, formulas and questions.
- An installable **PWA**: home-screen icon, works offline, and updates itself quietly (never during a mock).
- **Sync codes** to merge progress between laptop and phone on any PHP host, plus backup-file export everywhere.
- **Light and dark** themes, text size up to **150%**, and one clear icon family ([Phosphor](https://phosphoricons.com) Duotone). Every question and figure traces back to its source file and page.

---

> [!IMPORTANT]
> ### Keep your course apps private
> Revision Kit itself (the engine, the sample course and the tools in this repo) is open source under MIT. **The course apps you build with it are a different matter:** they usually contain copyrighted slides, textbook extracts and publisher test banks. Keep each built app in a **private folder or a private repo**, and share the hosted link only with your class. Never push a built course to a public repo.

---

## Working across multiple courses & updating

Keep the kit and your courses side by side in one private folder:

```
my-courses/
├── revision-kit/       ← this repo (git pull to get new engine versions)
├── ECON101/
│   ├── materials/      ← your files, never uploaded
│   ├── course-src/     ← the agent's working source for the course
│   └── app/            ← the built app: this is what you open or upload
└── FIN201/
    └── …
```

Don't clone the kit *inside* a course folder: your agent would read the kit's own files as course material.

When a new engine ships, one command updates every app, keeps progress and sync data, re-runs the checks and builds an upload zip for each:

```bash
cd revision-kit && git pull
python3 scripts/update_courses.py assets/template ../ECON101/app ../FIN201/app --tz Europe/London
```

Each zip lands beside its app (`ECON101/app-upload.zip`). Upload it over the old folder; open copies of the app pick up the update by themselves.

---

## Manual usage, requirements & repo map

<details>
<summary><b>Build by hand (without an agent)</b></summary>

1. From `revision-kit/`, copy `assets/template/` to `../ECON101/app/`. That folder is `<app>` below.
2. Write `course/course.js` following `references/course-schema.md` (or assemble it from `course-src/` with `scripts/build_course.py`), and set the title and link-preview tags in `index.html`.
3. Verify and stamp:

```bash
python3 scripts/check_course.py <app>/course/course.js --strict   # content: 0 problems
python3 scripts/verify_loop.py status <course-src> <app>/course/course.js   # a second reader agrees with the sources: PASS
python3 scripts/search_check.py <app>                              # search tests
python3 scripts/phone_check.py <app> --widths 320,375              # phone layouts
python3 tests/run_all.py <app>                                     # full regression suite
python3 scripts/stamp.py <app> --tz <your time zone>               # always the last step
```

</details>

<details>
<summary><b>Requirements</b></summary>

- **The app itself:** nothing. Plain HTML, CSS and JavaScript; no build step, no framework, no npm. `engine/sync.php` is optional and enables sync codes on a PHP host.
- **Building and checking:** Python 3, and [Node](https://nodejs.org) (the checks use it to read `course.js`).
- **Python packages:** listed in `requirements.txt`. Install them in a virtual environment, because many systems block a plain `pip install`:

  ```bash
  cd revision-kit
  python3 -m venv ../.venv && . ../.venv/bin/activate    # Windows: ..\.venv\Scripts\activate
  pip install -r requirements.txt
  playwright install chromium                            # the browser the checks run in
  ```

- **Extra tools for some files:** poppler (`pdftotext`, `pdftoppm`) for PDFs and LibreOffice for Word test banks. `python3 scripts/preflight.py` tells you what's missing.
- **Optional:** PHP, only to host sync codes or run the sync tests.

</details>

<details>
<summary><b>Repo map</b></summary>

```
SKILL.md            ← the instructions an agent follows (start here)
CHANGELOG.md        ← skill versions
requirements.txt    ← Python packages for the scripts and tests
references/         ← course-schema.md, extraction.md, procedural.md, visuals.md, sharing.md
                       chunking.md       large courses: split the reading, writing and review
assets/template/    ← the app: engine + sw.js + .htaccess + a sample course (copy per subject)
                       DESIGN.md is the design system
assets/fonts/       ← Literata (SIL OFL) for icon generation
scripts/            ← preflight.py      list missing tools before you start
                       import_bank.py    Word test bank or JSON → questions, exhibits, review list
                       build_course.py   assemble course.js from a source folder
                       update_courses.py update many apps to a new engine, check, zip
                       stamp.py          content date + build code + cache-proof links
                       verify_loop.py    independent verification against the sources
                       check_course.py   validate course.js (--strict; --baseline for a live course)
                       search_check.py   run the course's search tests
                       phone_check.py    walk every screen at 320 / 375 px
                       figkit.py, pictokit.py, visual_review.py, figprev.py, make_icons.py, parse_bank.py, crops.py,
                       fixvml.py, check_why.py, check_contrast.js
                       check_versions.py      skill/engine versions agree everywhere
                       check_schema_docs.py   schema docs match the engine
                       check_public_clean.py  nothing private in the public repo
tests/              ← Playwright + PWA + sync regression suite (python3 tests/run_all.py)
docs/               ← brand banners and screenshots for this README
```

</details>

<details>
<summary><b>Versions & checks</b></summary>

- The **skill** version lives in `SKILL.md`, `CHANGELOG.md` and this README; the **engine** version in `assets/template/engine/app.js`, `sw.js`, `index.html`, the template's `CHANGELOG.md` and `README.md`, `SKILL.md` and this README.
- `python3 scripts/check_versions.py` checks they all agree; `python3 scripts/check_schema_docs.py` checks the schema docs; `python3 tests/run_all.py` runs the engine tests.
- Major = breaking schema or workflow change, minor = new capability, patch = fixes and wording.

</details>

---

## License

[MIT](LICENSE) for Revision Kit: the engine, sample course, scripts and docs. Literata is under the SIL Open Font License. Icons are [Phosphor Icons](https://phosphoricons.com) (Duotone), MIT licence. Course material you put into your own apps stays under its owners' copyright.

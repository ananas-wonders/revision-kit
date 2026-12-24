# Revision app template · engine v4.3.0

A clean starting point for a revision app for any subject. One engine, one content file per subject.

```
app/                    ← your copy of assets/template/
├─ .htaccess           ← no-cache headers for app files (upload this dotfile too!)
├─ index.html          ← app shell + course title/OG preview tags + ?v= cache-busters
├─ engine/
│  ├─ app.js           ← core engine, progress/sync, icons, and the Classic layout (switchable in Settings)
│  ├─ app.css          ← core tokens and Classic styles
│  ├─ labs.js          ← the 4.x layout: Cover, setup, Home, Sections, Practise (default unless Classic is chosen)
│  ├─ labs.css         ← styles for the 4.x layout (tokens defined in DESIGN.md)
│  └─ sync.php         ← optional progress sync for the hosted version
├─ icons/              ← favicon + home-screen icons + share.png (scripts/make_icons.py)
├─ manifest.webmanifest← name + icons for "Add to Home Screen"
├─ sw.js               ← offline copy + background update check (https or localhost only)
├─ course/
│  ├─ course.js        ← ALL the subject content (stamped by scripts/stamp.py)
│  └─ figures/         ← images cropped from question banks (exhibits)
├─ README.md           ← this file
├─ SCHEMA.md           ← short pointer + field index for ../../references/course-schema.md
├─ DESIGN.md           ← the design system: tokens, selection rule, motion, components, bans
└─ CHANGELOG.md        ← engine changelog
```

Open `index.html` to see the sample course, which uses every question type and feature.

---

## Starting a new subject (you + your agent)

1. **Copy this whole folder** to `app/` inside the course folder. Keep the kit beside your courses, never inside one:

   ```
   my-courses/
   ├── revision-kit/
   └── FIN201/
       ├── materials/     ← slides, notes, past papers, test banks
       ├── course-src/    ← notes, cards, questions and figures before the build
       └── app/           ← this folder
   ```

2. Give your agent the folder and say what's in scope (`"lectures 1–5 for the midterm"`). Point it at:
   * the lecture slides (PDF/PPTX),
   * any question banks, past papers or quizzes (Word/PDF),
   * the exam format if you know it (MCQ only? calculations? essays? how long?).
3. Your agent fills in `course/course.js` (following `references/course-schema.md` in the kit) and `index.html`:
   * `id`, `code`, `title`, an accent colour, chapters and sections, and `credits` for the people whose material it uses (ask them first);
   * **notes** per chapter (from the slides, exam-focused, with traps);
   * **key ideas** cards with stable `id`s (`k-<ch>-<NN>`);
   * **questions**: the bank imported as-is, slide questions, and authored questions in whatever types the exam needs, with `origin`, `ref`, `why`, `whyBy`, `skill`, and `dup` where appropriate;
   * **figures** for key concepts drawn with `scripts/figkit.py` (with wide + narrow phone layouts `fig has-n`), checked with `scripts/figprev.py`, plus exhibits cropped into `course/figures/`;
   * icons and the share image with `scripts/make_icons.py`, and the `<title>` and Open Graph tags by hand in `index.html` (see `references/sharing.md` in the kit).
4. Finish every build by stamping and running the checks (or build straight from `course-src/` with `python3 scripts/build_course.py ../FIN201/course-src ../FIN201/app`). Run these from the kit folder; `<app>` is `../FIN201/app`:
   * `python3 scripts/check_course.py <app>/course/course.js --strict`
   * `python3 scripts/search_check.py <app>`
   * `python3 scripts/phone_check.py <app> --widths 320,375`
   * `python3 scripts/stamp.py <app> --tz <timezone>` (always last)
5. Open `index.html` locally to verify, then upload to any static or PHP host (below) and share the link. To roll out a newer engine across existing course apps later, run `python3 scripts/update_courses.py assets/template ../ECON101/app ../FIN201/app --tz <timezone>`.

To add chapters later (e.g. after the midterm), append to `chapters`, `sections`, `notes`, `cards` and `questions`. Existing progress is untouched as long as question and card `id`s stay the same (or include old IDs in `aliases`).

## What the app does

| Screen | What it's for |
|---|---|
| **Cover and setup** | First visit only. A full-screen Cover, then five short steps: scope, appearance, exam dates and pace, backup or sync, and how to study. It can be skipped, and replayed from Settings. |
| **Home** | One next step, Quick 5, the exam countdown with today's count, and a strip of sections. Fits one screen on a desktop. |
| **Sections** | Every chapter and section with bank coverage and Seen / Checked / Solid marks. |
| **A section** | Read · Check · Keep: short numbered beats with a figure or table, quick checks right after the part they test, then flashcards, formulas and traps. On desktop a sections spine stays on the left, and a Keep drawer opens on the right on wide screens. |
| **Practise** | One hub: **Practice questions** (Continue, Weak spots, Mistakes), the timed **Mock**, **Formulas**, and past papers, methods or frameworks, written answers and *Which method?* where the course has them. |
| **Search** | `Ctrl K`, `/` or the search button. Whole words, plurals, abbreviations and small typos across notes, cards, formulas and questions. |
| **Settings** | App colour (the course's own or six calm ones), theme, text size (90–150%), study plan and Replay setup tour; then sync and backup, study tools, install, about and credits, Classic layout and reset. |
| **Source line** | Every question shows where it came from: source, file, page and item number. |
| **Credits** | The lecturer and note-takers, when the course lists them in `credits`. |
| **Figures** | Numbered figures with captions, a zoom viewer, and separate wide and phone drawings. |
| **Install and offline** | On `https`, the app installs to the home screen, works offline and updates itself without interrupting a mock exam, a half-written answer or setup. |

Keyboard: `1–9` or `A–E` answer · `G` or `F` not sure · `Enter` check / next · `← →` move · `J` / `K` next / previous section · `Ctrl K` search.

**Icons:** [Phosphor](https://phosphoricons.com) Duotone, MIT licence, built into `engine/app.js`.

## Hosting on a static or PHP host

1. Always run `python3 scripts/stamp.py <app> --tz <timezone>` before packaging so `updated`, `build`, and `?v=` cache-busters are fresh.
2. Create a folder for the subject on your host (e.g. `public_html/econ101/`) and open it in the host's file manager.
3. Upload **everything except** `README.md`, `SCHEMA.md`, `DESIGN.md` and `CHANGELOG.md` — **make sure `.htaccess` is included**: `.htaccess`, `index.html`, `sw.js`, `manifest.webmanifest`, `icons/`, `engine/`, and `course/`.
   - **Tip:** If uploading a `.zip` and extracting on the host, create the zip so dotfiles (`.htaccess`) are included, or turn on "Show hidden files" in File Manager to verify `.htaccess` is present.
4. Visit `https://yourdomain/econ101/` and purge any host/CDN page cache after uploading an update.
5. On a PHP host, sync needs nothing else: PHP is on by default. The first sync creates `engine/sync-data/` with its own `.htaccess` blocking direct access. If sync says `"HTTP 500"`, make sure `engine/` is writable (permissions `755`).

Each person's progress stays in their own browser. Nobody needs an account.

### Sync codes
Settings → Sync & backup → **Create a sync code** gives a code like `K7QM-2XRP-W9DT`. Type the same code on your phone and progress merges both ways, per question, so the newest answer wins and nothing gets wiped. Friends who don't create a code just use the app locally. Anyone who knows a code can change that progress, so treat it like a password. **Backup file** (download / restore) works everywhere, including when the app is opened as a local file, and also carries your settings: scope, exam dates, colour, theme, text size and daily goal. Sync carries progress only.

## Helper scripts

They live in the kit's `scripts/` folder, not in each app:
* `stamp.py`: stamps `updated`, `build`, and `?v=` query strings into `course.js` and `index.html` (`--check` verifies).
* `figkit.py` & `figprev.py`: theme-aware responsive SVG figures (wide + phone `has-n`) and Playwright visual/size checks.
* `make_icons.py`: favicon, home-screen icons and, with `--name`, `manifest.webmanifest`. It draws the 1200 × 630 link-preview image `icons/share.png` only when you add `--share` (with `--title`, `--subtitle` and `--code`). Look at the result before you publish it.
* `check_course.py`: validates `course/course.js` and `index.html` preview tags (`--strict` for references, figures, and exhibits).
* `search_check.py`: tests `C.searchTests` in Playwright.
* `phone_check.py`: tests phone widths (`320,375`), horizontal overflow, first-visit setup, and overlapping buttons.
* `check_schema_docs.py` & `check_versions.py`: check engine/schema/version consistency in the kit.
* `fixvml.py`, `parse_bank.py`, `check_why.py`, `crops.py`: Cengage/ExamView-style Word test-bank helpers.

# Changelog: revision-app-builder skill

Versioning: MAJOR = breaking change to the course schema or workflow · MINOR = new capability · PATCH = fixes and wording.

## 3.7.0 (2026-12-27)
- Requires engine 5.3.0. **Run `update_courses.py` on apps you have already built:** it fixes fill-the-gaps questions, which showed an essay box that didn't belong there.
- **Someone looks before you hand it over.** The new visual review (`scripts/visual_review.py`, guide in `references/visual-review.md`) takes pictures of every page on a computer and a phone. A reviewer who didn't build the app judges them as a student would. Careless reports are refused, faults are fixed and looked at again, and only changed pages come back.
- **Fifteen rules, each from a real complaint:** nothing flashes, every choice shows its effect, the words never frighten, no walls of text, show the idea before explaining it, and more. When a student reports something new, it becomes a rule.
- **New courses must pass before the upload zip is made.** Courses that were already live get a reminder.
- `tests/t_walk.py` presses every setting and setup choice, slows files down to catch flashes, reads every exam situation and fills the app with content that is too long.

## 3.6.0 (2026-12-26)
- Requires engine 5.2.0. **Run `update_courses.py` on apps you have already built.** Pictures need the new engine; content and progress stay as they are.
- **Every section opens with a picture.** The new `scripts/pictokit.py` draws whiteboard-style illustrations from the course's own numbers: a balance, two cases side by side, before and after, a chain or loop, a deciding question, a scale between extremes, people out of a hundred, piles, stacks, a timeline, and how strongly one thing answers another. Each comes with a phone drawing and 141 icons to choose from.
- `references/visuals.md` explains which picture suits which idea. `check_course.py` lists the sections that still have none, and the verification loop checks what each picture claims.
- Method pages now show each step beside its worked numbers. Start the example's lines with `Step 1:`, `Step 2:` to get this.

## 3.5.0 (2026-12-26)
- Requires engine 5.1.0.
- **Mid-semester / final-exam transitions:** courses can now mark earlier chapters `defaultOff: true` (starting disabled for both new and existing students, including in Setup step 1, while staying re-enableable) and publish an announced `exam` with `id`, optional `time`, and `chapters` that automatically reaches existing devices once without overwriting manual student edits.

## 3.4.0 (2026-12-27)
- Requires engine 5.0.0. **Run `update_courses.py` on apps you have already built** to give them the new layout; content and progress stay as they are.
- The screen model describes the new layout: a side menu that lists each course's own modules, the section map, one-tap sets and the Settings window.
- `phone_check.py` walks every section, method, module and Settings page, and the longest question of each type before and after checking.

## 3.3.0 (2026-12-26)
- Still needs engine 4.3.0. Apps you have already built don't change.
- **Someone else checks the work.** A new verification loop (`scripts/verify_loop.py`, guide in `references/verification.md`) gives a second reader the sources and the questions without the answers. They answer for themselves, and the script compares.
- **Charts are read, not assumed.** Every figure is drawn in both layouts and handed over as an image. The reader lists what it shows, and a report that misses numbers in the drawing is refused.
- **It keeps going until it's clean.** Mistakes are fixed and checked again, a dispute goes to a second verifier, and after three rounds the person decides. One wrong question means the rest of that file is checked too.
- **Only new work is checked.** Verdicts are saved in `course-src/verification/ledger.json`, so adding a lecture reopens only what changed.
- `verify_loop.py lint` finds figures whose phone and desktop drawings disagree, captions with numbers that appear nowhere else, and uneven tables.
- This replaces "check by risk" in phase 5.

## 3.2.0 (2026-12-24)
- Still needs engine 4.3.0. Apps you have already built don't change.
- **Check your tools first.** `scripts/preflight.py` lists everything that is missing (LibreOffice, Poppler, Python packages) before the work starts, so you're asked once instead of halfway through.
- **Import a question bank with one command.** `scripts/import_bank.py` turns a Word test bank or a plain JSON list into questions, exhibits, a template for the explanations, and a list of questions that need a closer look.
- **Add material mid-semester safely.** A new seven-step workflow finds only the new files, tells you what will change, adds to the course without renumbering anything, and compares the result with the live version (`check_course.py --baseline`) so students keep their progress.
- **Sounds like your lecturer.** The agent writes a short Lecturer Brief first (notation, rounding, favourite examples, exam traps, known slide errors) and reads it before writing any notes or explanations.
- **Builds can stop and resume.** A ledger, `sources.json`, records which pages of which file have been used, and shows any that were missed.
- **Big courses.** The new `references/chunking.md` covers courses with 5 or more chapters or 200 or more questions: read decks in batches, write chapters in parallel without clashing ids, then build and review in one place.
- **Better checking.** Every risky question (scanned, handwritten, with an equation or figure, or with a doubtful answer key) is checked against its source, plus a sample from each chapter. This replaces "10 random questions". Unreadable text marked `[?]` can't be shipped.
- **Calculations stay checked.** Saved scripts in `course-src/verify/` recompute the numeric answers on every build.
- **Explanations must fit their question.** `check_why.py` rejects filler, one that could sit under a different question is rewritten, and a doubtful answer key is flagged instead of explained away.
- **One rule when sources disagree,** now the same in every guide: the lecturer decides scope, definitions and grading conventions; verified arithmetic beats a typo; and the app always shows the disagreement.
- New recipes for multi-column PDFs, spreadsheets and solver output, noisy transcripts, handwriting, and bilingual material.
- Class-notes sections are marked with `kind: "class"`, not guessed from a title that starts with "From". Every card needs its own fixed `id`.

## 3.1.0 (2026-12-24)
- Requires engine 4.3.0.
- **Credits.** A course can name its lecturer and note-takers in `credits`. The agent notes authors as written in the files, asks before showing any name, and offers first names or none. Names stay out of link previews and section footers. `attribution: false` hides the Revision Kit link.
- **A shorter checkpoint.** One message: lines to confirm, then at most five questions. Every item has a default, so "go" is a complete answer.
- **One folder layout.** `ECON101/{materials,course-src,app}`, with `revision-kit/` beside it rather than inside it, so the kit is never mistaken for course material.
- **Set up once.** New `requirements.txt`, virtual environment steps, and Node listed as a requirement.
- The screen model describes engine 4.3: Cover, five-step setup, single-screen Home, the new Settings sheet, six calm colours and Phosphor Duotone icons.
- **Safer builds.** `build_course.py` keeps the card ids you wrote, so adding a card no longer moves anyone's saved progress to a different card. It also accepts questions with several exhibits, and more ways of writing YAML.
- **Stricter checks.** `check_course.py` checks credits and fails when the sample course's title, link address or app name is left in a real course. `check_schema_docs.py` reads both engine files. `check_versions.py` covers every place a version is written. `search_check.py` warns below 15 search tests.
- `make_icons.py` centres the letter on its visible shape, and `--share` draws the link-preview image.
- `update_courses.py` also updates the fonts an existing course loads.
- `references/visuals.md` no longer points to figure builders that don't exist. It has a tested recipe for drawing any custom figure in both layouts.
- `references/course-schema.md` documents `credits`, `attribution`, `theme.accentInk`, `noPairWith` and the settings that stay on a student's device.

## 3.0.1 (2026-11-24)
- Requires engine 4.2.0.
- Screen model updated: Practise and Exam are one **Practise** hub (Practice questions card first, then mock, Formulas, papers, Methods, Written answers, Which method?); the phone bar is Home · Sections · Practise · Search; the onboarding tour is described.
- Fixed the engine version stated in the Versions rule.

## 3.0.0 (2026-11-21)
- Requires engine 4.1.0.
- **Procedural courses** (new workflow branch): Phase 1 classifies each subject as reading, procedural or mixed, and the checkpoint states what that changes. `references/procedural.md` holds the rules for procedural chapters: Methods as the spine, a worked example followed by a fresh-number check, `steps` on multi-step questions, practice papers that keep every sub-part (formulate, graph, explain as self-marked `short`), a "Written answers" essay section, beginner scaffolding allowed past the word cap, and an errata routine for source mistakes.
- New question field `steps` (documented in `course-schema.md`); `check_course.py` validates it and warns when an inline check's answer is printed above it.
- `build_course.py` reads `cards/*.json` and expands `<!--fig:id-->` inside questions (`stem`, `work`, `model`, `why`, `steps`) and the essay section, so model answers can carry graphs.
- `references/visuals.md` adds the LP graph, payoff/regret table, decision tree and forecast-error table patterns; `references/extraction.md` covers importing written problems whole.
- Reference build: a quantitative business analysis course.

## 2.9.0 (2026-11-17)
- `SKILL.md` catches up with everything added after 2.8.0: Formulas as its own destination, per-student **exam events** (quiz / midterm / final, optional chapters, "No exam dates"), and updates that apply by themselves on open or on return (with the one-off 3.x → 4.x bridge). The checkpoint now asks for all upcoming assessments and their chapters.
- New section **Working on the engine or this skill**: plan the change first (problem, fix, proof, Done checklist), `DESIGN.md` before CSS, one implementation per pattern, migrations with fixtures, the proof suite, and the release order.
- The file map lists `tests/` and `check_contrast.js`. Removed a machine-specific Python path from the phone check step.

## 2.8.0 (2026-11-15)
- Requires engine 4.0.0 (new section-first layout is now the default; Classic layout remains selectable in Settings for one release).
- `SKILL.md` describes the 4.0 layout and screen model (Section page with Read · Check · Keep and inline checks, Sections map, Home next step + Quick 5, Practise three doors, Exam hub + Cram sheet, new two-pane Settings, desktop spine + drawer + `J`/`K`), points to `assets/template/DESIGN.md` as the design source of truth, and makes the plan-08 section authoring model and `--strict` / `search_check.py` / `phone_check.py` / `tests/run_all.py` checks the standard flow.
- `references/course-schema.md` documents `C.layout` (`"classic"` default opt-out) and `U.classic` (per-device Settings switch), replacing `C.labs` / `U.labs` (automatic 4.0 migration keeps `U.labs === true` users on the new layout and preserves all 3.x progress).
- `scripts/phone_check.py` checks the 4.0 layout by default and keeps `--classic` for Classic checks; `tests/t_labs_nosections.py` + `tests/fixtures/course-nosections.js` verify no-sections fallback; `tests/t_labs_e40.py` verifies 4.0 switch-over and migrations.

## 2.7.0 (2026-11-15)
- Requires engine 3.5.0 (notes split into beats, inline checks, prediction prompts, quiet sources, Seen marks and the Labs switch).
- **Section content model.** `build_course.py` reads `<p class="lede">`, `<h4 id="b-…">` beats, `<!--check:id-->` placeholders, `<details class="try">` and `<footer class="src">`, and writes `sections[].lede/beats/checks/minutes/kind`, `q.beat` and `C.secAlias`. A section's `merged` list folds a class-notes section into the one that absorbed it and retags its questions, cards and formulas.
- `check_course.py` errors on a missing or wrong card/formula `sec`, a bad check or beat id, a section with questions but no checks, more than five checks, or a misplaced `qcheck`; it warns on over-long sections or beats, adjacent figures, a table and figure in one beat, source chatter in the body, and a lede over 30 words. New `tests/t_check_course.py` and `tests/fixtures/sections_bad.js`.
- `references/visuals.md`: the beat rule replaces the per-section figure quota — one table or one figure per beat, never two figures in a row, never a table and a figure for the same idea. A table-led beat needs no figure.
- `SKILL.md` phase 4: the beat grammar, 3–5 checks after the beat that teaches them, prediction prompts, class-notes folding and source footers. `references/course-schema.md` documents the new fields and markup.
- A course re-cut is a separate content build; the tooling and rules are ready for it.

## 2.6.0 (2026-11-14)
- Requires engine 3.4.0 (Likely status and "I guessed", answer-key regrade, phone search button, Prev/Next under the card and swipe, mock grid sheet, real text scale, safer sync).
- New `scripts/build_course.py`: builds a course from `_source/course.yaml`, notes, questions, bank, explanations and figures, then checks and stamps it. First course migrated as proof (identical output).
- New `scripts/update_courses.py`: copies a newer engine into course apps, re-stamps, runs the checks and writes `<course>-upload.zip`.
- `figkit.py` gains pair builders (`fig_pair`, `chain`, `compare`, `bars`, `timeline`, `sd_figure`) that make the wide and phone layouts from one call.
- One schema document (`references/course-schema.md`), kept honest by `scripts/check_schema_docs.py`; `scripts/check_versions.py` checks version numbers agree everywhere; `scripts/check_contrast.js` checks dark-mode accent contrast.
- Script fixes: `stamp.py --check`, true/false bank answers in `parse_bank.py`, `check_why.py` arguments and rules, `figprev.py` options, `crops.py` temp folders, `phone_check.py` button-overlap probe, and many new `check_course.py` checks (junk exhibit text, `dup`, `whyBy`, phone figures, link-preview tags).
- `tests/run_all.py` runs the whole test suite against any app folder.

## 2.5.0 (2026-11-14)
- New `scripts/stamp.py`, the last step of every build: stamps `updated` (date and time) and `build` (content code) into `course.js`, adds `?v=` cache-busting to `index.html`, and adds `.htaccess` cache rules. Fixes "content updated" showing a stale hand-written month.
- New **Publishing an update** section: stamp, zip with dotfiles, extract over the old folder, verify the live site, purge host cache, and what phones on older engines will see (switch on the second open).
- The account-saved copy of the skill is a snapshot: after every skill change, propose the update to the person's account. The repo stays the source of truth.
- Requires engine 3.3.2 (Settings shows the content date and build code).

## 2.4.1 (2026-11-14)
- Bundles engine 3.3.1: an update notice ("A new version is ready", Update / Later) whenever a newly published version is detected; never during a mock exam. Delivery step explains publishing updates.

## 2.4.0 (2026-11-14)
- New `references/sharing.md`: every app gets its icon set, a course-specific static `<title>` and description, Open Graph and Twitter tags, and a 1200 × 630 share image, so links shared in WhatsApp and other chat apps show an image, title and description.
- The checkpoint asks where the app will be hosted (absolute URLs are required for previews); the build step makes the share image and writes the tags.

## 2.3.0 (2026-11-14)
- Requires engine 3.3.0 (selection markers, option shuffle, install card, motion, phone figures, figure viewer, exam date and daily plan, weak spots, difficulty and skill filters, duplicates, optional spaced return).
- Checkpoint asks for the exam date and whether to write explanations for bank questions.
- New phase-4 step: AI-written explanations for every bank MCQ, with `scripts/check_why.py` to validate them.
- Every figure now needs a phone layout (`@fig_n`, `figure(..., narrow)`); `scripts/figprev.py` previews and checks them. `check_course.py` accepts `fig has-n` figures.
- `BACKLOG.md` holds parked ideas (sharing with a larger group, offline, product).

## 2.2.1 (2026-11-08)
- Bundles engine 3.1.2 (sync codes are verified before a device links; `sync.php` gains `join` and `create` modes). When updating a hosted app, upload `engine/sync.php` together with `engine/app.js`.

## 2.2.0 (2026-11-08)
- Requires engine ≥ 3.1.1 (phone fixes: source lines wrap, content tables scroll sideways, filters fit, formulas don't break mid-term, floating buttons hide while scrolling down, tour cards stay on screen and point to More for sections that live there, a tour step for optional sections).
- New `scripts/phone_check.py`: walks every tab, mode, overlay and the tour at 320 and 375 px and fails on anything wider than the screen. Phase 5 now requires it.

## 2.1.0 (2026-11-07)
- Requires engine ≥ 3.1.0.
- **Optional sections**: Past papers, Formulas, Frameworks, Essay prep. The inventory phase counts evidence for each; the phase-2 checkpoint lists all four with what was found and a recommendation, and the person chooses. Phase 4 says how to fill each one.
- **Search quality**: `searchAliases` and 15–20 `searchTests` per course; new `scripts/search_check.py` runs them through the real search.
- Phase 2 now asks up to five questions.

## 2.0.0 (2026-11-07)
- The repository root is now the skill folder (`SKILL.md` at the top level).
- Requires engine ≥ 3.0.0: one approved look (the `theme.skin` field and the three looks are gone), figures, favicon/PWA.
- **Figure standard**: at least one figure per section, built with the new `scripts/figkit.py` (theme-aware SVG, computed geometry), wired in with `<!--fig:id-->` placeholders and numbered per chapter. `references/visuals.md` rewritten around it, with a pattern library and a contact-sheet quality check.
- **Scope rule**: only chapters the person confirms were taught; a bank or deck existing is not evidence. Map class-note sessions to lectures and chapters during inventory.
- New `scripts/make_icons.py`: favicon, PWA icons and `manifest.webmanifest` from a letter and the accent.
- `check_course.py --strict` now requires a figure in every section and flags leftover placeholders and old `figure.diagram` blocks.
- Phase 2 no longer asks the person to choose a look.

## 1.0.0 (2026-11-07)
- First release. Five phases: inventory → outline and decisions (checkpoint) → extract and import → notes, visuals, cards and questions → build and verify.
- Requires engine ≥ 2.0.0 (origin/ref per question, sources, looks, tour).
- References: course schema, extraction recipes (PDF, PPTX, DOCX test banks, images, class notes), visuals pattern library.
- Scripts: `check_course.py` (validator, `--strict` for traceability and visuals), `parse_bank.py`, `crops.py`, `fixvml.py`.
- Bundled template: `assets/template/` (engine 2.0.0).

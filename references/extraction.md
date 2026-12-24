# Getting content out of each file type

Always keep **page numbers**: every question's `ref.page` and every class-notes citation depends on them. Work on copies, never the originals.

## Before you start: preflight and the ledger

**Check the tools once.** Run `python3 scripts/preflight.py` from the kit's root before opening any file. It lists the tools that are missing (LibreOffice for `.doc`, Poppler for PDFs, `python-pptx`, `lxml` and so on) with the exact install commands. `--require-extract` makes it fail when a file type can't be read. Send the person everything that needs installing in **one message**, rather than stopping halfway through for each one.

**Keep a ledger: `course-src/sources.json`.** One entry per source file, written in Phase 1 and updated as you work:

```json
[
  { "file": "materials/slides/Lecture 4.pdf",
    "sha256": "9f2c…",
    "pages": 63,
    "ch": "ch4",
    "status": "partial",
    "produced": ["pp. 1–25: digests/ch4.md", "pp. 26–50: digests/ch4.md"] }
]
```

| Field | Meaning |
|---|---|
| `file` | Path relative to the course folder, spelled exactly as in `ref.file`. |
| `sha256` | The file's full hash (`sha256sum`, or `shasum -a 256` on a Mac). A different hash means the file changed since you read it. |
| `pages` | Pages, slides, or sheets in the file. |
| `ch` | The chapter it feeds. Use a list when it covers several. |
| `status` | `pending` (not read), `partial` (some pages done) or `done` (every page read, and used or deliberately skipped). |
| `produced` | What each page range became. Start each line with its pages, because the build reads them to list the gaps. Record skipped ranges too: `"pp. 60–63: skipped, bibliography"`. |

It does three jobs: a stopped build resumes at the first page not covered, the coverage audit that `build_course.py` prints finds slides nobody used, and a mid-semester update sees at once which files are new. It is a build file only: the app never reads it, and it is separate from the `sources` list in `course.yaml`.

## PDF (slides, notes, papers)
* Text with layout: `pdftotext -layout file.pdf out.txt`. Pages are separated by form feeds (`\f`), so `split('\f')` gives page *n* at index *n−1*.
* **Two or more columns:** don't use `-layout`; it prints line 1 of every column side by side and mixes the sentences. Read text blocks with PyMuPDF and sort them by column, then from top to bottom:

  ```python
  import pymupdf
  page = pymupdf.open(path)[n - 1]
  mid = page.rect.width / 2
  blocks = [b for b in page.get_text("blocks") if b[6] == 0]       # text blocks only
  blocks.sort(key=lambda b: (b[0] >= mid, b[1]))                    # left column first, then down
  text = "\n".join(b[4] for b in blocks)
  ```

  If the columns still come out mixed, the file stores its text row by row, so a block spans both columns. Sort single lines the same way instead: take each `line["bbox"]` from `page.get_text("dict")`. Full-width titles and tables cross the middle, so take them out first and put them back by their height on the page. For three columns, group blocks by their left edge (`b[0]`) instead of `mid`. Compare one page with its rendered image before trusting the rest.
* Find a slide by text: search each page for a key phrase and record the page number.
* Diagrams on slides: render the page (`pdftoppm -f N -l N -r 150 -png`) and **look at it** before describing or redrawing it. Don't guess what a figure shows from its caption.
* Scanned PDFs (no text layer): OCR (`ocrmypdf` or `tesseract`), or read the rendered page images yourself if you can view images. Every OCR'd question gets checked against its page in Phase 5, so give each one a `review` note (see the import below).

## PPTX
* `python-pptx`: iterate `prs.slides`, read `shape.text_frame` text and `shape.table`, and keep the slide index as the page. Speaker notes (`slide.notes_slide`) often hold the lecturer's emphasis.
* Or convert to PDF (`soffice --headless --convert-to pdf`) and use the PDF route.

## DOCX / DOC test banks (ExamView / Cengage style)
Typical layout: numbered stem → `a.` `b.` `c.` `d.` options (often in a layout table) → `ANS: C  PTS: 1  DIF: 2  REF: 4-2` → `NAT/LOC/TOP/MSC` metadata. Figures and data tables appear once, captioned "Figure 4-3" / "Table 10-2", before the questions that say "Refer to…".

**Start with `scripts/import_bank.py`.** One command per chapter takes a Word test bank, or questions you already have as JSON, to files the build reads:

```bash
# Word bank with figures: repair the drawings, make the PDF, then import
python3 scripts/fixvml.py "Chapter 4.docx" fixed.docx
soffice --headless --convert-to pdf fixed.docx
python3 scripts/import_bank.py "Chapter 4.docx" --ch ch4 --out ../ECON101/course-src/bank/ch4 \
  --pdf fixed.pdf --figures ../ECON101/app/course/figures \
  --ref-file "materials/test-bank/Chapter 4.pdf" --sections ../ECON101/course-src

# Questions you transcribed or already have as JSON
python3 scripts/import_bank.py --from-json ch4.json --ch ch4 --out ../ECON101/course-src/bank/ch4 \
  --ref-file "materials/test-bank/Chapter 4.pdf"
```

* An old `.doc` must be converted first: `soffice --headless --convert-to docx`.
* `--profile auto` (the default) tries both layouts and keeps the better one. Force `examview` for the Cengage layout above, or `generic` for typed `1.` stems, `a.` or `A.` options and `Answer: B` keys, if the counts look wrong.
* `--pdf` finds each question's page, and `--figures` also crops its exhibits. Put that PDF at the `--ref-file` path, so the reference opens. Without a PDF, give the pages with `--pages`.
* `--sections` accepts only section ids that exist in `course.yaml`; `--sec-map` translates the bank's section numbers to yours.
* JSON input is a list of questions, or `{"questions": [...], "exhibits": {...}}`. Options can be a list or `{"A": …}`, and the answer an index from 0, a letter, true/false or the option's own words.
* **The importer can't tell that text came from a scan.** On every question you OCR'd or read from handwriting, add `"review": "handwriting: 4.5 could be 45"` in the JSON, so it lands in the review queue.

It writes four files to `--out`. Keep one folder per bank:

| File | What to do with it |
|---|---|
| `questions.json` | Nothing: `build_course.py` reads it from `bank/<name>/`. Make hand repairs here. |
| `exhibits.json` | Nothing: read the same way. The figures and tables, keyed by exhibit id. |
| `why_template.json` | One empty entry per question without an explanation. Fill it in and save it as `why/<ch>.json` (Phase 4). |
| `review_queue.json` | Every question that needs checking, with the reasons: `[?]` marks, equations and symbols, linked exhibits, recovered or missing keys, uncertain pages, your `review` and `doubt` notes. **Phase 5 checks every one.** Add an entry when you repair something by hand. |

**Ids go by position, so never import over a bank students are using.** The script refuses to overwrite one unless you pass `--force`. For extra questions, import only the new ones into a new folder, with `--start` above the last number used (`--out …/bank/ch4b --start 297`).

When a bank doesn't fit either profile, or you need to repair one step, do it by hand:

1. `.doc` → `.docx` first: `soffice --headless --convert-to docx`.
2. `scripts/parse_bank.py bank.docx <chapterId> out.json` walks the XML in order and outputs stems, options, answer, metadata, and exhibits, each question linked to the exhibit its stem names ("Refer to Table 4-1"). The build can't read this file directly: pass it to `import_bank.py --from-json` when your repairs are done.
3. Figures are usually drawn with Word shapes (VML), not images. Render them:
   * `scripts/fixvml.py in.docx fixed.docx`, then `soffice --headless --convert-to pdf fixed.docx`. LibreOffice mis-draws the VML relative-move command, which turns sloped curves flat; the fix rewrites it.
   * `pdftotext -bbox-layout fixed.pdf bbox.html`, then `scripts/crops.py fixed.pdf bbox.html out.json figures/ <prefix>` crops each exhibit (region between the previous question's metadata and the first question using it), at 200 dpi.
   * Look at the crops (contact sheet) and fix any that are empty or clipped.
4. Known repairs to check every time:
   * metadata (`PTS:` `DIF:` `REF:`…) stuck to the end of a stem or option. Strip it with `\s*\b(ANS|PTS|DIF|REF|NAT|LOC|TOP|MSC):.*$`.
   * an answer letter sitting in the stem (`… C DIF: 2`) when `ANS:` was in another cell.
   * options that are graphs (crop the option area as one exhibit, options become "Graph a/b/c/d").
   * data tables split into numbered list items (rebuild as one `<table>`).
   * label mismatches ("Refer to Table 10-3" when the table is captioned 10-4). Normalise to the exhibit's real label.
   * hyphenation from line breaks (`differ- ent`).
5. Page references: question numbering often restarts per section, so match each parsed question to the rendered PDF by its stem text, then record **that PDF's page and printed number**. Ship the rendered PDF with the course (e.g. `Questions Bank/PDF/`) so `ref` points at a file the person can open.
6. Metadata worth keeping: `DIF` → `diff`; `REF` (textbook section) → `sec`, mapped to your notes sections; `MSC` (Definitional / Interpretive / Applicative / Analytical) → `skill`.

## Spreadsheets and solver output (Excel, CSV, POM-QM, SPSS, Minitab)
* Read cells, not screenshots: `openpyxl.load_workbook(path, data_only=True)` for values, and once more without `data_only` for the formulas, which show the method. Use `csv` for CSV. `data_only` returns `None` for a file that was never opened in Excel; convert it with LibreOffice first.
* Record the sheet and range as the `ref`: `page: "Sheet2"`, `item: "B3:F9"`.
* **Split the inputs from the answers.** The raw input table goes in the stem or an `exhibit` (`<table class="xt">`). Solver output (optimal values, shadow prices, coefficients, p-values, a "Solution" column) is the answer: it goes in `parts`, `work` or `model`, never in the stem. A question that asks the student to *read* a printout is the exception: show the printout, and ask for something it doesn't state outright.
* Recompute the solver's result in `verify/` and use the lecturer's rounding. Programs often show more decimals than the exam expects.

## Images, photos, handwriting and scans (past papers, whiteboards)
View them yourself if you can. Transcribe questions exactly, and keep the photo filename and any visible page or question number as the `ref`.

* **Mark what you can't read.** Put `[?]` right after the uncertain word or number: `cost per unit 4.5[?]`. Don't guess: a wrong digit looks as confident as a right one.
* Resolve each one from the slides, the worked answer, or by recomputing. If it's still unclear, ask the person: list all of them in one message with the file and page.
* **No `[?]` may reach the app.** `check_course.py --strict` fails while one is left.
* Give every question you read from handwriting or OCR a `review` note, so it reaches `review_queue.json`.

## Past papers and written problems (procedural exams)
* Transcribe the problem whole: the raw scenario, its data table, then every sub-part `(a)`, `(b)`, `(c)` in the paper's order. Each sub-part is a question — `num` when it asks for numbers, `short` when it asks to formulate, graph or explain.
* Keep the data table as an `exhibit` (`<table class="xt">`). If the stem repeats the model — constraints already written, a payoff table derived from the prose, an equation — that is the worked solution, not the question: strip it.
* Graphs in the model answers are the answer layout the notes must teach. Render that page at 200 dpi and look at it (axes, labels, shading, labelled corners) before drawing it again with figkit (see `visuals.md`, procedural answer formats).
* Put the printed sub-part in `ref.item` (`"P1(a)"`), so each part can be traced back to the paper.

## Class notes, minutes and transcripts
* They are a different voice from the slides: what the lecturer *said*, the class examples, and often a "corrections" section. Lift:
  * worked examples → `num` questions (`origin:"notes"`)
  * "watch out" / corrections → `tf` or `mcq` traps, plus `callout trap` in the notes
  * formulas → cards
  * repeated phrases, exam hints and notation → `lecturer.md`
* Cite the file and pages in the notes' source footer ("Class minutes, pp. 12–21").
* **Noisy transcripts:** remove timestamps, filler and false starts, but keep the lecturer's own wording for definitions, warnings and exam hints. Record the timestamp or page as the `ref` before you strip it.
* **Check every number against the slides.** Speech recognition mishears "fifteen" and "fifty", and drops minus signs. If the slides don't have the number, recompute it or mark it `[?]`.
* A speaker or author goes in `credits` only after the person agrees at the Phase 2 checkpoint, never from the transcript alone.
* If the notes contradict the slides, follow the authority order below.

## Bilingual and non-Latin text (for example Arabic and English)
* Keep everything in **UTF-8** from start to finish: `encoding="utf-8"` on every `open()`, and `ensure_ascii=False` in `json.dump`. Never transliterate or strip accents.
* Look at the rendered page. PDF extraction can reverse right-to-left text or break joined letters; if it does, use OCR with the right language (`tesseract -l ara+eng`) or read the page image.
* Wrap right-to-left passages in `<span dir="rtl" lang="ar">…</span>`, or use a `<p>` with the same attributes.
* Notes, cards and multiple-choice questions show Unicode text correctly. **Search and fill-in-the-blank matching in engine 4.3 are built for Latin letters**, so add the English term beside the other language, use `mcq` or `match` instead of `cloze` for non-Latin answers, and tell the person about the limit.

## When sources disagree: the authority order

This is the one rule for conflicts. `SKILL.md` and `procedural.md` both point here.

1. **For exam scope, definitions and grading conventions:** follow the **lecturer's explicit guidance** (live remarks, syllabus, model answers), and add a `Sources disagree` callout noting how the textbook or the bank differs.
2. **For objective arithmetic or formula errors on slides or in bank keys:** never silently hide the error.
   * **Publisher bank:** keep the bank's original answer key **only if the exam reuses that bank verbatim**, and flag it in the final report and in the `doubt` field.
   * **Worked problems and procedural past papers:** grade the **mathematically verified value**, and add a `Sources disagree` callout showing the slide's typo.

```html
<div class="callout"><span class="lbl">Sources disagree</span>Slide 36 shows 2.83; the correct working gives 2.75. This app grades 2.75.</div>
```

If you don't know whether the exam reuses the bank, ask at the checkpoint. A rounding rule is a convention (rule 1); a sum that doesn't add up is an error (rule 2). Record every conflict in `lecturer.md` with its file and page, and list them all in the final report so the person can ask the lecturer.

## Empty, corrupt or partial files
0-byte files, password-protected PDFs, and files still syncing from cloud storage: list them in the Phase 2 checkpoint and ask for re-uploads. Don't silently skip them.

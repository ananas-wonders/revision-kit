# Getting content out of each file type

Always keep **page numbers**: every question's `ref.page` and every "From class" note depends on them. Work on copies, never the originals.

## PDF (slides, notes, papers)
* Text with layout: `pdftotext -layout file.pdf out.txt`. Pages are separated by form feeds (`\f`), so `split('\f')` gives page *n* at index *n−1*.
* Find a slide by text: search each page for a key phrase and record the page number.
* Diagrams on slides: render the page (`pdftoppm -f N -l N -r 150 -png`) and **look at it** before describing or redrawing it. Don't guess what a figure shows from its caption.
* Scanned PDFs (no text layer): OCR (`ocrmypdf` or `tesseract`), or read the rendered page images yourself if you can view images. Mark OCR'd questions for spot-checking.

## PPTX
* `python-pptx`: iterate `prs.slides`, read `shape.text_frame` text and `shape.table`, and keep the slide index as the page. Speaker notes (`slide.notes_slide`) often hold the lecturer's emphasis.
* Or convert to PDF (`soffice --headless --convert-to pdf`) and use the PDF route.

## DOCX / DOC test banks (ExamView / Cengage style)
Typical layout: numbered stem → `a.` `b.` `c.` `d.` options (often in a layout table) → `ANS: C  PTS: 1  DIF: 2  REF: 4-2` → `NAT/LOC/TOP/MSC` metadata. Figures and data tables appear once, captioned "Figure 4-3" / "Table 10-2", before the questions that say "Refer to…".

1. `.doc` → `.docx` first: `soffice --headless --convert-to docx`.
2. `scripts/parse_bank.py bank.docx <chapterId> out.json` walks the XML in order and outputs stems, options, answer, metadata, and exhibits, each question linked to the most recent exhibit when its stem says "Refer to".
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

## Images / photos (past papers, whiteboards)
View them yourself if you can. Transcribe questions exactly, and mark uncertain words with `[?]` in a `.note` until confirmed. Keep the photo filename and any visible page/question number as the `ref`.

## Past papers and written problems (procedural exams)
* Transcribe the problem whole: the raw scenario, its data table, then every sub-part `(a)`, `(b)`, `(c)` in the paper's order. Each sub-part is a question — `num` when it asks for numbers, `short` when it asks to formulate, graph or explain.
* Keep the data table as an `exhibit` (`<table class="xt">`). If the stem repeats the model — constraints already written, a payoff table derived from the prose, an equation — that is the worked solution, not the question: strip it.
* Graphs in the model answers are the answer layout the notes must teach. Render that page at 200 dpi and look at it (axes, labels, shading, labelled corners) before drawing it again with figkit (see `visuals.md`, procedural answer formats).
* Put the printed sub-part in `ref.item` (`"P1(a)"`), so each part can be traced back to the paper.

## Class notes / minutes
* They are a different voice from the slides: what the lecturer *said*, the class examples, and often a "corrections" section. Lift:
  * worked examples → `num` questions (`origin:"notes"`)
  * "watch out" / corrections → `tf` or `mcq` traps, plus `callout trap` in the notes
  * formulas → cards
* Cite the file and pages in the notes ("From the class minutes, pp. 12–21").
* If the notes contradict the slides, say so in the notes and follow the source the lecturer marks.

## Empty, corrupt or partial files
0-byte files, password-protected PDFs, and files still syncing from cloud storage: list them in the Phase 2 checkpoint and ask for re-uploads. Don't silently skip them.

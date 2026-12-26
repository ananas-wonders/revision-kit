# Large courses: split the work

Use this when a course has **5 or more chapters, or 200 or more questions**. Decks of 100+ slides and banks of 300 to 1,000+ questions don't fit in one context: an agent that reads everything at once forgets the early slides and starts writing generic prose. Split the reading, then the writing, then bring it together in one place.

A smaller course doesn't need this. If your agent can't run sub-agents, follow the same steps one chapter at a time, in a fresh context per chapter.

## The order

| Step | Who | Output |
|---|---|---|
| 1. Inventory and checkpoint | lead | `sources.json`, `course.yaml` with `chapters` and `sections`, answers from the person |
| 2. Digest | one reader per deck, or the lead in batches | `digests/<ch>.md` |
| 3. Lecturer Brief | lead, from the digests | `lecturer.md` |
| 4. Import the banks | lead | `bank/<ch>/`: questions, exhibits, `why_template.json`, `review_queue.json` |
| 5. Write | one author per chapter, in parallel | that chapter's files only |
| 6. Integrate | one integrator | the built app, all checks passing |
| 7. Verify | one fresh verifier per chapter, then a reviewer | `verification/ledger.json`, PASS |

Don't start step 5 until the section ids in `course.yaml` and the Lecturer Brief are final. Changing either later means redoing chapters.

## 1. Digest in page batches

Read a large deck **25 to 30 slides at a time** and write each batch into `course-src/digests/<ch>.md` before opening the next. A digest is a compact, page-referenced record, not a summary:

```markdown
## Slides 26–50 · materials/slides/Lecture 4.pdf
- p.27 DEF demand: "quantity buyers are willing and able to buy at each price"
- p.31 TABLE demand schedule: P 0,1,2,3 → Q 12,10,8,6
- p.33 FIG shift vs movement: two parallel curves, arrow right, labels D1 D2
- p.38 EXAMPLE equilibrium: Qd = 100 − 2P, Qs = 20 + 2P → P = 20, Q = 60
- p.44 QUESTION "assess yourself" 3, answer on p.45
- p.47 TRAP "a price change never shifts the curve"
- p.49 UNCLEAR axis label unreadable → look at the page again
```

- Copy definitions, numbers, tables and formulas **exactly**. Compress only the prose around them.
- Record every figure and worked example with its page, so the author knows it exists.
- After each batch, update `status` and `produced` in `sources.json`. If the work stops, the next agent resumes from the first page that isn't covered.
- Aim for one or two lines per slide. A digest as long as the deck has saved nothing.

## 2. Give each chapter one author

One sub-agent per chapter, and each file has one owner. For chapter `ch4`:

| File | Holds |
|---|---|
| `notes/ch4.html` | the chapter's notes |
| `cards/ch4.json` | key-idea cards |
| `questions/ch4_*.json` | slide, class-notes and authored questions |
| `why/ch4.json` | explanations for the bank questions |
| `verify/ch4.py` | the saved calculation checks |
| `figures/ch4.py` | the chapter's pictures (one opens each section) and figures |

Shared files (`course.yaml`, `lecturer.md`, `sources.json`, `formulas.json`, `papers.json`, `frameworks.json`, `essay.json`, `search.json`) belong to the **lead**. Authors send their entries for these in their final message and never edit the files.

**Reserve the id ranges before anyone starts,** so parallel authors can't collide:

| Range | For |
|---|---|
| `ch4-sl01` … `ch4-sl99` | slide questions |
| `ch4-cn01` … `ch4-cn99` | class-notes questions |
| `ch4-a01` … `ch4-a99` | AI-written questions |
| `k-ch4-01` … `k-ch4-99` | cards |

Bank ids (`ch4-tb001` …) come from the import, not from authors. When two authors must share a chapter, split its ranges (`a01`–`a49` and `a50`–`a99`). In a live course, start after the highest id already used, and never reuse a retired one.

## 3. Give every author the same short context

Each author reads three things: `lecturer.md`, `course.yaml` and **its own chapter's digest**. It opens a source page only to confirm a figure, a number or an `UNCLEAR` line. It doesn't read other chapters or the whole deck.

A brief that works:

```text
Write chapter ch4 of ECON101. Follow SKILL.md phase 4.
Read first: course-src/lecturer.md, course-src/course.yaml, course-src/digests/ch4.md.
You own: notes/ch4.html, cards/ch4.json, questions/ch4_*.json, why/ch4.json,
verify/ch4.py, figures/ch4.py. Edit nothing else.
Ids: ch4-sl01..99, ch4-cn01..99, ch4-a01..99, k-ch4-01..99.
Bank questions to explain: bank/ch4/why_template.json, about 40 at a time; run check_why.py on each part.
Return: counts, formulas and search terms for the lead, doubted answer keys,
source errors with file and page, and anything still marked [?].
```

For a big bank, split the explanations into parts of about 40 questions (`why/ch4_1.json`, `why/ch4_2.json`). The build merges every file in `why/`.

## 4. One integrator

Only one agent builds, because parallel builds overwrite each other's `course.js`. The integrator:

1. Adds the entries the authors returned to the shared files.
2. Runs `build_course.py`, which runs the `verify/` scripts, prints the `sources.json` coverage and writes `review_log.json`. Reads all three.
3. Runs `check_course.py --strict`, adding `--baseline` when the course is already live.
4. Runs `figprev.py` and looks at every figure, then `search_check.py` and `phone_check.py`.
5. Sends a problem back to the chapter's author when it's about content, and fixes only wiring itself.

Integrate the first finished chapter before the rest. A misunderstanding about markup or ids is cheap to fix in one chapter and expensive in ten.

## 5. A fresh verifier per chapter

Run the independent verification loop ([`verification.md`](verification.md)): `verify_loop.py plan` writes one packet per chapter, so the chapters can be verified in parallel. The verifier gets the packet and the sources, and never the author's reasoning, `course-src/` or `course.js`.

Then one reviewer, who does get the built chapter and `lecturer.md`, checks what the packets don't cover:

- Notation, rounding and wording against the Lecturer Brief.
- Each `why`: could this sentence sit under a different question? If so, it goes back.
- Coverage: every page of the chapter's sources is accounted for in `sources.json`.
- No `[?]` left anywhere.

Both return findings with an id and a page. The author fixes them, the integrator rebuilds, and the loop runs again until `status` prints PASS.

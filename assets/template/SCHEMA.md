# Course data schema (`course/course.js`)

The single full schema reference lives in [`../../references/course-schema.md`](../../references/course-schema.md) (everything about `credits`, `chapters`, `sections`, `notes`, `cards`, `exhibits`, `questions`, `papers`, `formulas`, `frameworks`, `essay`, `searchAliases`, `updated`/`build` stamping, and progress migration).

Keep changes in `references/course-schema.md` only, then refresh the generated field index below with:

```bash
python3 scripts/check_schema_docs.py --write-index
```

<!-- BEGIN GENERATED FIELD INDEX -->
## Generated field index

_Generated from `engine/app.js` and `engine/labs.js` by `scripts/check_schema_docs.py --write-index`._

- **Course (`C.*`, 38 fields):** `attribution`, `build`, `cardKinds`, `cards`, `cardsLabel`, `cardsShort`, `chapterWord`, `chapters`, `code`, `credits`, `defaultOrigin`, `essay`, `essayMinutes`, `exam`, `exhibits`, `figures`, `formulas`, `frameworks`, `howto`, `id`, `layout`, `mock`, `notes`, `papers`, `questions`, `searchAliases`, `secAlias`, `sections`, `shortTitle`, `showIssues`, `sources`, `subtitle`, `sync`, `term`, `theme`, `title`, `tour`, `updated`
- **Nested course fields:** `credits.lecturer`, `credits.contributors`, `credits.note`, `essay.label`, `essay.prompts`, `exam.date`, `exam.label`, `formulas.groups`, `formulas.label`, `formulas.symbols`, `frameworks.label`, `mock.n`, `mock.perQuestion`, `papers.label`, `sync.endpoint`, `theme.accent`, `theme.accentInk`
- **Nested question fields:** `ref.file`, `ref.page`, `ref.item`, `ref.note`
- **Questions (`q.*`, 29 fields):** `a`, `beat`, `ch`, `diff`, `dup`, `ex`, `fixed`, `id`, `items`, `minutes`, `model`, `noPairWith`, `o`, `origin`, `ox`, `pairs`, `parts`, `plan`, `points`, `ref`, `sec`, `skill`, `src`, `stem`, `steps`, `type`, `why`, `whyBy`, `work`
- **Section model (`sections[].*`, `q.beat`):** `beats`, `lede`, `checks`, `minutes`, `kind`, `merged`, `secAlias`, `beat`
<!-- END GENERATED FIELD INDEX -->

`q.beat` is set by inline checks (the enclosing beat); for other questions with a `sec`, the build infers it when one beat clearly matches, otherwise leaves it unset. Never set it by hand.

Every question may also carry `steps`: an optional array of HTML hints, revealed one at a time before checking and shown in full after it (UI only, never graded or stored). See the questions table in `references/course-schema.md`.

`noPairWith` lists question ids that must not share a random mock with this one.

**Student settings are not course fields.** `U.setup`, `U.accent`, `U.dailyGoal`, `U.events` and `U.eventsOff` live on each student's device. They travel in a backup file, never through sync. See "Settings that belong to the student" in `references/course-schema.md`.

**Class-notes sections** say so explicitly: `kind: "class"` on the section, or `data-kind="class"` on its `<h3>`. Don't rely on the title.

**Every card needs its own stable `id`** (`k-<ch>-<NN>`). Before updating a course students already use, run `check_course.py --strict --baseline <live course.js>` to catch ids that disappeared or changed.

**Build files are not course fields.** `sources.json` (the ledger of source files) and the `verify/` scripts (saved calculation checks) live in `course-src/` and never reach `course.js`. See "Building from a source folder" in `references/course-schema.md`.

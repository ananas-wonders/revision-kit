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
- **Nested course fields:** `credits.contributors`, `credits.lecturer`, `credits.note`, `essay.label`, `essay.prompts`, `exam.chapters`, `exam.date`, `exam.id`, `exam.label`, `exam.time`, `formulas.groups`, `formulas.items`, `formulas.label`, `formulas.symbols`, `frameworks.items`, `frameworks.label`, `mock.n`, `mock.perQuestion`, `papers.items`, `papers.label`, `sync.endpoint`, `theme.accent`, `theme.accentInk`
- **Questions (`q.*`, 29 fields):** `a`, `beat`, `ch`, `diff`, `dup`, `ex`, `fixed`, `id`, `items`, `minutes`, `model`, `noPairWith`, `o`, `origin`, `ox`, `pairs`, `parts`, `plan`, `points`, `ref`, `sec`, `skill`, `src`, `stem`, `steps`, `type`, `why`, `whyBy`, `work`
- **Section model (`sections[].*`, `q.beat`):** `beats`, `lede`, `checks`, `minutes`, `kind`, `merged`, `secAlias`, `beat`
<!-- END GENERATED FIELD INDEX -->

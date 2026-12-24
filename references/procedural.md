# Procedural (numeric) courses

A procedural subject is failed by reading, not by remembering. The exam asks for written solutions — a formulation, a graph, a table, a calculation shown line by line, two sentences of reasoning — and those are what the app must make the student produce. Classify the subject in Phase 1 (`SKILL.md`, phase 1 step 6) and state the class at the Phase 2 checkpoint. For a mixed course, apply this file to the chapters whose exam questions are numerical.

## Methods are the spine

Use `frameworks` with `label: "Methods"`: one page per repeatable procedure. A formula is not a method; "formulate an LP", "build a regret table", "roll back a decision tree", "compute MAD from an error table" are.

Every method page holds, in this order:

* `summary`: one line, the method in words.
* `cue`: the exam wording that signals it ("solve graphically", "show the feasible region", "construct the full regret table", "which plan and why").
* `body`, with these parts in order:
  * **Spot it** — the question words that pick this method over its neighbours.
  * **Steps** — numbered, one action per line.
  * **Worked example** — the lecturer's own numbers, one step per line, each with its reason. Add the table or graph the exam would show (`<!--fig:id-->`; patterns in `visuals.md`).
  * **What to write on the paper** — the layout that earns the marks: named variables, the objective, every constraint, the corner table, the concluding sentence. Students lose most marks here, so make it copyable.
  * **Trap** — the mistake the lecturer's model answers and the class notes show.
  * **Practise** — the question ids that drill it.

```js
frameworks: { label: "Methods", items: [
  { id: "lp-graphical", ch: "ch3", title: "LP: graphical solution",
    summary: "Plot the constraints, shade the feasible region, test every corner.",
    cue: "“solve graphically”, “show the feasible region”, “find the optimal mix”",
    body: "<p><b>Spot it</b> …</p><ol><li>…</li></ol><p><b>Worked example</b> …</p><!--fig:l3-toy--><p><b>What to write</b> …</p><p><b>Trap</b> …</p><p><b>Practise</b> l3-sl02 · l3-a10 · ps2-01</p>" } ] }
```

## Worked example, then a fresh-number check

* The worked example uses the lecturer's numbers, shown step by step. The inline check right after it uses **new numbers**: the same procedure on different figures, so the student has to run it.
* A check's answer must never be printed in the section above it — not in bold, not in a table, not inside a figure box. `check_course.py` warns `check <id> answer appears above it` when every part of a `num` check can be found earlier in the section; treat that warning as an error.
* The lecturer's example stays a question in Practise (`origin:"slides"` or `"notes"`), so it can be redone once the method is learned.
* A prediction prompt is safe without giving the answer away: `<details class="try"><summary>Predict: …</summary><div>One line of reasoning, not the final number.</div></details>`.

## `steps` on every multi-step question

Three steps or more → give the question `steps`: one short line per step, in the order it is written on paper, ending with the answer. Keep `work` as the complete solution (markup, reasons, arithmetic). Engine 4.1 reveals `steps` one at a time before checking; `work` always keeps the full method.

```js
{ id: "<ch>-a07", type: "num", parts: [{ label: "x1", a: 0 }, { label: "x2", a: 10 }, { label: "Max Z", a: 30 }],
  steps: ["The best corner lies on the x2 axis, so x1 = 0.",
          "Read x2 at that corner, where the two binding lines cross.",
          "Put the corner into the objective and state Z."],
  work: "… the full working …" }
```

## Papers keep every sub-part

A paper is the closest thing to the real exam, so it is imported as the student will sit it:

* **The raw problem, not the model.** The word problem and its data table (`exhibits`, `<table class="xt">`) go in the stem. The constraints, the payoff table derived from the prose, the equation — those are the answer, not the question. A stem that hands them over tests arithmetic only (a practice bank's P1 gave the resource table, so the constraints had to become part (a), not the stem).
* **Every sub-part, in the paper's order**, each its own question with `ref.item` naming it (`"P1(a)"`):
  * numeric checkpoints → `num`, with `steps` and `work`;
  * formulate, graph, build the table, "which option and why", "explain" → `short`, with `model` (the instructor's answer, recomputed) and `points` (3–6 things the marker looks for). Figures are allowed in `model` via `<!--fig:id-->`;
  * a pure choice ("which criterion selects plan B?") → `mcq`.
* `mock.written: true` so the written parts appear in mock exams.
* Where the paper has no answer key, solve it yourself and label the explanation as AI-written (`whyBy:"ai"`).

## Written answer layouts

`essay` is not only for essays. In a procedural course it is the paper-work trainer, `label: "Written answers"`:

* `blueprint` — the layout for one full problem on paper: what is given, the named variables, the model, the table, the conclusion.
* `verbs` — what each instruction demands in this subject: **formulate**, **graph**, **calculate**, **compare**, **justify**, **explain**.
* `prompts` — one or two explanation prompts per chapter ("why do the criteria disagree?", "is the information worth its price?"), each with `plan` and `points`.
* `mistakes`, `routine`, `rubric` — the errors that cost marks, the order to work a problem, and what Full / Partial / None answers look like.

## Beginner scaffolding may exceed the word cap

The 450-word section limit is a warning, not an error. A student who has never solved a 2×2 system cannot learn LP from a 400-word digest. Teach the algebra a beginner lacks where it is first needed — clearing fractions, elimination, slope-intercept form, flipping an inequality when multiplying by −1 — as numbered steps inside the beat. Tighten the prose elsewhere rather than dropping the scaffolding.

## Errata: recompute everything, then say so

* Recompute every worked example, `work`, `steps` and `model` answer in Python before writing it. Slides, model answers and PDFs contain arithmetic errors.
* **When the source is wrong, follow the authority order in [`extraction.md`](extraction.md) → "When sources disagree".** For worked problems and procedural past papers that means: grade the verified value, add a `Sources disagree` callout showing the slide's typo, and list it in the final report so the person can ask the lecturer. The same order covers the lecturer's rounding and grading conventions, and publisher bank keys. Don't invent a different rule here.
* A correct student must never be marked wrong. When the lecturer's rounding and the exact value differ slightly, set `tol` so both are accepted.
* Never copy a number you have not run. Check the units too: a `$` answer in a `%` box, or months in a daily-volume problem (1 month = 20 days in a course's stated convention), is a mark lost for a reason the student cannot see.

## Save the calculations: `course-src/verify/`

Don't throw away the Python you used to check the numbers. Save it as one small script per chapter or paper (`verify/ch3.py`, `verify/midterm-a.py`) that recomputes and **asserts every `num` answer and every intermediate step** shown in `work`, `steps` and `model`. `build_course.py` runs all of them at the start of every build, and a failing script stops it before anything is written.

```python
# verify/ch4.py — FIN201, chapter 4: net present value (materials/slides/Lecture 4.pdf, p. 38)

def close(got, want, tol=0.005):
    assert abs(got - want) <= tol, f"got {got}, expected {want}"

# ch4-a07: invest 1,000; receive 600 a year for 2 years; 10%
pv1 = 600 / 1.10
pv2 = 600 / 1.10 ** 2
close(pv1, 545.45)                  # step 1
close(pv2, 495.87)                  # step 2
close(pv1 + pv2 - 1000, 41.32)      # part "NPV"
```

* Compute from the **raw inputs in the stem**, never from the answer you are checking.
* Put the question id in a comment beside its asserts, so a failure points at the question.
* Use the lecturer's rounding from `lecturer.md`, and round only where they do.
* Standard library only where possible, no network, no files outside `course-src/`. The build stops a script after 120 seconds.
* Shared helpers go in a file whose name starts with `_` (`verify/_helpers.py`): the build doesn't run those.
* Where a slide is wrong, assert the correct value and note the slide's figure in a comment.
* When you change a number in a question, change its script in the same edit.

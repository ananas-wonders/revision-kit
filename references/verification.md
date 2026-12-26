# Independent verification

The person who writes a chapter can't be the one who checks it: they see what they meant, not what is there. So every course goes through a second reader who opens the sources, answers from them, and looks at the drawn figures. `scripts/verify_loop.py` decides what must be checked, compares the reader's answers with the app, and stays **OPEN** until nothing is left.

Run it after every build that changes content, before stamping and publishing. The other checks (`check_course.py`, `verify/*.py`, `figprev.py`) prove the app is consistent with itself. This one proves it matches the **sources**.

A course that is right can still be hard to read. [`visual-review.md`](visual-review.md) is the second loop, for how it looks.

## Who verifies

* **A fresh context.** A new sub-agent, a new chat, or another person. Never the author of that chapter, and never a session that has read `course.js` or `course-src/`: those hold the answers.
* A different model from the author is better still, because two copies of one model tend to make the same mistake.
* Tell them which file each short source name means ("RMC handout" → `materials/…pdf`) when a footer doesn't use the file name.
* Give the verifier only the packet, its images, and the sources. Don't tell them what you think is right or which items worry you.
* No sub-agents? Do it yourself in a new session that starts from the packet, and say so in the final report.

## The loop

```bash
SRC=../ECON101/course-src; JS=../ECON101/app/course/course.js

python3 scripts/verify_loop.py lint $JS                 # quick automatic checks on figures and tables
python3 scripts/verify_loop.py plan $SRC $JS            # writes round-N/packet-<chapter>.json and the figure images
#   → give each packet to a verifier; each writes a findings file
python3 scripts/verify_loop.py record $SRC $JS found-ch1.json found-ch2.json
#   → fix what is wrong in course-src/, rebuild, then plan again
python3 scripts/verify_loop.py status $SRC $JS          # must print PASS before you publish
```

1. **Plan.** Only items that are new, changed or still open are packed. On a finished course the next plan says there is nothing to do.
2. **Verify.** One verifier per packet; packets can run in parallel.
3. **Record.** The script compares and refuses weak reports (see below).
4. **Fix** in `course-src/`, never in the report. Rebuild. Changed items reopen by themselves.
5. **Repeat** until `PASS`. After round 3, stop and show the person what is still open. Don't keep looping, and don't edit the ledger to get a pass.

If the app was right and the verifier wrong, change nothing: `plan` packs the item again, and a **different** verifier has to agree with the app.

## What gets checked

| Always | Sampled |
|---|---|
| Every figure, exhibit, table and formula | Other questions: 10% of each source file in each chapter, at least 5 |
| Every section's notes and cards, every method page | |
| Every calculation, every question with an exhibit, every written answer with a model | |
| Everything in a `review_queue.json`, and everything the automatic checks flag | |

One wrong question in a sample means the file was extracted badly, so **every** question from that file in that chapter becomes required. `plan --all` checks every question from the start: use it for a scanned or handwritten bank.

## What the verifier does

Paste this with the packet:

```
You are an independent verifier. Packet: <path>/packet-ch4.json. Sources: ../ECON101/materials/.
Read the packet's "how" block and follow it for each kind of item. Don't open any course.js, built
app or course-src/, wherever you find them: they contain the answers. Open the source for every item; don't work from memory.
Change nothing except your findings file, <path>/found-ch4.json, in the packet's "reply_with" shape.
Only call something wrong when you can cite the page that says otherwise. If you can't find the
source, the verdict is "unsure", not "ok".
```

* **Which verdict?**

  | What they find | Verdict |
  |---|---|
  | Matches the source | ok |
  | Right idea, but an example or number the source doesn't have, credited to the source | wrong |
  | The same, and the app says it is illustrative or AI-written | ok |
  | The stem leaves out data the student needs | wrong |
  | Only true under a condition the app doesn't mention | wrong, and name the condition |
  | The source can't be found, or can't be read | unsure |

* **Questions** arrive without the key. The verifier answers from the source's own key, or works it out, and the script compares. A different answer is recorded as **wrong** even if the verdict said ok.
* **Figures** arrive as two images, desktop and phone. For a picture (icons, scales, people), they say in one sentence what it claims and check that claim, its numbers and its proportions against the source. For a chart, the verifier first works out from the source what the figure must show, then lists every number and label they can read. They check:
  * values, axis names and units, and that each point sits where its label says;
  * which curve is which, and the **direction** of every shift and arrow;
  * the shape: slopes, intercepts, which bar is taller, what is shaded;
  * that both drawings and the caption say the same thing;
  * nothing is overlapping, cut off or unreadable.
* **Notes, tables, formulas and methods** are read line by line against the source, and worked numbers are redone.

## What the script refuses

* An ok without the file and page that was opened.
* A question without the verifier's own answer.
* A figure whose `seen` leaves out numbers that are in the drawing: the image wasn't really read.
* A "wrong" or "unsure" that doesn't say what the source says.
* The same verifier changing their mind about something that hasn't changed.

A verdict belongs to the exact version that was packed. If the item changes afterwards, even while it is being read, the verdict no longer counts.

## Automatic checks

`lint` needs no verifier. It flags a figure when the desktop and phone drawings have different numbers (axis ticks may differ), when the caption has a number found in neither the drawing nor the section, when a layout or `aria-label` is missing, and a table whose rows have different numbers of cells. A flag is a reason to look, not proof: a caption may state a result worked out from the figure. The verifier judges each flag.

## The ledger

`course-src/verification/ledger.json` holds every verdict with its evidence and who gave it. Commit it. The `round-N/` folders can be deleted once a round is recorded. Never ship either with the app.

**A course that is already live** has no ledger, so its first plan is large. Do it chapter by chapter with `--ch ch4`, starting with what the next exam covers.

In the final report, give the person the result in one line (items checked, what was wrong and fixed, rounds) and list anything still unsure with its page.

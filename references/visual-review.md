# Visual review: looking before you hand it over

Tests pass on a page that is a wall of text, says something frightening, or looks unfinished. Every rule below was broken by a version of this app that passed all its tests, and a student had to point it out. So nothing goes to students until **someone who didn't build it has looked at every page**, on a computer and on a phone, and would be happy to hand it over.

This is separate from [`verification.md`](verification.md). That loop asks whether the app is **right**. This one asks whether it is **good**.

## The loop

```bash
SRC=../ECON101/course-src; APP=../ECON101/app

python3 scripts/visual_review.py plan   $SRC $APP                 # takes the pictures, writes look-N/packet-*.json
#   → give each packet to a fresh reviewer; each writes a report
python3 scripts/visual_review.py record $SRC $APP found-1.json found-2.json
#   → fix what they found, rebuild, plan again
python3 scripts/visual_review.py status $SRC $APP                 # must print PASS before you deliver
```

1. **Plan.** Packs only pages that are new, changed or still open. A page is judged again when its content changes.
2. **Review.** One reviewer per packet, in parallel. Never the builder.
3. **Record.** Careless reports are refused (see below).
4. **Fix the cause, not the picture.** In `course-src/`: rewrite the paragraph, split it, change the drawing. If the fault is in the engine, report it upstream; don't patch one course's copy.
5. **Repeat** until `PASS`. After round 3, show the person what is still open and let them decide: `accept` records their decision, with their name and reason. Never use it on their behalf. When the owner has already chosen something reviewers keep raising, `decide` records the choice and later packets carry it.

**New courses must pass** before the upload zip is made. A course that was already live when this loop arrived gets a reminder instead; its first review makes the loop compulsory from then on.

## Who reviews

A new sub-agent, a new chat or another person, who has not seen the source or your notes. Give them only the packet:

```
You are a student opening this app for the first time, and a designer with high standards. You did not build it.
Read <path>/packet-1.json. Follow "how", know the "rules", and open every picture listed. Judge only what you see:
don't open the source and don't ask the builder. Write your report to <path>/found-1.json in the shape of
"reply_with". Change nothing else.
```

If you can't start a second reviewer, begin a new session from the packet, and say so in the final report.

## Must or polish

Every problem is marked. **Must:** a student would be confused, misled, worried or slowed down, would think something is broken, or would call it careless. One must makes the page a fix. **Polish:** it would be nicer another way. Polish is kept in the record and doesn't hold anything up. Without this line nothing ever passes: a careful reader finds something on every page, which is why they are also asked for the weakest thing when the verdict is ok.

## What the script refuses

* A report from someone who doesn't say they are not the builder.
* A page without three phrases copied from the pictures: they weren't opened.
* An ok that lists something the student would trip over, a fix that lists only polish, and a problem without a better idea.
* No answer to "what is weakest here?". Every page has something.
* The same reviewer changing a fix to an ok when nothing has changed.

## The rules

Cite the number in a report. When a student complains about something no rule covers, fix it and **add a rule here** with what it was and what it became.

**V1 · Nothing appears and then vanishes**
Was: the old layout flashed before the new one loaded. Now: the page stays empty until it can be drawn properly.

**V2 · Every choice shows its effect at once**
Was: changing the text size in setup left the preview as it was. Now: the preview changes with every step.

**V3 · The words never frighten or blame**
Was: "There isn't time for all 1,430", "60 a day runs 1 day past the exam", red bars. Now: "65 a day finishes everything by Saturday, with the day before the exam free." Say what is possible. Never mention being late, behind or out of time. Always offer a way to turn the pressure off.

**V4 · A choice is respected everywhere**
Was: chapters switched off in setup came back on Home, in lists and in menus. Now: they are gone from all of them, and wait in one closed group.

**V5 · No walls of text**
Was: a method page with its steps, numbers and notes in one column of prose. Now: each step beside its numbers, the trap in its own box, the rest folded away. More than about 75 words without a break is a wall. So is a page where everything has the same weight.

**V6 · A page is laid out for its job**
Was: written answers as a list of links next to a long guide. Now: question cards, then a page to write on with the time and the plan beside it. Ask what the student came to do, and give that the space.

**V7 · Show the idea before explaining it**
Was: boxes with sentences in them. Now: a balance that tips, piles that shrink, two scenes side by side. A section opens with one picture that can be read in three seconds. A box with words in it is not a picture.

**V8 · Pictures and icons mean something**
Icons show the thing itself. Pictures in one course differ from each other, because the ideas do. No sparkles, no decoration, no icon that could sit on any page.

**V9 · Maths looks like maths**
Was: `Ed = (Q2 - Q1) / ((Q2 + Q1)/2)` in typewriter letters. Now: real fractions, italic variables, proper subscripts, and nothing cut off at the edge.

**V10 · It reads like a person wrote it**
Was: "Unlock your potential" lines, strings of facts joined by dots, dashes everywhere. Now: short, plain sentences that say one thing. If a line could be deleted without loss, delete it.

**V11 · Labels say what the button does**
Was: "Come back to this" on a flag. Now: "Flag". One or two words, the same words everywhere.

**V12 · Each thing appears once**
Was: the same chart twice when enlarged; the same fact in the heading, the caption and a badge. Now: once, where it is needed.

**V13 · Room to breathe, on one grid**
Edges line up. Things that belong together sit closer than things that don't. No large empty area beside a crowded one, no text touching a border or a line.

**V14 · Unusual moments are designed too**
The day before the exam, exam day, afterwards, no date, no goal, everything finished, nothing found, the longest question. Each says something useful, and none is an empty box.

**V15 · The course looks like itself**
The menu lists this course's own modules, the examples are the lecturer's, and nothing is left over from the sample course or an older design.

## Reviewing the engine

The kit's own screens are reviewed before each engine release, on the sample course, including the moments in V14:

```bash
python3 scripts/visual_review.py plan   --engine <records-folder> assets/template
python3 scripts/visual_review.py status --engine <records-folder> assets/template
```

Here a page is judged again when its **picture** changes. `tests/t_walk.py` covers what a machine can check: it presses every setting and setup choice and fails when nothing changes, slows each file down and looks for flashes, reads every exam situation for alarming or broken words, and fills the app with content that is too long.

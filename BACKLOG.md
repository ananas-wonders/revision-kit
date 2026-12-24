# Backlog

Ideas that are agreed to be good but are not scheduled. Move an item into a release when it is picked up.
Source: the audit of 2026-11-13 (engine 3.1.2).

## Sharing with a larger group
Parked on 2026-11-13: the app is shared privately in a study group and taken down afterwards, so none of this is needed yet. Pick it up before sharing more widely.

- **Access gate.** A class passphrase before any course content loads. The hosted app is otherwise readable by anyone with the link, and it contains publisher test-bank material.
- **Report a problem.** A button on every question that collects reports (wrong key, typo, unclear explanation) in one list for the course owner.
- **Sync server limits.** Per-IP request limit on `sync.php`, and clean-up of codes not used for N months.
- **Course hub.** One landing page listing all courses, each with its own progress. Rebuild earlier single-file course apps on the shared engine.
- **Accessibility pass.** Test with a screen reader (VoiceOver, TalkBack) and on a physical iPhone.

## Offline
Parked: the chance of using the app offline is close to zero.

- Cache every figure and icon on install, not only after first view.
- Bundle the fonts instead of loading them from Google Fonts (about 430 KB for every weight the app uses).

## After engine 4.3
Reviewed on 2026-12-22 and left out of 4.3 on purpose.

- **Settings that follow you between devices.** Colour, text size, scope, exam dates and daily goal stay on each device, and a backup file moves them by hand. Syncing them needs a time stamp per setting, and the 4.3 `sync.php` on most sites first: older copies drop fields they don't know.
- **Remove the Classic layout** and merge `app.css` with `labs.css`. Do it once nobody has chosen Classic for a term.
- **Credits per section.** Name who wrote the notes for each section, beside its sources line. Needs the same consent question, asked once per person.
- **`new_course.py`.** One command that creates `materials/`, `course-src/` and `app/`, fills in the id, title and colour, and checks that Python, Node and the packages are ready.
- **Icon sprite.** Draw icons with `<use>` rather than inline paths, only if long section lists prove slow.

## Learning
- **Spaced review by default.** Engine 3.3 ships "Bring solid questions back" as a setting that is off by default. Revisit whether it should be on once it has been used for a term.

## Ideas from 2026-11-17 (engine 4.0)
Proposed after the 4.0 redesign, before building a second course. Effort: **S** = under a day, **M** = one or two days, **L** = several days. Each needs a written plan and, if it adds visible UI, its values in `DESIGN.md` first.

### Quantitative courses
| Idea | What it does | Effort |
| --- | --- | --- |
| **Step-by-step solutions** | "Show next step" reveals a worked solution one step at a time, so you can get unstuck without seeing the answer. Schema: `steps: [html, …]` beside `work`. | M |
| **Fresh numbers** | "Try another" on `num` questions regenerates the inputs from a template (`vars`, a formula for the answer, tolerance), so you practise the method, not the answer. Progress is kept per question, not per variant. | L |
| **"Which method?" trainer** | A short scenario; pick the test, distribution or model. A new question kind or a tagged `mcq` set, with a decision-tree figure as the explanation. | M |
| **Calculator sheet** | A calculator with history that can paste a result into the answer box. | M |
| **Statistical tables** | z and t (and χ² if needed) tables as a reference sheet, offered only when the course says the exam allows them (`C.tables`). | S |
| **Excel equivalent** | An optional `excel` field on each formula (`=NORM.DIST(x, μ, σ, TRUE)`), shown under the formula and in the cram sheet. | S |
| **Why was I wrong** | After a miss, one tap for the reason: misread, wrong formula, arithmetic, concept. Mistakes then group by reason, which separates knowledge gaps from carelessness. Synced, additive field. | M |

### Everyday experience
| Idea | What it does | Effort |
| --- | --- | --- |
| **Session summary** | When you leave Practise or a section: answered, newly solid, weakest section, one suggested next step. | S |
| **Home-screen shortcuts** | Manifest `shortcuts`: long-press the app icon for Quick 5 and Continue (Android, desktop Chrome). | S |
| **QR pairing for sync** | Show the sync code as a QR code; the other device scans it with its camera to join. | S |
| **Highlights and my notes** | Highlight a sentence or attach a note to a paragraph; they sync and appear in that section's Keep. | L |
| **Listen mode** | Read a section aloud with the browser's speech voice, sentence by sentence, with the current sentence highlighted. | M |
| **Printable cram sheet** | A print stylesheet that turns the cram sheet into a clean one- or two-page PDF. | S |
| **Add to calendar** | Download an `.ics` with the exam events and an optional daily study slot, so the phone's calendar does the reminding without a server. | S |

### Study group
| Idea | What it does | Effort |
| --- | --- | --- |
| **Challenge links** | Send a set of 10 questions as a link (ids in the URL); a friend answers and both see the scores. No accounts. | M |
| **Course hub** | Listed above under "Sharing with a larger group"; becomes worth it once a second course is on the new engine. | M |

## Product
- **A service for other courses.** Make the skill runnable by someone who is not the author, and prove it on a course that has no test bank. Decide only after a study group has used an app for a full term.

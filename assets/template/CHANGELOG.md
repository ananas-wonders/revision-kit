# Changelog: revision engine

## 5.3.0 (2026-12-27)
Every screen was looked at by people who didn't build it, and what they tripped over is fixed. Your progress, cards, mocks and sync codes are unchanged.

**Fixed**
- **Fill the gaps** no longer shows an essay box under the question. The right word now appears in the sentence.
- Home's plan adds up: it names the day you will really finish, and leaves the days after that free.
- "No daily goal" is respected when there is no exam date either.
- Fractions have a line as wide as the longer half, and long names, words and formulas stay inside the screen.

**Questions**
- **Put in order** shows the right order, with where you had put each row.
- Results say "2 of 3 right" when part of it was right. Money is written £50k, not 50 £k.
- A check you have already answered says so.

**The last evening and the exam day**
- No goal, no chart and no list of gaps: only your mistakes, a warm-up, and three traps worth a last look.

**Smaller things**
- Flashcards ask you to turn the card before you judge it.
- In a mock, the section name is hidden and Finish is always in reach.
- Building your own set starts with the two choices that matter; the rest is folded away.
- A written question can show the table or chart it needs.
- Every search result opens the thing it names.
- Clearer setup, settings, search, past papers and writing pages.

## 5.2.0 (2026-12-26)
Clearer pages, calmer planning and proper equations. Your progress, cards, mocks and sync codes are unchanged.

**Fixed**
- No more flash of another design while the app opens.
- In setup, the preview now changes with every text size.
- A chapter you leave out is gone from Home, the lists, the menus and the practice builder. You can still open it from one closed group in Sections.

**Planning without pressure**
- Auto-pace now finishes in time to leave the day before your exam free.
- You can choose **no daily goal**, in setup or in Settings.
- The warnings and red bars are gone.

**Pages rebuilt**
- **Written answers:** a card for each question and a page to write on, with a timer, the plan, and the marking points once you've had a go.
- **Methods:** each step sits beside the same step with numbers, then what to write, the trap and a button to practise it.
- **Reference:** formulas in large clear type, a tile for every symbol, and key ideas and traps as cards.
- **Equations** are set in a proper maths typeface, with real fractions, everywhere they appear.

**Pictures**
- Notes can open with whiteboard-style drawings, in light and dark and with their own phone version. Charts have stronger lines and larger labels.

## 5.1.0 (2026-12-26)
Better mid-semester and final-exam handovers. Saved progress, cards, mocks and sync codes are unchanged.

- **Default-off chapters (`chapters[].defaultOff: true`):** a course can start completed midterm chapters switched off by default for everyone (new visits including Setup step 1, and existing devices once), while keeping them readable and easy to switch back on at any time.
- **Announced exam updates (`exam.id`, `exam.time`, `exam.chapters`):** publishing a new exam date (such as a Final with its time slot and covered chapters) now sets it as the default for existing students too, without bringing it back if they later edit or remove it. Exam time is shown beside the date on Home, in Setup, and in Settings → Exam dates.

## 5.0.0 (2026-12-27)
A new layout for the whole app. Your progress, cards, mocks, exam dates, sync codes and old links all carry over, and nothing needs setting up again.

**Finding your way**
- A slim side menu lists what your course has: Flashcards, Papers, Written answers, Methods and Reference each get their own place, and a course without one doesn't show it. On phones the four main pages sit at the bottom and the rest open from Practise.
- **Home** shows what to do next, your last seven days against the goal with the plan ahead, and a map of every section, so you can see where you stand at a glance.
- Home knows the situation: exam tomorrow, exam today, exam passed, no date, not enough time, everything covered.

**Studying**
- **Sections** is one clear list by chapter, with how much of each you've answered.
- **Reading** has the contents on one side and this page's parts and cards on the other. `J` and `K` move between sections, `[` hides the contents.
- **Practise** starts a set in one tap: mistakes and guesses, sections that need work, due for review, or not seen yet. **Build your own set** mixes chapter, type and source.
- A question's table or figure sits beside it on a computer. A strip shows how the whole set is going, and a reload brings you back to the same question.
- **Mocks** keep a list of every question, let you flag, and end with a breakdown by section.

**Settings and care**
- Settings is a window with its own side menu. Exam dates can cover some chapters only, and Erase can be undone.
- Enlarging a figure shows one drawing, the right one for your screen.
- Search opens the exact part of the notes, and a section number jumps straight there.
- Everything works from the keyboard, at 150% text, in dark mode and with reduced motion.
- The app is lighter: the layout files are less than half their old size.

**Removed:** the switch to the Classic layout in Settings. `?classic=1` still opens it.

## 4.3.0 (2026-12-24)
A proper welcome, your choice of colour, and a round of fixes that protect your answers. Saved progress is unchanged, and if you already use the app you go straight to Home as before.

**First visit**
- New students see a full-screen **Cover**, then five short steps: what to study, how it looks, exam dates and daily goal, keeping a copy, and how to study. Skip it at any point, or replay it from Settings.
- **Six calm colours** besides the course's own: Pine, Oxford, Terracotta, Fig, Moss and Slate. All are easy to read in light and dark.
- **Daily goal:** auto-paced to your exam, light, sprint or your own number, with a chart that shows whether you will finish in time.
- The app checks whether sync really works on this site. If it doesn't, it offers a backup file instead.
- **Course credits** name the lecturer and the people who shared their notes, where the course lists them.

**Home, Settings and cards**
- **Home** fits one screen on a computer: your next step, Quick 5, the exam countdown, today's count and your sections.
- **Settings** opens with colour, theme, text size and your study plan at the top.
- Flashcards lean gently towards your pointer, or as you scroll on a phone. This is off if your device is set to reduce motion.
- New icons throughout, from the Phosphor Duotone family.

**Your answers are safer**
- Having the app open in two tabs no longer loses answers.
- An update that fails to download no longer breaks the app offline.
- An update waits until you finish what you are typing, and until setup is done.
- Restoring a backup after "Erase everything" now brings your progress back. Backups also carry your settings.
- Two courses hosted on the same site no longer delete each other's offline copy.
- Closing the app saves properly even with hundreds of answers.

**Fixes**
- Quick 5 and the next step respect the chapters you switched off.
- The daily goal counts only the chapters in your next exam.
- A site without sync no longer says your sync code was deleted. Failed syncs wait longer between tries and pick up again when you are back online.
- Turning sync off in the middle of a sync no longer shows an error.
- Syncing no longer restarts Quick 5 while you are using it.
- "Erase all" now says exactly what it erases. Settings no longer claims that exam dates sync between devices.
- Every answer-key correction is announced, not only the first.
- The update message no longer mentions an old version.
- The Classic layout stays available in Settings.

## 4.2.0 (2026-11-24)
One place to practise. Saved progress is unchanged.

- **Practise and Exam are merged.** The bottom bar is now Home · Sections · Practise · Search. Practise opens on cards: **Practice questions** first (the question queue), then the mock, Formulas, papers, Written answers, Methods and Which method?.
- The question queue has a **← Practise** button back to the cards, and every Papers, Methods and Written answers page goes back to Practise.
- Old `#mock` and `#exam` links still open the Practise cards; `#practice` still opens the question queue directly.

## 4.1.2 (2026-11-24)
Fixes from the 24 November review. Saved progress and sync are unchanged.

- **Numbers**: an answer written with the currency before or after it ("EGP 450", "450 EGP"), in accounting brackets ("(EGP 1,500)", "(1,500)"), with spaces for thousands ("1 500 000") or with any unicode dash ("−20", "–20", "—20") is now read and marked correctly instead of rejected. "12 34" is still two numbers, not twelve thirty-four.
- **Mock exams**: a question that writes out another question's numbers can no longer appear in the same random paper as that question. A course can also name the pairs itself: `noPairWith: ['q-12']`. Practice Papers keep every part, untouched.
- **Shared exhibits**: when a practice set or a mock is shuffled, the parts of a shared exhibit (a), (b), (c) stay in their original order.
- **Search**: find a question by its ID ("l1-a04") or by its skill label ("Method choice"); both are indexed now, and clicking a result still opens the question.
- **Figures**: the draw-in animation runs in the notes only, so a figure in a question, a Method or a paper is fully readable on sight, and a tall figure no longer stays blank when only its top edge is on screen. The "already drawn" record is per page, so two different pages no longer share it.
- **Onboarding tour**: the Classic tour stands down while `labs.js` is still loading and hands over to it, and `labs.js` can now drive the same tour overlay through `Tour.startWith(steps)` without a second copy of the markup or keyboard handling.
- **Mock results**: `Mock.score` also reports `graded`, `pending` and `gradedPct` beside `score`, `blank` and `pct`, so a written answer you have not marked yet no longer counts as a wrong one in the new layout. Classic is unchanged.
- **Question links**: a question ID written in a Method body (`l1-a04`, or in bold) is now a link into Practice, through one shared `linkifyQids` helper.

## 4.1.1 (2026-11-21)
Polish pass from a full browser review. Saved progress is unchanged.

- Labels use your course's own word for a chapter (e.g. "Lecture 1", "All lectures") and its own names for Methods and Written answers in Search.
- Written-answer marking points are one readable list; Symbols notes no longer run into the meaning, and the symbol column stays narrow on phones.
- Number questions: answer boxes line up, and a wrong answer no longer repeats its unit.
- Question cards put the main button first; model explanations use the reading font; "PARTLY RIGHT" and other small labels are spaced properly.
- Mock results lose the cards-inside-cards look and get their top bar back; the sections counter no longer clips at 150% text.
- Search titles end on a whole word; "1 items saved" now reads "1 item saved".

## 4.1.0 (2026-11-21)
Built for numeric courses (calculations, graphs, tables), plus every fix from the 21 November audit. Saved progress is unchanged.

**Worked problems**
- **Show a step:** questions can reveal their solution one step at a time, so you can get unstuck without seeing the whole answer. After you check, the full step-by-step list appears above the worked solution.
- Worked solutions now wrap instead of running off the card, on phones and desktop.
- Each answer box gets its own tick or cross with the correct value, and the answer line names every part.
- Partial credit is fairer: half credit needs at least half the boxes right (1 of 5 no longer counts as half).
- Tables inside questions scroll sideways instead of being cut off.
- Written answers show their plan hint before you reveal the model answer, and a "Check your answer covers" checklist beside it.

**Pages**
- Past papers, Methods (frameworks) and Essay pages have a proper header and layout; the giant back arrow is gone, and they use your course's own names ("Practice papers", "Methods").
- Formulas show each formula's worked example, and a new **Symbols** view lists every symbol with a hide-meanings drill.
- The timed mock keeps Finish, Abandon and Next on screen at large text; skipped questions show in the results grid again.

**Phones, large text and accessibility**
- Settings opens as a bottom sheet again; Practise doors, the desktop sections spine and the formulas tabs work at 150% text.
- Search on phones has a close button and no keyboard hints; the Settings sheet drags down reliably.
- Visible keyboard focus everywhere, dialogs keep focus inside and return it on close, text meets 4.5:1 contrast in both themes (course colours too), and phone controls are at least 44 px.
- The "new layout" note no longer appears on a brand-new first open.

## 4.0.0 (2026-11-15)
A calmer, section-first layout across phone and desktop — all your saved progress, cards and mock history stay intact.

**Reading sections & the sections map**
- Each section reads in short, numbered steps with **Read · Check · Keep** progress at the top, quick **inline checks** right after the rule they test (with a one-tap **Go to beat** peek when you miss one), and flashcards, formulas and traps collected in **Keep**.
- Tap **Done reading** (or finish every check in a section) to mark it **Seen**, then **Checked** and **Solid**.
- The **Sections** map shows every chapter, bank coverage bar, class handouts band, and Seen/Checked/Solid marks at a glance.

**Home, Practise & Exam**
- **Home** highlights one clear next step (pick up where you stopped, next unread section, a shaky section to tighten, or due review) with **Quick 5** right underneath.
- **Practise** uses one adaptive queue with three doors (**Continue**, **Weak spots**, **Mistakes**), a section filter sheet, swipe next/previous on phones and keyboard shortcuts on desktop.
- **Exam** brings together full timed **Mock exams**, a one-page **Cram sheet** (formulas, key ideas and traps with a Weak chapters filter), **Past papers**, **Frameworks** and **Essay prep** where your course has them.

**Desktop & Settings**
- On wide screens, a persistent **left sections spine** lets you move between sections with **J / K** keys, and from 1440 px a right **Keep & mistakes** drawer stays open beside the notes.
- **Settings** is grouped into clear sub-pages (Sync, Exam target, Appearance, Study tools, Scope, About, Reset) and now includes a **Classic layout** switch (available for one release if you want to switch back for now).

## 3.5.0 (2026-11-15)
Groundwork for the new layout, and notes that read as short steps.

**Notes**
- Courses built with skill 2.7.0 can split each section into short steps, open with a one-line lede, hide a worked example's answer until you've predicted, and move coverage notes into a quiet sources line.
- A **Check yourself** button after a step opens that question in Practice, one at a time.
- The notes and the new layout share the same markup, so a course written for 3.5 is ready for the new screens.

**Section marks and sync**
- A section is **Seen** when every check in it is answered (the **Done reading** button arrives with the new layout). Seen marks sync between devices.
- **Checked** and **Solid** are worked out from your checks and key ideas; they are not stored separately.
- Progress from 3.4 and earlier converts once. A 3.4 phone and a 3.5 phone can sync without losing answers, cards, mock results or Seen marks.
- Practice shuffle keeps its order when the app reloads (Settings → Shuffle again makes a new one).

**Labs**
- Settings has a **Labs** switch for the new layout. It changes nothing visible in 3.5; the new screens arrive one at a time.
- `engine/labs.js` and `engine/labs.css` are loaded by every app. `update_courses.py` adds them to existing courses, including the `index.html` links.

The content that uses the new notes format ships separately: a course re-cut is a content update.

## 3.4.0 (2026-11-14)
Fairer progress, fixes for things that went wrong, better phone controls, and safer sync.

**Progress**
- A new **Likely** status sits between Shaky and Solid. A first right answer makes a question Likely. It becomes Solid when you get it right again at least 20 hours after that first right answer, in a later study session. A wrong answer, or marking it "I guessed", sends it back to Shaky. Likely counts as half on the progress ring and in the percentage, so the two now agree.
- **I guessed** appears after you answer (key G). It marks a lucky right answer as Shaky so it comes back.
- Your existing progress is converted once, and devices on older versions can still sync with it.
- When the course fixes an answer key, questions you'd already answered are re-checked. Any whose result changed go back to Shaky and into Revisit, and you're told once: "Answer keys were corrected for N questions you'd answered. They're back in Revisit."

**Fixes**
- Question text containing `<` or `>` (like "PED < 1") shows correctly everywhere.
- Damaged saved mock results, card names from older versions and out-of-range saved answers no longer break a screen.
- Numeric answers accept working such as `212/21`, `(212-200)/2`, `$1,250`, `12%` or `5×3`.
- An ordering question needs at least one move before Check; if the order you were shown is already right, use "This order is right".
- The formula symbol filter no longer jumps the page as you type.
- Exam and essay timers pause while the app is hidden and pick up where they left off.
- Keyboard shortcuts work on the question you're looking at; in a mock exam Enter moves to the next question.
- Search remembers whether you were in List or One by one.
- Every question, notes section and paper has its own link (Copy link). The phone's Back button closes sheets and returns to the previous screen. A link to a question that no longer exists opens Overview with a short note.

**Phone and desktop**
- The floating Search button is back on phones. It moves aside, or hides, when it would cover an answer or a button.
- In One by one, Previous and Next also sit under the question, and on a phone you can swipe left or right between questions. Swiping on a figure or table scrolls it instead.
- In a mock exam on a phone, a **Questions** button in the bar opens a sheet with the question grid, flags, Abandon and Submit.
- Text size now changes all text: 90, 100, 115, 130 and 150%, with a live "Aa" preview in Settings. Your old setting carries over.
- Scanned exhibits in dark mode sit on a paper-coloured panel, and the figure viewer has a **Dim** button.
- The dark-mode accent colour is warmer and easier to read.

**Updates and sync**
- If you pick "Later" on the update notice, it reminds you again after 30 minutes.
- Each app file is stored offline once, so an update can no longer leave a mix of old and new files.
- Sync uses the server's clock, so a device with a wrong clock can't wipe newer answers from another device.
- If your sync code no longer exists on the server, Settings says so and offers to create a new one.
- `sync.php`: saves can no longer be half-written, timestamps from the future are capped, a sync to an unknown code creates nothing, there are size limits and a per-device request limit, and the data folder can't be browsed. **Upload `engine/sync.php` along with the other files.**

## 3.3.2 (2026-11-14)
- Settings shows the content's date and time and its build code ("content updated 14 Nov 2026, 10:35 · build 679d9b29"), written by `stamp.py` at build time.
- `index.html` loads the engine and course with `?v=` codes, and the template ships an `.htaccess` that stops hosts caching app files, so uploads reach phones at once.

## 3.3.1 (2026-11-14)
- **Update notice.** When a new version is published (course content or engine), the app says so: a small bar above the navigation reads "A new version is ready. Your progress is kept." with **Update** (reloads into the new version) and **Later**. The app checks on start and whenever it comes back to the screen (at most every 10 minutes). It never appears during a mock exam; an update that arrives mid-exam is shown right after you submit.
- How it works: the service worker serves the page, engine and course from its cache and only replaces them through a check that fetches them past the browser's HTTP cache and compares their contents. A new `sw.js` (a new engine) taking over an open page also triggers the notice. Test hook: `REVISION.update._test()`.
- Phones still running 3.3.0 get 3.3.1 silently on their next visit; the notice works from then on.

## 3.3.0 (2026-11-14)
A daily plan, weak spots, solid questions that come back, new filters, and a few honest labels.
- **Exam date.** Settings has an "Exam date" row (date box and Clear), kept on this device. It overrides `exam.date` in course.js. Overview shows "12 days to the midterm" (from `exam.label`, or "the exam"), the mock exam result says how many days remain, and a date in the past shows "Exam day has passed" with a link to change it. With no date anywhere, nothing date-related shows except one quiet line, "Add your exam date to get a daily plan", which opens Settings at that row.
- **Today** card at the top of Overview. Daily target is the questions not yet Solid divided by the days left (at least 10, at most 60), or 25 a day with no exam date; it stays fixed for the day. A small bar shows questions answered today. "Start today's set" opens Practice one by one with Shaky questions first, then questions due back, then New ones starting with the weakest section. When the target is met it says "Today's set done" and offers "Keep going".
- **Weak spots** on Overview: the five sections with the lowest accuracy among those with at least 5 attempts, with accuracy, a bar and attempts. Tapping one opens Practice on that section, Shaky and New first. Under 20 attempts it asks you to answer 20 questions first. Courses without sections use chapters.
- **Bring solid questions back** (Settings, off by default). A Solid question is due after 3, 7, 16 and 35 days for a streak of 2, 3, 4 and 5 or more, counted from its last answer. Due questions show a "Due" badge, open ready to answer in Practice, join today's set, and wait in Revisit under "Due back". Streaks now count past 3 (status is unchanged: 2 or more is Solid).
- **Practice filters** gain Section (grouped by chapter), Difficulty and Skill (chips, hidden when the course has no such data). All count in the Filters badge. The Filters button now shows on wide screens too. Each question shows a three-dot difficulty meter beside the source tag with a text label for screen readers; the difficulty word left the meta line.
- **Duplicates.** A question with `dup` shows "Duplicate of Q12" (or "Duplicate of a similar question" when the original is not in the list) that jumps to the original. Mock exam setup has "Skip duplicate questions", on by default; Practice and Revisit keep them.
- **AI explanations.** When `whyBy` is `"ai"` the explanation starts with "Explanation written by AI, checked against the slides", in the same brass style as AI-suggested questions.
- **Figure viewer.** On a phone held upright a figure with a phone drawing (`fig-n`) opens with that drawing fitted to the width; sideways or on wide screens it shows `fig-w`, and it switches live on rotation. The "turn your phone" hint appears only when a wide drawing exists (for pictures, only when the picture is wider than tall).
- **Service worker.** Cache name follows the engine version (`rev-app-3.3.0`); older `rev-app-` caches are deleted on activate. Install fetches bypass the browser cache. Still stale-while-revalidate.
- Engine files and `sw.js` only; `sync.php` is unchanged. Progress and sync formats are unchanged.

## 3.2.0 (2026-11-13)
Selection you can see without colour, a shuffle that stays fresh, an install card, figures that work on phones, and a small motion system.
- **Selection is never colour only.** Answer options start with a round marker (a square tick box for "select all that apply") that fills when chosen; after checking, the right answer shows a tick and a wrong pick shows a cross, besides the green and red. Chips show a tick when on and a dashed outline when off. Switches (List / One by one, question counts, theme, text size, status) show a bold label and an accent underline. The active tab has an indicator bar in the bottom bar and the side rail. Mock question numbers, ordering results and fill-in answers got tick and cross marks too.
- **Shuffle.** Every tap gives a new order, with a one-turn spin on the button and an "Original order" link while shuffled. Only "shuffle is on" is saved, not the order, so each visit starts with a fresh order that then stays put. Questions that share an exhibit stay next to each other (also in mock exams).
- **Answer options shuffle** in Practice, Revisit and Mock exam, with letters following what you see. Saved answers, grading, explanations and progress still use the original option numbers. A question is left alone when an option says "all of the above", "none of the above", "both", "neither", "either", "A and B", "above" or "below", when its exhibit id contains "options", or when it has `fixed:true`. New Settings switch "Shuffle answer options" (on by default).
- **Install card** on Overview, never a pop-up. It appears once the app is not installed, is served over http(s), and you have answered 10 questions or come back on a second day. Chrome and Android: an Install button (only if the browser offered install). iPhone and iPad: two drawn steps, Share then Add to Home Screen. In-app browsers (Facebook, Instagram, Line, other iOS web views) are told to open the page in Safari first, with a Copy link button. "Not now" hides it for 14 days, "Don't show again" for good, and installing hides it for good. Settings has a permanent "Install app" row (says "Installed" in the app). Test hook: `REVISION.install.show('ios'|'chromium'|'inapp')`.
- **Figures on phones.** A figure built with both layouts (`fig has-n`, a wide `fig-w` and a phone `fig-n` drawing about 340 wide) shows the phone drawing below 700 px with no sideways scrolling. Older figures behave as before. Tap any notes figure or exhibit image to open a full-screen viewer: pinch, drag, double-tap, mouse wheel, + and - buttons, a close button, Escape and the back gesture, caption underneath. The viewer always shows the wide drawing, so turning the phone sideways gives the big one. A small expand icon marks tappable figures. A figure's lines draw in once when it first scrolls into view, then its points and labels fade in (not with reduced motion).
- **Phone layout.** The floating Search button is gone (the header has one); back to top stays. The course title in the phone header can use two lines instead of being cut. The Practice filter card is one row on phones: a Filters button with a count badge that opens a bottom sheet (chapter, type, source, status), plus Shuffle and List / One by one.
- **Motion.** Three timings (120, 200, 320 ms) and one reduced-motion block that switches animation off. Buttons, options and chips press in slightly. The chosen marker pops in; a checked right answer draws its tick; a wrong pick shakes once; the explanation opens smoothly; the status badge cross-fades. Progress bars and the ring move from their old value; Overview numbers count up on first view; a finished mock exam counts up its score, fills the ring, and at 80% or more adds a tick seal. Tabs fade in (View Transitions where supported), the bottom-bar indicator slides, flashcards flip in 3D, sheets and the viewer slide up and out, toasts slide in. Android phones give a short buzz on checking an answer (Settings has a "Vibration" switch).
- Engine files only; `sync.php` and course files are unchanged. Old saved shuffle seeds are read as "shuffle on".

## 3.1.2 (2026-11-08)
- **Sync codes are checked.** "Use code" asks the server whether the code exists before linking the device (`mode:"join"`, which creates nothing). A mistyped or unknown code shows a clear message and the device stays unlinked. Before, any 12-character code was accepted and silently started a new empty store, so a typo looked like success.
- **Creating a code** registers it on the server first (`mode:"create"`, 409 if taken) and only shows the code once that worked; a server or network error is shown instead of a code that doesn't exist anywhere.
- Enter in the code box submits it; errors appear under the box. Older engines keep working against the new `sync.php` (plain sync is unchanged).

## 3.1.1 (2026-11-08)
Phone fixes.
- **Source lines wrap.** A long file path in a question's or formula's Source line no longer forces the page wider than the phone. That one line made phones zoom the whole Practice and Formulas screens out.
- **Content tables** (notes, questions) scroll sideways inside their own box instead of widening the page.
- **Tour**: the welcome and closing cards are centred again on every screen size (an animation was cancelling the centring); cards stay on screen; for sections under **More** on phones the tour highlights More and says so; a new step introduces the optional sections; floating buttons are hidden during the tour.
- **Filters** share the row on phones; the status filter scrolls in one line.
- **Formulas** use a phone-sized font and keep multi-word terms ("real GDP") on one line.
- **Floating buttons** hide while scrolling down and come back when scrolling up.
- Overview's "Shortest way in" and notes section headings wrap cleanly.

## 3.1.0 (2026-11-07)
- **Search rebuilt.** Notes are indexed paragraph by paragraph (figure labels left out, captions kept); questions match on stem, correct answer and explanation before wrong options. Whole words with plural/verb endings, abbreviations (`marginal cost (MC)` found automatically, plus `searchAliases`), BM25-style ranking with phrase and heading bonuses, typo fallback, formula-style queries ("x − m"), results grouped with "Show all", highlights only on matched words, and a note result scrolls to the exact paragraph and highlights it. `REVISION.search(q)` for testing; `searchTests` in course.js.
- **Optional sections**, each shown only when course.js defines it: `papers` (past papers, sit timed), `formulas` (decoded formulas, symbol drill, cram sheet), `frameworks` (a page per model + cram sheet), `essay` (blueprint, verbs, prompts, timed drill marked Full/Partial/None, mistakes, routine). On phones, extra tabs go under **More**.
- Back-to-top button; search button on phones; reading progress bar in notes and framework pages.
- Notes sections fold; **Expand all / Collapse all**; folding is remembered per chapter.
- Settings: clear answers per source, past papers, essay marks, flags, flashcards or mock history separately, as well as everything. Cleared items stay cleared across synced devices.
- Chapter `pages` shown in Settings and the notes header.
- Practice: **Check all answered on this page**, and **Show solution** (counts as not sure, so it goes to Revisit).
- Overview: **Shortest way in**: the chapter with the fewest new questions left.
- Fix: browser theme colour now follows dark mode.

## 3.0.0 (2026-11-07)
- One look, rebuilt on the shared revision-app design language (cream paper, Archivo / Literata / Chivo Mono, ledger tables, dot nav). The three looks and `theme.skin` are gone; the course accent still sets the colour.
- Settings rows use switches; chapters, question types and sources each get a toggle with counts.
- **Figures**: `figure.fig` + `.fig-*` SVG classes that follow light/dark and the accent. Draw them with `scripts/figkit.py`; captions are numbered per chapter.
- **Favicon and PWA**: `icons/`, `manifest.webmanifest` and an offline service worker (`sw.js`, registered on https/localhost).
- Removed unused font families.

## 2.0.0 (2026-11-07)
- Three looks: **Paper** (default), **Studio** and **Ledger**. Set `theme.skin` per course; anyone can switch in Settings → Look.
- Every question can carry `origin` (its source category) and `ref` (file · page · item). A **Source** line appears under each question.
- Settings: switch question **types** and **sources** on or off everywhere, with counts and scores per source. Practice gains a Source filter.
- Onboarding **tour** on first visit, skippable and re-runnable from Settings → Help (`tour: false` turns off the automatic start).
- Engine version shown in Settings.
- Fix: settings panel sections could collapse to zero height.

## 1.0.0 (2026-11-07)
- First template: Overview, Notes, Practice, Revisit, Key ideas, Mock exam, Search, Settings.
- Nine question types: mcq, tf, multi, num, cloze, match, order, short, essay.
- Code-based sync (`engine/sync.php`) and backup files.

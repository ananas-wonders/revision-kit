/* ==========================================================================
   COURSE CONTENT — this is the only file you change for a new subject.
   Full reference: SCHEMA.md.  This sample is a complete, fictional demo course
   (DEMO101 · Applied Decision Science) that shows every feature at least once.
   Every company, number, person and paper in it is invented.
   ========================================================================== */
window.COURSE = {"build": "c56b803c", "updated": "2026-12-26 19:07",
  id: "demo101",                 // short, unique, lowercase. Progress is stored under this — don't change it later.
  code: "DEMO101",
  title: "Applied Decision Science",
  shortTitle: "Decision Science", // optional: shorter name for the sidebar
  subtitle: "Payoff tables, expected value, break-even and forecast error, taught through one coffee company",
  term: "Sample Course · Revision Kit",
  credits: {                     // optional: who the material comes from. Ask people before naming them.
    lecturer: { name: "Prof. Elena Vance", role: "Course lectures and syllabus" },
    contributors: [
      { name: "Samira Patel", role: "Class notes, sessions 1 to 6" },
      { name: "David Chen", role: "Worked examples and review" },
      { name: "Nadia Brooks", role: "Past-paper transcription" }
    ],
    note: "Compiled from lecture slides, seminar notes and past papers for private revision. Everyone named here is invented."
  },
  attribution: true,             // false hides the small "Built with Revision Kit" link
  theme: { accent: "#0F5E56" },  // one colour per subject; run scripts/make_icons.py with the same colour
  exam: { label: "Final exam", date: "" },   // optional "YYYY-MM-DD". Students can set their own date in Settings; with no date nothing date-related shows
  mock: { n: 20, time: "auto", written: false },
  sync: { endpoint: "engine/sync.php" },     // set to false to hide sync entirely
  chapterWord: "Ch",
  defaultOrigin: "ai",           // questions without an origin count as AI-suggested
  sources: [
    { id: "bank", label: "Question bank", short: "Bank", desc: "The course's own practice bank" },
    { id: "slides", label: "Lecture slides", short: "Slides" },
    { id: "notes", label: "Seminar notes", short: "Notes", desc: "Worked seminar sheets" },
    { id: "past", label: "Past papers", short: "Past" },
    { id: "ai", label: "AI-suggested", short: "AI", desc: "Written from the course material" }
  ],

  chapters: [
    { id: "ch1", n: "1", title: "Framing a Decision", short: "Framing", src: "Lecture 1 slides", pages: "24 slides" },
    { id: "ch2", n: "2", title: "Expected Value and Information", short: "Expected value", src: "Lecture 2 slides", pages: "31 slides" },
    { id: "ch3", n: "3", title: "Break-even and Forecasting", short: "Break-even", src: "Lecture 3 slides", pages: "28 slides" }
  ],

  /* Sections let a question link straight to the right part of the notes.
     A section with id "1-1" is the <h3 id="s-1-1"> heading in that chapter's notes.
     lede = the first <p class="lede">, beats = the <h4 id="b-…"> headings in order,
     checks = the inline check questions in the notes, in reading order. */
  sections: [
    { id: "1-1", ch: "ch1", title: "Payoff tables",
      lede: "Every decision mixes what you control with what you don't. A payoff table puts both on one grid so options can be compared fairly.",
      minutes: 5,
      beats: [{ id: "b-1-1-1", title: "Alternatives and states of nature" }, { id: "b-1-1-2", title: "Reading the payoff table" }],
      checks: ["ch1-a01", "ch1-a02", "ch1-a03"] },
    { id: "1-2", ch: "ch1", title: "Criteria without probabilities",
      lede: "When nobody can say how likely each outcome is, your attitude to risk picks the option. Three criteria, three attitudes.",
      minutes: 5,
      beats: [{ id: "b-1-2-1", title: "Optimist, pessimist, realist" }, { id: "b-1-2-2", title: "Choosing a criterion" }],
      checks: ["ch1-a05", "ch1-a06"] },
    { id: "2-1", ch: "ch2", title: "Expected monetary value",
      lede: "Once each state has a probability, weight every payoff by it and add. The option with the highest weighted average wins.",
      minutes: 6,
      beats: [{ id: "b-2-1-1", title: "The formula" }, { id: "b-2-1-2", title: "Lumen's three options" }, { id: "b-2-1-3", title: "Reading the result" }],
      checks: ["ch2-a01", "ch2-a02", "ch2-a03"] },
    { id: "2-2", ch: "ch2", title: "The value of perfect information",
      lede: "A forecast is only worth buying if it could change your decision. EVPI puts a ceiling on what any forecast is worth.",
      minutes: 5,
      beats: [{ id: "b-2-2-1", title: "Deciding after the facts" }, { id: "b-2-2-2", title: "Is the survey worth it?" }],
      checks: ["ch2-a04", "ch2-a05"] },
    { id: "3-1", ch: "ch3", title: "Break-even analysis",
      lede: "Fixed costs arrive whether you sell or not. Break-even is the volume at which each unit's contribution has paid them off.",
      minutes: 6,
      beats: [{ id: "b-3-1-1", title: "Fixed and variable costs" }, { id: "b-3-1-2", title: "The break-even point" }],
      checks: ["ch3-a01", "ch3-a02", "ch3-a03"] },
    { id: "3-2", ch: "ch3", title: "Forecast error",
      lede: "Every forecast misses. Measuring by how much, on average, lets you compare methods instead of arguing about them.",
      minutes: 4,
      beats: [{ id: "b-3-2-1", title: "Error and absolute error" }, { id: "b-3-2-2", title: "Comparing two methods" }],
      checks: ["ch3-a04", "ch3-a05"] }
  ],

  notes: {
    ch1: `
<h3 id="s-1-1">Payoff tables <span class="ref">§1-1</span></h3>
<p class="lede">Every decision mixes what you control with what you don't. A payoff table puts both on one grid so options can be compared fairly.</p>
<div class="callout"><span class="lbl">Definition</span>A <b>payoff table</b> lists the <b>alternatives</b> (rows) against the <b>states of nature</b> (columns). Each cell is the profit or loss if that alternative meets that state.</div>
<h4 id="b-1-1-1">Alternatives and states of nature</h4>
<p>Lumen Coffee Co. is deciding how to serve a new business park. It can open a <b>kiosk</b>, run a <b>coffee cart</b> or <b>do nothing</b>. Those are its <b>alternatives</b>: Lumen chooses one. Whether local demand turns out <b>strong</b> or <b>weak</b> is a <b>state of nature</b>: nobody chooses it.</p>
<div class="qcheck" data-q="ch1-a01"></div>
<h4 id="b-1-1-2">Reading the payoff table</h4>
<p>Lumen's finance team estimated the profit of every alternative under every state, in thousands of pounds:</p>
<table class="xt"><tr><th>Alternative</th><th>Strong demand</th><th>Weak demand</th></tr><tr><td>Kiosk</td><td>£150k</td><td>−£50k</td></tr><tr><td>Coffee cart</td><td>£70k</td><td>−£15k</td></tr><tr><td>Do nothing</td><td>£0k</td><td>£0k</td></tr></table>
<div class="qcheck" data-q="ch1-a02"></div>
<p>Read across a row to see the range one option can produce. Read down a column to see which option does best if that state occurs. The kiosk has the best and the worst cell in the table.</p>
<div class="qcheck" data-q="ch1-a03"></div>
<div class="callout trap"><span class="lbl">Exam trap</span>Some papers put the states in rows. Check the headings before you read a "row maximum".</div>
<footer class="src">Lecture 1 slides · Seminar 1 sheet</footer>

<h3 id="s-1-2">Criteria without probabilities <span class="ref">§1-2</span></h3>
<p class="lede">When nobody can say how likely each outcome is, your attitude to risk picks the option. Three criteria, three attitudes.</p>
<h4 id="b-1-2-1">Optimist, pessimist, realist</h4>
<p><b>Maximax</b> takes the best payoff of each row and picks the largest. <b>Maximin</b> takes the worst payoff of each row and picks the largest. <b>Equally likely</b> (Laplace) averages each row and picks the largest average.</p>
<figure class="fig has-n"><div class="fig-scroll"><svg class="fig-w" viewBox="0 0 720 151" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Three criteria applied to Lumen&#x27;s payoff table"><rect class="fig-box a" x="14.0" y="14.0" width="220.0" height="123.0" rx="12"/><text class="fig-t s b" x="28.0" y="38.0"><tspan x="28.0" dy="0.0">Maximax · optimist</tspan></text><text class="fig-t s" x="28.0" y="61.0"><tspan x="28.0" dy="0.0">Row bests: 150, 70, 0</tspan></text><text class="fig-t s" x="28.0" y="85.0"><tspan x="28.0" dy="0.0">Pick the largest</tspan></text><text class="fig-t s" x="28.0" y="109.0"><tspan x="28.0" dy="0.0">→ Kiosk (£150k)</tspan></text><rect class="fig-box br" x="250.0" y="14.0" width="220.0" height="123.0" rx="12"/><text class="fig-t s b" x="264.0" y="38.0"><tspan x="264.0" dy="0.0">Maximin · pessimist</tspan></text><text class="fig-t s" x="264.0" y="61.0"><tspan x="264.0" dy="0.0">Row worsts: −50, −15, 0</tspan></text><text class="fig-t s" x="264.0" y="85.0"><tspan x="264.0" dy="0.0">Pick the largest</tspan></text><text class="fig-t s" x="264.0" y="109.0"><tspan x="264.0" dy="0.0">→ Do nothing (£0k)</tspan></text><rect class="fig-box n" x="486.0" y="14.0" width="220.0" height="123.0" rx="12"/><text class="fig-t s b" x="500.0" y="38.0"><tspan x="500.0" dy="0.0">Equally likely · realist</tspan></text><text class="fig-t s" x="500.0" y="61.0"><tspan x="500.0" dy="0.0">Row averages: 50, 27.5, 0</tspan></text><text class="fig-t s" x="500.0" y="85.0"><tspan x="500.0" dy="0.0">Pick the largest</tspan></text><text class="fig-t s" x="500.0" y="109.0"><tspan x="500.0" dy="0.0">→ Kiosk (£50k)</tspan></text></svg><svg class="fig-n" viewBox="0 0 340 417" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Three criteria applied to Lumen&#x27;s payoff table"><rect class="fig-box a" x="12.0" y="12.0" width="316.0" height="123.0" rx="12"/><text class="fig-t s b" x="26.0" y="36.0"><tspan x="26.0" dy="0.0">Maximax · optimist</tspan></text><text class="fig-t s" x="26.0" y="59.0"><tspan x="26.0" dy="0.0">Row bests: 150, 70, 0</tspan></text><text class="fig-t s" x="26.0" y="83.0"><tspan x="26.0" dy="0.0">Pick the largest</tspan></text><text class="fig-t s" x="26.0" y="107.0"><tspan x="26.0" dy="0.0">→ Kiosk (£150k)</tspan></text><rect class="fig-box br" x="12.0" y="147.0" width="316.0" height="123.0" rx="12"/><text class="fig-t s b" x="26.0" y="171.0"><tspan x="26.0" dy="0.0">Maximin · pessimist</tspan></text><text class="fig-t s" x="26.0" y="194.0"><tspan x="26.0" dy="0.0">Row worsts: −50, −15, 0</tspan></text><text class="fig-t s" x="26.0" y="218.0"><tspan x="26.0" dy="0.0">Pick the largest</tspan></text><text class="fig-t s" x="26.0" y="242.0"><tspan x="26.0" dy="0.0">→ Do nothing (£0k)</tspan></text><rect class="fig-box n" x="12.0" y="282.0" width="316.0" height="123.0" rx="12"/><text class="fig-t s b" x="26.0" y="306.0"><tspan x="26.0" dy="0.0">Equally likely · realist</tspan></text><text class="fig-t s" x="26.0" y="329.0"><tspan x="26.0" dy="0.0">Row averages: 50, 27.5, 0</tspan></text><text class="fig-t s" x="26.0" y="353.0"><tspan x="26.0" dy="0.0">Pick the largest</tspan></text><text class="fig-t s" x="26.0" y="377.0"><tspan x="26.0" dy="0.0">→ Kiosk (£50k)</tspan></text></svg></div><figcaption><span class="fn">Figure 1.1</span>The same payoff table, three attitudes. The optimist and the realist pick the <b>kiosk</b>; the pessimist picks <b>doing nothing</b>, the only option that can't lose money.</figcaption></figure>
<div class="qcheck" data-q="ch1-a05"></div>
<h4 id="b-1-2-2">Choosing a criterion</h4>
<p>A firm with cash to spare and a long horizon can afford maximax. A firm that would not survive a £50k loss should lean towards maximin. Equally likely is the neutral default when you truly have no idea.</p>
<div class="callout tip"><span class="lbl">Memory hook</span>Maxi<b>max</b>: the best of the bests. Maxi<b>min</b>: the best of the worsts.</div>
<details class="try"><summary>Predict: the cart's weak-demand loss grows to −£60k. Does the maximin choice change?</summary><div>No. Do nothing still has the best worst case (£0k), so maximin still picks it.</div></details>
<div class="qcheck" data-q="ch1-a06"></div>
<footer class="src">Lecture 1 slides · Seminar 1 sheet</footer>`,

    ch2: `
<h3 id="s-2-1">Expected monetary value <span class="ref">§2-1</span></h3>
<p class="lede">Once each state has a probability, weight every payoff by it and add. The option with the highest weighted average wins.</p>
<h4 id="b-2-1-1">The formula</h4>
<div class="formula">EMV = Σ (probability of state × payoff in that state)</div>
<p><b>Expected monetary value (EMV)</b> is the average payoff an option would earn if the same decision were made many times. The probabilities across the states must add to 1.</p>
<div class="qcheck" data-q="ch2-a01"></div>
<h4 id="b-2-1-2">Lumen's three options</h4>
<p>Lumen's market research puts strong demand at 0.4, so weak demand is 0.6. For the kiosk: 0.4 × 150 + 0.6 × (−50) = 60 − 30 = <b>£30k</b>. Do the same for each row, keeping the minus signs.</p>
<div class="qcheck" data-q="ch2-a02"></div>
<h4 id="b-2-1-3">Reading the result</h4>
<p>The kiosk has the highest EMV, so a risk-neutral decision-maker opens it. EMV is a long-run average, not a prediction: in any one year the kiosk earns either £150k or loses £50k.</p>
<figure class="fig has-n"><div class="fig-scroll"><svg class="fig-w" viewBox="0 0 720 140" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Expected monetary value by option (£ thousand)"><text class="fig-t s b" x="124.0" y="31.0" text-anchor="end">Kiosk</text><rect class="fig-bar a" x="134.0" y="14.0" width="270.0" height="26.0" rx="4"/><text class="fig-t m b" x="412.0" y="31.0">£30k</text><text class="fig-t s c-3" x="452.4" y="31.0">0.4 × 150 + 0.6 × (−50)</text><text class="fig-t s b" x="124.0" y="71.0" text-anchor="end">Coffee cart</text><rect class="fig-bar" x="134.0" y="54.0" width="171.0" height="26.0" rx="4"/><text class="fig-t m b" x="313.0" y="71.0">£19k</text><text class="fig-t s c-3" x="353.4" y="71.0">0.4 × 70 + 0.6 × (−15)</text><text class="fig-t s b" x="124.0" y="111.0" text-anchor="end">Do nothing</text><rect class="fig-bar" x="134.0" y="94.0" width="2.0" height="26.0" rx="4"/><text class="fig-t m b" x="144.0" y="111.0">£0k</text><text class="fig-t s c-3" x="176.8" y="111.0">no risk, no return</text></svg><svg class="fig-n" viewBox="0 0 340 234" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Expected monetary value by option (£ thousand)"><text class="fig-t b" x="12.0" y="26.0">Kiosk</text><rect class="fig-bar a" x="12.0" y="32.0" width="199.5" height="22.0" rx="4"/><text class="fig-t m b" x="219.5" y="47.0">£30k</text><text class="fig-t s c-3" x="12.0" y="66.0"><tspan x="12.0" dy="0.0">0.4 × 150 + 0.6 × (−50)</tspan></text><text class="fig-t b" x="12.0" y="98.0">Coffee cart</text><rect class="fig-bar" x="12.0" y="104.0" width="126.3" height="22.0" rx="4"/><text class="fig-t m b" x="146.3" y="119.0">£19k</text><text class="fig-t s c-3" x="12.0" y="138.0"><tspan x="12.0" dy="0.0">0.4 × 70 + 0.6 × (−15)</tspan></text><text class="fig-t b" x="12.0" y="170.0">Do nothing</text><rect class="fig-bar" x="12.0" y="176.0" width="2.0" height="22.0" rx="4"/><text class="fig-t m b" x="22.0" y="191.0">£0k</text><text class="fig-t s c-3" x="12.0" y="210.0"><tspan x="12.0" dy="0.0">no risk, no return</tspan></text></svg></div><figcaption><span class="fn">Figure 2.1</span>Expected monetary value for each option with P(strong) = 0.4. The kiosk leads by <b>£11k</b>, even though it is the only option that can lose £50k.</figcaption></figure>
<div class="qcheck" data-q="ch2-a03"></div>
<div class="callout trap"><span class="lbl">Exam trap</span>Dropping the minus sign on a loss turns the kiosk's EMV into £90k. Write every negative payoff in brackets.</div>
<footer class="src">Lecture 2 slides · Seminar 2 sheet</footer>

<h3 id="s-2-2">The value of perfect information <span class="ref">§2-2</span></h3>
<p class="lede">A forecast is only worth buying if it could change your decision. EVPI puts a ceiling on what any forecast is worth.</p>
<h4 id="b-2-2-1">Deciding after the facts</h4>
<p>Imagine a perfect forecaster who tells Lumen the state before it chooses. Lumen would pick the best option in each column, weighted by how often that column occurs. That is the <b>expected value with perfect information (EVwPI)</b>. Subtract the best EMV and you get the <b>expected value of perfect information (EVPI)</b>.</p>
<figure class="fig has-n"><div class="fig-scroll"><svg class="fig-w" viewBox="0 0 720 113" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="From perfect information to EVPI"><rect class="fig-box n" x="14.0" y="14.0" width="159.5" height="84.9" rx="10"/><text class="fig-t m b c-3" x="24.0" y="36.0">1</text><text class="fig-t b" x="40.0" y="36.0"><tspan x="40.0" dy="0.0">Strong · 0.4</tspan></text><text class="fig-t s" x="24.0" y="55.5"><tspan x="24.0" dy="0.0">best payoff 150</tspan><tspan x="24.0" dy="13.9">(kiosk): 0.4 × 150 = 60</tspan></text><line class="fig-ink" x1="175.5" y1="56.5" x2="189.5" y2="56.5"/><polygon class="fig-inkhead" points="189.5,56.5 183.3,59.7 183.3,53.2"/><rect class="fig-box n" x="191.5" y="14.0" width="159.5" height="84.9" rx="10"/><text class="fig-t m b c-3" x="201.5" y="36.0">2</text><text class="fig-t b" x="217.5" y="36.0"><tspan x="217.5" dy="0.0">Weak · 0.6</tspan></text><text class="fig-t s" x="201.5" y="55.5"><tspan x="201.5" dy="0.0">best payoff 0 (do</tspan><tspan x="201.5" dy="13.9">nothing): 0.6 × 0 = 0</tspan></text><line class="fig-ink" x1="353.0" y1="56.5" x2="367.0" y2="56.5"/><polygon class="fig-inkhead" points="367.0,56.5 360.8,59.7 360.8,53.2"/><rect class="fig-box" x="369.0" y="14.0" width="159.5" height="84.9" rx="10"/><text class="fig-t m b c-3" x="379.0" y="36.0">3</text><text class="fig-t b" x="395.0" y="36.0"><tspan x="395.0" dy="0.0">EVwPI = 60</tspan></text><text class="fig-t s" x="379.0" y="55.5"><tspan x="379.0" dy="0.0">expected value with</tspan><tspan x="379.0" dy="13.9">perfect information</tspan></text><line class="fig-ink" x1="530.5" y1="56.5" x2="544.5" y2="56.5"/><polygon class="fig-inkhead" points="544.5,56.5 538.3,59.7 538.3,53.2"/><rect class="fig-box a" x="546.5" y="14.0" width="159.5" height="84.9" rx="10"/><text class="fig-t m b c-3" x="556.5" y="36.0">4</text><text class="fig-t b" x="572.5" y="36.0"><tspan x="572.5" dy="0.0">EVPI = 30</tspan></text><text class="fig-t s" x="556.5" y="55.5"><tspan x="556.5" dy="0.0">60 − best EMV of 30:</tspan><tspan x="556.5" dy="13.9">the most a forecast can</tspan><tspan x="556.5" dy="13.9">be worth</tspan></text></svg><svg class="fig-n" viewBox="0 0 340 340" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="From perfect information to EVPI"><rect class="fig-box n" x="12.0" y="14.0" width="316.0" height="58.0" rx="10"/><text class="fig-t b" x="170.0" y="36.4" text-anchor="middle"><tspan x="170.0" dy="0.0">1. Strong · 0.4</tspan></text><text class="fig-t s" x="170.0" y="58.9" text-anchor="middle"><tspan x="170.0" dy="0.0">best payoff 150 (kiosk): 0.4 × 150 = 60</tspan></text><line class="fig-ink" x1="170.0" y1="75.0" x2="170.0" y2="91.0"/><polygon class="fig-inkhead" points="170.0,91.0 166.7,84.8 173.3,84.8"/><rect class="fig-box n" x="12.0" y="94.0" width="316.0" height="58.0" rx="10"/><text class="fig-t b" x="170.0" y="116.3" text-anchor="middle"><tspan x="170.0" dy="0.0">2. Weak · 0.6</tspan></text><text class="fig-t s" x="170.0" y="138.8" text-anchor="middle"><tspan x="170.0" dy="0.0">best payoff 0 (do nothing): 0.6 × 0 = 0</tspan></text><line class="fig-ink" x1="170.0" y1="155.0" x2="170.0" y2="171.0"/><polygon class="fig-inkhead" points="170.0,171.0 166.7,164.8 173.3,164.8"/><rect class="fig-box" x="12.0" y="174.0" width="316.0" height="58.0" rx="10"/><text class="fig-t b" x="170.0" y="196.3" text-anchor="middle"><tspan x="170.0" dy="0.0">3. EVwPI = 60</tspan></text><text class="fig-t s" x="170.0" y="218.8" text-anchor="middle"><tspan x="170.0" dy="0.0">expected value with perfect information</tspan></text><line class="fig-ink" x1="170.0" y1="235.0" x2="170.0" y2="251.0"/><polygon class="fig-inkhead" points="170.0,251.0 166.7,244.8 173.3,244.8"/><rect class="fig-box a" x="12.0" y="254.0" width="316.0" height="72.0" rx="10"/><text class="fig-t b" x="170.0" y="276.4" text-anchor="middle"><tspan x="170.0" dy="0.0">4. EVPI = 30</tspan></text><text class="fig-t s" x="170.0" y="298.9" text-anchor="middle"><tspan x="170.0" dy="0.0">60 − best EMV of 30: the most a forecast can be</tspan><tspan x="170.0" dy="13.8">worth</tspan></text></svg></div><figcaption><span class="fn">Figure 2.2</span>With a perfect forecast Lumen would always pick the best option for the state that occurs. That is worth <b>£60k</b> on average, <b>£30k</b> more than the best it can do without one.</figcaption></figure>
<div class="qcheck" data-q="ch2-a04"></div>
<h4 id="b-2-2-2">Is the survey worth it?</h4>
<p>A survey firm offers Lumen a demand study. No real survey is perfect, so EVPI is the most it could ever be worth. If the quoted price is above EVPI, decline without further analysis.</p>
<details class="try"><summary>Predict: the survey costs £35k. Should Lumen buy it?</summary><div>No. Even a perfect forecast is worth only £30k on average, and this survey is not perfect.</div></details>
<div class="qcheck" data-q="ch2-a05"></div>
<footer class="src">Lecture 2 slides · Seminar 2 sheet</footer>`,

    ch3: `
<h3 id="s-3-1">Break-even analysis <span class="ref">§3-1</span></h3>
<p class="lede">Fixed costs arrive whether you sell or not. Break-even is the volume at which each unit's contribution has paid them off.</p>
<h4 id="b-3-1-1">Fixed and variable costs</h4>
<ul><li><b>Fixed costs</b> stay the same whatever the volume: the kiosk's rent, the barista's salary, the espresso machine lease.</li><li><b>Variable costs</b> rise with every unit: beans, milk, cups and lids.</li><li><b>Contribution per unit</b> is price minus variable cost: what each sale adds towards fixed costs.</li></ul>
<div class="qcheck" data-q="ch3-a01"></div>
<h4 id="b-3-1-2">The break-even point</h4>
<div class="formula">Break-even volume = fixed costs ÷ (price − variable cost per unit)</div>
<p>Lumen's kiosk has £12,000 of fixed costs a month, sells a cup for £4.00 and spends £1.50 on each. Contribution is £2.50 a cup, so it needs 12,000 ÷ 2.50 cups to break even.</p>
<figure class="fig has-n"><div class="fig-scroll"><svg class="fig-w" viewBox="0 0 720 335" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Break-even chart for Lumen&#x27;s kiosk"><line class="fig-grid" x1="82.0" y1="201.0" x2="502.0" y2="201.0"/><line class="fig-grid" x1="82.0" y1="146.0" x2="502.0" y2="146.0"/><line class="fig-grid" x1="82.0" y1="91.0" x2="502.0" y2="91.0"/><line class="fig-grid" x1="82.0" y1="36.0" x2="502.0" y2="36.0"/><line class="fig-ax" x1="82.0" y1="256.0" x2="510.0" y2="256.0"/><line class="fig-ax" x1="82.0" y1="256.0" x2="82.0" y2="28.0"/><polygon class="fig-inkhead" points="514.0,256.0 507.8,259.3 507.8,252.7"/><polygon class="fig-inkhead" points="82.0,24.0 85.3,30.2 78.7,30.2"/><line class="fig-ax" x1="82.0" y1="256.0" x2="82.0" y2="260.0"/><text class="fig-t m c-3" x="82.0" y="272.0" text-anchor="middle">0</text><line class="fig-ax" x1="187.0" y1="256.0" x2="187.0" y2="260.0"/><text class="fig-t m c-3" x="187.0" y="272.0" text-anchor="middle">2,000</text><line class="fig-ax" x1="397.0" y1="256.0" x2="397.0" y2="260.0"/><text class="fig-t m c-3" x="397.0" y="272.0" text-anchor="middle">6,000</text><line class="fig-ax" x1="502.0" y1="256.0" x2="502.0" y2="260.0"/><text class="fig-t m c-3" x="502.0" y="272.0" text-anchor="middle">8,000</text><line class="fig-ax" x1="78.0" y1="256.0" x2="82.0" y2="256.0"/><text class="fig-t m c-3" x="74.0" y="259.5" text-anchor="end">£0</text><line class="fig-ax" x1="78.0" y1="201.0" x2="82.0" y2="201.0"/><text class="fig-t m c-3" x="74.0" y="204.5" text-anchor="end">£8,000</text><line class="fig-ax" x1="78.0" y1="146.0" x2="82.0" y2="146.0"/><text class="fig-t m c-3" x="74.0" y="149.5" text-anchor="end">£16,000</text><line class="fig-ax" x1="78.0" y1="91.0" x2="82.0" y2="91.0"/><text class="fig-t m c-3" x="74.0" y="94.5" text-anchor="end">£24,000</text><line class="fig-ax" x1="78.0" y1="36.0" x2="82.0" y2="36.0"/><text class="fig-t m c-3" x="74.0" y="39.5" text-anchor="end">£32,000</text><text class="fig-t s b" x="514.0" y="286.0" text-anchor="end">Cups a month</text><text class="fig-t s b" x="78.0" y="18.0">£ a month</text><path class="fig-s" d="M82.0 256.0 L502.0 36.0"/><text class="fig-t b c-s" x="442.0" y="28.0">Revenue</text><path class="fig-d" d="M82.0 173.5 L502.0 91.0"/><text class="fig-t b c-d" x="426.0" y="125.0">Total cost</text><path class="fig-old" d="M82.0 173.5 L502.0 173.5"/><text class="fig-t b c-old" x="432.0" y="193.5">Fixed cost</text><path class="fig-guide" d="M82.0 124.0 H334.0 V256.0"/><text class="fig-t m b" x="74.0" y="127.5" text-anchor="end">£19.2k</text><text class="fig-t m b" x="334.0" y="272.0" text-anchor="middle">4,800</text><rect class="fig-box a" x="528.0" y="54.0" width="178.0" height="77.5" rx="10"/><text class="fig-t b" x="617.0" y="79.2" text-anchor="middle"><tspan x="617.0" dy="0.0">4,800 cups</tspan></text><text class="fig-t s" x="617.0" y="101.7" text-anchor="middle"><tspan x="617.0" dy="0.0">break-even: £12,000 ÷</tspan><tspan x="617.0" dy="13.8">(£4.00 − £1.50)</tspan></text><rect class="fig-box g" x="528.0" y="145.5" width="178.0" height="77.5" rx="10"/><text class="fig-t b" x="617.0" y="170.7" text-anchor="middle"><tspan x="617.0" dy="0.0">Above 4,800 cups</tspan></text><text class="fig-t s" x="617.0" y="193.2" text-anchor="middle"><tspan x="617.0" dy="0.0">each extra cup adds £2.50</tspan><tspan x="617.0" dy="13.8">profit</tspan></text><rect class="fig-box r" x="528.0" y="237.0" width="178.0" height="77.5" rx="10"/><text class="fig-t b" x="617.0" y="262.2" text-anchor="middle"><tspan x="617.0" dy="0.0">Below 4,800 cups</tspan></text><text class="fig-t s" x="617.0" y="284.7" text-anchor="middle"><tspan x="617.0" dy="0.0">fixed cost isn&#x27;t covered</tspan><tspan x="617.0" dy="13.8">yet: a loss</tspan></text></svg><svg class="fig-n" viewBox="0 0 340 515" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Break-even chart for Lumen&#x27;s kiosk"><line class="fig-grid" x1="62.0" y1="186.0" x2="312.0" y2="186.0"/><line class="fig-grid" x1="62.0" y1="136.0" x2="312.0" y2="136.0"/><line class="fig-grid" x1="62.0" y1="86.0" x2="312.0" y2="86.0"/><line class="fig-grid" x1="62.0" y1="36.0" x2="312.0" y2="36.0"/><line class="fig-ax" x1="62.0" y1="236.0" x2="320.0" y2="236.0"/><line class="fig-ax" x1="62.0" y1="236.0" x2="62.0" y2="28.0"/><polygon class="fig-inkhead" points="324.0,236.0 317.8,239.3 317.8,232.7"/><polygon class="fig-inkhead" points="62.0,24.0 65.3,30.2 58.7,30.2"/><line class="fig-ax" x1="62.0" y1="236.0" x2="62.0" y2="240.0"/><text class="fig-t m c-3" x="62.0" y="252.0" text-anchor="middle">0</text><line class="fig-ax" x1="124.5" y1="236.0" x2="124.5" y2="240.0"/><text class="fig-t m c-3" x="124.5" y="252.0" text-anchor="middle">2,000</text><line class="fig-ax" x1="249.5" y1="236.0" x2="249.5" y2="240.0"/><text class="fig-t m c-3" x="249.5" y="252.0" text-anchor="middle">6,000</text><line class="fig-ax" x1="312.0" y1="236.0" x2="312.0" y2="240.0"/><text class="fig-t m c-3" x="312.0" y="252.0" text-anchor="middle">8,000</text><line class="fig-ax" x1="58.0" y1="236.0" x2="62.0" y2="236.0"/><text class="fig-t m c-3" x="54.0" y="239.5" text-anchor="end">£0</text><line class="fig-ax" x1="58.0" y1="186.0" x2="62.0" y2="186.0"/><text class="fig-t m c-3" x="54.0" y="189.5" text-anchor="end">£8,000</text><line class="fig-ax" x1="58.0" y1="136.0" x2="62.0" y2="136.0"/><text class="fig-t m c-3" x="54.0" y="139.5" text-anchor="end">£16,000</text><line class="fig-ax" x1="58.0" y1="86.0" x2="62.0" y2="86.0"/><text class="fig-t m c-3" x="54.0" y="89.5" text-anchor="end">£24,000</text><line class="fig-ax" x1="58.0" y1="36.0" x2="62.0" y2="36.0"/><text class="fig-t m c-3" x="54.0" y="39.5" text-anchor="end">£32,000</text><text class="fig-t s b" x="324.0" y="266.0" text-anchor="end">Cups a month</text><text class="fig-t s b" x="58.0" y="18.0">£ a month</text><path class="fig-s" d="M62.0 236.0 L312.0 36.0"/><text class="fig-t b c-s" x="250.0" y="28.0">Revenue</text><path class="fig-d" d="M62.0 161.0 L312.0 86.0"/><text class="fig-t b c-d" x="250.0" y="124.0">Total cost</text><path class="fig-old" d="M62.0 161.0 L312.0 161.0"/><text class="fig-t b c-old" x="240.0" y="181.0">Fixed cost</text><path class="fig-guide" d="M62.0 116.0 H212.0 V236.0"/><text class="fig-t m b" x="54.0" y="119.5" text-anchor="end">£19.2k</text><text class="fig-t m b" x="212.0" y="252.0" text-anchor="middle">4,800</text><rect class="fig-box a" x="12.0" y="286.0" width="316.0" height="61.5" rx="12"/><text class="fig-t b" x="170.0" y="310.1" text-anchor="middle"><tspan x="170.0" dy="0.0">4,800 cups</tspan></text><text class="fig-t s" x="170.0" y="332.6" text-anchor="middle"><tspan x="170.0" dy="0.0">break-even: £12,000 ÷ (£4.00 − £1.50)</tspan></text><rect class="fig-box g" x="12.0" y="359.5" width="316.0" height="61.5" rx="12"/><text class="fig-t b" x="170.0" y="383.6" text-anchor="middle"><tspan x="170.0" dy="0.0">Above 4,800 cups</tspan></text><text class="fig-t s" x="170.0" y="406.1" text-anchor="middle"><tspan x="170.0" dy="0.0">each extra cup adds £2.50 profit</tspan></text><rect class="fig-box r" x="12.0" y="433.0" width="316.0" height="61.5" rx="12"/><text class="fig-t b" x="170.0" y="457.1" text-anchor="middle"><tspan x="170.0" dy="0.0">Below 4,800 cups</tspan></text><text class="fig-t s" x="170.0" y="479.6" text-anchor="middle"><tspan x="170.0" dy="0.0">fixed cost isn&#x27;t covered yet: a loss</tspan></text></svg></div><figcaption><span class="fn">Figure 3.1</span>Lumen's kiosk: £12,000 fixed cost a month, £4.00 a cup, £1.50 variable cost. Revenue overtakes total cost at <b>4,800 cups (£19,200)</b>; every cup after that adds £2.50 profit.</figcaption></figure>
<div class="qcheck" data-q="ch3-a02"></div>
<details class="try"><summary>Predict: rent rises by £1,000 a month. Does break-even go up or down, and by how much?</summary><div>Up by 1,000 ÷ 2.50 = 400 cups, to 5,200 cups a month.</div></details>
<div class="qcheck" data-q="ch3-a03"></div>
<footer class="src">Lecture 3 slides · Seminar 3 sheet</footer>

<h3 id="s-3-2">Forecast error <span class="ref">§3-2</span></h3>
<p class="lede">Every forecast misses. Measuring by how much, on average, lets you compare methods instead of arguing about them.</p>
<h4 id="b-3-2-1">Error and absolute error</h4>
<p>The <b>error</b> is actual minus forecast. Positive errors (under-forecasts) and negative errors (over-forecasts) cancel when added, so take the absolute value first. The <b>mean absolute deviation (MAD)</b> is the average absolute error.</p>
<table class="xt"><tr><th>Week</th><th>Actual cups</th><th>Naive forecast</th><th>Error</th></tr><tr><td>1</td><td>410</td><td>400</td><td>+10</td></tr><tr><td>2</td><td>450</td><td>410</td><td>+40</td></tr><tr><td>3</td><td>430</td><td>450</td><td>−20</td></tr><tr><td>4</td><td>470</td><td>430</td><td>+40</td></tr></table>
<div class="qcheck" data-q="ch3-a04"></div>
<h4 id="b-3-2-2">Comparing two methods</h4>
<p>Run each forecasting method over the same weeks and compute its MAD. The method with the <b>smaller MAD</b> missed by less on average, so it is the better fit for this data.</p>
<div class="qcheck" data-q="ch3-a05"></div>
<div class="callout tip"><span class="lbl">Tip</span>A naive forecast just repeats last week's actual. It is the baseline any cleverer method has to beat.</div>
<footer class="src">Lecture 3 slides · Seminar 3 sheet</footer>`
  },

  /* Key ideas: flashcards + a one-page sheet. kind: term | formula | rule | trap | compare | example */
  cards: [
    { id: "k-ch1-01", ch: "ch1", sec: "1-1", kind: "term", front: "State of nature", back: "An outcome the decision-maker <b>cannot control</b>, such as strong or weak demand." },
    { id: "k-ch1-02", ch: "ch1", sec: "1-1", kind: "term", front: "Payoff table", back: "Alternatives × states of nature; each cell is the profit or loss for that pair." },
    { id: "k-ch1-03", ch: "ch1", sec: "1-1", kind: "trap", front: "Rows or columns?", back: "Check the headings: some papers put the states in rows." },
    { id: "k-ch1-07", ch: "ch1", sec: "1-1", kind: "term", front: "Alternative", back: "An option the decision-maker <b>chooses</b>: kiosk, cart or do nothing." },
    { id: "k-ch1-04", ch: "ch1", sec: "1-2", kind: "rule", front: "Maximax", back: "Optimist: best payoff of each row, then pick the <b>largest</b>." },
    { id: "k-ch1-05", ch: "ch1", sec: "1-2", kind: "rule", front: "Maximin", back: "Pessimist: worst payoff of each row, then pick the <b>largest</b>." },
    { id: "k-ch1-06", ch: "ch1", sec: "1-2", kind: "rule", front: "Equally likely (Laplace)", back: "Average each row; pick the highest average." },
    { id: "k-ch2-01", ch: "ch2", sec: "2-1", kind: "formula", front: "Expected monetary value (EMV)", back: "Σ (probability × payoff) for one alternative." },
    { id: "k-ch2-02", ch: "ch2", sec: "2-1", kind: "trap", front: "EMV is not a forecast", back: "It is a long-run average. In one year the kiosk earns £150k or loses £50k, never £30k." },
    { id: "k-ch2-03", ch: "ch2", sec: "2-2", kind: "formula", front: "EVwPI", back: "Σ (probability × <b>best</b> payoff in that state)." },
    { id: "k-ch2-04", ch: "ch2", sec: "2-2", kind: "formula", front: "EVPI", back: "EVwPI − best EMV. Lumen: 60 − 30 = <b>£30k</b>." },
    { id: "k-ch2-05", ch: "ch2", sec: "2-2", kind: "rule", front: "Pay for a forecast?", back: "Never pay more than EVPI. A real survey is worth less than a perfect one." },
    { id: "k-ch3-01", ch: "ch3", sec: "3-1", kind: "compare", front: "Fixed vs variable cost", back: "Fixed: rent, salaries, leases. Variable: beans, milk, cups." },
    { id: "k-ch3-02", ch: "ch3", sec: "3-1", kind: "formula", front: "Break-even volume", back: "Fixed costs ÷ (price − variable cost per unit)." },
    { id: "k-ch3-03", ch: "ch3", sec: "3-2", kind: "formula", front: "Mean absolute deviation (MAD)", back: "Σ |actual − forecast| ÷ n." },
    { id: "k-ch3-04", ch: "ch3", sec: "3-2", kind: "trap", front: "Signed errors cancel", back: "+40 and −40 add to zero. Take absolute values <b>before</b> averaging." }
  ],

  /* Exhibits are figures or tables that one or more questions refer to. */
  exhibits: {
    "tbl-payoff": { label: "Table 1-1", html: "<p>Lumen Coffee Co., payoffs in £ thousand.</p><table class='xt'><tr><th>Alternative</th><th>Strong demand</th><th>Weak demand</th></tr><tr><td>Kiosk</td><td>150</td><td>−50</td></tr><tr><td>Coffee cart</td><td>70</td><td>−15</td></tr><tr><td>Do nothing</td><td>0</td><td>0</td></tr></table>" },
    "fig-bep": { label: "Figure 3-1", img: "break-even.svg", alt: "Break-even chart: revenue from zero and total cost from £12,000 cross at 4,800 cups and £19,200" },
    "tbl-forecast": { label: "Table 3-2", html: "<table class='xt'><tr><th>Week</th><th>Actual</th><th>Forecast</th></tr><tr><td>1</td><td>410</td><td>400</td></tr><tr><td>2</td><td>450</td><td>410</td></tr><tr><td>3</td><td>430</td><td>450</td></tr><tr><td>4</td><td>470</td><td>430</td></tr></table>" }
  },

  questions: [
    /* ---- Ch 1 · Payoff tables ---- */
    { id: "ch1-a01", ch: "ch1", sec: "1-1", type: "mcq", diff: 1, skill: "Definition",
      stem: "Which of these is a <b>state of nature</b> in Lumen's decision?",
      o: ["Opening a kiosk", "Strong demand at the business park", "Running a coffee cart", "Doing nothing"], a: 1,
      why: "A state of nature is an outcome Lumen cannot control. The other three are alternatives it chooses between.",
      ox: ["An alternative: Lumen chooses it.", "Correct: nobody chooses how strong demand is.", "An alternative: Lumen chooses it.", "Still an alternative, just the cautious one."],
      origin: "slides", ref: { file: "Lecture 1.pdf", page: "6", item: "Assess yourself" } },
    { id: "ch1-a02", ch: "ch1", sec: "1-1", type: "tf", diff: 1, skill: "Interpretation",
      stem: "In Lumen's payoff table, the coffee cart's worst outcome is a loss of £15k.", a: true,
      why: "Read along the cart's row: £70k if demand is strong, −£15k if it is weak. The worse of the two is −£15k.",
      origin: "bank", ref: { file: "Question bank/Chapter 1.pdf", page: "2", item: "Q4" } },
    { id: "ch1-a03", ch: "ch1", sec: "1-1", type: "cloze", diff: 1, skill: "Definition",
      stem: "The options a decision-maker chooses between are called {{1}}; the outcomes nobody controls are called {{2}} of nature.",
      a: [["alternatives", "alternative", "options"], ["states", "state"]],
      why: "Alternatives are chosen; states of nature simply happen.",
      origin: "bank", ref: { file: "Question bank/Chapter 1.pdf", page: "3", item: "Q9" } },
    { id: "ch1-a04", ch: "ch1", sec: "1-1", type: "order", diff: 2, skill: "Application",
      stem: "Put the steps of building a payoff table in order.",
      items: ["Define the decision", "List the alternatives", "Identify the states of nature", "Estimate the payoff for each pair", "Apply a decision criterion"],
      why: "You can only estimate payoffs once both the rows (alternatives) and columns (states) exist, and a criterion needs the finished table.",
      origin: "slides", ref: { file: "Lecture 1.pdf", page: "9" } },
    /* ---- Ch 1 · Criteria ---- */
    { id: "ch1-a05", ch: "ch1", sec: "1-2", type: "match", diff: 1, skill: "Definition",
      stem: "Match each criterion to the rule it applies.",
      pairs: [["Maximax", "Largest of the row maximums"], ["Maximin", "Largest of the row minimums"], ["Equally likely", "Largest row average"]],
      why: "Maximax looks only at best cases, maximin only at worst cases, and equally likely treats every state as equally probable.",
      origin: "slides", ref: { file: "Lecture 1.pdf", page: "14" } },
    { id: "ch1-a06", ch: "ch1", sec: "1-2", type: "multi", diff: 2, skill: "Analysis",
      stem: "Select <b>all</b> true statements about the maximin criterion.",
      o: ["It suits a firm that could not survive a large loss", "It ignores every payoff except the worst in each row", "It needs the probability of each state", "In Lumen's table it chooses the kiosk"], a: [0, 1],
      ox: ["True: it protects the worst case.", "True: only row minimums matter.", "False: no probabilities are used.", "False: it chooses do nothing (worst case £0k)."],
      why: "Maximin compares worst cases only, with no probabilities. Lumen's best worst case is £0k, from doing nothing.",
      origin: "notes", ref: { file: "Seminar notes/Week 1.pdf", page: "2" } },
    { id: "ch1-a07", ch: "ch1", sec: "1-2", type: "num", ex: "tbl-payoff", diff: 2, skill: "Application",
      stem: "Refer to Table 1-1. Using the <b>equally likely</b> criterion, find the average payoff of the kiosk and of the coffee cart (£ thousand).",
      parts: [{ label: "Kiosk", a: 50, unit: "£k" }, { label: "Coffee cart", a: 27.5, unit: "£k", tol: 0.01 }],
      steps: ["Two states, so each gets a weight of ½.", "Kiosk: (150 + (−50)) ÷ 2.", "Coffee cart: (70 + (−15)) ÷ 2."],
      work: "Kiosk: (150 − 50) ÷ 2 = <b>50</b><br>Coffee cart: (70 − 15) ÷ 2 = <b>27.5</b><br>The kiosk has the higher average, so equally likely picks it.",
      origin: "notes", ref: { file: "Seminar notes/Week 1.pdf", page: "3" } },
    { id: "ch1-a08", ch: "ch1", type: "order", diff: 1, skill: "Definition",
      stem: "Put the four steps of the PDCA improvement loop in order.",
      items: ["Plan", "Do", "Check", "Act"],
      why: "Plan the change, Do it on a small scale, Check results against the target, then Act on what you learned.",
      origin: "slides", ref: { file: "Lecture 1.pdf", page: "21" } },

    /* ---- Ch 2 · EMV ---- */
    { id: "ch2-a01", ch: "ch2", sec: "2-1", type: "mcq", diff: 1, skill: "Definition",
      stem: "The expected monetary value of an alternative is…",
      o: ["its best possible payoff", "the payoff it will actually earn next year", "the probability-weighted average of its payoffs", "its average payoff, ignoring probabilities"], a: 2,
      why: "EMV weights each payoff by the probability of its state and adds the results.",
      ox: ["That is the maximax view.", "EMV is a long-run average, not a prediction.", "Correct.", "That is the equally likely criterion."],
      origin: "slides", ref: { file: "Lecture 2.pdf", page: "4" } },
    { id: "ch2-a02", ch: "ch2", sec: "2-1", type: "num", ex: "tbl-payoff", diff: 2, skill: "Application",
      stem: "Refer to Table 1-1, with P(strong) = 0.4. Find the EMV of the coffee cart, and how far it falls short of the kiosk's £30k (£ thousand).",
      parts: [{ label: "EMV coffee cart", a: 19, unit: "£k", tol: 0.01 }, { label: "Shortfall vs kiosk", a: 11, unit: "£k", tol: 0.01 }],
      steps: ["P(weak) = 1 − 0.4 = 0.6.", "Multiply each payoff in the cart's row by its probability, keeping the minus sign.", "Add the two products, then subtract the result from 30."],
      work: "EMV cart = 0.4 × 70 + 0.6 × (−15) = 28 − 9 = <b>19</b><br>Shortfall = 30 − 19 = <b>11</b>",
      origin: "notes", ref: { file: "Seminar notes/Week 2.pdf", page: "2" } },
    { id: "ch2-a03", ch: "ch2", sec: "2-1", type: "tf", diff: 1, skill: "Interpretation",
      stem: "If Lumen opens the kiosk, it will earn £30k this year.", a: false,
      why: "£30k is a long-run average. In any single year the kiosk earns £150k or loses £50k.",
      origin: "bank", ref: { file: "Question bank/Chapter 2.pdf", page: "1", item: "Q3" } },
    /* dup: this question repeats an earlier one. It stays in Practice with a "Duplicate of Q…" tag and is left out of mock exams by default. */
    { id: "ch2-b01", ch: "ch2", sec: "2-1", type: "mcq", diff: 1, skill: "Definition", dup: "ch2-a01",
      stem: "EMV is best described as…",
      o: ["a weighted average of payoffs", "the most likely payoff", "the largest payoff", "the payoff under weak demand"], a: 0,
      why: "Each payoff is weighted by its probability, then summed.", whyBy: "ai",
      origin: "bank", ref: { file: "Question bank/Chapter 2.pdf", page: "1", item: "Q5" } },
    /* ---- Ch 2 · EVPI ---- */
    { id: "ch2-a04", ch: "ch2", sec: "2-2", type: "mcq", diff: 2, skill: "Application",
      stem: "What is the most Lumen should pay for a <b>perfect</b> demand forecast?",
      o: ["£60k", "£30k", "£150k", "£0k"], a: 1,
      why: "EVPI = EVwPI − best EMV = 60 − 30 = £30k.",
      ox: ["That is EVwPI; subtract the best EMV.", "Correct: EVPI.", "That is the best single payoff.", "Perfect information would change the decision, so it is worth something."],
      origin: "slides", ref: { file: "Lecture 2.pdf", page: "17" } },
    { id: "ch2-a05", ch: "ch2", sec: "2-2", type: "mcq", diff: 2, skill: "Analysis",
      stem: "A survey firm quotes £22k for a demand study that is right about 80% of the time. What does EVPI tell Lumen?",
      o: ["Buy it: £22k is below EVPI", "Decline: no survey is worth buying", "The study <i>might</i> be worth it; EVPI is only an upper limit", "Its value is exactly 80% of EVPI"], a: 2,
      why: "EVPI (£30k) caps the value of a perfect forecast. An imperfect study is worth less, so a price below £30k needs a fuller analysis.",
      origin: "ai", ref: { file: "Lecture 2.pdf", page: "19", note: "Based on the survey example" } },
    { id: "ch2-a06", ch: "ch2", sec: "2-2", type: "short", diff: 2, skill: "Interpretation",
      stem: "In two or three sentences, explain why EVPI is an <b>upper limit</b> on what any forecast is worth.",
      model: "EVPI measures the gain from knowing the state for certain before choosing. A real forecast is sometimes wrong, so it can never deliver more than certainty does. Its value is therefore at most EVPI.",
      points: ["Defines EVPI as the gain from certainty", "Notes real forecasts can be wrong", "Concludes value ≤ EVPI"],
      origin: "ai", ref: { file: "Lecture 2.pdf", page: "18" } },
    { id: "ch2-a07", ch: "ch2", sec: "2-2", type: "num", ex: "tbl-payoff", diff: 3, skill: "Analysis",
      stem: "Refer to Table 1-1. New research puts P(strong) at <b>0.5</b>. Find the kiosk's EMV, the EVwPI and the EVPI (£ thousand).",
      parts: [{ label: "EMV kiosk", a: 50, unit: "£k" }, { label: "EVwPI", a: 75, unit: "£k" }, { label: "EVPI", a: 25, unit: "£k" }],
      steps: ["Kiosk EMV: 0.5 × 150 + 0.5 × (−50).", "Check the cart: 0.5 × 70 + 0.5 × (−15) = 27.5, so the kiosk is still the best EMV.", "EVwPI: take the best payoff in each column (150 and 0) and weight them by 0.5.", "EVPI = EVwPI − best EMV."],
      work: "EMV kiosk = 75 − 25 = <b>50</b> (cart 27.5, nothing 0)<br>EVwPI = 0.5 × 150 + 0.5 × 0 = <b>75</b><br>EVPI = 75 − 50 = <b>25</b>",
      origin: "notes", ref: { file: "Seminar notes/Week 2.pdf", page: "5" } },
    { id: "ch2-a08", ch: "ch2", type: "essay", minutes: 15, diff: 3, skill: "Analysis",
      stem: "Lumen's board wants to open the kiosk because it has the highest EMV. Evaluate EMV as the basis for this decision.",
      plan: "Define EMV → apply to Lumen → two strengths → two limits → judgement.",
      model: "<p><b>Expected monetary value</b> weights each payoff by its probability. With P(strong) = 0.4, the kiosk's EMV is £30k against £19k for the cart and £0k for doing nothing, so EMV recommends the kiosk.</p><p>Two strengths: EMV uses <b>all</b> the information in the table, including probabilities that maximax and maximin ignore; and it is the right rule for a firm making many similar, independent decisions, because averages then come true over time.</p><p>Two limits: this is <b>one</b> decision, so Lumen earns £150k or loses £50k, never £30k; a £50k loss could matter more than the averages suggest. And the 0.4 is an estimate: at P(strong) = 0.25 the kiosk's EMV falls to 0, so the ranking is sensitive to the research.</p><p><b>Judgement:</b> EMV is a sound starting point, but the board should check it can absorb a £50k loss and test how far P(strong) can fall before the cart wins.</p>",
      points: ["Defines EMV and computes £30k / £19k / £0k", "Strength: uses probabilities and all payoffs", "Limit: one-off decision, risk of a £50k loss", "Limit: sensitive to the 0.4 estimate", "Reaches a clear, qualified judgement"],
      origin: "past", ref: { file: "Past papers/Final 2025.pdf", page: "3", item: "Q4" } },

    /* ---- Ch 3 · Break-even ---- */
    { id: "ch3-a01", ch: "ch3", sec: "3-1", type: "match", diff: 1, skill: "Definition",
      stem: "Match each kiosk cost to its type.",
      pairs: [["Monthly rent", "Fixed cost"], ["Coffee beans", "Variable cost"], ["Price minus variable cost", "Contribution per unit"]],
      why: "Rent is paid whatever the volume; beans scale with every cup; contribution is what each cup adds towards fixed costs.",
      origin: "slides", ref: { file: "Lecture 3.pdf", page: "5" } },
    { id: "ch3-a02", ch: "ch3", sec: "3-1", type: "num", ex: "fig-bep", diff: 2, skill: "Application",
      stem: "Refer to Figure 3-1. What monthly profit does the kiosk make if it sells <b>6,000</b> cups?",
      parts: [{ label: "Profit", a: 3000, unit: "£" }],
      steps: ["Contribution per cup = £4.00 − £1.50.", "Total contribution = 6,000 × contribution per cup.", "Profit = total contribution − fixed costs."],
      work: "Contribution = 4.00 − 1.50 = £2.50<br>6,000 × 2.50 = £15,000<br>Profit = 15,000 − 12,000 = <b>£3,000</b>",
      origin: "notes", ref: { file: "Seminar notes/Week 3.pdf", page: "2" } },
    { id: "ch3-a03", ch: "ch3", sec: "3-1", type: "cloze", diff: 2, skill: "Application",
      stem: "If the price of a cup rises, contribution per unit {{1}} and the break-even volume {{2}}.",
      a: [["rises", "increases", "goes up"], ["falls", "decreases", "goes down"]],
      why: "A higher price widens price − variable cost, so fewer cups are needed to cover the same fixed costs.",
      origin: "ai", ref: { file: "Lecture 3.pdf", page: "8" } },
    /* ---- Ch 3 · Forecast error ---- */
    { id: "ch3-a04", ch: "ch3", sec: "3-2", type: "num", ex: "tbl-forecast", diff: 2, skill: "Application",
      stem: "Refer to Table 3-2. Find the sum of the absolute errors and the MAD of the naive forecast.",
      parts: [{ label: "Σ |error|", a: 110 }, { label: "MAD", a: 27.5, tol: 0.01 }],
      steps: ["Error = actual − forecast for each week.", "Drop the signs: take the absolute value of each error.", "Add them, then divide by the number of weeks (4)."],
      work: "Errors: +10, +40, −20, +40<br>Σ |error| = 10 + 40 + 20 + 40 = <b>110</b><br>MAD = 110 ÷ 4 = <b>27.5</b> cups",
      origin: "notes", ref: { file: "Seminar notes/Week 3.pdf", page: "4" } },
    { id: "ch3-a05", ch: "ch3", sec: "3-2", type: "mcq", diff: 1, skill: "Interpretation",
      stem: "Over the same four weeks the naive forecast has a MAD of 27.5 cups and a moving average has a MAD of 18 cups. Which is the better fit?",
      o: ["The naive forecast: bigger numbers", "The moving average: smaller MAD", "Neither: MAD can't compare methods", "Both are equal"], a: 1,
      why: "MAD measures the average size of the miss. The smaller MAD missed by less.",
      origin: "bank", ref: { file: "Question bank/Chapter 3.pdf", page: "4", item: "Q11" } },

    /* ---- Past paper: Midterm 2025, Model A ---- */
    { id: "p1-01", ch: "ch1", type: "mcq", diff: 2, skill: "Application", origin: "past", ref: { file: "Past papers/Midterm 2025 Model A.pdf", page: "1", item: "Q1" },
      stem: "A bakery's payoffs (£k) are: Expand 80 / −30, Hold 40 / 5, Close 0 / 0 for strong / weak demand. Which option does <b>maximin</b> choose?",
      o: ["Expand", "Hold", "Close", "Expand and Hold tie"], a: 1,
      why: "Row minimums are −30, 5 and 0. The largest is 5, so maximin chooses Hold." },
    { id: "p1-02", ch: "ch3", type: "num", diff: 2, skill: "Application", origin: "past", ref: { file: "Past papers/Midterm 2025 Model A.pdf", page: "1", item: "Q2" },
      stem: "A bike workshop has fixed costs of £9,000 a month. Each service sells for £12 and uses £7 of parts. How many services a month must it sell to break even?",
      parts: [{ label: "Break-even", a: 1800, unit: "services" }],
      steps: ["Contribution = £12 − £7 = £5.", "Break-even = £9,000 ÷ £5."],
      work: "9,000 ÷ (12 − 7) = <b>1,800</b> services" },
    { id: "p1-03", ch: "ch2", type: "tf", diff: 2, skill: "Interpretation", origin: "past", ref: { file: "Past papers/Midterm 2025 Model A.pdf", page: "2", item: "Q3" },
      stem: "EVPI can be negative when the best alternative is risky.", a: false,
      why: "EVwPI is always at least the best EMV, because knowing the state can never make the choice worse. So EVPI ≥ 0." },
    { id: "p1-04", ch: "ch1", type: "short", diff: 2, skill: "Interpretation", origin: "past", ref: { file: "Past papers/Midterm 2025 Model A.pdf", page: "2", item: "Q4" },
      stem: "Explain the difference between the maximax and maximin criteria, and say which a cautious firm should use.",
      model: "Maximax picks the alternative with the best best-case payoff; maximin picks the one with the best worst-case payoff. A cautious firm, or one that could not survive a large loss, should use maximin.",
      points: ["Maximax = best of the row maximums", "Maximin = best of the row minimums", "Cautious firm → maximin, with a reason"] }
  ],

  /* ---------------- OPTIONAL SECTIONS: include only what the material supports ---------------- */

  /* Words people search for that the notes write differently. "Marginal cost (MC)" style pairs in notes are found automatically. */
  searchAliases: { "breakeven": ["break-even"], "bep": ["break-even"], "laplace": ["equally likely"], "risk": ["maximin", "expected monetary value"] },
  /* Checked by scripts/search_check.py: each query must return a result whose title contains "expect" in the top 3. */
  searchTests: [
    { q: "EMV", expect: "Expected monetary value" },
    { q: "maximin", expect: "Maximin" },
    { q: "breakeven", expect: "Break-even" },
    { q: "forecast error", expect: "Forecast error" },
    { q: "EVPI", expect: "EVPI" }
  ],

  /* Past papers: each paper as it was set. Its questions live in questions[] (origin "past"). */
  papers: { label: "Past papers", items: [
    { id: "mt25a", group: "Midterm 2025", title: "Model A", by: "Prof. Elena Vance", date: "14 Oct 2025", minutes: 20, marks: 10,
      note: "Covers Chapters 1–3. Calculators allowed.", qs: ["p1-01", "p1-02", "p1-03", "p1-04"] }
  ]},

  /* Formulas: each formula decoded, plus a symbol glossary for drilling. */
  formulas: { label: "Formulas", intro: "Say each formula out loud in words before you use it.",
    groups: [ { id: "risk", title: "Decisions under risk" }, { id: "ops", title: "Operations" } ],
    items: [
      { id: "emv", ch: "ch2", sec: "2-1", group: "risk", name: "Expected monetary value",
        f: "EMV(a) = Σ P(s) × payoff(a, s)", say: "For one option, weight each payoff by how likely its state is, then add.",
        symbols: [["a", "one alternative (a row)"], ["s", "one state of nature (a column)"], ["P(s)", "probability of state s; all P(s) add to 1"], ["Σ", "add over every state"]],
        when: "Probabilities are given and the question asks which option a risk-neutral firm should choose.",
        example: "Kiosk: 0.4 × 150 + 0.6 × (−50) = <b>£30k</b>.",
        trap: "Dropping the minus sign on a loss: 0.4 × 150 + 0.6 × 50 = £90k, which is wrong.",
        ref: { file: "Lecture 2.pdf", page: "5" } },
      { id: "evwpi", ch: "ch2", sec: "2-2", group: "risk", name: "Expected value with perfect information",
        f: "EVwPI = Σ P(s) × best payoff in s", say: "If you always knew the state first, what would you earn on average?",
        symbols: [["P(s)", "probability of state s"], ["best payoff in s", "the column maximum"]],
        when: "First half of any EVPI question.",
        example: "0.4 × 150 + 0.6 × 0 = <b>£60k</b>.",
        trap: "Using the best payoff of one row instead of the best of each column.",
        ref: { file: "Lecture 2.pdf", page: "16" } },
      { id: "evpi", ch: "ch2", sec: "2-2", group: "risk", name: "Expected value of perfect information",
        f: "EVPI = EVwPI − max EMV", say: "What certainty adds on top of the best you can do without it.",
        symbols: [["EVwPI", "expected value with perfect information"], ["max EMV", "the best EMV in the table"]],
        when: "“What is the most you would pay for a forecast / survey / consultant?”",
        example: "60 − 30 = <b>£30k</b>.",
        trap: "Subtracting the EMV of the wrong option: always use the best one.",
        ref: { file: "Lecture 2.pdf", page: "17" } },
      { id: "bep", ch: "ch3", sec: "3-1", group: "ops", name: "Break-even volume",
        f: "Q* = F ÷ (p − v)", say: "Fixed costs divided by what each unit contributes.",
        symbols: [["Q*", "break-even volume (units)"], ["F", "fixed costs for the period"], ["p", "price per unit"], ["v", "variable cost per unit"]],
        when: "“How many units to cover costs?” and any what-if on rent, price or unit cost.",
        example: "12,000 ÷ (4.00 − 1.50) = <b>4,800 cups</b>.",
        trap: "Dividing by price instead of contribution (gives 3,000 cups).",
        ref: { file: "Lecture 3.pdf", page: "9" } },
      { id: "mad", ch: "ch3", sec: "3-2", group: "ops", name: "Mean absolute deviation",
        f: "MAD = Σ |Aₜ − Fₜ| ÷ n", say: "The average size of the miss, ignoring direction.",
        symbols: [["Aₜ", "actual value in period t"], ["Fₜ", "forecast for period t"], ["| |", "absolute value: drop the sign"], ["n", "number of periods"]],
        when: "Comparing forecasting methods on the same data.",
        example: "(10 + 40 + 20 + 40) ÷ 4 = <b>27.5 cups</b>.",
        trap: "Averaging signed errors: +10 + 40 − 20 + 40 = 70, so 17.5, which understates the miss.",
        ref: { file: "Lecture 3.pdf", page: "18" } }
    ],
    symbols: [
      { sym: "Σ", name: "sigma", means: "add up every term" },
      { sym: "P(s)", name: "probability", means: "chance that state s occurs" },
      { sym: "EMV", name: "expected monetary value", means: "probability-weighted payoff" },
      { sym: "EVPI", name: "value of perfect information", means: "EVwPI − best EMV" },
      { sym: "F", name: "fixed cost", means: "cost that doesn't change with volume" },
      { sym: "p − v", name: "contribution", means: "price minus variable cost, per unit" },
      { sym: "| |", name: "absolute value", means: "the size of a number, ignoring its sign" }
    ]
  },

  /* Frameworks: one page per named model, with a cue for the cram sheet. Bodies can hold figures. */
  frameworks: { label: "Frameworks", items: [
    { id: "criteria", ch: "ch1", title: "Decision criteria ladder", summary: "Pick the criterion from what you know about the states.",
      cue: "“no probabilities”, “optimistic”, “cautious”, “risk-neutral”",
      body: "<table class='xt'><tr><th>You know…</th><th>Use</th><th>Rule</th></tr><tr><td>Nothing, and you're optimistic</td><td>Maximax</td><td>Best of the row maximums</td></tr><tr><td>Nothing, and you're cautious</td><td>Maximin</td><td>Best of the row minimums</td></tr><tr><td>Nothing, and you're neutral</td><td>Equally likely</td><td>Best row average</td></tr><tr><td>The probabilities</td><td>EMV</td><td>Best probability-weighted average</td></tr></table><p>Climb the ladder as information improves: the more you know about the states, the less your attitude has to decide for you.</p>",
      ref: { file: "Lecture 1.pdf", page: "18" } },
    { id: "pdca", ch: "ch1", title: "Plan–Do–Check–Act", summary: "A four-step loop for testing a change before committing to it.",
      cue: "“continuous improvement”, “pilot”, “trial run”",
      body: "<p>Lumen pilots its kiosk menu with PDCA: <b>plan</b> a target (300 cups a day), <b>do</b> one week with the new menu, <b>check</b> sales against the target, then <b>act</b>: keep, adjust or drop the menu.</p><figure class=\"fig has-n\"><div class=\"fig-scroll\"><svg class=\"fig-w\" viewBox=\"0 0 720 106\" xmlns=\"http://www.w3.org/2000/svg\" role=\"img\" aria-label=\"The Plan–Do–Check–Act loop\"><rect class=\"fig-box n\" x=\"14.0\" y=\"14.0\" width=\"159.5\" height=\"78.0\" rx=\"10\"/><text class=\"fig-t m b c-3\" x=\"24.0\" y=\"36.0\">1</text><text class=\"fig-t b\" x=\"40.0\" y=\"36.0\"><tspan x=\"40.0\" dy=\"0.0\">Plan</tspan></text><text class=\"fig-t s\" x=\"24.0\" y=\"55.5\"><tspan x=\"24.0\" dy=\"0.0\">state the target and</tspan><tspan x=\"24.0\" dy=\"13.9\">the change you will try</tspan></text><line class=\"fig-ink\" x1=\"175.5\" y1=\"53.0\" x2=\"189.5\" y2=\"53.0\"/><polygon class=\"fig-inkhead\" points=\"189.5,53.0 183.3,56.3 183.3,49.7\"/><rect class=\"fig-box n\" x=\"191.5\" y=\"14.0\" width=\"159.5\" height=\"78.0\" rx=\"10\"/><text class=\"fig-t m b c-3\" x=\"201.5\" y=\"36.0\">2</text><text class=\"fig-t b\" x=\"217.5\" y=\"36.0\"><tspan x=\"217.5\" dy=\"0.0\">Do</tspan></text><text class=\"fig-t s\" x=\"201.5\" y=\"55.5\"><tspan x=\"201.5\" dy=\"0.0\">run it small: one</tspan><tspan x=\"201.5\" dy=\"13.9\">kiosk, one week</tspan></text><line class=\"fig-ink\" x1=\"353.0\" y1=\"53.0\" x2=\"367.0\" y2=\"53.0\"/><polygon class=\"fig-inkhead\" points=\"367.0,53.0 360.8,56.3 360.8,49.7\"/><rect class=\"fig-box n\" x=\"369.0\" y=\"14.0\" width=\"159.5\" height=\"78.0\" rx=\"10\"/><text class=\"fig-t m b c-3\" x=\"379.0\" y=\"36.0\">3</text><text class=\"fig-t b\" x=\"395.0\" y=\"36.0\"><tspan x=\"395.0\" dy=\"0.0\">Check</tspan></text><text class=\"fig-t s\" x=\"379.0\" y=\"55.5\"><tspan x=\"379.0\" dy=\"0.0\">compare results with</tspan><tspan x=\"379.0\" dy=\"13.9\">the target</tspan></text><line class=\"fig-ink\" x1=\"530.5\" y1=\"53.0\" x2=\"544.5\" y2=\"53.0\"/><polygon class=\"fig-inkhead\" points=\"544.5,53.0 538.3,56.3 538.3,49.7\"/><rect class=\"fig-box a\" x=\"546.5\" y=\"14.0\" width=\"159.5\" height=\"78.0\" rx=\"10\"/><text class=\"fig-t m b c-3\" x=\"556.5\" y=\"36.0\">4</text><text class=\"fig-t b\" x=\"572.5\" y=\"36.0\"><tspan x=\"572.5\" dy=\"0.0\">Act</tspan></text><text class=\"fig-t s\" x=\"556.5\" y=\"55.5\"><tspan x=\"556.5\" dy=\"0.0\">adopt, adjust or drop,</tspan><tspan x=\"556.5\" dy=\"13.9\">then plan again</tspan></text></svg><svg class=\"fig-n\" viewBox=\"0 0 340 326\" xmlns=\"http://www.w3.org/2000/svg\" role=\"img\" aria-label=\"The Plan–Do–Check–Act loop\"><rect class=\"fig-box n\" x=\"12.0\" y=\"14.0\" width=\"316.0\" height=\"58.0\" rx=\"10\"/><text class=\"fig-t b\" x=\"170.0\" y=\"36.4\" text-anchor=\"middle\"><tspan x=\"170.0\" dy=\"0.0\">1. Plan</tspan></text><text class=\"fig-t s\" x=\"170.0\" y=\"58.9\" text-anchor=\"middle\"><tspan x=\"170.0\" dy=\"0.0\">state the target and the change you will try</tspan></text><line class=\"fig-ink\" x1=\"170.0\" y1=\"75.0\" x2=\"170.0\" y2=\"91.0\"/><polygon class=\"fig-inkhead\" points=\"170.0,91.0 166.7,84.8 173.3,84.8\"/><rect class=\"fig-box n\" x=\"12.0\" y=\"94.0\" width=\"316.0\" height=\"58.0\" rx=\"10\"/><text class=\"fig-t b\" x=\"170.0\" y=\"116.3\" text-anchor=\"middle\"><tspan x=\"170.0\" dy=\"0.0\">2. Do</tspan></text><text class=\"fig-t s\" x=\"170.0\" y=\"138.8\" text-anchor=\"middle\"><tspan x=\"170.0\" dy=\"0.0\">run it small: one kiosk, one week</tspan></text><line class=\"fig-ink\" x1=\"170.0\" y1=\"155.0\" x2=\"170.0\" y2=\"171.0\"/><polygon class=\"fig-inkhead\" points=\"170.0,171.0 166.7,164.8 173.3,164.8\"/><rect class=\"fig-box n\" x=\"12.0\" y=\"174.0\" width=\"316.0\" height=\"58.0\" rx=\"10\"/><text class=\"fig-t b\" x=\"170.0\" y=\"196.3\" text-anchor=\"middle\"><tspan x=\"170.0\" dy=\"0.0\">3. Check</tspan></text><text class=\"fig-t s\" x=\"170.0\" y=\"218.8\" text-anchor=\"middle\"><tspan x=\"170.0\" dy=\"0.0\">compare results with the target</tspan></text><line class=\"fig-ink\" x1=\"170.0\" y1=\"235.0\" x2=\"170.0\" y2=\"251.0\"/><polygon class=\"fig-inkhead\" points=\"170.0,251.0 166.7,244.8 173.3,244.8\"/><rect class=\"fig-box a\" x=\"12.0\" y=\"254.0\" width=\"316.0\" height=\"58.0\" rx=\"10\"/><text class=\"fig-t b\" x=\"170.0\" y=\"276.4\" text-anchor=\"middle\"><tspan x=\"170.0\" dy=\"0.0\">4. Act</tspan></text><text class=\"fig-t s\" x=\"170.0\" y=\"298.9\" text-anchor=\"middle\"><tspan x=\"170.0\" dy=\"0.0\">adopt, adjust or drop, then plan again</tspan></text></svg></div><figcaption><span class=\"fn\">Framework</span>Each turn of the loop ends with a decision that starts the next plan. Skipping <b>Check</b> turns the loop into guesswork.</figcaption></figure><p>Practise the order with question ch1-a08.</p>",
      ref: { file: "Lecture 1.pdf", page: "21" } },
    { id: "voi", ch: "ch2", title: "Value-of-information test", summary: "Compare a forecast's price with EVPI before analysing it in detail.",
      cue: "“survey”, “consultant”, “market research”, “worth paying for”",
      body: "<ol><li>Compute the best EMV without the information.</li><li>Compute EVwPI and EVPI.</li><li>If the price is <b>above EVPI</b>, decline: no forecast is worth more than certainty.</li><li>If it is below, weigh how reliable the forecast is before buying.</li></ol>",
      ref: { file: "Lecture 2.pdf", page: "19" } }
  ]},

  /* Essay prep: only when the exam has written answers. Prompts are self-marked Full / Partial / None. */
  essay: { label: "Essay prep", minutes: 15,
    blueprint: [ { t: "Decode the verb", d: "Explain, evaluate or advise? Each needs a different ending." }, { t: "Define and compute", d: "Name the tool and show one clean calculation from the case." }, { t: "Weigh and conclude", d: "Give strengths and limits, then a judgement the board could act on." } ],
    verbs: [ { verb: "Explain", means: "Say how or why something works", how: "Definition, mechanism, one example" },
             { verb: "Evaluate", means: "Judge how good or useful something is", how: "Strengths, limits, then a weighed verdict" },
             { verb: "Advise", means: "Recommend a course of action", how: "Options, criteria, a clear recommendation with conditions" } ],
    prompts: [ { id: "e1", ch: "ch2", prompt: "Explain why a firm should never pay more than EVPI for market research.", plan: "Define EVwPI and EVPI → Lumen numbers → why real research is worth less.", points: ["Defines EVPI correctly", "Uses the £60k − £30k example", "Explains imperfect forecasts"] },
               { id: "e2", ch: "ch3", prompt: "Evaluate break-even analysis as a tool for deciding whether to open a new kiosk.", plan: "Define → 4,800-cup example → two strengths → two limits (straight lines, one product) → verdict.", points: ["Computes break-even", "Strength: simple and quick", "Limit: assumes constant price and cost", "Clear verdict"] },
               { id: "x1", kind: "cross", prompt: "Lumen wants to open a second site. Advise the board, using a payoff table, EMV and break-even.", plan: "Payoff table (Ch 1) → EMV and EVPI (Ch 2) → break-even risk (Ch 3) → recommendation." } ],
    mistakes: [ { t: "Calculating without concluding", d: "A correct EMV earns little if you never say which option to choose and why." },
                { t: "Treating EMV as a prediction", d: "Say it is a long-run average; the firm gets one outcome." } ],
    routine: [ { t: "Read every prompt first (3 min)" }, { t: "Plan the calculation and the verdict before writing (4 min)" }, { t: "Leave 2 min to check signs and units" } ],
    rubric: [ { level: "Full", d: "Defines, computes from the case, weighs both sides, concludes." }, { level: "Partial", d: "Correct tool and numbers, thin evaluation." }, { level: "None", d: "Off the question or no calculation." } ]
  }
};

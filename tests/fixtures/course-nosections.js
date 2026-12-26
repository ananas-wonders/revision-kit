/* Fixture: a minimal Classic-style course with chapters, notes (h3/h4), cards and
   questions, and NO sections[] field — used to test the Engine 4.0 fallback where
   chapters act as sections and notes slice at h3/h4 headings (Plan 09 D2). */
window.COURSE = {
  id: "nosec-101",
  code: "NOSEC 101",
  title: "Foundations Without Sections",
  shortTitle: "NoSec 101",
  subtitle: "Fixture course using chapter units instead of sections",
  engineMin: "3.0.0",
  chapters: [
    { id: "ch1", n: 1, title: "Supply & Demand", short: "Supply & Demand", intro: "How equilibrium prices clear markets.", pages: "Ch 1" },
    { id: "ch2", n: 2, title: "Elasticity", short: "Elasticity", intro: "Measuring responsiveness along curves.", pages: "Ch 2" }
  ],
  notes: {
    ch1: [
      '<p class="lede">Markets clear where buyers and sellers agree on one price.</p>',
      '<h3>Demand curves</h3>',
      '<p>Holding income and tastes fixed, a higher price reduces quantity demanded.</p>',
      '<h4>Movements vs shifts</h4>',
      '<p>A price change moves along the demand curve; an income change shifts the whole curve.</p>',
      '<div class="trap"><strong>Watch out:</strong> Do not confuse a change in quantity demanded with a change in demand.</div>',
      '<h3>Market equilibrium</h3>',
      '<p>At the market-clearing price, quantity supplied equals quantity demanded.</p>',
      '<details class="try"><summary>Worked check</summary><p>If Q<sub>d</sub> = 20 − P and Q<sub>s</sub> = P, setting them equal gives P* = 10 and Q* = 10.</p></details>',
      '<footer class="src">Notes · Chapter 1</footer>'
    ].join('\n'),
    ch2: [
      '<h3>Price elasticity of demand</h3>',
      '<p>Price elasticity measures the percentage change in quantity for a one-percent rise in price.</p>',
      '<h4>Total revenue rule</h4>',
      '<p>When demand is inelastic, raising price increases total revenue.</p>',
      '<footer class="src">Notes · Chapter 2</footer>'
    ].join('\n')
  },
  cards: [
    { id: "c-ns-1", ch: "ch1", kind: "def", front: "Law of demand", back: "Quantity demanded falls as price rises, holding other factors constant." },
    { id: "c-ns-2", ch: "ch2", kind: "rule", front: "Inelastic demand", back: "|PED| < 1: a price rise increases total revenue." }
  ],
  questions: [
    {
      id: "ns-q1", ch: "ch1", type: "mcq", diff: 1,
      stem: "If consumer income rises for a normal good, what happens to the demand curve?",
      o: ["Shifts right", "Shifts left", "Moves down along the curve", "Stays unchanged"],
      a: 0,
      why: "Income is a non-price determinant, so the whole demand curve shifts right."
    },
    {
      id: "ns-q2", ch: "ch1", type: "num", diff: 1,
      stem: "Suppose Qd = 20 − P and Qs = P. What is the equilibrium price P*?",
      parts: [{ label: "P*", a: 10, tol: 0.01 }],
      work: "20 − P = P\n2P = 20\nP* = 10",
      why: "Setting 20 − P = P gives 2P = 20, so P* = 10."
    },
    {
      id: "ns-q3", ch: "ch2", type: "tf", diff: 1,
      stem: "When demand is unit elastic (|PED| = 1), a small price increase leaves total revenue unchanged.",
      a: true,
      why: "The percentage fall in quantity matches the percentage rise in price."
    },
    {
      id: "ns-q4", ch: "ch2", type: "mcq", diff: 2,
      stem: "A tax on a good with perfectly inelastic demand is borne by:",
      o: ["Buyers entirely", "Sellers entirely", "Split 50/50", "Neither side"],
      a: 0,
      why: "Buyers do not reduce quantity at all when price rises, so they bear the full incidence."
    }
  ],
  formulas: {
    intro: "Core formulas across both chapters.",
    items: [
      { id: "f-ped", ch: "ch2", name: "Price elasticity", f: "PED = (%ΔQ) / (%ΔP)", when: "Measuring demand sensitivity." }
    ]
  }
};

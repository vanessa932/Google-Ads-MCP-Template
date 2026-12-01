# Deck Structure: Proposal vs QBR

Two decks, two jobs. A proposal sells a future engagement; a QBR accounts for a
past period. They share the Headline -> Data -> Narrative -> Ask discipline (see
`narrative-frameworks.md`) but their slide order differs because the argument
differs. `scripts/deck_outline_builder.py` emits both orders.

## General rules for both

- Keep it tight: a proposal is 8-12 slides, a QBR 8-15 (full board-style QBR up
  to ~20-25, with detail pushed to an appendix). Cut ruthlessly.
- Every slide needs a visual: a chart, a table, an icon row, or a shape. A
  text-only slide is forgettable.
- The audience should know the key message by slide 3, not slide 30.
- One idea per slide. The title states the takeaway; the body proves it.
- Lead with the objective or the headline result, not your agency logo.

## Proposal slide order

1. **Title** - client name and the single outcome the engagement targets.
2. **The Objective** - the business goal in the client's terms (e.g. "qualified
   leads at or below a $45 CPA"), plus budget.
3. **Where You Are Today** - an honest baseline KPI dashboard. This is the
   starting line.
4. **The Opportunity / Gaps** - the specific gaps between today and the
   objective (wasted spend, tracking gaps, lost impression share, weak landing
   pages). Each gap is a lever the plan will pull.
5. **The Plan** - the ordered moves, each tied to a gap.
6. **Projected Impact** - before-vs-after on the metrics that matter (ROAS, CPA,
   conversions). Use a bar or column chart.
7. **Timeline and Milestones** - time-bound phases to reduce perceived
   execution risk.
8. **Investment and the Ask** - budget, scope, and the specific decision you
   need. Close here.

## QBR slide order (the 4-act arc)

1. **Title** - client and the period under review.
2. **Executive Summary** - three sentences: state of the account, the biggest
   thing this quarter, where we go next.
3. **Where We Said We'd Be (Act 1)** - restate last quarter's targets to anchor
   the comparison.
4. **Where We Are (Act 2)** - the honest result against each target, with
   status. Lead with any miss.
5. **What Worked / What Didn't** - campaign-level winners and losers behind the
   headline numbers.
6. **Why the Gap (Act 3)** - one real cause per variance, in specifics.
7. **What We're Doing Next (Act 4)** - specific, dated actions.
8. **Next-Quarter Plan and the Ask** - ranked priorities with owners, and the
   specific decision needed.
9. **Appendix** (optional) - full campaign detail, kept current.

## Slide types the builder emits

`title`, `statement`, `kpi_dashboard` (table), `two_column`, `numbered_steps`,
`chart_bar`, `timeline`. A renderer maps each type to a layout (see
`pptxgenjs-recipes.md`): KPI dashboards become tables, projected impact and
trends become charts, plans and gaps become numbered or icon-row lists.

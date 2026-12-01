# Quarterly Google Ads Media Plan Template

A media plan is the document a paid-search lead hands to a client or a finance
team to get a budget approved. It states what you will spend, on which campaign
types, to hit which target, and in what order you will turn campaigns on. Keep
it to one page of substance plus the tables below.

---

## Section 1 - Plan summary

| Field | Example |
|-------|---------|
| Plan name | `Q3-2026 Google Ads Media Plan - Acme SaaS` |
| Period | Jul 1 - Sep 30, 2026 (one quarter) |
| Total budget | $90,000 ($30K/mo) |
| Primary goal | 600 demo requests at or below $150 CPA |
| Secondary goal | 30% of conversions from non-brand (net-new demand) |
| Primary KPI | Conversions and CPA (lead gen) or ROAS (ecommerce) |
| Owner | [name] |

State one primary goal with a number. A plan that optimizes for three things
optimizes for none.

## Section 2 - Goal and economics

- Conversion definition (what counts: form fill, demo, purchase, call).
- Target CPA (lead gen) or target ROAS / AOV (ecommerce).
- Conversion value: revenue per conversion, or pipeline value x close rate for
  lead gen. This is what makes ROAS computable.
- Break-even CPA = conversion value x gross margin. Never let target CPA exceed it.

## Section 3 - Budget allocation by campaign type

Run `scripts/budget_allocator.py` to produce this table. It ranks campaign types
by efficiency and fills each to a realistic capacity ceiling. See
`budget-allocation.md` for the framework behind the splits.

| Campaign type | Budget | Share | Role | Target CPA/ROAS |
|---------------|-------:|------:|------|-----------------|
| Brand Search | $9K | 10% | Protect brand demand | low CPA |
| Non-brand Search | $36K | 40% | Capture in-market intent | at target |
| Shopping / PMax | $27K | 30% | Capture + prospect | at target |
| Demand Gen / YouTube | $9K | 10% | Seed the funnel | assisted conv. |
| Testing reserve | $9K | 10% | New audiences / types | learn |

## Section 4 - Forecast and scenarios

Run `scripts/budget_allocator.py` for conservative / moderate / aggressive
scenarios, and `scripts/growth_simulator.py` for the month-by-month ramp.
Present the moderate scenario as the recommendation and the other two as the
sensitivity band.

| Scenario | Budget | Conversions | CPA | ROAS |
|----------|-------:|------------:|----:|-----:|
| Conservative | $90K | (lower) | (best) | (best) |
| Moderate (rec.) | $90K | (target) | (at target) | (at target) |
| Aggressive | $90K | (highest) | (rises) | (lower) |

## Section 5 - 90-day phased rollout

Do not turn everything on at once. Launch the highest-intent, fastest-to-prove
campaigns first, gather conversion data, then scale and add prospecting. See the
rollout table below.

## Section 6 - Measurement plan

- Conversion tracking live and tested before any spend (gate item).
- Reporting cadence: weekly pacing + CPA/ROAS, monthly re-forecast.
- Attribution note: platform-reported CPA is optimistic; reconcile against GA4
  and blended CAC monthly.

## Section 7 - Risks and assumptions

List 2-3: e.g. "Non-brand CPA unproven - conservative until 50 conversions,"
"Shopping feed not yet approved - Shopping launch slips to week 3,"
"Seasonality dip in August built into the August pacing."

---

## 90-day phased rollout table

The principle: prove conversion before you scale spend, and capture existing
demand before you pay to create new demand.

| Phase | Weeks | Launch | Budget pace | Exit gate to next phase |
|-------|-------|--------|-------------|--------------------------|
| 0 - Foundation | Pre-launch | Conversion tracking, GA4 link, negative lists, audiences | $0 | All pre-launch gates pass (see campaign-setup launch-checklist) |
| 1 - Capture | Wk 1-3 | Brand Search + top Non-brand Search ad groups | 40-50% of budget | Non-brand CPA within 1.5x target; 30+ conversions |
| 2 - Expand | Wk 4-7 | Shopping/PMax, remaining Search ad groups, Display retargeting | 70-80% of budget | Blended CPA at or below target; learning phase exited |
| 3 - Scale + prospect | Wk 8-11 | Escalate winners 15-20% / week; add Demand Gen / YouTube prospecting | 90-100% of budget | Stable CPA while scaling; assisted conversions appearing |
| 4 - Optimize | Wk 12-13 | Re-forecast next quarter; cut bottom campaigns; reallocate to winners | 100% | Quarter close report + next-quarter plan drafted |

Rollout pacing rules:
- Scale budgets by 15-20% at a time, then wait 3-5 days for the learning phase
  to re-stabilize. Large jumps reset learning and spike CPA.
- Keep a 10-20% testing reserve live the whole quarter for new audiences or a
  new campaign type.
- Never scale a campaign that has not yet hit its CPA target. Scaling a losing
  campaign just loses faster.

# Google Ads Budget Allocation Frameworks

How to split a Google Ads budget across campaign types. The goal is to fund the
demand you can convert most efficiently first, protect brand cheaply, and
reserve room to keep learning. `scripts/budget_allocator.py` implements the
efficiency-ranking math below.

---

## The core principle: capture before you create

Google Ads campaign types fall on an intent spectrum:

| Tier | Campaign types | What it does | Cost / efficiency |
|------|----------------|--------------|-------------------|
| Capture (high intent) | Brand Search, Non-brand Search | Convert people already searching | Highest CVR, highest CPC |
| Capture (mid intent) | Shopping, Performance Max | Match products to queries + some prospecting | Mid CVR, low CPC |
| Re-engage | Display / RLSA retargeting | Bring back warm visitors | Cheap, good CVR on warm audiences |
| Create demand | Demand Gen, YouTube, Display prospecting | Reach people before they search | Cheap clicks, low CVR, assisted value |

Fund capture first. You should not pay to create demand you cannot yet convert
the existing demand for. Demand-gen channels earn budget once capture is
saturated or when assisted-conversion data justifies them.

---

## Starting percentage splits

These are defensible defaults, not laws. Adjust to the account's data after 30
days. The split differs by business model.

### Lead generation (B2B / services)

| Campaign type | Share | Notes |
|---------------|------:|-------|
| Brand Search | 5-15% | Cap it. Cheap insurance against competitors bidding your name. |
| Non-brand Search | 40-55% | The growth engine for lead gen. Highest priority for net-new. |
| Display retargeting | 5-10% | Re-engage visitors who did not convert. |
| Demand Gen / YouTube | 5-15% | Top-of-funnel. Judge on assisted conversions, not last-click. |
| Testing reserve | 10-20% | New ad groups, audiences, or a new campaign type. |

### Ecommerce (retail / DTC)

| Campaign type | Share | Notes |
|---------------|------:|-------|
| Brand Search | 5-10% | Protect branded queries. |
| Shopping / Performance Max | 40-55% | The primary revenue driver for retail. |
| Non-brand Search | 15-25% | Category and product queries. |
| Display / retargeting | 5-10% | Cart abandoners, product viewers. |
| Demand Gen / YouTube | 5-10% | Discovery and prospecting. |
| Testing reserve | 10-15% | |

---

## Brand vs non-brand

This split is the single most debated line in any media plan. Hold the line.

- Brand is cheap and converts extremely well because the searcher already wants
  you. That makes brand CPA look great and tempts over-investment. Resist it:
  brand mostly harvests demand you already created, so it is not growth.
- Cap brand at roughly 5-15% of the budget. Run it primarily as a defense
  against competitors bidding on your name and to control the message on your
  own SERP.
- Non-brand is where you pay to acquire customers who do not yet know you. It is
  the growth line. Expect a higher CPA than brand; judge it against your target
  CPA, never against brand's CPA.
- When reporting performance, always separate brand and non-brand. A blended
  CPA that looks healthy can hide non-brand bleeding because brand is masking it.

---

## The testing reserve

Carve out 10-20% of every budget for testing and never spend it on proven
campaigns. Its job is to keep the account learning:

- A new campaign type you have not run (e.g. first Demand Gen test).
- A new audience or keyword theme.
- A landing-page or offer variant for an existing winner.

Without a standing reserve, the account ossifies around what worked last quarter
and stops finding the next efficient channel. This is the exploration half of
the explore/exploit balance.

---

## How the allocator ranks campaign types

`scripts/budget_allocator.py` scores each campaign type and fills the budget in
score order up to each type's capacity ceiling:

1. Efficiency: CPA = CPC / CVR. Lead-gen ranks by inverse CPA; ecommerce ranks
   by ROAS = AOV / CPA.
2. Intent multiplier: high-intent capture is nudged ahead of cold reach so the
   convertible demand is funded before prospecting.
3. Capacity ceiling: each type has a realistic maximum share. Money does not
   pile into one campaign past the point where it can spend efficiently.
4. Scenario multiplier: conservative tightens ceilings (fund only the best),
   aggressive widens them (push volume, accept a higher blended CPA).

Run conservative / moderate / aggressive and present moderate as the
recommendation with the other two as the sensitivity band.

---

## Pacing rules that protect the plan

- Scale a campaign by 15-20% at a time, then wait 3-5 days. Bigger jumps reset
  Smart Bidding's learning phase and spike CPA.
- Never scale a campaign that has not hit its CPA target yet.
- Re-forecast monthly against actuals. The plan is a hypothesis; actuals are the
  truth. Shift budget from underperformers to winners every month.
- Account for the learning period: a brand-new campaign or a big budget change
  runs inefficiently for the first 1-2 weeks. Build that into the forecast.

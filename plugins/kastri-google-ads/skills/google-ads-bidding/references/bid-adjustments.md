# Bid Adjustments and How They Interact with Smart Bidding

Bid adjustments (modifiers) nudge bids up or down for a device, location, audience,
ad schedule or demographic. They matter on manual and semi-automated strategies -
but Smart Bidding largely ignores most of them, because it already sets a unique
bid per auction using far more signals than a flat percentage. Know which still
apply before you spend time tuning modifiers.

## What still applies under Smart Bidding

| Adjustment | Manual CPC / Max Clicks | Target CPA / Max Conversions | Target ROAS / Max Conv Value |
|---|---|---|---|
| Device | Applies | Ignored (bidding sets per-auction) | Ignored |
| Location | Applies | Ignored | Ignored |
| Ad schedule (dayparting) | Applies | Ignored | Ignored |
| Audience (Observation) | Applies | Ignored (used as a signal) | Ignored |
| Demographic | Applies | Ignored | Ignored |
| -100% (exclusion) | Applies | **Still applies** | **Still applies** |

The one modifier that always works, even under Smart Bidding, is a **-100%
adjustment** - it excludes the device, location, schedule slot or audience entirely.
Everything between -100% and a positive bump is overridden by Smart Bidding's own
per-auction bid.

So under tCPA/tROAS you do not "bid up mobile by 20%"; the algorithm already values
each mobile auction on its merits. What you can still do is hard-exclude (-100%) a
device, a region, or a daypart that is structurally unprofitable.

## Targeting vs Observation for audiences

- **Observation** mode adds an audience as a *signal* without restricting reach.
  Under Smart Bidding this is the default and correct choice - the algorithm learns
  from it. Use Observation to feed remarketing, in-market and customer-match lists
  into bidding without narrowing who sees the ads.
- **Targeting** mode *restricts* the campaign/ad group to only that audience. Use it
  only when you genuinely want to limit reach (e.g. an RLSA-only campaign that should
  show only to past visitors).

Layering high-value audiences in Observation is one of the most effective things you
can do for Smart Bidding: it gives the model a strong intent signal without you
guessing a bid multiplier.

## Modifiers worth setting on manual/semi-automated strategies

If a campaign is on Manual CPC or Maximize Clicks, modifiers are live and useful:

- **Device:** lower or raise mobile vs desktop where conversion rate clearly differs.
  Check segment data before adjusting; do not assume mobile is worse.
- **Location:** raise bids in regions with higher conversion value; exclude regions
  you cannot serve.
- **Ad schedule:** raise bids in hours/days that convert; cut or pause dead hours.
  Only act on statistically meaningful patterns, not a few clicks.
- **Audience (RLSA):** bid higher on past visitors searching your terms; exclude
  recent converters from prospecting.
- **Demographic:** adjust by age/gender/household income only when the data is clear
  and the product genuinely skews.

## Exclusions that apply regardless of strategy

These reduce wasted spend on every strategy:

- Exclude existing customers and recent converters from prospecting (Customer Match,
  with -100% or audience exclusion).
- Exclude irrelevant locations you do not serve.
- Add negative keywords (not a bid modifier, but the highest-leverage "adjustment"
  on Search) to stop Smart Bidding and broad match buying off-intent queries.

## Practical guidance

1. On Smart Bidding, stop tuning percentage modifiers - they are mostly inert. Spend
   that effort on conversion-value accuracy, audience signals (Observation), and
   negatives instead.
2. Use -100% exclusions to carve off structurally unprofitable segments the
   algorithm cannot avoid on its own.
3. Reserve device/location/schedule bumps for campaigns still on manual or
   max-clicks bidding.
4. After adding or changing audience signals, give Smart Bidding a learning window
   before reading results.

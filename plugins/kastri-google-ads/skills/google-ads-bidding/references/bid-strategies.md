# Google Ads Bid Strategies

When to use each strategy, the data it needs to work, and how to set its target.
The throughline: get clicks, then get conversions, then control cost or value with
a target - and only once there is enough conversion data for the algorithm to learn.
Jumping straight to a target on thin data wastes budget while the system flails.

## The progression

```
Manual CPC / Maximize Clicks      -> gather traffic and conversion data
        |
Maximize Conversions               -> ~15-30 conv/30d, no target yet
   (or Maximize Conversion Value)     (use value version if value is tracked)
        |
Target CPA                         -> ~30 conv/30d, cost goal
   (or Target ROAS)                   ~50 conv/30d + value tracking, value goal
```

Move up a rung only when the conversion volume supports it. Move back down a rung
if volume collapses (seasonality, budget cut) and a target starts starving the
campaign.

## Strategy reference

### Manual CPC

- **What it does:** you set the max CPC per keyword/ad group; no automation.
- **When to use:** brand-new campaigns with zero conversion history, or when you
  need full control to seed data. Increasingly a starting point, not a destination.
- **Data needed:** none.
- **Target to set:** a max CPC bid, informed by Keyword Planner CPC estimates.
- **Guardrail:** never pair Manual CPC with Broad match - broad match relies on
  Smart Bidding to decide which queries are worth buying. With manual bids it will
  buy junk traffic.

### Maximize Clicks

- **What it does:** automated bidding to get the most clicks for the budget.
- **When to use:** very early, when the goal is traffic and data, not efficiency;
  or for upper-funnel campaigns where clicks are the proxy.
- **Data needed:** none.
- **Target to set:** a max CPC bid limit (about 1.5-2x your expected CPC) so it
  does not overpay for clicks.
- **Guardrail:** it optimises for clicks, not conversions - do not leave it on once
  you have conversion volume.

### Maximize Conversions

- **What it does:** spends the full budget to get the most conversions, setting its
  own implicit CPA.
- **When to use:** you have some conversion signal (~15-30/30d) but not enough for a
  stable target, and you want volume.
- **Data needed:** working conversion tracking; a handful of conversions to start.
- **Target to set:** none. It will spend the whole budget, so the budget IS the lever.
- **Guardrail:** because it spends in full, an uncapped budget can run CPA up; add a
  Target CPA once you reach ~30 conversions/30d.

### Target CPA (tCPA)

- **What it does:** maximises conversions while holding average cost per conversion
  near your target.
- **When to use:** lead-gen or any account where conversions are not (reliably)
  valued, and you have steady volume.
- **Data needed:** ~30 conversions in the trailing 30 days for stable learning.
- **Target to set:** your tCPA in currency. Anchor it to value per conversion x
  margin - a tCPA above that loses money per conversion. Start near your recent
  actual CPA, then tighten 10-20% at a time.
- **Guardrail:** a tCPA set far below current CPA will throttle volume to near zero
  while the system can only find a few cheap conversions.

### Maximize Conversion Value

- **What it does:** spends the full budget to maximise total conversion value,
  setting its own implicit ROAS.
- **When to use:** e-commerce or any value-tracked account with conversion volume
  but below the tROAS threshold.
- **Data needed:** conversion-value tracking plus conversion volume.
- **Target to set:** none (budget is the lever). Add a tROAS once you reach
  ~50 conversions/30d.
- **Guardrail:** without value tracking it has nothing to maximise - fix tracking first.

### Target ROAS (tROAS)

- **What it does:** maximises conversion value while holding return on ad spend near
  your target.
- **When to use:** value-tracked accounts (e-commerce, value-based lead gen) with
  enough volume, when efficiency must hold at a number.
- **Data needed:** ~50 conversions in the trailing 30 days AND conversion-value
  tracking. Both are required.
- **Target to set:** tROAS as a percentage - 5x ROAS is entered as 500%. Set it
  above break-even ROAS (100 / margin%) and ideally at 1.5-2x break-even to fund
  growth. Move it 10-20% at a time.
- **Guardrail:** never set Target ROAS without conversion-value tracking; never set
  it below break-even and expect profit.

## Break-even ROAS and target sanity

`break-even ROAS = 100 / margin%`. At 30% margin that is 3.3x. A tROAS at or below
break-even spends profitably-priced budget at a loss after product cost. Use
`scripts/roas_calculator.py` to compute it and confirm any tCPA/tROAS target clears
it before you set it in the account.

## Learning periods

Every strategy switch, and any target change beyond ~20%, restarts a 1-2 week
learning period where performance is unstable. Do not judge results inside it, and
do not stack changes - make one change, let it settle, then measure.

# Google Ads Forecast Method

How the scripts turn a plan into best/likely/worst results, and why each step works
the way it does. The goal is a forecast you can defend on a planning call, not a
single optimistic number.

## The funnel identity

Every Google Ads forecast is the same chain of multiplications. Get the inputs
right and the math is trivial; the skill is in the inputs.

```
impressions  = clicks / CTR
clicks       = budget / CPC            (or budget = clicks x CPC)
conversions  = clicks x CVR
revenue      = conversions x value-per-conversion
ROAS         = revenue / spend
CPA          = spend / conversions
profit       = revenue x margin% - spend
```

`budget_forecaster.py` runs this top-down from a budget, or inverts it
(`--target-conversions`) to solve for the spend a conversion goal requires:
`budget = (target_conversions / CVR) x CPC`.

## Where the inputs come from

Order of preference, best first. Your own data always beats a benchmark.

1. **Account history** - last 30-90 days of the same campaigns, same match types,
   same devices. Pull CTR, CPC and CVR from the Google Ads UI or API.
2. **Keyword Planner forecast** - Google's auction-aware estimate of impressions,
   clicks and average CPC for a keyword set at a given bid/budget. Use it to sanity
   check clicks and CPC, not conversions (it does not know your landing page).
3. **GA4 / conversion tracking** - value-per-conversion (AOV) and assisted-conversion
   context. Import offline conversions when leads close days or weeks later.
4. **Benchmarks** - only when there is no history. See `benchmarks.md`. Treat as a
   wide prior, not a target.

## Scenario logic (best / likely / worst)

The two inputs that move a forecast most are **CVR** (did the landing page and
audience convert?) and **CPC** (did the auction cost what we assumed?). So the
scenario band is applied to those two, not to revenue directly.

- **Likely** = planned CPC and blended CVR.
- **Worst** = CPC up by the variance band, CVR down by it. Fewer clicks, each
  converting less often.
- **Best** = CPC down, CVR up.

Default band is +/-25%. Widen it for new accounts, new offers, or thin data
(+/-35%); tighten it for mature campaigns with stable history (+/-15%). A
best-to-worst spread above ~80% of the likely case is a flag that the plan is too
uncertain to commit a hard number - say so.

`results_forecaster.py` applies the band per line and rolls the three tiers up to
account level. `budget_forecaster.py` applies it to a single funnel.

## Blended conversion rate

When a line has both recent (last 30d) and long-run (last 12mo) history, blend
them 70/30 toward recent. Recent data captures the current regime (creative,
landing page, competition); the long-run rate stabilises a noisy short window.
This is the same blend `results_forecaster.py` discloses per line. With only one
window, use it; with neither, fall back to the profile prior.

## The learning period

A budget change, a new campaign, or a bid-strategy switch puts Smart Bidding back
into a learning phase where performance is below steady state. `budget_forecaster.py`
models this as an effective-CVR ramp: ~70% of steady state in month 1, ~90% in
month 2, 100% from month 3. Do not promise month-1 numbers at steady-state
efficiency, and exclude the first 1-2 weeks after any change from
actuals-vs-forecast comparisons.

## Seasonality

Demand and auction prices move by quarter and around events (see `benchmarks.md`).
Apply per-month multipliers to the budget and expect CPCs and CPMs to rise in Q4
even at constant strategy. `budget_forecaster.py --seasonal` takes a comma list of
monthly multipliers.

## Coverage ratio and gap analysis

Coverage = likely conversion value / goal. Below 100% the plan does not reach the
goal at the assumed inputs; the gap closes by one of three levers, in this order of
preference:

1. **CVR** - cheapest gain. Better landing page, tighter match, stronger RSA assets.
2. **Budget** - buys more clicks at the same efficiency, but watch marginal ROI
   (`channel_roi_analyzer.py`): past a campaign's inflection spend the next dollar
   loses money.
3. **Goal** - if neither moves enough, the goal was set above what the inputs support.
   Reset it rather than pretend.

## Disclose the assumptions

Every script prints its assumptions because a forecast without them is theatre.
Always present the assumption block (windows, variance band, blended rates, ramp)
next to the numbers so the reader can judge how much to trust the likely case.

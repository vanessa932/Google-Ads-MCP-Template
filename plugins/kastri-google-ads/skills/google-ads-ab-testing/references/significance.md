# Significance, Sample Size, and Duration

How to size a Google Ads experiment, how long to run it, and how to read the result
without fooling yourself. Most failed tests fail on statistics, not on the idea -
they are under-powered, called early, or run on the wrong baseline.

## The four inputs

1. **Baseline conversion rate** - the control arm's current conversions / clicks.
   Use the specific campaign or ad group being tested, not a site-wide average.
2. **Minimum detectable effect (MDE)** - the smallest relative lift worth detecting
   (e.g. 0.15 = +15%). Smaller MDE means a much larger sample.
3. **Significance level (alpha)** - usually 0.05 (95% confidence). The chance of
   declaring a winner that is really noise.
4. **Statistical power** - usually 0.80. The chance of detecting a real effect of
   size MDE. Below 0.80 you risk missing real wins (Type II error).

`scripts/sample_size_calculator.py` and `scripts/experiment_planner.py` take these
and return clicks needed per arm via the two-proportion z-test:

```
n = (Z_alpha/2 + Z_beta)^2 * (p1(1-p1) + p2(1-p2)) / (p2-p1)^2
```

## Sample size moves fast with baseline and MDE

Lower baselines and smaller MDEs explode the sample. Rough clicks per arm at
alpha 0.05, power 0.80:

| Baseline CVR | +10% lift | +20% lift | +50% lift |
|---|---|---|---|
| 1% | ~380,000 | ~97,000 | ~16,000 |
| 3% | ~120,000 | ~31,000 | ~5,200 |
| 5% | ~72,000 | ~18,000 | ~3,100 |
| 10% | ~34,000 | ~8,700 | ~1,500 |
| 20% | ~16,000 | ~4,000 | ~700 |

Implication for Google Ads: at typical Search click volumes, only sizeable changes
(15%+ relative lift) are detectable in a reasonable window. Tiny tweaks on a
low-baseline campaign will never reach significance - do not run them.

## Duration

```
duration (days) = (clicks needed per arm x 2) / daily clicks across both arms
```

Then apply the run-length rules:

- **Minimum one full week** regardless of sample, to cover day-of-week effects.
- **Two business cycles** for B2B.
- **4-8 weeks maximum.** Past that, novelty effects fade and external factors
  intrude. If the math says longer, raise the MDE, reduce variants, or test upstream
  where traffic is higher.

## Reading the result

`scripts/experiment_planner.py --read` computes the observed lift, the two-proportion
z-test p-value, and whether it clears alpha. Read it once, at the planned sample.

- **p < alpha and lift positive** -> winner; roll out the variant.
- **p < alpha and lift negative** -> loser; keep control.
- **p >= alpha** -> inconclusive; keep control or extend (within the max duration).

Always check **practical** significance too: a statistically significant +2% lift on
a small base may not be worth the implementation cost, and a "win" that worsens a
guardrail (CPA, conversion value) is not a win.

## Common pitfalls

1. **Calling tests early (peeking).** Looking repeatedly and stopping the first time
   it looks significant inflates the false-positive rate far above the stated alpha.
   On a fixed-horizon test, run to the committed sample, then decide. If you must be
   able to stop early, use a sequential / always-valid method - not naked peeking.
2. **Under-powering.** Launching without checking the sample, then reading noise as a
   result. The planner flags when the observed arms are below the needed sample.
3. **Wrong baseline.** Using a site-wide or account-wide CVR instead of the tested
   campaign's. The sample-size math is only as good as the baseline.
4. **Ignoring the learning period.** Judging a bid-strategy experiment during the
   first 1-2 weeks while Smart Bidding relearns. Exclude that window.
5. **Multiple variants without correction.** Each extra arm adds comparisons and
   false-positive risk; 3 arms need roughly 1.5x the sample, 4 arms roughly 2x.
   Apply a correction or reduce variants.
6. **Segment-after-the-fact.** Powering for total traffic, then slicing by device or
   audience. If you plan to analyse a segment, power for that segment's smaller size.
7. **Stopping the moment it is significant but before a full week.** Day-of-week
   effects can flip an early read. Honour the minimum run length.

## When traffic is too thin to test

If the required sample needs more than ~8 weeks at current click volume:

- Raise the MDE - accept detecting only larger effects.
- Test higher in the funnel (clicks > conversions) where volume is greater.
- Reduce to a single, highest-confidence variant.
- Pool similar campaigns into one experiment if the change applies to all.
- Decide on qualitative evidence instead of a test you cannot power - and say so.

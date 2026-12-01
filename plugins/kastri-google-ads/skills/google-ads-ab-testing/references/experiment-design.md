# Google Ads Experiment Design

How to set up an experiment in Google Ads that actually answers a question, and
what is worth testing. A test is only as good as its design: change one thing,
split fairly, hold everything else constant, and decide the stop rule before you launch.

## Use drafts and experiments, not two live campaigns

Running two near-identical live campaigns to "test" against each other does not
work - they compete in the same auctions, cannibalise each other, and the split is
not controlled. Google Ads **campaign experiments** (built from a draft) split the
auction traffic between control and experiment fairly and report the two arms
side by side. Use them for:

- **Bid-strategy experiments** - test Manual CPC vs Maximize Conversions, or one
  tROAS target vs another, on a true 50/50 split.
- **Landing-page / final-URL experiments** - send the experiment arm to a new page.
- **Broader structural tests** - new targeting, match types, or campaign settings.

For **ad copy** specifically, RSA ad rotation and ad-variation experiments compare
asset sets within an ad group; these are the right tool for headline/description tests.

## The one-variable rule

Change exactly one thing between control and variant. If you change the headline
*and* the landing page, a win tells you nothing about which change caused it - you
cannot act on the result. Examples of a single variable:

- RSA test: new headlines/descriptions, same landing page, same targeting.
- Landing-page test: new page, same ads, same targeting, same bids.
- Bid-strategy experiment: new strategy, same budget, ads, keywords, schedule.

Everything else - budget, targeting, keywords, geo, schedule, devices, and the
calendar window - must match between arms.

## What to test (in priority order)

Test the things with the largest, most learnable impact first.

1. **Bid strategy** - moving from manual to Smart Bidding, or changing a tCPA/tROAS
   target, is high-leverage and clean to test with experiments.
2. **Landing page** - the post-click experience often drives more conversion-rate
   movement than the ad. Test page layout, headline, form length, offer.
3. **Ad copy (RSA)** - headline angle and primary message. Test the concept/angle
   first; it moves CTR and CVR more than wording tweaks.
4. **Offer / CTA** - the promise itself (free trial vs demo, discount framing).
5. **Audience signals** - adding a high-intent audience in Observation mode.

Lower-leverage tweaks (a single word, button colour) rarely clear significance at
Google Ads click volumes; spend the traffic on changes big enough to detect.

## Hypothesis format

Write the hypothesis before launch so the test has a clear pass/fail:

> Because [observation / data], we believe [change] will cause [expected outcome]
> for [audience]. We will know it worked when [primary metric] improves by at least
> [MDE] at [confidence].

## Primary metric and guardrails

- **Primary metric:** usually conversion rate (conversions / clicks). Pick one and
  pre-commit. For value tests, use conversion value per click.
- **Guardrails:** metrics that must not get worse - CPA, conversion value, and
  (for landing-page tests) bounce or page-load time. A "winner" that lifts CVR but
  tanks conversion value is not a winner.

## Split, duration, and the stop rule

- **Split:** 50/50 between control and experiment.
- **Sample:** compute the clicks needed per arm with `scripts/sample_size_calculator.py`
  or `scripts/experiment_planner.py` before launch, and commit to it.
- **Minimum duration:** at least one full week to cover weekday/weekend cycles, even
  if the sample arrives faster. For B2B, cover at least two business cycles.
- **Maximum duration:** avoid running past 4-8 weeks - novelty wears off and external
  factors creep in. If the sample needs longer than that at current traffic, raise
  the MDE or test higher in the funnel where clicks are greater.
- **Stop rule:** decided before launch. Run to the planned sample, then read it once.
  Do not peek-and-stop (see `references/significance.md`).

## Learning-period caution

A bid-strategy experiment, or any change that restarts Smart Bidding learning, will
underperform for the first 1-2 weeks. Exclude that window from the comparison or the
experiment arm is judged during a handicap it will grow out of.

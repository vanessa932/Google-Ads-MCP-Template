# Google Ads Audit Rubric

`scripts/account_health_scorer.py` produces a weighted 0-100 score. This
reference defines the scoring formula, category weights, severity multipliers,
grade bands, and the quick-wins rule so the score is reproducible and defensible.

## Scoring formula

```
Category_Score  = sum(Check_Result x Severity_Multiplier) / sum(Severity_Multiplier) x 100
Account_Score   = sum(Category_Score x Category_Weight)
Aggregate_Score = sum(Account_Score x Budget_Share)   (cross-platform only)
```

Check_Result maps pass = 1.0, warn = 0.5, fail = 0.0.

## Severity multipliers

| Severity | Multiplier | Meaning | SLA |
|---|---|---|---|
| Critical | 5.0x | Blocks revenue or burns budget | Fix immediately |
| High | 3.0x | Significant performance impact | Fix within 1 week |
| Medium | 1.5x | Optimization opportunity | Fix within 1 month |
| Low | 0.5x | Polish / best practice | Backlog |

A single critical failure drops its category hard - this is correct. A missing
conversion tag invalidates everything downstream, so the score should reflect
that the account is effectively broken until it is fixed.

## Google Ads category weights

| Category | Weight | Key checks |
|---|---|---|
| Conversion Tracking | 25% | Tag installed, Enhanced Conversions, attribution model, conversion window |
| Wasted Spend | 20% | Negative keywords, search-terms review, match-type rules, kill rules |
| Account Structure | 15% | Naming conventions, ad-group size, campaign types |
| Keywords | 15% | Quality Score >= 6, duplicates, match types, intent alignment |
| Ads | 15% | RSA >= 3 headlines, Ad Strength, assets, Performance Max hygiene |
| Settings | 10% | Location (Presence), schedules, networks, Smart Bidding fit |

Conversion Tracking carries the most weight because every downstream decision
depends on it being correct.

## Grade bands

| Grade | Score | Meaning |
|---|---|---|
| A | 90-100 | Excellent - maintain and scale |
| B | 75-89 | Good - address high-priority items |
| C | 60-74 | Needs work - systematic improvements |
| D | 40-59 | Poor - significant issues blocking performance |
| F | < 40 | Critical - fundamental restructuring needed |

Bands are calibrated wider than SEO scoring because ad accounts usually carry
more actionable-but-non-critical issues (missing assets, average Ad Strength).

## Quick-wins rule

```
Quick Win = severity in {critical, high} AND result = "warn"  (not a full fail)
```

These are important issues that are partially working, so the fix is usually
small: enable a toggle, add a few negatives, theme a PMax asset group, activate
an asset. They are the fastest points on the board.

## Current Google Ads checklist (what "good" looks like)

- Conversion tracking installed, Enhanced Conversions on, data-driven
  attribution, 30-90 day window, no pageview-as-primary.
- Negative keyword lists applied; search-terms report reviewed in the last 30
  days; no broad match without Smart Bidding.
- Quality Score >= 6 on top spenders; no cross-campaign duplicate keywords.
- RSAs with >= 3 (ideally many) headlines and Ad Strength Good/Excellent.
- Assets live: sitelinks, callouts, structured snippets, images.
- Performance Max with themed asset groups and audience signals.
- Location targeting set to Presence; Smart Bidding strategy matches the goal
  (tCPA for lead gen, tROAS for value).

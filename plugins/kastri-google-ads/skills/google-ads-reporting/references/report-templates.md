# Google Ads Report Templates by Cadence

Match the report to the decision cadence: a weekly is a quick-scan for the team,
a monthly is the stakeholder record, and a QBR is the strategic review for
leadership. The same eight-section structure scales across all three; you simply
expand or compress it. `scripts/report_builder.py` assembles the core sections
(KPI dashboard, winners/losers, period deltas, 2x2 recommendations).

## The eight-section structure

1. **Executive summary** - 2-3 sentences: headline metric with trend, one win,
   one concern.
2. **KPI dashboard** - table: Metric | This Period | Prior Period | Change |
   Target | Status (On track / At risk / Off track).
3. **Trend analysis** - direction over 4+ periods, inflection points, seasonality.
4. **What worked** - top 3-5 campaigns/ad groups with data and why.
5. **What needs improvement** - bottom 3-5 with hypotheses and fixes.
6. **Insights** - patterns not obvious from the headline metrics.
7. **Recommendations** - each with what / why / impact / effort / priority,
   prioritized in the 2x2 matrix.
8. **Next period focus** - top 3 priorities, tests to run, targets.

## Weekly report (team standup, quick-scan)

- Top 3 metrics with week-over-week change.
- What worked this week (1-2 bullets with data).
- What needs attention (1-2 bullets with data).
- This week's priorities (3-5 action items).

Keep it to half a page. The job is to catch anomalies and reallocate fast, not
to narrate.

## Monthly report (stakeholder record)

1. Executive summary (3-5 sentences).
2. KPI dashboard (table with month-over-month and target comparison).
3. Campaign-by-campaign performance summary.
4. Campaign highlights and results.
5. What worked and what did not, with hypotheses.
6. Recommendations and next-month priorities.
7. Budget spend vs plan.

## Quarterly Business Review (QBR, leadership)

1. Quarter performance vs goals.
2. Year-to-date trajectory.
3. Channel and campaign-type ROI analysis.
4. Campaign performance summary.
5. Competitive and market observations.
6. Strategic recommendations for next quarter.
7. Budget request and allocation plan.
8. Key experiments and learnings.

See `qbr-structure.md` for the narrative arc that holds a QBR together.

## Dashboard design principles

- Lead with metrics that map to business objectives (conversions, value, ROAS,
  CPA), not vanity metrics (impressions in isolation).
- Show trends over time, not just a point-in-time snapshot.
- Always include comparison context: prior period, target, benchmark.
- Use consistent status coding: On track / At risk / Off track.
- Keep the dashboard to one screen; detail goes in an appendix.

## Recommendation prioritization (2x2)

|  | Low effort | High effort |
|---|---|---|
| **High impact** | Do first | Plan for next sprint |
| **Low impact** | Do if time allows | Deprioritize |

Every recommendation states what to do, why (tied to a specific data point),
expected impact, and effort. `report_builder.py` emits this table directly.

## After the report

Offer to: produce a slide-ready summary (hand off to google-ads-presentation),
draft a stakeholder email, dive deeper into a metric or campaign, or set up a
reusable template for next period.

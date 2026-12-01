# Quality Score: The Three Components and How to Lift Each

Quality Score is a 1-10 keyword-level diagnostic, not a bidding input you set.
It is built from three components, each rated Below average / Average / Above
average. A higher Quality Score raises Ad Rank and lowers the actual CPC you pay,
so improving the weakest component is one of the cheapest ways to cut cost and
win more impressions. Estimate it with `scripts/quality_score_estimator.py`.

## The three components

| Component | The question it answers | Weight |
|---|---|---|
| **Expected CTR** | Will this keyword's ad get clicked, controlling for position? | High |
| **Ad Relevance** | Does the ad copy match the intent behind the search? | Medium |
| **Landing Page Experience** | Is the page relevant, useful, and fast for this query? | High |

Expected CTR and Landing Page Experience carry more weight than Ad Relevance, so
when two components are weak, fix the higher-weighted one first.

## Lifting Expected CTR

- Tighten keyword-to-ad-group mapping so each ad group has a single tight theme.
- Write RSA headlines that include the keyword and a clear benefit; pin the
  strongest where it helps.
- Add negative keywords so the ad stops showing on low-intent queries that drag
  CTR down.
- Use assets (sitelinks, callouts, images) and stronger CTAs to win more clicks.

## Lifting Ad Relevance

- Mirror the exact search term in a headline and in the display path.
- Split broad ad groups so the copy can speak to one intent.
- Use keyword insertion or dynamic headlines where it reads naturally.
- Remove keywords no ad in the group actually addresses.

## Lifting Landing Page Experience

- Match the landing page H1 and offer to the ad that was clicked (message
  match) - this is the single biggest lever.
- Speed up the page: LCP under 2.5s, remove render-blocking scripts, use a CDN.
- Make one benefit-led CTA prominent and cut form friction.
- Add original, useful content and trust signals relevant to the query, and
  ensure the mobile experience is solid.

## Why it pays twice

Lifting Quality Score improves both Ad Rank (you show more often, higher) and
your effective CPC (you pay less for the same position). It is one of the few
levers that improves the numerator and the denominator of ROAS at the same time.
Message match in particular lifts both Ad Relevance and Landing Page Experience,
two of the three components, from a single fix.

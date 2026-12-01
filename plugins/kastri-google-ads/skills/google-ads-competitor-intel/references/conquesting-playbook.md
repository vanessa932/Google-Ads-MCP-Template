# Conquesting Playbook for Google Ads

Conquesting means bidding on demand around a competitor to win clicks, switchers,
and comparison shoppers. Done well it captures high-intent buyers at the moment
they are evaluating; done badly it overpays for traffic that will never switch
and risks policy and trademark trouble.

## The four conquesting formats

Map each to the page you send the click to and the searcher's stage.

### 1. Alternative (singular)
Keywords: `<competitor> alternative`, `alternative to <competitor>`,
`best <competitor> alternative`.
Stage: actively looking to leave. Highest intent in the set.
Page: a dedicated `/<competitor>-alternative` page that validates their pain,
positions you as the alternative, and reduces switching friction.
Match: phrase + exact.

### 2. Tools like / alternatives (plural)
Keywords: `tools like <competitor>`, `apps like <competitor>`,
`software like <competitor>`, `similar to <competitor>`.
Stage: researching options, earlier in the journey.
Page: a `/<competitor>-alternatives` page that honestly lists real options with
you first. Being genuinely helpful builds trust and ranks. Broad match here
needs Smart Bidding plus negatives.

### 3. Vs (head-to-head)
Keywords: `<competitor> vs <brand>`, `<brand> vs <competitor>`,
`<competitor> comparison`.
Stage: directly comparing two named products.
Page: a `/vs/<competitor>` page with an honest at-a-glance table, paragraph
comparisons, and explicit "who each is best for". Lead with the dimension where
you clearly win; be fair on parity or you lose credibility.
Match: phrase + exact.

### 4. Switch / pricing
Switch keywords: `switch from <competitor>`, `migrate from <competitor>`,
`leaving <competitor>`. Transactional; lead with migration support and risk
reversal.
Pricing keywords: `<competitor> pricing`, `<competitor> cost`. Price-shoppers;
win on transparency and value, never by disparaging the competitor.

The `conquest_keyword_builder.py` script generates all four formats per
competitor with match types, an RSA angle, and a per-cluster trademark caution.

## Which competitors to attack

Do not conquest everyone. Use the `competitor_gap_matrix.py` output:
- Attack (win rate >= 60%): you win the comparison click, so conquesting pays.
  Lead with your advantages.
- Selective (40-60%): conquest only the formats where you clearly win; lean on
  offer, proof, and migration rather than capability claims.
- Avoid (< 40%): do not pay to send comparison shoppers to a page where you
  lose. You fund their consideration set and waste budget.

## Copy rules

- Lead with a real advantage (a USP headline from the gap matrix), not a
  generic claim.
- Be honest about parity and even the competitor's strengths on vs/alternative
  pages; evaluators verify, and credibility converts.
- Pair every conquest cluster with a matching landing page; generic homepages
  tank Quality Score and conversion on conquest traffic.
- Offer and risk reversal (free trial, free migration, money-back) do the
  heavy lifting for switch and alternative clusters.

## Trademark and policy

Bidding on a competitor's trademark as a keyword is generally permitted by
Google in most regions. Using the trademark in your ad text is restricted and
can be disapproved or trigger a complaint from the trademark owner. Default to
keeping competitor names in the keyword and landing page, and keep ad text about
your own brand and benefits, unless you have confirmed rights. See
`auction-insights.md` for reading whether conquesting is actually working.

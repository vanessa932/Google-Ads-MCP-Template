# Google Ads Account Structure

A clean account structure is the difference between a campaign you can optimize
and one you cannot read. The rule: tight themes in, clean reporting out. Every
ad group should answer one query intent so the ad and landing page can match it.

---

## The hierarchy

```
Account
\-- Campaign (budget + bid strategy + geo/language live here)
   \-- Ad Group (one tight theme = one query intent)
      +-- Keywords (5-15, tightly related, Phrase + Exact)
      +-- Negative keywords (ad-group and campaign level)
      \-- Ads (2-3 RSAs per ad group)
```

Budget and bid strategy are set at the campaign level. Targeting (location,
language, schedule, devices) is set at the campaign level. Keywords and ads live
at the ad-group level.

---

## Campaign priority order

Build campaigns in this order. Higher priority means it captures the most
valuable, highest-intent traffic and deserves protection.

1. Search - Brand: protect your branded terms. Cheap, converts best. Cap it.
2. Search - Non-brand (Solution / Category): the growth engine. People searching
   for what you do but who do not know you yet.
3. Search - Competitor (optional): bid on competitor names. Lower CVR, use with
   care and never use their trademark in ad copy.
4. Shopping / Performance Max (ecommerce): product-driven capture + prospecting.
5. Display - Retargeting: re-engage warm visitors who did not convert.
6. Demand Gen / YouTube: create demand at the top of the funnel.

Separate brand and non-brand into different campaigns always. A blended CPA hides
non-brand performance behind brand's artificially low cost.

---

## One theme per ad group

The single most common structural mistake is cramming unrelated keywords into one
ad group. If an ad group contains "project management software" and "team chat
app," no single ad can be relevant to both, and Quality Score suffers.

Fix: one ad group = one theme = one query intent. Each gets its own tight keyword
set and its own RSAs written for that intent. `campaign_structure_builder.py`
enforces this by giving every theme its own ad group.

---

## Match-type strategy at launch

| Match type | When to use | Why |
|------------|-------------|-----|
| Exact | The keyword you most want to win | Tightest control; highest intent |
| Phrase | Variations around the core term | Captures intent without over-reaching |
| Broad | Only after 30+ conversions | Needs Smart Bidding conversion data to steer it; do not launch on it |

Launch every non-brand ad group with Phrase + Exact only. Broad match relies on
Smart Bidding signals that a brand-new campaign does not have yet, so launching
on broad burns budget on irrelevant queries. Add broad later, once the campaign
has conversion history, and watch the search-terms report weekly to mine new
keywords and find negatives.

Brand campaigns use Exact match on the brand term, with a Phrase variant for
brand + category.

---

## Naming conventions

Consistent names make reporting and bulk edits possible. Use:

```
GOOG_<Type>_<Theme>_<Geo>
```

Examples:
- `GOOG_Search_Brand_US`
- `GOOG_Search_NonBrand_US`
- `GOOG_Shopping_Catalog_US`
- `GOOG_PMax_Prospecting_US`
- `GOOG_Display_Retarget_US`

The `GOOG_` prefix lets you filter all Google Ads campaigns in a cross-channel
report. Keep ad-group names short and theme-based (`ProjectManagement`,
`TeamCollaboration`) so they read cleanly in the search-terms report.

---

## Bid strategy progression

Do not start a new campaign on an aggressive automated strategy with no data.

1. Launch: Maximize Conversions (or Manual CPC if you want tight control).
2. After ~30 conversions: add a target (Target CPA / Target ROAS) so the
   algorithm has a goal.
3. Steady state: Maximize Conversion Value with tROAS (ecommerce) or Maximize
   Conversions with tCPA (lead gen).

Smart Bidding needs roughly 30 conversions in 30 days per campaign to perform.
Below that, keep the strategy simple and the structure consolidated so signal is
not fragmented across too many thin campaigns.

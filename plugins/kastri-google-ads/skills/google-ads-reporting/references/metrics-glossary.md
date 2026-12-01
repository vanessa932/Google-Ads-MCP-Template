# Google Ads Metrics Glossary

Definitions and what each metric tells you. Use these consistently across every
report so clients learn one vocabulary. `scripts/campaign_roi_calculator.py` and
`scripts/report_builder.py` compute most of these.

## Core efficiency metrics

| Metric | Definition | What it tells you |
|---|---|---|
| Impressions | Times an ad was shown | Reach and budget utilization |
| Clicks | Clicks on the ad | Traffic generated |
| CTR (Click-Through Rate) | Clicks / Impressions | Ad and keyword relevance; feeds Quality Score |
| CPC (Cost Per Click) | Spend / Clicks | Cost of traffic; driven by auction and Quality Score |
| CPM (Cost Per Mille) | Spend / Impressions x 1000 | Cost of awareness (Display/Video) |
| CvR (Conversion Rate) | Conversions / Clicks | Landing page and offer effectiveness |
| CPA (Cost Per Acquisition) | Spend / Conversions | Full-funnel cost efficiency; the lead-gen north star |
| CPL (Cost Per Lead) | Spend / Leads | Cost efficiency before sales qualification |
| ROAS (Return On Ad Spend) | Conversion value / Spend | Revenue efficiency; the e-commerce north star |
| ROI | (Revenue - Spend) / Spend x 100 | Profit efficiency as a percentage |
| Conv. Value | Total revenue/value attributed to conversions | Revenue the account produced |

## Auction and competitive metrics

| Metric | Definition | What it tells you |
|---|---|---|
| Quality Score | Google's 1-10 keyword rating | Composite of expected CTR, ad relevance, landing page experience; lifts Ad Rank and cuts CPC |
| Ad Rank | Bid x Quality x context x assets | Whether and where your ad shows |
| Search Impression Share (SIS) | Impressions / total eligible impressions | How much of available demand you are capturing |
| Lost IS (Budget) | Eligible impressions lost to limited budget | Whether budget is capping growth |
| Lost IS (Rank) | Eligible impressions lost to low Ad Rank | Whether bids or Quality Score are capping growth |
| Top / Abs Top IS | Share of impressions in top / very-top positions | Premium-placement competitiveness |
| Click Share | Clicks / total estimated achievable clicks | Headroom for more clicks |

## Bidding and value metrics

| Metric | Definition | What it tells you |
|---|---|---|
| tCPA (Target CPA) | The CPA goal set for Smart Bidding | The cost ceiling you are bidding to |
| tROAS (Target ROAS) | The ROAS goal set for Smart Bidding | The revenue floor you are bidding to |
| Break-even ROAS | 100 / margin % | The ROAS at which the campaign covers its own cost |
| New customer acquisition | Conversions flagged as first-time buyers | Growth vs repeat revenue mix |

## Funnel and quality metrics

| Metric | Definition | What it tells you |
|---|---|---|
| Engagement rate | Engaged sessions / sessions | Post-click interest (GA4) |
| Bounce / exit | Single-interaction sessions | Landing page or message-match weakness |
| MQL to SQL | Sales-qualified / marketing-qualified leads | Lead quality and sales alignment |
| Lead-to-close rate | Customers / Leads | Whether the leads convert downstream |

## Reading metrics together

- A high CTR but low CvR points to a post-click problem (landing page, offer).
- A low CTR points to an ad/keyword relevance problem (and drags Quality Score).
- Strong ROAS plus high Lost IS (Budget) is the clearest signal to scale spend.
- High Lost IS (Rank) means raise bids or fix Quality Score, not budget.
- Always pair a cost metric (CPA/CPC) with a value metric (ROAS/conversions);
  cheap clicks that never convert are not efficiency.

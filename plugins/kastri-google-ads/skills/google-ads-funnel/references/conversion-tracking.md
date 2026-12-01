# Google Ads Conversion Tracking Setup

Bad tracking is worse than no tracking. Smart Bidding optimizes toward whatever
you tell it is a conversion, so a misconfigured action quietly steers budget
toward the wrong outcomes. Get this right before trusting any report or scaling
any campaign. Audit a setup with `scripts/conversion_tracking_checker.py`.

## Conversion actions: primary vs secondary

- **Primary** actions are what Smart Bidding optimizes toward. Mark only true
  business outcomes as primary: a purchase, a qualified lead, a booked demo.
- **Secondary** (observation-only) actions are reported but never bid on. Use
  this for micro-conversions (pricing-page views, newsletter signups) so you
  can see them without polluting bidding.
- **The cardinal sin:** a page view set as a primary conversion. It inflates
  conversion counts and teaches bidding to buy traffic instead of customers.
  Demote any pageview/"Other" category action to secondary, or delete it.

## Counting and conversion windows

- **Count = "One"** for lead-gen actions (one lead per click, even if the form
  is submitted twice). **Count = "Every"** only for purchases, where each
  transaction is a distinct sale.
- **Conversion window:** 30 days for lead gen, up to 90 days for
  high-consideration purchases. Short windows drop delayed conversions and
  starve the bidding model. Set the window to the real sales cycle.

## Enhanced Conversions

Enhanced Conversions recovers conversions lost to browser restrictions and ITP
by matching hashed first-party data (email, phone) back to Google accounts.
Expect to recover roughly 5-15% of attributable conversions.

- **Enhanced Conversions for Web:** captures hashed email/phone from the
  conversion page (via the Google tag or GTM).
- **Enhanced Conversions for Leads:** ties offline CRM outcomes back to the
  click using hashed lead data — essential for lead-gen accounts with a sales
  step after the form.

Treat Enhanced Conversions as on-by-default. It is one of the highest-leverage,
lowest-effort fixes in the account.

## Source of truth: GA4 import vs Google Ads tag

- Prefer **importing GA4 key events** as conversions for a single, unified
  attribution model across channels.
- Or use the **Google Ads conversion tag** directly.
- Never run both for the same event — that double-counts conversions and
  corrupts bidding and reporting.

Note: in March 2024 GA4 renamed "Conversions" to "Key events"; "conversions"
now refers specifically to Google Ads conversion actions.

## Auto-tagging and gclid

Auto-tagging appends the `gclid` parameter to ad clicks. It is the backbone of
accurate import, Enhanced Conversions, and offline conversion import. If
auto-tagging is off, gclid is missing and the whole tracking stack degrades.
Keep auto-tagging ON.

## Attribution model: data-driven vs last-click

- **Last-click** gives all credit to the final click. It chronically
  undervalues upper-funnel keywords and misallocates budget.
- **Data-driven attribution (DDA)** distributes credit using the account's own
  conversion patterns and is now the default where data volume allows. Prefer
  DDA; Google enables it automatically once an action has enough conversions.

## Consent Mode v2 (EEA/UK)

If you target EEA or UK markets, **Consent Mode v2 (advanced)** is required for
Google to keep accepting ad signals. Without it, visitors who decline cookies
produce zero data.

| Consent Mode | Effect on declined visitors |
|---|---|
| None | Zero data |
| Basic | Zero data |
| Advanced | Modeled data (estimated from consented users) |

Implement Advanced Consent Mode v2 via your CMP (Cookiebot, OneTrust,
Usercentrics) and GTM. Expected consent rates: 60-75% EU, 85-95% US.

## Conversion value and bidding

For purchase actions, pass a dynamic transaction value and currency so you can
run target ROAS and value-based bidding. Without a value, you can only optimize
for conversion count, not revenue.

## What the checker flags

`conversion_tracking_checker.py` ingests a tracking-config JSON and returns
severity-ranked gaps with fixes, specifically flagging: pageview-as-primary,
Enhanced Conversions off, missing or duplicated conversion source, auto-tagging
off, missing Consent Mode v2 in EEA/UK, last-click attribution, short windows,
"every" count on lead actions, and missing value on purchase actions.

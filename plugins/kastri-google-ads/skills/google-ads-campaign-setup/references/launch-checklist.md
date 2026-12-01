# Google Ads Pre-Launch Checklist

This is a gate, not a suggestion. Do not turn on spend until every item in the
"Foundation" and "Tracking" sections passes. The most expensive mistake in paid
search is spending two weeks of budget with broken conversion tracking and
having no data to show for it.

---

## 1. Account foundation

- [ ] Google Ads account created and verified.
- [ ] Billing information added.
- [ ] Time zone and currency set correctly (cannot be changed later without a new account).
- [ ] Account access granted to the team / agency at the right permission level.

## 2. Conversion tracking (the gate)

- [ ] Google tag installed on all pages.
- [ ] Conversion actions created (purchase, lead, signup, call) with the right
      counting setting (one vs. every).
- [ ] Conversion values assigned where applicable (required for ROAS bidding).
- [ ] Enhanced conversions enabled for better match quality.
- [ ] A real test conversion fired and confirmed in the account.
- [ ] Primary vs. secondary conversion actions set correctly (only count what you
      want Smart Bidding to optimize toward).

A campaign without working conversion tracking is guesswork. Confirm a live test
conversion before any spend.

## 3. Analytics and attribution

- [ ] Google Analytics 4 property linked.
- [ ] Auto-tagging enabled (so GCLID flows to GA4).
- [ ] GA4 conversions / audiences available in Google Ads.
- [ ] Cross-domain tracking configured if the funnel spans domains.
- [ ] Plan to reconcile platform CPA against GA4 and blended CAC monthly.

## 4. Audiences

- [ ] Remarketing tag verified and collecting.
- [ ] Website visitor audiences created:
  - All visitors (e.g. 180 days)
  - Key-page visitors (pricing, demo, features)
  - Converters (to exclude from prospecting and use for RLSA)
- [ ] Customer match lists uploaded where available.

## 5. Campaign readiness

- [ ] Negative keyword lists created and applied (universal negatives at minimum;
      see `negative-keyword-lists.md`).
- [ ] Brand terms added as negatives on non-brand campaigns to keep traffic separated.
- [ ] Location targeting set, with "presence" (not "presence or interest") chosen
      deliberately to avoid out-of-area traffic.
- [ ] Language targeting set.
- [ ] Ad schedule configured if relevant (e.g. business hours for B2B).
- [ ] Device bid adjustments considered.
- [ ] Budgets set at the campaign level and reconciled to the media plan.

## 6. Ad assets and extensions

- [ ] At least 2 RSAs per ad group, each passing the ad-copy validator (use
      `google-ads-ad-copy`).
- [ ] Ad Strength "Good" or "Excellent" on every RSA.
- [ ] Sitelinks (4-6 relevant pages).
- [ ] Callouts (key benefits, offers).
- [ ] Structured snippets (features, types, services).
- [ ] Call extension if phone leads are valuable.
- [ ] Lead form extension if used.
- [ ] Image extensions where available.
- [ ] Price / promotion extensions if applicable.

## 7. Brand protection

- [ ] Brand campaign live to protect branded terms.
- [ ] Competitor campaign considered (and trademark rules understood).

## 8. Final pre-flight

- [ ] Conversion tracking tested with a real conversion (repeat of the gate).
- [ ] Landing pages load fast (under 3 seconds) and are mobile-friendly.
- [ ] Landing page promise matches the ad promise (no message mismatch).
- [ ] UTM parameters present and working on all final URLs.
- [ ] Daily vs. total budgets set correctly; start/end dates correct.
- [ ] Targeting matches the intended audience.
- [ ] Reporting dashboard ready and stakeholders notified of launch.

---

## Bulk upload via Google Ads Editor

Once the structure is approved, build the import file with
`scripts/editor_csv_generator.py`, then in Google Ads Editor: Account > Import >
From file, review the proposed changes, fix any flagged errors, then Post. See
`editor-csv-format.md` for the exact column conventions.

Always review the import diff in Editor before posting. Editor shows exactly what
will be created; an extra negative or a wrong match type is far cheaper to catch
here than after spend starts.

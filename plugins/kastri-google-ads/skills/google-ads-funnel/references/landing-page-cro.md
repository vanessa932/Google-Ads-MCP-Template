# Landing Page CRO for Google Ads

The landing page is where paid clicks become conversions, and it is one of the
three components of Quality Score. A weak page costs you twice: you lose the
conversion AND you pay a higher CPC for every future click. Optimize the page
and bidding gets easier across the whole account.

The `scripts/landing_page_audit.py` weighted score is a proxy for Google's
Landing Page Experience rating. Run it first; its score anchors the audit and
its flags seed the Quick Wins list.

## The audit dimensions (in order of impact)

1. **Value proposition clarity (highest impact).** Can a visitor understand
   what this is and why they should care within 5 seconds? Lead with the
   benefit, not the feature, in the customer's language.

2. **Headline.** It must communicate the core value and match the ad that was
   clicked (see `message-match.md`). Strong patterns: outcome-focused ("Get
   [outcome] without [pain]"), specific numbers, or social proof.

3. **CTA placement, copy, hierarchy.** One clear primary action, visible
   without scrolling. Button copy communicates value: "Get My Free Quote",
   "Start Free Trial" — never "Submit" or "Learn More". Repeat the CTA at
   natural decision points.

4. **Visual hierarchy and scannability.** The scanner should get the main
   message. Most important elements are visually prominent; enough white space;
   images support rather than distract.

5. **Trust signals and social proof.** Customer logos, attributed testimonials
   with real numbers, review scores and counts, security badges. Place them
   near CTAs and after benefit claims.

6. **Objection handling.** Address price/value, "will this work for me?",
   implementation difficulty, and "what if it doesn't work?" via FAQ,
   guarantees, comparisons, and process transparency.

7. **Friction points.** Too many form fields, unclear next steps, confusing
   navigation, required-but-unnecessary information, mobile issues, slow load.

## Landing page rules specific to paid traffic

- **Single CTA.** Remove or suppress site navigation. A landing page should
  make one complete argument and offer one action, not let the visitor wander.
- **Message match.** The page must continue the scent of the ad and the
  keyword. This is the single biggest lever on both conversion rate and
  Landing Page Experience.
- **Form friction.** Reduce to the minimum fields. Collect the rest after the
  lead. Add inline validation; show progress on multi-step forms.
- **Mobile-first.** Most paid clicks are mobile. A missing viewport meta tag or
  a slow mobile LCP tanks both conversions and Quality Score.

## Page speed and Core Web Vitals

Google's Landing Page Experience explicitly considers load speed. Field data
from the Chrome User Experience Report (CrUX, 28-day p75) is what counts.

| Metric | Good | Needs Improvement | Poor |
|---|---|---|---|
| LCP (loading) | <= 2.5s | 2.5s - 4.0s | > 4.0s |
| CLS (visual stability) | <= 0.1 | 0.1 - 0.25 | > 0.25 |
| INP (responsiveness) | <= 200ms | 200ms - 500ms | > 500ms |

Common fixes:
- **LCP:** optimize the largest image (WebP/AVIF, preload), cut TTFB below
  800ms, remove render-blocking CSS/JS, use a CDN.
- **CLS:** set explicit width/height on images and embeds, reserve space for
  ads, use `font-display: swap`.
- **INP:** break up long tasks (>50ms), defer non-critical JS, minimize
  third-party scripts.

## Output structure

Open with the audit score, then organize recommendations as
**Quick Wins -> High-Impact Changes -> Test Ideas**, never a flat list. Each
recommendation names the dimension it addresses and the expected effect on
conversion rate or Quality Score. For headlines and CTAs, provide 2-3 copy
alternatives with rationale. Distinguish what to simply fix from what to A/B
test — never recommend testing as a substitute for an obvious fix.

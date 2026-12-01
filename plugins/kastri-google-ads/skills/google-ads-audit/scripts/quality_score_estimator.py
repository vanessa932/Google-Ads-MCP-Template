#!/usr/bin/env python3
"""
quality_score_estimator.py - Estimate Google Ads Quality Score and find the
highest-leverage fix.

Quality Score (1-10) is a diagnostic built from three components, each rated
Below average / Average / Above average:
  - Expected CTR        (will this keyword's ad get clicked?)
  - Ad Relevance        (does the ad match the search intent?)
  - Landing Page Exp.   (is the page useful and fast for this query?)

A higher Quality Score raises Ad Rank and lowers the price you pay per click, so
lifting the weakest component is one of the cheapest ways to cut CPC. This tool
estimates the score from the three component ratings and names the single
highest-leverage improvement for the weakest component.

Usage:
  python3 quality_score_estimator.py --ctr below --relevance average --lp above
  python3 quality_score_estimator.py --demo
  python3 quality_score_estimator.py --demo --json
"""

import argparse
import json

# Normalize rating inputs.
RATINGS = {
    "below": "below_average",
    "below_average": "below_average",
    "low": "below_average",
    "average": "average",
    "avg": "average",
    "above": "above_average",
    "above_average": "above_average",
    "high": "above_average",
}

# Each component contributes points; weights reflect Google's published guidance
# that Expected CTR and Landing Page Experience carry the most weight.
COMPONENT_POINTS = {
    "below_average": 0.0,
    "average": 0.5,
    "above_average": 1.0,
}

# Relative weight of each component (sums to 1.0). Expected CTR and Landing Page
# Experience are weighted slightly above Ad Relevance.
WEIGHTS = {
    "expected_ctr": 0.40,
    "ad_relevance": 0.20,
    "landing_page": 0.40,
}

LABEL = {
    "expected_ctr": "Expected CTR",
    "ad_relevance": "Ad Relevance",
    "landing_page": "Landing Page Experience",
}

# Highest-leverage fix per component when it is the weakest link.
FIXES = {
    "expected_ctr": [
        "Tighten keyword-to-ad-group mapping so each ad group has one tight theme.",
        "Write RSA headlines that include the keyword and a clear benefit; pin one.",
        "Add negative keywords to stop low-intent impressions dragging CTR down.",
        "Test stronger CTAs and use assets (sitelinks, callouts) to lift CTR.",
    ],
    "ad_relevance": [
        "Mirror the exact search term in a headline and the path fields.",
        "Split broad ad groups so the ad copy can speak to a single intent.",
        "Use keyword insertion or dynamic headlines where appropriate.",
        "Remove keywords that no ad in the group actually addresses.",
    ],
    "landing_page": [
        "Match the landing page H1 and offer to the ad (message match).",
        "Speed up the page: fix LCP under 2.5s and remove render-blocking scripts.",
        "Make one benefit-led CTA prominent and cut form friction.",
        "Add original, useful content and trust signals relevant to the query.",
    ],
}


def normalize(value, name):
    key = (value or "").lower().strip()
    if key not in RATINGS:
        raise ValueError(
            f"Invalid {name} rating '{value}'. Use one of: below, average, above.")
    return RATINGS[key]


def estimate(ctr, relevance, lp):
    components = {
        "expected_ctr": ctr,
        "ad_relevance": relevance,
        "landing_page": lp,
    }
    # Weighted 0-1 quality, mapped to a 1-10 Quality Score.
    weighted = sum(COMPONENT_POINTS[components[c]] * WEIGHTS[c] for c in components)
    qs = round(1 + weighted * 9)
    qs = max(1, min(10, qs))

    # Find weakest component (lowest points; tie-break by highest weight so the
    # fix with the most CPC leverage is surfaced first).
    weakest = min(
        components,
        key=lambda c: (COMPONENT_POINTS[components[c]], -WEIGHTS[c]),
    )

    return {
        "quality_score": qs,
        "rating": "Good" if qs >= 7 else ("Average" if qs >= 5 else "Poor"),
        "components": {LABEL[c]: components[c].replace("_", " ") for c in components},
        "weakest_component": LABEL[weakest],
        "weakest_rating": components[weakest].replace("_", " "),
        "highest_leverage_fixes": FIXES[weakest],
        "note": ("QS below 5 raises CPC and can suppress impressions; fix the "
                 "weakest component first." if qs < 5 else
                 ("QS 7+ earns an Ad Rank and CPC advantage; keep the weakest "
                  "component from slipping." if qs >= 7 else
                  "Mid QS leaves money on the table; lifting the weakest "
                  "component to Above average is the cheapest CPC win.")),
    }


def print_report(r):
    print("=" * 60)
    print("  GOOGLE ADS QUALITY SCORE ESTIMATE")
    print("=" * 60)
    print(f"  Estimated Quality Score: {r['quality_score']}/10  ({r['rating']})")
    print()
    print("  Components:")
    for name, rating in r["components"].items():
        print(f"    {name:<26} {rating}")
    print()
    print(f"  Weakest link: {r['weakest_component']} ({r['weakest_rating']})")
    print("  Highest-leverage fixes:")
    for f in r["highest_leverage_fixes"]:
        print(f"    - {f}")
    print()
    print(f"  {r['note']}")
    print("=" * 60)


def main():
    p = argparse.ArgumentParser(
        description="Estimate Google Ads Quality Score from its three components.")
    p.add_argument("--ctr", help="Expected CTR rating: below | average | above")
    p.add_argument("--relevance", help="Ad Relevance rating: below | average | above")
    p.add_argument("--lp", help="Landing Page Experience rating: below | average | above")
    p.add_argument("--demo", action="store_true", help="Run with a sample input")
    p.add_argument("--json", action="store_true", help="Output as JSON")
    args = p.parse_args()

    if args.demo or not (args.ctr or args.relevance or args.lp):
        ctr, relevance, lp = "above", "average", "below"
        if not args.json:
            print("DEMO MODE - Expected CTR=above, Ad Relevance=average, "
                  "Landing Page=below\n")
    else:
        ctr = args.ctr or "average"
        relevance = args.relevance or "average"
        lp = args.lp or "average"

    result = estimate(
        normalize(ctr, "ctr"),
        normalize(relevance, "relevance"),
        normalize(lp, "lp"),
    )

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print_report(result)


if __name__ == "__main__":
    main()

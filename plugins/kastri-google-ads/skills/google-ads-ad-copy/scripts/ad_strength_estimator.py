#!/usr/bin/env python3
"""
Google Ads Ad Strength Estimator
--------------------------------
Estimates the Ad Strength rating (Poor / Average / Good / Excellent) Google would
assign a Responsive Search Ad, from a proxy of the signals Google rewards:
headline quantity, headline uniqueness, keyword inclusion, length-distribution
variety, use of proven copy formulas, and pinning penalties. Outputs the rating
plus specific recommendations to raise it.

This is an estimate, not Google's exact (undisclosed) score. It exists to catch
the common reasons an RSA lands at Poor or Average before you launch, and to make
the fix actionable.

Usage:
    python3 ad_strength_estimator.py --demo
    python3 ad_strength_estimator.py --file rsa.json --keyword "project management software"
    python3 ad_strength_estimator.py --demo --json

JSON input:
    {"headlines": ["...", ...],
     "descriptions": ["...", ...],
     "keyword": "project management software",   # optional; or pass --keyword
     "pinned_headlines": 0,                        # count of pinned headlines
     "pinned_descriptions": 0}
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Dict, List, Tuple


# Proven copy-formula signals: numbers, CTAs, benefit verbs, social proof, etc.
CTA_TERMS = ["start", "try", "get", "see", "book", "build", "save", "join",
             "shop", "learn", "discover", "claim", "request", "compare"]
SOCIAL_PROOF = re.compile(r"\b\d[\d,]*\+?\s*(teams?|companies|customers|users|reviews)\b", re.I)
NUMBER = re.compile(r"\d")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()


def headline_uniqueness(headlines: List[str]) -> Tuple[float, int]:
    """Fraction of headlines that are distinct (normalized). Returns (frac, dupes)."""
    if not headlines:
        return 0.0, 0
    seen = {}
    for h in headlines:
        seen[_norm(h)] = seen.get(_norm(h), 0) + 1
    distinct = len(seen)
    dupes = len(headlines) - distinct
    return distinct / len(headlines), dupes


def keyword_inclusion(headlines: List[str], keyword: str) -> int:
    """How many headlines contain a meaningful keyword token."""
    if not keyword:
        return 0
    tokens = [t for t in _norm(keyword).split() if len(t) > 2]
    if not tokens:
        return 0
    count = 0
    for h in headlines:
        hn = _norm(h)
        if any(t in hn for t in tokens):
            count += 1
    return count


def length_variety(headlines: List[str]) -> int:
    """Distinct length buckets used (short/medium/long). More variety = better."""
    buckets = set()
    for h in headlines:
        n = len(h.strip())
        if n <= 15:
            buckets.add("short")
        elif n <= 24:
            buckets.add("medium")
        else:
            buckets.add("long")
    return len(buckets)


def formula_signals(headlines: List[str], descriptions: List[str]) -> Dict[str, bool]:
    text_all = headlines + descriptions
    has_number = any(NUMBER.search(t) for t in headlines)
    has_cta = any(any(c in _norm(t).split() for c in CTA_TERMS) for t in text_all)
    has_social_proof = any(SOCIAL_PROOF.search(t) for t in text_all)
    return {"number": has_number, "cta": has_cta, "social_proof": has_social_proof}


def estimate(ad: Dict, keyword: str) -> Dict:
    headlines = [h for h in ad.get("headlines", []) if h.strip()]
    descriptions = [d for d in ad.get("descriptions", []) if d.strip()]
    keyword = keyword or ad.get("keyword", "")
    pinned_h = int(ad.get("pinned_headlines", 0))
    pinned_d = int(ad.get("pinned_descriptions", 0))

    recs: List[str] = []
    points = 0  # out of 100

    # 1) Headline quantity (Google rewards using all 15). 0-25.
    hcount = len(headlines)
    points += min(25, round(hcount / 15 * 25))
    if hcount < 8:
        recs.append(f"Add more headlines: {hcount}/15. Aim for at least 11; ideally all 15.")
    elif hcount < 15:
        recs.append(f"Use all 15 headline slots ({hcount}/15) to maximize Ad Strength.")

    # 2) Headline uniqueness. 0-20.
    uniq_frac, dupes = headline_uniqueness(headlines)
    points += round(uniq_frac * 20)
    if dupes > 0:
        recs.append(f"Remove {dupes} duplicate/near-identical headline(s); make each distinct.")

    # 3) Keyword inclusion (Google wants the keyword in 2-3+ headlines). 0-20.
    kw_hits = keyword_inclusion(headlines, keyword)
    if keyword:
        points += min(20, kw_hits * 7)
        if kw_hits < 2:
            recs.append(f"Include the keyword '{keyword}' in at least 2-3 headlines (currently {kw_hits}).")
    else:
        points += 12  # neutral credit if no keyword supplied
        recs.append("Provide the target keyword (--keyword) to check keyword inclusion.")

    # 4) Length-distribution variety. 0-15.
    variety = length_variety(headlines)
    points += round(variety / 3 * 15)
    if variety < 2:
        recs.append("Vary headline lengths (mix short, medium, and near-30-char headlines).")

    # 5) Description count + formula signals. 0-20.
    dcount = len(descriptions)
    points += min(8, dcount * 4)
    if dcount < 4:
        recs.append(f"Add descriptions: {dcount}/4. Use all 4 for more combinations.")
    sig = formula_signals(headlines, descriptions)
    if sig["number"]:
        points += 4
    else:
        recs.append("Add a specific number or stat in a headline (e.g. 'Save 8 Hours a Week').")
    if sig["cta"]:
        points += 4
    else:
        recs.append("Add a clear call to action (Start, Try, Get, Book).")
    if sig["social_proof"]:
        points += 4
    else:
        recs.append("Add social proof (e.g. '5,000+ teams') if you have it.")

    # 6) Pinning penalty. Pinning limits the combinations Google can test.
    pin_penalty = 0
    if pinned_h > 3 or pinned_d > 2:
        pin_penalty = 15
        recs.append("Too much pinning. Pin only when required (brand/compliance); over-pinning caps Ad Strength.")
    elif pinned_h or pinned_d:
        pin_penalty = 6
        recs.append("Some pinning detected. Each pin reduces optimization; unpin unless required.")
    points = max(0, points - pin_penalty)

    points = min(100, points)
    if points >= 85:
        rating = "Excellent"
    elif points >= 65:
        rating = "Good"
    elif points >= 45:
        rating = "Average"
    else:
        rating = "Poor"

    return {
        "rating": rating,
        "score": points,
        "signals": {
            "headlines": hcount,
            "unique_fraction": round(uniq_frac, 2),
            "keyword_in_headlines": kw_hits,
            "length_variety_buckets": variety,
            "descriptions": dcount,
            "has_number": sig["number"],
            "has_cta": sig["cta"],
            "has_social_proof": sig["social_proof"],
            "pinned_headlines": pinned_h,
            "pinned_descriptions": pinned_d,
        },
        "recommendations": recs,
    }


def print_report(result: Dict) -> None:
    print("=" * 60)
    print(f"  Estimated Ad Strength: {result['rating']}  (proxy score {result['score']}/100)")
    print("=" * 60)
    s = result["signals"]
    print(f"  Headlines: {s['headlines']}/15   Unique: {s['unique_fraction']:.0%}   "
          f"Keyword in {s['keyword_in_headlines']} headline(s)")
    print(f"  Length variety: {s['length_variety_buckets']}/3   Descriptions: {s['descriptions']}/4")
    print(f"  Number: {s['has_number']}   CTA: {s['has_cta']}   Social proof: {s['has_social_proof']}")
    if s["pinned_headlines"] or s["pinned_descriptions"]:
        print(f"  Pinned: {s['pinned_headlines']} headlines, {s['pinned_descriptions']} descriptions")
    if result["recommendations"]:
        print("\n  To improve:")
        for r in result["recommendations"]:
            print(f"    - {r}")
    else:
        print("\n  No improvements needed. Strong asset set.")
    print()


SAMPLE = {
    "headlines": [
        "Project Management Software", "Save 8 Hours a Week", "Plan, Track, Ship Faster",
        "Free 14-Day Trial", "Used by 5,000+ Teams", "Run Work in One Place",
        "No Code Setup in 15 Min", "Start Free Today",
    ],
    "descriptions": [
        "The project management tool teams actually use. Start your free trial today.",
        "Connect your tools and run every project from one workspace. No credit card.",
    ],
    "keyword": "project management software",
    "pinned_headlines": 0,
    "pinned_descriptions": 0,
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Estimate Google Ads RSA Ad Strength and recommend improvements."
    )
    parser.add_argument("--file", help="JSON file with an RSA asset set.")
    parser.add_argument("--keyword", default="", help="Target keyword (overrides JSON 'keyword').")
    parser.add_argument("--demo", action="store_true", help="Run with an embedded sample RSA.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    args = parser.parse_args()

    if args.file:
        with open(args.file) as f:
            ad = json.load(f)
    elif args.demo or sys.stdin.isatty():
        ad = SAMPLE
    else:
        raw = sys.stdin.read().strip()
        ad = json.loads(raw) if raw else SAMPLE

    result = estimate(ad, args.keyword)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print_report(result)


if __name__ == "__main__":
    main()

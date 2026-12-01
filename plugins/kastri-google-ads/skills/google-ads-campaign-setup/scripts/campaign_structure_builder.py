#!/usr/bin/env python3
"""
Google Ads Campaign Structure Builder
-------------------------------------
From a few inputs (vertical, geo, monthly budget, goal, and a list of themes),
produces a recommended Google Ads account tree: campaigns -> ad groups ->
keywords (with match-type strategy) and a starter negative-keyword list, using
consistent naming conventions. Emits structured JSON (consumable by
editor_csv_generator.py) and a readable outline.

Naming convention (matches the paid-ads standard GOOG_Search_Brand style):
    GOOG_<Type>_<Theme>_<Geo>
    e.g. GOOG_Search_Brand_US, GOOG_Search_NonBrand_US

Match-type strategy (current Google Ads best practice):
    - Brand: Exact match, protect the brand term.
    - Each non-brand theme gets its own ad group with a tight keyword set in
      Phrase and Exact (broad match only added later, once Smart Bidding has
      conversion data to steer it).

Usage:
    python3 campaign_structure_builder.py --demo
    python3 campaign_structure_builder.py --brand "Acme" --vertical "project management software" \\
        --geo US --budget 15000 --goal leads --themes "project management,team collaboration,task tracking"
    python3 campaign_structure_builder.py --demo --json

Outputs:
    - Readable account outline (default).
    - Structure JSON (--json) for editor_csv_generator.py.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Dict, List


# Universal negatives every account should start with. See
# references/negative-keyword-lists.md for the rationale.
UNIVERSAL_NEGATIVES: List[str] = [
    "free", "cheap", "jobs", "job", "career", "careers", "salary",
    "reviews", "review", "complaints", "scam", "vs", "alternative",
    "tutorial", "course", "training", "certification", "how to",
    "download", "torrent", "crack", "template", "example", "examples",
    "wiki", "wikipedia", "meaning", "definition", "login", "sign in",
]


def slug(text: str) -> str:
    """Title-case CamelCase token for naming, e.g. 'team collaboration' -> 'TeamCollaboration'."""
    return "".join(w.capitalize() for w in text.replace("-", " ").split())


def theme_keywords(theme: str) -> List[Dict[str, str]]:
    """
    Generate a tight starter keyword set for a non-brand theme.
    Phrase + Exact only at launch; broad is held until Smart Bidding has data.
    """
    t = theme.strip().lower()
    seeds = [
        t,
        f"{t} software",
        f"{t} tool",
        f"best {t}",
        f"{t} platform",
    ]
    keywords: List[Dict[str, str]] = []
    seen = set()
    for s in seeds:
        s = s.strip()
        if not s or s in seen:
            continue
        seen.add(s)
        keywords.append({"text": s, "match_type": "Phrase"})
        keywords.append({"text": s, "match_type": "Exact"})
    return keywords


def build_structure(
    brand: str,
    vertical: str,
    geo: str,
    budget: float,
    goal: str,
    themes: List[str],
) -> Dict:
    geo_tag = geo.upper().replace(" ", "")
    bid_strategy = "Maximize Conversions" if goal == "leads" else "Maximize Conversion Value (tROAS)"
    # Reserve a slice of budget for brand defense; the rest funds non-brand.
    brand_budget = round(budget * 0.12, 2)
    nonbrand_budget = round(budget - brand_budget, 2)
    per_theme = round(nonbrand_budget / max(1, len(themes)), 2)

    campaigns: List[Dict] = []

    # 1) Brand campaign - Exact match, protect the brand term.
    campaigns.append({
        "name": f"GOOG_Search_Brand_{geo_tag}",
        "type": "Search",
        "daily_budget": round(brand_budget / 30, 2),
        "monthly_budget": brand_budget,
        "bid_strategy": "Maximize Conversions (Target Impression Share optional)",
        "geo": geo,
        "ad_groups": [
            {
                "name": f"{slug(brand)}_Core",
                "keywords": [
                    {"text": brand.lower(), "match_type": "Exact"},
                    {"text": f"{brand.lower()} {vertical.split()[0].lower()}", "match_type": "Phrase"},
                ],
                "negatives": [],
                "rsa_brief": f"Lead with the brand name. Reinforce the core value of {vertical}. CTA to the homepage or pricing.",
            }
        ],
    })

    # 2) Non-brand Search campaign - one ad group per theme (tight, single-theme groups).
    nonbrand_ad_groups: List[Dict] = []
    for theme in themes:
        theme = theme.strip()
        if not theme:
            continue
        nonbrand_ad_groups.append({
            "name": slug(theme),
            "keywords": theme_keywords(theme),
            "negatives": [],
            "rsa_brief": f"Headlines target the '{theme}' query intent for {vertical}. Include the keyword in 3+ headlines, lead with a specific benefit, include social proof and a clear CTA.",
        })

    campaigns.append({
        "name": f"GOOG_Search_NonBrand_{geo_tag}",
        "type": "Search",
        "daily_budget": round(nonbrand_budget / 30, 2),
        "monthly_budget": nonbrand_budget,
        "bid_strategy": bid_strategy,
        "geo": geo,
        "ad_groups": nonbrand_ad_groups,
    })

    return {
        "account": {
            "brand": brand,
            "vertical": vertical,
            "geo": geo,
            "goal": goal,
            "monthly_budget": budget,
            "bid_strategy": bid_strategy,
            "naming_convention": "GOOG_<Type>_<Theme>_<Geo>",
        },
        "campaign_negative_list": {
            "name": "Universal Negatives",
            "keywords": UNIVERSAL_NEGATIVES,
        },
        "campaigns": campaigns,
        "notes": [
            f"Brand reserved ~12% of budget ({brand_budget:.0f}); non-brand gets the rest.",
            f"Each non-brand theme is its own ad group (~{per_theme:.0f}/mo each) for tight relevance.",
            "Launch with Phrase + Exact only. Add Broad once Smart Bidding has 30+ conversions.",
            "Apply the Universal Negatives list at the campaign level on the non-brand campaign.",
            "Add brand terms as negatives on the non-brand campaign to keep traffic separated.",
        ],
    }


def print_outline(structure: Dict) -> None:
    acct = structure["account"]
    print("=" * 70)
    print(f"  Account: {acct['brand']}  |  {acct['vertical']}  |  {acct['geo']}")
    print(f"  Goal: {acct['goal']}  |  Budget: ${acct['monthly_budget']:.0f}/mo  |  Bid: {acct['bid_strategy']}")
    print(f"  Naming: {acct['naming_convention']}")
    print("=" * 70)
    for camp in structure["campaigns"]:
        print(f"\n  Campaign: {camp['name']}  [{camp['type']}]")
        print(f"    Budget: ${camp['monthly_budget']:.0f}/mo (${camp['daily_budget']:.0f}/day)  |  Bid: {camp['bid_strategy']}")
        for ag in camp["ad_groups"]:
            print(f"    Ad group: {ag['name']}")
            for kw in ag["keywords"]:
                print(f"      - {kw['text']}  [{kw['match_type']}]")
    neg = structure["campaign_negative_list"]
    print(f"\n  Negative list: {neg['name']} ({len(neg['keywords'])} terms)")
    print(f"    {', '.join(neg['keywords'][:12])}, ...")
    print("\n  Notes:")
    for n in structure["notes"]:
        print(f"    - {n}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a recommended Google Ads campaign/ad-group/keyword structure."
    )
    parser.add_argument("--brand", default="Acme")
    parser.add_argument("--vertical", default="project management software")
    parser.add_argument("--geo", default="US")
    parser.add_argument("--budget", type=float, default=15000.0, help="Monthly budget (USD).")
    parser.add_argument("--goal", choices=["leads", "sales"], default="leads")
    parser.add_argument("--themes", default="project management,team collaboration,task tracking",
                        help="Comma-separated non-brand themes.")
    parser.add_argument("--demo", action="store_true", help="Run with built-in sample inputs.")
    parser.add_argument("--json", action="store_true", help="Emit structure JSON.")
    args = parser.parse_args()

    if args.demo:
        args.brand = "Acme"
        args.vertical = "project management software"
        args.geo = "US"
        args.budget = 15000.0
        args.goal = "leads"
        args.themes = "project management,team collaboration,task tracking"

    themes = [t for t in args.themes.split(",") if t.strip()]
    structure = build_structure(args.brand, args.vertical, args.geo, args.budget, args.goal, themes)

    if args.json:
        print(json.dumps(structure, indent=2))
    else:
        print_outline(structure)


if __name__ == "__main__":
    main()

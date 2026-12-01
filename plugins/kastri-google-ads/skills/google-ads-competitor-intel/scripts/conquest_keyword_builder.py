#!/usr/bin/env python3
"""
conquest_keyword_builder.py -- Build Google Ads conquesting keyword sets.

Given competitor names and your brand, generate the standard conquesting keyword
clusters, each with suggested match types and an RSA angle, plus a trademark and
policy caution on using competitor names in ad text.

Clusters generated per competitor:
  - alternative        "<competitor> alternative", "alternative to <competitor>"
  - vs                 "<competitor> vs <brand>", "<brand> vs <competitor>"
  - tools-like         "tools like <competitor>", "apps like <competitor>"
  - switch             "switch from <competitor>", "migrate from <competitor>"
  - pricing            "<competitor> pricing", "<competitor> cost"

100% stdlib. Usage:
    python3 conquest_keyword_builder.py --demo
    python3 conquest_keyword_builder.py --demo --json
    python3 conquest_keyword_builder.py --brand FlowDesk --competitors "Asana, Monday"

Policy note: Google allows BIDDING on competitor trademarks as keywords in most
regions, but using a competitor's trademark in your AD TEXT can trigger
disapproval or a complaint. The script flags this per cluster.
"""

import argparse
import json
import sys


# ---------------------------------------------------------------------------
# Cluster templates: each defines the keyword patterns, default match types,
# an RSA angle, and whether the competitor name typically appears in ad text.
# ---------------------------------------------------------------------------

CLUSTERS = [
    {
        "id": "alternative",
        "intent": "commercial",
        "patterns": ["{c} alternative", "alternative to {c}", "best {c} alternative"],
        "match_types": ["phrase", "exact"],
        "rsa_angle": "Looking for a {c} alternative? Try {b}. Lead with your top USP and risk-reversal offer.",
        "name_in_ad_text": True,
        "note": "Highest-intent switchers. Send to a dedicated '{c} alternative' landing page.",
    },
    {
        "id": "vs",
        "intent": "commercial",
        "patterns": ["{c} vs {b}", "{b} vs {c}", "{c} comparison"],
        "match_types": ["phrase", "exact"],
        "rsa_angle": "{b} vs {c}: lead with the dimension where you clearly win; be fair on parity.",
        "name_in_ad_text": True,
        "note": "Comparison shoppers. Pair with a head-to-head comparison page.",
    },
    {
        "id": "tools-like",
        "intent": "commercial",
        "patterns": ["tools like {c}", "apps like {c}", "software like {c}", "similar to {c}"],
        "match_types": ["phrase", "broad"],
        "rsa_angle": "Position {b} as the smarter pick among tools like {c}; emphasize one differentiator.",
        "name_in_ad_text": False,
        "note": "Earlier-stage researchers. Broad match needs Smart Bidding plus negatives.",
    },
    {
        "id": "switch",
        "intent": "transactional",
        "patterns": ["switch from {c}", "migrate from {c}", "move from {c} to {b}", "leaving {c}"],
        "match_types": ["phrase", "exact"],
        "rsa_angle": "Make switching from {c} painless: free migration, no downtime, fast setup.",
        "name_in_ad_text": True,
        "note": "Ready to move. Lead with migration support and risk reversal.",
    },
    {
        "id": "pricing",
        "intent": "commercial",
        "patterns": ["{c} pricing", "{c} cost", "{c} price", "how much is {c}"],
        "match_types": ["phrase", "exact"],
        "rsa_angle": "Capture price-sensitive {c} shoppers; lead with transparent pricing or better value.",
        "name_in_ad_text": False,
        "note": "Price-shoppers. Win on transparency or value, not on disparaging price.",
    },
]


def format_kw(text, match_type):
    if match_type == "exact":
        return f"[{text}]"
    if match_type == "phrase":
        return f'"{text}"'
    return text


def build_for_competitor(competitor, brand):
    clusters = []
    for tpl in CLUSTERS:
        keywords = []
        for pat in tpl["patterns"]:
            kw = pat.format(c=competitor, b=brand or "your brand")
            kw_variants = {mt: format_kw(kw, mt) for mt in tpl["match_types"]}
            keywords.append({"keyword": kw, "match_types": kw_variants})
        clusters.append({
            "cluster": tpl["id"],
            "intent": tpl["intent"],
            "keywords": keywords,
            "suggested_match_types": tpl["match_types"],
            "rsa_angle": tpl["rsa_angle"].format(c=competitor, b=brand or "your brand"),
            "competitor_name_in_ad_text": tpl["name_in_ad_text"],
            "trademark_caution": _caution(tpl["name_in_ad_text"], competitor),
            "note": tpl["note"].format(c=competitor, b=brand or "your brand"),
        })
    return {"competitor": competitor, "clusters": clusters}


def _caution(name_in_ad_text, competitor):
    base = (f"Bidding on '{competitor}' as a keyword is generally allowed. ")
    if name_in_ad_text:
        return (base + f"This cluster's angle references {competitor} in ad text. Using a "
                "competitor trademark in headlines/descriptions can trigger disapproval or "
                "a trademark complaint. Prefer it in the keyword and landing page; keep ad "
                "text about your own benefits, or confirm rights before naming them.")
    return (base + "Keep the competitor name OUT of ad text here; reference your own brand "
            "and benefits to stay policy-safe.")


def build(brand, competitors):
    return {
        "brand": brand or "your brand",
        "competitors": competitors,
        "global_policy_note": (
            "Google permits using competitor trademarks as KEYWORDS in most regions. "
            "Using them in AD TEXT is restricted and can be disapproved or complained "
            "against. Match-type and naming guidance below is conservative; verify local "
            "policy and your trademark rights before launch."),
        "results": [build_for_competitor(c.strip(), brand) for c in competitors if c.strip()],
    }


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render_markdown(data):
    L = []
    L.append(f"# Conquesting Keyword Plan -- {data['brand']}")
    L.append("")
    L.append(f"> Policy: {data['global_policy_note']}")
    L.append("")
    for res in data["results"]:
        L.append(f"## Conquesting: {res['competitor']}")
        L.append("")
        for cl in res["clusters"]:
            flag = "name in ad text OK with caution" if cl["competitor_name_in_ad_text"] \
                else "keep name out of ad text"
            L.append(f"### {cl['cluster']} ({cl['intent']}, match: "
                     f"{', '.join(cl['suggested_match_types'])}) -- {flag}")
            L.append("")
            L.append("| Keyword | " + " | ".join(mt for mt in cl["suggested_match_types"]) + " |")
            L.append("|---|" + "|".join(["---"] * len(cl["suggested_match_types"])) + "|")
            for kw in cl["keywords"]:
                cells = " | ".join(kw["match_types"].get(mt, "") for mt in cl["suggested_match_types"])
                L.append(f"| {kw['keyword']} | {cells} |")
            L.append("")
            L.append(f"- RSA angle: {cl['rsa_angle']}")
            L.append(f"- Note: {cl['note']}")
            L.append(f"- Trademark caution: {cl['trademark_caution']}")
            L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--brand", default="", help="Your brand name")
    p.add_argument("--competitors", default="", help='Comma-separated competitor names')
    p.add_argument("--demo", action="store_true", help="Run on built-in sample data")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    return p.parse_args()


def main():
    args = parse_args()
    if args.demo:
        brand, competitors = "FlowDesk", ["Asana", "Monday"]
    else:
        if not args.competitors.strip():
            print("error: provide --competitors or use --demo", file=sys.stderr)
            sys.exit(2)
        brand = args.brand
        competitors = [c for c in args.competitors.split(",") if c.strip()]
    data = build(brand, competitors)
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print(render_markdown(data))


if __name__ == "__main__":
    main()

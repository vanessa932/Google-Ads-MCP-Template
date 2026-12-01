#!/usr/bin/env python3
"""
competitor_gap_matrix.py -- Win/tie/loss matrix vs competitors for Google Ads.

Adapted from a generic feature-comparison builder into a paid-search tool. Given
your offer's capabilities vs each competitor, it computes per-competitor win
rates and produces three lists that drive Google Ads decisions:

  - advantages -> candidate USP headlines for RSAs and conquesting copy
  - gaps       -> claims to avoid making in ad text (you would lose the click)
  - parity     -> tie-breakers to win on price, proof, or offer instead

It also flags which competitors to attack (you win clearly -> conquest them) and
which to avoid (you trail -> do not pay to conquest their brand).

100% stdlib. Usage:
    python3 competitor_gap_matrix.py --demo
    python3 competitor_gap_matrix.py --demo --json
    python3 competitor_gap_matrix.py --input matrix.json --markdown > battlecard.md

matrix.json format:
    {
      "your_product": "YourBrand",
      "features": [
        {
          "name": "Free migration",
          "category": "Onboarding",
          "your_status": "full",          # full | partial | no | planned
          "competitors": {"CompA": "no", "CompB": "partial"},
          "notes": "Included all tiers"   # optional
        }
      ]
    }
"""

import argparse
import json
import sys


# ---------------------------------------------------------------------------
# Status helpers (no emojis -- clean text labels)
# ---------------------------------------------------------------------------

STATUS_SCORE = {"full": 2, "partial": 1, "no": 0, "planned": 0}

STATUS_LABEL = {"full": "Yes", "partial": "Partial", "no": "No", "planned": "Planned"}


def normalise_status(s):
    s = (s or "no").strip().lower()
    return s if s in STATUS_SCORE else "no"


def _verdict(win_pct):
    if win_pct >= 70:
        return "Strong advantage"
    if win_pct >= 50:
        return "Slight advantage"
    if win_pct >= 35:
        return "Competitive parity"
    return "Trailing"


def _conquest_action(win_pct):
    """Translate the verdict into a paid-search conquesting decision."""
    if win_pct >= 60:
        return "Attack: conquest their brand terms, lead with your advantages."
    if win_pct >= 40:
        return "Selective: conquest only where you clearly win; lean on offer/proof."
    return "Avoid: do not pay to conquest; you would lose the comparison click."


# ---------------------------------------------------------------------------
# Core builder
# ---------------------------------------------------------------------------

def build_matrix(data):
    your_product = data.get("your_product", "Your Brand")
    features = data.get("features", [])
    if not features:
        raise ValueError("No features provided in input.")

    competitors, seen = [], set()
    for f in features:
        for c in f.get("competitors", {}):
            if c not in seen:
                competitors.append(c)
                seen.add(c)

    feature_rows = []
    for f in features:
        your_raw = normalise_status(f.get("your_status", "no"))
        your_s = STATUS_SCORE[your_raw]
        comp_raw = {c: normalise_status(f.get("competitors", {}).get(c, "no"))
                    for c in competitors}
        comp_s = {c: STATUS_SCORE[comp_raw[c]] for c in competitors}
        your_max = max(comp_s.values()) if comp_s else 0
        feature_rows.append({
            "name": f.get("name", "?"),
            "category": f.get("category", "General"),
            "your_status": your_raw,
            "your_score": your_s,
            "competitors": comp_raw,
            "comp_scores": comp_s,
            "advantage": your_s - your_max,
            "notes": f.get("notes", ""),
        })

    comp_scores = {}
    for c in competitors:
        wins = sum(1 for r in feature_rows if r["your_score"] > r["comp_scores"].get(c, 0))
        ties = sum(1 for r in feature_rows if r["your_score"] == r["comp_scores"].get(c, 0))
        losses = sum(1 for r in feature_rows if r["your_score"] < r["comp_scores"].get(c, 0))
        total = len(feature_rows)
        score = round((wins / total) * 100) if total else 0
        comp_scores[c] = {
            "wins": wins, "ties": ties, "losses": losses, "win_pct": score,
            "verdict": _verdict(score), "conquest_action": _conquest_action(score),
        }

    overall = (round(sum(v["win_pct"] for v in comp_scores.values()) / len(comp_scores))
               if comp_scores else 0)

    return {
        "meta": {
            "your_product": your_product,
            "competitors": competitors,
            "total_features": len(feature_rows),
            "overall_win_pct": overall,
            "verdict": _verdict(overall),
        },
        "competitor_scores": comp_scores,
        # advantages -> USP headlines; gaps -> claims to avoid; parity -> tie-break
        "advantages": [r["name"] for r in feature_rows if r["advantage"] > 0],
        "gaps": [r["name"] for r in feature_rows if r["advantage"] < 0],
        "parity": [r["name"] for r in feature_rows if r["advantage"] == 0],
        "attack_competitors": [c for c, s in comp_scores.items() if s["win_pct"] >= 60],
        "avoid_competitors": [c for c, s in comp_scores.items() if s["win_pct"] < 40],
        "features": feature_rows,
    }


# ---------------------------------------------------------------------------
# Markdown output -- a paste-ready battlecard fragment
# ---------------------------------------------------------------------------

def build_markdown(result):
    m = result["meta"]
    comp = m["competitors"]
    L = []
    L.append(f"# Paid-Search Battlecard: {m['your_product']} vs Competitors")
    L.append("")
    L.append(f"Features analyzed: {m['total_features']}  |  Overall win rate: "
             f"{m['overall_win_pct']}% ({m['verdict']})")
    L.append("")
    L.append("## Competitor win/loss and conquest action")
    L.append("")
    L.append("| Competitor | Win | Tie | Loss | Win % | Conquest action |")
    L.append("|---|---|---|---|---|---|")
    for c, s in result["competitor_scores"].items():
        L.append(f"| {c} | {s['wins']} | {s['ties']} | {s['losses']} | "
                 f"{s['win_pct']}% | {s['conquest_action']} |")
    L.append("")
    L.append("## Feature matrix")
    L.append("")
    L.append(f"| Feature | {m['your_product']} | " + " | ".join(comp) + " | Notes |")
    L.append("|---|---|" + "|".join(["---"] * len(comp)) + "|---|")
    cur = None
    for r in result["features"]:
        if r["category"] != cur:
            L.append(f"| **{r['category']}** | | " + " | ".join([""] * len(comp)) + " |  |")
            cur = r["category"]
        you = STATUS_LABEL[r["your_status"]]
        ci = " | ".join(STATUS_LABEL[r["competitors"].get(c, "no")] for c in comp)
        name = f"**{r['name']}**" if r["advantage"] > 0 else r["name"]
        L.append(f"| {name} | {you} | {ci} | {r['notes']} |")
    L.append("")
    L.append("## USP headlines (your advantages)")
    L.append("")
    for a in result["advantages"]:
        L.append(f"- {a}  -- lead with this in RSA headlines and conquesting copy.")
    if not result["advantages"]:
        L.append("- None: compete on offer, price, or proof, not capability claims.")
    L.append("")
    L.append("## Claims to avoid (competitors ahead here)")
    L.append("")
    for g in result["gaps"]:
        L.append(f"- {g}  -- do not claim this in ad text; you would lose the click.")
    if not result["gaps"]:
        L.append("- None.")
    L.append("")
    if result["attack_competitors"]:
        L.append(f"Attack (conquest their brand): {', '.join(result['attack_competitors'])}")
    if result["avoid_competitors"]:
        L.append(f"Avoid (do not conquest): {', '.join(result['avoid_competitors'])}")
    L.append("")
    return "\n".join(L)


def pretty_print(result):
    m = result["meta"]
    print("=" * 64)
    print(f"  BATTLECARD: {m['your_product'].upper()} vs {', '.join(m['competitors'])}")
    print("=" * 64)
    print(f"  Features: {m['total_features']}   Overall win rate: "
          f"{m['overall_win_pct']}% ({m['verdict']})\n")
    print(f"  {'COMPETITOR':<18} {'WIN%':>5}  ACTION")
    print("  " + "-" * 58)
    for c, s in result["competitor_scores"].items():
        print(f"  {c:<18} {s['win_pct']:>4}%  {s['conquest_action']}")
    print(f"\n  USP HEADLINES (advantages): {len(result['advantages'])}")
    for a in result["advantages"]:
        print(f"    - {a}")
    print(f"\n  CLAIMS TO AVOID (gaps): {len(result['gaps'])}")
    for g in result["gaps"]:
        print(f"    - {g}")
    if result["attack_competitors"]:
        print(f"\n  ATTACK: {', '.join(result['attack_competitors'])}")
    if result["avoid_competitors"]:
        print(f"  AVOID : {', '.join(result['avoid_competitors'])}")
    print()


# ---------------------------------------------------------------------------
# Demo data -- Google Ads framing (offer/onboarding/support, not raw features)
# ---------------------------------------------------------------------------

DEMO_DATA = {
    "your_product": "FlowDesk",
    "features": [
        {"name": "Free trial, no card",   "category": "Offer",      "your_status": "full",    "competitors": {"Asana": "partial", "Monday": "no"},      "notes": "14 days"},
        {"name": "Free migration",        "category": "Onboarding",  "your_status": "full",    "competitors": {"Asana": "no",      "Monday": "no"},      "notes": "White-glove"},
        {"name": "Transparent pricing",   "category": "Offer",      "your_status": "full",    "competitors": {"Asana": "full",    "Monday": "partial"}, "notes": ""},
        {"name": "24/7 support",          "category": "Support",     "your_status": "full",    "competitors": {"Asana": "partial", "Monday": "full"},   "notes": ""},
        {"name": "Native integrations",   "category": "Capability",  "your_status": "partial", "competitors": {"Asana": "full",    "Monday": "full"},   "notes": "Fewer apps"},
        {"name": "Enterprise SSO",        "category": "Security",    "your_status": "no",      "competitors": {"Asana": "full",    "Monday": "full"},   "notes": "Roadmap"},
        {"name": "SMB-friendly setup",    "category": "Capability",  "your_status": "full",    "competitors": {"Asana": "partial", "Monday": "no"},     "notes": "10-min setup"},
        {"name": "Money-back guarantee",  "category": "Offer",       "your_status": "full",    "competitors": {"Asana": "no",      "Monday": "no"},     "notes": "30 days"},
    ],
}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", default=None, help="Path to JSON input file")
    p.add_argument("--demo", action="store_true", help="Run on built-in sample data")
    p.add_argument("--json", action="store_true", help="Output analysis as JSON")
    p.add_argument("--markdown", action="store_true", help="Output battlecard as Markdown")
    return p.parse_args()


def main():
    args = parse_args()
    if args.input:
        with open(args.input) as f:
            data = json.load(f)
    else:
        if not args.demo:
            print("DEMO MODE -- pass --input for a real matrix.\n", file=sys.stderr)
        data = DEMO_DATA
    result = build_matrix(data)
    if args.json:
        print(json.dumps(result, indent=2))
    elif args.markdown:
        print(build_markdown(result))
    else:
        pretty_print(result)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""bid_strategy_advisor.py - recommend a Google Ads Smart Bidding strategy and target.

Given how many conversions the account or campaign produces in 30 days, whether
conversion value is tracked, the goal (CPA or ROAS), the profit margin, and the
account/campaign maturity, it recommends one of:

    Manual CPC, Maximize Clicks, Maximize Conversions, Target CPA (tCPA),
    Maximize Conversion Value, Target ROAS (tROAS)

and returns the target value to set, the rationale, and hard guardrails (data
thresholds, things not to combine, what to do during the learning period).

The decision follows the standard progression: get clicks -> get conversions ->
control cost/value with a target, only once there is enough data for the algorithm
to learn. Recommending tROAS on an account with no value tracking, or tCPA on 5
conversions a month, is how budgets get wasted - the guardrails exist to stop that.

Stdlib-only. Deterministic.

Usage:
    python3 bid_strategy_advisor.py --demo
    python3 bid_strategy_advisor.py --conversions-30d 90 --value-tracking yes --goal roas --roas-target 5 --margin 30 --maturity established
    python3 bid_strategy_advisor.py --conversions-30d 12 --goal cpa --cpa-target 60 --maturity new --json
"""
from __future__ import annotations

import argparse
import json
import sys

# Smart Bidding data thresholds (Google guidance, conversions in trailing 30 days):
#   tCPA  : ~30 conversions / 30 days for stable learning
#   tROAS : ~50 conversions / 30 days AND conversion-value tracking
# Below those, use the value-agnostic auto-bidding (Max Conversions / Max Conv Value)
# which sets its own implicit target, or stay manual to gather data.
TCPA_MIN_CONV = 30
TROAS_MIN_CONV = 50
AUTOBID_MIN_CONV = 15  # below this, even Max Conversions struggles - get clicks first


def recommend(conversions_30d: float, value_tracking: bool, goal: str,
              cpa_target: float | None, roas_target: float | None,
              margin_pct: float | None, maturity: str) -> dict:
    goal = (goal or "").lower()
    maturity = (maturity or "new").lower()
    guardrails: list[str] = []
    notes: list[str] = []

    break_even_roas = (100.0 / margin_pct) if margin_pct and margin_pct > 0 else None

    # ---- Decide the strategy ----
    if conversions_30d < AUTOBID_MIN_CONV:
        # Not enough conversion signal for any conversion-based bidding to learn.
        if maturity == "new" or conversions_30d == 0:
            strategy = "Maximize Clicks"
            target_field = "max_cpc_bid_limit"
            target_value = "set a max CPC bid limit (e.g. 1.5-2x your expected CPC)"
            rationale = (
                f"Only {conversions_30d:.0f} conversions in 30 days - too little signal for "
                "conversion-based bidding to learn. Maximize Clicks buys traffic and data fast; "
                "cap it with a max CPC so it does not overpay. Switch to a conversion strategy "
                "once you clear ~15-30 conversions/month."
            )
        else:
            strategy = "Maximize Conversions"
            target_field = "none"
            target_value = "no target (algorithm sets its own)"
            rationale = (
                f"{conversions_30d:.0f} conversions/30d is thin but the account is past launch. "
                "Maximize Conversions (no target) lets the algorithm find conversions while you "
                "build volume toward a tCPA/tROAS-ready dataset."
            )
        guardrails.append("Do not set a tCPA or tROAS target yet - too few conversions to learn (need ~30 / ~50 respectively).")

    elif goal == "roas" or (goal != "cpa" and value_tracking and roas_target):
        # Value-based goal path.
        if not value_tracking:
            strategy = "Maximize Conversions"
            target_field = "none"
            target_value = "no target"
            rationale = (
                "A ROAS goal needs conversion-value tracking, which is not set up. Fix value "
                "tracking first (assign revenue or a proxy value to each conversion), then move "
                "to Maximize Conversion Value and Target ROAS."
            )
            guardrails.append("Do NOT set Target ROAS without conversion-value tracking - it has nothing to optimise toward.")
        elif conversions_30d >= TROAS_MIN_CONV and roas_target:
            strategy = "Target ROAS"
            target_field = "troas_target"
            # Accept either a multiple (5 = 5x) or a percent (500). Google sets
            # tROAS as a percentage, so 5x is entered as 500%.
            roas_x = roas_target / 100 if roas_target >= 50 else roas_target
            target_value = f"Set tROAS = {roas_x * 100:.0f}% (i.e. {roas_x:.1f}x)"
            rationale = (
                f"{conversions_30d:.0f} conversions/30d and value tracking are in place. Target ROAS "
                f"holds efficiency at your goal while maximising value within it."
            )
            if break_even_roas:
                guardrails.append(
                    f"Break-even ROAS at {margin_pct:.0f}% margin is {break_even_roas:.1f}x "
                    f"({break_even_roas * 100:.0f}%). Keep tROAS above it - target 1.5-2x break-even to fund growth."
                )
        else:
            strategy = "Maximize Conversion Value"
            target_field = "none"
            target_value = "no target (add tROAS once at ~50 conv/30d)"
            rationale = (
                f"Value tracking is on but only {conversions_30d:.0f} conversions/30d - below the "
                f"~{TROAS_MIN_CONV} needed for Target ROAS to learn. Maximize Conversion Value grows "
                "value now; layer a tROAS target once volume is there."
            )
            guardrails.append(f"Hold off on Target ROAS until ~{TROAS_MIN_CONV} conversions/30d.")

    else:
        # Cost/CPA goal path (no value, or explicitly CPA goal).
        if conversions_30d >= TCPA_MIN_CONV and cpa_target:
            strategy = "Target CPA"
            target_field = "tcpa_target"
            target_value = f"Set tCPA = ${cpa_target:,.2f}"
            rationale = (
                f"{conversions_30d:.0f} conversions/30d clears the ~{TCPA_MIN_CONV} needed for "
                "Target CPA to learn. tCPA holds acquisition cost at your goal while maximising "
                "conversion volume within it."
            )
            if break_even_roas and cpa_target:
                notes.append(
                    "Sanity-check the tCPA against value per conversion: a tCPA above "
                    "(value per conversion x margin) loses money on each conversion."
                )
        else:
            strategy = "Maximize Conversions"
            target_field = "none"
            target_value = "no target (add tCPA once at ~30 conv/30d)"
            rationale = (
                f"{conversions_30d:.0f} conversions/30d is below the ~{TCPA_MIN_CONV} needed for a "
                "stable Target CPA. Maximize Conversions builds volume; add a tCPA target once "
                "the data is there."
            )
            guardrails.append(f"Hold off on Target CPA until ~{TCPA_MIN_CONV} conversions/30d.")

    # ---- Universal guardrails ----
    guardrails.append("Do not pair Broad match with Manual CPC - broad match needs Smart Bidding to control which queries it buys.")
    guardrails.append("After switching strategy or changing a target by more than ~20%, expect a 1-2 week learning period; do not judge results inside it.")
    guardrails.append("Change targets gradually (10-20% at a time) - large jumps reset learning and starve or overspend the campaign.")
    if not value_tracking and goal == "roas":
        pass  # already flagged above
    if maturity == "new":
        notes.append("New account: keep conversion tracking verified with a real test conversion before trusting any automated strategy.")

    return {
        "inputs": {
            "conversions_30d": conversions_30d,
            "value_tracking": value_tracking,
            "goal": goal or "(unspecified)",
            "cpa_target": cpa_target,
            "roas_target": roas_target,
            "margin_pct": margin_pct,
            "maturity": maturity,
        },
        "recommended_strategy": strategy,
        "target_to_set": target_value,
        "target_field": target_field,
        "break_even_roas_x": round(break_even_roas, 2) if break_even_roas else None,
        "rationale": rationale,
        "guardrails": guardrails,
        "notes": notes,
    }


def render_text(r: dict) -> str:
    L = []
    inp = r["inputs"]
    L.append("=" * 64)
    L.append("  GOOGLE ADS BID STRATEGY ADVISOR")
    L.append("=" * 64)
    L.append(f"  Conversions/30d : {inp['conversions_30d']:.0f}")
    L.append(f"  Value tracking  : {'yes' if inp['value_tracking'] else 'no'}")
    L.append(f"  Goal            : {inp['goal']}")
    if inp["cpa_target"]:
        L.append(f"  CPA target      : ${inp['cpa_target']:,.2f}")
    if inp["roas_target"]:
        L.append(f"  ROAS target     : {inp['roas_target']}")
    if inp["margin_pct"]:
        L.append(f"  Margin          : {inp['margin_pct']:.0f}%")
    L.append(f"  Maturity        : {inp['maturity']}")
    L.append("")
    L.append(f"  RECOMMENDED STRATEGY: {r['recommended_strategy']}")
    L.append(f"  TARGET TO SET       : {r['target_to_set']}")
    if r["break_even_roas_x"] is not None:
        L.append(f"  BREAK-EVEN ROAS     : {r['break_even_roas_x']}x")
    L.append("")
    L.append("  RATIONALE")
    L.append("  " + "-" * 60)
    L.append(f"  {r['rationale']}")
    L.append("")
    L.append("  GUARDRAILS")
    L.append("  " + "-" * 60)
    for g in r["guardrails"]:
        L.append(f"  - {g}")
    if r["notes"]:
        L.append("")
        L.append("  NOTES")
        L.append("  " + "-" * 60)
        for n in r["notes"]:
            L.append(f"  - {n}")
    L.append("=" * 64)
    return "\n".join(L)


def _bool(v: str) -> bool:
    return str(v).strip().lower() in ("yes", "y", "true", "1", "on")


DEMO = {
    "conversions_30d": 90, "value_tracking": True, "goal": "roas",
    "cpa_target": None, "roas_target": 5.0, "margin_pct": 30.0, "maturity": "established",
}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--conversions-30d", type=float, help="Conversions in the trailing 30 days")
    p.add_argument("--value-tracking", default="no", help="Is conversion value tracked? yes/no")
    p.add_argument("--goal", default="", choices=["", "cpa", "roas"], help="Primary goal: cpa or roas")
    p.add_argument("--cpa-target", type=float, default=None, help="Target CPA in $ (if goal=cpa)")
    p.add_argument("--roas-target", type=float, default=None, help="Target ROAS as a multiple, e.g. 5 for 5x (if goal=roas)")
    p.add_argument("--margin", type=float, default=None, help="Gross margin %% (for break-even ROAS)")
    p.add_argument("--maturity", default="new", choices=["new", "established"], help="Account/campaign maturity")
    p.add_argument("--demo", action="store_true", help="Run with built-in demo inputs")
    p.add_argument("--json", action="store_true", help="Output JSON")
    args = p.parse_args()

    if args.demo or args.conversions_30d is None:
        if not args.demo:
            print("No --conversions-30d given - running in demo mode.\n", file=sys.stderr)
        r = recommend(DEMO["conversions_30d"], DEMO["value_tracking"], DEMO["goal"],
                      DEMO["cpa_target"], DEMO["roas_target"], DEMO["margin_pct"], DEMO["maturity"])
    else:
        r = recommend(args.conversions_30d, _bool(args.value_tracking), args.goal,
                      args.cpa_target, args.roas_target, args.margin, args.maturity)

    if args.json:
        print(json.dumps(r, indent=2))
    else:
        print(render_text(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())

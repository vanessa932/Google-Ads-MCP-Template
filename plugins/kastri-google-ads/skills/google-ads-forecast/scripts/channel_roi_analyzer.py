#!/usr/bin/env python3
"""channel_roi_analyzer.py - per-campaign ROI and reinvestment verdict for Google Ads.

For each campaign (or campaign type: Search, Shopping, PMax, Display, Video,
Demand Gen) it computes three ROI lenses from spend and conversion value:

  - Cash ROI      = first-touch / in-window conversion value / spend
  - LTV ROI       = (value * customer-LTV multiplier) / spend
  - Marginal ROI  = ROI on the NEXT dollar, on a diminishing-returns curve

It then emits a deterministic verdict per campaign - DOUBLE-DOWN / MAINTAIN /
DEFUND / EXIT - plus the diminishing-returns inflection (the spend level where
the next dollar stops paying for itself). Use it to decide where the next budget
dollar should go, not just to score the past.

Stdlib-only. Deterministic.

Usage:
    python3 channel_roi_analyzer.py --demo
    python3 channel_roi_analyzer.py --input roi.json --profile ecommerce --json
    python3 channel_roi_analyzer.py --input roi.json --output markdown
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any

# ---- Account profiles: customer-LTV multiplier, marginal-decay shape ----
# ltv_multiplier  = lifetime value / first-order value. Conservative midpoints.
# marginal_decay_alpha = exponent k in marginal_roi = cash_roi * exp(-k * scale_idx);
#                        higher k = returns diminish faster as spend scales.
# cash_roi_target = minimum same-window ROAS the account treats as "on target".
PROFILES = {
    "ecommerce": {"ltv_multiplier": 1.6, "marginal_decay_alpha": 0.45, "cash_roi_target": 2.0},
    "leadgen": {"ltv_multiplier": 3.0, "marginal_decay_alpha": 0.35, "cash_roi_target": 1.2},
    "saas": {"ltv_multiplier": 3.5, "marginal_decay_alpha": 0.30, "cash_roi_target": 1.0},
    "high-ticket": {"ltv_multiplier": 1.3, "marginal_decay_alpha": 0.50, "cash_roi_target": 2.5},
    "subscription": {"ltv_multiplier": 4.0, "marginal_decay_alpha": 0.30, "cash_roi_target": 1.0},
}


def _num(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def compute_campaign_roi(campaign: dict, profile_cfg: dict) -> dict:
    name = campaign.get("campaign") or campaign.get("name", "unnamed")
    spend = _num(campaign.get("spend"))
    # Conversion value attributed to this campaign in the reporting window.
    conv_value = _num(campaign.get("conversion_value") or campaign.get("revenue"))
    # Optional split so LTV is applied only to NEW customers, not repeat buyers.
    new_customer_value = _num(campaign.get("new_customer_value"), conv_value)
    repeat_value = max(0.0, conv_value - new_customer_value)

    if spend <= 0:
        return {"campaign": name, "error": "spend must be > 0"}

    # Cash ROI / in-window ROAS
    cash_roi = conv_value / spend

    # LTV ROI - apply the LTV multiplier only to new-customer value (repeat value
    # is already realised, so we do not inflate it).
    ltv_value = new_customer_value * profile_cfg["ltv_multiplier"] + repeat_value
    ltv_roi = ltv_value / spend

    # Marginal ROI - diminishing returns. scale_idx = log10(spend / $1k) clamped >= 0.
    alpha = profile_cfg["marginal_decay_alpha"]
    scale_idx = max(0.0, math.log10(max(spend, 1.0) / 1_000.0))
    marginal_roi = cash_roi * math.exp(-alpha * scale_idx)

    # Inflection: solve cash_roi * exp(-alpha * x) = 1.0  ->  x = ln(cash_roi)/alpha.
    if cash_roi > 1.0:
        inflection_scale = math.log(cash_roi) / alpha
        inflection_spend = 1_000.0 * (10 ** inflection_scale)
    else:
        inflection_spend = spend  # already past the point of profitable scaling

    # Verdict - deterministic ladder
    target = profile_cfg["cash_roi_target"]
    if cash_roi >= target * 1.5 and ltv_roi >= 3.0 and marginal_roi >= 1.0:
        verdict = "DOUBLE-DOWN"
        rationale = (
            "Cash ROI is over 1.5x the target, LTV ROI is at least 3.0x, and the "
            "next dollar still returns more than a dollar. Raise the budget."
        )
    elif cash_roi >= target and ltv_roi >= 2.0:
        verdict = "MAINTAIN"
        rationale = (
            "Cash ROI meets target and LTV ROI is at least 2.0x. Hold the budget; "
            "watch marginal ROI before scaling further."
        )
    elif cash_roi >= target * 0.5 or ltv_roi >= 1.5:
        verdict = "DEFUND"
        rationale = (
            "Below target on same-window ROAS. LTV may help but does not justify the "
            "current spend. Cut the budget 30-50% and reassess after the learning period."
        )
    else:
        verdict = "EXIT"
        rationale = (
            "Both cash ROI and LTV ROI are below the floor. This campaign is losing "
            "money at current spend. Pause it or restructure targeting and keywords."
        )

    return {
        "campaign": name,
        "spend": round(spend, 2),
        "conversion_value": round(conv_value, 2),
        "cash_roi": round(cash_roi, 3),
        "ltv_roi": round(ltv_roi, 3),
        "marginal_roi": round(marginal_roi, 3),
        "inflection_spend": round(inflection_spend, 2),
        "verdict": verdict,
        "rationale": rationale,
        "profile_target_cash_roi": target,
    }


def render_markdown(results: list, profile: str) -> str:
    lines = [
        f"# Google Ads Campaign ROI Analysis - profile: `{profile}`",
        "",
        "## Per-campaign verdicts",
        "| Campaign | Spend | Conv value | Cash ROI | LTV ROI | Marginal ROI | Inflection spend | Verdict |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in results:
        if "error" in r:
            lines.append(f"| {r['campaign']} | - | - | - | - | - | - | ERROR: {r['error']} |")
            continue
        lines.append(
            f"| {r['campaign']} | ${r['spend']:,.0f} | ${r['conversion_value']:,.0f} | "
            f"{r['cash_roi']:.2f}x | {r['ltv_roi']:.2f}x | {r['marginal_roi']:.2f}x | "
            f"${r['inflection_spend']:,.0f} | **{r['verdict']}** |"
        )
    lines += ["", "## Verdict rationale"]
    for r in results:
        if "error" in r:
            continue
        lines += [f"### {r['campaign']} - {r['verdict']}", r["rationale"], ""]

    lines += [
        "## Definitions",
        "- **Cash ROI** = in-window conversion value / spend (same-window ROAS).",
        "- **LTV ROI** = (new-customer value x LTV multiplier + repeat value) / spend.",
        "- **Marginal ROI** = ROI on the next dollar, modeled as "
        "`cash_roi x exp(-alpha x log10(spend / $1k))`. Profile-tuned alpha.",
        "- **Inflection spend** = the spend level where marginal ROI hits 1.0 "
        "(break-even on the next dollar). Beyond it, more budget destroys value.",
    ]
    return "\n".join(lines)


DEMO = {
    "profile": "ecommerce",
    "campaigns": [
        {"campaign": "Brand Search", "spend": 4000, "conversion_value": 52000, "new_customer_value": 18000},
        {"campaign": "Shopping - Core", "spend": 22000, "conversion_value": 79000, "new_customer_value": 60000},
        {"campaign": "Performance Max", "spend": 31000, "conversion_value": 71000, "new_customer_value": 58000},
        {"campaign": "Generic Search", "spend": 16000, "conversion_value": 21000, "new_customer_value": 19000},
        {"campaign": "Display Prospecting", "spend": 9000, "conversion_value": 6500, "new_customer_value": 6500},
    ],
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", help="Path to JSON input file")
    ap.add_argument("--output", choices=["json", "markdown"], default="markdown")
    ap.add_argument(
        "--profile",
        choices=list(PROFILES.keys()),
        default="ecommerce",
        help="Account profile (tunes LTV multiplier, marginal-decay alpha, ROAS target)",
    )
    ap.add_argument("--demo", action="store_true", help="Run with the built-in demo data")
    ap.add_argument("--json", action="store_true", help="Shortcut for --output json")
    args = ap.parse_args()

    if args.demo:
        payload = DEMO
    elif args.input:
        with open(args.input) as f:
            payload = json.load(f)
    else:
        payload = DEMO
        print("No input provided - running in demo mode.\n", file=sys.stderr)

    profile = payload.get("profile", args.profile)
    if profile not in PROFILES:
        print(f"Unknown profile: {profile}", file=sys.stderr)
        return 2
    profile_cfg = PROFILES[profile]

    campaigns = payload.get("campaigns") or payload.get("channels") or []
    if not campaigns and ("campaign" in payload or "name" in payload):
        campaigns = [payload]

    results = [compute_campaign_roi(c, profile_cfg) for c in campaigns]
    if args.json or args.output == "json":
        print(json.dumps({"profile": profile, "results": results}, indent=2))
    else:
        print(render_markdown(results, profile))
    return 0


if __name__ == "__main__":
    sys.exit(main())

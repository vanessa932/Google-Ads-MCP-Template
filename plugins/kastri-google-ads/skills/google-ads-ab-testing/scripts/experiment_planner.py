#!/usr/bin/env python3
"""experiment_planner.py - plan a Google Ads experiment and read its result.

Two modes.

PLAN: given a baseline conversion rate, the minimum relative lift worth detecting,
and daily clicks, it returns the clicks needed per arm, the estimated duration, and
a drafts-and-experiments setup checklist (split %, what to hold constant, the
one-variable rule, when to call it). Stops you from launching a test that can never
reach significance.

READ: given control and variant clicks and conversions, it reports the observed
conversion rates, the absolute and relative lift, the two-proportion z-test
p-value and whether the result is significant at the chosen alpha - and warns when
the observed sample is below what the test needed (calling it early).

scipy-free inverse-normal and a stdlib normal CDF. Deterministic.

Usage:
    python3 experiment_planner.py --demo
    python3 experiment_planner.py --baseline 0.05 --mde 0.15 --daily-clicks 600
    python3 experiment_planner.py --read --control-clicks 12000 --control-conv 600 \
        --variant-clicks 12000 --variant-conv 690
    python3 experiment_planner.py --demo --json
"""
from __future__ import annotations

import argparse
import json
import math
import sys


# --- scipy-free standard-normal helpers ---

def _norm_ppf(p: float) -> float:
    """Inverse CDF of the standard normal (Acklam's rational approximation)."""
    if p <= 0 or p >= 1:
        raise ValueError(f"p must be in (0, 1), got {p}")
    a = [-3.969683028665376e+01,  2.209460984245205e+02,
         -2.759285104469687e+02,  1.383577518672690e+02,
         -3.066479806614716e+01,  2.506628277459239e+00]
    b = [-5.447609879822406e+01,  1.615858368580409e+02,
         -1.556989798598866e+02,  6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01,
         -2.400758277161838e+00, -2.549732539343734e+00,
          4.374664141464968e+00,  2.938163982698783e+00]
    d = [7.784695709041462e-03,  3.224671290700398e-01,
         2.445134137142996e+00,  3.754408661907416e+00]
    p_low, p_high = 0.02425, 1 - 0.02425
    if p < p_low:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    elif p <= p_high:
        q = p - 0.5
        r = q * q
        return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
               (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
    else:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
                ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)


def _norm_cdf(z: float) -> float:
    """Standard-normal CDF via the error function (stdlib math.erf)."""
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


# --- PLAN ---

def plan(baseline: float, mde: float, daily_clicks: float | None,
         alpha: float = 0.05, power: float = 0.80) -> dict:
    p1 = baseline
    p2 = baseline * (1 + mde)
    if not (0 < p1 < 1):
        raise ValueError(f"baseline must be in (0,1), got {p1}")
    if not (0 < p2 < 1):
        raise ValueError(f"baseline*(1+mde) = {p2:.4f} is outside (0,1); reduce mde or raise baseline.")

    z_alpha = _norm_ppf(1 - alpha / 2)
    z_beta = _norm_ppf(power)
    pooled_var = p1 * (1 - p1) + p2 * (1 - p2)
    n = math.ceil(((z_alpha + z_beta) ** 2 * pooled_var) / (p2 - p1) ** 2)

    duration = None
    if daily_clicks and daily_clicks > 0:
        days = math.ceil((n * 2) / daily_clicks)
        duration = {"daily_clicks_both_arms": daily_clicks,
                    "estimated_days": days, "estimated_weeks": round(days / 7, 1),
                    "min_run_days": 7}

    checklist = [
        "Use Google Ads drafts and experiments (campaign experiments), not two live campaigns - it splits auctions fairly and avoids self-competition.",
        "Split 50/50 between control (original) and experiment (variant).",
        "Change ONE variable. RSA copy test: change assets only. Landing-page test: change the page only. Bid-strategy experiment: change the strategy only. Never two at once.",
        "Hold everything else constant: budget, targeting, keywords, schedule, geo, and the date range relative to control.",
        "Run a minimum of one full week to cover weekday/weekend cycles, even if the sample arrives faster.",
        f"Pre-commit to the sample ({n:,} clicks per arm) and the alpha ({alpha}). Decide the stop rule before launch.",
        "Do not peek-and-stop. Calling a fixed-horizon test the first day it looks significant inflates false positives - wait for the planned sample.",
        "Exclude the first few days after launch if the experiment re-entered a Smart Bidding learning period.",
    ]

    return {
        "mode": "plan",
        "inputs": {"baseline": p1, "mde": mde, "expected_variant_rate": round(p2, 6),
                   "alpha": alpha, "power": power, "daily_clicks": daily_clicks},
        "clicks_per_arm": n,
        "total_clicks": n * 2,
        "absolute_lift_pp": round((p2 - p1) * 100, 4),
        "duration": duration,
        "setup_checklist": checklist,
    }


# --- READ ---

def read_results(c_clicks: int, c_conv: int, v_clicks: int, v_conv: int,
                 alpha: float = 0.05, needed_per_arm: int | None = None) -> dict:
    if c_clicks <= 0 or v_clicks <= 0:
        raise ValueError("control and variant clicks must both be > 0")
    p1 = c_conv / c_clicks
    p2 = v_conv / v_clicks
    abs_lift = p2 - p1
    rel_lift = (abs_lift / p1) if p1 > 0 else float("inf")

    # Two-proportion z-test (pooled), two-tailed.
    pooled = (c_conv + v_conv) / (c_clicks + v_clicks)
    se = math.sqrt(pooled * (1 - pooled) * (1 / c_clicks + 1 / v_clicks))
    z = abs_lift / se if se > 0 else 0.0
    p_value = 2 * (1 - _norm_cdf(abs(z)))
    significant = p_value < alpha

    warnings = []
    if needed_per_arm:
        if min(c_clicks, v_clicks) < needed_per_arm:
            warnings.append(
                f"Each arm needs ~{needed_per_arm:,} clicks for the planned power; the smaller arm "
                f"has {min(c_clicks, v_clicks):,}. The test is under-powered - do not call it yet."
            )
    if significant and rel_lift < 0:
        warnings.append("Variant is significantly WORSE than control - keep the original.")
    if not significant:
        warnings.append("Result is not significant at the chosen alpha. Inconclusive: keep control or run longer.")

    return {
        "mode": "read",
        "alpha": alpha,
        "control": {"clicks": c_clicks, "conversions": c_conv, "cvr": round(p1, 6)},
        "variant": {"clicks": v_clicks, "conversions": v_conv, "cvr": round(p2, 6)},
        "absolute_lift_pp": round(abs_lift * 100, 4),
        "relative_lift_pct": round(rel_lift * 100, 2) if rel_lift != float("inf") else None,
        "z_score": round(z, 4),
        "p_value": round(p_value, 5),
        "significant": significant,
        "verdict": _verdict(significant, rel_lift),
        "warnings": warnings,
    }


def _verdict(significant: bool, rel_lift: float) -> str:
    if not significant:
        return "INCONCLUSIVE - no significant difference; keep control or extend the test"
    if rel_lift > 0:
        return "WINNER - variant beats control significantly; roll it out"
    return "LOSER - variant is significantly worse; keep control"


def render_plan(r: dict) -> str:
    L = ["=" * 62, "  GOOGLE ADS EXPERIMENT PLAN", "=" * 62]
    inp = r["inputs"]
    L.append(f"  Baseline CVR : {inp['baseline']*100:.2f}%   Target variant CVR: {inp['expected_variant_rate']*100:.2f}%")
    L.append(f"  Detect lift  : {inp['mde']*100:.0f}% relative (+{r['absolute_lift_pp']:.3f}pp)")
    L.append(f"  alpha {inp['alpha']}   power {inp['power']*100:.0f}%")
    L.append("")
    L.append(f"  CLICKS NEEDED PER ARM : {r['clicks_per_arm']:,}")
    L.append(f"  TOTAL CLICKS          : {r['total_clicks']:,}")
    if r["duration"]:
        d = r["duration"]
        L.append(f"  ESTIMATED DURATION    : {d['estimated_days']} days (~{d['estimated_weeks']} weeks) "
                 f"at {d['daily_clicks_both_arms']:,} clicks/day")
        L.append(f"  (run at least {d['min_run_days']} days regardless)")
    L.append("")
    L.append("  SETUP CHECKLIST")
    L.append("  " + "-" * 58)
    for c in r["setup_checklist"]:
        L.append(f"  - {c}")
    L.append("=" * 62)
    return "\n".join(L)


def render_read(r: dict) -> str:
    L = ["=" * 62, "  GOOGLE ADS EXPERIMENT RESULT", "=" * 62]
    c, v = r["control"], r["variant"]
    L.append(f"  Control : {c['conversions']:,}/{c['clicks']:,} = {c['cvr']*100:.2f}% CVR")
    L.append(f"  Variant : {v['conversions']:,}/{v['clicks']:,} = {v['cvr']*100:.2f}% CVR")
    L.append("")
    L.append(f"  Absolute lift : {r['absolute_lift_pp']:+.3f}pp")
    if r["relative_lift_pct"] is not None:
        L.append(f"  Relative lift : {r['relative_lift_pct']:+.2f}%")
    L.append(f"  z = {r['z_score']}   p = {r['p_value']}   alpha = {r['alpha']}")
    L.append(f"  Significant   : {'YES' if r['significant'] else 'NO'}")
    L.append("")
    L.append(f"  VERDICT: {r['verdict']}")
    if r["warnings"]:
        L.append("")
        L.append("  NOTES")
        L.append("  " + "-" * 58)
        for w in r["warnings"]:
            L.append(f"  - {w}")
    L.append("=" * 62)
    return "\n".join(L)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--read", action="store_true", help="Read results instead of planning")
    # plan inputs
    p.add_argument("--baseline", type=float, help="Baseline conversion rate, e.g. 0.05")
    p.add_argument("--mde", type=float, help="Minimum detectable relative lift, e.g. 0.15")
    p.add_argument("--daily-clicks", type=float, default=None, help="Daily clicks across both arms")
    p.add_argument("--alpha", type=float, default=0.05, help="Significance level (default 0.05)")
    p.add_argument("--power", type=float, default=0.80, help="Statistical power (default 0.80)")
    # read inputs
    p.add_argument("--control-clicks", type=int)
    p.add_argument("--control-conv", type=int)
    p.add_argument("--variant-clicks", type=int)
    p.add_argument("--variant-conv", type=int)
    p.add_argument("--needed-per-arm", type=int, default=None,
                   help="Planned clicks per arm, to flag early-called tests")
    p.add_argument("--demo", action="store_true", help="Run a built-in plan and read example")
    p.add_argument("--json", action="store_true", help="Output JSON")
    args = p.parse_args()

    try:
        if args.demo:
            pl = plan(0.05, 0.15, 600, args.alpha, args.power)
            rd = read_results(12000, 600, 12000, 690, args.alpha,
                              needed_per_arm=pl["clicks_per_arm"])
            if args.json:
                print(json.dumps({"plan": pl, "read": rd}, indent=2))
            else:
                print(render_plan(pl))
                print()
                print(render_read(rd))
            return 0

        if args.read:
            if None in (args.control_clicks, args.control_conv, args.variant_clicks, args.variant_conv):
                p.error("--read needs --control-clicks --control-conv --variant-clicks --variant-conv")
            rd = read_results(args.control_clicks, args.control_conv,
                              args.variant_clicks, args.variant_conv,
                              args.alpha, args.needed_per_arm)
            print(json.dumps(rd, indent=2) if args.json else render_read(rd))
            return 0

        if args.baseline is None or args.mde is None:
            print("No inputs - running demo. Provide --baseline and --mde to plan, or --read for results.\n",
                  file=sys.stderr)
            pl = plan(0.05, 0.15, 600, args.alpha, args.power)
        else:
            pl = plan(args.baseline, args.mde, args.daily_clicks, args.alpha, args.power)
        print(json.dumps(pl, indent=2) if args.json else render_plan(pl))
        return 0
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""budget_forecaster.py - bottom-up Google Ads budget and results forecaster.

Drives the full funnel from a single set of planning inputs:

    impressions = clicks / CTR
    clicks      = budget / CPC      (or budget = clicks * CPC)
    conversions = clicks * CVR
    revenue     = conversions * value-per-conversion
    ROAS        = revenue / spend
    CPA         = spend / conversions

Give it a monthly budget (or a target number of conversions) plus CPC, CTR, CVR,
value-per-conversion and margin. It returns impressions, clicks, conversions,
revenue, ROAS, CPA and profit, a best/likely/worst scenario set (variance applied
to CVR and CPC - the two inputs that move most), a multi-month ramp that discounts
the learning period, and optional per-month seasonal multipliers.

Forecasts are planning estimates, not guarantees - the assumptions are printed
every run. Stdlib only. Deterministic.

Usage:
    python3 budget_forecaster.py --demo
    python3 budget_forecaster.py --budget 20000 --cpc 1.80 --ctr 0.05 --cvr 0.04 --value 120 --margin 35
    python3 budget_forecaster.py --target-conversions 400 --cpc 1.80 --ctr 0.05 --cvr 0.04 --value 120
    python3 budget_forecaster.py --demo --json
"""
from __future__ import annotations

import argparse
import json
import sys


def _funnel(budget: float, cpc: float, ctr: float, cvr: float,
            value_per_conv: float, margin_pct: float) -> dict:
    """Derive one funnel from spend down to profit."""
    clicks = budget / cpc if cpc > 0 else 0.0
    impressions = clicks / ctr if ctr > 0 else 0.0
    conversions = clicks * cvr
    revenue = conversions * value_per_conv
    roas = revenue / budget if budget > 0 else 0.0
    cpa = budget / conversions if conversions > 0 else 0.0
    gross_profit = revenue * (margin_pct / 100.0) - budget if margin_pct > 0 else None
    break_even_roas = (100.0 / margin_pct) if margin_pct > 0 else None
    return {
        "spend": round(budget, 2),
        "impressions": round(impressions),
        "clicks": round(clicks),
        "conversions": round(conversions, 1),
        "revenue": round(revenue, 2),
        "roas": round(roas, 2),
        "cpa": round(cpa, 2),
        "gross_profit": round(gross_profit, 2) if gross_profit is not None else None,
        "break_even_roas": round(break_even_roas, 2) if break_even_roas is not None else None,
        "profitable": (roas >= break_even_roas) if break_even_roas is not None else None,
    }


def budget_for_target(target_conversions: float, cpc: float, ctr: float, cvr: float) -> float:
    """Invert the funnel: spend needed to hit a target conversion count."""
    if cvr <= 0 or cpc <= 0:
        return 0.0
    clicks_needed = target_conversions / cvr
    return clicks_needed * cpc


def scenarios(budget: float, cpc: float, ctr: float, cvr: float,
              value_per_conv: float, margin_pct: float, variance: float) -> dict:
    """Best/likely/worst. Worst = lower CVR + higher CPC; best = the reverse."""
    likely = _funnel(budget, cpc, ctr, cvr, value_per_conv, margin_pct)
    # Worst: CPC up, CVR down -> fewer clicks, fewer conversions.
    worst = _funnel(budget, cpc * (1 + variance), ctr, cvr * (1 - variance),
                    value_per_conv, margin_pct)
    # Best: CPC down, CVR up.
    best = _funnel(budget, cpc * (1 - variance), ctr, cvr * (1 + variance),
                   value_per_conv, margin_pct)
    return {"worst": worst, "likely": likely, "best": best}


# Learning-period ramp: Smart Bidding underperforms while it gathers data. We model
# month 1 at 70% of steady-state CVR efficiency, month 2 at 90%, month 3+ at 100%.
RAMP_FACTORS = [0.70, 0.90, 1.00]


def monthly_ramp(budget: float, cpc: float, ctr: float, cvr: float,
                 value_per_conv: float, margin_pct: float,
                 months: int, seasonal: list[float] | None) -> list[dict]:
    rows = []
    for m in range(months):
        ramp = RAMP_FACTORS[m] if m < len(RAMP_FACTORS) else 1.0
        seas = 1.0
        if seasonal and m < len(seasonal):
            seas = seasonal[m]
        month_budget = budget * seas
        # The learning ramp discounts effective CVR (bidding accuracy), not budget.
        eff_cvr = cvr * ramp
        f = _funnel(month_budget, cpc, ctr, eff_cvr, value_per_conv, margin_pct)
        f["month"] = m + 1
        f["ramp_factor"] = ramp
        f["seasonal_factor"] = round(seas, 3)
        rows.append(f)
    return rows


def build(args) -> dict:
    budget = args.budget
    if budget is None and args.target_conversions is not None:
        budget = budget_for_target(args.target_conversions, args.cpc, args.ctr, args.cvr)

    if not budget or budget <= 0:
        raise ValueError("Provide --budget or --target-conversions (with --cvr and --cpc).")

    seasonal = None
    if args.seasonal:
        seasonal = [float(x) for x in args.seasonal.split(",")]

    scen = scenarios(budget, args.cpc, args.ctr, args.cvr, args.value, args.margin, args.variance)
    ramp = monthly_ramp(budget, args.cpc, args.ctr, args.cvr, args.value,
                        args.margin, args.months, seasonal)

    return {
        "inputs": {
            "monthly_budget": round(budget, 2),
            "cpc": args.cpc, "ctr": args.ctr, "cvr": args.cvr,
            "value_per_conversion": args.value, "margin_pct": args.margin,
            "variance_band": args.variance, "months": args.months,
            "target_conversions": args.target_conversions,
            "seasonal_multipliers": seasonal,
        },
        "scenarios": scen,
        "monthly_ramp": ramp,
        "assumptions": [
            "Funnel math: clicks = budget / CPC; impressions = clicks / CTR; conversions = clicks x CVR.",
            f"Scenario band: +/-{args.variance:.0%} on CVR and CPC (worst = CPC up, CVR down; best = the reverse).",
            f"Learning-period ramp: month 1 at {RAMP_FACTORS[0]:.0%}, month 2 at {RAMP_FACTORS[1]:.0%}, month 3+ at 100% of steady-state CVR.",
            "Break-even ROAS = 100 / margin%; a plan below it loses money even if it spends in full.",
            "These are planning estimates, not Google's auction simulation. Validate with the Keyword Planner forecast and your own history.",
        ],
    }


def render_text(out: dict) -> str:
    L = []
    inp = out["inputs"]
    L.append("=" * 64)
    L.append("  GOOGLE ADS BUDGET & RESULTS FORECAST")
    L.append("=" * 64)
    L.append(f"  Monthly budget: ${inp['monthly_budget']:,.2f}    "
             f"CPC ${inp['cpc']}  CTR {inp['ctr']:.1%}  CVR {inp['cvr']:.1%}")
    if inp["target_conversions"]:
        L.append(f"  (budget derived from target of {inp['target_conversions']:.0f} conversions)")
    L.append("")
    L.append("  SCENARIOS (one month, steady state)")
    L.append("  " + "-" * 60)
    L.append(f"  {'Tier':<8}{'Clicks':>10}{'Conv':>9}{'Revenue':>13}{'ROAS':>8}{'CPA':>10}")
    for tier in ("worst", "likely", "best"):
        s = out["scenarios"][tier]
        L.append(f"  {tier.title():<8}{s['clicks']:>10,}{s['conversions']:>9,.0f}"
                 f"{('$'+format(s['revenue'],',.0f')):>13}{(str(s['roas'])+'x'):>8}"
                 f"{('$'+format(s['cpa'],',.0f')):>10}")
    likely = out["scenarios"]["likely"]
    if likely["break_even_roas"] is not None:
        verdict = "PROFITABLE" if likely["profitable"] else "BELOW BREAK-EVEN"
        L.append("")
        L.append(f"  Break-even ROAS: {likely['break_even_roas']}x   "
                 f"Likely ROAS: {likely['roas']}x   -> {verdict}")
        if likely["gross_profit"] is not None:
            L.append(f"  Likely monthly gross profit after ad spend: ${likely['gross_profit']:,.0f}")
    L.append("")
    L.append("  MONTHLY RAMP (learning period + seasonality)")
    L.append("  " + "-" * 60)
    L.append(f"  {'Month':<7}{'Ramp':>7}{'Seas':>7}{'Spend':>11}{'Conv':>9}{'Revenue':>13}{'ROAS':>8}")
    for r in out["monthly_ramp"]:
        L.append(f"  {r['month']:<7}{r['ramp_factor']:>7.0%}{r['seasonal_factor']:>7.2f}"
                 f"{('$'+format(r['spend'],',.0f')):>11}{r['conversions']:>9,.0f}"
                 f"{('$'+format(r['revenue'],',.0f')):>13}{(str(r['roas'])+'x'):>8}")
    L.append("")
    L.append("  ASSUMPTIONS")
    L.append("  " + "-" * 60)
    for a in out["assumptions"]:
        L.append(f"  - {a}")
    L.append("=" * 64)
    return "\n".join(L)


DEMO_ARGS = {
    "budget": 25000.0, "target_conversions": None, "cpc": 1.80, "ctr": 0.05,
    "cvr": 0.04, "value": 120.0, "margin": 35.0, "variance": 0.25, "months": 4,
    "seasonal": "1.0,1.0,1.15,1.30",
}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--budget", type=float, help="Monthly budget in $")
    p.add_argument("--target-conversions", type=float, default=None,
                   help="Solve for the budget that hits this conversion count")
    p.add_argument("--cpc", type=float, default=1.80, help="Expected cost per click ($)")
    p.add_argument("--ctr", type=float, default=0.05, help="Expected click-through rate (0.05 = 5%%)")
    p.add_argument("--cvr", type=float, default=0.04, help="Expected conversion rate (0.04 = 4%%)")
    p.add_argument("--value", type=float, default=120.0, help="Value per conversion / AOV ($)")
    p.add_argument("--margin", type=float, default=0.0, help="Gross margin %% (for break-even ROAS and profit)")
    p.add_argument("--variance", type=float, default=0.25, help="Scenario band on CVR and CPC (0.25 = +/-25%%)")
    p.add_argument("--months", type=int, default=4, help="Number of months in the ramp")
    p.add_argument("--seasonal", help="Comma-separated monthly multipliers, e.g. 1.0,1.0,1.15,1.30")
    p.add_argument("--demo", action="store_true", help="Run with built-in demo inputs")
    p.add_argument("--json", action="store_true", help="Output JSON")
    args = p.parse_args()

    if args.demo or (args.budget is None and args.target_conversions is None):
        if not args.demo:
            print("No --budget or --target-conversions given - running in demo mode.\n", file=sys.stderr)
        for k, v in DEMO_ARGS.items():
            setattr(args, k, v)

    try:
        out = build(args)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print(render_text(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())

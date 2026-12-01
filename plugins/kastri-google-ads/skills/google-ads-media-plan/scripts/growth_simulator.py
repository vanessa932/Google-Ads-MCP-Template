#!/usr/bin/env python3
"""
Google Ads Growth Simulator
---------------------------
Projects monthly conversions, spend, and revenue for a Google Ads account as a
phased rollout ramps. Models how the learning period, an efficiency-improvement
curve, and budget escalation compound over a planning horizon (default 6 months
= one quarter plus ramp), and compares rollout paces side by side.

The proven simulation engine is preserved from the source growth model: a ramp
phase that starts below steady-state and climbs, then a compounding improvement
phase, with break-even tracked against cumulative spend.

Usage:
    python3 growth_simulator.py --demo
    python3 growth_simulator.py --start-budget 20000 --months 6 --aov 120 --json
    python3 growth_simulator.py --start-budget 30000 --escalation 0.15 --cpa 45

Inputs (flags or --file JSON):
    --start-budget  Month-1 media spend (USD).
    --months        Horizon to simulate. Default 6.
    --cpa           Starting blended CPA (USD).
    --aov           Average revenue per conversion (USD).
    --escalation    Monthly budget increase rate during scaling (e.g. 0.15).
    --efficiency    Monthly CPA improvement rate as the algorithm learns.
    --ramp-months   Months of learning before steady efficiency.

Outputs:
    - Month-by-month spend, conversions, revenue, blended CPA, cumulative ROAS.
    - Three paces (Steady / Balanced / Fast) compared on month-N revenue and ROAS.
    - Break-even month (cumulative revenue >= cumulative spend).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field, asdict
from typing import List, Optional


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class RolloutPlan:
    name: str
    description: str
    start_budget: float
    escalation: float        # Monthly budget increase during scaling
    efficiency: float        # Monthly CPA improvement as account learns
    ramp_months: int         # Learning months before efficiency kicks in
    notes: List[str] = field(default_factory=list)


@dataclass
class MonthSnapshot:
    month: int
    spend: float
    cpa: float
    conversions: float
    revenue: float
    cumulative_spend: float
    cumulative_revenue: float
    roas_to_date: float


@dataclass
class Projection:
    plan: RolloutPlan
    snapshots: List[MonthSnapshot]
    break_even_month: Optional[int]


# ---------------------------------------------------------------------------
# Simulation engine (preserved: ramp factor then compounding improvement)
# ---------------------------------------------------------------------------

def simulate(plan: RolloutPlan, months: int, start_cpa: float, aov: float) -> Projection:
    snapshots: List[MonthSnapshot] = []
    cum_spend = 0.0
    cum_rev = 0.0
    break_even = None

    for m in range(1, months + 1):
        # Budget escalates each month past month 1 (scaling phase).
        spend = plan.start_budget * ((1.0 + plan.escalation) ** (m - 1))

        # CPA: during the ramp, the algorithm is still learning so CPA sits
        # above its floor; after the ramp, efficiency compounds it downward.
        if m <= plan.ramp_months:
            # Learning penalty: starts +30% and decays to the floor by ramp end.
            penalty = 1.30 - 0.30 * (m / plan.ramp_months)
            cpa = start_cpa * penalty
        else:
            past = m - plan.ramp_months
            cpa = start_cpa * ((1.0 - plan.efficiency) ** past)
        cpa = max(cpa, start_cpa * 0.55)  # efficiency floor

        conversions = spend / cpa if cpa > 0 else 0.0
        revenue = conversions * aov
        cum_spend += spend
        cum_rev += revenue
        roas = cum_rev / cum_spend if cum_spend > 0 else 0.0

        if break_even is None and cum_rev >= cum_spend:
            break_even = m

        snapshots.append(MonthSnapshot(
            month=m, spend=spend, cpa=cpa, conversions=conversions,
            revenue=revenue, cumulative_spend=cum_spend,
            cumulative_revenue=cum_rev, roas_to_date=roas,
        ))

    return Projection(plan=plan, snapshots=snapshots, break_even_month=break_even)


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------

def fmt_usd(n: float) -> str:
    if n >= 1_000_000:
        return f"${n/1_000_000:.2f}M"
    if n >= 1_000:
        return f"${n/1_000:.1f}K"
    return f"${n:.0f}"


def print_header(title: str) -> None:
    print("\n" + "=" * 76)
    print(f"  {title}")
    print("=" * 76)


def print_plan_detail(proj: Projection, aov: float) -> None:
    plan = proj.plan
    print_header(f"Rollout: {plan.name}")
    print(f"  {plan.description}")
    for note in plan.notes:
        print(f"    - {note}")
    print()
    print(f"  {'Mo':<4} {'Spend':>9} {'CPA':>8} {'Conv.':>8} {'Revenue':>10} {'ROAS':>7}")
    print("  " + "-" * 52)
    for s in proj.snapshots:
        print(
            f"  {s.month:<4} {fmt_usd(s.spend):>9} {fmt_usd(s.cpa):>8} "
            f"{s.conversions:>8.0f} {fmt_usd(s.revenue):>10} {s.roas_to_date:>6.2f}x"
        )
    final = proj.snapshots[-1]
    be = f"Month {proj.break_even_month}" if proj.break_even_month else "beyond horizon"
    print(f"\n  Cumulative spend:    {fmt_usd(final.cumulative_spend)}")
    print(f"  Cumulative revenue:  {fmt_usd(final.cumulative_revenue)}")
    print(f"  Cumulative ROAS:     {final.roas_to_date:.2f}x")
    print(f"  Break-even:          {be}")


def print_comparison(projections: List[Projection]) -> None:
    print_header("Rollout Pace Comparison")
    print(f"  {'Pace':<12} {'Final spend':>12} {'Final rev':>11} {'ROAS':>7} {'Break-even':>12}")
    print("  " + "-" * 58)
    for p in projections:
        f = p.snapshots[-1]
        be = f"Mo {p.break_even_month}" if p.break_even_month else "beyond"
        print(
            f"  {p.plan.name:<12} {fmt_usd(f.cumulative_spend):>12} "
            f"{fmt_usd(f.cumulative_revenue):>11} {f.roas_to_date:>6.2f}x {be:>12}"
        )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def build_plans(start_budget: float, escalation: float, efficiency: float, ramp: int) -> List[RolloutPlan]:
    return [
        RolloutPlan(
            "Steady", "Hold budget flat, let efficiency compound before scaling.",
            start_budget, escalation * 0.4, efficiency, ramp,
            ["Lowest risk. Best when cash is tight or CPA is unproven."],
        ),
        RolloutPlan(
            "Balanced", "Escalate budget moderately as CPA improves. Recommended.",
            start_budget, escalation, efficiency, ramp,
            ["Default rollout. Re-forecast monthly against actuals."],
        ),
        RolloutPlan(
            "Fast", "Escalate aggressively to capture volume quickly.",
            start_budget, escalation * 1.6, efficiency, max(1, ramp + 1),
            ["Higher early spend and a longer learning period.",
             "Use only with runway to absorb a delayed break-even."],
        ),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Project Google Ads conversions, spend, and revenue across a phased rollout."
    )
    parser.add_argument("--start-budget", type=float, default=20000.0, help="Month-1 spend (USD).")
    parser.add_argument("--months", type=int, default=6, help="Horizon to simulate.")
    parser.add_argument("--cpa", type=float, default=45.0, help="Starting blended CPA (USD).")
    parser.add_argument("--aov", type=float, default=150.0, help="Revenue per conversion (USD).")
    parser.add_argument("--escalation", type=float, default=0.15, help="Monthly budget increase rate.")
    parser.add_argument("--efficiency", type=float, default=0.06, help="Monthly CPA improvement rate.")
    parser.add_argument("--ramp-months", type=int, default=2, help="Learning months before steady efficiency.")
    parser.add_argument("--demo", action="store_true", help="Run with built-in sample inputs.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    args = parser.parse_args()

    if args.demo:
        args.start_budget, args.months, args.cpa, args.aov = 20000.0, 6, 45.0, 120.0
        args.escalation, args.efficiency, args.ramp_months = 0.15, 0.06, 2

    plans = build_plans(args.start_budget, args.escalation, args.efficiency, args.ramp_months)
    projections = [simulate(p, args.months, args.cpa, args.aov) for p in plans]

    if args.json:
        out = {
            "inputs": vars(args),
            "projections": [
                {
                    "plan": asdict(p.plan),
                    "break_even_month": p.break_even_month,
                    "snapshots": [asdict(s) for s in p.snapshots],
                }
                for p in projections
            ],
        }
        print(json.dumps(out, indent=2))
        return

    print_header("Google Ads Growth Simulator - Phased Rollout")
    print(f"  Start budget: {fmt_usd(args.start_budget)}/mo   Horizon: {args.months} months   "
          f"Start CPA: {fmt_usd(args.cpa)}   AOV: {fmt_usd(args.aov)}")
    for proj in projections:
        print_plan_detail(proj, args.aov)
    print_comparison(projections)
    print("\n  Note: efficiency and escalation rates are estimates. Validate against actuals after 30 days.\n")


if __name__ == "__main__":
    main()

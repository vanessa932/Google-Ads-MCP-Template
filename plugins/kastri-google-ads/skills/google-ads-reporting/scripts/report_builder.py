#!/usr/bin/env python3
"""
report_builder.py - Assemble a Google Ads client performance report.

Ingests campaign data (this period and prior period) and assembles the report
sections a client report or QBR needs: a KPI dashboard table
(This / Prior / Change / Target / Status), winners and losers, period-over-
period deltas, and a prioritized 2x2 impact/effort recommendation list.

Emits clean Markdown by default (ready to drop into a doc or a slide outline)
and structured JSON with --json.

Usage:
    python3 report_builder.py --demo
    python3 report_builder.py --demo --json
    python3 report_builder.py --data report.json
    python3 report_builder.py --data report.json --json

report.json shape:
{
  "client": "Acme Co",
  "period": "June 2026",
  "prior_period": "May 2026",
  "targets": {"roas": 4.0, "cpa": 45, "conversions": 600, "spend": 24000},
  "campaigns": [
    {"name": "Brand Search", "spend": 3200, "impressions": 95000,
     "clicks": 5200, "conversions": 280, "value": 22400,
     "prior": {"spend": 3000, "impressions": 90000, "clicks": 4800,
               "conversions": 250, "value": 19500}}
  ]
}
"""

import argparse
import json
import sys


def safe_div(n, d, default=0.0):
    return n / d if d else default


def derive(metrics):
    """Compute derived KPIs from raw totals."""
    spend = metrics.get("spend", 0.0)
    clicks = metrics.get("clicks", 0)
    impr = metrics.get("impressions", 0)
    conv = metrics.get("conversions", 0)
    value = metrics.get("value", 0.0)
    return {
        "spend": round(spend, 2),
        "impressions": impr,
        "clicks": clicks,
        "conversions": conv,
        "value": round(value, 2),
        "ctr": round(safe_div(clicks, impr) * 100, 2),
        "cpc": round(safe_div(spend, clicks), 2),
        "cvr": round(safe_div(conv, clicks) * 100, 2),
        "cpa": round(safe_div(spend, conv), 2),
        "roas": round(safe_div(value, spend), 2),
    }


def totals(campaigns, key=None):
    """Sum raw metric fields across campaigns (use 'prior' sub-dict if key set)."""
    agg = {"spend": 0.0, "impressions": 0, "clicks": 0, "conversions": 0, "value": 0.0}
    for c in campaigns:
        src = c.get(key, {}) if key else c
        for f in agg:
            agg[f] += src.get(f, 0) or 0
    return agg


def pct_change(now, prior):
    if prior == 0:
        return None
    return round((now - prior) / prior * 100, 1)


# Direction: True = higher is better, False = lower is better.
KPI_DIRECTION = {
    "spend": None,        # neutral - pacing, judged vs target
    "conversions": True,
    "value": True,
    "roas": True,
    "cpa": False,
    "cvr": True,
    "ctr": True,
    "cpc": False,
}

KPI_LABEL = {
    "spend": "Spend", "conversions": "Conversions", "value": "Conv. Value",
    "roas": "ROAS", "cpa": "CPA", "cvr": "Conv. Rate", "ctr": "CTR", "cpc": "CPC",
}


def status_for(metric, value, target, direction):
    """On track / At risk / Off track vs target."""
    if target is None:
        return "No target"
    if direction is True:   # higher better
        if value >= target:
            return "On track"
        return "At risk" if value >= target * 0.85 else "Off track"
    if direction is False:  # lower better (cost)
        if value <= target:
            return "On track"
        return "At risk" if value <= target * 1.15 else "Off track"
    # neutral (spend pacing): within +/-10% of target is on track
    if abs(value - target) <= target * 0.10:
        return "On track"
    return "At risk"


def build_kpi_dashboard(now, prior, targets):
    rows = []
    order = ["spend", "conversions", "value", "roas", "cpa", "cvr", "ctr", "cpc"]
    for k in order:
        nv = now[k]
        pv = prior[k]
        d = KPI_DIRECTION[k]
        tgt = targets.get(k)
        rows.append({
            "metric": KPI_LABEL[k],
            "this_period": nv,
            "prior_period": pv,
            "change_pct": pct_change(nv, pv),
            "target": tgt,
            "status": status_for(k, nv, tgt, d),
        })
    return rows


def winners_and_losers(campaigns):
    enriched = []
    for c in campaigns:
        now = derive(c)
        prior = derive(c.get("prior", {}))
        enriched.append({
            "name": c.get("name", "Unnamed"),
            "roas": now["roas"],
            "cpa": now["cpa"],
            "conversions": now["conversions"],
            "spend": now["spend"],
            "roas_change_pct": pct_change(now["roas"], prior["roas"]),
            "conv_change_pct": pct_change(now["conversions"], prior["conversions"]),
        })
    winners = sorted(enriched, key=lambda c: c["roas"], reverse=True)[:3]
    losers = sorted(enriched, key=lambda c: c["roas"])[:3]
    return enriched, winners, losers


def recommendations(now, prior, targets, enriched):
    """2x2 impact/effort recommendation list. Each rec: {text, impact, effort, quadrant}.

    Impact and effort are each strictly "High" or "Low" so every recommendation
    maps to exactly one cell of the 2x2 prioritization matrix.
    """
    recs = []

    def add(text, impact, effort):
        quad = {
            ("High", "Low"): "Do first",
            ("High", "High"): "Plan next sprint",
            ("Low", "Low"): "Do if time allows",
            ("Low", "High"): "Deprioritize",
        }[(impact, effort)]
        recs.append({"text": text, "impact": impact, "effort": effort, "quadrant": quad})

    roas_tgt = targets.get("roas")
    if roas_tgt and now["roas"] < roas_tgt:
        add(f"ROAS {now['roas']}x is below the {roas_tgt}x target - shift budget "
            "from weak campaigns to the top-ROAS winners.", "High", "Low")
    cpa_tgt = targets.get("cpa")
    if cpa_tgt and now["cpa"] > cpa_tgt:
        add(f"CPA ${now['cpa']} exceeds the ${cpa_tgt} target - tighten match types, "
            "add negatives, and improve landing-page experience.", "High", "High")

    # Winner scaling (low effort, high impact).
    top = max(enriched, key=lambda c: c["roas"]) if enriched else None
    if top and top["roas"] > (roas_tgt or 0):
        add(f"Scale {top['name']} (ROAS {top['roas']}x) - raise budget on the proven winner.",
            "High", "Low")

    # Loser fix.
    worst = min(enriched, key=lambda c: c["roas"]) if enriched else None
    if worst and worst["spend"] > 0 and worst["roas"] < (roas_tgt or 0):
        add(f"Restructure or pause {worst['name']} (ROAS {worst['roas']}x) - it is "
            "diluting portfolio efficiency.", "High", "Low")

    # CTR / creative.
    if now["ctr"] < 2.0:
        add(f"Blended CTR {now['ctr']}% is low - refresh RSA assets and Ad Strength "
            "on top-spend ad groups.", "Low", "Low")

    if not recs:
        add("Performance is on plan - keep testing ad copy and incrementally shift "
            "budget toward the highest-ROAS campaigns.", "Low", "Low")
    return recs


def build_report(data):
    campaigns = data.get("campaigns", [])
    targets = data.get("targets", {})
    now = derive(totals(campaigns))
    prior = derive(totals(campaigns, key="prior"))
    dashboard = build_kpi_dashboard(now, prior, targets)
    enriched, winners, losers = winners_and_losers(campaigns)
    recs = recommendations(now, prior, targets, enriched)
    return {
        "client": data.get("client", "Client"),
        "period": data.get("period", "This Period"),
        "prior_period": data.get("prior_period", "Prior Period"),
        "totals_this_period": now,
        "totals_prior_period": prior,
        "kpi_dashboard": dashboard,
        "winners": winners,
        "losers": losers,
        "recommendations": recs,
    }


def fmt_num(v):
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:,.2f}"
    return f"{v:,}"


def fmt_change(v):
    if v is None:
        return "-"
    sign = "+" if v >= 0 else ""
    return f"{sign}{v}%"


def to_markdown(r):
    lines = []
    lines.append(f"# Google Ads Performance Report - {r['client']}")
    lines.append(f"_{r['period']} vs {r['prior_period']}_\n")

    # Executive summary.
    t = r["totals_this_period"]
    lines.append("## Executive Summary\n")
    lines.append(f"Spend was ${t['spend']:,.0f} driving {t['conversions']:,} conversions "
                 f"at {t['roas']}x ROAS and ${t['cpa']:,.0f} CPA. "
                 f"Top performer: {r['winners'][0]['name'] if r['winners'] else 'n/a'}. "
                 f"Needs attention: {r['losers'][0]['name'] if r['losers'] else 'n/a'}.\n")

    # KPI dashboard.
    lines.append("## Key Metrics Dashboard\n")
    lines.append("| Metric | This Period | Prior Period | Change | Target | Status |")
    lines.append("|---|---|---|---|---|---|")
    for row in r["kpi_dashboard"]:
        lines.append(f"| {row['metric']} | {fmt_num(row['this_period'])} | "
                     f"{fmt_num(row['prior_period'])} | {fmt_change(row['change_pct'])} | "
                     f"{fmt_num(row['target'])} | {row['status']} |")
    lines.append("")

    # Winners.
    lines.append("## What Worked (Top Campaigns by ROAS)\n")
    for w in r["winners"]:
        lines.append(f"- **{w['name']}** - ROAS {w['roas']}x, {w['conversions']:,} conv., "
                     f"${w['spend']:,.0f} spend (ROAS {fmt_change(w['roas_change_pct'])} PoP).")
    lines.append("")

    # Losers.
    lines.append("## What Needs Improvement (Bottom Campaigns by ROAS)\n")
    for w in r["losers"]:
        lines.append(f"- **{w['name']}** - ROAS {w['roas']}x, ${w['spend']:,.0f} spend, "
                     f"CPA ${w['cpa']:,.0f}.")
    lines.append("")

    # Recommendations 2x2.
    lines.append("## Recommendations (Impact / Effort)\n")
    lines.append("| Recommendation | Impact | Effort | Action |")
    lines.append("|---|---|---|---|")
    for rec in r["recommendations"]:
        lines.append(f"| {rec['text']} | {rec['impact']} | {rec['effort']} | {rec['quadrant']} |")
    lines.append("")
    return "\n".join(lines)


DEMO_DATA = {
    "client": "Acme Co",
    "period": "June 2026",
    "prior_period": "May 2026",
    "targets": {"roas": 4.0, "cpa": 45, "conversions": 600, "spend": 24000},
    "campaigns": [
        {"name": "Brand Search", "spend": 3200, "impressions": 95000,
         "clicks": 5200, "conversions": 280, "value": 22400,
         "prior": {"spend": 3000, "impressions": 90000, "clicks": 4800,
                   "conversions": 250, "value": 19500}},
        {"name": "Non-Brand Search", "spend": 9800, "impressions": 410000,
         "clicks": 9100, "conversions": 220, "value": 31300,
         "prior": {"spend": 9200, "impressions": 380000, "clicks": 8400,
                   "conversions": 235, "value": 33100}},
        {"name": "Shopping", "spend": 6400, "impressions": 720000,
         "clicks": 6800, "conversions": 95, "value": 14800,
         "prior": {"spend": 6000, "impressions": 690000, "clicks": 6300,
                   "conversions": 88, "value": 13200}},
        {"name": "Display Prospecting", "spend": 4100, "impressions": 2100000,
         "clicks": 5200, "conversions": 26, "value": 3900,
         "prior": {"spend": 3800, "impressions": 1950000, "clicks": 4900,
                   "conversions": 30, "value": 4600}},
    ],
}


def main():
    p = argparse.ArgumentParser(
        description="Assemble a Google Ads client performance report (Markdown + JSON).")
    p.add_argument("--data", help="Path to report-data JSON")
    p.add_argument("--demo", action="store_true", help="Run with built-in sample data")
    p.add_argument("--json", action="store_true", help="Output as JSON instead of Markdown")
    args = p.parse_args()

    if args.data:
        with open(args.data) as f:
            data = json.load(f)
    else:
        data = DEMO_DATA

    report = build_report(data)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(to_markdown(report))


if __name__ == "__main__":
    main()

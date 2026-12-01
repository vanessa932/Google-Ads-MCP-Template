#!/usr/bin/env python3
"""
deck_outline_builder.py - Build a client-ready Google Ads deck outline.

From engagement inputs (client, objective, budget, current results, proposed
plan) this produces a structured, ordered slide outline that a slide generator
(e.g. a PptxGenJS renderer) can consume. Each slide carries a title, a
slide-type, the key data points, a one-line narrative, and the ask, following
the Headline -> Data -> Narrative -> Ask formula.

Two modes:
  - "proposal": pitch a new or expanded engagement (problem -> plan -> ask).
  - "qbr":      review a period using the 4-act arc (where we said we'd be ->
                where we are -> why the gap -> what next).

Outputs structured JSON (for the renderer) by default, or a readable Markdown
outline with --markdown.

Usage:
  python3 deck_outline_builder.py --demo
  python3 deck_outline_builder.py --demo --markdown
  python3 deck_outline_builder.py --data engagement.json --mode qbr --json

engagement.json shape:
{
  "client": "Acme Co",
  "objective": "Grow qualified leads at or below a $45 CPA",
  "budget": "24000/month",
  "currency": "USD",
  "current_results": {"spend": 23500, "conversions": 621, "roas": 3.08,
                      "cpa": 38, "period": "Q2 2026"},
  "targets": {"roas": 4.0, "cpa": 45, "conversions": 600},
  "proposed_plan": [
    "Reallocate budget from Display to Search winners",
    "Launch Performance Max with themed asset groups",
    "Enable Enhanced Conversions and data-driven attribution"
  ],
  "ask": "Approve a $5k/month budget increase on Search"
}
"""

import argparse
import json


def _fmt_money(v, currency="USD"):
    if v is None:
        return None
    sym = {"USD": "$", "EUR": "EUR ", "GBP": "GBP ", "CHF": "CHF "}.get(currency, "")
    try:
        return f"{sym}{float(v):,.0f}"
    except (TypeError, ValueError):
        return str(v)


def _slide(n, title, slide_type, data_points, narrative, ask=None):
    return {
        "n": n,
        "title": title,
        "slide_type": slide_type,
        "data_points": data_points,
        "narrative": narrative,
        "ask": ask,
    }


def build_proposal(d):
    client = d.get("client", "Client")
    currency = d.get("currency", "USD")
    obj = d.get("objective", "Grow profitable conversions from Google Ads")
    budget = d.get("budget", "TBD")
    cur = d.get("current_results", {})
    plan = d.get("proposed_plan", []) or ["Restructure account", "Fix tracking", "Scale winners"]
    ask = d.get("ask", "Approve the proposed plan and budget")
    slides = []
    slides.append(_slide(1, f"{client}: Google Ads Growth Proposal", "title",
        [f"Prepared for {client}", "Google Ads engagement"],
        "Set the frame: who this is for and the single outcome we are after.",
        None))
    slides.append(_slide(2, "The Objective", "statement",
        [obj, f"Budget: {budget}"],
        "State the business goal in the client's terms before any tactics.",
        None))
    slides.append(_slide(3, "Where You Are Today", "kpi_dashboard",
        [f"Spend: {_fmt_money(cur.get('spend'), currency)}",
         f"Conversions: {cur.get('conversions', 'n/a')}",
         f"ROAS: {cur.get('roas', 'n/a')}x",
         f"CPA: {_fmt_money(cur.get('cpa'), currency)}"],
        "Honest baseline. This is the starting line the plan moves from.",
        None))
    slides.append(_slide(4, "The Opportunity / Gaps", "two_column",
        ["Wasted spend on low-intent terms", "Tracking and attribution gaps",
         "Untapped Search Impression Share", "Weak landing-page experience"],
        "Name the specific gaps between today and the objective - these are the "
        "levers the plan pulls.",
        None))
    slides.append(_slide(5, "The Plan", "numbered_steps",
        plan,
        "The ordered set of moves, each tied to a gap on the previous slide.",
        None))
    slides.append(_slide(6, "Projected Impact", "chart_bar",
        [f"Target ROAS: {d.get('targets', {}).get('roas', 'TBD')}x",
         f"Target CPA: {_fmt_money(d.get('targets', {}).get('cpa'), currency)}",
         f"Target conversions: {d.get('targets', {}).get('conversions', 'TBD')}"],
        "Show the before-vs-after so the client can see the return on the spend.",
        None))
    slides.append(_slide(7, "Timeline and Milestones", "timeline",
        ["Weeks 1-2: tracking + restructure", "Weeks 3-6: launch + optimize",
         "Weeks 7-12: scale winners"],
        "Make the plan feel real and time-bound; reduce execution risk.",
        None))
    slides.append(_slide(8, "Investment and the Ask", "statement",
        [f"Budget: {budget}", f"Management scope: {d.get('scope', 'full account')}"],
        "Close on the specific decision you need from the client.",
        ask))
    return slides


def build_qbr(d):
    client = d.get("client", "Client")
    currency = d.get("currency", "USD")
    cur = d.get("current_results", {})
    period = cur.get("period", "This Period")
    tgt = d.get("targets", {})
    plan = d.get("proposed_plan", []) or ["Scale top-ROAS campaigns",
                                          "Fix the weakest funnel step"]
    ask = d.get("ask", "Approve next-quarter budget and priorities")

    def status(metric, value, target, higher_better=True):
        if value is None or target is None:
            return "n/a"
        if higher_better:
            return "On track" if value >= target else "Below target"
        return "On track" if value <= target else "Above target"

    slides = []
    slides.append(_slide(1, f"{client}: Quarterly Business Review - {period}", "title",
        [f"{client} Google Ads", period],
        "Frame the review. The client should know the headline by slide 3.",
        None))
    slides.append(_slide(2, "Executive Summary", "statement",
        [f"Spend {_fmt_money(cur.get('spend'), currency)}, "
         f"{cur.get('conversions', 'n/a')} conversions at {cur.get('roas', 'n/a')}x ROAS",
         "One win and one concern, stated up front"],
        "Three sentences: state of the account, the biggest thing this quarter, "
        "where we go next.",
        None))
    slides.append(_slide(3, "Where We Said We'd Be (Act 1)", "kpi_dashboard",
        [f"Target ROAS: {tgt.get('roas', 'n/a')}x",
         f"Target CPA: {_fmt_money(tgt.get('cpa'), currency)}",
         f"Target conversions: {tgt.get('conversions', 'n/a')}"],
        "Restate last quarter's commitments to anchor the comparison.",
        None))
    slides.append(_slide(4, "Where We Are (Act 2)", "kpi_dashboard",
        [f"ROAS: {cur.get('roas', 'n/a')}x ({status('roas', cur.get('roas'), tgt.get('roas'))})",
         f"CPA: {_fmt_money(cur.get('cpa'), currency)} "
         f"({status('cpa', cur.get('cpa'), tgt.get('cpa'), higher_better=False)})",
         f"Conversions: {cur.get('conversions', 'n/a')} "
         f"({status('conv', cur.get('conversions'), tgt.get('conversions'))})"],
        "The honest result against each target. No spin; lead with any miss.",
        None))
    slides.append(_slide(5, "What Worked / What Didn't", "two_column",
        ["Winners: top campaigns by ROAS", "Losers: bottom campaigns by ROAS"],
        "Concrete campaign-level evidence behind the headline numbers.",
        None))
    slides.append(_slide(6, "Why the Gap (Act 3)", "statement",
        ["One real cause per variance", "e.g. non-brand CPCs rose, new competitor"],
        "Own the cause in specifics, not 'market conditions'. One cause per miss.",
        None))
    slides.append(_slide(7, "What We're Doing Next (Act 4)", "numbered_steps",
        plan,
        "Specific, dated actions that close the gap - the heart of the QBR.",
        None))
    slides.append(_slide(8, "Next-Quarter Plan and the Ask", "statement",
        [f"Target ROAS: {tgt.get('roas', 'n/a')}x next quarter",
         "Ranked priorities with owners and dates"],
        "End on the specific decision you need from the client.",
        ask))
    return slides


def build_outline(d, mode):
    slides = build_qbr(d) if mode == "qbr" else build_proposal(d)
    return {
        "client": d.get("client", "Client"),
        "mode": mode,
        "slide_count": len(slides),
        "design_notes": {
            "palette": "Pick one content-informed palette; one dominant color, "
                       "one accent. Do not default to generic blue.",
            "layout": "Every slide needs a visual (chart, table, icon, or shape). "
                      "No text-only slides. No accent lines under titles.",
            "narrative": "Each slide follows Headline -> Data -> Narrative -> Ask.",
        },
        "slides": slides,
    }


def to_markdown(o):
    lines = [f"# {o['client']} - {o['mode'].upper()} Deck Outline",
             f"_{o['slide_count']} slides_\n"]
    for s in o["slides"]:
        lines.append(f"## Slide {s['n']}: {s['title']}")
        lines.append(f"- **Type:** {s['slide_type']}")
        lines.append("- **Key data points:**")
        for dp in s["data_points"]:
            lines.append(f"    - {dp}")
        lines.append(f"- **Narrative:** {s['narrative']}")
        if s["ask"]:
            lines.append(f"- **Ask:** {s['ask']}")
        lines.append("")
    lines.append("## Design notes")
    for k, v in o["design_notes"].items():
        lines.append(f"- **{k}:** {v}")
    return "\n".join(lines)


DEMO_DATA = {
    "client": "Acme Co",
    "objective": "Grow qualified leads at or below a $45 CPA",
    "budget": "24000/month",
    "currency": "USD",
    "current_results": {"spend": 23500, "conversions": 621, "roas": 3.08,
                        "cpa": 38, "period": "Q2 2026"},
    "targets": {"roas": 4.0, "cpa": 45, "conversions": 600},
    "proposed_plan": [
        "Reallocate budget from Display prospecting to Search winners",
        "Launch Performance Max with themed asset groups and audience signals",
        "Enable Enhanced Conversions and switch to data-driven attribution",
        "Rebuild the two lowest-Quality-Score landing pages for message match",
    ],
    "ask": "Approve a $5k/month budget increase on Brand and Non-Brand Search",
}


def main():
    p = argparse.ArgumentParser(
        description="Build a Google Ads proposal or QBR deck outline (JSON + Markdown).")
    p.add_argument("--data", help="Path to engagement-data JSON")
    p.add_argument("--mode", choices=["proposal", "qbr"], default="proposal",
                   help="Deck mode (default: proposal)")
    p.add_argument("--demo", action="store_true", help="Run with built-in sample data")
    p.add_argument("--markdown", action="store_true", help="Output Markdown outline")
    p.add_argument("--json", action="store_true",
                   help="Output JSON (default; explicit flag for clarity)")
    args = p.parse_args()

    if args.data:
        with open(args.data) as f:
            data = json.load(f)
    else:
        if not (args.json or args.markdown):
            pass
        data = DEMO_DATA

    outline = build_outline(data, args.mode)

    if args.markdown:
        print(to_markdown(outline))
    else:
        print(json.dumps(outline, indent=2))


if __name__ == "__main__":
    main()

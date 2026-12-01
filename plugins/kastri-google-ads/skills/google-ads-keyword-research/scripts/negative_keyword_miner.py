#!/usr/bin/env python3
"""
negative_keyword_miner.py -- Find wasted spend in a search-terms report and
recommend negative keywords.

Ingests a Google Ads search-terms report (CSV or JSON with fields: term,
clicks, cost, conversions) and runs an n-gram waste analysis. It surfaces:
  - Individual search terms with spend and zero conversions above a threshold
  - Recurring n-grams (1-3 words) that accumulate spend across many zero-
    conversion terms -- the high-leverage negatives
  - A recommended match type and list level (ad group / campaign / account)
    for each negative

Logic, not magic: a term with real cost and zero conversions is wasting money;
an n-gram that appears across many such terms is wasting it systemically and is
the better negative because one entry blocks many future variants.

Usage:
    python3 negative_keyword_miner.py --demo
    python3 negative_keyword_miner.py --demo --json
    python3 negative_keyword_miner.py --input search_terms.csv --min-cost 10
    python3 negative_keyword_miner.py --input search_terms.json --min-clicks 5

CSV header (case-insensitive): term, clicks, cost, conversions
JSON: [{"term": "...", "clicks": 5, "cost": 12.0, "conversions": 0}, ...]
"""

import argparse
import csv
import json
import re
import sys
from collections import defaultdict


STOPWORDS = {"the", "a", "an", "for", "to", "of", "and", "or", "in", "on",
             "with", "my", "is", "how", "do", "i", "near"}


# ---------------------------------------------------------------------------
# Input parsing
# ---------------------------------------------------------------------------

def _num(v, default=0.0):
    if v is None:
        return default
    try:
        return float(str(v).replace(",", "").replace("$", "").strip() or default)
    except ValueError:
        return default


def load_rows(path):
    with open(path) as f:
        head = f.read(1)
        f.seek(0)
        if head == "[":
            data = json.load(f)
        else:
            reader = csv.DictReader(f)
            data = list(reader)
    rows = []
    for d in data:
        # normalize keys to lower
        d = {(k or "").strip().lower(): v for k, v in d.items()}
        term = (d.get("term") or d.get("search term") or d.get("search_term") or "").strip()
        if not term:
            continue
        rows.append({
            "term": term,
            "clicks": _num(d.get("clicks")),
            "cost": _num(d.get("cost")),
            "conversions": _num(d.get("conversions")),
        })
    return rows


# ---------------------------------------------------------------------------
# N-gram waste analysis
# ---------------------------------------------------------------------------

def ngrams(term, n):
    toks = [t for t in re.findall(r"[a-z0-9']+", term.lower())]
    return [" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)]


def analyze(rows, min_cost, min_clicks):
    total_cost = sum(r["cost"] for r in rows)
    total_conv = sum(r["conversions"] for r in rows)

    # 1) Term-level negatives: spend, zero conversions, over threshold
    term_negatives = []
    for r in rows:
        if r["conversions"] == 0 and (r["cost"] >= min_cost or r["clicks"] >= min_clicks):
            term_negatives.append({
                "term": r["term"],
                "clicks": r["clicks"],
                "cost": round(r["cost"], 2),
                "match_type": "exact",  # block the precise wasteful query
                "level": "ad group",
            })

    # 2) N-gram negatives: aggregate waste across zero-conversion terms
    zero_rows = [r for r in rows if r["conversions"] == 0]
    converting_ngrams = set()
    for r in rows:
        if r["conversions"] > 0:
            for n in (1, 2, 3):
                for g in ngrams(r["term"], n):
                    converting_ngrams.add(g)

    ngram_cost = defaultdict(float)
    ngram_clicks = defaultdict(float)
    ngram_terms = defaultdict(set)
    for r in zero_rows:
        for n in (1, 2, 3):
            for g in ngrams(r["term"], n):
                if g in STOPWORDS:
                    continue
                ngram_cost[g] += r["cost"]
                ngram_clicks[g] += r["clicks"]
                ngram_terms[g].add(r["term"])

    ngram_negatives = []
    for g, cost in ngram_cost.items():
        # require systemic waste (appears in 2+ terms) and never present in a
        # converting term, with cost over threshold
        if (len(ngram_terms[g]) >= 2 and g not in converting_ngrams
                and cost >= min_cost):
            # phrase match for multi-word, broad for single token; list level
            # scales with how widespread the waste is
            words = len(g.split())
            level = "account" if len(ngram_terms[g]) >= 4 else "campaign"
            ngram_negatives.append({
                "ngram": g,
                "appears_in_terms": len(ngram_terms[g]),
                "clicks": round(ngram_clicks[g], 2),
                "cost": round(cost, 2),
                "match_type": "phrase" if words >= 2 else "broad",
                "level": level,
            })
    ngram_negatives.sort(key=lambda x: -x["cost"])

    wasted = sum(t["cost"] for t in term_negatives)
    return {
        "summary": {
            "rows": len(rows),
            "total_cost": round(total_cost, 2),
            "total_conversions": round(total_conv, 2),
            "wasted_cost_zero_conv": round(wasted, 2),
            "waste_pct": round((wasted / total_cost * 100) if total_cost else 0, 1),
            "min_cost": min_cost,
            "min_clicks": min_clicks,
        },
        "ngram_negatives": ngram_negatives,
        "term_negatives": sorted(term_negatives, key=lambda x: -x["cost"]),
    }


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render_markdown(res):
    s = res["summary"]
    L = []
    L.append("# Negative Keyword Recommendations")
    L.append("")
    L.append(f"Analyzed {s['rows']} search terms. Total cost {s['total_cost']}, "
             f"conversions {s['total_conversions']}.")
    L.append(f"Wasted spend on zero-conversion terms (over threshold): "
             f"{s['wasted_cost_zero_conv']} ({s['waste_pct']}% of total).")
    L.append("")
    L.append("## Recommended n-gram negatives (highest leverage)")
    L.append("")
    L.append("These recurring patterns waste spend across multiple terms. One "
             "negative blocks many future variants.")
    L.append("")
    L.append("| N-gram | Terms | Clicks | Cost | Match type | List level |")
    L.append("|---|---|---|---|---|---|")
    for n in res["ngram_negatives"]:
        L.append(f"| {n['ngram']} | {n['appears_in_terms']} | {n['clicks']} | "
                 f"{n['cost']} | {n['match_type']} | {n['level']} |")
    if not res["ngram_negatives"]:
        L.append("| (none over threshold) | | | | | |")
    L.append("")
    L.append("## Term-level negatives")
    L.append("")
    L.append("| Search term | Clicks | Cost | Match type | List level |")
    L.append("|---|---|---|---|---|")
    for t in res["term_negatives"]:
        L.append(f"| {t['term']} | {t['clicks']} | {t['cost']} | "
                 f"{t['match_type']} | {t['level']} |")
    if not res["term_negatives"]:
        L.append("| (none over threshold) | | | | |")
    L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# Demo data
# ---------------------------------------------------------------------------

DEMO_ROWS = [
    {"term": "crm software pricing",        "clicks": 40, "cost": 120.0, "conversions": 6},
    {"term": "free crm software",           "clicks": 30, "cost": 60.0,  "conversions": 0},
    {"term": "free crm tool",               "clicks": 22, "cost": 41.0,  "conversions": 0},
    {"term": "crm software jobs",           "clicks": 18, "cost": 33.0,  "conversions": 0},
    {"term": "crm software developer jobs", "clicks": 12, "cost": 25.0,  "conversions": 0},
    {"term": "crm software salary",         "clicks": 9,  "cost": 14.0,  "conversions": 0},
    {"term": "what is crm software",        "clicks": 25, "cost": 30.0,  "conversions": 0},
    {"term": "best crm software",           "clicks": 50, "cost": 150.0, "conversions": 8},
    {"term": "crm software for nonprofits", "clicks": 8,  "cost": 18.0,  "conversions": 1},
    {"term": "crm software crack",          "clicks": 6,  "cost": 11.0,  "conversions": 0},
    {"term": "crm software torrent",        "clicks": 5,  "cost": 9.0,   "conversions": 0},
    {"term": "cheap crm",                   "clicks": 14, "cost": 22.0,  "conversions": 0},
]


def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", default=None, help="Search-terms report (CSV or JSON)")
    p.add_argument("--min-cost", type=float, default=10.0,
                   help="Min cost for a zero-conversion term/n-gram to be flagged")
    p.add_argument("--min-clicks", type=float, default=10.0,
                   help="Min clicks for a zero-conversion term to be flagged")
    p.add_argument("--demo", action="store_true", help="Run on built-in sample data")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    return p.parse_args()


def main():
    args = parse_args()
    if args.input:
        rows = load_rows(args.input)
    else:
        if not args.demo:
            print("DEMO MODE -- pass --input to analyze a real report.\n", file=sys.stderr)
        rows = DEMO_ROWS
    res = analyze(rows, args.min_cost, args.min_clicks)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(render_markdown(res))


if __name__ == "__main__":
    main()

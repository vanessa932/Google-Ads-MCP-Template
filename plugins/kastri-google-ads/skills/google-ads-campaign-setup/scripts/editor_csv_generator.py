#!/usr/bin/env python3
"""
Google Ads Editor CSV Generator
-------------------------------
Takes a campaign structure JSON (campaigns -> ad groups -> keywords + RSAs) and
emits a Google Ads Editor compatible bulk-import CSV. The CSV is a single flat
table: every row shares the same columns and unused cells are left blank, which
is exactly how Google Ads Editor expects an import file. Editor distinguishes
row types by which columns are populated.

Real Google Ads Editor column headers used here:
    Campaign, Campaign Type, Campaign Daily Budget, Bid Strategy Type,
    Ad Group, Max CPC, Keyword, Criterion Type, Ad type,
    Headline 1..15, Description 1..4, Path 1, Path 2, Final URL, Status

Notes on the headers:
    - "Criterion Type" is Editor's column for keyword match type. Accepted
      values: Exact, Phrase, Broad, Negative Exact, Negative Phrase, Negative Broad.
    - Negative keywords are ordinary keyword rows with a Negative * criterion type.
    - A Responsive search ad row sets Ad type = "Responsive search ad" and fills
      the Headline/Description/Path/Final URL columns.

Usage:
    python3 editor_csv_generator.py --demo                 # writes a small sample CSV to stdout
    python3 editor_csv_generator.py --file structure.json  # full CSV from a structure
    python3 editor_csv_generator.py --file structure.json --json   # also emit row objects as JSON

The structure JSON is the output of campaign_structure_builder.py, optionally
with an "rsas" list per ad group:
    ad_group["rsas"] = [{"headlines": [...], "descriptions": [...],
                          "path1": "...", "path2": "...", "final_url": "..."}]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from typing import Dict, List


# The full column set, in import order. All rows carry every column.
COLUMNS: List[str] = (
    ["Campaign", "Campaign Type", "Campaign Daily Budget", "Bid Strategy Type",
     "Ad Group", "Max CPC", "Keyword", "Criterion Type", "Ad type"]
    + [f"Headline {i}" for i in range(1, 16)]
    + [f"Description {i}" for i in range(1, 5)]
    + ["Path 1", "Path 2", "Final URL", "Status"]
)


def blank_row() -> Dict[str, str]:
    return {col: "" for col in COLUMNS}


def rows_from_structure(structure: Dict) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []

    # Campaign-level negative list, if present, applied as campaign negatives on
    # the non-brand campaign (Editor reads negatives as keyword rows).
    neg_list = structure.get("campaign_negative_list")

    for camp in structure.get("campaigns", []):
        cname = camp["name"]
        ctype = camp.get("type", "Search")
        daily = camp.get("daily_budget", "")
        bid = camp.get("bid_strategy", "")

        # 1) Campaign row.
        r = blank_row()
        r["Campaign"] = cname
        r["Campaign Type"] = ctype
        r["Campaign Daily Budget"] = f"{daily}" if daily != "" else ""
        r["Bid Strategy Type"] = bid
        r["Status"] = "Enabled"
        rows.append(r)

        # Apply the universal negatives to non-brand search campaigns.
        if neg_list and "NonBrand" in cname:
            for term in neg_list.get("keywords", []):
                r = blank_row()
                r["Campaign"] = cname
                r["Keyword"] = term
                r["Criterion Type"] = "Negative Broad"
                r["Status"] = "Enabled"
                rows.append(r)

        for ag in camp.get("ad_groups", []):
            agname = ag["name"]

            # 2) Ad group row.
            r = blank_row()
            r["Campaign"] = cname
            r["Ad Group"] = agname
            r["Max CPC"] = str(ag.get("max_cpc", ""))
            r["Status"] = "Enabled"
            rows.append(r)

            # 3) Keyword rows.
            for kw in ag.get("keywords", []):
                r = blank_row()
                r["Campaign"] = cname
                r["Ad Group"] = agname
                r["Keyword"] = kw["text"]
                r["Criterion Type"] = kw.get("match_type", "Phrase")
                r["Status"] = "Enabled"
                rows.append(r)

            # 4) Ad-group-level negative rows.
            for term in ag.get("negatives", []):
                r = blank_row()
                r["Campaign"] = cname
                r["Ad Group"] = agname
                r["Keyword"] = term
                r["Criterion Type"] = "Negative Exact"
                r["Status"] = "Enabled"
                rows.append(r)

            # 5) Responsive search ad rows.
            for rsa in ag.get("rsas", []):
                r = blank_row()
                r["Campaign"] = cname
                r["Ad Group"] = agname
                r["Ad type"] = "Responsive search ad"
                for i, h in enumerate(rsa.get("headlines", [])[:15], start=1):
                    r[f"Headline {i}"] = h
                for i, d in enumerate(rsa.get("descriptions", [])[:4], start=1):
                    r[f"Description {i}"] = d
                r["Path 1"] = rsa.get("path1", "")
                r["Path 2"] = rsa.get("path2", "")
                r["Final URL"] = rsa.get("final_url", "")
                r["Status"] = "Enabled"
                rows.append(r)

    return rows


def write_csv(rows: List[Dict[str, str]], out) -> None:
    writer = csv.DictWriter(out, fieldnames=COLUMNS)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)


DEMO_STRUCTURE: Dict = {
    "campaign_negative_list": {
        "name": "Universal Negatives",
        "keywords": ["free", "jobs", "cheap", "reviews"],
    },
    "campaigns": [
        {
            "name": "GOOG_Search_Brand_US",
            "type": "Search",
            "daily_budget": 60,
            "bid_strategy": "Maximize Conversions",
            "ad_groups": [
                {
                    "name": "Acme_Core",
                    "keywords": [
                        {"text": "acme", "match_type": "Exact"},
                        {"text": "acme software", "match_type": "Phrase"},
                    ],
                    "negatives": [],
                    "rsas": [
                        {
                            "headlines": [
                                "Acme Project Management", "Plan Work in One Place",
                                "Trusted by 5,000 Teams", "Start Free Today",
                            ],
                            "descriptions": [
                                "Run projects, track tasks, and ship on time with Acme. Start free.",
                                "One workspace for your whole team. No credit card required.",
                            ],
                            "path1": "project", "path2": "free",
                            "final_url": "https://www.acme.com/",
                        }
                    ],
                }
            ],
        },
        {
            "name": "GOOG_Search_NonBrand_US",
            "type": "Search",
            "daily_budget": 440,
            "bid_strategy": "Maximize Conversions",
            "ad_groups": [
                {
                    "name": "ProjectManagement",
                    "keywords": [
                        {"text": "project management software", "match_type": "Phrase"},
                        {"text": "project management software", "match_type": "Exact"},
                    ],
                    "negatives": [],
                    "rsas": [
                        {
                            "headlines": [
                                "Project Management Software", "Save 8 Hours a Week",
                                "Plan, Track, and Ship Faster", "Free 14-Day Trial",
                            ],
                            "descriptions": [
                                "The project management tool teams actually use. Start your free trial.",
                                "Connect your tools and run every project from one workspace. No code.",
                            ],
                            "path1": "pm", "path2": "trial",
                            "final_url": "https://www.acme.com/project-management",
                        }
                    ],
                }
            ],
        },
    ],
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a Google Ads Editor compatible bulk-import CSV from a structure JSON."
    )
    parser.add_argument("--file", help="Structure JSON (output of campaign_structure_builder.py).")
    parser.add_argument("--demo", action="store_true", help="Write a small sample CSV to stdout.")
    parser.add_argument("--json", action="store_true", help="Also emit the row objects as JSON.")
    args = parser.parse_args()

    if args.file:
        with open(args.file) as f:
            structure = json.load(f)
    elif args.demo or not sys.stdin.isatty():
        if args.demo:
            structure = DEMO_STRUCTURE
        else:
            structure = json.load(sys.stdin)
    else:
        structure = DEMO_STRUCTURE

    rows = rows_from_structure(structure)

    if args.json:
        print(json.dumps({"columns": COLUMNS, "rows": rows}, indent=2))
        return

    buf = io.StringIO()
    write_csv(rows, buf)
    sys.stdout.write(buf.getvalue())


if __name__ == "__main__":
    main()

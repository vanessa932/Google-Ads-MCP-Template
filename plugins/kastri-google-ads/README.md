# Google Ads Skills

An installable suite of Agent Skills that turn Claude Code into a full Google Ads operator: research and planning, build and launch, optimization and measurement, and client-ready deliverables. Every skill ships dependency-free Python tools (standard library only) and works on a CSV or Google Sheets export today, with an optional upgrade path to the Google Ads API, GA4, Search Console, and BigQuery.

## Install

Clone the repository, then add it as a Claude Code plugin marketplace:

```
git clone https://github.com/kastriasani/google-ads-skills.git
cd google-ads-skills
```

In Claude Code:

```
/plugin marketplace add ./google-ads-skills
/plugin install google-ads@google-ads-skills
```

Skills are then available as `google-ads:<skill>` and trigger automatically when their topic comes up. You can also copy any `skills/google-ads-*/` folder into `~/.claude/skills/` to use it without the plugin, or run any script directly: `python3 skills/google-ads-forecast/scripts/budget_forecaster.py --demo`.

## Skill catalog

| Category | Skill | What it produces |
| --- | --- | --- |
| Research & Planning | `google-ads-research` | Market and advertiser research brief |
| Research & Planning | `google-ads-keyword-research` | Keyword set, match types, negatives, ad-group themes |
| Research & Planning | `google-ads-competitor-intel` | Conquesting keywords and a competitor battlecard |
| Research & Planning | `google-ads-media-plan` | Quarterly media plan and budget allocation |
| Research & Planning | `google-ads-roast` | Five-persona council that stress-tests a plan before spend |
| Build & Launch | `google-ads-campaign-setup` | Account structure and Editor bulk-upload CSV |
| Build & Launch | `google-ads-ad-copy` | RSA and Performance Max copy with Ad Strength check |
| Build & Launch | `google-ads-funnel` | Landing-page CRO and conversion-tracking audit |
| Optimize & Measure | `google-ads-forecast` | Budget and results forecast with scenarios |
| Optimize & Measure | `google-ads-bidding` | Bid-strategy recommendation and guardrails |
| Optimize & Measure | `google-ads-reporting` | Performance report and QBR |
| Optimize & Measure | `google-ads-audit` | Weighted account-health audit |
| Optimize & Measure | `google-ads-ab-testing` | Experiment design and significance |
| Deliverables | `google-ads-presentation` | Client proposal and pitch deck |

## Visual dashboard

Open `dashboard/index.html` in a browser for a premium catalog of every skill, with a live visual example of each skill's output. Regenerate it after editing skills:

```
python3 showcase/build.py
```

## Data sources

Each skill runs standalone on pasted data or a CSV. To supercharge, connect any of: Google Ads API, GA4 Data API, Search Console, Google Sheets, or BigQuery (Google Ads Data Transfer). The included Python tools are stdlib-only and take JSON in and out, so one Google Ads API to JSON adapter lights up every calculator.

## Contributing

Issues and pull requests are welcome. New skills should follow the Agent Skills
spec (https://agentskills.io): a `SKILL.md` with a `name` matching the directory
and a trigger-rich `description`, stdlib-only scripts with `--demo` and `--json`,
and detail pushed into `references/`. Run `python3 showcase/validate_skills.py`
before opening a PR, and `python3 showcase/build.py` to refresh the dashboard.

## License

MIT. See `LICENSE`. This project adapts open-source material from other
projects; see `NOTICE.md` for attribution.

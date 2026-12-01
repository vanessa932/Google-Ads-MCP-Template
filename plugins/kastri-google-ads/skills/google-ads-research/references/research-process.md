# Google Ads Research Process

A repeatable, decision-first research sequence to run before any Google Ads
campaign is built. The goal is not a report for its own sake; every section
must change a budget, bidding, targeting, copy, or landing-page decision. If a
finding does not change a decision, cut it.

## Why research before building

Most wasted ad spend is committed before the first click: a vertical with no
commercial intent, a USP that does not differentiate, an audience that does not
exist, or an offer no one wants. Research front-loads those failures into a
cheap document instead of an expensive auction.

## The five layers

### 1. Demand landscape
Establish whether demand exists and what shape it takes.
- Is there searchable, commercial-intent volume, or is this a demand-creation
  problem (which favors Demand Gen / YouTube over Search)?
- What is the intent mix (transactional vs commercial vs informational)?
  Informational-heavy categories have longer payback and need a content/nurture
  path, not just a Search campaign.
- Seasonality and geo concentration that should pace budget.

Run the P1 queries from `scripts/research_brief.py` first; they have the
highest decision value.

### 2. SERP and competitor scan
Look at the actual results page for the money terms.
- Who is bidding? Density of advertisers predicts CPC pressure and how strong
  your USP must be.
- SERP features (shopping units, local packs, AI overviews) that compress paid
  real estate.
- What competitors say in their ads and on their landing pages -- this is your
  positioning baseline. Note the angles already claimed so you can take an open one.

### 3. ICP and personas
Define who you are buying clicks from, in their own language.
- Role, trigger event, primary pain, top objection.
- The exact phrasing they use to search (mine Reddit, reviews, forums). Ad copy
  that mirrors the searcher's language wins Quality Score and CTR.
- Relative value to you: which segment is worth a dedicated ad group, LP, and
  higher bid.

### 4. Audience signals
Translate behavioral and firmographic signals into Google audience types. See
`audience-signals.md` for the full mapping. The output is a set of hypotheses:
which audiences to add in observation, which to target, which to exclude.

### 5. Offer and angle hypotheses
List the offers and messaging angles worth testing, each with a concrete test.
This becomes the RSA and landing-page test backlog. Never launch with a single
untested angle.

## Standalone vs connected

The process runs standalone: paste findings or hand-fill the brief. It gets
sharper with the Google Ads Keyword Planner (real volume and competition),
Google Trends (seasonality), Search Console (existing query demand for the
domain), and analytics (which segments actually convert).

## Output

Produce the brief with `scripts/research_brief.py` (markdown or `--json`), then
hand-fill the TODOs as you complete each search. The finished brief feeds
directly into keyword research, campaign structure, and ad copy.

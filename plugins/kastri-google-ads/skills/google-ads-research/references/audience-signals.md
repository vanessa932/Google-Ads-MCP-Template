# Mapping Research to Google Ads Audience Types

Research surfaces behavioral and firmographic signals. To act on them in Google
Ads you must map each signal to a concrete audience type and a campaign role.
This reference defines each type, what it captures, and where it belongs.

## The audience types

### In-market
People Google has classified as actively researching a product or service
category, based on recent search and browsing behavior.
- Captures: active, near-term buyers.
- Use: layer on Search in OBSERVATION to read performance, then bid up; use as
  the prospecting backbone on Display, Demand Gen, and YouTube.
- Caution: pre-built and broad; pair with demographics or content signals.

### Custom segments (custom intent)
Audiences you build from keywords and URLs that signal intent, including
competitor terms and your converting keywords.
- Captures: people whose recent searches/visits match terms you choose.
- Use: high-intent prospecting on Display, Demand Gen, and YouTube. Seed it from
  your best-converting Search keywords and competitor terms.
- Strongest custom audience for performance prospecting.

### Affinity
Interest- and habit-based audiences describing who someone is, not what they are
buying right now.
- Captures: lifestyle and broad interest fit.
- Use: upper-funnel awareness only. Keep affinity off pure-conversion Search
  budgets; it dilutes intent.

### Life events
Audiences built around major moments (moving, new job, graduating, starting a
business) that predict a burst of need.
- Captures: trigger-based demand.
- Use: prospecting where the event predicts the purchase. Pair with a message
  that speaks to the moment.

### Your-data segments (remarketing and RLSA)
Audiences built from your own first-party signals: site visitors, app users,
video viewers, converters.
- Captures: people who already interacted with you.
- RLSA (Remarketing Lists for Search Ads): bid higher on past visitors when they
  search your terms, or show different copy. Powerful because intent is proven.
- Use: bid-ups, tailored copy, and exclusions (exclude recent converters from
  prospecting). Highest-value, lowest-cost audience you have.

### Customer Match
Audiences built from uploaded first-party customer lists (emails, phones).
- Captures: known customers and leads.
- Use: brand defense bid-ups, upsell/cross-sell, suppression of existing
  customers from acquisition, and as a high-quality seed for expansion. Match
  rates vary; refresh lists regularly.

## Observation vs targeting

Add new audiences in OBSERVATION first. This collects performance data without
restricting reach. Promote only the audiences that prove out to TARGETING (which
narrows delivery). Never start a Search campaign in targeting mode on an
unproven audience -- you throttle learning.

## Exclusions are an audience strategy

Decide exclusions during research, not after waste accrues:
- Existing customers (unless the goal is upsell).
- Recent converters (typically 7-14 days).
- Irrelevant page visitors (careers, support, existing-login).
- Known low-value segments identified in persona work.

## From signal to plan

For each signal in the research brief, record three things: the audience type
that captures it, the campaign role (prospecting, RLSA bid-up, exclusion), and
whether to start in observation or targeting. `scripts/research_brief.py`
produces this table; fill the TODO rows as research completes.

# Negative Keyword Lists

Negatives are how you stop paying for clicks that will never convert. On a Search
or PMax account they are not optional cleanup, they are core structure. Apply a
universal list at launch, then mine the search-terms report weekly to grow it.

---

## Universal negatives (apply at launch)

These terms signal an intent that almost never converts for a paid product or
service. Apply them as a campaign-level Negative Broad list on every non-brand
Search campaign. `campaign_structure_builder.py` ships this list and the CSV
generator writes it into the import file.

| Term | Why it is a negative |
|------|----------------------|
| free | Looking for a free product, not to pay |
| cheap | Price-shopping the bottom of the market |
| jobs, job, career, careers, salary | Job seekers, not buyers |
| reviews, review, complaints, scam | Researching, often post-purchase or skeptical |
| vs, alternative | Comparison shoppers, often loyal to a competitor |
| tutorial, course, training, certification | Want to learn, not buy |
| how to | DIY intent |
| download, torrent, crack | Want it free / pirated |
| template, example, examples | Want a sample, not a subscription |
| wiki, wikipedia, meaning, definition | Pure research |
| login, sign in | Existing users, not new buyers |

Maintain at least 100 negatives across an established account; the universal
list is just the floor.

---

## The four negative-list categories

Build and maintain these as separate shared lists so you can apply them
selectively:

1. Universal junk: the table above. Applies to every non-brand campaign.
2. Brand separation: add your own brand terms as negatives on non-brand
   campaigns, and add non-brand category terms as negatives on the brand
   campaign. This keeps the two campaigns from cannibalizing each other and keeps
   reporting clean.
3. Competitor terms: if you do not run a competitor campaign, negative them out
   so you do not waste non-brand budget on competitor searches.
4. Irrelevant verticals: industry-specific terms that match your keywords but not
   your offer (e.g. a B2B tool negating "personal", "for kids", consumer terms).

---

## Match types for negatives

| Negative match | Blocks | Use for |
|----------------|--------|---------|
| Negative Broad | Any search containing all the terms (any order) | Broad junk like `free`, `cheap` |
| Negative Phrase | Searches containing the phrase in order | Multi-word phrases you must block exactly in sequence |
| Negative Exact | Only that exact search | Surgical removal of a single converting-but-wrong query |

Default to Negative Broad for the universal junk list. Use Negative Phrase and
Exact when you need precision so you do not accidentally block valid traffic
(e.g. negating `free` as broad would also block `free trial software` if that is
a query you want - check before adding).

---

## Mining negatives from the search-terms report

The universal list handles the obvious. The search-terms report handles the rest.
Once a campaign has traffic:

1. Open the search-terms report weekly.
2. Sort by cost. Look for high-spend, zero-conversion queries.
3. Identify the irrelevant pattern (wrong intent, wrong audience, wrong product).
4. Add the offending term as a negative at the right level (ad group if it only
   affects one theme, campaign if account-wide).
5. While you are there, promote any high-performing search term that is not yet a
   keyword into its own keyword.

This loop is the single highest-leverage ongoing optimization on a Search
account. A campaign without weekly negative mining slowly bleeds budget on
queries you never intended to bid on.

---

## A note on Performance Max and broad match

PMax and broad-match Search lean on Smart Bidding to find queries you did not
specify. That makes a strong negative list more important, not less. Apply
account-level negative lists (available for PMax) and review the insights /
search-terms data to keep the algorithm out of irrelevant auctions.

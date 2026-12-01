# Google Ads Editorial and Policy Checklist

Google reviews every ad against editorial and advertising policies. A
disapproved ad does not serve, and repeated violations can suspend an account.
Catch these before launch. `scripts/rsa_validator.py` flags the mechanical ones;
this list covers the judgment calls.

---

## Editorial red flags (the mechanical ones)

| Flag | Why it is rejected | Fix |
|------|--------------------|-----|
| Over character limit | Editor rejects on import | Trim to 30 (headline) / 90 (description) |
| ALL CAPS words | Read as shouting / spam; "gimmicky" policy | Title case. Acronyms (SaaS, CRM, B2B) are fine |
| Excessive punctuation | "!!!", "???", "..." flagged as gimmicky | One mark at most; no repeated punctuation |
| Excessive symbols / emoji | Not allowed in text ads | Remove; use words |
| Repeated characters | "freeeee", "saaale" | Spell normally |
| Repeated/empty headlines | Low quality | Each headline distinct and meaningful |

---

## Superlatives and unverifiable claims

Google restricts superlatives ("best," "#1," "number one," "world's best,"
"top-rated") unless you can show third-party verification on the landing page
dated within the last 12 months.

- Remove the superlative, or
- Qualify it with the source on the page ("Rated #1 by G2, 2026"), and make sure
  that proof is actually on the landing page the ad points to.

"Guaranteed" and outcome promises ("guaranteed results," "guaranteed approval")
are restricted, especially in finance and health. Use "proven to" with data, or
state the actual guarantee terms.

---

## Prohibited and clickbait phrasing

| Avoid | Why | Use instead |
|-------|-----|-------------|
| "Click here" | Low-quality bait; ignores the actual offer | A specific CTA: "Start free trial" |
| "You won't believe..." | Clickbait | State the actual benefit |
| "Act now" with no real urgency | Manufactured pressure | Only use a real deadline |
| "100% free" / "free" when it is not | Misleading | Only when genuinely free; state "no credit card" |
| "Limited time offer" with no end date | Misleading scarcity | Name the real end date or drop it |

---

## Trademark and competitor terms

- Do not use another company's trademark in ad text without written
  authorization. Competitor and platform names (Google, Salesforce, HubSpot,
  Shopify, etc.) in your copy commonly trigger a trademark review or disapproval.
- You may bid on a competitor's name as a keyword (that is allowed), but you
  generally cannot put their trademark in the ad copy.
- The validator flags common trademarked terms so you can remove them or confirm
  you have permission.

---

## Capitalization and formatting

- Sentence case or title case only. No gratuitous capitalization for emphasis.
- No keyword stuffing or unnatural repetition of the keyword.
- Display URL paths must reflect the actual destination, not bait.
- Punctuation must be standard; do not use it to draw the eye ("Save$$$").

---

## Landing page and destination policy

The ad is judged together with where it sends people.

- The final URL must work, load fast, and be mobile-friendly.
- The page must deliver what the ad promises (message match). An ad promising a
  free trial must land on a page where the free trial is obvious.
- The domain in the display URL must match the final URL domain.
- No malware, no deceptive content, no "before you can leave" interstitials.

---

## Restricted categories (extra scrutiny)

If the product touches any of these, expect additional verification and stricter
claim rules: healthcare and medicines, financial services, gambling, alcohol,
political content, and employment/housing/credit (which have special targeting
restrictions). When in doubt, soften claims and put substantiation on the page.

---

## Pre-launch policy gate

1. Run `rsa_validator.py` -> no over-limit, ALL CAPS, excessive punctuation,
   trademark, prohibited-phrase, or suspicious-claim flags (score >= 70).
2. Manually scan for unverifiable superlatives and clickbait the validator may
   not catch.
3. Confirm message match between every headline/offer and the landing page.
4. Confirm no competitor trademark in copy without permission.

# Google Ads Editor CSV Format

Google Ads Editor imports a single flat CSV. There is no nesting: every row
carries the same full set of columns, and Editor decides what each row is by
which columns are filled. Unused cells are left blank. A campaign row fills the
campaign columns; a keyword row fills Campaign + Ad Group + Keyword + Criterion
Type; an ad row fills Campaign + Ad Group + Ad type + the headline/description
columns. `scripts/editor_csv_generator.py` produces this file.

---

## Column headers (in import order)

| Column | Used by | Notes |
|--------|---------|-------|
| Campaign | every row | Campaign name; ties the row to its campaign |
| Campaign Type | campaign row | e.g. `Search`, `Shopping`, `Performance Max` |
| Campaign Daily Budget | campaign row | Numeric, account currency |
| Bid Strategy Type | campaign row | e.g. `Maximize Conversions`, `Target ROAS` |
| Ad Group | ad group / keyword / ad rows | Ad group name |
| Max CPC | ad group / keyword rows | Optional manual bid |
| Keyword | keyword rows | The keyword text (no brackets/quotes; match type is a separate column) |
| Criterion Type | keyword rows | Match type. See values below |
| Ad type | ad rows | e.g. `Responsive search ad` |
| Headline 1 .. Headline 15 | RSA rows | Up to 15, each max 30 chars |
| Description 1 .. Description 4 | RSA rows | Up to 4, each max 90 chars |
| Path 1, Path 2 | RSA rows | Display URL paths, max 15 chars each |
| Final URL | RSA rows | Landing page URL |
| Status | most rows | `Enabled` or `Paused` |

---

## Criterion Type (match type) values

Editor's column for keyword match type is "Criterion Type". Accepted values:

- `Exact`
- `Phrase`
- `Broad`
- `Negative Exact`
- `Negative Phrase`
- `Negative Broad`

Important: do not put brackets `[ ]` or quotes `" "` around the keyword text to
denote match type. Editor reads match type from the Criterion Type column, not
from punctuation around the keyword. Negative keywords are ordinary keyword rows
with a `Negative *` criterion type.

---

## Row recipes

Campaign row - fill the campaign columns only:
```
Campaign=GOOG_Search_NonBrand_US, Campaign Type=Search,
Campaign Daily Budget=440, Bid Strategy Type=Maximize Conversions, Status=Enabled
```

Ad group row - fill Campaign + Ad Group:
```
Campaign=GOOG_Search_NonBrand_US, Ad Group=ProjectManagement, Status=Enabled
```

Keyword row - fill Campaign + Ad Group + Keyword + Criterion Type:
```
Campaign=GOOG_Search_NonBrand_US, Ad Group=ProjectManagement,
Keyword=project management software, Criterion Type=Phrase, Status=Enabled
```

Negative keyword row (campaign level - Ad Group blank):
```
Campaign=GOOG_Search_NonBrand_US, Keyword=free, Criterion Type=Negative Broad, Status=Enabled
```

Responsive search ad row - fill Campaign + Ad Group + Ad type + headlines/descriptions/URL:
```
Campaign=GOOG_Search_NonBrand_US, Ad Group=ProjectManagement,
Ad type=Responsive search ad, Headline 1=..., Description 1=...,
Path 1=pm, Path 2=trial, Final URL=https://..., Status=Enabled
```

---

## Importing

1. Save as a UTF-8 CSV.
2. Google Ads Editor > Account > Import > From file.
3. Review the proposed changes diff carefully. Editor flags errors (over-limit
   headlines, missing final URLs, bad match types) before posting.
4. Fix flagged errors, then Post.

Always validate RSA copy with the ad-copy validator before generating the CSV.
Editor will reject over-limit headlines on import, but it is faster to catch them
upstream than to round-trip through a failed import.

The many blank cells in the file are expected and correct. Editor only reads the
columns relevant to each row type.

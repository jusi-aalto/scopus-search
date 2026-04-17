# Scopus Reference

Verified against DOI `10.1016/j.jfineco.2019.05.019` (Kamiya et al., JFE 2021), 2026-04-06.

---

## ScopusSearch Fields (COMPLETE view)

One API call returns all of these. STANDARD view (fallback) drops the COMPLETE-only fields.

| Attribute | Example | STANDARD | COMPLETE |
|-----------|---------|:--------:|:--------:|
| `eid`, `doi`, `pii` | identifiers | X | X |
| `title` | paper title | X | X |
| `creator` | `"Kamiya S."` (first author) | X | X |
| `publicationName` | `"Journal of Financial Economics"` | X | X |
| `coverDate` | `"2021-03-01"` | X | X |
| `volume`, `issueIdentifier`, `pageRange` | publication details | X | X |
| `citedby_count` | 275 | X | X |
| `openaccess` | 1 | X | X |
| `affilname` | semicolon-separated names | X | X |
| `affiliation_city` | semicolon-separated | X | X |
| `affiliation_country` | semicolon-separated | X | X |
| `afid` | affiliation IDs | X | X |
| `subtype` / `subtypeDescription` | `"ar"` / `"Article"` | X | X |
| `issn`, `eIssn`, `source_id` | source identifiers | X | X |
| `author_names` | `"Kamiya, Shinichi;Kang, Jun Koo;..."` | | X |
| `author_ids` | Scopus author IDs, semicolon-separated | | X |
| `author_afids` | per-author affiliation IDs | | X |
| `description` | abstract text | | X |
| `authkeywords` | `"Cyber risk \| Cyberattack \| ..."` | | X |
| `fund_acr`, `fund_no`, `fund_sponsor` | funding info | | X |

## AbstractRetrieval Fields by View

| Field group | META | META_ABS | FULL | REF |
|-------------|:----:|:--------:|:----:|:---:|
| Core metadata (title, doi, eid, journal, date, pages, citations) | X | X | X | — |
| `affiliation` list (name, city, country) | X (no ID) | X (with ID) | X (with ID) | — |
| `authors` list (auid, name, affiliation) | — | X | X | — |
| `authorgroup` (dept, ORCID, postal, address) | — | — | X | — |
| `description` (abstract text) | — | X | X | — |
| `authkeywords` (list) | — | **null** | X | — |
| `subject_areas` (area, code) | — | — | X | — |
| `funding` / `funding_text` | — | — | X | — |
| `references` list | — | — | X | X |
| `refcount` | — | — | X | X |
| `language`, `copyright`, `correspondence` | — | — | X | — |

**Gotchas:**
- Abstract is in `description`, not `abstract` (`abstract` has copyright prefix in FULL, null in META_ABS)
- `authkeywords` is null in META_ABS — use FULL for keyword analysis
- REF and FULL return **different reference structures** (see below)

## REF vs FULL References

| Field | REF | FULL |
|-------|:---:|:----:|
| `doi` | X | null |
| `citedbycount` | X | null |
| `authors_auid` | X | null |
| `authors_affiliationid` | X | null |
| `coverDate` | X | null |
| `volume`, `issue`, `first`, `last` | X | null |
| `sourcetitle` | full name | abbreviated |
| `publicationyear` | null | X |
| `fulltext` (formatted citation) | null | X |
| `text` (book/WP info) | null | X |

**Use REF** for co-citation, bibliographic coupling, knowledge graphs (structured DOIs + citation counts).
**Use FULL** for citation string extraction, human-readable reference lists.

---

## Gotchas (verified 2026-04-07)

### FULL view author fields differ from ScopusSearch COMPLETE
- ScopusSearch COMPLETE: `author_names` is a semicolon-separated string (`"Kamiya, Shinichi;Kang, Jun Koo;..."`).
- AbstractRetrieval FULL: `authors` is a list of dicts with keys `auid`, `indexed_name`, `surname`, `given_name`, `affiliation`. The string fields `author_names` and `creator` are typically `None` in FULL records.
- Code that handles both views must branch on `isinstance(rec.get("authors"), list)`.

### `coverDate` can be `None`, not just missing
- `rec.get("coverDate", "")[:4]` crashes with `TypeError: 'NoneType' object is not subscriptable` when the value is explicitly null.
- Always use `(rec.get("coverDate") or "")[:4]`.

### Reference IDs in FULL view are bare Scopus IDs, not EIDs
- A reference's `id` looks like `7444242205`, not `2-s2.0-7444242205`.
- To match references against the corpus, strip `2-s2.0-` from sample EIDs: `sid = eid.replace("2-s2.0-", "")`.
- References include a `publicationyear` field that the parent record's `coverDate` does not.

### Windows / cp1252 encoding crashes
- On Windows Python, default stdout is cp1252 and crashes on smart quotes (`\u201c`, `\u201f`) and many non-ASCII chars in titles/abstracts.
- Top of every script: `sys.stdout.reconfigure(encoding="utf-8")`.
- Always pass `encoding="utf-8"` to `open()` for both reading and writing JSON.
- Windows Python (`C:/Python313/python.exe`) requires Windows-style paths for script arguments — WSL `/mnt/c/...` paths fail.

### Test field extraction on one record before batch runs
- The `author_names` vs `authors` divergence between views is invisible until you inspect a record. Read one FULL-view JSON and verify field shapes before running extraction over the whole corpus.

---

## Query Syntax

### Boolean Operators

`AND`, `OR`, `AND NOT` (AND NOT always last). Precedence: OR → W/n → AND → AND NOT. Use parentheses.

### Proximity

`W/n` (within n words, any order), `PRE/n` (first precedes second). Don't mix types.

### Phrases & Wildcards

`"loose phrase"` (includes plurals), `{exact phrase}` (literal). `*` (0+ chars), `?` (1 char).

### Key Field Codes

| Code | Field | Example |
|------|-------|---------|
| TITLE-ABS-KEY | Title + abstract + keywords | `TITLE-ABS-KEY("earnings management")` |
| TITLE | Title only | `TITLE(audit quality)` |
| AUTH / AU-ID | Author name / Scopus ID | `AU-ID(7004212771)` |
| AFFIL / AF-ID | Affiliation / ID | `AFFIL(aalto AND finland)` |
| SRCTITLE | Journal name | `SRCTITLE("accounting review")` |
| ISSN | Journal ISSN | `ISSN(0001-4826)` |
| DOI | DOI | `DOI(10.2308/accr-50544)` |
| PUBYEAR | Year (IS/AFT/BEF) | `PUBYEAR AFT 2014` |
| DOCTYPE | ar, re, cp, ch, bk, ed | `DOCTYPE(ar)` |
| SUBJAREA | Subject area | `SUBJAREA(BUSI)` |
| REF / REFAUTH | Cited reference | `REF(ball AND brown AND 1968)` |
| LANGUAGE | Language | `LANGUAGE(english)` |
| FUND-SPONSOR | Funding agency | `FUND-SPONSOR("Academy of Finland")` |

Subject areas: BUSI (business/accounting), ECON (economics/finance), DECI (decision sciences), SOCI (social sciences).

### Common Patterns

```
# Topic in quality journals (ISSN from biz-journals skill)
(ISSN(0001-4826) OR ISSN(0021-8456) OR ...) AND TITLE-ABS-KEY("earnings management") AND PUBYEAR AFT 2014

# Topic + subject area
TITLE-ABS-KEY("audit quality" AND IFRS) AND SUBJAREA(BUSI) AND DOCTYPE(ar)

# Papers citing a specific work
REF(ball AND brown AND 1968) AND SUBJAREA(BUSI OR ECON)

# Author in specific journals
AU-ID(7004212771) AND (ISSN(0001-4826) OR ISSN(0021-8456))

# Standard filters (append to any query)
AND DOCTYPE(ar) AND LANGUAGE(english) AND PUBYEAR AFT 2009
```

---

## API Rate Limits & Quotas

| API | Weekly Quota | Requests/sec | Notes |
|-----|-------------|-------------|-------|
| Scopus Search | 20,000 | 9 | STANDARD: max 200 results/page. COMPLETE: max 25/page. 5,000 total without cursor pagination. |
| Abstract Retrieval | 10,000 | 9 | All views. Default FULL. |
| Author Retrieval | 5,000 | 3 | |
| Author Search | 5,000 | 2 | 5,000 item result limit |
| Affiliation Retrieval | 5,000 | 9 | |
| Affiliation Search | 5,000 | 6 | 5,000 item result limit |
| Serial Title | 20,000 | 6 | |
| Citations Count | 50,000 | 10 | |

The 0.25s pause between requests in `retrieve_abstracts.py` stays within the 9 req/s Abstract Retrieval limit. For large batches (>500 papers), the 10,000/week Abstract Retrieval quota is the binding constraint — plan accordingly.

---

## Output Files

`scopus_results.json` — array of paper records (null fields preserved).

`search_metadata.json` — query, timestamp, view, counts, errors, elapsed time.

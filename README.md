# scopus-search

A [Claude Code](https://claude.ai/code) skill for searching Scopus and retrieving structured paper metadata via [pybliometrics](https://pybliometrics.readthedocs.io/).

## Overview

This skill lets you search Scopus and build literature corpora through conversation with Claude. Describe what you are looking for — a topic, a journal tier, a time period — and Claude drafts the query, tests it, and runs the retrieval. Results are saved as structured JSON files ready for bibliometric analysis, co-citation networks, or downstream processing.

Designed for use with Claude Code (CLI) and Claude Desktop. Not intended as a standalone command-line tool, though the underlying scripts can be invoked directly if needed.

---

## Installation

**Claude Code** — clone directly into your skills directory:

```bash
cd ~/.claude/skills/
git clone https://github.com/jusi-aalto/scopus-search.git
```

**Claude Desktop** — download the ZIP from GitHub (`Code → Download ZIP`), then:

1. Go to **Customize → Skills**
2. Click **+**, then **+ Create skill**
3. Select **Upload a skill** and upload the ZIP file

See [Use Skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude#h_a4222fa77b) for details.

**pybliometrics setup (required for both)**

Install the library and configure your Scopus API key (available at [dev.elsevier.com](https://dev.elsevier.com/)):

```bash
pip install pybliometrics
python -c "import pybliometrics; pybliometrics.init()"
```

This creates `~/.config/pybliometrics.cfg`. Institutional network access or VPN is required for full metadata views.

---

## Usage

Once installed, Claude activates the skill automatically when you describe an academic search task. No slash command is required.

**Example prompts**

- *"Find papers on earnings management published after 2014."*
- *"Get the reference lists for papers on tax avoidance — I need them for co-citation analysis."*
- *"Download abstracts for all articles on corporate governance published in JFE and JAE since 2010."*

Claude follows a two-phase workflow:

1. **Query building (interactive):** Claude drafts a Scopus query, tests it with a small sample, shows you the results, and iterates until the query is correct.
2. **Retrieval (automated):** Claude runs the full retrieval and reports the paper count, output location, and any errors.

**Journal-tier filtering**

When combined with the [biz-journals](https://github.com/jusi-aalto/biz-journals) skill, Claude can filter by journal tier. Ask:

- *"Limit results to AJG 4-star journals."*
- *"Only include FT-50 journals."*
- *"Filter by ABDC A* journals."*

Claude calls the biz-journals skill to generate the ISSN boolean clause, then combines it with your topic query using AND:

```
(ISSN(0001-4826) OR ISSN(0021-8456) OR ISSN(0165-4101) OR ...) 
AND TITLE-ABS-KEY("earnings management") 
AND PUBYEAR AFT 2014 AND DOCTYPE(ar)
```

The biz-journals skill must be installed separately — see its [GitHub repository](https://github.com/jusi-aalto/biz-journals) for setup instructions.

---

## What Claude produces

Each retrieval saves two files to the output directory you specify:

| File | Contents |
|------|----------|
| `scopus_results.json` | Array of paper records |
| `search_metadata.json` | Query, timestamp, counts, and (for abstract retrieval) errors and elapsed time |

**Fields in `scopus_results.json`**

All fields come from a single ScopusSearch COMPLETE call. Fields with no value are omitted.

| Field | Type | Description |
|-------|------|-------------|
| `eid` | string | Scopus EID (e.g. `"2-s2.0-85064..."`) |
| `doi` | string | DOI |
| `title` | string | Paper title |
| `creator` | string | First author surname |
| `publicationName` | string | Journal name |
| `coverDate` | string | Publication date (`YYYY-MM-DD`) |
| `volume` | string | Journal volume |
| `issueIdentifier` | string | Issue number |
| `pageRange` | string | Page range (e.g. `"1-25"`) |
| `issn` | string | Journal ISSN |
| `source_id` | string | Scopus source ID |
| `subtypeDescription` | string | Document type (e.g. `"Article"`) |
| `citedby_count` | integer | Citation count at retrieval time |
| `openaccess` | integer | Open access flag (`0` or `1`) |
| `author_names` | string | Semicolon-separated author names |
| `author_ids` | string | Semicolon-separated Scopus author IDs |
| `affilname` | string | Semicolon-separated affiliation names |
| `afid` | string | Semicolon-separated affiliation IDs |
| `affiliation_city` | string | Semicolon-separated affiliation cities |
| `affiliation_country` | string | Semicolon-separated affiliation countries |
| `description` | string | Abstract text |
| `authkeywords` | string | Author keywords (available in COMPLETE view; null in AbstractRetrieval META_ABS) |
| `fund_sponsor` | string | Funding sponsor |

**`search_metadata.json` — ScopusSearch** (produced by `search_scopus.py`)

```json
{
  "query": "TITLE-ABS-KEY(\"earnings management\") AND PUBYEAR AFT 2014",
  "timestamp": "2026-04-17T09:12:34.000000+00:00",
  "total_scopus_results": 4821,
  "retrieved": 4821
}
```

**`search_metadata.json` — AbstractRetrieval** (produced by `retrieve_abstracts.py`)

```json
{
  "query": "TITLE-ABS-KEY(\"tax avoidance\") AND DOCTYPE(ar)",
  "requested_view": "REF",
  "search_view": "COMPLETE",
  "timestamp": "2026-04-17T09:45:01.000000+00:00",
  "total_scopus_results": 1203,
  "retrieved": 1203,
  "errors": 2,
  "view_fallbacks": 5,
  "error_details": [{"eid": "2-s2.0-...", "error": "..."}],
  "elapsed_seconds": 612.4
}
```

---

## Metadata depth

Claude selects the retrieval method based on what you need. You can also specify directly.

| Goal | Retrieval mode | What it provides |
|------|---------------|-----------------|
| Paper list, literature table | ScopusSearch | Title, abstract, citations, affiliations |
| Author keywords, funding, subject areas | AbstractRetrieval FULL | All of the above + keywords, ORCID, funding |
| Co-citation, bibliographic coupling | AbstractRetrieval REF | Structured reference list with DOIs and citation counts |
| Reference strings (human-readable) | AbstractRetrieval FULL | Full citation strings |

---

## Rate limits

Scopus API quotas apply per API key per week: 20,000 requests for search, 10,000 for abstract retrieval. The retrieval script pauses 0.25 seconds between calls and retries on rate-limit errors. For large corpora (>1,000 papers), monitor your quota at [dev.elsevier.com](https://dev.elsevier.com/).

---

## Reference

[references/reference.md](references/reference.md) documents the full field-by-view availability matrix, verified query patterns, and known API gotchas.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

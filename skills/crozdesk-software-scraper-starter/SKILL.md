---
name: crozdesk-software-scraper-starter
description: Fetch Crozdesk software review cards with the Crozdesk Software Scraper Apify Actor. Returns JSON rows with source, kind, index, title, url, description, review_excerpt, input_url, source_url plus derived software_slug, canonical_url, description_present, review_excerpt_present, review_excerpt_length and run totals. Use for SaaS software catalogs, CSV exports, review shortlists and agent workflows in Python or Node.js. No Crozdesk account or API key needed.
---

# Crozdesk Software Scraper Starter

## What this skill does

This skill runs the public [Crozdesk Software Scraper Apify Actor](https://apify.com/benthepythondev/crozdesk-software-scraper) and returns Crozdesk homepage software review cards as structured JSON. Each row carries `source`, `kind`, `index`, `title`, `url`, `description`, `review_excerpt`, `input_url` and `source_url` plus starter fields `software_slug`, `canonical_url`, `description_present`, `review_excerpt_present`, `review_excerpt_length`, `records_returned`, `unique_software_urls`, `unique_software_slugs`, `described_count`, `review_excerpt_count`, `missing_review_excerpt_count`, `average_review_excerpt_length`, `longest_review_excerpt_length` and `input_url_count`. Only a free Apify token is needed.

Use it when a task asks for Crozdesk software references, community review excerpts, product URLs or a CSV of homepage review cards for a catalog, shortlist or agent workflow. The Actor requests the supplied `searchUrls` pages (default `["https://crozdesk.com/"]`) over HTTP and saves up to `maxResults` rows per URL into the dataset. It does not sign in, run JavaScript, paginate, scroll, open software detail pages or search Crozdesk's catalog. The homepage cards are community review excerpts, so `description` is `null` rather than a vendor-authored product summary.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/crozdesk_software_cli.py --urls https://crozdesk.com/ --max-results 3 --output software.json --csv software.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~crozdesk-software-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00755&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchUrls":["https://crozdesk.com/"],"maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/crozdesk_software_cli.mjs --urls https://crozdesk.com/ --max-results 3 --output software.json --csv software.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `searchUrls` | array of strings | Absolute http(s) page URLs to request. Actor default and prefill is `["https://crozdesk.com/"]`. The CLI accepts comma or space separated URLs, validates the scheme and host, and deduplicates them. |
| `maxResults` | integer | Rows per URL, 1 to 1000. Actor schema default is 25, prefill is 10, CLI default is 3. The cap applies separately to each URL. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory` (512 to 1024), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `source` | Constant `crozdesk-software-scraper`. |
| `kind` | Constant `software`. |
| `index` | One-based position among accepted cards for the input URL. |
| `title` | Software name from the card link. |
| `url` | Absolute Crozdesk item URL, for example `https://crozdesk.com/software/bluepear`. |
| `description` | Product summary; `null` on homepage review cards. |
| `review_excerpt` | Community review snippet from the card, preserving the source wording and ellipsis. |
| `input_url` | Requested page URL from `searchUrls`. |
| `source_url` | Final fetched page URL after redirects. |
| `software_slug` | Last path segment when `url` is a `https://crozdesk.com/software/<slug>` page, else `null`. |
| `canonical_url` | `https://crozdesk.com/software/<slug>` when a slug is present, else `null`. |
| `description_present` | `true` when `description` is a non-empty string, `false` when null or blank. |
| `review_excerpt_present` | `true` when `review_excerpt` is a non-empty string. |
| `review_excerpt_length` | Trimmed character count of `review_excerpt`, or `0` when absent. |
| `records_returned` | Number of software rows in the run. |
| `unique_software_urls` | Distinct non-empty `url` values in the run. |
| `unique_software_slugs` | Distinct non-empty `software_slug` values in the run. |
| `described_count` | Rows with a non-empty `description`. |
| `review_excerpt_count` | Rows with a non-empty `review_excerpt`. |
| `missing_review_excerpt_count` | Rows without a review excerpt. |
| `average_review_excerpt_length` | Mean excerpt length rounded to 2 decimals, or `null` for zero rows. |
| `longest_review_excerpt_length` | Largest excerpt length in the run, or `0` for zero rows. |
| `input_url_count` | Distinct non-empty `input_url` values represented in the rows. |

## Cost rule

The Free Apify plan charges $0.0025 per result ($2.50 per 1,000 results) plus a $0.00005 Actor Start event per GB of memory, minimum one event. Gold plans pay $0.002 per result ($2.00 per 1,000 from the Store page) and $0.00004 per start event; Diamond is $0.00175 per result. The starter computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + len(searchUrls) * maxResults * $0.0025`, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default input caps at `$0.00755`; one URL with `maxResults=20` caps at `$0.05005`; two URLs with `maxResults=10` caps at `$0.05005`; one URL with `maxResults=1000` caps at `$2.50005`. Apify charges only for rows actually saved.

## Limits and data quirks

The Actor requests each supplied URL over plain HTTP with a browser-like `User-Agent`, does not execute JavaScript, does not sign in and does not open product detail pages. It reads `div.review-excerpt` cards, takes the title from `a.cus_home-app-name`, takes the excerpt from `p.cus_home-app-cat` while excluding nested link text, keeps only `crozdesk.com/software/<slug>` item URLs and removes duplicate item URLs within one response. `description` is `null` because the homepage cards supply community review excerpts, not product summaries. A page without recognized cards can return zero rows; a failed page fails the run while rows already saved from earlier URLs remain, so a nonempty dataset can be partial. The Actor has no automatic pagination or cross-run state. Keep the observation time with reused excerpts and treat review text as source opinion, not verified product facts.

## Data rights

Crozdesk's public homepage answers HTTP 200 and [robots.txt](https://crozdesk.com/robots.txt) allows general crawling while disallowing query, sort and quote-form paths. No explicit open-data license was found on the checked public pages, so preserve `source`, `source_url`, `input_url`, `title`, `url` and `review_excerpt` together with the run time, and check current Crozdesk terms before redistributing text. This is an independent MIT-licensed starter, not an official Crozdesk or Apify product.

## Files

- `python/crozdesk_software_cli.py` and `node/crozdesk_software_cli.mjs`: zero-dependency CLIs with `--urls`, `--max-results`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `dmywC99y9JrMOPDii`
- `docs/starter-research.md`: live pricing, adjacent listings, source behavior and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map

# Crozdesk Software Scraper Starter: Python and Node.js CLI for SaaS Review Cards

Export Crozdesk software references and community review excerpts with the [Crozdesk Software Scraper Apify Actor](https://apify.com/benthepythondev/crozdesk-software-scraper) in one terminal command. Each row returns `source`, `kind`, `index`, `title`, `url`, `description`, `review_excerpt`, `input_url` and `source_url`, plus starter fields `software_slug`, `canonical_url`, `description_present`, `review_excerpt_present`, `review_excerpt_length` and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. You need only a free Apify API token; Crozdesk needs no account or key because the Actor requests the supplied public pages over plain HTTP.

The default input is `{"searchUrls": ["https://crozdesk.com/"], "maxResults": 3}` and returns the first three review cards on the Crozdesk homepage at run time. On December 17, 2026 those were Bluepear, Google Drive and MineTwin, each with a community review excerpt and `description: null`. Homepage cards are community review snippets in the Recent Community Reviews section, not vendor-authored product summaries or a complete software directory.

Last verified: December 17, 2026 against live Actor `TcEOIa1KnxrnekT7k`, build `1.0.6`, run `dmywC99y9JrMOPDii` (3 rows, dataset `6Na5TjhY73EXdSG3s`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch 3 homepage review cards with Python or Node.js:

```bash
python3 python/crozdesk_software_cli.py
node node/crozdesk_software_cli.mjs
```

4. Fetch 5 rows and write JSON plus CSV:

```bash
python3 python/crozdesk_software_cli.py --urls https://crozdesk.com/ --max-results 5 --output software.json --csv software.csv
```

5. Preview the request and worst-case charge without calling Apify or reading a token:

```bash
node node/crozdesk_software_cli.mjs --urls https://crozdesk.com/ --max-results 20 --dry-run
```

Both commands print a JSON array of software rows. Add `--output software.json` to save the full rows or `--csv software.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~crozdesk-software-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00755&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchUrls":["https://crozdesk.com/"],"maxResults":3}'
```

For one URL with `maxResults=20` use `maxTotalChargeUsd=0.05005`. For two URLs with `maxResults=10` use `maxTotalChargeUsd=0.05005`. For one URL with `maxResults=1000` use `maxTotalChargeUsd=2.50005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/crozdesk_software_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--urls`, `--max-results`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/crozdesk_software_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default 3 homepage cards |
| `examples/sample-output.json` | Three real rows from live Actor run `dmywC99y9JrMOPDii` on December 17, 2026 (dataset `6Na5TjhY73EXdSG3s`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for URL normalization, cost caps, derived fields, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, source behavior, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, latest build and sample run snapshot |
| `skills/crozdesk-software-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| URLs | `--urls https://crozdesk.com/` | `--urls https://crozdesk.com/` | Comma or space separated absolute http(s) page URLs, deduplicated in first-seen order. Default `https://crozdesk.com/`. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum rows per URL, 1 to 1000 (CLI default 3; schema default 25, prefill 10). |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from URL count, `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 512 to 1024 (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output software.json` | `--output software.json` | Write full rows to a file. |
| CSV file | `--csv software.csv` | `--csv software.csv` | Write the flat software table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/crozdesk_software_cli.py --dry-run

# Fetch 5 cards and write JSON plus CSV
node node/crozdesk_software_cli.mjs --urls https://crozdesk.com/ --max-results 5 --output software.json --csv software.csv

# Pass two pages and cap each at 10 rows
python3 python/crozdesk_software_cli.py --urls "https://crozdesk.com/, https://crozdesk.com/" --max-results 10

# Set a lower spending ceiling than the computed worst case
python3 python/crozdesk_software_cli.py --urls https://crozdesk.com/ --max-results 3 --max-charge 0.005
```

The starter removes duplicate URLs from `--urls` before calling the Actor, so passing the same page twice does not duplicate rows or charges. It clamps `--max-results` to 1 to 1000.

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `source` | Constant `crozdesk-software-scraper`. |
| `kind` | Constant `software`. |
| `index` | One-based position among accepted cards for the input URL. |
| `title` | Software name from the card link. |
| `url` | Absolute Crozdesk item URL, for example `https://crozdesk.com/software/bluepear`. |
| `description` | Product summary; `null` on homepage community-review cards. |
| `review_excerpt` | Community review snippet from the card, preserving the source wording and ellipsis. |
| `input_url` | Requested page URL from `searchUrls`. |
| `source_url` | Final fetched page URL after redirects. |

The starter adds fields that make an export easier to validate, join, filter and load into a spreadsheet or database:

| Field | Meaning |
| --- | --- |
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

The starter preserves every Actor field and adds the derived fields rather than rewriting Actor output. In CSV files, nested objects are written as JSON and booleans as `true` or `false`.

## Behavior, coverage and limits

The Actor requests each supplied URL over HTTP with a browser-like `User-Agent`, follows redirects and retries up to three times with linear backoff (2 and 4 seconds). It parses the returned HTML with `lxml`, removes scripts, styles, noscript and SVG nodes, then reads `div.review-excerpt` cards. For each card it takes the title from `a.cus_home-app-name`, takes the excerpt from `p.cus_home-app-cat` with nested link text excluded, checks that the card link is on `crozdesk.com` with path `/software/<slug>` and no fragment, and keeps only HTTP or HTTPS item URLs. Duplicate item URLs within one response are removed, keeping the first accepted card; the same item from different requested pages can appear more than once with its own provenance.

`maxResults` applies separately to each requested URL, from 1 to 1000. The schema default is 25 and its prefill is 10; the CLI default is 3 for a cheap sample. The Actor does not sign in, execute JavaScript, scroll, paginate, follow product detail links, open software detail pages or call a Crozdesk search API. It has no cross-run state. If a page fetch fails after retries, the Actor logs how many pages failed and raises an error at the end; rows already saved from earlier URLs remain available, so inspect the run status and log before treating a multi-URL export as complete. A page with no recognized cards returns zero rows rather than an error.

The new December 17, 2026 sample rows differ from the older September 11, 2026 README example (Afina Browser, KORONA POS, Maya AI) because the public homepage rotates its Recent Community Reviews cards. Preserve the run ID and observation time with every export. Links on the returned cards may answer differently to direct browser requests than to the fetch the Actor performed; the row records the source URL, not a guarantee that the page is reachable without a browser context.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0025 | $0.00225 | $0.002125 | $0.002 | $0.001875 | $0.00175 |

The Free plan price is $2.50 per 1,000 results. The Store page lists "from $2.00 / 1,000 results", which is the Gold plan rate; the Diamond plan rate is $1.75 per 1,000 results. The start event is charged once per GB of memory, minimum one event. The Actor's live default run options use 4096 MB, which charges four start events; the starter requests `memory=512` so the start event is charged once.

The starter sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + len(searchUrls) * maxResults * $0.0025` on the Free plan. The `len(searchUrls) * maxResults` term matters because `maxResults` is applied per URL. Default input caps at `$0.00755`; one URL with `maxResults=20` caps at `$0.05005`; two URLs with `maxResults=10` also caps at `$0.05005`; one URL with `maxResults=1000` caps at `$2.50005`. The cap is a ceiling, not a fixed charge: Apify charges only for the result rows the Actor actually saves. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor validates and bounds the input, fetches each supplied page, extracts review cards with provenance, removes duplicate item URLs within each response and saves each accepted row separately to the default dataset. It adds `input_url` and `source_url` so each row states which page was requested and which final URL answered.

It does not return vendor-authored product descriptions on homepage cards, reviewer names, ratings, review dates or complete review bodies. It does not search the Crozdesk catalog, paginate category pages, follow review links, open software product pages, capture screenshots or run JavaScript. If you need software detail fields or a larger catalog, supply URLs whose HTML contains the expected `review-excerpt` cards and verify a bounded run first; a different layout can return no rows. The Actor does not deduplicate across pages, compare runs or detect changes between runs.

## Data rights and attribution

Crozdesk's public homepage answers HTTP 200 and its [robots.txt](https://crozdesk.com/robots.txt) allows general crawling while disallowing query, sort and quote-form paths. No explicit open-data license was found on the checked public pages, including the terms and privacy paths tried on December 17, 2026. The Actor reads public HTML without signing in or bypassing access controls. Preserve `source`, `source_url`, `input_url`, `title`, `url`, `review_excerpt` and the run time when reusing rows, treat each excerpt as the source reviewer's statement rather than a verified product fact, and check current Crozdesk terms before redistributing text. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by Crozdesk or Apify.

## Who is this for?

SaaS market researchers building a review-excerpt shortlist; data engineers exporting a quick CSV of Crozdesk homepage cards; SEO and content teams tracking which software appears in Recent Community Reviews over time; and developers who want a working Apify run-sync example with a computed charge cap instead of writing an API client by hand.

## FAQ

### What is the Crozdesk Software Scraper API?

It is an Apify Actor that returns Crozdesk homepage software review cards as normalized JSON. Each row contains `source`, `kind`, `index`, `title`, `url`, `description`, `review_excerpt`, `input_url` and `source_url`. You call it with a free Apify API token, and the public Crozdesk page needs no key.

### What does the default input return?

The default input `{"searchUrls": ["https://crozdesk.com/"], "maxResults": 3}` returns the first three accepted review cards on the homepage at run time. On December 17, 2026 run `dmywC99y9JrMOPDii` returned Bluepear, Google Drive and MineTwin. Because the homepage rotates its Recent Community Reviews cards, later runs can list different software; save the run ID with the export.

### Why is `description` null?

Homepage cards carry community review excerpts rather than vendor-authored product summaries. The Actor puts that text in `review_excerpt` and leaves `description` null so a review quote is never mistaken for a product description. The starter adds `description_present` and `review_excerpt_present` so you can filter on both without guessing.

### How many URLs and rows can I request?

`searchUrls` accepts a list of absolute http(s) page URLs (default and prefill `["https://crozdesk.com/"]`). `maxResults` applies separately to each URL, from 1 to 1000; the schema default is 25, its prefill is 10, and the CLI default is 3. Two URLs with `maxResults=10` can return up to 20 rows and caps at `$0.05005` on the Free plan.

### Does the Actor need a Crozdesk account or API key?

No. The Actor requests the supplied public page over HTTP without signing in, running JavaScript or bypassing access controls. You need only a free Apify API token. Follow Crozdesk's current terms and keep source attribution when you reuse excerpts.

### What happens if a page fails or returns no cards?

A failed page after retries fails the run, while rows already saved from earlier URLs remain in the dataset, so a nonempty dataset can be partial. Inspect the run status and log before treating a multi-URL export as complete. A page without recognized `review-excerpt` cards returns zero rows rather than a sentinel row.

### How much does a run cost?

On the Apify Free plan, `$0.00005` for the Actor Start event plus `$0.0025` per result row ($2.50 per 1,000 results), with one start event per GB of memory. The starter requests `memory=512` so the start event is charged once. The default input caps at `$0.00755`; one URL with `maxResults=20` caps at `$0.05005`; two URLs with `maxResults=10` caps at `$0.05005`; one URL with `maxResults=1000` caps at `$2.50005`. The Store page lists "from $2.00 / 1,000 results" on the Gold plan. Preview the request with `--dry-run` before running.

### Can I export the rows to CSV?

Yes. Add `--csv software.csv`. The CSV columns are `source, kind, index, title, url, description, review_excerpt, input_url, source_url, software_slug, canonical_url, description_present, review_excerpt_present, review_excerpt_length, records_returned, unique_software_urls, unique_software_slugs, described_count, review_excerpt_count, missing_review_excerpt_count, average_review_excerpt_length, longest_review_excerpt_length, input_url_count`.

### Can I schedule it or run it from a workflow?

Yes. Save an Apify Task with your `searchUrls` and `maxResults`, schedule it in Apify, or call the documented Apify API endpoint from your own service, cron job, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors. Because the homepage cards rotate, store each run's dataset ID if you need a historical trail.

### Is this an official product of Crozdesk or Apify?

No. This is an independent MIT-licensed starter and an independent Apify Actor that reads public Crozdesk HTML. It is not affiliated with or endorsed by Crozdesk or Apify. Check current Crozdesk terms before commercial use or redistribution.

## Attribution and data source

- Apify Actor: [Crozdesk Software Scraper - SaaS Product Data](https://apify.com/benthepythondev/crozdesk-software-scraper)
- Upstream source: [Crozdesk](https://crozdesk.com/)
- Crawl rules checked: [Crozdesk robots.txt](https://crozdesk.com/robots.txt)
- Independent MIT-licensed starter, not an official Crozdesk or Apify product.

## Related links

- [Crozdesk Software Scraper on Apify Store](https://apify.com/benthepythondev/crozdesk-software-scraper)
- [Actor markdown twin](https://apify.com/benthepythondev/crozdesk-software-scraper.md)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/crozdesk-software-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [SaaSHub Software Scraper](https://apify.com/benthepythondev/saashub-software-scraper)
- [Software Catalog Identity Guide](https://gist.github.com/benthepythondev00/e28968a940fe4195ffb5a997fe309503#file-software-catalog-identities-md)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.

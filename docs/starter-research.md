# Crozdesk Software Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the public Crozdesk homepage, Crozdesk robots.txt and a live Actor run.

## Product facts

- Actor: `benthepythondev/crozdesk-software-scraper` (id `TcEOIa1KnxrnekT7k`), page https://apify.com/benthepythondev/crozdesk-software-scraper
- Live title: "Crozdesk Software Scraper - SaaS Product Data"
- Actor stats from the live API on 2026-12-17: 145 total runs, 2 total users, 0 users in the last 7, 30 and 90 days, 29 of 29 public runs succeeded in the last 30 days, 0 ratings, 0 bookmarks
- Created 2026-07-09T10:03:02.193Z, last modified 2026-11-18T03:16:49.159Z; latest build is `1.0.6` (`soiFKVlWX5vtRuTin`), finished 2026-09-11T08:57:48.214Z, SUCCEEDED
- Live default run options on the Actor: build `latest`, timeout 3600 seconds, memory 4096 MB (the starter pins `memory=512` so the start event is charged once)
- Input schema: `searchUrls` (array of page URLs, default and prefill `["https://crozdesk.com/"]`) and `maxResults` (integer 1 to 1000, default 25, prefill 10). `required` is empty.
- Output: one row per accepted review card with `source`, `kind`, `index`, `title`, `url`, `description`, `review_excerpt`, `input_url` and `source_url`; optional schema fields `company` and `raw` are documented for structured responses
- Live sample run used for example rows: run `dmywC99y9JrMOPDii`, dataset `6Na5TjhY73EXdSG3s`, started 2026-12-17T03:38:07.954Z, finished 2026-12-17T03:38:11.469Z, build `1.0.6` (`soiFKVlWX5vtRuTin`), SUCCEEDED, 3 rows for `{"searchUrls":["https://crozdesk.com/"],"maxResults":3}`
- Store markdown twin on 2026-12-17 reports "from $2.00 / 1,000 results" and 100.0% runs succeeded

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0025 | $0.00225 | $0.002125 | $0.002 | $0.001875 | $0.00175 |

The Free plan price is $2.50 per 1,000 results. The Store page offer "from $2.00 / 1,000 results" is the Gold plan rate; the Diamond plan rate is $1.75 per 1,000 results. The start event is charged once per GB of memory, minimum one event. The pricing started on 2026-07-09 and progressive plan tiers started on 2026-08-02.

## Source behavior verified from crozdesk-software-scraper/apify-actor/src/main.py

- Reads `searchUrls` (or `urls` or `startUrls`, default `https://crozdesk.com/`), accepting a string or list, and `maxResults` with 1 to 1000 bounds applied per URL.
- For each URL, sends `GET` with a browser-like `User-Agent` (`Mozilla/5.0 (compatible; ApifyDataBot/1.0)`), follows redirects and times out at 60 seconds. It retries up to three attempts with linear backoff (2 and 4 seconds) for non-200 responses or request errors.
- Parses HTML with `lxml`, drops `script`, `style`, `noscript` and `svg` nodes, then selects `div` elements whose class token includes `review-excerpt`.
- For each card, reads the first direct child `a` with class token `cus_home-app-name` for the title and `p` with class token `cus_home-app-cat` for the excerpt while excluding text inside nested anchors. It keeps only links whose absolute host is `crozdesk.com`, whose path matches `/software/<slug>` with no fragment and whose scheme is HTTP or HTTPS.
- Sets `description` to `null` on homepage cards and places the snippet in `review_excerpt`, truncated to 1500 characters. It removes duplicate item URLs (query stripped, trailing slash removed) within one response and keeps the first accepted card. Same item across different requested pages can appear more than once, preserving each page's provenance.
- Adds `source` (`crozdesk-software-scraper`), `kind` (`software`), one-based `index`, `input_url` and `source_url` (final URL after redirects).
- A failed page increments a failure counter; after processing all URLs, if any page failed the Actor raises `RuntimeError` while rows already pushed remain. A page with zero recognized cards logs zero results and does not fail the run.
- Uses no proxy, no upstream key, no Crozdesk account, no JavaScript execution and no pagination or cross-run state.

## Observed fields on the live sample run

- All three rows carried `description: null`, `source: "crozdesk-software-scraper"`, `kind: "software"`, `input_url` and `source_url` equal to `https://crozdesk.com/`, and one-based `index` values 1 to 3.
- Row 1: title `Bluepear`, url `https://crozdesk.com/software/bluepear`, review_excerpt begins "it helps brands detect if someone uses their brands without their knowledge..." and ends with the source ellipsis.
- Row 2: title `Google Drive`, url `https://crozdesk.com/software/google-drive`, review_excerpt begins "One thing I really appreciate about Drive is being able to go back to an older version of a document..." and ends with the source ellipsis.
- Row 3: title `MineTwin`, url `https://crozdesk.com/software/minetwin`, review_excerpt begins "MineTwin streamlines the simulation model development process by allowing me to create complex mine layouts..." and ends with the source ellipsis.
- The Actor README dated September 11, 2026 lists Afina Browser, KORONA POS and Maya AI, so the homepage review cards rotate. Preserve the run ID and observation time with every export, and do not treat the sample as a fixed catalog.

## Live upstream probes (2026-12-17)

- `https://crozdesk.com/` answered HTTP 200 with a 163,635 byte HTML page containing the Recent Community Reviews cards that the sample run parsed.
- `https://crozdesk.com/robots.txt` answered HTTP 200 with `User-agent: *`, disallow rules for query/sort parameters and the quote-form embed, and a sitemap pointer to `https://static.crozdesk.com/sitemaps/sitemap.xml`.
- Direct probes to `https://crozdesk.com/software/bluepear` and `https://crozdesk.com/software/google-drive` answered HTTP 403 to the probe user agent, while the homepage and robots file answered 200. The Actor only fetches the supplied homepage page, not the detail links, so the sample run succeeded; do not promise detail-page reachability.
- Terms and privacy paths tried (`/terms`, `/terms-of-service`, `/privacy-policy`, `/legal`) answered HTTP 404 or 429 to the probe. No explicit open-data license was confirmed on checked public pages.
- `https://apify.com/benthepythondev/crozdesk-software-scraper`, its `.md` twin and `/api/openapi` endpoint answered HTTP 200; `https://apify.com/benthepythondev` answered HTTP 200.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store search for `crozdesk software`, `saas software scraper`, `saashub` and `g2 software` returned software-review and software-directory listings. Direct Crozdesk listings were not present in the top results; adjacent software-review listings had wider adoption, while our Actor had 0 monthly users and 2 total users with 29 of 29 public runs succeeded in the last 30 days. Discovery and first-run clarity are the main gaps.

| Actor | Users (30d) | Rating | Notes |
| --- | --- | --- | --- |
| https://apify.com/lergassy/software-reviews-scraper | 55 | 5.0 from 2 ratings | Software Reviews Scraper for Capterra, GetApp and TrustRadius; 138 total users, 895 runs |
| https://apify.com/lergassy/capterra-reviews-scraper | 124 | 5.0 from 1 rating | Capterra reviews with SaaS pros, cons and ratings; 206 total users, 1,716 runs |
| https://apify.com/factden/g2-reviews-scraper | 37 | 5.0 from 8 ratings | G2 software reviews with battlecards and switching data; 389 total users, 3,404 runs |
| https://apify.com/automation-lab/g2-scraper | 355 | 5.0 from 2 ratings | G2 reviews and products scraper; 1,653 total users, 51,666 runs |
| https://apify.com/shahidirfan/saashub-alternatives-scraper | 3 | 5.0 from 2 ratings | SaaSHub alternatives scraper; 12 total users, 296 runs |
| https://apify.com/benthepythondev/saashub-software-scraper (our adjacent Actor) | 1 | No ratings | SaaSHub software directory data; 6 total users, 164 runs |
| https://apify.com/benthepythondev/crozdesk-software-scraper (this Actor) | 0 | No ratings | Crozdesk homepage community review excerpts with a client-side cost cap starter; 145 runs |

The adjacent category shows demand for software-review and software-directory exports, with the most-used G2 listing at 355 users in 30 days and both SaaSHub listings at 1 to 3 users in 30 days. This Actor has no reviews yet; the starter's difference is a runnable Python and Node.js CLI with a `--dry-run` preview, a computed per-URL worst-case charge cap, provenance fields, derived slug/canonical URL and excerpt totals, and preservation of every Actor field.

## Voice of the customer and market context

- No written reviews exist on our Crozdesk Actor, our adjacent SaaSHub Actor or the compared software-review listings at check time; ratings counts above come from the Store API. No Crozdesk-specific customer quote is claimed here.
- Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate (https://www.trustpilot.com/review/apify.com?page=3). Exact category revenue and conversion rates are not public, so this research makes no revenue claim.
- The closest product category is software review and software directory data. The Starter keeps review excerpts separate from product descriptions, states the page fetch is plain HTTP without browser rendering, and exposes a dry-run cost cap before the first paid run.

## Data rights and attribution

- The Actor requests the supplied public Crozdesk page over plain HTTP without signing in, bypassing access controls or using a Crozdesk key. It does not copy competitor code, branding, listing text or review content.
- Crozdesk robots.txt on 2026-12-17 allows general crawling and disallows query, sort and quote-form paths; sitemap is declared at `https://static.crozdesk.com/sitemaps/sitemap.xml`.
- No explicit open-data license was confirmed on checked public pages. Terms, terms-of-service, privacy-policy and legal paths returned HTTP 404 or 429 to the probe. The starter therefore tells users to preserve source attribution, `source_url`, `input_url`, `title`, `url`, `review_excerpt` and the observation time, treat excerpts as source statements rather than verified product facts, and check current Crozdesk terms before redistribution.
- Every row preserves `source`, `input_url` and `source_url`. The starter links only to Apify pages, Apify API documentation and Crozdesk pages. It copies no competitor code, branding, listing text or review content into the package.
- The Actor package metadata paths in `.actor/actor.json` were changed from `./Dockerfile` and `./README.md` to `../Dockerfile` and `../README.md` so apify-cli accepts the package layout. The Actor source and Store listing text were not changed.

## Why a starter for this Actor

- No public starter repository existed for this Actor: `gh api repos/benthepythondev00/starter-crozdesk-software-scraper` returned 404 on 2026-12-17, and no `crozdesk-software-scraper` starter directory existed under `_marketing/ecosystem/`.
- The Actor had 0 monthly users and 2 total users while 29 of 29 public runs succeeded in the last 30 days. The gap is discovery and a clear first run rather than reliability.
- The default input returns 3 homepage review cards, and the cards rotate over time. The starter makes per-URL `maxResults` behavior explicit, shows a dry-run cost cap that scales with URL count, cleans duplicate URLs before spending, and records the run provenance.
- The Actor returns 9 documented row fields and leaves `description` null on homepage cards. The starter adds `software_slug`, `canonical_url`, `description_present`, `review_excerpt_present`, `review_excerpt_length` and run-level URL, slug, excerpt and input-count totals so joins, filtering and spreadsheet exports need less glue code.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `software_slug` | Last path segment when `url` is an http(s) `crozdesk.com/software/<slug>` URL with no fragment, else null |
| `canonical_url` | `https://crozdesk.com/software/<slug>` when a slug is present, else null |
| `description_present` | True when `description` is a non-empty string, false when null or blank |
| `review_excerpt_present` | True when `review_excerpt` is a non-empty string |
| `review_excerpt_length` | Trimmed character count of `review_excerpt`, or 0 when absent |
| `records_returned` | Number of software rows in the run |
| `unique_software_urls` | Distinct non-empty `url` values in the run |
| `unique_software_slugs` | Distinct non-empty `software_slug` values in the run |
| `described_count` | Rows with a non-empty `description` |
| `review_excerpt_count` | Rows with a non-empty `review_excerpt` |
| `missing_review_excerpt_count` | Rows without a review excerpt |
| `average_review_excerpt_length` | Mean excerpt length rounded to 2 decimals, or null for zero rows |
| `longest_review_excerpt_length` | Largest excerpt length in the run, or 0 for zero rows |
| `input_url_count` | Distinct non-empty `input_url` values represented in the rows |

The CLIs also validate and deduplicate `--urls`, clamp `--max-results` to 1 to 1000, compute the Free-plan worst-case `maxTotalChargeUsd` from URL count, `maxResults` and memory, validate memory between 512 and 1024 MB, support JSON and CSV output and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/crozdesk_software_cli.py --urls https://crozdesk.com/ --max-results 3 --dry-run
node node/crozdesk_software_cli.mjs --urls https://crozdesk.com/ --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/crozdesk-software-scraper
- https://api.apify.com/v2/acts/TcEOIa1KnxrnekT7k
- https://apify.com/benthepythondev/crozdesk-software-scraper.md
- https://apify.com/benthepythondev/crozdesk-software-scraper/api/openapi
- https://crozdesk.com/
- https://crozdesk.com/robots.txt
- https://apify.com/lergassy/software-reviews-scraper
- https://apify.com/lergassy/capterra-reviews-scraper
- https://apify.com/factden/g2-reviews-scraper
- https://apify.com/automation-lab/g2-scraper
- https://apify.com/shahidirfan/saashub-alternatives-scraper
- https://apify.com/benthepythondev/saashub-software-scraper
- https://www.trustpilot.com/review/apify.com?page=3
- https://docs.apify.com/platform/actors/monetize/pay-per-event

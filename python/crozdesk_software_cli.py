#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Crozdesk Software Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/crozdesk_software_cli.py
    python3 python/crozdesk_software_cli.py --urls https://crozdesk.com/ --max-results 5
    python3 python/crozdesk_software_cli.py --output software.json --csv software.csv
    python3 python/crozdesk_software_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~crozdesk-software-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/crozdesk-software-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_URLS = ("https://crozdesk.com/",)
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.0025
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
MAX_MEMORY_MB = 1024
CANONICAL_BASE = "https://crozdesk.com/software"

ACTOR_FIELDS = [
    "source",
    "kind",
    "index",
    "title",
    "url",
    "description",
    "review_excerpt",
    "input_url",
    "source_url",
]

DERIVED_FIELDS = [
    "software_slug",
    "canonical_url",
    "description_present",
    "review_excerpt_present",
    "review_excerpt_length",
    "records_returned",
    "unique_software_urls",
    "unique_software_slugs",
    "described_count",
    "review_excerpt_count",
    "missing_review_excerpt_count",
    "average_review_excerpt_length",
    "longest_review_excerpt_length",
    "input_url_count",
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS


def parse_urls(value: Any = None) -> List[str]:
    """Clean, validate and deduplicate source URLs in first-seen order."""
    if value is None:
        parts = list(DEFAULT_URLS)
    elif isinstance(value, str):
        parts = value.replace(",", " ").split()
    else:
        parts = []
        for item in value:
            parts.extend(str(item or "").replace(",", " ").split())
    out: List[str] = []
    for item in parts:
        text = str(item or "").strip()
        if not text or text in out:
            continue
        parsed = urlparse(text)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError(f"searchUrls entries must be absolute http(s) URLs: {text!r}")
        out.append(text)
    if not out:
        raise ValueError("searchUrls must contain at least one URL")
    return out


def build_input(
    urls: Any = DEFAULT_URLS, max_results: Any = DEFAULT_MAX_RESULTS
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    cleaned = parse_urls(urls)
    try:
        max_int = int(max_results)
    except (TypeError, ValueError):
        max_int = DEFAULT_MAX_RESULTS
    return {
        "searchUrls": cleaned,
        "maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int)),
    }


def max_rows(actor_input: Dict[str, Any]) -> int:
    """The Actor applies maxResults per requested URL, so rows can multiply across URLs."""
    urls = actor_input.get("searchUrls") or []
    try:
        limit = int(actor_input.get("maxResults") or 0)
    except (TypeError, ValueError):
        limit = 0
    return max(0, len(urls) * limit)


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus maxResults rows per URL."""
    rows = max_rows(actor_input)
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _round2(value: float) -> float:
    return math.floor(value * 100 + 0.5) / 100


def software_slug(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value.strip():
        return None
    parsed = urlparse(value.strip())
    if parsed.scheme not in ("http", "https") or (parsed.hostname or "").lower() != "crozdesk.com":
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) != 2 or parts[0] != "software" or parsed.fragment:
        return None
    return parts[1]


def canonical_url(value: Any) -> Optional[str]:
    slug = software_slug(value)
    if not slug:
        return None
    return f"{CANONICAL_BASE}/{quote(slug, safe='-_.~')}"


def description_present(row: Dict[str, Any]) -> bool:
    value = row.get("description")
    return isinstance(value, str) and bool(value.strip())


def excerpt_text(row: Dict[str, Any]) -> str:
    value = row.get("review_excerpt")
    return value.strip() if isinstance(value, str) else ""


def review_excerpt_present(row: Dict[str, Any]) -> bool:
    return bool(excerpt_text(row))


def review_excerpt_length(row: Dict[str, Any]) -> int:
    return len(excerpt_text(row))


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "software_slug": software_slug(row.get("url")),
        "canonical_url": canonical_url(row.get("url")),
        "description_present": description_present(row),
        "review_excerpt_present": review_excerpt_present(row),
        "review_excerpt_length": review_excerpt_length(row),
    }


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    urls = {
        str(row.get("url")).strip()
        for row in rows
        if isinstance(row.get("url"), str) and str(row.get("url")).strip()
    }
    slugs = {
        slug
        for slug in (software_slug(row.get("url")) for row in rows)
        if slug
    }
    input_urls = {
        str(row.get("input_url")).strip()
        for row in rows
        if isinstance(row.get("input_url"), str) and str(row.get("input_url")).strip()
    }
    lengths = [review_excerpt_length(row) for row in rows]
    excerpt_count = sum(1 for row in rows if review_excerpt_present(row))
    average = _round2(sum(lengths) / len(lengths)) if lengths else None
    if average is not None and average.is_integer():
        average = int(average)
    return {
        "records_returned": len(rows),
        "unique_software_urls": len(urls),
        "unique_software_slugs": len(slugs),
        "described_count": sum(1 for row in rows if description_present(row)),
        "review_excerpt_count": excerpt_count,
        "missing_review_excerpt_count": len(rows) - excerpt_count,
        "average_review_excerpt_length": average,
        "longest_review_excerpt_length": max(lengths) if lengths else 0,
        "input_url_count": len(input_urls),
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived software fields plus run totals."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-crozdesk-software-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 software records returned"
    stats = run_stats(rows)
    return (
        f"{stats['records_returned']} software record(s), "
        f"{stats['unique_software_slugs']} unique slug(s), "
        f"{stats['review_excerpt_count']} with a community review excerpt"
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch Crozdesk software review cards with the Crozdesk Software Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--urls",
        default=",".join(DEFAULT_URLS),
        help='Comma or space separated Crozdesk page URLs (default "https://crozdesk.com/")',
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum rows per URL, 1-1000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB, 512-1024 (default 512)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    try:
        payload = build_input(urls=args.urls, max_results=args.max_results)
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                    "estimated_max_rows": max_rows(payload),
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

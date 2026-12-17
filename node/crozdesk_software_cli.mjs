#!/usr/bin/env node
// Zero-dependency CLI starter for the Crozdesk Software Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/crozdesk_software_cli.mjs
//   node node/crozdesk_software_cli.mjs --urls https://crozdesk.com/ --max-results 5
//   node node/crozdesk_software_cli.mjs --output software.json --csv software.csv
//   node node/crozdesk_software_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~crozdesk-software-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/crozdesk-software-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_URLS = ["https://crozdesk.com/"];
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.0025;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const MAX_MEMORY_MB = 1024;
const CANONICAL_BASE = "https://crozdesk.com/software";

const ACTOR_FIELDS = [
  "source",
  "kind",
  "index",
  "title",
  "url",
  "description",
  "review_excerpt",
  "input_url",
  "source_url",
];

const DERIVED_FIELDS = [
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
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

function parseUrls(value = null) {
  let parts = [];
  if (value === null || value === undefined) {
    parts = [...DEFAULT_URLS];
  } else if (Array.isArray(value)) {
    for (const item of value) {
      parts.push(...String(item ?? "").replaceAll(",", " ").split(/\s+/));
    }
  } else {
    parts = String(value).replaceAll(",", " ").split(/\s+/);
  }
  const out = [];
  for (const item of parts) {
    const text = String(item ?? "").trim();
    if (!text || out.includes(text)) continue;
    let parsed;
    try {
      parsed = new URL(text);
    } catch {
      throw new Error(`searchUrls entries must be absolute http(s) URLs: ${text}`);
    }
    if (!["http:", "https:"].includes(parsed.protocol) || !parsed.host) {
      throw new Error(`searchUrls entries must be absolute http(s) URLs: ${text}`);
    }
    out.push(text);
  }
  if (!out.length) throw new Error("searchUrls must contain at least one URL");
  return out;
}

function parseIntStrict(value, fallback) {
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && /^[+-]?\d+$/.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return fallback;
}

function buildInput(urls = DEFAULT_URLS, maxResults = DEFAULT_MAX_RESULTS) {
  const cleaned = parseUrls(urls);
  const maxInt = parseIntStrict(maxResults, DEFAULT_MAX_RESULTS);
  return {
    searchUrls: cleaned,
    maxResults: Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt)),
  };
}

function maxRows(actorInput) {
  const urls = Array.isArray(actorInput.searchUrls) ? actorInput.searchUrls : [];
  const limit = Math.max(0, parseIntStrict(actorInput.maxResults, 0));
  return Math.max(0, urls.length * limit);
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = maxRows(actorInput);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + rows * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function round2(value) {
  return Math.floor(value * 100 + 0.5) / 100;
}

function softwareSlug(value) {
  if (typeof value !== "string" || !value.trim()) return null;
  let parsed;
  try {
    parsed = new URL(value.trim());
  } catch {
    return null;
  }
  if (!["http:", "https:"].includes(parsed.protocol)) return null;
  if (parsed.hostname.toLowerCase() !== "crozdesk.com") return null;
  if (parsed.hash) return null;
  const parts = parsed.pathname.split("/").filter(Boolean);
  if (parts.length !== 2 || parts[0] !== "software") return null;
  return decodeURIComponent(parts[1]);
}

function canonicalUrl(value) {
  const slug = softwareSlug(value);
  return slug ? `${CANONICAL_BASE}/${encodeURIComponent(slug)}` : null;
}

function descriptionPresent(row) {
  return typeof row.description === "string" && Boolean(row.description.trim());
}

function excerptText(row) {
  return typeof row.review_excerpt === "string" ? row.review_excerpt.trim() : "";
}

function reviewExcerptPresent(row) {
  return Boolean(excerptText(row));
}

function reviewExcerptLength(row) {
  return excerptText(row).length;
}

function rowFields(row) {
  return {
    software_slug: softwareSlug(row.url),
    canonical_url: canonicalUrl(row.url),
    description_present: descriptionPresent(row),
    review_excerpt_present: reviewExcerptPresent(row),
    review_excerpt_length: reviewExcerptLength(row),
  };
}

function runStats(rows) {
  const urls = new Set(
    rows
      .map((row) => (typeof row.url === "string" ? row.url.trim() : ""))
      .filter((value) => value),
  );
  const slugs = new Set(rows.map((row) => softwareSlug(row.url)).filter((value) => value));
  const inputUrls = new Set(
    rows
      .map((row) => (typeof row.input_url === "string" ? row.input_url.trim() : ""))
      .filter((value) => value),
  );
  const lengths = rows.map((row) => reviewExcerptLength(row));
  const excerptCount = rows.filter((row) => reviewExcerptPresent(row)).length;
  const average = lengths.length
    ? round2(lengths.reduce((sum, value) => sum + value, 0) / lengths.length)
    : null;
  return {
    records_returned: rows.length,
    unique_software_urls: urls.size,
    unique_software_slugs: slugs.size,
    described_count: rows.filter((row) => descriptionPresent(row)).length,
    review_excerpt_count: excerptCount,
    missing_review_excerpt_count: rows.length - excerptCount,
    average_review_excerpt_length: average,
    longest_review_excerpt_length: lengths.length ? Math.max(...lengths) : 0,
    input_url_count: inputUrls.size,
  };
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 software records returned";
  const stats = runStats(rows);
  return (
    `${stats.records_returned} software record(s), ` +
    `${stats.unique_software_slugs} unique slug(s), ` +
    `${stats.review_excerpt_count} with a community review excerpt`
  );
}

function parseArgs(argv) {
  const args = {
    urls: DEFAULT_URLS.join(","),
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--urls", "urls"],
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Fetch Crozdesk software review cards with the Crozdesk Software Scraper Apify Actor.",
      "",
      "Options:",
      '  --urls URLS          Comma or space separated Crozdesk page URLs (default "https://crozdesk.com/")',
      "  --max-results N      Maximum rows per URL, 1-1000 (default 3)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB, 512-1024 (default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-crozdesk-software-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    fail(`--memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
  }
  let payload;
  try {
    payload = buildInput(args.urls, args.maxResults);
  } catch (error) {
    fail(error.message);
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
          estimated_max_rows: maxRows(payload),
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();

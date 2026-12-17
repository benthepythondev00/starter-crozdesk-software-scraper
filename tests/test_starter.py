import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import crozdesk_software_cli  # noqa: E402

RAW_ROWS = [
    {
        "source": "crozdesk-software-scraper",
        "kind": "software",
        "index": 1,
        "title": "Bluepear",
        "url": "https://crozdesk.com/software/bluepear",
        "description": None,
        "review_excerpt": (
            "it helps brands detect if someone uses their brands without their knowledge, "
            "or it could also help with trademark det..."
        ),
        "input_url": "https://crozdesk.com/",
        "source_url": "https://crozdesk.com/",
    },
    {
        "source": "crozdesk-software-scraper",
        "kind": "software",
        "index": 2,
        "title": "Google Drive",
        "url": "https://crozdesk.com/software/google-drive",
        "description": None,
        "review_excerpt": (
            "One thing I really appreciate about Drive is being able to go back to an older "
            "version of a document. It's one of tho..."
        ),
        "input_url": "https://crozdesk.com/",
        "source_url": "https://crozdesk.com/",
    },
    {
        "source": "crozdesk-software-scraper",
        "kind": "software",
        "index": 3,
        "title": "MineTwin",
        "url": "https://crozdesk.com/software/minetwin",
        "description": None,
        "review_excerpt": (
            "MineTwin streamlines the simulation model development process by allowing me to "
            "create complex mine layouts from just..."
        ),
        "input_url": "https://crozdesk.com/",
        "source_url": "https://crozdesk.com/",
    },
]

INCOMPLETE_ROW = {
    "source": "crozdesk-software-scraper",
    "kind": "software",
    "index": 1,
    "title": None,
    "url": "https://other.example/software/not-crozdesk",
    "description": "  ",
    "review_excerpt": None,
    "input_url": "",
    "source_url": "https://crozdesk.com/",
}


class CrozdeskSoftwareStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamping(self) -> None:
        self.assertEqual(
            crozdesk_software_cli.build_input(),
            {"searchUrls": ["https://crozdesk.com/"], "maxResults": 3},
        )
        self.assertEqual(
            crozdesk_software_cli.build_input("https://crozdesk.com/, https://crozdesk.com/", 5000),
            {"searchUrls": ["https://crozdesk.com/"], "maxResults": 1000},
        )
        self.assertEqual(
            crozdesk_software_cli.build_input([" https://crozdesk.com/ "], 0),
            {"searchUrls": ["https://crozdesk.com/"], "maxResults": 1},
        )
        self.assertEqual(
            crozdesk_software_cli.build_input("https://crozdesk.com/", "not-a-number"),
            {"searchUrls": ["https://crozdesk.com/"], "maxResults": 3},
        )
        self.assertEqual(
            crozdesk_software_cli.build_input(None, "-4"),
            {"searchUrls": ["https://crozdesk.com/"], "maxResults": 1},
        )
        for bad in ("", " , ", [], "   ", "crozdesk.com", "ftp://crozdesk.com/"):
            with self.assertRaises(ValueError):
                crozdesk_software_cli.build_input(bad, 3)

    def test_estimate_cap_and_run_url(self) -> None:
        default = crozdesk_software_cli.build_input()
        self.assertAlmostEqual(crozdesk_software_cli.estimate_cap(default), 0.00755, places=6)
        twenty = crozdesk_software_cli.build_input(max_results=20)
        self.assertAlmostEqual(crozdesk_software_cli.estimate_cap(twenty), 0.05005, places=6)
        two_urls = crozdesk_software_cli.build_input(
            "https://crozdesk.com/, https://crozdesk.com/software/",
            10,
        )
        self.assertAlmostEqual(crozdesk_software_cli.estimate_cap(two_urls), 0.05005, places=6)
        maximum = crozdesk_software_cli.build_input("https://crozdesk.com/", 1000)
        self.assertAlmostEqual(crozdesk_software_cli.estimate_cap(maximum), 2.50005, places=6)
        self.assertAlmostEqual(
            crozdesk_software_cli.estimate_cap(default, memory_mb=2048),
            0.0076,
            places=6,
        )
        url = crozdesk_software_cli.build_run_url(max_charge_usd=0.00755, memory_mb=512)
        self.assertIn(
            "/acts/benthepythondev~crozdesk-software-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00755", url)
        self.assertIn("memory=512", url)

    def test_slug_canonical_and_presence_helpers(self) -> None:
        self.assertEqual(
            crozdesk_software_cli.software_slug("https://crozdesk.com/software/bluepear"),
            "bluepear",
        )
        self.assertEqual(
            crozdesk_software_cli.software_slug("https://crozdesk.com/software/google-drive/"),
            "google-drive",
        )
        self.assertEqual(
            crozdesk_software_cli.canonical_url("https://crozdesk.com/software/minetwin"),
            "https://crozdesk.com/software/minetwin",
        )
        for bad in (
            None,
            "",
            "https://other.example/software/bluepear",
            "https://crozdesk.com/blog/bluepear",
            "https://crozdesk.com/software/",
            "https://crozdesk.com/software/a/b",
            "https://crozdesk.com/software/bluepear#reviews",
            "javascript:alert(1)",
        ):
            self.assertIsNone(crozdesk_software_cli.software_slug(bad), bad)
            self.assertIsNone(crozdesk_software_cli.canonical_url(bad), bad)
        self.assertFalse(crozdesk_software_cli.description_present({"description": None}))
        self.assertFalse(crozdesk_software_cli.description_present({"description": "  "}))
        self.assertTrue(crozdesk_software_cli.description_present({"description": "Summary"}))
        self.assertFalse(
            crozdesk_software_cli.review_excerpt_present({"review_excerpt": None})
        )
        self.assertTrue(
            crozdesk_software_cli.review_excerpt_present({"review_excerpt": " text "})
        )
        self.assertEqual(
            crozdesk_software_cli.review_excerpt_length({"review_excerpt": " text "}),
            4,
        )
        self.assertEqual(
            crozdesk_software_cli.review_excerpt_length({"review_excerpt": None}),
            0,
        )

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        rows = crozdesk_software_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["title"], "Bluepear")
        self.assertIsNone(first["description"])
        self.assertEqual(first["software_slug"], "bluepear")
        self.assertEqual(
            first["canonical_url"],
            "https://crozdesk.com/software/bluepear",
        )
        self.assertFalse(first["description_present"])
        self.assertTrue(first["review_excerpt_present"])
        self.assertEqual(first["review_excerpt_length"], len(RAW_ROWS[0]["review_excerpt"]))
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_software_urls"], 3)
        self.assertEqual(first["unique_software_slugs"], 3)
        self.assertEqual(first["described_count"], 0)
        self.assertEqual(first["review_excerpt_count"], 3)
        self.assertEqual(first["missing_review_excerpt_count"], 0)
        self.assertEqual(first["longest_review_excerpt_length"], max(
            len(row["review_excerpt"]) for row in RAW_ROWS
        ))
        self.assertEqual(first["input_url_count"], 1)
        self.assertEqual(
            first["average_review_excerpt_length"],
            crozdesk_software_cli._round2(
                sum(len(row["review_excerpt"]) for row in RAW_ROWS) / 3
            ),
        )

        edge = crozdesk_software_cli.normalize_rows([INCOMPLETE_ROW, RAW_ROWS[0]])
        self.assertEqual(edge[0]["records_returned"], 2)
        self.assertEqual(edge[0]["unique_software_urls"], 2)
        self.assertEqual(edge[0]["unique_software_slugs"], 1)
        self.assertEqual(edge[0]["described_count"], 0)
        self.assertEqual(edge[0]["review_excerpt_count"], 1)
        self.assertEqual(edge[0]["missing_review_excerpt_count"], 1)
        self.assertEqual(edge[0]["input_url_count"], 1)
        self.assertIsNone(edge[0]["software_slug"])
        self.assertIsNone(edge[0]["canonical_url"])
        self.assertEqual(edge[0]["review_excerpt_length"], 0)
        self.assertEqual(crozdesk_software_cli.normalize_rows([]), [])
        self.assertEqual(crozdesk_software_cli.normalize_rows([{"not": "a card"}])[0]["records_returned"], 1)

    def test_csv_output(self) -> None:
        rows = crozdesk_software_cli.normalize_rows(RAW_ROWS)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "software.csv"
            crozdesk_software_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed = list(csv.DictReader(handle))
        self.assertEqual(len(parsed), 3)
        self.assertEqual(
            list(parsed[0].keys()),
            crozdesk_software_cli.ACTOR_FIELDS + crozdesk_software_cli.DERIVED_FIELDS,
        )
        self.assertEqual(parsed[0]["title"], "Bluepear")
        self.assertEqual(parsed[0]["description"], "")
        self.assertEqual(parsed[0]["description_present"], "false")
        self.assertEqual(parsed[0]["review_excerpt_present"], "true")
        self.assertEqual(parsed[0]["canonical_url"], "https://crozdesk.com/software/bluepear")

    def test_cli_dry_run_matches_python_and_node(self) -> None:
        args = [
            "--urls",
            "https://crozdesk.com/",
            "--max-results",
            "20",
            "--max-charge",
            "0.05",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/crozdesk_software_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/crozdesk_software_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(
            py_payload["input"],
            {"searchUrls": ["https://crozdesk.com/"], "maxResults": 20},
        )
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.05, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.05005, places=6)
        self.assertEqual(py_payload["estimated_max_rows"], 20)
        self.assertIn("memory=512", py_payload["url"])
        self.assertIn("maxTotalChargeUsd=0.05000", py_payload["url"])

    def test_cli_default_dry_run_cap_and_invalid_input(self) -> None:
        for cmd in (
            [sys.executable, "python/crozdesk_software_cli.py", "--dry-run"],
            ["node", "node/crozdesk_software_cli.mjs", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(
                payload["input"],
                {"searchUrls": ["https://crozdesk.com/"], "maxResults": 3},
            )
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00755, places=6)
            self.assertEqual(payload["estimated_max_rows"], 3)
        for cmd in (
            [sys.executable, "python/crozdesk_software_cli.py", "--urls", "not a url", "--dry-run"],
            ["node", "node/crozdesk_software_cli.mjs", "--urls", "not a url", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Input error", result.stderr)

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(sample, crozdesk_software_cli.normalize_rows(RAW_ROWS))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sample_input,
            {"searchUrls": ["https://crozdesk.com/"], "maxResults": 3},
        )
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "TcEOIa1KnxrnekT7k")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/crozdesk-software-scraper")
        self.assertEqual(snapshot["actor"]["title"], "Crozdesk Software Scraper - SaaS Product Data")
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.0025, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.002, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.00175, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=7)
        self.assertEqual(snapshot["sampleRun"]["runId"], "dmywC99y9JrMOPDii")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "6Na5TjhY73EXdSG3s")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.6")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 4096)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads((ROOT / "schema/input-schema.json").read_text(encoding="utf-8"))
        self.assertEqual(
            input_schema["properties"]["searchUrls"]["default"],
            ["https://crozdesk.com/"],
        )
        self.assertEqual(
            input_schema["properties"]["searchUrls"]["prefill"],
            ["https://crozdesk.com/"],
        )
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 25)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 10)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads((ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8"))
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(
            fields,
            [
                "title",
                "url",
                "description",
                "review_excerpt",
                "source",
                "kind",
                "index",
                "input_url",
                "source_url",
            ],
        )
        output_schema = json.loads((ROOT / "schema/output-schema.json").read_text(encoding="utf-8"))
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/crozdesk-software-scraper",
            "python/crozdesk_software_cli.py",
            "node/crozdesk_software_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "searchUrls",
            "crozdesk.com",
            "review_excerpt",
            "canonical_url",
            "0.00755",
            "0.05005",
            "2.50005",
            "Bluepear",
        ):
            self.assertIn(needle, readme)
        skill = (ROOT / "skills/crozdesk-software-scraper-starter/SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(skill.startswith("---\nname: crozdesk-software-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("Crozdesk Software Scraper", llms)
        self.assertIn("searchUrls", llms)
        self.assertIn("review_excerpt", llms)
        self.assertIn("crozdesk.com", llms)


if __name__ == "__main__":
    unittest.main()

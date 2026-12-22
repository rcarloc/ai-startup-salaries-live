import json
import pathlib
import tempfile
import unittest

from scripts.build_dataset import compute_diff, parse_ashby_job, write_outputs


class TestDatasetBuilder(unittest.TestCase):
    def test_parse_ashby_job_salary_and_equity(self):
        raw = {
            "id": "abc-1",
            "title": "Staff ML Engineer",
            "department": "Research",
            "location": "San Francisco",
            "isRemote": False,
            "isListed": True,
            "publishedAt": "2026-12-20T00:00:00Z",
            "jobUrl": "https://jobs.ashbyhq.com/openai/abc-1",
            "compensation": {
                "compensationTierSummary": "$290K - $440K • Offers Equity",
                "summaryComponents": [
                    {"compensationType": "EquityPercentage", "minValue": 0.1, "maxValue": 0.5, "currencyCode": "USD"},
                    {"compensationType": "Salary", "minValue": 290000, "maxValue": 440000, "currencyCode": "USD"},
                ],
            },
        }
        job = parse_ashby_job(raw, "openai")
        self.assertIsNotNone(job)
        self.assertEqual(job["company"], "OpenAI")
        self.assertEqual(job["salaryMin"], 290000.0)
        self.assertEqual(job["salaryMax"], 440000.0)
        self.assertEqual(job["currency"], "USD")
        self.assertTrue(job["offersEquity"])

    def test_diff_and_outputs(self):
        j1 = parse_ashby_job({"id": "1", "title": "Role A", "compensation": {"summaryComponents": [{"compensationType": "Salary", "minValue": 200000, "maxValue": 250000, "currencyCode": "USD"}]}}, "ramp")
        j2 = parse_ashby_job({"id": "2", "title": "Role B", "compensation": {"summaryComponents": [{"compensationType": "Salary", "minValue": 300000, "maxValue": 350000, "currencyCode": "USD"}]}}, "openai")
        diff = compute_diff([j1], [j2], "2026-12-22T00:00:00Z")
        self.assertEqual(diff["addedCount"], 1)
        self.assertEqual(diff["removedCount"], 1)
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            summary = write_outputs([j1, j2], "2026-12-22T00:00:00Z", out_root=root)
            self.assertEqual(summary["totalJobs"], 2)
            self.assertEqual(summary["salariedJobs"], 2)
            html_out = (root / "docs" / "index.html").read_text(encoding="utf-8")
            self.assertIn("Role B", html_out)
            self.assertIn("OpenAI", html_out)
            self.assertIn('"@type": "Dataset"', html_out)
            rows = json.loads((root / "data" / "salaries-latest.json").read_text(encoding="utf-8"))
            self.assertEqual(rows[0]["company"], "OpenAI")


if __name__ == "__main__":
    unittest.main()

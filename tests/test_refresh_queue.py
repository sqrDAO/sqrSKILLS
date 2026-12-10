"""The weekly refresh's entry selection (scripts/refresh_queue.py), and its wiring."""
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import refresh_queue  # noqa: E402
from test_refresh_workflow import WORKFLOW, shell, step_blocks  # noqa: E402

TODAY = dt.date(2026, 12, 10)


def entry(entry_id, last_verified, notes="", status="open", cadence="cohort-based"):
    return {"id": entry_id, "status": status, "cadence": cadence,
            "notes": notes, "last_verified": last_verified}


class DatesInTests(unittest.TestCase):
    ANCHOR = dt.date(2026, 11, 3)

    def test_reads_the_ways_the_roster_writes_dates(self):
        text = ("ALL19 (starting Jan 11, 2027) has a regular deadline of November 18, 2026. "
                "Idea submission runs 12 October to 19 November 2026; Pitching Day is "
                "30 November. Wave 8 ended Aug 31st. Event on 2026-12-11.")
        self.assertEqual(refresh_queue.dates_in(text, self.ANCHOR), [
            dt.date(2027, 1, 11), dt.date(2026, 11, 18), dt.date(2026, 10, 12),
            dt.date(2026, 11, 19), dt.date(2026, 11, 30), dt.date(2026, 8, 31),
            dt.date(2026, 12, 11)])

    def test_a_yearless_date_takes_the_year_nearest_the_last_check(self):
        # "by January 27" written in November means next January, not last.
        self.assertEqual(refresh_queue.dates_in("apply by January 27", self.ANCHOR),
                         [dt.date(2027, 1, 27)])
        self.assertEqual(refresh_queue.dates_in("closed Sep 1", dt.date(2026, 9, 28)),
                         [dt.date(2026, 9, 1)])

    def test_checked_stamps_and_non_dates_are_ignored(self):
        text = ("Checked 2026-11-02: Season 15, $400k at $4M, 3 cohorts a year, "
                "you may apply. checked on 2026-11-20 again.")
        self.assertEqual(refresh_queue.dates_in(text, self.ANCHOR), [])


class SelectTests(unittest.TestCase):
    def test_a_recently_verified_entry_with_a_lapsed_deadline_goes_first(self):
        # The #96 shape: verified recently, so oldest-first never picked it.
        entries = [entry(f"old-{i:02}", "2026-08-01") for i in range(20)]
        entries.append(entry("alliance-dao", "2026-11-03",
                             "Regular deadline of November 18, 2026."))
        result = refresh_queue.select(entries, TODAY, 15)
        self.assertEqual(result["selected"][0],
                         {"id": "alliance-dao", "reason": "lapsed", "dates": ["2026-11-18"]})
        self.assertEqual(len(result["selected"]), 15)
        self.assertEqual([p["id"] for p in result["selected"][1:]],
                         [f"old-{i:02}" for i in range(14)])

    def test_only_dates_that_passed_since_the_last_check_count(self):
        entries = [
            # Already past when verified: the note speaks of it as past.
            entry("past-at-check", "2026-10-19", "The deadline of September 14, 2026 has passed."),
            # Still ahead.
            entry("upcoming", "2026-11-03", "Apply by January 27."),
            # Today is not yet past.
            entry("today", "2026-11-03", "Deadline December 10, 2026."),
            # Closed and unknown entries are not claiming to be open.
            entry("closed", "2026-09-01", "Ended November 30, 2026.", status="closed"),
            entry("unknown", "2026-09-01", "Ended November 30, 2026.", status="unknown"),
            # Rolling counts, and a date in the cadence counts.
            entry("rolling", "2026-09-28", status="rolling", cadence="next event Nov 30"),
        ]
        result = refresh_queue.select(entries, TODAY, 15)
        self.assertEqual(result["lapsed"], [{"id": "rolling", "dates": ["2026-11-30"]}])

    def test_oldest_fill_puts_closed_last_among_equal_dates_and_ties_on_id(self):
        entries = [entry("b", "2026-09-01", status="closed"), entry("c", "2026-09-01"),
                   entry("a", "2026-09-01", status="unknown"), entry("d", "2026-08-01", status="closed")]
        result = refresh_queue.select(entries, TODAY, 3)
        self.assertEqual([p["id"] for p in result["selected"]], ["d", "a", "c"])

    def test_lapsed_entries_over_the_cap_are_reported(self):
        entries = [entry(f"e{i}", "2026-11-01", f"Deadline Nov {10 + i}, 2026.") for i in range(4)]
        result = refresh_queue.select(entries, TODAY, 2)
        self.assertEqual([p["id"] for p in result["selected"]], ["e0", "e1"])
        self.assertEqual(result["lapsed_over_cap"], ["e2", "e3"])

    def test_github_output_lists_only_safe_ids(self):
        entries = [entry("ok-id", "2026-11-01", "Deadline Nov 18, 2026."),
                   entry("bad id`$(x)", "2026-01-01")]
        lines = refresh_queue.github_lines(refresh_queue.select(entries, TODAY, 15))
        self.assertEqual(lines, "queue=ok-id\nlapsed=ok-id (2026-11-18)\n")
        self.assertEqual(refresh_queue.github_lines({"selected": []}),
                         "queue=none\nlapsed=none\n")


class WorkflowWiringTests(unittest.TestCase):
    def test_the_queue_step_runs_before_the_web3_leg_and_feeds_its_prompt(self):
        steps = WORKFLOW.split("      - name: ")[1:]
        names = [block.splitlines()[0] for block in steps]
        queue = names.index("Pick web3 entries to re-check")
        self.assertEqual(names[queue + 1], "Refresh web3-opportunities")
        self.assertIn("id: web3_queue", steps[queue])
        prompt = steps[queue + 1]
        self.assertIn("${{ steps.web3_queue.outputs.queue }}", prompt)
        self.assertIn("${{ steps.web3_queue.outputs.lapsed }}", prompt)
        self.assertNotIn("those with the oldest", prompt)

    def test_the_queue_step_shell_writes_both_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "scripts").mkdir()
            (root / "scripts" / "refresh_queue.py").write_bytes(
                (ROOT / "scripts" / "refresh_queue.py").read_bytes())
            roster = root / "web3-opportunities" / "data" / "web3_opportunities.json"
            roster.parent.mkdir(parents=True)
            roster.write_text(json.dumps({"opportunities": [
                entry("lapsed", "2026-01-02", "Deadline Jan 3, 2026."),
                entry("fresh", "2099-01-01")]}))
            output = root / "github_output"
            block = shell(step_blocks("Pick web3 entries to re-check")[0])
            subprocess.run(["bash", "-e", "-c", block], cwd=root, check=True, capture_output=True,
                           env={**os.environ, "GITHUB_OUTPUT": str(output)})
            self.assertEqual(output.read_text(),
                             "queue=lapsed, fresh\nlapsed=lapsed (2026-01-03)\n")


if __name__ == "__main__":
    unittest.main()

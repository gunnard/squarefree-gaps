#!/usr/bin/env python3
"""Tests for scripts/campaign.py — the resumable segmented runner.

Run: python3 -m unittest tests.test_campaign -v

Uses the compiled engine on tiny ranges so the whole suite is ~1s.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "campaign.py"
BIN = ROOT / "engine" / "build" / "sqfgap"


def run_campaign(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )


def read_gaps(path: Path) -> list[tuple[int, int]]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            rec = json.loads(line)
            out.append((int(rec["start"]), int(rec["length"])))
    return out


class CampaignHarness(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.state = self.tmp / "state.json"
        self.out = self.tmp / "gaps.jsonl"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def base_args(self, *, end: int = 2000, segment: int = 500,
                  min_length: int = 5, engine: int = 1) -> list[str]:
        return [
            "--start", "2", "--end", str(end),
            "--min-length", str(min_length),
            "--segment", str(segment),
            "--engine", str(engine),
            "--binary", str(BIN),
            "--state", str(self.state),
            "--out", str(self.out),
        ]

    def test_full_run_finds_known_gaps(self) -> None:
        res = run_campaign(*self.base_args())
        self.assertEqual(res.returncode, 0, res.stderr)
        state = json.loads(self.state.read_text())
        self.assertEqual(state["next_start"], 2001)
        gaps = read_gaps(self.out)
        self.assertIn((844, 5), gaps)
        self.assertIn((1680, 5), gaps)
        self.assertEqual(len(gaps), len(set(gaps)), "duplicate gap records")

    def test_resume_after_max_segments_is_duplicate_free(self) -> None:
        first = run_campaign(*self.base_args(), "--max-segments", "2")
        self.assertEqual(first.returncode, 0, first.stderr)
        state = json.loads(self.state.read_text())
        self.assertLess(state["next_start"], 2001)

        second = run_campaign(*self.base_args())
        self.assertEqual(second.returncode, 0, second.stderr)
        state = json.loads(self.state.read_text())
        self.assertEqual(state["next_start"], 2001)
        gaps = read_gaps(self.out)
        self.assertEqual(len(gaps), len(set(gaps)), "duplicate after resume")
        self.assertEqual(gaps.count((844, 5)), 1)

    def test_extend_end_resumes_from_checkpoint(self) -> None:
        done = run_campaign(*self.base_args(end=1000))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(self.state.read_text())["next_start"], 1001)

        extended = run_campaign(*self.base_args(end=2000))
        self.assertEqual(extended.returncode, 0, extended.stderr)
        state = json.loads(self.state.read_text())
        self.assertEqual(state["end"], 2000)
        self.assertEqual(state["next_start"], 2001)
        self.assertIn((1680, 5), read_gaps(self.out))

    def test_shrinking_end_is_refused(self) -> None:
        done = run_campaign(*self.base_args(end=2000))
        self.assertEqual(done.returncode, 0, done.stderr)
        smaller = run_campaign(*self.base_args(end=1000))
        self.assertNotEqual(smaller.returncode, 0)
        self.assertIn("smaller than the state", smaller.stderr)

    def test_status_reports_progress(self) -> None:
        run_campaign(*self.base_args(end=1000))
        status = run_campaign("--status", "--state", str(self.state),
                              "--out", str(self.out))
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertIn("next_start", status.stdout)
        self.assertIn("1,001", status.stdout)

    def test_parallel_runner_merges_and_dedupes(self) -> None:
        state_dir = self.tmp / "par"
        out = self.tmp / "par_gaps.jsonl"
        res = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "campaign_parallel.py"),
             "--start", "2", "--end", "2000", "--workers", "4",
             "--min-length", "5", "--segment", "500", "--engine", "1",
             "--binary", str(BIN), "--state-dir", str(state_dir),
             "--out", str(out)],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        gaps = read_gaps(out)
        self.assertIn((844, 5), gaps)
        self.assertIn((1680, 5), gaps)
        self.assertEqual(len(gaps), len(set(gaps)), "duplicate after merge")


if __name__ == "__main__":
    unittest.main()

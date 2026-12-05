"""Oracle self-tests — Milestone 1 correctness gate.

Run: python3 -m unittest tests.test_oracle -v

The fast tests cover semantics; the two "known table" tests reproduce
published Qgap values by pure scanning and take ~1 minute combined.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "oracle"))

from qgap import first_gap_at_least, first_gap_exact  # noqa: E402
from sqf import is_exact_gap_start, is_square_free, is_square_free_run  # noqa: E402


class SquareFreeClassification(unittest.TestCase):
    def test_known_small_values(self):
        squarefree = [1, 2, 3, 5, 6, 7, 10, 11, 13, 14, 15, 17, 19, 21, 22, 23,
                      26, 29, 30, 31, 33, 34, 35, 37, 38, 39, 41, 42, 43]
        not_squarefree = [4, 8, 9, 12, 16, 18, 20, 24, 25, 27, 28, 32, 36, 40,
                          44, 45, 48, 49, 50, 52, 54, 56, 63]
        for n in squarefree:
            self.assertTrue(is_square_free(n), f"{n} should be square-free")
        for n in not_squarefree:
            self.assertFalse(is_square_free(n), f"{n} should NOT be square-free")

    def test_one_is_square_free(self):
        self.assertTrue(is_square_free(1))

    def test_invalid_input(self):
        for bad in (0, -1, -100):
            with self.assertRaises(ValueError):
                is_square_free(bad)

    def test_large_boundary(self):
        # 10^12 + 1: just past the cached-prime-table comfort zone.
        # 1000000000001 = 101 * 9901 * ... check parity of expectation via a
        # known value: 999999999999 (= 3*3*3*7*11*13*19*52579... has 3^2) is
        # not square-free; 999999999998 is even but 2 divides only once
        # (999999999998 = 2 * 499999999999, and 499999999999 is odd) so it is
        # square-free unless another square divides it.
        self.assertFalse(is_square_free(999_999_999_999))  # 9 | 999999999999
        self.assertTrue(is_square_free(999_999_999_998))

    def test_run_and_exact_gap_helpers(self):
        self.assertTrue(is_square_free_run(8, 2))      # 8, 9
        self.assertFalse(is_square_free_run(8, 3))     # 10 is square-free
        self.assertTrue(is_exact_gap_start(8, 2))      # 7 and 10 square-free
        # A window inside a longer run must NOT be an exact gap start:
        # 242..245 is a run of 4; the window 243..244 has 242 non-square-free
        # on its left.
        self.assertTrue(is_square_free_run(243, 2))
        self.assertFalse(is_exact_gap_start(243, 2))


class KnownTableReproduction(unittest.TestCase):
    """Reproduce published Qgap values by pure scanning (Milestone 1 gate)."""

    def test_qgap_1_through_6_fast(self):
        known = {1: 4, 2: 8, 3: 48, 4: 242, 5: 844, 6: 22020}
        for length, expected in known.items():
            self.assertEqual(first_gap_exact(length), expected,
                             f"Qgap({length}) mismatch")

    def test_qgap_7_8_slower(self):
        self.assertEqual(first_gap_exact(7), 217070)
        self.assertEqual(first_gap_exact(8), 1092747)

    def test_at_least_semantics_differ(self):
        # A045882 "at least" semantics: the first run of >= 4 non-sf starts
        # at 242 (a run of exactly 4). But the first run of >= 2 also starts
        # at 8 while >= 3 starts at 48 — same as exact here. The distinction
        # shows inside longer runs: scanning from AFTER 48, the window
        # 243..245 (inside the exact-4 run at 242) is a run of >= 3 but NOT
        # an exact-3 gap start (left neighbour 242 is non-square-free).
        self.assertIsNone(first_gap_exact(3, start=243, stop=242 + 10))
        self.assertEqual(first_gap_at_least(3, start=243, stop=242 + 10), 243)


if __name__ == "__main__":
    unittest.main()

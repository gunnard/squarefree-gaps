#!/usr/bin/env python3
"""Cross-validation: engine (C++) vs oracle (Python) must agree EXACTLY.

Runs the compiled engine over a set of ranges — including adversarial
ones (mid-run starts, gap boundaries, duplicate-multiple zones) — and
diffs the full run list against the oracle's naive enumeration.

Usage: python3 tests/cross_validate.py [path-to-sqfgap-binary]
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "oracle"))
from qgap import all_runs  # noqa: E402

BIN = sys.argv[1] if len(sys.argv) > 1 else str(
    Path(__file__).parent.parent / "engine" / "build" / "sqfgap")

# Adversarial range selection:
RANGES = [
    (2, 3_000),                    # small exhaustive
    (2, 100_000),                  # covers Qgap(1..6)
    (1092_700, 1092_760),          # around Qgap(8)
    (241, 250),                    # mid-run start (run 242..245) + boundary
    (99999_000, 100_001_000),      # random mid range
    (10**10, 10**10 + 20_000),     # large-n sanity
    (220_015, 220_030),            # around Qgap(6)
    (840, 860),                    # around Qgap(5), boundary-touching
]


def engine_runs(start: int, stop: int, engine: int = 1) -> list[tuple[int, int]]:
    out = subprocess.run(
        [BIN, "runs", "--start", str(start), "--end", str(stop),
         "--min-length", "1", "--json", "--engine", str(engine)],
        capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    return [(g["start"], g["length"]) for g in data["gaps"]]


def main() -> int:
    failures = 0
    for eng in (1, 3, 4, 5):
        print(f"--- engine {eng} ---")
        for start, stop in RANGES:
            oracle = all_runs(start, stop)
            engine_r = engine_runs(start, stop, eng)
            ok = oracle == engine_r
            status = "OK " if ok else "FAIL"
            print(f"[{status}] [{start}, {stop}]  oracle={len(oracle)} runs, "
                  f"engine={len(engine_r)} runs")
            if not ok:
                failures += 1
                only_oracle = set(oracle) - set(engine_r)
                only_engine = set(engine_r) - set(oracle)
                print(f"    only in oracle: {sorted(only_oracle)[:5]}")
                print(f"    only in engine: {sorted(only_engine)[:5]}")
    print("\nCROSS-VALIDATION " + ("PASSED ✓" if failures == 0 else f"FAILED ({failures} ranges)"))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

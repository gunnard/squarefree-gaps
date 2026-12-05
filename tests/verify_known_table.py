#!/usr/bin/env python3
"""Milestone 4 reproduction gate: verify the engine against OEIS A051681.

Runs the compiled engine over [2, Qgap(L)+L+10] and checks that the first
exact-length-L run starts at the published Qgap(L).

Strategy (keeps the expensive scans to one):
  * L = 1..8  : one tiny scan per L (the ranges are <= 1.1e6).
  * L = 9..N  : ONE scan with --min-length 9 up to Qgap(N)+N+10; the runs
                of length >= 9 are rare, so the JSON stays small. For each L
                in 9..N we take the first gap whose length is exactly L.

Usage:
    python3 tests/verify_known_table.py [--through 13] [--binary PATH]
                                       [--json-out PATH] [--yes]

--through 14 takes ~20 minutes (1.04e12); 15 takes ~25 hours (7.9e13).
Only 1..13 is meant for routine CI/runs.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BIN = ROOT / "engine" / "build" / "sqfgap"
DEFAULT_OUT = ROOT / "results" / "known_table_verification.json"

# OEIS A051681 (the first 18 values; README/RESEARCH_LOG carry the same table)
KNOWN = {
    1: 4,
    2: 8,
    3: 48,
    4: 242,
    5: 844,
    6: 22020,
    7: 217070,
    8: 1092747,
    9: 8870024,
    10: 262315467,
    11: 221167422,
    12: 47255689915,
    13: 82462576220,
    14: 1043460553364,
    15: 79180770078548,
    16: 3215226335143218,
    17: 23742453640900972,
    18: 125781000834058568,
}


def run_engine(binary: Path, start: int, end: int, min_len: int,
               engine: int = 1) -> tuple[list[dict], float]:
    t0 = time.monotonic()
    proc = subprocess.run(
        [str(binary), "runs", "--start", str(start), "--end", str(end),
         "--min-length", str(min_len), "--engine", str(engine), "--json"],
        capture_output=True, text=True, check=True,
    )
    secs = time.monotonic() - t0
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"engine returned non-JSON output: {exc}\n{proc.stdout[:400]}")
    return data.get("gaps", []), secs


def first_exact(gaps: list[dict], length: int) -> dict | None:
    for g in gaps:
        if int(g["length"]) == length:
            return g
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--through", type=int, default=13, help="highest L to verify (default 13)")
    ap.add_argument("--engine", type=int, default=1, help="engine id (1=v1, 5=SoA; default 1)")
    ap.add_argument("--binary", type=Path, default=DEFAULT_BIN)
    ap.add_argument("--json-out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--yes", action="store_true", help="skip the long-run confirmation")
    args = ap.parse_args()

    through = args.through
    if through < 1:
        raise SystemExit("--through must be >= 1")
    if not args.binary.exists():
        raise SystemExit(f"engine binary not found: {args.binary}\n"
                         f"build it first: cmake -S engine -B engine/build && cmake --build engine/build -j")

    if through > 13 and not args.yes:
        print(f"WARNING: --through {through} scans to {KNOWN[through]:,}; "
              f"rough ETA at 8.5e8 n/s is "
              f"{KNOWN[through] / 8.5e8 / 60:.0f} minutes (14) / "
              f"{KNOWN[through] / 8.5e8 / 3600:.1f} hours (15).")
        print("Re-run with --yes to proceed.")
        return 2

    started = time.monotonic()
    rows: list[dict] = []
    failures = 0

    print(f"=== known-table verification: Qgap(1..{through}) ===")
    print(f"engine: {args.binary}")

    # Phase 1: L = 1..min(8, through), one tiny scan each.
    for L in range(1, min(8, through) + 1):
        expected = KNOWN[L]
        end = expected + L + 10
        gaps, secs = run_engine(args.binary, 2, end, L, args.engine)
        hit = first_exact(gaps, L)
        found = int(hit["start"]) if hit else None
        ok = found == expected
        failures += 0 if ok else 1
        rows.append({"L": L, "expected": expected, "found": found,
                     "found_length": int(hit["length"]) if hit else None,
                     "scan_end": end, "seconds": round(secs, 3), "ok": ok})
        print(f"  Qgap({L:2d}) = {expected:>18,}  "
              f"{'OK' if ok else 'FAIL (found ' + str(found) + ')'}  [{secs:.2f}s]")

    # Phase 2: L = 9..through in ONE min-length-9 scan.
    if through >= 9:
        top = through
        end = KNOWN[top] + top + 10
        print(f"  scanning [2, {end:,}] with --min-length 9 "
              f"(one pass for L=9..{top}) ...")
        gaps, secs = run_engine(args.binary, 2, end, 9, args.engine)
        print(f"  scan done in {secs:.1f}s ({len(gaps)} gap(s) of length >= 9)")

        first_by_len: dict[int, dict] = {}
        for g in gaps:
            ln = int(g["length"])
            if ln not in first_by_len or int(g["start"]) < int(first_by_len[ln]["start"]):
                first_by_len[ln] = g

        for L in range(9, through + 1):
            expected = KNOWN[L]
            hit = first_by_len.get(L)
            found = int(hit["start"]) if hit else None
            ok = found == expected
            failures += 0 if ok else 1
            rows.append({"L": L, "expected": expected, "found": found,
                         "found_length": int(hit["length"]) if hit else None,
                         "scan_end": end, "seconds": None, "ok": ok})
            print(f"  Qgap({L:2d}) = {expected:>18,}  "
                  f"{'OK' if ok else 'FAIL (found ' + str(found) + ')'}")

        # A 14+ run before Qgap(13) would be a record-table anomaly.
        anomalies = [g for g in gaps
                     if int(g["length"]) > through and int(g["start"]) < KNOWN[through]]
        if anomalies:
            print(f"  ANOMALY: {len(anomalies)} run(s) longer than {through} before "
                  f"Qgap({through}): {anomalies[:3]}")
            failures += 1
    else:
        anomalies = []

    total = time.monotonic() - started
    status = "PASS" if failures == 0 else "FAIL"
    print(f"\n{status}: {len(rows) - failures}/{len(rows)} values reproduced "
          f"in {total:.1f}s")

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "engine": str(args.binary),
        "engine_id": args.engine,
        "through": through,
        "status": status,
        "rows": rows,
        "anomalies": anomalies,
        "total_seconds": round(total, 3),
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"wrote {args.json_out}")

    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Resumable segmented Qgap campaign.

Runs the compiled engine over [start, end] in fixed-size segments, appends any
qualifying gaps to a JSONL file, and checkpoints progress after every segment.
Kill it at any time; re-running resumes from `next_start`.

Why segments: a real Qgap(19) scan is months of CPU. A single un-checkpointed
process would lose everything on a restart. This harness makes the campaign
observable (`--status`), restartable, and safe to run under nohup/systemd.

Overlap: each segment is scanned from `seg_start - overlap`, where overlap
defaults to max(min_length+1, 2e6). A run longer than the overlap would be
missed, but the explicit max-gap bound near 1e18 is ~1e6, so 2e6 is safe
there; for smaller/other ranges pass `--overlap` explicitly. Gaps are
de-duplicated by (start, length), so the overlap cannot double-record.

Usage:
    python3 scripts/campaign.py --start 2 --end 1000000000 --min-length 5 \
        --segment 10000000 --state /tmp/demo_state.json --out /tmp/demo_gaps.jsonl

    python3 scripts/campaign.py --start 125870000000000000 \
        --end 1000000000000000000 --min-length 19

    python3 scripts/campaign.py --status
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BIN = ROOT / "engine" / "build" / "sqfgap"
DEFAULT_STATE = ROOT / "results" / "campaign_state.json"
DEFAULT_OUT = ROOT / "results" / "campaign_gaps.jsonl"


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def fmt_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    d, rem = divmod(seconds, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    if d:
        return f"{d}d {h:02d}:{m:02d}:{s:02d}"
    return f"{h:02d}:{m:02d}:{s:02d}"


def atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n")
    os.replace(tmp, path)


def load_recorded(out_path: Path) -> set[tuple[int, int]]:
    recorded: set[tuple[int, int]] = set()
    if not out_path.exists():
        return recorded
    with out_path.open() as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            recorded.add((int(rec["start"]), int(rec["length"])))
    return recorded


def run_engine(binary: Path, start: int, end: int, min_len: int,
               engine: int = 1) -> tuple[list[dict], float]:
    t0 = time.monotonic()
    proc = subprocess.run(
        [str(binary), "runs", "--start", str(start), "--end", str(end),
         "--min-length", str(min_len), "--engine", str(engine), "--json"],
        capture_output=True, text=True,
    )
    secs = time.monotonic() - t0
    if proc.returncode != 0:
        raise RuntimeError(f"engine failed ({proc.returncode}): {proc.stderr[:500]}")
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"engine returned non-JSON: {exc}\n{proc.stdout[:400]}")
    return data.get("gaps", []), secs


def print_status(state: dict, state_path: Path, out_path: Path, recorded: set) -> None:
    done = max(0, state["next_start"] - state["start"])
    total = max(1, state["end"] - state["start"] + 1)
    pct = 100.0 * done / total
    nps = (state["total_numbers"] / state["total_seconds"]) if state["total_seconds"] else 0.0
    print(f"state:      {state_path}")
    print(f"gaps file:  {out_path}  ({len(recorded)} gap(s))")
    print(f"range:      [{state['start']:,}, {state['end']:,}]  "
          f"min_length={state['min_length']}  segment={state['segment']:,}"
          f"  engine={state.get('engine', 1)}")
    print(f"progress:   {done:,}/{total:,} numbers ({pct:.4f}%)")
    print(f"next_start: {state['next_start']:,}")
    print(f"segments:   {state['segments_done']}  ·  elapsed {fmt_duration(state['total_seconds'])}"
          f"  ·  avg {nps:.3g} n/s")
    if nps > 0 and state["next_start"] <= state["end"]:
        eta = (state["end"] - state["next_start"] + 1) / nps
        print(f"ETA:        {fmt_duration(eta)}")
    print(f"started:    {state.get('started_at')}  ·  updated {state.get('updated_at')}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", type=int, help="first number to scan (inclusive)")
    ap.add_argument("--end", type=int, help="last number to scan (inclusive)")
    ap.add_argument("--min-length", type=int, default=19, help="report runs of at least this length")
    ap.add_argument("--segment", type=int, default=1_000_000_000_000,
                    help="numbers per segment (default 1e12; each engine "
                         "invocation rebuilds the sieve/sort, so small segments "
                         "are dominated by setup at high N)")
    ap.add_argument("--overlap", type=int, default=None,
                    help="left overlap for boundary runs (default max(min_length+1, 2e6))")
    ap.add_argument("--engine", type=int, default=1,
                    help="engine id (1=v1 reference, 5=SoA; default 1)")
    ap.add_argument("--binary", type=Path, default=DEFAULT_BIN)
    ap.add_argument("--state", type=Path, default=DEFAULT_STATE)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--reset", action="store_true", help="discard existing state/output and start over")
    ap.add_argument("--max-segments", type=int, default=0,
                    help="stop after N segments (0 = run to the end)")
    ap.add_argument("--status", action="store_true", help="print progress and exit")
    args = ap.parse_args()

    if args.status:
        if not args.state.exists():
            raise SystemExit(f"no campaign state at {args.state}")
        state = json.loads(args.state.read_text())
        print_status(state, args.state, args.out, load_recorded(args.out))
        return 0

    if args.start is None or args.end is None:
        raise SystemExit("--start and --end are required (or use --status)")
    if args.start < 2:
        raise SystemExit("--start must be >= 2")
    if args.end < args.start:
        raise SystemExit("--end must be >= --start")
    if args.min_length < 1:
        raise SystemExit("--min-length must be >= 1")
    if args.segment < 1:
        raise SystemExit("--segment must be >= 1")
    if not args.binary.exists():
        raise SystemExit(f"engine binary not found: {args.binary}\n"
                         f"build it: cmake -S engine -B engine/build && cmake --build engine/build -j")

    overlap = args.overlap
    if overlap is None:
        overlap = max(args.min_length + 1, 2_000_000)
    overlap = min(overlap, max(1, args.segment // 2))

    if args.reset:
        for p in (args.state, args.out):
            if p.exists():
                p.unlink()

    if args.state.exists():
        state = json.loads(args.state.read_text())
        state.setdefault("engine", args.engine)

        # Permit extending the campaign end (the common resume case); never
        # shrink it, and never change the other structural parameters.
        if args.end < state["end"]:
            raise SystemExit(
                f"--end {args.end:,} is smaller than the state's end "
                f"{state['end']:,}; use --reset to restart a shorter campaign")
        end_extended = args.end > state["end"]
        if end_extended:
            state["end"] = args.end

        fixed = {"start": args.start, "min_length": args.min_length,
                 "segment": args.segment, "engine": args.engine}
        mismatch = {k: (state.get(k), v) for k, v in fixed.items() if state.get(k) != v}
        if mismatch:
            raise SystemExit(f"state/config mismatch {mismatch}; use --reset to start over")
        if state.get("overlap") != overlap:
            # Overlap can be recomputed safely; just adopt it.
            state["overlap"] = overlap
        if end_extended:
            state["updated_at"] = iso_now()
            atomic_write_json(args.state, state)
    else:
        state = {
            "start": args.start, "end": args.end,
            "min_length": args.min_length, "segment": args.segment,
            "engine": args.engine,
            "overlap": overlap,
            "next_start": args.start,
            "segments_done": 0,
            "gaps_found": 0,
            "started_at": iso_now(),
            "updated_at": iso_now(),
            "total_seconds": 0.0,
            "total_numbers": 0,
            "last": None,
        }
        atomic_write_json(args.state, state)

    recorded = load_recorded(args.out)
    state["gaps_found"] = len(recorded)

    if state["next_start"] > state["end"]:
        print(f"campaign already complete: [{state['start']:,}, {state['end']:,}]")
        print_status(state, args.state, args.out, recorded)
        return 0

    print(f"campaign: [{state['start']:,}, {state['end']:,}]  "
          f"min_length={state['min_length']}  segment={state['segment']:,}  "
          f"overlap={state['overlap']:,}")
    print(f"resuming at {state['next_start']:,}  ·  {len(recorded)} gap(s) already recorded")
    print(f"state={args.state}  out={args.out}\n")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    seg_count = 0

    try:
        while state["next_start"] <= state["end"]:
            if args.max_segments and seg_count >= args.max_segments:
                print(f"stopping after --max-segments={args.max_segments}")
                break

            seg_start = state["next_start"]
            seg_end = min(seg_start + state["segment"] - 1, state["end"])
            scan_start = max(state["start"], seg_start - state["overlap"]) if seg_start > state["start"] else state["start"]

            gaps, secs = run_engine(args.binary, scan_start, seg_end,
                                    state["min_length"], state["engine"])
            new = 0
            with args.out.open("a") as fh:
                for g in gaps:
                    g_start, g_len = int(g["start"]), int(g["length"])
                    if (g_start, g_len) in recorded:
                        continue
                    recorded.add((g_start, g_len))
                    rec = {
                        "start": g_start,
                        "length": g_len,
                        "segment_start": seg_start,
                        "segment_end": seg_end,
                        "found_at": iso_now(),
                    }
                    fh.write(json.dumps(rec) + "\n")
                    new += 1
                    print(f"  FOUND {g_len}-gap at {g_start:,}")

            numbers = seg_end - scan_start + 1
            state["segments_done"] += 1
            state["next_start"] = seg_end + 1
            state["gaps_found"] = len(recorded)
            state["total_seconds"] += secs
            state["total_numbers"] += numbers
            state["updated_at"] = iso_now()
            state["last"] = {
                "segment_start": seg_start, "segment_end": seg_end,
                "scan_start": scan_start, "seconds": round(secs, 3),
                "nps": round(numbers / secs, 1) if secs else None,
                "new_gaps": new,
            }
            atomic_write_json(args.state, state)

            nps = numbers / secs if secs else 0.0
            done = state["next_start"] - state["start"]
            total = state["end"] - state["start"] + 1
            pct = 100.0 * done / total
            avg = state["total_numbers"] / state["total_seconds"] if state["total_seconds"] else 0.0
            eta = (state["end"] - state["next_start"] + 1) / avg if avg else 0.0
            print(f"[seg {state['segments_done']}] [{seg_start:,}, {seg_end:,}] "
                  f"{secs:.1f}s · {nps:.3g} n/s · {pct:.4f}% · "
                  f"ETA {fmt_duration(eta)} · new {new} · total {len(recorded)}")
            seg_count += 1

    except KeyboardInterrupt:
        print("\ninterrupted — state saved; re-run the same command to resume.")
        print_status(state, args.state, args.out, recorded)
        return 130

    if state["next_start"] > state["end"]:
        print(f"\ncampaign complete: [{state['start']:,}, {state['end']:,}]  "
              f"{len(recorded)} gap(s) in {args.out}")
    print_status(state, args.state, args.out, recorded)
    return 0


if __name__ == "__main__":
    sys.exit(main())

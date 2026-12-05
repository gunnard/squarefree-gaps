#!/usr/bin/env python3
"""Parallel campaign runner.

Splits [start, end] into N contiguous blocks and runs one `campaign.py`
worker per block (each worker keeps its own resumable state + JSONL). When
all workers finish, merges their gaps into one deduplicated JSONL.

This is the multi-core campaign path: the engine is single-threaded, so N
workers on N cores give ~N x throughput until memory bandwidth saturates.

Usage:
    python3 scripts/campaign_parallel.py --start S --end E --workers 8 \
        --min-length 19 --engine 5 --state-dir results/par_campaign

    python3 scripts/campaign_parallel.py --status --state-dir results/par_campaign

Resume: re-run the same command; each worker resumes from its own state.
The global end is fixed for a given state-dir (worker block boundaries are
derived from it). Use a new --state-dir to start a different range.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGN = ROOT / "scripts" / "campaign.py"
DEFAULT_BIN = ROOT / "engine" / "build" / "sqfgap"
DEFAULT_STATE_DIR = ROOT / "results" / "par_campaign"
DEFAULT_OUT = ROOT / "results" / "par_campaign_gaps.jsonl"


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n")
    tmp.replace(path)


def read_gaps(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def merge_gaps(state_dir: Path, out_path: Path) -> int:
    seen: set[tuple[int, int]] = set()
    merged: list[dict] = []
    for p in sorted(state_dir.glob("w*_gaps.jsonl")):
        for rec in read_gaps(p):
            key = (int(rec["start"]), int(rec["length"]))
            if key in seen:
                continue
            seen.add(key)
            merged.append(rec)
    merged.sort(key=lambda r: int(r["start"]))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    with tmp.open("w") as fh:
        for rec in merged:
            fh.write(json.dumps(rec) + "\n")
    tmp.replace(out_path)
    return len(merged)


def worker_state_path(state_dir: Path, i: int) -> Path:
    return state_dir / f"w{i}_state.json"


def worker_out_path(state_dir: Path, i: int) -> Path:
    return state_dir / f"w{i}_gaps.jsonl"


def print_status(state_dir: Path, out_path: Path) -> int:
    parallel = state_dir / "parallel_state.json"
    if not parallel.exists():
        raise SystemExit(f"no parallel state at {parallel}")
    meta = json.loads(parallel.read_text())
    print(f"range:    [{meta['start']:,}, {meta['end']:,}]  "
          f"min_length={meta['min_length']}  engine={meta['engine']}  "
          f"workers={meta['workers']}")
    total_numbers = done = total = 0
    agg_rate = 0.0
    active = 0
    for i in range(meta["workers"]):
        p = worker_state_path(state_dir, i)
        if not p.exists():
            print(f"  w{i}: (not started)")
            continue
        st = json.loads(p.read_text())
        span = st["end"] - st["start"] + 1
        progressed = max(0, min(st["next_start"], st["end"] + 1) - st["start"])
        pct = 100.0 * progressed / span if span else 0.0
        nps = st["total_numbers"] / st["total_seconds"] if st["total_seconds"] else 0.0
        print(f"  w{i}: {progressed:,}/{span:,} ({pct:.2f}%) · "
              f"{nps:.3g} n/s · next {st['next_start']:,}")
        total_numbers += st["total_numbers"]
        done += progressed
        total += span
        if nps > 0 and progressed < span:
            agg_rate += nps
            active += 1
    gaps = len(read_gaps(out_path))
    print(f"aggregate: {done:,}/{total:,} ({100.0 * done / total if total else 0:.2f}%) · "
          f"{agg_rate:.3g} n/s ({active} active) · {gaps} gap(s) in {out_path}")
    if agg_rate and total > done:
        eta = (total - done) / agg_rate
        d, rem = divmod(int(eta), 86400)
        h, rem = divmod(rem, 3600)
        m, s = divmod(rem, 60)
        print(f"ETA:       {d}d {h:02d}:{m:02d}:{s:02d}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", type=int)
    ap.add_argument("--end", type=int)
    ap.add_argument("--min-length", type=int, default=19)
    ap.add_argument("--segment", type=int, default=1_000_000_000_000)
    ap.add_argument("--overlap", type=int, default=None)
    ap.add_argument("--engine", type=int, default=5)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--binary", type=Path, default=DEFAULT_BIN)
    ap.add_argument("--state-dir", type=Path, default=DEFAULT_STATE_DIR)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    if args.status:
        return print_status(args.state_dir, args.out)
    if args.start is None or args.end is None:
        raise SystemExit("--start and --end are required (or use --status)")
    if args.workers < 1:
        raise SystemExit("--workers must be >= 1")
    if args.end < args.start:
        raise SystemExit("--end must be >= --start")
    if not args.binary.exists():
        raise SystemExit(f"engine binary not found: {args.binary}")

    if args.reset and args.state_dir.exists():
        shutil.rmtree(args.state_dir)
    args.state_dir.mkdir(parents=True, exist_ok=True)
    if args.reset and args.out.exists():
        args.out.unlink()

    meta_path = args.state_dir / "parallel_state.json"
    started_at = iso_now()
    if meta_path.exists():
        old = json.loads(meta_path.read_text())
        started_at = old.get("started_at", started_at)
        fixed = {"start": args.start, "end": args.end,
                 "min_length": args.min_length, "engine": args.engine,
                 "workers": args.workers}
        mismatch = {k: (old.get(k), v) for k, v in fixed.items() if old.get(k) != v}
        if mismatch:
            raise SystemExit(f"parallel state mismatch {mismatch}; use --reset or a new --state-dir")

    total = args.end - args.start + 1
    block = math.ceil(total / args.workers)
    blocks = []
    for i in range(args.workers):
        b_start = args.start + i * block
        if b_start > args.end:
            break
        b_end = min(args.end, b_start + block - 1)
        blocks.append((i, b_start, b_end))

    # Overlap before each block so a run straddling the boundary is caught by
    # the later worker; the merge dedupes (start, length).
    overlap = args.overlap if args.overlap is not None else max(args.min_length + 1, 2_000_000)
    overlap = min(overlap, max(1, args.segment // 2))

    meta = {
        "start": args.start, "end": args.end,
        "min_length": args.min_length, "segment": args.segment,
        "engine": args.engine, "workers": len(blocks),
        "block_size": block, "overlap": overlap,
        "started_at": started_at,
        "updated_at": iso_now(),
    }
    atomic_write_json(meta_path, meta)

    print(f"parallel campaign: [{args.start:,}, {args.end:,}]  "
          f"{len(blocks)} workers  block={block:,}  overlap={overlap:,}  "
          f"engine={args.engine}")
    procs = []
    for i, b_start, b_end in blocks:
        scan_start = args.start if i == 0 else max(args.start, b_start - overlap)
        cmd = [
            sys.executable, str(CAMPAIGN),
            "--start", str(scan_start), "--end", str(b_end),
            "--min-length", str(args.min_length),
            "--segment", str(args.segment),
            "--engine", str(args.engine),
            "--binary", str(args.binary),
            "--overlap", str(overlap),
            "--state", str(worker_state_path(args.state_dir, i)),
            "--out", str(worker_out_path(args.state_dir, i)),
        ]
        log = (args.state_dir / f"w{i}.log").open("w")
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
        procs.append((i, proc, log, b_start, b_end))
        print(f"  w{i}: [{scan_start:,}, {b_end:,}]  (block [{b_start:,}, {b_end:,}])")

    failures = []
    for i, proc, log, b_start, b_end in procs:
        rc = proc.wait()
        log.close()
        print(f"  w{i}: exit {rc}")
        if rc != 0:
            failures.append((i, rc))

    gaps = merge_gaps(args.state_dir, args.out)
    meta["updated_at"] = iso_now()
    meta["completed_at"] = iso_now() if not failures else None
    meta["failures"] = failures
    meta["merged_gaps"] = gaps
    atomic_write_json(meta_path, meta)

    print(f"merged {gaps} gap(s) into {args.out}")
    if failures:
        print(f"workers failed: {failures}; re-run to resume")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

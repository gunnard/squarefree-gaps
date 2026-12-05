#!/usr/bin/env python3
"""One-command campaign runner: resume current chunk, then roll to next chunks.

Usage:
  python3 scripts/campaign_autorun.py          # resume + keep rolling
  python3 scripts/campaign_autorun.py --once   # run only the current/next chunk
  python3 scripts/campaign_autorun.py --status # show status and exit

Safe to rerun after reboot/crash: refuses to duplicate running workers,
resumes from per-worker checkpoints, and advances to the next 1e14 chunk
when the current one completes cleanly.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
CAMPAIGN_PAR = ROOT / "scripts" / "campaign_parallel.py"
CHUNK = 100_000_000_000_000  # 1e14 numbers
DEFAULT_START = 125_881_000_000_000_001  # first parallel chunk start
DEFAULT_END = 125_981_000_000_000_000    # first parallel chunk end (1e14 range)


def find_chunks() -> list[tuple[int, Path]]:
    out = []
    for p in RESULTS.glob("par_campaign_*e14"):
        m = re.fullmatch(r"par_campaign_(\d+)e14", p.name)
        if m:
            out.append((int(m.group(1)), p))
    return sorted(out)


def read_meta(state_dir: Path) -> dict | None:
    p = state_dir / "parallel_state.json"
    if not p.exists():
        return None
    return json.loads(p.read_text())


def chunk_complete(state_dir: Path) -> bool:
    meta = read_meta(state_dir)
    if not meta:
        return False
    if meta.get("failures"):
        return False
    if not meta.get("completed_at"):
        return False
    # also confirm workers reached their ends
    workers = meta.get("workers", 0)
    for i in range(workers):
        sp = state_dir / f"w{i}_state.json"
        if not sp.exists():
            return False
        st = json.loads(sp.read_text())
        if st.get("next_start", 0) <= st.get("end", -1):
            return False
    return True


def sqfgap_running() -> list[str]:
    r = subprocess.run(["pgrep", "-af", "engine/build/sqfgap runs"],
                       capture_output=True, text=True)
    return [l.strip() for l in r.stdout.splitlines() if l.strip()]


def parallel_running() -> list[str]:
    r = subprocess.run(["pgrep", "-af", "campaign_parallel.py"],
                       capture_output=True, text=True)
    # exclude this process's own command line
    lines = []
    for l in r.stdout.splitlines():
        l = l.strip()
        if not l:
            continue
        if "campaign_autorun.py" in l:
            continue
        lines.append(l)
    return lines


def status(state_dir: Path) -> int:
    out = state_dir.name.replace("par_campaign_", "par_campaign_") + "_gaps.jsonl"
    out_path = RESULTS / out
    return subprocess.run([sys.executable, str(CAMPAIGN_PAR), "--status",
                           "--state-dir", str(state_dir), "--out", str(out_path)],
                          cwd=ROOT).returncode


def next_chunk_after(n: int, meta: dict) -> tuple[int, int, int, Path, Path]:
    next_n = n + 1
    start = int(meta["end"]) + 1
    end = start + CHUNK - 1
    state_dir = RESULTS / f"par_campaign_{next_n}e14"
    out = RESULTS / f"par_campaign_{next_n}e14_gaps.jsonl"
    return next_n, start, end, state_dir, out


def current_chunk() -> tuple[int, int, int, Path, Path, dict | None]:
    chunks = find_chunks()
    if not chunks:
        # bootstrap from defaults
        n = 1
        start, end = DEFAULT_START, DEFAULT_END
        state_dir = RESULTS / f"par_campaign_{n}e14"
        out = RESULTS / f"par_campaign_{n}e14_gaps.jsonl"
        return n, start, end, state_dir, out, None
    n, state_dir = chunks[-1]
    meta = read_meta(state_dir)
    if meta and chunk_complete(state_dir):
        nn, start, end, nd, out = next_chunk_after(n, meta)
        return nn, start, end, nd, out, None
    # in-progress (or failed/incomplete) — resume it
    if meta:
        start = int(meta["start"])
        end = int(meta["end"])
    else:
        # dir exists but no meta; fall back to defaults for n==1
        if n == 1:
            start, end = DEFAULT_START, DEFAULT_END
        else:
            raise SystemExit(f"{state_dir} exists but has no parallel_state.json; remove it or fix it")
    out = RESULTS / f"par_campaign_{n}e14_gaps.jsonl"
    return n, start, end, state_dir, out, meta


def run_chunk(n: int, start: int, end: int, state_dir: Path, out: Path,
              workers: int, segment: int, engine: int, min_length: int) -> int:
    log = Path(f"/tmp/par_{n}e14.log")
    cmd = [sys.executable, str(CAMPAIGN_PAR),
           "--start", str(start), "--end", str(end),
           "--workers", str(workers),
           "--min-length", str(min_length),
           "--segment", str(segment),
           "--engine", str(engine),
           "--state-dir", str(state_dir),
           "--out", str(out)]
    print(f"\n=== chunk {n} ===")
    print(f"range:  [{start:,}, {end:,}]")
    print(f"state:  {state_dir}")
    print(f"out:    {out}")
    print(f"log:    {log}")
    print(f"cmd:    {' '.join(cmd)}")
    print(flush=True)
    with log.open("a") as fh:
        fh.write(f"\n# autorun launch {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
        fh.flush()
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT)
        print(f"pid:    {proc.pid} (logging to {log})")
        print("tip:    run this script with --status in another terminal to monitor")
        print(flush=True)
        return proc.wait()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--once", action="store_true", help="Run only the current/next chunk, then exit")
    ap.add_argument("--status", action="store_true", help="Show latest chunk status and exit")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--min-length", type=int, default=19)
    ap.add_argument("--segment", type=int, default=1_000_000_000_000)
    ap.add_argument("--engine", type=int, default=5)
    args = ap.parse_args()

    if args.status:
        chunks = find_chunks()
        if not chunks:
            print("No campaign chunks found.")
            return 0
        n, state_dir = chunks[-1]
        out = RESULTS / f"par_campaign_{n}e14_gaps.jsonl"
        print(f"latest chunk: {state_dir.name}")
        status(state_dir)
        running = sqfgap_running()
        print(f"sqfgap workers running: {len(running)}")
        meta = read_meta(state_dir)
        if meta and chunk_complete(state_dir):
            nn, start, end, nd, _ = next_chunk_after(n, meta)
            print(f"next chunk to launch: {nn} [{start:,}, {end:,}]")
            print("run: python3 scripts/campaign_autorun.py")
        elif running:
            print("chunk is currently running.")
        else:
            print("chunk is NOT running. run: python3 scripts/campaign_autorun.py  (it will resume)")
        return 0

    # if already running, wait for completion then roll
    running_workers = sqfgap_running()
    running_par = parallel_running()
    if running_workers or running_par:
        print(f"Campaign already running: {len(running_workers)} sqfgap worker(s) / {len(running_par)} campaign_parallel.py process(es).")
        print("Waiting for current chunk to finish, then will auto-roll. (Ctrl-C to detach; workers keep running.)")
        while True:
            time.sleep(60)
            running_workers = sqfgap_running()
            running_par = parallel_running()
            if not running_workers and not running_par:
                break
            # periodic heartbeat
            chunks = find_chunks()
            if chunks:
                n, state_dir = chunks[-1]
                meta = read_meta(state_dir) or {}
                done = 0; total = 0
                for i in range(meta.get("workers", 0)):
                    sp = state_dir / f"w{i}_state.json"
                    if sp.exists():
                        st = json.loads(sp.read_text())
                        total += st["end"] - st["start"] + 1
                        done += max(0, min(st["next_start"], st["end"] + 1) - st["start"])
                if total:
                    print(f"  heartbeat: chunk {n} {100.0*done/total:.2f}% ({len(running_workers)} workers)")
        print("Current workers finished; checking result...")

    while True:
        n, start, end, state_dir, out, meta = current_chunk()
        # inherit params from existing meta if present
        workers = int(meta.get("workers", args.workers)) if meta else args.workers
        min_length = int(meta.get("min_length", args.min_length)) if meta else args.min_length
        segment = int(meta.get("segment", args.segment)) if meta else args.segment
        engine = int(meta.get("engine", args.engine)) if meta else args.engine

        rc = run_chunk(n, start, end, state_dir, out, workers, segment, engine, min_length)
        if rc != 0:
            print(f"\nchunk {n} exited with code {rc}. Not advancing.")
            print("Check the log and re-run this script to resume.")
            return rc

        # verify completion
        if not chunk_complete(state_dir):
            print(f"\nchunk {n} exited 0 but is not marked complete; not advancing.")
            print("Run --status and re-run this script to resume.")
            return 1

        # report
        meta = read_meta(state_dir) or {}
        print(f"\nchunk {n} COMPLETE: gaps={meta.get('merged_gaps')} failures={meta.get('failures')}")
        if meta.get("merged_gaps", 0):
            print("NOTE: gaps were found. Review results before continuing:")
            print(f"  cat {out}")
            print("Re-run with --once after review, or continue manually.")
            return 0

        if args.once:
            nn, ns, ne, nd, _ = next_chunk_after(n, meta)
            print(f"Next: chunk {nn} [{ns:,}, {ne:,}]")
            print("Run this script again to continue.")
            return 0

        print("Rolling to next chunk...")
        time.sleep(2)

if __name__ == "__main__":
    raise SystemExit(main())

"""Exact Qgap search — naive reference implementation.

Finds the first occurrence of a gap of exactly length L by scanning.
This is the correctness oracle: the engine must agree with it on every
range where both can run.

Usage:
    python3 oracle/qgap.py <L> [start] [stop]
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from sqf import is_square_free, is_exact_gap_start  # noqa: E402


def first_gap_exact(length: int, start: int = 2, stop: int | None = None) -> int | None:
    """Smallest N >= start with exactly-length-`length` gap semantics.

    A witness requires BOTH neighbours square-free. Scanning must therefore
    only accept runs that OPEN at a square-free boundary: starting the scan
    mid-run (e.g. inside the length-4 run at 242) must not bless a sub-window
    as an exact gap. `prev_sq` tracks whether the number before the current
    position was square-free, so runs that began before `start` are ignored.
    """
    if length < 1:
        raise ValueError("length must be >= 1")

    prev_sq = True if start <= 2 else is_square_free(start - 1)
    run_start: int | None = None
    n = max(start, 2)

    while stop is None or n <= stop:
        if is_square_free(n):
            if run_start is not None and n - run_start == length:
                return run_start
            run_start = None
            prev_sq = True
        else:
            if prev_sq:
                run_start = n  # run opens here — left neighbour is square-free
            # else: continuation of a run that started before `start` —
            # its left boundary is unknown, so it cannot witness an exact gap.
            prev_sq = False
        n += 1
    return None


def first_gap_at_least(length: int, start: int = 2, stop: int | None = None) -> int | None:
    """A045882 semantics: first run of AT LEAST `length` non-square-free numbers.

    Deliberately ignores the left-boundary requirement (that's the semantic
    difference from first_gap_exact). Starting mid-run CAN return the
    mid-run position — see the distinction test.
    """
    if length < 1:
        raise ValueError("length must be >= 1")

    n = max(start, 2)
    run_start: int | None = None

    while stop is None or n <= stop:
        if is_square_free(n):
            if run_start is not None and n - run_start >= length:
                return run_start
            run_start = None
        else:
            if run_start is None:
                run_start = n
        n += 1
    return None


def all_runs(start: int, stop: int) -> list[tuple[int, int]]:
    """Every non-square-free run intersecting [start, stop] with exact length,
    using the same semantics as the engine's `runs --min-length 1 --json`:
    a run (a, len) qualifies when a+len-1 <= stop, a >= start, and both
    neighbours (a-1, a+len) are square-free (checked even when they lie
    outside the range)."""
    runs: list[tuple[int, int]] = []
    n = max(start, 2)
    run_start: int | None = None
    prev = start - 1

    def close(a: int, last: int) -> None:
        length = last - a + 1
        if is_square_free(a - 1) and is_square_free(last + 1):
            runs.append((a, length))

    while n <= stop:
        if is_square_free(n):
            if run_start is not None:
                close(run_start, prev)
                run_start = None
        else:
            if run_start is None:
                run_start = n
        prev = n
        n += 1
    if run_start is not None:
        close(run_start, prev)
    return runs


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    length = int(sys.argv[1])
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    stop = int(sys.argv[3]) if len(sys.argv) > 3 else None
    result = first_gap_exact(length, start, stop)
    print(f"Qgap({length}) starting search at {start}: {result}")


if __name__ == "__main__":
    main()

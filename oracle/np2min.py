"""Independent recomputation of NP2min[L] (OEIS A107079).

Closed form (OEIS): NP2min(n) = 1 + #{square-free numbers in [1, n-1]}.

Cross-checks the hardcoded table values the engine will rely on — a wrong
NP2min makes the engine's skip logic MISS gaps, so this file is
correctness-critical despite being tiny.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from sqf import is_square_free  # noqa: E402


def np2min(length: int) -> int:
    """Minimal number of distinct prime squares needed for `length`
    consecutive non-square-free numbers."""
    if length < 1:
        raise ValueError("length must be >= 1")
    return 1 + sum(1 for k in range(1, length) if is_square_free(k))


# Values from OEIS A107079 (fetched 2026-12-02), L=1..24.
A107079 = [
    1, 2, 3, 4, 4, 5, 6, 7, 7, 7, 8, 9, 9, 10, 11, 12, 12, 13, 13,
    14, 14, 15, 16, 17,
]

if __name__ == "__main__":
    ok = True
    for length in range(1, len(A107079) + 1):
        computed = np2min(length)
        expected = A107079[length - 1]
        status = "ok" if computed == expected else "MISMATCH"
        if computed != expected:
            ok = False
        print(f"NP2min[{length:2d}] = {computed:2d}  (OEIS {expected:2d})  {status}")
    sys.exit(0 if ok else 1)

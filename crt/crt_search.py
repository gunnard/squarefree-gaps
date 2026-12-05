#!/usr/bin/env python3
"""Milestone 7: CRT upper-bound shrinking for Qgap(19).

Strategy (structured DFS + incremental-CRT pruning):
  - A 19-gap witness N is built from covering congruences N+j ≡ 0 (mod p^2).
  - Following Wong's verified structure: one modulus (4) covers five
    positions {a, a+4, a+8, a+12, a+16}, one (9) covers two positions
    {b, b+9}, and the remaining positions get distinct prime squares.
  - Congruences are added to the incremental CRT in DECREASING modulus
    order; the least solution is non-decreasing as congruences accumulate,
    so any partial solution above the current best bound prunes the whole
    subtree. This makes the search vastly deeper than Wong's random
    permutations at equal compute.

Usage: python3 crt/crt_search.py [--minutes 15] [--seed 20261203]
"""

import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "oracle"))

WONG_BOUND = 31310794237768728712

# prime squares up to ~2000^2, as (p, p^2)
SMALL_PRIMES = []
def _sieve(limit):
    s = bytearray([1]) * (limit + 1)
    s[0:2] = b"\x00\x00"
    d = 2
    while d * d <= limit:
        if s[d]:
            s[d*d::d] = bytearray(len(s[d*d::d]))
        d += 1
    return [i for i in range(2, limit + 1) if s[i]]

def _init():
    for p in _sieve(4000):
        SMALL_PRIMES.append((p, p * p))
_init()

# squares up to 1e6 for fast squarefree pre-checks
_SQ_LIMIT = 1_000_000
_sq_primes = _sieve(1000)  # 31^2 > 1e6? no: 997^2 = 994009 <= 1e6

def fast_squarefree_ok(n: int) -> bool:
    """True if no prime square <= 1e6 divides n (cheap pre-check)."""
    if n % 4 == 0 or n % 9 == 0 or n % 25 == 0 or n % 49 == 0:
        return False
    for p in _sq_primes:
        pp = p * p
        if pp > n:
            return True
        if n % pp == 0:
            return False
    return True

def full_squarefree(n: int) -> bool:
    """Sympy factorization check (expensive; only for pre-check survivors)."""
    import sympy
    f = sympy.factorint(n)
    return all(e == 1 for e in f.values())

def crt_step(res: int, mod: int, r_new: int, m_new: int):
    """Combine N ≡ res (mod mod) with N ≡ r_new (mod m_new).
    Returns (new_res, new_mod) or None if unsolvable (moduli coprime -> always solvable)."""
    # find t: res + t*mod ≡ r_new (mod m_new)
    m_new_mod = m_new
    diff = (r_new - res) % m_new_mod
    # t ≡ diff * mod^{-1} (mod m_new)
    try:
        inv = pow(mod % m_new_mod, -1, m_new_mod)
    except ValueError:
        return None
    t = (diff * inv) % m_new_mod
    return (res + t * mod, mod * m_new)

def covered_positions(a4: int, b9: int):
    """Positions covered by the 4-modulus (phase a4) and 9-modulus (phase b9)."""
    c4 = {a4 + 4 * t for t in range(5) if a4 + 4 * t <= 18}
    c9 = {b9 + 9 * t for t in range(3) if b9 + 9 * t <= 18}
    return c4, c9

def search_variant(a4: int, b9: int, best, deadline, rng, stats):
    """DFS over single-prime assignments with incremental-CRT pruning."""
    c4, c9 = covered_positions(a4, b9)
    overlap = c4 & c9
    remaining = sorted(set(range(19)) - c4 - c9)
    if len(remaining) + len(c4) + len(c9) < 19 - len(overlap):
        return best  # cannot cover all positions
    # NOTE: overlap means those positions get two squares — fine, but the
    # remaining positions must all be covered by singles.
    if len(remaining) > 14:
        return best  # too many singles for the prime pool at this size

    # congruences fixed by the structure:
    # 2^2 covering {a4+4t}: N + a4 ≡ 0 (mod 4) -> N ≡ -a4 (mod 4)
    # 3^2 covering {b9+9t}: N ≡ -b9 (mod 9)
    res0 = (-a4) % 4
    res9 = (-b9) % 9

    # combine the two structural congruences first
    st = crt_step(res0, 4, res9, 9)
    if st is None:
        return best
    res, mod = st  # mod = 36 (or 4 if 9-congruent conflict — 4,9 coprime: mod 36)

    used_primes = {2, 3}
    # Wong's verified witness uses 5,7,11,...,43,83,211 for the 12 singles;
    # excluding 5..41 makes the CRT modulus enormous and a small N
    # unreachable. Every prime > 3 is coprime to the 4/9 structure, so the
    # full pool is legal (2 and 3 stay reserved for the structure).
    prime_pool = [(p, pp) for (p, pp) in SMALL_PRIMES if p > 3]

    # DFS over remaining positions, largest position first (residues -j mod p^2
    # are largest first — no strong reason, but deterministic)
    def dfs(idx: int, res: int, mod: int, used: frozenset):
        nonlocal best
        if time.monotonic() > deadline:
            stats["timeout"] = True
            return
        if idx == len(remaining):
            # complete assignment: N = res (< best by pruning)
            n = res if res > 0 else mod
            if n >= best:
                return
            if not fast_squarefree_ok(n - 1) or not fast_squarefree_ok(n + 19):
                return
            if full_squarefree(n - 1) and full_squarefree(n + 19):
                best = n
                stats["valid"] += 1
                stats["best_config"] = dict(a4=a4, b9=b9,
                                            singles=stats.get("_singles_stack", [])[-len(remaining):] if stats.get("_singles_stack") else [])
                stats.setdefault("witnesses", []).append((n, a4, b9,
                                                          list(stats.get("_singles_stack", []))))
                print(f"  NEW BOUND: N = {n}  (ratio {n / WONG_BOUND:.6f} of Wong)")
            return

        j = remaining[idx]
        for (p, pp) in prime_pool:
            if time.monotonic() > deadline:
                stats["timeout"] = True
                return
            if p in used:
                continue
            st = crt_step(res, mod, (-j) % pp, pp)
            if st is None:
                continue
            n_res, n_mod = st
            # pruning: the least solution never decreases as congruences add
            cand = n_res if n_res > 0 else n_mod
            if cand >= best:
                continue
            stats["nodes"] += 1
            used.add(p)
            stats["_singles_stack"] = stats.get("_singles_stack", []) + [(j, p)]
            dfs(idx + 1, n_res, n_mod, used)
            stats["_singles_stack"] = stats.get("_singles_stack", [])[:-1]
            used.discard(p)
            if time.monotonic() > deadline:
                stats["timeout"] = True
                return

    dfs(0, res, mod, set(used_primes))
    return best

def main():
    minutes = 15
    seed = 20261203
    args = sys.argv[1:]
    if "--minutes" in args:
        minutes = float(args[args.index("--minutes") + 1])
    if "--seed" in args:
        seed = int(args[args.index("--seed") + 1])
    import random
    rng = random.Random(seed)

    best = WONG_BOUND
    stats = {"nodes": 0, "valid": 0, "timeout": False, "witnesses": []}
    deadline = time.monotonic() + minutes * 60

    # Start from the known-good Wong structure (2^2 covers {0,4,8,12,16},
    # 3^2 covers {2,11}); the old order spent the whole budget in (0,0)
    # before ever reaching it.
    variants = [(0, 2)] + [(a4, b9) for a4 in range(4) for b9 in range(9)
                           if (a4, b9) != (0, 2)]
    order = 0
    print(f"Searching {len(variants)} structural variants, budget {minutes} min, "
          f"target < {WONG_BOUND}")
    t0 = time.monotonic()
    for (a4, b9) in variants:
        if time.monotonic() > deadline:
            break
        order += 1
        b_before = best
        best = search_variant(a4, b9, best, deadline, rng, stats)
        marker = " ← improved!" if best < b_before else ""
        print(f"variant a4={a4} b9={b9}: nodes={stats['nodes']} valid={stats['valid']} "
              f"best={best}{marker}")

    runtime = time.monotonic() - t0
    result = {
        "wong_bound": WONG_BOUND,
        "best_n": best,
        "ratio": best / WONG_BOUND,
        "beats_wong": best < WONG_BOUND,
        "nodes": stats["nodes"],
        "valid_witnesses": stats["valid"],
        "witnesses": stats["witnesses"][:20],
        "runtime_seconds": round(runtime, 1),
        "seed": seed,
        "timed_out": stats["timeout"],
    }
    out = Path(__file__).parent.parent / "results" / "crt_shrink.json"
    out.write_text(json.dumps(result, indent=2, default=str))
    print(json.dumps({k: v for k, v in result.items() if k != "witnesses"}, indent=2))
    print(f"Saved {out}")

if __name__ == "__main__":
    main()

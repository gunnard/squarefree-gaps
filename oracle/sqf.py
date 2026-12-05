"""Square-free classification — the project's correctness oracle.

Semantics definition for the whole project (docs/01-research-analysis.md §1):
an integer n >= 1 is square-free iff no prime p has p*p dividing n.

Deliberately naive: trial division of prime squares up to sqrt(n). This is a
different algorithm class from the engine's priority-queue sieve, which is
what makes it a valid cross-validation target. It is only feasible up to
~1e14-1e15, which is exactly its role: small/medium ranges only.

Never optimize this file without a cross-validation argument — its slowness
is a feature (independence), and its correctness is load-bearing.
"""

from __future__ import annotations

from functools import lru_cache


def small_primes(limit: int) -> list[int]:
    """Primes up to limit by simple sieve of Eratosthenes (fine at oracle scale)."""
    if limit < 2:
        return []
    sieve = bytearray([1]) * (limit + 1)
    sieve[0] = sieve[1] = 0
    d = 2
    while d * d <= limit:
        if sieve[d]:
            sieve[d * d :: d] = bytearray(len(sieve[d * d :: d]))
        d += 1
    return [i for i, ok in enumerate(sieve) if ok]


@lru_cache(maxsize=1)
def _primes_to_million() -> tuple[int, ...]:
    # sqrt(1e12) = 1e6: covers square-free testing up to 1e12 fast;
    # beyond that we fall back to live sieving of the needed range.
    return tuple(small_primes(1_000_000))


def is_square_free(n: int) -> bool:
    """True iff no prime square divides n.

    Strategy: use a cached prime table up to 1e6 (covers n <= 1e12);
    for larger n, sieve primes up to isqrt(n) on demand (slow — oracle
    territory). Raise for n < 1: semantics undefined there.
    """
    if n < 1:
        raise ValueError(f"square-freeness undefined for n={n}")
    if n == 1:
        return True

    isqrt = int(n**0.5)
    while isqrt * isqrt > n:  # guard against float precision at large n
        isqrt -= 1
    while (isqrt + 1) * (isqrt + 1) <= n:
        isqrt += 1

    if isqrt <= 1_000_000:
        primes = _primes_to_million()
        for p in primes:
            if p * p > n:
                break
            if n % (p * p) == 0:
                return False
        return True

    # Large-n fallback: sieve primes up to isqrt(n) on demand.
    for p in small_primes(isqrt):
        if n % (p * p) == 0:
            return False
    return True


def is_square_free_run(n: int, length: int) -> bool:
    """True iff n..n+length-1 are ALL non-square-free (the gap interior)."""
    return all(not is_square_free(n + k) for k in range(length))


def is_exact_gap_start(n: int, length: int) -> bool:
    """True iff n starts a gap of EXACTLY `length` (Qgap semantics):
    n..n+length-1 non-square-free, n-1 and n+length square-free."""
    if not is_square_free_run(n, length):
        return False
    return is_square_free(n - 1) and is_square_free(n + length)

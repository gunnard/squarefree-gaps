# Phase 0 — Reality Check

*Date: 2026-12-02 · Status: DRAFT for approval*

## 1. What we know about Qgap(19)

The search space for the next unclaimed value is **bracketed, not open**:

| Bound | Value | Source | Reliability |
|---|---|---|---|
| Lower bound (verified floor) | **125 870 000 000 000 000** ≈ 1.2587×10¹⁷ | Marmet's sieve verified no gap longer than 18 up to this N (paper abstract + §2.4) | **Proven** by exhaustive sieve — but only trustworthy after WE re-verify the method (Phase 3) |
| Upper bound (CRT construction) | **31 310 794 237 768 728 712** ≈ 3.1311×10¹⁹ | E. Wong, July 2000, CRT construction (paper §2.3) | A gap of 19 **exists** starting here — proven by construction (each of the 19 numbers has a prescribed repeated prime factor) |

So: **1.2587×10¹⁷ < Qgap(19) ≤ 3.1311×10¹⁹** — a 249× wide interval.

## 2. Expected magnitude (two independent estimates)

**Estimate A — empirical geometric growth.** The known values Qgap(9)→Qgap(18) grow by a
geometric mean factor of ≈ **10.4 per step** (1.59×10¹⁶ ÷ 8.87×10⁶ over 9 steps → 9ᵗʰ root ≈ 10.4).
Extrapolating one step from Qgap(18) = 1.2578×10¹⁷:

> Qgap(19) ≈ **1.3×10¹⁸**

**Estimate B — geometric midpoint of the bracket.**

> Qgap(19) ≈ √(1.2587×10¹⁷ × 3.1311×10¹⁹) ≈ **2.0×10¹⁸**

Both estimates cluster at **1–2×10¹⁸**, with honest uncertainty of roughly ±1 order of
magnitude (the sequence's step ratios range from ×0.84 to ×213). The paper's Figure 1
(empirical model from the probability of minimal prime-square events, fitted on L<16)
is consistent with this range; exact curve parameters to be extracted during Phase 3.

**Working estimate: Qgap(19) ≈ 2×10¹⁸ (±1 decade).**

## 3. Compute cost (order-of-magnitude, to be replaced by measured benchmarks)

Cost model: a segmented prime-square sieve marks multiples of each p² ≤ X in a segment.
Per number, expected marks ≈ Σ 1/p² over p² ≤ X ≈ 0.4526 (plus per-prime segment overhead).
Memory for the prime list up to √(3.13×10¹⁹) ≈ 5.6×10⁹: ≈ 2.5×10⁸ primes ≈ 2 GB — fits in RAM.
The Marmet nsqf/chained-list structure needs ≈ 2√N/ln√N ≈ 5×10⁸ entries ≈ 8 GB — also RAM-feasible,
but with random-ish access patterns; the linked-list variant (Improvement VI) exists precisely
to keep this cheap.

| Hardware assumption | Aggregate throughput | Scan to 2×10¹⁸ (central est.) | Scan to 3.13×10¹⁹ (CRT bound, full verification) |
|---|---|---|---|
| 1 modern core | 2×10⁸–10⁹ n/s | 1–3 months | 16–80 years |
| 32 cores | 6×10⁹–3×10¹⁰ n/s | 2–10 days | 6–30 months |
| 64 cores / AVX-512 wheel sieve | 1×10¹⁰–1×10¹¹ n/s | 1–5 days | 3–15 months |

**Conclusion:** on a single 32–64 core machine, the *central estimate* for Qgap(19) is
reachable in **days-to-weeks of wall time**, making the project genuinely feasible.
Full verification all the way to Wong's CRT upper bound is a **months-scale** commitment —
worth doing because it upgrades the result from "Qgap(19) ≈ X, verified interval [floor, X]"
to an unconditional "Qgap(19) = X". A staged approach: find candidates first, then decide
how far to keep sieving based on measured throughput.

These numbers are estimates only. **Phase 2's first benchmark replaces this table** — no
schedule commitment is made until the C++ engine's measured throughput exists.

## 4. Decision requested

Approve proceeding to Phase 1 deliverables review (they are attached in this repo's docs/)
with the working assumption: target = Qgap(19), central estimate ~2×10¹⁸, full verification
to 3.13×10¹⁹ as a stretch goal decided after benchmarking.

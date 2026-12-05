# Phase 0 — Reality Check

*Date: 2026-12-02 · Status: DRAFT for approval · REVISED after literature check (see §1b)*

## 1. What we know about Qgap(19)

The search space for the next unclaimed value is **bracketed, not open**:

| Bound | Value | Source | Reliability |
|---|---|---|---|
| Lower bound (verified floor) | **≈ 1×10¹⁸** | Mossinghoff–Oliveira e Silva–Trudgian (arXiv:1912.04972, 2019): k-free gap computations to 10¹⁸; longest gap still 18 per Kumchev–McNew–Park–Scherr–Ziehr (JNT 2024) summary | Published computation — **we will re-verify (1.2587e17, 1e18] ourselves** (Milestone 4.5) before relying on it |
| Historical floor | 1.2587×10¹⁷ | Marmet's sieve (paper abstract + §2.4) | Proven by exhaustive sieve |
| Upper bound (CRT construction) | **31 310 794 237 768 728 712** ≈ 3.1311×10¹⁹ | E. Wong, July 2000, CRT construction (paper §2.3) | A gap of 19 **exists** starting here — proven by construction |

So: **≈1×10¹⁸ < Qgap(19) ≤ 3.1311×10¹⁹** — a ~31× wide bracket (revised from 249×).

## 1b. Literature update (2026-12-02)

- **Mossinghoff, Oliveira e Silva, Trudgian (2019)**: computational k-free work to
  10¹⁸; subsequent papers summarize it as establishing the longest squarefree gaps
  to 10¹⁸ (18-gap still the record). Our floor moves from 1.2587×10¹⁷ to ≈1×10¹⁸.
- **Kumchev, McCormick, McNew, Park, Scherr, Ziehr (arXiv:2211.09975, JNT 2024)**:
  explicit max-gap bounds — every interval (x, x+11x^{1/5}log x] contains a
  squarefree integer. Bounds how LONG gaps can be near x (~10⁶-scale at 2×10¹⁸);
  does not help locate first occurrences.
- **Actionable math found** (added to plan): exact window-cover test, CRT
  upper-bound shrinking, wheel periodicity — see docs/03-implementation-plan.md
  Milestones 3b and 7.

## 2. Expected magnitude (two independent estimates)

**Estimate A — empirical geometric growth.** The known values Qgap(9)→Qgap(18) grow by a
geometric mean factor of ≈ **10.4 per step**. Extrapolating one step from Qgap(18) = 1.2578×10¹⁷:

> Qgap(19) ≈ **1.3×10¹⁸**

**Estimate B — geometric midpoint of the (revised) bracket.**

> Qgap(19) ≈ √(1×10¹⁸ × 3.1311×10¹⁹) ≈ **5.6×10¹⁸**

The two estimates now straddle: A says just above the floor, B says mid-bracket.
**Working estimate: Qgap(19) ≈ 1–5×10¹⁸**, with the caveat that Estimate A has
empirically undershot (the ×10.4 rate varies between ×0.84 and ×213 per step).

## 3. Compute cost (order-of-magnitude, to be replaced by measured benchmarks)

Cost model: a segmented prime-square sieve marks multiples of each p² ≤ X in a segment.
Per number, expected marks ≈ Σ 1/p² over p² ≤ X ≈ 0.4526. Memory for the prime list
up to √(3.13×10¹⁹) ≈ 5.6×10⁹: ≈ 2.5×10⁸ primes ≈ 2 GB — RAM-feasible.

| Hardware assumption | Aggregate throughput | Scan to 2×10¹⁸ (central est.) | Scan to 3.13×10¹⁹ (CRT bound, full verification) |
|---|---|---|---|
| 1 modern core | 2×10⁸–10⁹ n/s | 1–3 months | 16–80 years |
| 32 cores | 6×10⁹–3×10¹⁰ n/s | 2–10 days | 6–30 months |
| 64 cores / AVX-512 wheel sieve | 1×10¹⁰–1×10¹¹ n/s | 1–5 days | 3–15 months |

With the floor now at ~1×10¹⁸, the **campaign scan is halved**: (1e18 → central est.)
is only ~1–2×10¹⁸ numbers *starting from the floor*, not 2×10¹⁸ from the old floor.

**Conclusion:** on a single 32–64 core machine, reaching the central estimate is
**days-to-weeks of wall time**; full verification to Wong's CRT bound is
**months-scale** — or much less if Milestone 7 (CRT shrinking) lands a tighter
upper bound first. **Phase 2's benchmark replaces this table.**

## 4. Decision requested

Approve proceeding with the revised plan: target Qgap(19); re-verify the MOT floor
as the campaign's first milestone; run CRT-bound shrinking as a parallel track.

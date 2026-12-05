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

## 3. Compute cost — REVISED WITH MEASURED NUMBERS (2026-12-03)

**Measured (engine v1, single core, Apple Silicon):**

| Configuration | Throughput | Stable across scales? |
|---|---|---|
| no-skip (full enumeration) | 2.73–2.79×10⁸ n/s | yes (1e12 → 1e15 identical) |
| skip (v1 bug: full-scan + sort per skip) | 9×10⁴–2.3×10⁶ n/s | **degrades with N** |
| skip (v1 fixed: prefix-advance) | **7.84–8.81×10⁸ n/s** | yes — **3.2× faster than no-skip**, matching the paper's ~5× claim |

**Honest correction:** the original §3 table below contained an arithmetic
error (seconds→days conversion) that overstated feasibility ~1000×. The
measured numbers give, for a 32-core machine (≈2.5×10¹⁰ n/s aggregate at
fixed-skip v1 rates):

| Scan target | Numbers to sieve (from the 1e18 floor) | Wall time, 32 cores, v1 rates |
|---|---|---|
| To central estimate (~1.3–1.5×10¹⁸) | ~3–5×10¹⁷ | **~4–6 months** |
| To bracket midpoint (5.6×10¹⁸) | ~4.6×10¹⁸ | ~5 years |
| To CRT bound (3.13×10¹⁹) | ~3×10¹⁹ | ~38 years |

Milestone 3b speedups (exact window test, SoA layout, wheel) target another
2–5×; Milestone 7 (CRT shrinking) directly shrinks the mandatory ceiling.
Full-bracket verification on one machine remains impractical — the campaign
is therefore structured as: scan-from-floor until first 19-gap (expected
months), then decide on continued verification.

(Original estimate table retained below for the record, with the caveat that
its "days" column was wrong by ~1000×.)

| Hardware assumption | Aggregate throughput (assumed) | "Scan to 2×10¹⁸" as originally claimed | TRUE at measured rates |
|---|---|---|---|
| 1 modern core | 2×10⁸–10⁹ n/s | "1–3 months" | ~2–8 years |
| 32 cores | 6×10⁹–3×10¹⁰ n/s | "2–10 days" | ~2–8 years |
| 64 cores / AVX-512 | 1×10¹⁰–1×10¹¹ n/s | "1–5 days" | ~1–7 years |

## 4. Decision requested

Approve proceeding with the revised plan: target Qgap(19); re-verify the MOT floor
as the campaign's first milestone; run CRT-bound shrinking as a parallel track.

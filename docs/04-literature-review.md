# Phase 1 — Literature Review (post-2012 state of the art)

*Compiled 2026-12-02. Purpose: establish what changed in the 14 years since
Marmet's paper before committing campaign compute. Every claim here was read
from the source (abstract at minimum); nothing accepted on hearsay.*

## 1. Computational results that changed our starting position

### Mossinghoff, Oliveira e Silva, Trudgian — "The distribution of k-free numbers" (arXiv:1912.04972, v2 2020)

- Computes R_k(x) error terms and presents **empirical results on gaps between
  squarefree numbers up to x = 10¹⁸**.
- Subsequent literature (Kumchev et al. 2023, below) summarizes: "Their
  computational work establishes the size of the longest gaps up to 10¹⁸",
  with the 18-run at 125 781 000 834 058 568 still the largest known.
- **Consequence for us:** the verified floor for Qgap(19) moves from Marmet's
  1.2587×10¹⁷ to ≈1×10¹⁸ — an 8× reduction of the campaign interval.
- **Project rule applied:** we do not accept this on trust. Milestone 4.5
  re-verifies (1.2587×10¹⁷, 10¹⁸] with our own engine and cross-checks any
  14+ gaps found against their record-gap list.
- Their exact verified floor and record-gap table (their Table 3) still needs
  extraction from the full text — TODO during Milestone 4.5 preparation.

## 2. Theoretical results (context, not directly applicable)

### Kumchev, McCormick, McNew, Park, Scherr, Ziehr — "Explicit Bounds for Large Gaps Between Squarefree Integers" (arXiv:2211.09975; J. Number Theory 254, 2024)

- Explicit unconditional bounds: **every interval (x, x + 11x^{1/5} log x]
  contains a squarefree integer** for x ≥ 2; constants improve at x ≥ e^400 etc.
- At x ≈ 2×10¹⁸ this caps any run's length at ≈ 11·(2×10¹⁸)^{1/5}·ln(2×10¹⁸) ≈ 3×10⁶ —
  vastly above 19, so it does not help locate first occurrences.
- Useful for the project as: (a) independent confirmation that our Qgap(18)
  record target is consistent with known theory; (b) a sanity ceiling if we
  ever hunt gaps of length ≫ 19 (the theory says lengths near x cannot exceed
  ~x^{1/5} log x).
- Cites both Marmet and MOT 2019 as the computational state of the art —
  confirming no newer first-occurrence results exist in that lineage.

### Other (from OEIS cross-references)

- Pandey (arXiv:2401.13981, 2024): squarefree numbers in short intervals —
  analytic; no algorithmic consequence for us.
- Roth (1951), Filaseta–Trifonov (1990–1994): classical gap theory, already
  cited in Marmet's paper.

## 3. OEIS status (checked 2026-12-02)

| Sequence | Content | Status |
|---|---|---|
| A051681 | First run of **exactly** n non-squarefree (our Qgap) | 18 terms, matches paper; our target a(19) unassigned |
| A045882 | First run of **at least** n | a(10) = a(11) = 221167422 (exactly-length ≠ at-least semantics in action) |
| A020753/54/55 | Record (increasing) gap starts/lengths/endpoints | Cross-check set for our scan results |
| A053797 | Successive gap lengths | Companion data for validation |
| A107079 | NP2min[L] | Formula confirmed: a(n) = 1 + #{squarefree < n}; matches our independent computation L=1..24 |
| A013929, A005117 | Non-squarefree / squarefree numbers | Base sequences |

## 4. Algorithmic state of the art

**No published post-2012 replacement for Marmet's enumeration exists.** The
improvements available to us (added as Milestones 3b/7) are our own
derivations, to be benchmarked against v1 per project rules:

1. **Exact window-cover test** — in the nsqf enumeration, the non-square-free
   positions in a window are exactly the nsqf entries in it; a run of length
   ≥ L starting at s exists iff the entries in [s, s+L−1] are consecutive
   integers. This is an exact decision test replacing the heuristic spacing
   of Improvements V/VII, and it consumes a whole run per walk.
2. **CRT upper-bound shrinking** — Wong's Qgap(19) ≤ 3.1311×10¹⁹ was found in
   2000; modern local search over modulus assignments should find smaller
   witnesses, directly shrinking the campaign's mandatory interval.
3. **Wheel periodicity** mod W = ∏ small p² (4·9·25·49 = 44100) — standard
   sieve practice, applicable to the marking cost.
4. **Bitmap segmented sieve + SIMD word-parallel run detection** — engineering
   track with an estimated 2–5× over v1; GPU potentially 10–50× beyond that.

## 5. Bottom line for the campaign

The bracket for Qgap(19) is now **(≈1×10¹⁸, 3.1311×10¹⁹]** (~31× wide, was
249×). Central estimate 1.3–5.6×10¹⁸ sits close above the new floor. The
campaign's first compute milestone is re-verifying the floor interval; the
highest-leverage parallel track is CRT shrinking.

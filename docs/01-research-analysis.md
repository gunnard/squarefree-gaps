# Phase 1 — Research Analysis & Algorithm Specification

*Source: L. Marmet, "First occurrences of square-free gaps and an algorithm for their
computation", arXiv:1210.3829v1 (2012). All algorithm content below is extracted from
the paper; this document adds the correctness-relevant reading an implementation must
honour.*

*Correction to the original project brief: the paper's title is as above — the
"Ancient Maya GCD problem" is a different Marmet paper and not the reference here.*

## 1. Definitions (project semantics — the oracle must encode exactly this)

- A number n is **square-free** iff no prime p has p² | n. (1 is square-free.)
- A **square-free gap of exactly length L** starts at N when N…N+L−1 are all
  non-square-free, and N−1 and N+L are both square-free.
- **Qgap(L)** = smallest such N.
- Note this is *exactly*-length semantics — different from OEIS A045882 ("at least L").
  A run of 11 does NOT witness Qgap(10): the window N…N+9 inside it has a
  non-square-free right neighbour. This is why the published table is non-monotonic
  (Qgap(11) = 221167422 < Qgap(10) = 262315467) — **explained, not anomalous**.

## 2. NP2min[L] — the central combinatorial input

Minimum number of *distinct* prime squares required to make L consecutive numbers
non-square-free (paper §2.4.4, OEIS A107079):

| L | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|----|----|----|----|----|----|----|----|
| NP2min | 1 | 2 | 3 | 4 | 4 | 5 | 6 | 7 | 7 | 7 | 8 | 9 | 9 | 10 | 11 | 12 | 12 |

Values for L=18+ must be taken from A107079 / recomputed during implementation
(a dynamic-programming/interval-cover computation). **Correctness-critical:** this table
drives the skip logic; a wrong NP2min[L] makes the sieve *miss* gaps.

## 3. The base algorithm

Maintain, for every prime p with p² ≤ Nmax:
- `p2[i] = p²`
- `nsqf[i] = smallest multiple of p2[i] that is > N`

Then: **next non-square-free number = min over i of nsqf[i]**. Pop it (set N = nsqf[0]),
advance that entry by its p2, re-sort. Iterating this enumerates all non-square-free
numbers in increasing order; consecutive N's differing by 1 form gaps.

Correctness notes:
- When several nsqf[i] are equal (n divisible by several squares), **every** tied entry
  must be advanced, not just one — duplicate-multiple handling is a classic bug source.
- Array size ≈ 2√Nmax/ln√Nmax.

## 4. The seven optimizations (in paper order)

| # | Name | Idea | Why it's correct | Measured gain |
|---|------|------|------------------|---------------|
| I | Compact arrays | Two arrays (p2, nsqf) instead of a full integer list | Equivalent enumeration of non-square-free numbers | memory ↓ |
| II | Skip non-squares | A gap of length ≥ Lmin needs ≥ NP2min[Lmin] distinct prime squares; if nsqf[NP2min[Lmin]−1] > nsqf[0] + Lmin, no gap exists in that span — jump N to nsqf[NP2min−1] − Lmin + 1 | Interval [nsqf[0], nsqf[k]] contains at most k non-sf "events"; with k < NP2min[Lmin] no L-run can start there | ~5× |
| III (Wetherell) | Base separation | Remove the k1 = NP2min[Lmin]−1 smallest prime-squares from the priority array; handle them by trial division | Any L≥Lmin gap needs ≥ NP2min[Lmin] squares; the largest k1 squares alone can never complete one | enables IV–VII |
| IV (Wetherell) | Precomputed mods | For the small (base) primes store N mod p²; testing N+d reduces to comparing stored mod with −d (mod p²) | Modulo arithmetic identity; related offsets share the stored remainder | — |
| V (Wetherell) | Closeness test | With base k2 = NP2min[Lmin]−2, a candidate N = nsqf[k2] can only start a gap if nsqf[k2+1] ≤ N + Lmin − 1 | Two large squares spanning > Lmin leave too few distinct squares to cover the window | large constant factor |
| VI (Wetherell) | Chained list | Sort via a `next[]` linked list; never move nsqf/p2 data; keep p2 sorted increasing so re-insertion search starts at head−1 (halved) | Ordering invariant maintained by 2-pointer relink | ~3× |
| VII | Three-square spacing | Base k3 = NP2min[Lmin]−3; candidate viable only if nsqf[head] and nsqf[next[next[head]]] differ by ≤ Lmin−1 | Same covering argument, one square larger | +37% (Lmin=14) |

Paper notes 4+ large squares in the comparison makes it *slower* (tested L>13).

## 5. Complexity

Average number of re-sort moves per popped non-square-free number:
S(m) = (m−1)/p²(m) + Σ_{i>m} 1/p²(i), summed over m → **2·Σ_{i≥2} (i−1)/p²(i) ≈ 1.30**
(converges; independent of N). So the algorithm is **O(1) amortized per
non-square-free number** after the base-mod bookkeeping — total cost is essentially
linear in the count of non-square-free numbers scanned (≈39% of all integers).

## 6. Verification protocol (what the paper did NOT fully specify — we must)

- Boundary proof: N−1 and N+L must be *proven* square-free. For N up to ~10¹⁵ the
  oracle does trial division; beyond that, factor the boundary numbers with
  Pollard Rho/ECM (repo already ships `factor.cpp` + NTL for exactly this) and check
  no squared prime divides. A composite boundary number with all distinct primes is
  square-free — proving it requires its full factorization (or a squarefree-certificate
  method we design in Phase 2).
- Interval proof: no witness in (previous record, candidate). Requires scanning that
  whole interval with a sieve whose correctness is established on oracle-agreed ranges.
- The repo's `checkresult.cpp` exists for this purpose — assessed in doc 02.

## 7. Known-result provenance (from the paper + OEIS)

| L | Qgap(L) | Found by | Date |
|---|---------|----------|------|
| 1–8 | 4 … 1 092 747 | E. Friedman | pre-1999 |
| 9 | 8 870 024 | P. De Geest | pre-1999 |
| 10 | 262 315 467 | D. Bernier | Aug 1999 |
| 11 | 221 167 422 | P. De Geest | pre-1999 |
| 12–15 | 4.7×10¹⁰ … 7.9×10¹³ | L. Marmet | Oct–Nov 1999 |
| 16 | 3 215 226 335 143 218 | McGregor-Dorsey *et al.* (incl. G. Engebreth) | Jul 2000 |
| 17 | 23 742 453 640 900 972 | E. Wong *et al.* (incl. G. Engebreth) | Jul 2001 |
| 18 | 125 781 000 834 058 568 | L. Marmet *et al.* (incl. G. Engebreth) | Sep 2005 |

Additional Wong CRT upper bounds (gap **exists** but is not the first occurrence):
Qgap(19) ≤ 31 310 794 237 768 728 712, through Qgap(24) ≤ 2.85×10³⁰.

**Post-2012 update (see docs/04-literature-review.md for full citations):**
Mossinghoff–Oliveira e Silva–Trudgian (2019) extended the computational record
to x = 10¹⁸ — the longest known gap remains 18, so Qgap(19) > ≈1×10¹⁸. The
"open item" below is RESOLVED: no published first-occurrence improvements since
2012, and no published algorithmic replacement for the Marmet enumeration.
Our improvement tracks (exact window-cover test, CRT bound shrinking) are
original derivations, added as Milestones 3b/7.

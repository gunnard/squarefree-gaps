# Research Log — Square-Free Gaps Revival

## 2026-12-02 — Phase 0 + Phase 1 research session

**Sources read:**
- arXiv:1210.3829v1 full text (HTML) — complete paper extracted
- OEIS A051681 (matches prompt table exactly, 18 terms, status: approved)
- OEIS cross-refs noted: A045882 (at-least-L variant), A107079 (NP2min), A013929
- GitHub repo sikefield3/double-square — metadata, README, full src/ listing

**Findings:**
1. Paper title correction: "First occurrences of square-free gaps and an algorithm
   for their computation" (the Maya GCD paper is a different work — brief was wrong).
2. Verified floor for Qgap(19): no gap > 18 up to N = 125 870 000 000 000 000.
3. Wong CRT upper bound: Qgap(19) ≤ 31 310 794 237 768 728 712.
4. Central estimate Qgap(19) ≈ 2×10¹⁸ (empirical ×10.4/step model and bracket
   midpoint agree). Compute table drawn: central estimate reachable in days-to-weeks
   on 32–64 cores; full verification to CRT bound is months-scale. To be replaced
   by measured benchmarks in Milestone 2.
5. The published table's non-monotonicity (Qgap(11) < Qgap(10)) is explained by
   exactly-length gap semantics, not an error.
6. Repo: GPL-3.0, C++/NTL, dormant since 2019-06-09, params hardcoded, `sqfmarmet.cpp`
   is the core, ships factorization + checkresult for verification.
7. Engebreth credited in the paper's acknowledgements for Qgap(16), (17), (18) team
   efforts — Gunnard is a named contributor on the original project.

**Decisions:**
- Write our own engine from the paper's spec rather than porting repo code
  (avoids GPL entanglement unless we choose GPL-3.0; repo assessed as reference).
- Oracle-first development; no optimization before cross-validation passes.
- Verification independence beyond ~10¹⁵ comes from boundary factorization
  (Pollard Rho/ECM), since both engines are sieve-class above that.

**Deliverables produced:**
- docs/00-reality-check.md
- docs/01-research-analysis.md
- docs/02-repo-assessment.md
- docs/03-implementation-plan.md

**Open items for Milestone 0:**
- Clone + source review of sqfmarmet.cpp (fidelity, overflow, NP2min table depth)
- results/ contents provenance
- NP2min(18), NP2min(19) from A107079
- Check whether Qgap(10)…(18) values were improved anywhere since 2012

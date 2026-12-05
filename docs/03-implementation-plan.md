# Phase 1 — Phased Implementation Plan

*Pending approval. No engine code is written before sign-off.*

## Milestone 0 — Foundation (half day)
- [ ] Clone `double-square`; record commit SHA; review `sqfmarmet.cpp` against the
      paper's Improvements I–VII (fills the six open questions in doc 02)
- [ ] Inspect `results/`; catalogue any claimed values with provenance
- [ ] Confirm NP2min values for L=18, 19 from A107079; recompute independently
- [ ] Create repo skeleton: `oracle/`, `engine/`, `tests/`, `docs/`, `results/`,
      `RESEARCH_LOG.md`; choose license (GPL-3.0 only if we port repo code)

## Milestone 1 — Oracle (Python, 1–2 days)
- [ ] `oracle/sqf.py`: exact-semantics square-free test (trial division to isqrt)
- [ ] `oracle/qgap.py`: exact Qgap(L) search for L ≤ 8 (validates known table values 1–8)
- [ ] Golden tests: Qgap(1..8) = 4, 8, 48, 242, 844, 22020, 217070, 1092747
- [ ] Boundary-exactness tests (window inside a longer run must NOT witness)

## Milestone 2 — Engine v1 (C++20, 3–5 days)
- [ ] Faithful port of Improvements I–II only (nsqf/p2 arrays + skip logic)
- [ ] uint64 core, checked arithmetic, `__int128` for p²·k products
- [ ] Cross-validation vs oracle on randomized + exhaustive small ranges
- [ ] **First throughput benchmark** — replaces the Phase 0 estimate table

## Milestone 3 — Engine v2 (2–4 days)
- [ ] Improvements III–VII (base separation, mods, closeness test, chained list,
      three-square spacing) — each behind a flag, each benchmarked individually
- [ ] Overflow-fuzz tests at 2⁶³, 2⁶⁴, 2¹²⁸ boundaries
- [ ] Segmented/partitioned execution, resumable checkpoints (SQLite)

## Milestone 4 — Reproduction (compute-bound; duration from benchmarks)
- [ ] Reproduce Qgap(9)…Qgap(15) (cheap — ≤ 8×10¹³)
- [ ] Reproduce Qgap(16)–Qgap(18) with full preceding-interval verification
- [ ] Cross-check vs double-square's `checkresult` where applicable
- [ ] Mismatch report (expect none; investigate any)

## Milestone 4.5 — Re-verify the modern floor (added 2026-12-02)
- [ ] Scan (1.2587×10¹⁷, 1×10¹⁸] — the interval Mossinghoff–Oliveira e
      Silva–Trudgian (2019) claim is free of 19+ gaps
- [ ] On completion: our campaign floor becomes self-verified ≈1×10¹⁸
- [ ] Cross-check any 14+ gaps found against their published record-gap list
      (they report the longest gaps to 10¹⁸ — a mismatch means either their
      list or our sieve is wrong; investigate before proceeding)

## Milestone 3b — Algorithmic improvements (research + benchmark; parallel)
The paper's Improvements V/VII are heuristic spacing tests. Available upgrades,
each requiring justification + test + benchmark per project rules:
- [ ] **Exact window-cover test**: non-sf positions in a window are exactly the
      nsqf entries in it — a run of length ≥ L starts at s iff the entries in
      [s, s+L−1] are consecutive integers. Exact, replaces heuristic skipping,
      consumes whole runs per walk. Benchmark vs v1.
- [ ] **Wheel periodicity** mod W = ∏ small p² (4·9·25·49 = 44100): precomputed
      residue patterns cut small-prime marking work.
- [ ] **Bitmap segmented sieve + word-parallel run detection** (SIMD): separate
      implementation track; compare honestly against the nsqf design.

## Milestone 7 — CRT upper-bound shrinking (parallel track, high leverage)
Wong's Qgap(19) ≤ 3.1311×10¹⁹ came from 2000-era search over CRT modulus
assignments. Goal: find a SMALLER witness for a 19-gap, directly shrinking the
campaign's mandatory verification interval.
- [ ] Reproduce Wong's construction method from the paper's description
- [ ] Modern search: simulated annealing / hill-climbing over modulus
      assignments (which prime-squares cover which positions of the 19-run)
- [ ] Acceptance: a verified 19-gap witness < 3.1311×10¹⁹ (each position
      certified divisible by its assigned prime-square)
- [ ] Every improvement updates the reality-check bracket + campaign budget
- [ ] Note: minimality is NOT claimed — this only shrinks the search ceiling

## Milestone 5 — Boundary verification pipeline (2–3 days)
- [ ] Pollard Rho / ECM factorization for gap boundaries (independent of sieve)
- [ ] Candidate protocol: sieve finds → boundaries factored → interval re-verified
- [ ] Machine-readable exports + experiment metadata

## Milestone 6 — The Qgap(19) campaign (weeks, benchmark-gated)
- [ ] Partition [1.2587×10¹⁷, upper-confirmation-target] into checkpointed segments
- [ ] Run; on candidate: full claim protocol (doc 01 §6)
- [ ] Stretch: extend verified floor toward Wong's bound 3.1311×10¹⁹

## Governance (applies throughout)
- Every optimization: mathematical justification + test + before/after benchmark
- Research log entry per change; results labelled PROVEN / REPRODUCED / EXPLORATORY
- AI never the numerical authority; deterministic code generates all results

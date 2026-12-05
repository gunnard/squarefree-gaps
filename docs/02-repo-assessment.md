# Phase 1 — Repository Assessment: sikefield3/double-square

*Assessed from repository metadata, README, and file tree. Source-level review
of `sqfmarmet.cpp` (23 KB — the core) happens at the start of Phase 2, cloned
locally, before any engine code is written.*

## Facts

| Item | Finding | Implication |
|---|---|---|
| License | **GPL-3.0** | Our revived project may reuse/derive code only if ITSELF GPL-3.0 (or compatible). Design decision: our new engine will be original code → free to choose, but porting ideas from sqfmarmet.cpp verbatim would bind us to GPL-3.0. Recommend: our own implementation from the paper's spec; reference the repo, don't copy. |
| Language | C++ + CMake; depends on **NTL** (Victor Shoup's number theory library) | NTL provides big-integer & factorization machinery — useful for boundary verification; a dependency to evaluate (license: LGPL-ish for NTL → check compat) |
| Activity | Last push **2019-06-09**, 1 star, no forks, default branch `add-license-1` (license added post-hoc — check commit history for pre-license provenance) | Effectively dormant; treat as frozen reference artifact |
| Config | **No CLI options — parameters are hardcoded in source** (README, 2019-05-15) | Directly addresses our Phase 4 requirement: config files/CLI are a genuine improvement |
| Results | `results/` directory present (contents not yet inspected) | May contain prior search outputs — provenance check needed before trusting |

## File map (src/)

| File | Role (inferred from name/size) | Phase-2 review focus |
|---|---|---|
| `sqfmarmet.cpp/.h` (23 KB / 5 KB) | **The Marmet algorithm implementation** — nsqf/p2 arrays, base, chained list | Fidelity to Improvements I–VII; duplicate-multiple handling; overflow behaviour beyond 2⁶⁴; NP2min table correctness |
| `sqfsorter.cpp/.h` (3.3 KB) | The chained-list sorter (Improvement VI) | Sort-invariant correctness; head/next relink edge cases |
| `checkresult.cpp/.h` (2.9 KB) | Result verification | What it actually proves (boundaries? interval?) — maps to our verification protocol |
| `factor.cpp/.h` (3 KB) | Factorization (likely boundary square-freeness proofs via NTL) | Algorithm used; whether it proves square-freeness or merely tests |
| `primetester.cpp/.h` (3.6 KB) | Primality/probable-prime testing | Used where? |
| `global.h` | Shared config/constants | Where search limits are hardcoded |
| `main.cpp` (2.8 KB) | Entry point | What the default run does; benchmark baseline |

## Open questions for the Phase 2 clone-and-review session

1. Does `sqfmarmet.cpp` implement all seven improvements or a subset?
2. Integer types used — where does it silently break past 2⁶³/2⁶⁴? (Qgap(18) ≈ 1.26×10¹⁷
   fits in uint64, but p²·k products and nsqf additions can overflow.)
3. Does `checkresult` verify both gap boundaries *and* the preceding interval?
4. NP2min table: how far does it go, is it computed or hardcoded, is it correct?
5. What is in `results/` — reproduced values? new claims? provenance?
6. Does anything in it constitute a *new* mathematical result not in the 2012 paper?

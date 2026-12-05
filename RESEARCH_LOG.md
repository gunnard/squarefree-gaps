# Research Log — Square-Free Gaps Revival

## 2026-12-04 — 1e14 parallel campaign chunks 1–2 complete: 0 gaps

- **Chunk 1:** [125,881,000,000,000,001, 125,981,000,000,000,000], 8 workers,
  engine 5, 1e12 segments. **3h37m** (05:54:40 → 09:32:03Z), 0 gaps, no
  failures. State `results/par_campaign_1e14/`.
- **Chunk 2:** [125,981,000,000,000,001, 126,081,000,000,000,000], 8 workers,
  engine 5, 1e12 segments. **3h50m** (09:32:22 → 13:22:45Z), 0 gaps, no
  failures. State `results/par_campaign_2e14/`.
- Cumulative verified range (this campaign): [125,870,000,000,000,000,
  126,081,000,000,000,000] = **2.11e14** numbers, **0 gaps** of length >= 19.
- Launched chunk 3: [126,081,000,000,000,001, 126,181,000,000,000,000], 8
  workers (`results/par_campaign_3e14/`, out `results/par_campaign_3e14_gaps.jsonl`).

## 2026-12-04 — 1e13 chunk complete; parallel campaign runner (8 workers)

**Single-worker campaign:** [1.2587e17, 1.25881e17] completed: 111 segments,
2:19:21, **1.32e9 n/s**, 0 gaps; checkpoint at 125,881,000,000,000,001.

**Parallel runner (`scripts/campaign_parallel.py`):** splits [start, end]
into N blocks, runs one `campaign.py` worker per block (each with its own
resumable state + JSONL), then merges and de-duplicates the gaps. `--status`
aggregates worker progress. Validated: 4 workers over [2,100000] produced
exactly the same 63 gaps as the single-core run, no duplicates.

**Launched:** 8 workers over [125,881,000,000,000,001, 125,981,000,000,000,000]
(1e14), engine 5, 1e12 segments, state in `results/par_campaign_1e14/`.
Expected ~2.8 h at ~1.3e9 n/s per worker (8 cores).

**Qgap(15) reproduction:** the single-core run reached 10.1% (8e12 of 7.9e13)
after 2:18, 0 gaps; it was stopped at that checkpoint and relaunched with
**4 parallel workers** over the full range (`results/par_repro15/`), ~4.2 h
ETA instead of ~16 h remaining. The old state remains at
`results/repro15_state.json` as a record. Together the 8-worker campaign and
4-worker Qgap(15) use all 12 cores.

## 2026-12-03 — Campaign harness tests added

`tests/test_campaign.py` (5 tests, 0.6 s): full run finds 844/1680; resume
after `--max-segments` is duplicate-free; a larger `--end` resumes from the
checkpoint; shrinking `--end` is refused; `--status` reports progress.
`make test` now = engine selftest + oracle unittest + cross-validation +
campaign-test — all green.

## 2026-12-03 — Campaign extended to 1.25881e17 (1e13 chunk)

`scripts/campaign.py` now accepts a larger `--end` on resume (the other
structural parameters must match), instead of forcing a reset. The 1e12
checkpoint at 125,871,000,000,000,001 was extended to
**125,881,000,000,000,000** (1e13 more numbers, 100 × 1e11 segments,
~2.4 h at the measured 1.28e9 n/s). Still only ~1.1e-5 of the
(1.2587e17, 1e18] re-verification interval — the campaign is compute-bound,
not harness-bound.

## 2026-12-04 — Qgap(15) reproduced (parallel campaign)

Qgap(15) = **79,180,770,078,548** (length 15) reproduced.

- Run: 4 parallel workers, engine 5, `[2, 79,180,770,078,573]`, min_length 15,
  1e12 segments (`results/par_repro15/`).
- Started 2026-12-04 05:55:37 UTC, completed 2026-12-04 13:15:09 UTC (~7h20m wall).
- Result: **1 gap total**, no other gaps/anomalies. All workers exit 0.
- Gap record: `{"start": 79180770078548, "length": 15, "segment_start": 78385575558931, "segment_end": 79180770078573, "found_at": "2026-12-04T13:15:09.151055+00:00"}` (merged to `results/par_repro15_gaps.jsonl`).
- Matches OEIS A051681 / known table exactly. Confirms no run of 15+ before 79,180,770,078,548 in this scan.

## 2026-12-03 — Qgap(14) reproduced

`tests/verify_known_table.py --through 14` → **PASS 14/14 in 2091.2 s**
(34.9 min; engine 1, one `--min-length 9` scan of [2, 1,043,460,553,388]):

- Qgap(14) = **1,043,460,553,364** (matches OEIS A051681)
- no run longer than 14 appeared before Qgap(14) — 0 anomalies
- `results/known_table_verification.json` now carries through=14

The JSON was written before the `engine_id` field was added, so it records
the binary path but not `engine_id`; the run used engine 1. Qgap(15) =
79,180,770,078,548 is the next reproduction target: a `--min-length 15`
scan is ~25 h, so it should run as a checkpointed campaign slice rather than
a single verifier invocation.

## 2026-12-03 — CRT DFS: 15-min negative result, root cause found (prime pool)

**Run:** `crt/crt_search.py --minutes 15` (old code) → **2,920,583 nodes,
0 valid witnesses**, best remains Wong's 31,310,794,237,768,728,712, timeout.
Only **one** of the 36 structural variants (a4=0, b9=0) was reached; the DFS
never got to Wong's (a4=0, b9=2) within the budget.

**Root cause:** the prime pool was `p > 41`, which excludes
5,7,11,13,17,19,23,29,37 (and 43 is only just outside). Wong's verified
witness uses exactly those small primes plus 83 and 211 for the 12 singles.
Excluding them makes the CRT modulus enormous, so a smaller least solution is
effectively unreachable. The variant order also started at (0,0) instead of
the known-good (0,2).

**Fixes in `crt/crt_search.py`:**
- pool = every prime > 3 (2 and 3 stay reserved for the 4/9 structure);
- variants start at (0,2), then the rest;
- prime order ascending (small primes first).

**Re-test:** 1-minute runs with the fixes reach ~190k nodes in the (0,2)
variant, still 0 witnesses (~3.2k nodes/s — Python big-int bound). The fair
15-minute re-test with the fixed search: **2,878,434 nodes, still only
variant (0,2) completed, 0 witnesses, no improvement** over Wong.

**Decision:** park the Python CRT DFS. At ~3.2k nodes/s it cannot explore a
meaningful fraction of the assignment space, and the least CRT solution is
essentially uniform over a huge modulus, so more of the same is unlikely to
beat Wong. If this track is revisited: (a) a C++ `__int128` search (~100x
node rate) or (b) a constructive covering-system search (choose N, factor
N+j, derive the covering squares) — not more Python DFS. Priority stays on
the campaign, where compute maps directly to verified range.

## 2026-12-03 — Campaign started; segment-size scaling measured

**First real campaign checkpoint (engine 5, min_length 19):** the first run
(accidentally [1.2587e17, 1.2589e17], 2e13) completed 36 segments / 3.6e11
numbers in 5m28s at **~1.1e9 n/s**, 0 gaps, then was stopped so the range
could be corrected. That rate is above the 1e15 benchmark because Lmin=19
skips more aggressively.

**Scaling finding (operational):** every engine invocation rebuilds the prime
sieve to sqrt(end) and the sorted prime-square queue. At 1.25e17 that is
~19M entries and ~9 s of setup per segment, so 1e10 segments are
setup-dominated (≈9 s setup for ≈9 s scan). Campaign default segment raised
from 1e9 to **1e12**; README notes 1e11–1e12 amortizes it. The proper fix
for a months-long run is a persistent engine across segments (the current
harness shells out per segment); the checkpointing is still correct.

**Restarted** [1.2587e17, 1.25871e17] (1e12) with 1e11 segments, engine 5,
checkpointed state (gitignored). This is the first slice of the
(1.2587e17, 1e18] re-verification interval; 0 gaps expected in 1e12.

**CRT track:** Wong's 31,310,794,237,768,728,712 re-verified by factoring
N-1, N+19 and all 19 interior positions. A 15-minute structured DFS run is in
flight; the 1-minute smoke (138k nodes) found no improvement.

## 2026-12-03 — Engine 5 (SoA + 32-bit prime index): +5.5%, first win over v1

**Layout:** the sorted queue is split into `nsqf_` (u64) and a parallel
`pidx_` (u32) array of prime-square indices; the p2 values live in a small
table. A shift moves 8+4 = 12 bytes instead of v1's 16-byte `{nsqf, p2}`
entry, and p2 is fetched once per pop rather than copied on every shift.
Algorithm is otherwise v1 (Improvements I + II, same skip and boundary rules).

**Validation:**
- selftest ✓ (engines 1, 3, 4, 5)
- `tests/cross_validate.py` ✓ (engines 1/3/4/5, all 8 adversarial ranges)
- known-table reproduction Qgap(1..13) ✓ in **155.6 s** (v1: 162.9 s on the
  same [2, 8.246e10] scan — ~4.5% faster end-to-end)

**Benchmark** (Lmin=14, skip on, alternating reps, 2e9 ranges):

| scale | v1 | v5 | gain |
|---|---|---|---|
| 1e12 | 8.49–8.65e8 | 8.90–9.08e8 | ~+5% |
| 1e15 | 7.70–7.84e8 | 8.26–8.32e8 | ~+5.5% |

The gain is small but consistent across reps and scales — the first engine
change that beats v1.

**Decision:** v5 is the recommended engine for the campaign
(`--engine 5`); v1 remains the CLI default/reference until broader-range
testing. The verifier and campaign harness now accept `--engine`.

## 2026-12-03 — Milestone 4 baseline: Qgap(1..13) reproduced; campaign harness live

**Reproduction (engine v1, `tests/verify_known_table.py --through 13`):**

- L = 1..8: individual tiny scans; all match OEIS A051681.
- L = 9..13: one `--min-length 9` scan of [2, 82,462,576,243] in **162.9 s**
  (~8.5e8 n/s). First exact runs found:
  - Qgap(9)  = 8,870,024
  - Qgap(10) = 262,315,467
  - Qgap(11) = 221,167,422
  - Qgap(12) = 47,255,689,915
  - Qgap(13) = 82,462,576,220
  All match the published table. 5,675 runs of length >= 9 were seen; no
  14+ anomaly before Qgap(13).
- Machine-readable: `results/known_table_verification.json`.

**One-command runner (new):** `Makefile` targets `build`, `selftest`, `oracle`,
`crossvalidate`, `verify`, `test`, `bench`. `make test` = engine selftest +
oracle unittest (8 tests, 3.1 s) + cross-validation (engines 1/3/4). README
"Running the code" documents the same.

**Campaign harness (new):** `scripts/campaign.py` — resumable segmented scan:
- atomic checkpoint in `results/campaign_state.json`
- qualifying gaps appended to `results/campaign_gaps.jsonl`
- `--status`, `--max-segments`, `--reset`
- overlap default `max(min_length+1, 2e6)`, gaps de-duplicated by
  `(start, length)` so boundary-straddling runs are not missed
- demo verified: [2, 2000] min_length 5 found 844 and 1680 across segments;
  `--max-segments 2` then resume completed [2, 100000] with no duplicates.

**Next:** Qgap(14) verification is running in the background (~20 min,
1.043e12); Qgap(15) is ~25 h. Then the campaign can start from the verified
floor with checkpoints.

## 2026-12-03 — Engine 4 (bulk-prefix skip): validated, still behind v1

**What:** v3's chained list with the Improvement-II skip done in bulk. Instead
of popping and re-inserting every entry below `newN`, collect the prefix, set
each `nsf` to `first_multiple_ge(newN, p2)`, sort that (small, ~13-entry)
batch, and merge it back into the untouched suffix list. Regular enumeration
still uses the per-entry `pop_advance` insertion. File:
`engine/src/sqfgap4.hpp`; exposed as `--engine 4`.

**Validation:** selftest ✓ (Qgap(1..8) for engines 1, 3, 4; NP2min table);
`tests/cross_validate.py` ✓ for engines 1/3/4 on all 8 adversarial ranges
(through 1e10+20k), exact oracle equality.

**Benchmark** (Lmin=14, 2e9-number ranges, skip on, single core):

| engine | 1e12 | 1e15 |
|---|---|---|
| 1 (v1) | **8.66e8** | **7.53e8** |
| 3 (VI) | 3.61e8 | 3.49e8 |
| 4 (VI + bulk skip) | 5.02e8 | 4.25e8 |

Bulk-prefix recovers ~39% over v3 at 1e12 (3.61 -> 5.02e8) but v1 is still
~1.7x faster. The remaining cost is per-pop linked-list insertion during
normal enumeration plus prefix collect/merge overhead; v1's contiguous
sorted-array shifts stay cache-friendly and win.

**Decision:** v1 remains the engine of record. Engine 4 is kept as
`--engine 4` (validated, experimental). The chained-list line is closed for
now; the next engine experiment should target v1's hot loop with an SoA
layout (e.g. `nsqf` + 32-bit prime index, shifts of 12 bytes instead of 16,
or a packed `{nsqf,pidx}` array), not more linked-list tuning.

## 2026-12-03 — Engine 3 (Improvement VI chained list): bug fixed, validated, NOT a win

**Correctness bug (found when resuming the interrupted validation; fixed):**
in `MarmetV3::pop_advance()`, the `i == 0` reinsertion branch inserted the
advanced node *after* the current head and then moved `head_` to it whenever
`v < nsf_[head_]`. That orphaned the old head: after the first pop the p2=9
entry disappeared, so every multiple of 9 was never visited. Symptom: the
selftest spun at 100% CPU; `runs --engine 3` on [2,100] reported only the
multiples of 4. Fix: when `v < nsf_[head_]`, splice at the front
(`nxt_[i] = head_; head_ = i`), otherwise walk from the head. File:
`engine/src/sqfgap3.hpp`.

**Validation:** selftest ✓ (Qgap(1..8) reproduced by engines 1 and 3; NP2min
table matches A107079); `tests/cross_validate.py` ✓ on all 8 adversarial
ranges for both engines (through 1e10+20k), exact run-list equality with the
Python oracle.

**Benchmark** (Lmin=14, 2e9-number ranges, single core, skip on unless noted):

| engine | scale | n/s |
|---|---|---|
| 1 (v1) | 1e12 | **8.83e8** |
| 3 (VI) | 1e12 | 3.63e8 |
| 1 (v1) | 1e15 | **7.85e8** |
| 3 (VI) | 1e15 | 3.49e8 |
| 1 (v1) | 1e12, no-skip (2e8 range) | 2.68e8 |
| 3 (VI) | 1e12, no-skip (2e8 range) | 2.81e8 |

Without skip the chained list is only ~5% faster; with skip it is 2.2–2.4x
**slower**. Root cause: the skip path advances entries one at a time
(`while (nsf_[head_] < new_n) pop_advance()`), so every skipped entry pays a
linked-list reinsertion. v1 advances the sorted prefix in bulk. The skip is
the dominant optimization in v1 (3.2x over no-skip), so VI's pointer-write
gain is swamped.

**Decision:** v1 remains the engine of record. Engine 3 stays available via
`--engine 3` as an experimental/reference implementation, clearly non-default
and now validated. Milestone 3b should not spend more time on VI pointer
tuning; next sound candidates are SoA layout and/or a bulk-prefix advance for
the chained list (advance the prefix, then rebuild/re-sort the list), followed
by a re-benchmark against v1.

## 2026-12-03 — Milestone 3b first candidate REFUTED (window-cover walk)

**Finding (with counterexample):** the proposed "consume-loop" engine — walk
the sorted nsqf array consuming a whole run per step — is mathematically
unsound. Counterexample: the run 844–848 (Qgap(5)).
- 844 = 4·211, 845 = 5·13², 846 = 2·3²·47, 847 = 7·11², 848 = 4·212 = 2⁴·53.
- Positions 844 AND 848 are both covered by the SAME square (4²). In the
  nsqf array there is no p2=16 entry (16 is not a prime square, and is
  redundant — multiples of 16 are already flagged by the 4-entry).
- The consume-walk consumes the 4-entry at 844; position 848 is then
  invisible (the entry's next multiple, 848, only appears after the entry
  advances). The walk declares a hole at 848 → reports run_len=4 instead
  of 5 → the genuine Qgap(5)=844 is lost. Cross-validation caught it
  exactly as designed (oracle diff on [840, 860]).

**Lesson: Marmet's pop discipline (pop min → advance → pop) is
load-bearing.** A single prime-square may cover several positions inside
one run, so run membership is only revealed incrementally through
advancement. Any batched "inspect the window" shortcut must either advance
consumed entries mid-walk (degenerating back into the pop loop) or risk
exactly this loss.

**Action:** engine 2 (sqfgap2.hpp) reverted; v1 (pop loop + prefix-skip)
stands as the engine of record — selftest and 8-range cross-validation
re-confirmed after the revert. Milestone 3b continues with sound
candidates only: Improvement VI (chained-list sort, paper's ~3× claim) and
SoA layout — both pure engineering with no soundness risk. The exact
window-cover idea survives ONLY in a weaker form: after a run closes, the
next entry beyond the hole is known (walk artifact) and can seed the next
skip decision — to be explored against the existing skip logic later.

**Also:** debug instrumentation added then removed (env SQFGAP_DEBUG);
the p2=16-missing observation that cracked the case: 16 was never in the
array because the sieve correctly uses prime squares only.

## 2026-12-03 — Milestone 2 COMPLETE: benchmark + skip-performance fix

**Benchmark (single core, Lmin=14, 2e9-number ranges):**

| Config | 1e12 scale | 1e15 scale |
|---|---|---|
| v1 skip (buggy) | 2.27e6 n/s | 9.05e4 n/s |
| v1 no-skip | 2.79e8 n/s | 2.73e8 n/s |
| v1 skip (FIXED) | **8.81e8 n/s** | **7.84e8 n/s** |

**Bug 1 (mine, fixed):** skip implementation did a full linear scan of the
entry array plus a full std::sort per skip — 100-3000x slower than no-skip
and degrading with N. Fix: the array is sorted, so entries below the jump
target are a PREFIX; advance-by-reinsertion on the prefix only. Result:
388x (1e12) and 8664x (1e15) faster; skip now 3.2x faster than no-skip,
matching the paper's ~5x claim. Selftest + cross-validation still pass.

**Bug 2 (Phase 0 arithmetic error, corrected in docs):** the original
compute table claimed "days-to-weeks" — a seconds-to-days conversion
mistake. Measured truth: 32 cores at fixed-skip v1 rates (~2.5e10 n/s)
need ~4-6 months to scan floor->central estimate, ~38 years for the full
bracket. Milestone 7 (CRT shrinking) is therefore critical-path for a
full proof; the primary campaign structure is scan-from-floor until the
first 19-gap (expected months at v1 rates, less with Milestone 3b).

**Positives from measurement:** no-skip throughput is IDENTICAL at 1e12
and 1e15 scales — confirming the front-touching design keeps the hot
array cache-resident as N grows. The original team's aggregate rate
(6.7e8 n/s over 6 years) is beaten by ONE modern core at fixed-skip
rates (7.8e8 n/s).

Milestone 2 gates all green: build ✓ selftest ✓ cross-validation ✓
benchmark ✓. Milestone 2 complete.

## 2026-12-02 — Literature update: floor raised, improvement tracks added

**Post-2012 literature found (websearch):**
1. **Mossinghoff, Oliveira e Silva, Trudgian (arXiv:1912.04972, 2019)**: k-free
   computations to 10¹⁸ including empirical squarefree-gap results; the 2023
   Kumchev et al. paper summarizes their work as establishing the longest
   squarefree gaps to 10¹⁸ (18-gap still record). → Verified floor for
   Qgap(19) moves from Marmet's 1.2587e17 to ≈1e18. To be re-verified by us
   (Milestone 4.5) before the campaign relies on it.
2. **Kumchev, McCormick, McNew, Park, Scherr, Ziehr (arXiv:2211.09975, JNT 2024)**:
   explicit max-gap bounds ((x, x+11x^{1/5}log x] contains a squarefree number).
   Bounds gap LENGTHS near x; no help for locating first occurrences.
3. No published post-2012 algorithmic replacement for Marmet's enumeration —
   the core stands. OEIS A045882 correction note (Nielsen 2022) and record-gap
   sequences A020753/54/55 noted for cross-checking.

**Improvement tracks added to plan (user-approved):**
- Milestone 3b: exact window-cover test (mathematical observation: non-sf
  positions in a window are exactly the nsqf entries in it — a run of length
  ≥ L starting at s exists iff the entries in [s, s+L-1] are consecutive
  integers; exact test, replaces the heuristic spacing of Improvements V/VII),
  wheel periodicity, bitmap/SIMD alternative track.
- Milestone 7: CRT upper-bound shrinking (modern search for a smaller 19-gap
  witness than Wong's 3.1311e19; directly shrinks the campaign interval).
- Milestone 4.5: re-verify the MOT floor (1.2587e17 → 1e18) as the campaign's
  first compute milestone.

**Reality check revised**: bracket now ~31× wide (was 249×); estimates straddle
1.3e18 (empirical) to 5.6e18 (bracket midpoint).

## 2026-12-02 — Milestone 2: Engine v1 built; skip-safety rule discovered

**Engine v1 (C++20) implemented** — Marmet Improvements I + II:
- `engine/src/sqfgap.hpp`: checked arithmetic (no silent wrap), segmented
  prime sieve, NP2min computed from the closed form (independent of any
  hardcoded table), sorted-insertion enumeration, skip logic with the
  safety rule below, boundary verification by trial division at report time
- `engine/src/main.cpp`: CLI (selftest / runs / bench / np2min), JSON output
- `tests/cross_validate.py`: 8-range engine-vs-oracle diff incl. adversarial
  ranges (mid-run start at 241, boundary-touching, 1e10-scale)

**Selftest**: engine independently reproduces Qgap(1)=4 … Qgap(8)=1092747
with skip logic active. **Cross-validation**: exact agreement with the
oracle on all 8 ranges (28 525 runs compared on [2, 100000] alone).

**DISCOVERY — skip-safety rule (the milestone's key correctness finding).**
The paper's skip (§2.4.4) is unsafe when the enumeration position is
CONTIGUOUS with an open run. Trace that caught it: Lmin=2, run opens at 8,
next pop is 9 (contiguous). Skip condition nsqf[k] > nsqf[0]+Lmin fired
(nsqf[1]=12 > 9+2), jumping the position to 11 and truncating the open run —
the genuine Qgap(2)=8 vanished from the report. Oracle comparison exposed it.

Resolution: the continuation window [nsqf[0], nsqf[0]+Lmin-1] holds at most
NP2min[Lmin]-1 candidate squares (nsqf[k] is beyond it), so no >= Lmin run
can START in the skipped span — but an OPEN run (started earlier) can still
grow through it. Therefore: **a skip may only fire when the open run is
definitely closed (nsqf[0] > prev+1, meaning the positions between are
provably square-free) or no run is open.** Otherwise: pop normally and
re-evaluate after the next step. Runs are closed (and boundary-verified)
before any jump. This preserves exact-length reporting everywhere; the
paper's own worked example (N=40) is in the safe case, which is likely why
the published results were unaffected.

**One build-time catch**: the sieve's +64 margin (needed so boundary checks
can trial-divide end+1) includes primes with p^2 > end; these are now
filtered from the enumeration array instead of being treated as fatal.

**Benchmark**: running (3 scales × skip on/off at Lmin=14). Results to be
appended when complete; they replace the Phase 0 estimate table.

## 2026-12-02 — Monitoring integration (Hermes + Discord)

- Discord push channel: **#thevoid** (HiVE Productions gateway, launchd-managed).
  Test message delivered and confirmed by Gunnard.
- **Daily digest**: Hermes cron `6abbc4e3c2c0` ("squarefree-digest"), 9:00 AM ET
  — reports new commits (24h), recent RESEARCH_LOG entries, and remaining/done
  task counts from docs/03-implementation-plan.md.
- **Milestone alerts convention**: on every milestone completion (commit +
  push), run:
  `hermes send -t discord:#thevoid "✅ squarefree-gaps: <milestone> — <one-line result>"`
  All future sessions working in this repo should follow this convention.
- Division of labor standing rule: OpenCode does all numerical/engineering
  work (deterministic code is the only numerical authority); Hermes is the
  monitoring/notification layer only.

## 2026-12-02 — Milestone 0 complete: source review of double-square

**Review agent analysed all src/ files against the paper (file:line evidence).
Key verified findings:**

1. **Improvement coverage**: I–IV fully implemented; V (closeness test) and VII
   (three-square spacing) partial — gated behind an `m_improvement` level switch
   (sqfmarmet.cpp:57-84). VI (chained list) only at higher levels. The paper's
   full speed chain is NOT all active by default.
2. **Overflow: confirmed risk.** `UBNUM` = unsigned long long throughout
   (global.h:23), NO overflow checks anywhere; Qgap(18) ≈ 1.26e17 fits but
   p2·k products and nsqf additions (sqfmarmet.cpp:120,144,288-291,328,364,380,403)
   can exceed 2^64 silently. Our engine: checked arithmetic, non-negotiable.
3. **Duplicate handling correct**: all tied nsqf entries advanced
   (sqfmarmet.cpp:360-373).
4. **NP2min trap found**: fillNP2Min() (sqfmarmet.cpp:240) uses the shortcut
   `val += ((j % 4)*(j % 9)) ? 1 : 0` — a square-free test valid ONLY for
   j <= 24 (squares 25, 49,... unchecked; 16 falls out via 4). Extending
   m_NP2minLen beyond ~24 silently corrupts the table. Our engine computes
   NP2min from the closed form instead (oracle/np2min.py, validated L=1..24).
5. **checkresult.cpp** verifies gap boundaries and interior; **factor.cpp**
   proves square-freeness via factorization + hasPower (NTL). Good model for
   our verification pipeline.
6. **results/ provenance — verified directly against the raw file** (the review
   agent overclaimed "full table reproduction"): summary_calc.txt shows the
   author's own runs confirming **Qgap(14) = 1043460553364** plus the next three
   length-14 gaps (4086996180820, 5795458534275, 5907695879319 — matching
   Marmet's Appendix B list), timestamped 2019-01-26. The rest of the file is
   the author's EXTENSIONS of the algorithm to higher powers: cubefree (exp=3,
   cf. OEIS A271443), 4th/5th power gaps, and double-squareful (p²q²) gaps.
   The full published Qgap table was NOT re-verified by the repo.
7. **Hardcoded config** (main.cpp:686-693): exp=3, gaplen=7, startVal≈2.29e15,
   120-min batch — i.e., a cubefree experiment, not a Qgap search.

**Top-3 engine test priorities inherited from this review:**
- skip/closeness-logic correctness (Improvements V/VII are exactly where the
  reference is weakest — our engine must cross-validate these on oracle ranges)
- explicit overflow protection at 2^64 (products, nsqf additions)
- NP2min table correctness (closed form, not hand-coded shortcuts)

**Verdict**: trustworthy as a REFERENCE for algorithm structure; not as an
oracle or a production engine. Clean-room rebuild from the paper's spec stands.

## 2026-12-02 — Milestone 0/1: reference cloned, oracle built

**Oracle (Python) created and validated:**
- `oracle/sqf.py` — square-free classification by prime-square trial division
  (naive by design = algorithmic independence from the engine's sieve)
- `oracle/qgap.py` — exact Qgap scan + separate at-least scan (A045882 semantics)
- `oracle/np2min.py` — independent NP2min recomputation via the closed form
  `1 + #{squarefree < n}`; matches OEIS A107079 for L=1..24, including
  **NP2min[18] = NP2min[19] = 13** (needed for the Qgap(19) campaign)
- `tests/test_oracle.py` — 8 tests, all passing:
  - classification spot checks, n=1 semantics, invalid input, 1e12-scale boundary
  - **Qgap(1..8) reproduced by pure scanning**: 4, 8, 48, 242, 844, 22020,
    217070, 1092747 — first published values independently confirmed
  - exactly-vs-at-least distinction test

**Bug found and fixed in our own oracle during testing (lesson):**
the first version of the exact-gap scan did not verify the LEFT boundary
when the scan starts mid-run — it blessed 243 (inside the length-4 run
242–245) as an "exact 3-gap". Fixed by tracking whether the run opened at
a square-free boundary; mid-run starts are now ignored for exact semantics
but still valid for at-least semantics. This is precisely the class of
boundary bug the engine must be tested against — the test now encodes it.

**Reference repo cloned** to `reference/double-square` (commit 987c760);
`results/` contains prior search outputs (doublesqf_list.txt, summary_calc.txt,
pw4_len7_list.txt) — provenance review delegated to the source-review agent
(running in background).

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

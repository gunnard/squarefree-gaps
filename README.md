# squarefree-gaps

A modern, reproducible computational research platform for discovering the first
occurrence of increasingly long consecutive runs of non-square-free integers —
reviving and extending the Square-Free Gaps project begun in 1999.

**Qgap(L)** is the smallest integer N such that N through N+L−1 are all
non-square-free, while N−1 and N+L are both square-free.

## Background

The original project, developed by Louis Marmet with contributions from David
Bernier, Zach McGregor-Dorsey, Joe Wetherell, Erick Wong, Gunnard Engebreth, and
others, established the first 18 values of the sequence
([OEIS A051681](https://oeis.org/A051681)) through distributed sieving from
1999–2005:

> 4, 8, 48, 242, 844, 22020, 217070, 1092747, 8870024, 262315467, 221167422,
> 47255689915, 82462576220, 1043460553364, 79180770078548, 3215226335143218,
> 23742453640900972, 125781000834058568

The search verified that no gap longer than 18 exists below N = 125 870 000 000 000 000,
and E. Wong's CRT constructions proved a 19-gap exists at
31 310 794 237 768 728 712. The next open target is **Qgap(19)**.

**Post-2012 literature (see `docs/04-literature-review.md`):**
Mossinghoff, Oliveira e Silva & Trudgian (2019) extended the computational
record to x = 10¹⁸ — the longest known gap is still 18, giving a verified
floor of ≈1×10¹⁸ for Qgap(19) (to be re-verified by this project per its
rules). Kumchev et al. (JNT 2024) provide explicit max-gap bounds. No
published post-2012 algorithm replaces Marmet's enumeration; this project
contributes original improvement tracks (exact window-cover test, CRT
upper-bound shrinking), each justified, tested, and benchmarked.

- Primary reference: [Marmet, arXiv:1210.3829](https://arxiv.org/abs/1210.3829)
- Original implementation (reference only, GPL-3.0):
  [sikefield3/double-square](https://github.com/sikefield3/double-square)

## Methodology

This project follows a correctness-first discipline:

1. **Oracle** — a straightforward Python implementation with exact semantics is
   the correctness authority for small and medium ranges.
2. **Engine** — an optimized C++20 implementation of Marmet's sieve and its
   optimizations, cross-validated against the oracle before any optimization.
3. **Verification independence** — gap boundaries beyond naive trial-division
   range are proven by independent factorization (Pollard Rho / ECM).
4. **No unverified claims** — every result is labelled PROVEN, REPRODUCED, or
   EXPLORATORY, and AI tooling is never the authority for numerical results.
   All mathematical results come from deterministic executable code.

Every optimization must have a mathematical justification, a correctness test,
and a benchmark against the previous implementation.

## Layout

```
docs/           research analysis, reality check, algorithm spec, plans,
                literature review
oracle/         Python reference implementation (correctness oracle)
engine/         C++20 optimized engine
tests/          cross-validation and property tests
results/        machine-readable experiment outputs
RESEARCH_LOG.md chronological log of discoveries, failures, decisions
```

## Running the code

```bash
make build        # configure + compile the engine (engine/build/sqfgap)
make test         # engine selftest + oracle unittest + cross-validation
make verify       # reproduce Qgap(1..13) from OEIS A051681 (~3 min)
make bench        # engine v1 benchmark at the 1e12 scale
```

`make verify` writes `results/known_table_verification.json`. A full
reproduction of Qgap(14) takes ~20 min; 15 takes ~25 h:

```bash
python3 tests/verify_known_table.py --through 14 --yes
```

**Campaign (resumable):**

```bash
python3 scripts/campaign.py --start 125870000000000000 \
    --end 1000000000000000000 --min-length 19 --segment 1000000000000 --engine 5
python3 scripts/campaign.py --status
```

`--engine 5` selects the SoA layout (~5.5% faster than the v1 reference,
which remains the default). Keep `--segment` large (1e12 default): each
engine invocation rebuilds the prime sieve and the ~sqrt(N)-entry sorted
queue, which costs ~9 s at 1.25e17 and grows with sqrt(N). A 1e10 segment is
all setup; 1e11–1e12 amortizes it.

**Multi-core:** split the range across workers. Each worker keeps its own
resumable state and JSONL; the merge de-duplicates boundary runs.

```bash
python3 scripts/campaign_parallel.py --start 125881000000000001 \
    --end 125981000000000000 --workers 8 --min-length 19 \
    --segment 1000000000000 --engine 5 --state-dir results/par_campaign
python3 scripts/campaign_parallel.py --status --state-dir results/par_campaign
```

Use `--workers` ≤ available cores (leave one for the OS). The global range
is fixed per `--state-dir`; use a new directory for a different range.

**One-command autorun (recommended):** resumes the current chunk after a
reboot/crash, waits if a chunk is already running, and rolls to the next
1e14 chunk automatically when one completes cleanly.

```bash
python3 scripts/campaign_autorun.py          # resume + keep rolling
python3 scripts/campaign_autorun.py --status # show progress
python3 scripts/campaign_autorun.py --once   # run only one chunk
```

Stop safely with `Ctrl-C` (if autorun is waiting) or `pkill -f 'engine/build/sqfgap runs'`; re-run the same command to resume.

Progress checkpoints to `results/campaign_state.json`; qualifying gaps append
to `results/campaign_gaps.jsonl`. Kill and re-run the same command to resume.
Re-running with a **larger `--end`** extends the campaign; the other
structural parameters must match. Segments overlap by
`max(min_length+1, 2e6)` and gaps are de-duplicated, so boundary-straddling
runs are not missed.

## License

MIT — this is a clean-room implementation from the published algorithm
specification; the GPL-3.0 `double-square` repository is used as an
assessment reference only.

## Attribution

The mathematical foundation is entirely Louis Marmet's, with key algorithmic
contributions by Joseph Wetherell (Improvements III–VI) and search
contributions from the original team named in the paper's acknowledgements.

// sqfgap engine v1 — Marmet's algorithm, Improvements I + II.
//
// Design: docs/01-research-analysis.md. Correctness rules:
//   * every arithmetic op that can exceed u64 goes through checked helpers
//     or __int128 — no silent wrap anywhere;
//   * runs are CLOSED before a skip is applied (the open run always ends
//     exactly at the last popped number, because positions strictly between
//     consecutive pops are provably square-free);
//   * gap boundaries are verified by trial division at report time, so a
//     report is only emitted when both neighbours are proven square-free.
//
// Improvements implemented here:
//   I   compact p2/nsqf arrays with sorted insertion (avg ~1.30 shifts/pop)
//   II  skip: with k = NP2min[Lmin]-1, if nsqf[k] > nsqf[0] + Lmin then no
//       gap of length >= Lmin starts anywhere in [nsqf[0], nsqf[k]-Lmin+1];
//       jump the enumeration position to newN = nsqf[k] - Lmin + 1 and
//       advance every entry below newN to its first multiple >= newN.
#pragma once

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <algorithm>

namespace sqfgap {

using u64 = uint64_t;
using u32 = uint32_t;
using i128 = __int128;

// ---------------------------------------------------------------- checked ops

[[noreturn]] inline void die(const char* msg, u64 a = 0, u64 b = 0) {
    std::fprintf(stderr, "FATAL: %s (%llu, %llu)\n", msg,
                 (unsigned long long)a, (unsigned long long)b);
    std::exit(3);
}

inline u64 checked_add(u64 a, u64 b) {
    u64 r;
    if (__builtin_add_overflow(a, b, &r)) die("u64 add overflow", a, b);
    return r;
}

inline u64 checked_mul(u64 a, u64 b) {
    u64 r;
    if (__builtin_mul_overflow(a, b, &r)) die("u64 mul overflow", a, b);
    return r;
}

// first multiple of m that is >= n (m >= 1); exact via i128
inline u64 first_multiple_ge(u64 n, u64 m) {
    i128 q = (static_cast<i128>(n) + m - 1) / m;
    i128 r = q * m;
    if (r > static_cast<i128>(UINT64_MAX)) die("first_multiple_ge overflow", n, m);
    return static_cast<u64>(r);
}

inline u64 isqrt_u64(u64 n) {
    if (n == 0) return 0;
    u64 r = static_cast<u64>(std::sqrt(static_cast<double>(n)));
    while (r > 0 && r > n / r) --r;                    // fix downward
    while ((r + 1) <= n / (r + 1)) ++r;                // fix upward
    return r;
}

// ---------------------------------------------------------------- prime sieve

// Segmented sieve of Eratosthenes producing all primes in [0, limit].
// limit up to ~1.6e9 supported comfortably (sqrt of campaign-scale ends).
inline std::vector<u32> sieve_primes(u32 limit) {
    std::vector<u32> primes;
    if (limit < 2) return primes;
    const u32 SEG = 1u << 22;  // 4M bits per segment
    std::vector<u32> base_primes;
    std::vector<char> is_prime(limit + 1, 1);
    // For simplicity and oracle-scale speed, a flat sieve up to ~5e7;
    // segmented above that to bound memory.
    if (limit <= 50'000'000) {
        for (u32 d = 2; d * d <= limit; ++d)
            if (is_prime[d])
                for (u32 m = d * d; m <= limit; m += d) is_prime[m] = 0;
        for (u32 i = 2; i <= limit; ++i)
            if (is_prime[i]) primes.push_back(i);
        return primes;
    }
    // segmented: first sieve up to sqrt(limit) for base primes
    u32 small_lim = isqrt_u64(limit);
    auto small = sieve_primes(small_lim);
    primes = small;
    std::vector<char> seg(SEG + 1);
    for (u32 low = small_lim + 1; low <= limit; low += SEG) {
        u32 high = (low + SEG - 1 > limit) ? limit : low + SEG - 1;
        std::fill(seg.begin(), seg.end(), 1);
        for (u32 p : small) {
            u64 start = (static_cast<u64>(low) + p - 1) / p * p;
            if (start < static_cast<u64>(p) * p) start = static_cast<u64>(p) * p;
            for (u64 m = start; m <= high; m += p)
                seg[m - low] = 0;
        }
        for (u32 i = low; i <= high; ++i)
            if (seg[i - low]) primes.push_back(i);
    }
    return primes;
}

// ---------------------------------------------------------------- NP2min

// NP2min[L] = 1 + #{square-free numbers in [1, L-1]}  (OEIS A107079 closed form).
// Computed here from scratch with trial division — independent of any table.
inline std::vector<u32> np2min_table(u32 maxL) {
    std::vector<u32> t(maxL + 1, 0);
    if (maxL >= 1) t[1] = 1;
    for (u32 n = 2; n <= maxL; ++n) {
        // count square-free in [1, n-1] incrementally
        u32 cnt = 0;
        for (u32 k = 1; k < n; ++k) {
            bool sf = true;
            for (u32 d = 2; d * d <= k; ++d)
                if (k % (d * d) == 0) { sf = false; break; }
            if (sf) ++cnt;
        }
        t[n] = 1 + cnt;
    }
    return t;
}

// ---------------------------------------------------------------- the engine

struct Gap {
    u64 start;
    u64 length;   // exact length of the non-square-free run
};

struct Stats {
    u64 scanned = 0;        // integers covered by the enumeration position
    u64 nonsf_pops = 0;     // non-square-free numbers enumerated
    u64 skips = 0;          // Improvement-II jumps taken
    u64 shifts = 0;         // insertion shifts (for the ~1.30 check)
    u64 gaps_reported = 0;
};

class MarmetV1 {
   public:
    // [start, end] inclusive search interval; report runs with length >= min_len.
    // skip: enable Improvement II.
    MarmetV1(u64 start, u64 end, u32 min_len, bool skip)
        : start_(start), end_(end), min_len_(min_len), skip_(skip) {
        if (start < 2) die("start must be >= 2", start, 0);
        if (end < start) die("end < start", start, end);
        u64 sqrt_end = isqrt_u64(end) + 64;  // margin so boundary checks can
                                             // trial-divide end+1 safely
        primes_ = sieve_primes(static_cast<u32>(sqrt_end));
        np2_ = np2min_table(min_len + 1);
        if (min_len_ >= np2_.size()) die("min_len beyond NP2min table", min_len_, 0);
        init_entries();
    }

    // Enumerate; returns all qualifying gaps found (exact lengths).
    std::vector<Gap> run() {
        std::vector<Gap> out;
        u64 prev = start_ - 1;      // last position accounted for
        bool in_run = false;
        u64 run_start = 0;

        while (true) {
            if (count_ == 0) die("entry array empty");
            u64 m = ary_[0].nsqf;
            if (m > end_) break;

            // -- run tracking (exact; open run always closes at prev if the
            //    next pop is not prev+1; see invariant in header comment)
            if (in_run && m != prev + 1) {
                close_run(out, run_start, prev);
                in_run = false;
            }
            if (!in_run) {
                run_start = m;
                in_run = true;
            }
            prev = m;
            stats_.nonsf_pops++;

            // -- Improvement I: advance ALL entries tied at m, sorted insertion
            advance_tied(m);

            // -- Improvement II: skip decision (paper §2.4.4)
            //
            // SAFETY RULE (found by oracle cross-validation): a skip may only
            // fire when the open run is DEFINITELY closed, i.e. when
            // ary_[0].nsqf > prev + 1 (positions between are provably
            // square-free) or no run is open. If the next pop is contiguous
            // with the open run (nsqf[0] == prev+1), skipping would truncate
            // a run that might still reach length >= min_len — e.g. the run
            // 8,9 with Lmin=2: candidates in the continuation window are
            // fewer than NP2min, but the FULL run (started before the
            // window) can still qualify. So: pop normally, re-evaluate
            // after the next step.
            if (skip_ && (!in_run || ary_[0].nsqf > prev + 1)) {
                size_t k = np2_[min_len_] - 1;  // 0-indexed: entries 0..k
                if (k < count_ && k >= 1) {
                    u64 window_end = checked_add(ary_[0].nsqf, min_len_);
                    if (ary_[k].nsqf > window_end) {
                        // Open run (if any) closed at prev — report it first.
                        if (in_run) {
                            close_run(out, run_start, prev);
                            in_run = false;
                        }
                        u64 new_n = ary_[k].nsqf - min_len_ + 1;
                        if (new_n <= prev) die("skip went backwards", new_n, prev);
                        // advance every entry below new_n — because the array
                        // is sorted, these are exactly the PREFIX [0, j).
                        // (v1 bug history: scanning the whole array and
                        // full-sorting per skip made skips 100-3000x SLOWER
                        // than no-skip; benchmark of 2026-12-02 caught it.)
                        while (count_ > 0 && ary_[0].nsqf < new_n) {
                            Entry e = ary_[0];
                            u64 v = first_multiple_ge(new_n, e.p2);
                            size_t i = 0;
                            while (i + 1 < count_ && ary_[i + 1].nsqf < v) {
                                ary_[i] = ary_[i + 1];
                                ++i;
                                stats_.shifts++;
                            }
                            ary_[i] = {v, e.p2};
                        }
                        prev = new_n - 1;
                        stats_.scanned += new_n - (m + 1);
                        stats_.skips++;
                    }
                }
            }
        }
        if (in_run) close_run(out, run_start, prev);
        stats_.scanned += end_ - prev;
        return out;
    }

    const Stats& stats() const { return stats_; }
    size_t entry_count() const { return count_; }

    // Single-number square-free test by trial division over the prime list
    // (algorithm class: division, not sieve — used for boundary proofs).
    bool is_square_free(u64 n) const {
        if (n < 1) die("square-freeness undefined", n, 0);
        if (n == 1) return true;
        u64 r = isqrt_u64(n);
        for (u32 p : primes_) {
            u64 pp = static_cast<u64>(p) * p;
            if (pp > n) break;
            if (n % pp == 0) return false;
        }
        return true;
    }

   private:
    struct Entry {
        u64 nsqf;
        u64 p2;
    };

    void init_entries() {
        // Only primes with p2 <= end take part in the enumeration; the prime
        // list itself keeps the +64 margin so boundary checks can still
        // trial-divide end+1.
        ary_.resize(primes_.size());
        count_ = 0;
        for (size_t i = 0; i < primes_.size(); ++i) {
            u64 p = primes_[i];
            u64 p2 = checked_mul(p, p);
            if (p2 > end_) break;  // primes ascend: the rest exceed end too
            ary_[count_++] = {first_multiple_ge(start_, p2), p2};
        }
        std::sort(ary_.begin(), ary_.begin() + count_,
                  [](const Entry& a, const Entry& b) { return a.nsqf < b.nsqf; });
    }

    // Advance every entry whose nsqf equals m (duplicate multiples: all tied
    // entries must move), re-inserting each by sorted shift (Improvement I).
    void advance_tied(u64 m) {
        do {
            Entry e = ary_[0];
            u64 v = checked_add(e.nsqf, e.p2);
            size_t i = 0;
            while (i + 1 < count_ && ary_[i + 1].nsqf < v) {
                ary_[i] = ary_[i + 1];
                ++i;
                stats_.shifts++;
            }
            ary_[i] = {v, e.p2};
        } while (ary_[0].nsqf == m);
    }

    // A run [a, b] (b - a + 1 >= min_len) is reported only when BOTH
    // neighbours are proven square-free (exact Qgap semantics).
    void close_run(std::vector<Gap>& out, u64 a, u64 b) {
        u64 len = b - a + 1;
        if (len < min_len_) return;
        bool left_ok = (a >= 2) && is_square_free(a - 1);
        bool right_ok = is_square_free(b + 1);
        if (left_ok && right_ok) {
            out.push_back({a, len});
            stats_.gaps_reported++;
        }
    }

    u64 start_, end_;
    u32 min_len_;
    bool skip_;
    std::vector<u32> primes_;
    std::vector<u32> np2_;
    std::vector<Entry> ary_;
    size_t count_ = 0;
    Stats stats_;
};

}  // namespace sqfgap

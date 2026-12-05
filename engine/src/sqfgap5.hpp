// sqfgap engine v5 — Marmet Improvements I + II, Structure-of-Arrays.
//
// Same algorithm as v1, different memory layout. v1 shifts 16-byte
// {nsqf, p2} entries on every insertion. Here the sorted sequence is split
// into nsfq_ (u64) and pidx_ (u32 prime-square index), with the actual p2
// values in a small table. A shift therefore moves 8+4 = 12 bytes instead of
// 16, and the p2 value is fetched once per pop from a cache-resident table.
//
// Correctness rules inherited from v1: checked arithmetic; runs closed before
// skips; boundary trial division at report time; duplicate multiples advanced.
#pragma once

#include "sqfgap.hpp"   // sieve_primes, np2min_table, Gap, Stats, checked ops

namespace sqfgap {

class MarmetV5 {
   public:
    MarmetV5(u64 start, u64 end, u32 min_len, bool skip)
        : start_(start), end_(end), min_len_(min_len), skip_(skip) {
        if (start < 2) die("start must be >= 2", start, 0);
        if (end < start) die("end < start", start, end);
        u64 sqrt_end = isqrt_u64(end) + 64;
        primes_ = sieve_primes(static_cast<u32>(sqrt_end));
        np2_ = np2min_table(min_len + 1);
        if (min_len_ >= np2_.size()) die("min_len beyond NP2min table", min_len_, 0);
        init_entries();
    }

    std::vector<Gap> run() {
        std::vector<Gap> out;
        u64 prev = start_ - 1;
        bool in_run = false;
        u64 run_start = 0;

        while (true) {
            if (count_ == 0) die("entry array empty");
            u64 m = nsqf_[0];
            if (m > end_) break;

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

            advance_tied(m);

            if (skip_ && (!in_run || nsqf_[0] > prev + 1)) {
                size_t k = np2_[min_len_] - 1;
                if (k < count_ && k >= 1) {
                    u64 window_end = checked_add(nsqf_[0], min_len_);
                    if (nsqf_[k] > window_end) {
                        if (in_run) {
                            close_run(out, run_start, prev);
                            in_run = false;
                        }
                        u64 new_n = nsqf_[k] - min_len_ + 1;
                        if (new_n <= prev) die("skip went backwards", new_n, prev);
                        while (count_ > 0 && nsqf_[0] < new_n) {
                            u32 pidx0 = pidx_[0];
                            u64 v = first_multiple_ge(new_n, p2_table_[pidx0]);
                            size_t i = 0;
                            while (i + 1 < count_ && nsqf_[i + 1] < v) {
                                nsqf_[i] = nsqf_[i + 1];
                                pidx_[i] = pidx_[i + 1];
                                ++i;
                            }
                            nsqf_[i] = v;
                            pidx_[i] = pidx0;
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

    bool is_square_free(u64 n) const {
        if (n < 1) die("square-freeness undefined", n, 0);
        if (n == 1) return true;
        for (u32 p : primes_) {
            u64 pp = static_cast<u64>(p) * p;
            if (pp > n) break;
            if (n % pp == 0) return false;
        }
        return true;
    }

   private:
    struct Init {
        u64 nsqf;
        u32 pidx;
    };

    void init_entries() {
        std::vector<Init> init;
        for (u32 p : primes_) {
            u64 p2 = checked_mul(p, p);
            if (p2 > end_) break;
            p2_table_.push_back(p2);
            init.push_back({first_multiple_ge(start_, p2),
                            static_cast<u32>(p2_table_.size() - 1)});
        }
        count_ = init.size();
        if (count_ == 0) die("no prime squares in range", start_, end_);
        std::sort(init.begin(), init.end(),
                  [](const Init& a, const Init& b) { return a.nsqf < b.nsqf; });
        nsqf_.resize(count_);
        pidx_.resize(count_);
        for (size_t i = 0; i < count_; ++i) {
            nsqf_[i] = init[i].nsqf;
            pidx_[i] = init[i].pidx;
        }
    }

    void advance_tied(u64 m) {
        do {
            u32 pidx0 = pidx_[0];
            u64 v = checked_add(nsqf_[0], p2_table_[pidx0]);
            size_t i = 0;
            while (i + 1 < count_ && nsqf_[i + 1] < v) {
                nsqf_[i] = nsqf_[i + 1];
                pidx_[i] = pidx_[i + 1];
                ++i;
                stats_.shifts++;
            }
            nsqf_[i] = v;
            pidx_[i] = pidx0;
        } while (nsqf_[0] == m);
    }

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
    std::vector<u64> p2_table_;  // pidx -> p^2
    std::vector<u64> nsqf_;      // sorted queue values
    std::vector<u32> pidx_;      // parallel prime-square indices
    size_t count_ = 0;
    Stats stats_;
};

}  // namespace sqfgap

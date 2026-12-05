// sqfgap engine v4 — Marmet Improvements I + II + VI, with a BULK-PREFIX
// skip. Experimental: same chained-list core as v3, but the Improvement-II
// jump advances the whole prefix below newN in one batch instead of popping
// and re-inserting entries one at a time.
//
// Why: v3's skip loop calls pop_advance() for every entry below newN, and
// each call pays a linked-list insertion search. v1 advances the sorted
// prefix in bulk, so v3 measured 2.2-2.4x slower with skip even though the
// chained list is ~5% faster without it. v4 collects the prefix, advances
// each entry's nsf to first_multiple_ge(newN, p2), sorts that (small) batch
// and merges it back into the untouched suffix. Cost is O(j log j) in the
// prefix size j (typically ~13 at Lmin=14), not O(j * list-walk).
//
// Correctness inherited from v1/v3: checked arithmetic; runs closed before
// skips; boundary trial division at report time; duplicate multiples all
// advanced.
#pragma once

#include "sqfgap.hpp"   // sieve_primes, np2min_table, Gap, Stats, checked ops

namespace sqfgap {

class MarmetV4 {
   public:
    MarmetV4(u64 start, u64 end, u32 min_len, bool skip)
        : start_(start), end_(end), min_len_(min_len), skip_(skip) {
        if (start < 2) die("start must be >= 2", start, 0);
        if (end < start) die("end < start", start, end);
        u64 sqrt_end = isqrt_u64(end) + 64;
        primes_ = sieve_primes(static_cast<u32>(sqrt_end));
        count_ = 0;
        for (u32 p : primes_) {
            u64 p2 = checked_mul(p, p);
            if (p2 > end_) break;
            p2_.push_back(p2);
        }
        count_ = p2_.size();
        if (count_ == 0) die("no prime squares in range", start, end);
        np2_ = np2min_table(min_len + 1);
        if (min_len_ >= np2_.size()) die("min_len beyond NP2min table", min_len_, 0);

        // sentinel node: nsf = +inf
        nsf_.assign(count_ + 1, 0);
        nxt_.assign(count_ + 1, count_);
        p2_.push_back(0);
        nsf_[count_] = UINT64_MAX;
        nxt_[count_] = count_;

        for (size_t i = 0; i < count_; ++i)
            nsf_[i] = first_multiple_ge(start_, p2_[i]);

        // build the initial list: indices sorted by nsf
        std::vector<u32> order(count_);
        for (u32 i = 0; i < count_; ++i) order[i] = i;
        std::sort(order.begin(), order.end(), [&](u32 a, u32 b) {
            return nsf_[a] < nsf_[b];
        });
        head_ = order[0];
        for (size_t t = 0; t + 1 < count_; ++t) nxt_[order[t]] = order[t + 1];
        nxt_[order[count_ - 1]] = count_;
    }

    std::vector<Gap> run() {
        std::vector<Gap> out;
        u64 prev = start_ - 1;
        bool in_run = false;
        u64 run_start = 0;

        while (true) {
            u64 m = nsf_[head_];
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

            // advance ALL entries tied at m (pop + reinsert each)
            while (nsf_[head_] == m) pop_advance();

            // Improvement II skip — same safety rule as v1/v3
            if (skip_ && (!in_run || nsf_[head_] > prev + 1)) {
                u32 k = np2_[min_len_] - 1;
                if (k < count_ && k >= 1) {
                    u32 node = head_;
                    for (u32 t = 0; t < k; ++t) node = nxt_[node];
                    u64 window_end = checked_add(nsf_[head_], min_len_);
                    if (nsf_[node] > window_end) {
                        if (in_run) {
                            close_run(out, run_start, prev);
                            in_run = false;
                        }
                        u64 new_n = nsf_[node] - min_len_ + 1;
                        if (new_n <= prev) die("skip went backwards", new_n, prev);
                        bulk_advance_prefix(new_n);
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
    // Pop the head entry, advance its nsf, unlink, and reinsert using the
    // proven jump: search starts at index i-1. (Same as v3, including the
    // front-splice fix for i == 0.)
    void pop_advance() {
        u32 i = head_;
        u64 v = checked_add(nsf_[i], p2_[i]);
        head_ = nxt_[i];          // unlink
        nsf_[i] = v;
        stats_.nonsf_pops++;

        if (i == 0) {
            if (nsf_[head_] > v) {
                nxt_[i] = head_;
                head_ = i;
                return;
            }
            u32 j = head_;
            while (nsf_[nxt_[j]] < v) j = nxt_[j];
            nxt_[i] = nxt_[j];
            nxt_[j] = i;
            return;
        }
        u32 j = i - 1;  // proven: nsf_[i-1] < v, so insertion is after i-1
        while (nsf_[nxt_[j]] < v) j = nxt_[j];
        nxt_[i] = nxt_[j];
        nxt_[j] = i;
    }

    // Remove every entry with nsf < new_n (a prefix of the sorted list),
    // advance each to its first multiple >= new_n, then merge the advanced
    // batch back into the untouched suffix list. The batch is small
    // (typically NP2min[Lmin]-1 entries) and sorted before merging.
    void bulk_advance_prefix(u64 new_n) {
        std::vector<u32> moved;
        u32 cur = head_;
        while (cur != count_ && nsf_[cur] < new_n) {
            moved.push_back(cur);
            cur = nxt_[cur];
        }
        if (moved.empty()) return;

        for (u32 i : moved) nsf_[i] = first_multiple_ge(new_n, p2_[i]);

        std::sort(moved.begin(), moved.end(), [&](u32 a, u32 b) {
            return nsf_[a] < nsf_[b];
        });

        // cur is the suffix head (possibly the sentinel). Merge moved (sorted)
        // with the suffix and stop as soon as every moved node is placed; the
        // rest of the suffix is spliced back in one link.
        u32 s = cur;
        size_t mi = 0;
        u32 new_head = count_;
        u32 prev_node = count_;

        while (mi < moved.size()) {
            u32 pick;
            if (s == count_ || nsf_[moved[mi]] < nsf_[s]) {
                pick = moved[mi++];
            } else {
                pick = s;
                s = nxt_[s];
            }
            if (new_head == count_) new_head = pick;
            if (prev_node != count_) nxt_[prev_node] = pick;
            prev_node = pick;
        }

        if (prev_node == count_) {
            head_ = s;
        } else {
            nxt_[prev_node] = s;
            head_ = new_head;
        }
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
    std::vector<u64> p2_;   // increasing; sentinel 0 at count_
    std::vector<u64> nsf_;  // sentinel UINT64_MAX at count_
    std::vector<u32> nxt_;  // sentinel self-loop at count_
    std::vector<u32> np2_;
    u32 head_ = 0;
    size_t count_ = 0;
    Stats stats_;
};

}  // namespace sqfgap

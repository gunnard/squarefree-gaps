// sqfgap — CLI for engine v1 (Improvements I + II).
//
// Modes:
//   selftest                        known-table checks, NP2min check
//   runs   --start S --end E [--min-length L] [--no-skip] [--json]
//                                   report exact-length runs found
//   bench  --start S --end E --min-length L [--no-skip]
//                                   throughput benchmark
//   np2min --max L                  print NP2min table (cross-check vs OEIS)

#include "sqfgap.hpp"
#include "sqfgap3.hpp"
#include "sqfgap4.hpp"
#include "sqfgap5.hpp"

#include <chrono>
#include <cstring>
#include <string>

using namespace sqfgap;

static u64 parse_u64(const char* s) {
    char* endp = nullptr;
    unsigned long long v = std::strtoull(s, &endp, 10);
    if (endp == s || *endp != '\0') die("bad integer argument", 0, 0);
    return static_cast<u64>(v);
}

static void print_selftest() {
    // NP2min vs the OEIS A107079 table (fetched 2026-12-02).
    auto t = np2min_table(24);
    const u32 oeis[25] = {0, 1, 2, 3, 4, 4, 5, 6, 7, 7, 7, 8, 9, 9, 10,
                          11, 12, 12, 13, 13, 14, 14, 15, 16, 17};
    for (u32 l = 1; l <= 24; ++l) {
        if (t[l] != oeis[l]) {
            std::printf("NP2min[%u] = %u, OEIS says %u — MISMATCH\n", l, t[l], oeis[l]);
            std::exit(1);
        }
    }
    std::printf("NP2min table matches OEIS A107079 (L=1..24) ✓\n");

    // Known-table reproduction: Qgap(L) for L=1..8 inside [2, 1.2e6].
    struct { u32 L; u64 q; } known[] = {
        {1, 4}, {2, 8}, {3, 48}, {4, 242},
        {5, 844}, {6, 22020}, {7, 217070}, {8, 1092747},
    };
    for (int engine : {1, 3, 4, 5}) {
        for (auto& k : known) {
            // Search a little past Qgap(L) so the gap's run closes within the
            // interval (the run extends to q+L-1; its right neighbour q+L must
            // also be inside the range for exact-boundary confirmation).
            u64 end = k.q + k.L + 10;
            std::vector<Gap> first;
            if (engine == 3) {
                MarmetV3 eng2(2, end, k.L, true);
                first = eng2.run();
            } else if (engine == 4) {
                MarmetV4 eng2(2, end, k.L, true);
                first = eng2.run();
            } else if (engine == 5) {
                MarmetV5 eng2(2, end, k.L, true);
                first = eng2.run();
            } else {
                MarmetV1 eng2(2, end, k.L, true);
                first = eng2.run();
            }
            bool first_is_q = !first.empty() && first[0].start == k.q &&
                              first[0].length == k.L;
            if (!first_is_q) {
                std::printf("Qgap(%u): expected %llu — engine %d disagrees ✗\n",
                            k.L, (unsigned long long)k.q, engine);
                std::exit(1);
            }
        }
        std::printf("engine %d: Qgap(1..8) reproduced ✓\n", engine);
    }
    std::printf("selftest OK\n");
}

int main(int argc, char** argv) {
    if (argc < 2) {
        std::fprintf(stderr,
                     "usage: sqfgap selftest | runs --start S --end E [--min-length L] "
                     "[--no-skip] [--json] | bench ... | np2min --max L\n");
        return 2;
    }
    std::string mode = argv[1];

    if (mode == "selftest") {
        print_selftest();
        return 0;
    }

    if (mode == "np2min") {
        u32 maxL = 24;
        for (int i = 2; i < argc - 1; ++i)
            if (std::strcmp(argv[i], "--max") == 0) maxL = static_cast<u32>(parse_u64(argv[i + 1]));
        auto t = np2min_table(maxL);
        for (u32 l = 1; l <= maxL; ++l) std::printf("%u %u\n", l, t[l]);
        return 0;
    }

    u64 start = 0, end = 0;
    u32 min_len = 1;
    bool skip = true, json = false;
    int engine = 1;

    for (int i = 2; i < argc; ++i) {
        if (std::strcmp(argv[i], "--start") == 0) start = parse_u64(argv[++i]);
        else if (std::strcmp(argv[i], "--end") == 0) end = parse_u64(argv[++i]);
        else if (std::strcmp(argv[i], "--min-length") == 0) min_len = static_cast<u32>(parse_u64(argv[++i]));
        else if (std::strcmp(argv[i], "--no-skip") == 0) skip = false;
        else if (std::strcmp(argv[i], "--json") == 0) json = true;
        else if (std::strcmp(argv[i], "--engine") == 0) engine = static_cast<int>(parse_u64(argv[++i]));
    }

    if (mode == "runs" || mode == "bench") {
        auto t0 = std::chrono::steady_clock::now();
        std::vector<Gap> gaps;
        Stats st;
        size_t entries = 0;
        if (engine == 3) {
            MarmetV3 eng(start, end, min_len, skip);
            gaps = eng.run();
            st = eng.stats();
            entries = eng.entry_count();
        } else if (engine == 4) {
            MarmetV4 eng(start, end, min_len, skip);
            gaps = eng.run();
            st = eng.stats();
            entries = eng.entry_count();
        } else if (engine == 5) {
            MarmetV5 eng(start, end, min_len, skip);
            gaps = eng.run();
            st = eng.stats();
            entries = eng.entry_count();
        } else {
            MarmetV1 eng(start, end, min_len, skip);
            gaps = eng.run();
            st = eng.stats();
            entries = eng.entry_count();
        }
        auto t1 = std::chrono::steady_clock::now();
        double secs = std::chrono::duration<double>(t1 - t0).count();

        if (json) {
            std::printf("{\"range\":[%llu,%llu],\"min_length\":%u,\"gaps\":[",
                        (unsigned long long)start, (unsigned long long)end, min_len);
            for (size_t i = 0; i < gaps.size(); ++i) {
                std::printf("%s{\"start\":%llu,\"length\":%llu}",
                            i ? "," : "",
                            (unsigned long long)gaps[i].start,
                            (unsigned long long)gaps[i].length);
            }
            std::printf("],\"nonsf\":%llu,\"skips\":%llu,\"shifts\":%llu,\"secs\":%.3f}\n",
                        (unsigned long long)st.nonsf_pops, (unsigned long long)st.skips,
                        (unsigned long long)st.shifts, secs);
        } else {
            for (auto& g : gaps)
                std::printf("%llu %llu\n",
                            (unsigned long long)g.start, (unsigned long long)g.length);
            if (mode == "bench") {
                double rate = (end - start + 1) / (secs > 0 ? secs : 1e-9);
                std::fprintf(stderr,
                             "bench: [%llu, %llu] Lmin=%u skip=%d engine=%d · %.3fs · %.3g n/s · "
                             "nonsf=%llu skips=%llu shifts=%llu · entries=%zu\n",
                             (unsigned long long)start, (unsigned long long)end,
                             min_len, (int)skip, engine, secs, rate,
                             (unsigned long long)st.nonsf_pops,
                             (unsigned long long)st.skips,
                             (unsigned long long)st.shifts,
                             entries);
            }
        }
        return 0;
    }

    std::fprintf(stderr, "unknown mode: %s\n", mode.c_str());
    return 2;
}

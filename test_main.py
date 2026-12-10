#!/usr/bin/env python3
"""Local tests for knapsack main.py: hand cases + random brute-force."""
import itertools
import random
import subprocess
import sys
import time

from main import _solve_sparse, solve_one


def brute(items, cap):
    best = 0
    for r in range(len(items) + 1):
        for combo in itertools.combinations(items, r):
            w = sum(x[0] for x in combo)
            v = sum(x[1] for x in combo)
            if w <= cap and v > best:
                best = v
    return best


def run_stdin(text):
    p = subprocess.run(
        [sys.executable, "main.py"], input=text.encode(),
        capture_output=True, timeout=120,
    )
    assert p.returncode == 0, p.stderr.decode()
    return p.stdout.decode().strip().splitlines()


def check(name, inp, expected):
    t0 = time.perf_counter()
    got = run_stdin(inp)
    dt = time.perf_counter() - t0
    assert got == [str(x) for x in expected], f"{name}: got {got}, want {expected}"
    print(f"PASS {name}: {expected} ({dt:.3f}s)")
    return dt


def main():
    # 1. basic
    check("basic", "1\n3 50\n10 60\n20 100\n30 120\n", [220])
    # 2. boundary N=0
    check("n=0", "1\n0 100\n", [0])
    check("n=0-w=0", "2\n0 0\n0 100\n", [0, 0])
    # 3. large W: everything fits
    check("large-W-fits", "1\n3 1000000\n10 5\n20 7\n30 9\n", [21])
    # 4. equal weight: K=2 of values 10,50,30,40 -> 50+40
    check("equal-weight", "1\n4 20\n10 10\n10 50\n10 30\n10 40\n", [90])
    # 5. equal value: lightest first, W=25, weights 5,9,10,20 -> 5+9+10=24, 3 items
    check("equal-value", "1\n4 25\n5 7\n9 7\n10 7\n20 7\n", [21])
    # 6. zero-weight positive + overweight + non-positive filtered
    check("zero-weight", "1\n5 10\n0 15\n5 10\n20 999\n3 0\n4 -5\n", [25])
    # 7. W=0, only zero-weight counts
    check("w=0", "1\n3 0\n0 8\n5 10\n0 3\n", [11])
    # 8. multi-case batch
    check("batch", "3\n2 10\n5 10\n4 40\n1 5\n5 99\n0 5\n", [50, 99, 0])
    # 9. MITM path: N=30, huge W (no dense DP is cheap), values large
    #    so the bitset path does not apply either; cross-checked
    #    against the independent sparse-Pareto solver.
    rng = random.Random(42)
    items = [(rng.randint(1, 10**8), rng.randint(500, 1000)) for _ in range(30)]
    t0 = time.perf_counter()
    ans = solve_one(30, 10**9, items)
    dt = time.perf_counter() - t0
    assert ans == _solve_sparse(items, 10**9), f"mitm: {ans}"
    print(f"PASS mitm-N30-hugeW: {ans} ({dt:.3f}s)")
    # 9b. small-W N=30 goes through the (much faster) weight DP now.
    items = [(rng.randint(1, 50), rng.randint(1, 100)) for _ in range(30)]
    t0 = time.perf_counter()
    ans = solve_one(30, 200, items)
    dt = time.perf_counter() - t0
    dp = [0] * 201
    for wt, val in items:
        for w in range(200, wt - 1, -1):
            dp[w] = max(dp[w], dp[w - wt] + val)
    assert ans == dp[200], f"smallW: {ans} vs {dp[200]}"
    print(f"PASS smallW-N30: {ans} ({dt:.3f}s)")
    # 10. bitset path: N=80, small values (sumV ~ 80*30=2400), large W
    items = [(rng.randint(1, 200), rng.randint(1, 30)) for _ in range(80)]
    t0 = time.perf_counter()
    ans = solve_one(80, 5000, items)
    dt = time.perf_counter() - t0
    dp = [0] * 5001
    for wt, val in items:
        for w in range(5000, wt - 1, -1):
            if dp[w - wt] + val > dp[w]:
                dp[w] = dp[w - wt] + val
    assert ans == dp[5000], f"bitset: {ans} vs {dp[5000]}"
    print(f"PASS bitset-N80-largeW: {ans} ({dt:.3f}s)")
    # 11. weight-DP path: N=60, W=2000, values large (sumV > 6000)
    items = [(rng.randint(1, 100), rng.randint(200, 500)) for _ in range(60)]
    t0 = time.perf_counter()
    ans = solve_one(60, 2000, items)
    dt = time.perf_counter() - t0
    dp = [0] * 2001
    for wt, val in items:
        for w in range(2000, wt - 1, -1):
            dp[w] = max(dp[w], dp[w - wt] + val)
    assert ans == dp[2000], f"weight-dp: {ans} vs {dp[2000]}"
    print(f"PASS weightDP-N60: {ans} ({dt:.3f}s)")
    # 12. sparse path: N=50, W=50000, values ~1000 (sumV 50000, W large)
    items = [(rng.randint(500, 2000), rng.randint(800, 1500)) for _ in range(50)]
    t0 = time.perf_counter()
    ans = solve_one(50, 50000, items)
    dt = time.perf_counter() - t0
    dp = [0] * 50001
    for wt, val in items:
        for w in range(50000, wt - 1, -1):
            if dp[w - wt] + val > dp[w]:
                dp[w] = dp[w - wt] + val
    assert ans == dp[50000], f"sparse: {ans} vs {dp[50000]}"
    print(f"PASS sparse-N50-W50000: {ans} ({dt:.3f}s)")
    # 13. random brute-force: 200 small cases, all paths cross-checked
    rng = random.Random(7)
    for i in range(200):
        n = rng.randint(0, 16)
        cap = rng.randint(0, 60)
        items = [(rng.randint(0, 20), rng.randint(0, 30)) for _ in range(n)]
        got = solve_one(n, cap, items)
        want = brute(items, cap)
        assert got == want, f"random#{i}: n={n} cap={cap} items={items} got {got} want {want}"
    print("PASS random-bruteforce x200")
    print("ALL PASS")


if __name__ == "__main__":
    main()

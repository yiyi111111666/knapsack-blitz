#!/usr/bin/env python3
"""0/1 Knapsack Blitz -- fastest exact solver (Python 3.13, stdlib only).

Input (stdin):
    T
    per case: N W, then N lines: weight value
Output: one line per case, the maximum total value (exact optimum).

Speed idea: never run one DP shape for every case.  Pick the cheapest
exact method for the shape of *this* case, after cheap preprocessing:

  * zero-weight / non-positive-value / overweight items are filtered
    first (zero-weight positive items are always taken);
  * if everything fits, the answer is the plain sum;
  * all weights equal  -> take the K highest values, K = W // w;
  * all values equal   -> take the lightest items first (greedy is
    optimal when every item is worth the same);
  * N <= 34            -> meet-in-the-middle (2^(N/2) subsets, C-fast
    binary search on the pruned Pareto frontier of the second half);
  * total value small  -> value DP with Python big-int bitsets: dp[v]
    is a bitmask of achievable weights for exact value v.  Shifts and
    ORs run in C, so this beats a Python loop when sum(values) is
    small even if W is moderately large;
  * W small            -> classic weight DP, written as a list
    comprehension over a slice (faster than an explicit Python loop);
  * everything large   -> sparse Pareto DP: keep only non-dominated
    (weight, value) states, merged and pruned per item.  The frontier
    is often far smaller than W or sum(values).

No approximation anywhere: every branch returns the exact optimum.
"""

import sys
from bisect import bisect_right


# ---------------------------------------------------------------- MITM

def _pruned_subsets(items, cap):
    """All subset (weight, value) pairs of `items` within cap,
    pruned to the Pareto frontier: sorted by weight, value strictly
    increasing (any pair with weight >= and value <= a kept pair is
    dominated and can never help)."""
    subs = [(0, 0)]
    for wt, val in items:
        # Only extend subsets that still fit; this keeps the list
        # much smaller than 2**len(items) on tight capacities.
        # Snapshot list(subs): extending while iterating the same
        # list would reuse this item many times in one step.
        subs.extend(
            (w + wt, v + val)
            for w, v in list(subs)
            if w + wt <= cap
        )
    subs.sort(key=lambda p: (p[0], -p[1]))
    out = []
    best_v = -1
    for w, v in subs:
        if v > best_v:
            out.append((w, v))
            best_v = v
    return out


def _solve_mitm(items, cap):
    n = len(items)
    half = n // 2
    left = _pruned_subsets(items[:half], cap)
    right = _pruned_subsets(items[half:], cap)
    r_weights = [w for w, _ in right]
    r_values = [v for _, v in right]
    best = 0
    for w, v in left:
        if w > cap:
            continue
        i = bisect_right(r_weights, cap - w) - 1
        if i >= 0:
            cand = v + r_values[i]
            if cand > best:
                best = cand
    return best


# ------------------------------------------------- value DP (bitsets)

def _solve_value_bitset(items, cap, total_value):
    """dp[v] = bitmask; bit w is set iff weight w is achievable with
    exact total value v.  One big-int shift+OR per (item, value)."""
    mask = (1 << (cap + 1)) - 1
    dp = [0] * (total_value + 1)
    dp[0] = 1
    cur = 0
    for wt, val in items:
        # Descending v so each item is used at most once.
        for v in range(cur, -1, -1):
            bits = dp[v]
            if bits:
                dp[v + val] |= (bits << wt) & mask
        cur += val
    for v in range(total_value, -1, -1):
        if dp[v]:
            return v
    return 0


# --------------------------------------------------- weight DP (dense)

def _solve_weight_dp(items, cap):
    dp = [0] * (cap + 1)
    for wt, val in items:
        # RHS is fully built before assignment, so dp[w-wt] on the
        # right is the pre-item row: a genuine 0/1 transition.
        # List comprehension beats an explicit reversed for-loop.
        dp[wt:] = [
            x if x >= y + val else y + val
            for x, y in zip(dp[wt:], dp)
        ]
    return dp[cap]


# -------------------------------------------------- sparse Pareto DP

def _solve_sparse(items, cap):
    states = [(0, 0)]  # sorted by weight, values strictly increasing
    for wt, val in items:
        cand = [
            (w + wt, v + val) for w, v in states if w + wt <= cap
        ]
        if not cand:
            continue
        # Merge the two weight-sorted lists, keeping the best value
        # for any duplicated weight.
        merged = []
        i = j = 0
        a, b = states, cand
        la, lb = len(a), len(b)
        while i < la and j < lb:
            wa, wb = a[i][0], b[j][0]
            if wa < wb:
                merged.append(a[i])
                i += 1
            elif wb < wa:
                merged.append(b[j])
                j += 1
            else:
                merged.append(
                    a[i] if a[i][1] >= b[j][1] else b[j]
                )
                i += 1
                j += 1
        if i < la:
            merged.extend(a[i:])
        if j < lb:
            merged.extend(b[j:])
        # Prune dominated states: scanning by ascending weight, a
        # state survives only if its value beats every lighter one.
        pruned = []
        best_v = -1
        for w, v in merged:
            if v > best_v:
                pruned.append((w, v))
                best_v = v
        states = pruned
    return states[-1][1] if states else 0


# ------------------------------------------------------------ one case

def solve_one(n, cap, items):
    base = 0
    kept = []
    for wt, val in items:
        if wt <= 0:
            # Zero (or negative) weight, positive value: always take.
            if val > 0:
                base += val
            continue
        if val <= 0 or wt > cap:
            continue
        kept.append((wt, val))
    if not kept:
        return base
    if cap < 0:
        return base

    total_w = sum(w for w, _ in kept)
    total_v = sum(v for _, v in kept)
    if total_w <= cap:
        return base + total_v

    m = len(kept)

    # All weights equal: value is maximised by the K best values.
    first_w = kept[0][0]
    if all(w == first_w for w, _ in kept):
        k = cap // first_w
        if k >= m:
            return base + total_v
        vals = sorted((v for _, v in kept), reverse=True)
        return base + sum(vals[:k])

    # All values equal: maximise the count, so take lightest first.
    first_v = kept[0][1]
    if all(v == first_v for _, v in kept):
        w_sorted = sorted(w for w, _ in kept)
        used = 0
        cnt = 0
        for w in w_sorted:
            if used + w > cap:
                break
            used += w
            cnt += 1
        return base + cnt * first_v

    # Cheapest exact method first: a dense weight DP is far faster
    # than MITM when N*W is small (e.g. N=30, W=500: ~1ms vs ~90ms),
    # so MITM is reserved for the cases where no dense DP is cheap.
    if cap <= 20000 and m * cap <= 200000:
        return base + _solve_weight_dp(kept, cap)
    if total_v <= 6000 and cap <= 100000:
        return base + _solve_value_bitset(kept, cap, total_v)
    if m <= 34:
        return base + _solve_mitm(kept, cap)
    if cap <= 20000 and m * cap <= 4000000:
        return base + _solve_weight_dp(kept, cap)
    return base + _solve_sparse(kept, cap)


# ---------------------------------------------------------------- main

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    t = data[0]
    pos = 1
    out = []
    for _ in range(t):
        if pos + 1 >= len(data):
            break
        n = data[pos]
        cap = data[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            if pos + 1 >= len(data):
                break
            items.append((data[pos], data[pos + 1]))
            pos += 2
        out.append(str(solve_one(n, cap, items)))
    sys.stdout.write("\n".join(out))
    if out:
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()

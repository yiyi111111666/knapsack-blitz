#!/usr/bin/env python3
"""Adaptive exact 0/1 knapsack solver (Python 3.13, standard library only).

Input format (stdin):
    T
    for each case: N W, followed by N lines "weight value"
Output: one line per case, the exact maximum total value.

The solver never approximates.  For every case it first cleans the
item list, then picks whichever exact method is cheapest for the
shape of that particular case:

  * cleaning: free zero-weight items are banked, worthless or
    overweight items are dropped, and if everything left fits the
    answer is just the sum;
  * every weight the same: take the K most valuable items;
  * every value the same: take the lightest items first;
  * N * W small: dense weight DP;
  * total value small: value DP with big-int bitsets;
  * N <= 34 and nothing above is cheap: meet in the middle;
  * otherwise: sparse Pareto-frontier DP.
"""

import sys
from bisect import bisect_right


def _clean(items, cap):
    """Split items into (banked_value, usable_items).

    Zero-weight items with positive value are always taken, so they
    are banked and removed.  Items that can never help -- value <= 0,
    or heavier than the whole knapsack -- are dropped.
    """
    banked = 0
    usable = []
    for weight, value in items:
        if weight <= 0:
            if value > 0:
                banked += value
        elif value > 0 and weight <= cap:
            usable.append((weight, value))
    return banked, usable


def _weight_dp(items, cap):
    """Classic 0/1 DP over capacity.  best[w] = best value at weight w."""
    best = [0] * (cap + 1)
    for weight, value in items:
        for w in range(cap, weight - 1, -1):
            alt = best[w - weight] + value
            if alt > best[w]:
                best[w] = alt
    return best[cap]


def _value_bitset(items, cap, total_value):
    """DP over value: reachable[w] is a bitmask of weights.

    table[v] is a bitmask whose bit w is set exactly when weight w
    can be achieved with total value v.  One shift + OR per item per
    value level, all in C-level big-int arithmetic.
    """
    limit_mask = (1 << (cap + 1)) - 1
    table = [0] * (total_value + 1)
    table[0] = 1
    seen = 0
    for weight, value in items:
        for v in range(seen, -1, -1):
            if table[v]:
                table[v + value] |= (table[v] << weight) & limit_mask
        seen += value
    for v in range(total_value, -1, -1):
        if table[v]:
            return v
    return 0


def _frontier(items, cap):
    """Pareto frontier of one half: (weight, value) pairs, sorted by
    weight with strictly increasing value.  Any pair dominated by a
    lighter-or-equal pair with at least as much value is discarded.
    """
    pairs = [(0, 0)]
    for weight, value in items:
        snapshot = list(pairs)
        pairs.extend(
            (w + weight, v + value)
            for w, v in snapshot
            if w + weight <= cap
        )
        # Prune after each item so the list stays small.
        pairs.sort()
        kept = []
        top = -1
        for w, v in pairs:
            if v > top:
                kept.append((w, v))
                top = v
        pairs = kept
    return pairs


def _meet_in_middle(items, cap):
    """Exact meet-in-the-middle for moderate N and huge capacity."""
    mid = len(items) // 2
    left = _frontier(items[:mid], cap)
    right = _frontier(items[mid:], cap)
    right_weights = [w for w, _ in right]
    right_values = [v for _, v in right]
    best = 0
    for w, v in left:
        room = cap - w
        if room < 0:
            continue
        idx = bisect_right(right_weights, room) - 1
        if idx >= 0 and v + right_values[idx] > best:
            best = v + right_values[idx]
    return best


def _solve_sparse(items, cap):
    """Sparse Pareto DP: keep only non-dominated (weight, value)
    states.  Accepts raw items (cleaning is done inside) and returns
    the exact optimum for the given capacity.
    """
    banked, usable = _clean(items, cap)
    if not usable:
        return banked
    if sum(w for w, _ in usable) <= cap:
        return banked + sum(v for _, v in usable)
    states = [(0, 0)]
    for weight, value in usable:
        merged = {}
        for w, v in states:
            if v > merged.get(w, -1):
                merged[w] = v
            nw = w + weight
            if nw <= cap and v + value > merged.get(nw, -1):
                merged[nw] = v + value
        ordered = sorted(merged.items())
        states = []
        top = -1
        for w, v in ordered:
            if v > top:
                states.append((w, v))
                top = v
    return banked + (states[-1][1] if states else 0)


def solve_one(n, cap, items):
    """Exact optimum for one case: n items, capacity cap."""
    banked, usable = _clean(items, cap)
    if not usable or cap < 0:
        return banked
    total_weight = sum(w for w, _ in usable)
    total_value = sum(v for _, v in usable)
    if total_weight <= cap:
        return banked + total_value

    count = len(usable)

    # Every weight identical: fill the knapsack with the best values.
    first_weight = usable[0][0]
    if all(w == first_weight for w, _ in usable):
        slots = cap // first_weight
        if slots >= count:
            return banked + total_value
        values = sorted((v for _, v in usable), reverse=True)
        return banked + sum(values[:slots])

    # Every value identical: maximise the item count, lightest first.
    first_value = usable[0][1]
    if all(v == first_value for _, v in usable):
        used = 0
        taken = 0
        for w in sorted(w for w, _ in usable):
            if used + w > cap:
                break
            used += w
            taken += 1
        return banked + taken * first_value

    # Cheapest exact route for this shape, in order.
    if cap <= 20000 and count * cap <= 200000:
        return banked + _weight_dp(usable, cap)
    if total_value <= 6000 and cap <= 100000:
        return banked + _value_bitset(usable, cap, total_value)
    if count <= 34:
        return banked + _meet_in_middle(usable, cap)
    if cap <= 20000 and count * cap <= 4000000:
        return banked + _weight_dp(usable, cap)
    return banked + _solve_sparse(usable, cap)


def main():
    numbers = list(map(int, sys.stdin.buffer.read().split()))
    if not numbers:
        return
    cases = numbers[0]
    pos = 1
    answers = []
    for _ in range(cases):
        if pos + 1 >= len(numbers):
            break
        n = numbers[pos]
        cap = numbers[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            if pos + 1 >= len(numbers):
                break
            items.append((numbers[pos], numbers[pos + 1]))
            pos += 2
        answers.append(str(solve_one(n, cap, items)))
    if answers:
        sys.stdout.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()

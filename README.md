[![Bounty](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/yiyi111111666/knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/yiyi111111666/knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

# 0/1 Knapsack Blitz — Fastest Solver

My entry for the [0/1 Knapsack Blitz: Fastest Solver Wins](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) bounty on [make.fun](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) ($2, free entry, ends 2026-12-11 22:00 UTC).

## Program

`main.py` — a Python 3.13 program (standard library only, no network)
that reads a batch of 0/1 knapsack cases from stdin:

```
T
per case: N W, then N lines: weight value
```

and prints one line per case: the maximum total value (exact optimum —
no approximation).

## Approach

Never run one DP shape for every case; pick the cheapest *exact*
method for the shape of this case, after cheap preprocessing:

- **Preprocessing**: zero-weight positive items are always taken;
  non-positive-value and overweight items are dropped; if everything
  fits, the answer is the plain sum.
- **All weights equal**: take the `K = W // w` highest values.
- **All values equal**: take the lightest items first (greedy is
  optimal when every item is worth the same).
- **Small `N * W`**: classic weight DP, written as a list
  comprehension over a slice (faster than an explicit Python loop).
- **Small total value**: value DP with Python big-int bitsets —
  `dp[v]` is a bitmask of achievable weights for exact value `v`;
  shifts and ORs run in C.
- **`N <= 34`, large `W`**: meet-in-the-middle over pruned Pareto
  frontiers of the two halves, combined with binary search.
- **Everything large**: sparse Pareto DP — keep only non-dominated
  `(weight, value)` states, merged and pruned per item.
- **Fast input**: the whole stdin is read and parsed at once
  (`sys.stdin.buffer.read().split()`).

## Run

```bash
python3 main.py < input.txt
```

Example:

```
$ printf '1\n3 50\n10 60\n20 100\n30 120\n' | python3 main.py
220
```

## Tests

```bash
python3 test_main.py
```

13 local checks, all passing (2026-12-10), including 200 random
small cases cross-checked against brute-force enumeration:

| Case | What it covers | Result |
| --- | --- | --- |
| basic | Classic example → 220 | PASS |
| n=0 / n=0-w=0 | Boundary N=0, W=0 | PASS |
| large-W-fits | W=1,000,000, everything fits | PASS |
| equal-weight | All weights equal, take top-K values | PASS |
| equal-value | All values equal, lightest first | PASS |
| zero-weight | Zero-weight item + overweight / zero / negative filtered | PASS |
| w=0 | Capacity 0, only zero-weight counts | PASS |
| batch | 3 cases in one run | PASS |
| mitm-N30-hugeW | N=30, W=10^9, cross-checked vs sparse DP | PASS, ~0.14 s |
| smallW-N30 | N=30, W=200 (weight DP path) | PASS, ~0.004 s |
| bitset-N80-largeW | N=80, small values, W=5000 | PASS, ~0.03 s |
| weightDP-N60 | N=60, W=2000, large values | PASS, ~0.01 s |
| sparse-N50-W50000 | N=50, W=50000, large values | PASS, ~0.01 s |
| random-bruteforce x200 | Random N≤16 vs brute force | PASS |

Timing highlight: 20 batched cases of N=30, W=500 run in ~0.07 s
total (the small-`N*W` route is ~26× faster than MITM there).

## License

MIT — see [LICENSE](LICENSE).

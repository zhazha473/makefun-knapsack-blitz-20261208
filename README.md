# Twin-lane packed DP knapsack

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/zhazha473/makefun-knapsack-blitz-20261208/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/zhazha473/makefun-knapsack-blitz-20261208/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Entry for the [make.fun bounty "0/1 Knapsack Blitz: Fastest Solver Wins"](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313).

Exact 0/1 knapsack solver in pure Python 3.13 (standard library only) for
the make.fun bounty "0/1 Knapsack Blitz: Fastest Solver Wins".

## How it runs

The entry is `main.py` at the repository root. It reads one batch from
`/input/<id>.in` (or `$MAKEFUN_INPUT_DIR`) and writes one answer per case
to `/output/<id>.out` (or `$MAKEFUN_OUTPUT_DIR`): the maximum total value
as a decimal integer, one line per case. Standard input is closed and
standard output is not read.

## How it solves

Each case is solved exactly by the cheapest of four methods, chosen per
case from a bit-cost estimate:

- **All fit** — when every usable item's total weight is at most the
  capacity, the answer is their total value (no DP at all).
- **Packed capacity DP** — the DP table is one big integer, one lane per
  weight, each lane holding the best value with weight at most that lane.
  Lane-wise maximum uses a guard bit per lane: one subtraction leaves the
  guard set exactly where one lane beats the other, with no borrow
  leaking across lanes.
- **Packed value DP** — the same packing the other way round: one lane
  per value, each lane holding the least weight reaching that value.
- **Meet in the middle** — for n ≤ 30 when both packed DPs are dearer;
  each half's subsets are packed into single integers
  (`weight * (total_value + 1) + value`) so sorting orders by weight,
  then value.

Usable items are those with weight at most the capacity and positive
value; everything else can never be part of an optimum. The program is
fully deterministic: two runs write byte-identical answers.

## Local check

```
MAKEFUN_INPUT_DIR=<dir with <id>.in> MAKEFUN_OUTPUT_DIR=<dir> python3 main.py
```

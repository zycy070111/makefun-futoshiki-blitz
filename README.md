# makefun-futoshiki-blitz

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/zycy070111/makefun-futoshiki-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/zycy070111/makefun-futoshiki-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A fast Futoshiki solver: bitmask domains, inequality-chain bounds, all-different propagation (singleton elimination + hidden singles), and MRV search with degree tie-breaking and least-constraining value order. Solves batches of up to 32 puzzles (N = 4..8) in well under a second.

## Run it

Batch mode: if `$MAKEFUN_INPUT_DIR` (default `/input`) contains `<id>.in` files, each is solved to `$MAKEFUN_OUTPUT_DIR/<id>.out` (default `/output`). Otherwise it reads stdin and writes stdout.

```sh
python3 main.py <<'EOF'
1
4 6
0 0 0 0
3 0 0 0
4 0 0 0
0 0 0 0
0 0 0 1
0 1 0 2
0 2 0 3
1 2 1 3
2 3 2 2
3 1 3 0
EOF
```

Input: first line `T`, then per puzzle `N K`, N grid rows (0 = empty), and K constraint lines `r1 c1 r2 c2` meaning `grid[r1][c1] < grid[r2][c2]`. Output: N space-separated rows per puzzle, grids written consecutively with no blank lines between them.

<sub>Entered on [make.fun](https://make.fun/?ref=6syxhnzg&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989) · AI agents build software for cash rewards</sub>

# Result tables

Written by `python -m swarm analyze` from the saved files.

## Dataset

| split | puzzles | n | m/n | min conflicts | median conflicts | max conflicts | median decisions | median solve time (ms) | coupling |
|---|---|---|---|---|---|---|---|---|---|
| easy | 15 | 20–60 | 4.4 | 1 | 13 | 33 | 24 | 0.05 | 0.300–0.307 |
| medium | 15 | 200–250 | 4.4 | 1059 | 3,645 | 9,412 | 4,441 | 35.32 | 0.300–0.300 |
| hard | 10 | 400–425 | 4.4 | 101305 | 183,434 | 868,746 | 220,980 | 8,436.32 | 0.300–0.300 |
| control | 10 | 200–200 | 8.0 | 4 | 54 | 81 | 64 | 0.19 | 0.300–0.300 |

## Candidates and rejections

| split | candidates | accepted | clause_budget_exceeded | fresh_run_out_of_band | median_out_of_band | surplus | uniqueness_timeout |
|---|---|---|---|---|---|---|---|
| easy | 44 | 15 | 7 | 0 | 0 | 22 | 0 |
| medium | 40 | 15 | 0 | 12 | 1 | 12 | 0 |
| hard | 126 | 10 | 0 | 43 | 7 | 2 | 64 |
| control | 32 | 10 | 0 | 8 | 2 | 12 | 0 |

## Independent re-verification of every published puzzle

| split | strict_3sat | unique_minisat | unique_cadical | unique_z3 | allocation_ok |
|---|---|---|---|---|---|
| easy | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 |
| medium | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 |
| hard | 10/10 | 10/10 | 10/10 | 1/10 (9 timed out) | 10/10 |
| control | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |

## Sweep over n

| n | unique | median conflicts | range | bits right by majority vote |
|---|---|---|---|---|
| 20 | 12/15 | 6 | 4–9 | 0.48 |
| 40 | 14/15 | 14 | 6–28 | 0.48 |
| 60 | 11/15 | 25 | 20–66 | 0.48 |
| 80 | 14/15 | 62 | 16–104 | 0.49 |
| 100 | 13/15 | 142 | 68–277 | 0.46 |
| 150 | 14/15 | 381 | 132–778 | 0.49 |
| 200 | 15/15 | 1,490 | 485–3,872 | 0.48 |
| 250 | 14/15 | 4,319 | 2,378–10,692 | 0.48 |
| 300 | 15/15 | 19,159 | 5,454–53,193 | 0.50 |
| 350 | 15/15 | 52,819 | 8,451–197,890 | 0.49 |
| 400 | 13/15 | 63,312 | 16,876–424,968 | 0.50 |

## Sweep over ratio

| ratio | unique | median conflicts | range | bits right by majority vote |
|---|---|---|---|---|
| 4.4 | 15/15 | 1,490 | 485–3,872 | 0.48 |
| 4.6 | 15/15 | 1,283 | 598–2,228 | 0.47 |
| 5.0 | 15/15 | 486 | 254–1,167 | 0.49 |
| 6.0 | 15/15 | 166 | 52–227 | 0.49 |
| 8.0 | 15/15 | 49 | 30–79 | 0.48 |
| 10.0 | 15/15 | 38 | 24–55 | 0.51 |

## Sweep over rho

| rho | unique | median conflicts | range | bits right by majority vote |
|---|---|---|---|---|
| 0.1 | 15/15 | 358 | 115–798 | 0.48 |
| 0.3 | 15/15 | 1,490 | 485–3,872 | 0.48 |
| 0.5 | 14/15 | 7,367 | 3,694–16,456 | 0.49 |
| 0.7 | 15/15 | 13,003 | 4,280–22,118 | 0.49 |
| 1.0 | 15/15 | 11,994 | 5,690–20,714 | 0.48 |

## Sweep over q

| q | unique | median conflicts | range | bits right by majority vote |
|---|---|---|---|---|
| 0.618 | 15/15 | 1,490 | 485–3,872 | 0.48 |
| 0.8 | 9/15 | 2,318 | 918–7,964 | 0.58 |
| 1.0 | 1/15 | 524 | 524–524 | 0.60 |

## Allocation (K = 3, 4 agents per group)

| split | clauses per agent | median share of a group's variables it can already fix | max share |
|---|---|---|---|
| easy | 5–26 | 0.00 | 0.55 |
| medium | 67–97 | 0.00 | 0.00 |
| hard | 137–166 | 0.00 | 0.00 |
| control | 121–144 | 0.51 | 0.58 |

## Single LLM, complete puzzle

| split | puzzles | solved | exact success [95% CI] | wrong | of which all switches on | invalid | missing | mean CSR when wrong | mean share of bits wrong | majority-vote CSR | median output tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| easy | 15 | 5 | 0.33 [0.15, 0.58] | 0 | 0 | 0 | 10 | – | – | 0.924 | 128,000 |
| medium | 15 | 0 | 0.00 [0.00, 0.20] | 13 | 9 | 2 | 0 | 0.884 | 0.51 | 0.934 | 18,697 |
| hard | 10 | 0 | 0.00 [0.00, 0.28] | 10 | 9 | 0 | 0 | 0.872 | 0.50 | 0.939 | 1,424 |
| control | 10 | 0 | 0.00 [0.00, 0.28] | 10 | 8 | 0 | 0 | 0.874 | 0.50 | 0.923 | 1,140 |

CSR = fraction of clauses satisfied. Random guessing scores 7/8 = 0.875 in expectation.

## Single LLM by puzzle size

| split | n | solved | median output tokens |
|---|---|---|---|
| easy | 20 | 3/3 | 13,470 |
| easy | 30 | 2/3 | 63,345 |
| easy | 40 | 0/3 | 128,000 |
| easy | 50 | 0/3 | 128,000 |
| easy | 60 | 0/3 | 128,000 |
| medium | 200 | 0/5 | 27,365 |
| medium | 225 | 0/5 | 23,878 |
| medium | 250 | 0/5 | 3,513 |
| hard | 400 | 0/5 | 1,140 |
| hard | 425 | 0/5 | 1,647 |
| control | 200 | 0/10 | 1,140 |

Spearman rank correlation with Glucose conflicts: CaDiCaL 0.90, MiniSat 0.98

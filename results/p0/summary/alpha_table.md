# alpha sweep / Pareto

| alpha | baseline | hybrid_swap | static_ref | static_swap |
|---|---|---|---|---|
| 0.00 | 0.3827 | 0.3793 | 0.3820 | 0.3796 |
| 0.25 | 0.5814 | 0.5769 | 0.5823 | 0.5788 |
| 0.50 | 0.7551 | 0.7511 | 0.7545 | 0.7511 |
| 0.75 | 0.9136 | 0.9083 | 0.9114 | 0.9084 |
| 1.00 | 1.0531 | 1.0505 | 1.0509 | 1.0503 |

## Pareto-front membership (count of instances where a method is non-dominated)

| method | 0.00 | 0.25 | 0.50 | 0.75 | 1.00 | total |
|---|---|---|---|---|---|---|
| baseline | 2 | 5 | 6 | 2 | 3 | 18 |
| hybrid_swap | 8 | 8 | 7 | 9 | 6 | 38 |
| static_ref | 0 | 1 | 1 | 0 | 1 | 3 |
| static_swap | 6 | 5 | 10 | 7 | 6 | 34 |

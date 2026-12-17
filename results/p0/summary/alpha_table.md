# alpha sweep / Pareto

| alpha | baseline | hybrid_swap | static_ref | static_swap |
|---|---|---|---|---|
| 0.00 | 0.4078 | 0.4038 | 0.4066 | 0.4037 |
| 0.25 | 0.6039 | 0.5987 | 0.6044 | 0.6000 |
| 0.50 | 0.7747 | 0.7693 | 0.7737 | 0.7695 |
| 0.75 | 0.9286 | 0.9212 | 0.9263 | 0.9217 |
| 1.00 | 1.0626 | 1.0573 | 1.0590 | 1.0581 |

## Pareto-front membership (count of instances where a method is non-dominated)

| method | 0.00 | 0.25 | 0.50 | 0.75 | 1.00 | total |
|---|---|---|---|---|---|---|
| baseline | 3 | 4 | 7 | 3 | 3 | 20 |
| hybrid_swap | 6 | 5 | 7 | 10 | 7 | 35 |
| static_ref | 0 | 1 | 1 | 0 | 2 | 4 |
| static_swap | 7 | 6 | 9 | 7 | 6 | 35 |

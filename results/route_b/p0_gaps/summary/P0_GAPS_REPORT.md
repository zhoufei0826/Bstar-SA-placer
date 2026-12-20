# P0 method-line gap experiments (Route B)

# 1. Route B x hybrid_swap (clean folds, 11 instances x 30 seeds)

| method | mean cost | delta vs hybrid_swap | delta vs static_swap |
|---|---:|---:|---:|
| hybrid_swap | 0.770009 | +0.000000 | +0.000695 |
| hybrid_learn_insert (clean) | 0.769531 | -0.000478 | +0.000216 |
| hybrid_random_insert | 0.769511 | -0.000498 | +0.000197 |
| static_swap | 0.769315 | -0.000695 | +0.000000 |
| static_learn_insert (clean) | 0.768749 | -0.001260 | -0.000565 |

## hybrid_learn_insert vs hybrid_swap: `hybrid_learn_insert` vs `hybrid_swap`

- pairs=330 mean_base=0.770009 mean_var=0.769531 delta=-0.000478 median=+0.000000 wins/losses/ties=82/40/208 wilcoxon_p=0.0002624

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.824038 | 0.823924 | -0.000114 | 3 | 4 | 0.866 | 1 |
| xerox | 30 | 0.820712 | 0.820606 | -0.000106 | 2 | 1 | 0.593 | 1 |
| hp | 30 | 0.792991 | 0.793203 | +0.000212 | 3 | 3 | 0.753 | 1 |
| ami33 | 30 | 0.773098 | 0.773065 | -0.000033 | 4 | 1 | 0.5 | 1 |
| ami49 | 30 | 0.683801 | 0.683517 | -0.000283 | 8 | 1 | 0.0109 | 0.0978 |
| n10 | 30 | 0.812398 | 0.812030 | -0.000368 | 1 | 0 | 0.317 | 1 |
| n30 | 30 | 0.787501 | 0.787501 | +0.000000 | 0 | 0 | 1 | 1 |
| n50 | 30 | 0.733654 | 0.733469 | -0.000185 | 2 | 1 | 0.285 | 1 |
| n100 | 30 | 0.720463 | 0.719713 | -0.000750 | 21 | 7 | 0.00673 | 0.0673 |
| n200 | 30 | 0.760055 | 0.758889 | -0.001166 | 16 | 14 | 0.229 | 1 |
| n300 | 30 | 0.761389 | 0.758923 | -0.002466 | 22 | 8 | 0.00277 | 0.0304 |

## hybrid_learn_insert vs static_swap: `hybrid_learn_insert` vs `static_swap`

- pairs=330 mean_base=0.769315 mean_var=0.769531 delta=+0.000216 median=+0.000000 wins/losses/ties=160/159/11 wilcoxon_p=0.9114

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.821779 | 0.823924 | +0.002146 | 10 | 13 | 0.616 | 1 |
| xerox | 30 | 0.825079 | 0.820606 | -0.004473 | 18 | 10 | 0.0476 | 0.523 |
| hp | 30 | 0.792411 | 0.793203 | +0.000792 | 13 | 17 | 0.824 | 1 |
| ami33 | 30 | 0.769699 | 0.773065 | +0.003366 | 14 | 16 | 0.503 | 1 |
| ami49 | 30 | 0.684729 | 0.683517 | -0.001212 | 16 | 14 | 0.598 | 1 |
| n10 | 30 | 0.808480 | 0.812030 | +0.003551 | 9 | 19 | 0.0651 | 0.651 |
| n30 | 30 | 0.783290 | 0.787501 | +0.004212 | 12 | 18 | 0.109 | 0.875 |
| n50 | 30 | 0.733423 | 0.733469 | +0.000046 | 14 | 16 | 0.984 | 1 |
| n100 | 30 | 0.719847 | 0.719713 | -0.000134 | 16 | 14 | 0.746 | 1 |
| n200 | 30 | 0.761740 | 0.758889 | -0.002851 | 19 | 11 | 0.0879 | 0.791 |
| n300 | 30 | 0.761984 | 0.758923 | -0.003061 | 19 | 11 | 0.119 | 0.875 |

## hybrid_learn_insert vs static_learn_insert: `hybrid_learn_insert` vs `static_learn_insert`

- pairs=330 mean_base=0.768749 mean_var=0.769531 delta=+0.000782 median=+0.000000 wins/losses/ties=156/163/11 wilcoxon_p=0.4762

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.821706 | 0.823924 | +0.002219 | 10 | 13 | 0.574 | 1 |
| xerox | 30 | 0.824243 | 0.820606 | -0.003637 | 18 | 10 | 0.0795 | 0.833 |
| hp | 30 | 0.792430 | 0.793203 | +0.000773 | 13 | 17 | 0.871 | 1 |
| ami33 | 30 | 0.769281 | 0.773065 | +0.003784 | 14 | 16 | 0.428 | 1 |
| ami49 | 30 | 0.684567 | 0.683517 | -0.001050 | 16 | 14 | 0.67 | 1 |
| n10 | 30 | 0.808561 | 0.812030 | +0.003470 | 9 | 19 | 0.0757 | 0.833 |
| n30 | 30 | 0.783225 | 0.787501 | +0.004276 | 12 | 18 | 0.0961 | 0.865 |
| n50 | 30 | 0.733352 | 0.733469 | +0.000117 | 14 | 16 | 0.984 | 1 |
| n100 | 30 | 0.718677 | 0.719713 | +0.001036 | 15 | 15 | 0.626 | 1 |
| n200 | 30 | 0.759643 | 0.758889 | -0.000754 | 17 | 13 | 0.556 | 1 |
| n300 | 30 | 0.760558 | 0.758923 | -0.001636 | 18 | 12 | 0.36 | 1 |

## hybrid_random_insert vs hybrid_swap: `hybrid_random_insert` vs `hybrid_swap`

- pairs=330 mean_base=0.770009 mean_var=0.769511 delta=-0.000498 median=+0.000000 wins/losses/ties=84/40/206 wilcoxon_p=9.132e-05

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.824038 | 0.823842 | -0.000196 | 5 | 3 | 0.674 | 1 |
| xerox | 30 | 0.820712 | 0.820307 | -0.000405 | 2 | 0 | 0.18 | 1 |
| hp | 30 | 0.792991 | 0.793172 | +0.000181 | 4 | 4 | 0.779 | 1 |
| ami33 | 30 | 0.773098 | 0.773065 | -0.000033 | 4 | 1 | 0.5 | 1 |
| ami49 | 30 | 0.683801 | 0.683474 | -0.000327 | 6 | 1 | 0.028 | 0.28 |
| n10 | 30 | 0.812398 | 0.811899 | -0.000499 | 2 | 0 | 0.18 | 1 |
| n30 | 30 | 0.787501 | 0.787501 | +0.000000 | 0 | 0 | 1 | 1 |
| n50 | 30 | 0.733654 | 0.733472 | -0.000181 | 3 | 3 | 0.6 | 1 |
| n100 | 30 | 0.720463 | 0.719142 | -0.001321 | 22 | 4 | 0.000296 | 0.00325 |
| n200 | 30 | 0.760055 | 0.759093 | -0.000962 | 18 | 12 | 0.129 | 1 |
| n300 | 30 | 0.761389 | 0.759657 | -0.001732 | 18 | 12 | 0.0497 | 0.447 |

## hybrid_learn_insert vs hybrid_random_insert: `hybrid_learn_insert` vs `hybrid_random_insert`

- pairs=330 mean_base=0.769511 mean_var=0.769531 delta=+0.000020 median=+0.000000 wins/losses/ties=52/49/229 wilcoxon_p=0.9352

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.823842 | 0.823924 | +0.000082 | 0 | 2 | 0.18 | 1 |
| xerox | 30 | 0.820307 | 0.820606 | +0.000299 | 0 | 2 | 0.18 | 1 |
| hp | 30 | 0.793172 | 0.793203 | +0.000031 | 3 | 1 | 0.715 | 1 |
| ami33 | 30 | 0.773065 | 0.773065 | +0.000000 | 0 | 0 | 1 | 1 |
| ami49 | 30 | 0.683474 | 0.683517 | +0.000043 | 3 | 1 | 0.715 | 1 |
| n10 | 30 | 0.811899 | 0.812030 | +0.000132 | 0 | 1 | 0.317 | 1 |
| n30 | 30 | 0.787501 | 0.787501 | +0.000000 | 0 | 0 | 1 | 1 |
| n50 | 30 | 0.733472 | 0.733469 | -0.000004 | 2 | 1 | 0.593 | 1 |
| n100 | 30 | 0.719142 | 0.719713 | +0.000571 | 11 | 14 | 0.264 | 1 |
| n200 | 30 | 0.759093 | 0.758889 | -0.000204 | 16 | 14 | 0.777 | 1 |
| n300 | 30 | 0.759657 | 0.758923 | -0.000734 | 17 | 13 | 0.371 | 1 |

# 2. Budget/scale-adaptive candidate-family selection (auto)

## Modern designs (zero-shot ranker, 20 seeds, 3 budgets)

| budget | method | mean cost | delta vs static_swap | wins/losses | p | families used |
|---|---|---:|---:|---:|---:|---|
| 1.00E | static_swap | 0.597478 | +0.000000 | 0/0 | 1 | - |
| 1.00E | learn_insert | 0.596816 | -0.000662 | 47/25 | 0.00021 | - |
| 1.00E | learn_swap | 0.597571 | +0.000093 | 33/39 | 0.158 | - |
| 1.00E | random_insert | 0.597227 | -0.000251 | 41/29 | 0.0364 | - |
| 1.00E | learn_auto | 0.596816 | -0.000662 | 47/25 | 0.00021 | [2] |
| 0.50E | static_swap | 0.605424 | +0.000000 | 0/0 | 1 | - |
| 0.50E | learn_insert | 0.604442 | -0.000982 | 60/18 | 1.97e-07 | - |
| 0.50E | learn_swap | 0.605439 | +0.000015 | 40/40 | 0.507 | - |
| 0.50E | random_insert | 0.604888 | -0.000536 | 43/34 | 0.0126 | - |
| 0.50E | learn_auto | 0.604442 | -0.000982 | 60/18 | 1.97e-07 | [2] |
| 0.25E | static_swap | 0.618903 | +0.000000 | 0/0 | 1 | - |
| 0.25E | learn_insert | 0.618346 | -0.000557 | 53/27 | 0.0103 | - |
| 0.25E | learn_swap | 0.618972 | +0.000069 | 37/43 | 0.816 | - |
| 0.25E | random_insert | 0.618902 | -0.000002 | 41/39 | 0.939 | - |
| 0.25E | learn_auto | 0.618346 | -0.000557 | 53/27 | 0.0103 | [2] |

## modern 1.00E learn_auto vs learn_insert: `learn_auto` vs `learn_insert`

- pairs=80 mean_base=0.596816 mean_var=0.596816 delta=+0.000000 median=+0.000000 wins/losses/ties=0/0/80 wilcoxon_p=1

## modern 1.00E learn_auto vs learn_swap: `learn_auto` vs `learn_swap`

- pairs=80 mean_base=0.597571 mean_var=0.596816 delta=-0.000755 median=-0.000347 wins/losses/ties=55/21/4 wilcoxon_p=1.4e-05

## modern 0.50E learn_auto vs learn_insert: `learn_auto` vs `learn_insert`

- pairs=80 mean_base=0.604442 mean_var=0.604442 delta=+0.000000 median=+0.000000 wins/losses/ties=0/0/80 wilcoxon_p=1

## modern 0.50E learn_auto vs learn_swap: `learn_auto` vs `learn_swap`

- pairs=80 mean_base=0.605439 mean_var=0.604442 delta=-0.000997 median=-0.000932 wins/losses/ties=60/20/0 wilcoxon_p=5.322e-06

## modern 0.25E learn_auto vs learn_insert: `learn_auto` vs `learn_insert`

- pairs=80 mean_base=0.618346 mean_var=0.618346 delta=+0.000000 median=+0.000000 wins/losses/ties=0/0/80 wilcoxon_p=1

## modern 0.25E learn_auto vs learn_swap: `learn_auto` vs `learn_swap`

- pairs=80 mean_base=0.618972 mean_var=0.618346 delta=-0.000627 median=-0.000418 wins/losses/ties=48/32/0 wilcoxon_p=0.06009

## Synthetic large n500/n1000 (200k stress budget, 4 seeds)

| instance | method | mean cost | delta vs static_swap | families used |
|---|---|---:|---:|---|
| n500 | static_swap | 0.800412 | +0.000000 | - |
| n500 | learn_swap_only | 0.798905 | -0.001507 | - |
| n500 | learn_insert | 0.802104 | +0.001692 | - |
| n500 | learn_auto | 0.798905 | -0.001507 | [1] |
| n1000 | static_swap | 1.110783 | +0.000000 | - |
| n1000 | learn_swap_only | 1.096649 | -0.014134 | - |
| n1000 | learn_insert | 1.104768 | -0.006014 | - |
| n1000 | learn_auto | 1.096649 | -0.014134 | [1] |

# 3. Route B fixed-outline (util 0.5/0.6/0.7/0.8)

| util | method | n | cost | ws (%) | feasible | overflow |
|---|---|---:|---:|---:|---:|---:|
| 0.50 | learn_insert | 110 | 0.4178 | 16.17 | 99.1% | 0.0000 |
| 0.50 | static_swap | 110 | 0.4185 | 16.38 | 99.1% | 0.0000 |
| 0.60 | learn_insert | 110 | 0.4160 | 15.85 | 100.0% | 0.0000 |
| 0.60 | static_swap | 110 | 0.4160 | 15.96 | 100.0% | 0.0000 |
| 0.70 | learn_insert | 110 | 0.4171 | 16.22 | 100.0% | 0.0000 |
| 0.70 | static_swap | 110 | 0.4177 | 16.31 | 100.0% | 0.0000 |
| 0.80 | learn_insert | 110 | 0.4110 | 15.74 | 100.0% | 0.0000 |
| 0.80 | static_swap | 110 | 0.4120 | 16.21 | 100.0% | 0.0000 |

- util=0.50: paired n=110 delta=-0.000786 wins/losses=42/20 p=0.00299; feasible static=99.1% learn=99.1%
- util=0.60: paired n=110 delta=+0.000038 wins/losses=38/26 p=0.541; feasible static=100.0% learn=100.0%
- util=0.70: paired n=110 delta=-0.000551 wins/losses=29/32 p=0.415; feasible static=100.0% learn=100.0%
- util=0.80: paired n=110 delta=-0.001060 wins/losses=44/17 p=0.00562; feasible static=100.0% learn=100.0%

# 4. Real large design ariane_x4 (532 hard macros, zero-shot)

| budget | method | n | mean cost | delta vs static_swap | wins/losses | p | families used | time(s) |
|---|---|---:|---:|---:|---:|---:|---|---:|
| 1.00E | static_swap | 10 | 0.701020 | +0.000000 | 0/0 | 1 | - | 212.7 |
| 1.00E | learn_insert | 10 | 0.699315 | -0.001706 | 8/2 | 0.0273 | [2] | 252.8 |
| 1.00E | learn_swap | 10 | 0.699032 | -0.001988 | 7/3 | 0.131 | [1] | 239.8 |
| 1.00E | learn_auto | 10 | 0.699315 | -0.001706 | 8/2 | 0.0273 | [2] | 254.8 |
| 0.25E | static_swap | 10 | 0.828452 | +0.000000 | 0/0 | 1 | - | 52.5 |
| 0.25E | learn_insert | 10 | 0.828959 | +0.000507 | 5/5 | 1 | [2] | 101.6 |
| 0.25E | learn_swap | 10 | 0.823352 | -0.005100 | 8/2 | 0.0488 | [1] | 57.1 |
| 0.25E | learn_auto | 10 | 0.823352 | -0.005100 | 8/2 | 0.0488 | [1] | 49.9 |


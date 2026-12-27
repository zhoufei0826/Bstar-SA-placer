# P0 method-line gap experiments (Route B)

# 1. Route B x hybrid_swap (clean folds, 11 instances x 30 seeds)

| method | mean cost | delta vs hybrid_swap | delta vs static_swap |
|---|---:|---:|---:|
| hybrid_swap | 0.751731 | +0.000000 | +0.000633 |
| hybrid_learn_insert (clean) | 0.751571 | -0.000161 | +0.000473 |
| hybrid_random_insert | 0.751531 | -0.000201 | +0.000433 |
| static_swap | 0.751098 | -0.000633 | +0.000000 |
| static_learn_insert (clean) | 0.750948 | -0.000783 | -0.000150 |

## hybrid_learn_insert vs hybrid_swap: `hybrid_learn_insert` vs `hybrid_swap`

- pairs=330 mean_base=0.751731 mean_var=0.751571 delta=-0.000161 median=+0.000000 wins/losses/ties=75/50/205 wilcoxon_p=0.2321

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.824038 | 0.823884 | -0.000154 | 3 | 3 | 0.917 | 1 |
| xerox | 30 | 0.820712 | 0.820916 | +0.000204 | 2 | 1 | 1 | 1 |
| hp | 30 | 0.792991 | 0.792527 | -0.000464 | 4 | 2 | 0.6 | 1 |
| ami33 | 30 | 0.773098 | 0.773065 | -0.000033 | 4 | 1 | 0.5 | 1 |
| ami49 | 30 | 0.683801 | 0.683663 | -0.000137 | 7 | 2 | 0.0858 | 0.772 |
| n10 | 30 | 0.812398 | 0.812030 | -0.000368 | 1 | 0 | 0.317 | 1 |
| n30 | 30 | 0.787501 | 0.787501 | +0.000000 | 0 | 0 | 1 | 1 |
| n50 | 30 | 0.727941 | 0.727791 | -0.000150 | 8 | 0 | 0.0117 | 0.129 |
| n100 | 30 | 0.715927 | 0.714997 | -0.000931 | 17 | 10 | 0.0679 | 0.679 |
| n200 | 30 | 0.679062 | 0.678821 | -0.000241 | 15 | 15 | 0.871 | 1 |
| n300 | 30 | 0.651574 | 0.652081 | +0.000507 | 14 | 16 | 0.318 | 1 |

## hybrid_learn_insert vs static_swap: `hybrid_learn_insert` vs `static_swap`

- pairs=330 mean_base=0.751098 mean_var=0.751571 delta=+0.000473 median=+0.000000 wins/losses/ties=157/162/11 wilcoxon_p=0.7017

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.821779 | 0.823884 | +0.002105 | 10 | 13 | 0.637 | 1 |
| xerox | 30 | 0.825079 | 0.820916 | -0.004163 | 18 | 10 | 0.0651 | 0.716 |
| hp | 30 | 0.792411 | 0.792527 | +0.000116 | 13 | 17 | 0.887 | 1 |
| ami33 | 30 | 0.769699 | 0.773065 | +0.003366 | 14 | 16 | 0.503 | 1 |
| ami49 | 30 | 0.684729 | 0.683663 | -0.001065 | 16 | 14 | 0.626 | 1 |
| n10 | 30 | 0.808480 | 0.812030 | +0.003551 | 9 | 19 | 0.0651 | 0.716 |
| n30 | 30 | 0.783290 | 0.787501 | +0.004212 | 12 | 18 | 0.109 | 0.985 |
| n50 | 30 | 0.728638 | 0.727791 | -0.000847 | 18 | 12 | 0.67 | 1 |
| n100 | 30 | 0.715999 | 0.714997 | -0.001003 | 17 | 13 | 0.477 | 1 |
| n200 | 30 | 0.679214 | 0.678821 | -0.000393 | 15 | 15 | 0.761 | 1 |
| n300 | 30 | 0.652759 | 0.652081 | -0.000679 | 15 | 15 | 0.641 | 1 |

## hybrid_learn_insert vs static_learn_insert: `hybrid_learn_insert` vs `static_learn_insert`

- pairs=330 mean_base=0.750948 mean_var=0.751571 delta=+0.000623 median=+0.000000 wins/losses/ties=160/159/11 wilcoxon_p=0.634

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.821706 | 0.823884 | +0.002178 | 10 | 13 | 0.595 | 1 |
| xerox | 30 | 0.824243 | 0.820916 | -0.003327 | 18 | 10 | 0.101 | 0.961 |
| hp | 30 | 0.792397 | 0.792527 | +0.000129 | 14 | 16 | 0.952 | 1 |
| ami33 | 30 | 0.769288 | 0.773065 | +0.003777 | 14 | 16 | 0.428 | 1 |
| ami49 | 30 | 0.684607 | 0.683663 | -0.000943 | 17 | 13 | 0.685 | 1 |
| n10 | 30 | 0.808561 | 0.812030 | +0.003470 | 9 | 19 | 0.0757 | 0.833 |
| n30 | 30 | 0.783225 | 0.787501 | +0.004276 | 12 | 18 | 0.0961 | 0.961 |
| n50 | 30 | 0.728592 | 0.727791 | -0.000801 | 18 | 12 | 0.685 | 1 |
| n100 | 30 | 0.715531 | 0.714997 | -0.000535 | 15 | 15 | 0.808 | 1 |
| n200 | 30 | 0.679143 | 0.678821 | -0.000322 | 15 | 15 | 0.808 | 1 |
| n300 | 30 | 0.653133 | 0.652081 | -0.001053 | 18 | 12 | 0.318 | 1 |

## hybrid_random_insert vs hybrid_swap: `hybrid_random_insert` vs `hybrid_swap`

- pairs=330 mean_base=0.751731 mean_var=0.751531 delta=-0.000201 median=+0.000000 wins/losses/ties=80/49/201 wilcoxon_p=0.04872

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.824038 | 0.823842 | -0.000196 | 5 | 3 | 0.674 | 1 |
| xerox | 30 | 0.820712 | 0.820307 | -0.000405 | 2 | 0 | 0.18 | 1 |
| hp | 30 | 0.792991 | 0.793172 | +0.000181 | 4 | 4 | 0.779 | 1 |
| ami33 | 30 | 0.773098 | 0.773065 | -0.000033 | 4 | 1 | 0.5 | 1 |
| ami49 | 30 | 0.683801 | 0.683474 | -0.000327 | 6 | 1 | 0.028 | 0.308 |
| n10 | 30 | 0.812398 | 0.811899 | -0.000499 | 2 | 0 | 0.18 | 1 |
| n30 | 30 | 0.787501 | 0.787501 | +0.000000 | 0 | 0 | 1 | 1 |
| n50 | 30 | 0.727941 | 0.727832 | -0.000109 | 8 | 1 | 0.0858 | 0.772 |
| n100 | 30 | 0.715927 | 0.715265 | -0.000662 | 18 | 10 | 0.0342 | 0.342 |
| n200 | 30 | 0.679062 | 0.679113 | +0.000051 | 13 | 17 | 0.641 | 1 |
| n300 | 30 | 0.651574 | 0.651366 | -0.000208 | 18 | 12 | 0.404 | 1 |

## hybrid_learn_insert vs hybrid_random_insert: `hybrid_learn_insert` vs `hybrid_random_insert`

- pairs=330 mean_base=0.751531 mean_var=0.751571 delta=+0.000040 median=+0.000000 wins/losses/ties=49/56/225 wilcoxon_p=0.2914

| instance | n | base | variant | delta | wins | losses | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.823842 | 0.823884 | +0.000042 | 0 | 2 | 0.18 | 1 |
| xerox | 30 | 0.820307 | 0.820916 | +0.000609 | 0 | 2 | 0.18 | 1 |
| hp | 30 | 0.793172 | 0.792527 | -0.000645 | 4 | 1 | 0.345 | 1 |
| ami33 | 30 | 0.773065 | 0.773065 | +0.000000 | 0 | 0 | 1 | 1 |
| ami49 | 30 | 0.683474 | 0.683663 | +0.000189 | 2 | 2 | 0.465 | 1 |
| n10 | 30 | 0.811899 | 0.812030 | +0.000132 | 0 | 1 | 0.317 | 1 |
| n30 | 30 | 0.787501 | 0.787501 | +0.000000 | 0 | 0 | 1 | 1 |
| n50 | 30 | 0.727832 | 0.727791 | -0.000041 | 3 | 3 | 0.753 | 1 |
| n100 | 30 | 0.715265 | 0.714997 | -0.000269 | 14 | 11 | 0.968 | 1 |
| n200 | 30 | 0.679113 | 0.678821 | -0.000292 | 17 | 13 | 0.516 | 1 |
| n300 | 30 | 0.651366 | 0.652081 | +0.000715 | 9 | 21 | 0.0248 | 0.273 |

# 2. Budget/scale-adaptive candidate-family selection (auto)

## Modern designs (zero-shot ranker, 20 seeds, 3 budgets)

| budget | method | mean cost | delta vs static_swap | wins/losses | p | families used |
|---|---|---:|---:|---:|---:|---|
| 1.00E | static_swap | 0.600535 | +0.000000 | 0/0 | 1 | - |
| 1.00E | learn_insert | 0.599166 | -0.001369 | 53/21 | 6.59e-06 | - |
| 1.00E | learn_swap | 0.600296 | -0.000238 | 42/29 | 0.0202 | - |
| 1.00E | random_insert | 0.599547 | -0.000987 | 57/17 | 3.67e-07 | - |
| 1.00E | learn_auto | 0.599166 | -0.001369 | 53/21 | 6.59e-06 | [2] |
| 0.50E | static_swap | 0.609820 | +0.000000 | 0/0 | 1 | - |
| 0.50E | learn_insert | 0.608105 | -0.001714 | 67/13 | 1.23e-09 | - |
| 0.50E | learn_swap | 0.609905 | +0.000085 | 44/35 | 0.228 | - |
| 0.50E | random_insert | 0.608985 | -0.000835 | 51/29 | 7.44e-05 | - |
| 0.50E | learn_auto | 0.608105 | -0.001714 | 67/13 | 1.23e-09 | [2] |
| 0.25E | static_swap | 0.619561 | +0.000000 | 0/0 | 1 | - |
| 0.25E | learn_insert | 0.617940 | -0.001621 | 65/15 | 8.88e-09 | - |
| 0.25E | learn_swap | 0.619331 | -0.000230 | 43/37 | 0.55 | - |
| 0.25E | random_insert | 0.618478 | -0.001083 | 50/29 | 0.00112 | - |
| 0.25E | learn_auto | 0.617940 | -0.001621 | 65/15 | 8.88e-09 | [2] |

## modern 1.00E learn_auto vs learn_insert: `learn_auto` vs `learn_insert`

- pairs=80 mean_base=0.599166 mean_var=0.599166 delta=+0.000000 median=+0.000000 wins/losses/ties=0/0/80 wilcoxon_p=1

## modern 1.00E learn_auto vs learn_swap: `learn_auto` vs `learn_swap`

- pairs=80 mean_base=0.600296 mean_var=0.599166 delta=-0.001131 median=-0.000267 wins/losses/ties=49/28/3 wilcoxon_p=0.0002209

## modern 0.50E learn_auto vs learn_insert: `learn_auto` vs `learn_insert`

- pairs=80 mean_base=0.608105 mean_var=0.608105 delta=+0.000000 median=+0.000000 wins/losses/ties=0/0/80 wilcoxon_p=1

## modern 0.50E learn_auto vs learn_swap: `learn_auto` vs `learn_swap`

- pairs=80 mean_base=0.609905 mean_var=0.608105 delta=-0.001799 median=-0.000971 wins/losses/ties=63/17/0 wilcoxon_p=1.337e-08

## modern 0.25E learn_auto vs learn_insert: `learn_auto` vs `learn_insert`

- pairs=80 mean_base=0.617940 mean_var=0.617940 delta=+0.000000 median=+0.000000 wins/losses/ties=0/0/80 wilcoxon_p=1

## modern 0.25E learn_auto vs learn_swap: `learn_auto` vs `learn_swap`

- pairs=80 mean_base=0.619331 mean_var=0.617940 delta=-0.001391 median=-0.001113 wins/losses/ties=55/25/0 wilcoxon_p=9.039e-06

## Synthetic large n500/n1000 (200k stress budget, 4 seeds)

| instance | method | mean cost | delta vs static_swap | families used |
|---|---|---:|---:|---|
| n500 | static_swap | 0.621427 | +0.000000 | - |
| n500 | learn_swap_only | 0.615559 | -0.005868 | - |
| n500 | learn_insert | 0.623280 | +0.001853 | - |
| n500 | learn_auto | 0.615559 | -0.005868 | [1] |
| n1000 | static_swap | 0.640920 | +0.000000 | - |
| n1000 | learn_swap_only | 0.636884 | -0.004036 | - |
| n1000 | learn_insert | 0.644133 | +0.003213 | - |
| n1000 | learn_auto | 0.636884 | -0.004036 | [1] |

# 3. Route B fixed-outline (util 0.5/0.6/0.7/0.8)

| util | method | n | cost | ws (%) | feasible | overflow |
|---|---|---:|---:|---:|---:|---:|
| 0.50 | learn_insert | 110 | 0.3928 | 15.40 | 99.1% | 0.0000 |
| 0.50 | static_swap | 110 | 0.3929 | 15.45 | 99.1% | 0.0000 |
| 0.60 | learn_insert | 110 | 0.3906 | 14.83 | 100.0% | 0.0000 |
| 0.60 | static_swap | 110 | 0.3909 | 15.28 | 100.0% | 0.0000 |
| 0.70 | learn_insert | 110 | 0.3912 | 15.04 | 100.0% | 0.0000 |
| 0.70 | static_swap | 110 | 0.3912 | 15.32 | 100.0% | 0.0000 |
| 0.80 | learn_insert | 110 | 0.3851 | 14.53 | 100.0% | 0.0000 |
| 0.80 | static_swap | 110 | 0.3860 | 15.14 | 100.0% | 0.0000 |

- util=0.50: paired n=110 delta=-0.000119 wins/losses=33/28 p=0.711; feasible static=99.1% learn=99.1%
- util=0.60: paired n=110 delta=-0.000291 wins/losses=40/24 p=0.172; feasible static=100.0% learn=100.0%
- util=0.70: paired n=110 delta=-0.000053 wins/losses=29/34 p=0.431; feasible static=100.0% learn=100.0%
- util=0.80: paired n=110 delta=-0.000882 wins/losses=31/30 p=0.782; feasible static=100.0% learn=100.0%

# 4. Real large design ariane_x4 (532 hard macros, zero-shot)

| budget | method | n | mean cost | delta vs static_swap | wins/losses | p | families used | time(s) |
|---|---|---:|---:|---:|---:|---:|---|---:|
| 1.00E | static_swap | 10 | 0.597046 | +0.000000 | 0/0 | 1 | - | 477.7 |
| 1.00E | learn_insert | 10 | 0.596696 | -0.000350 | 7/3 | 0.232 | [2] | 526.0 |
| 1.00E | learn_swap | 10 | 0.596710 | -0.000336 | 8/2 | 0.0137 | [1] | 546.3 |
| 1.00E | learn_auto | 10 | 0.596696 | -0.000350 | 7/3 | 0.232 | [2] | 586.7 |
| 0.25E | static_swap | 10 | 0.616766 | +0.000000 | 0/0 | 1 | - | 132.6 |
| 0.25E | learn_insert | 10 | 0.617973 | +0.001207 | 1/9 | 0.0195 | [2] | 220.5 |
| 0.25E | learn_swap | 10 | 0.612058 | -0.004708 | 10/0 | 0.00195 | [1] | 160.2 |
| 0.25E | learn_auto | 10 | 0.612058 | -0.004708 | 10/0 | 0.00195 | [1] | 127.2 |


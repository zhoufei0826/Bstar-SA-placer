# Route B screening on n200/n300 (seeds 1-4; `ranker_model_small.txt`, zero-shot by instance)

`static_swap` reference (main table, same seeds): 0.664602

| variant | mean cost | delta vs `static_swap` | wins | p |
|---|---:|---:|---:|---:|
| learn insert top100 | 0.665407 | +0.000805 | 1/8 | 0.148 |
| learn insert top30 (default) | 0.666362 | +0.001761 | 1/8 | 0.0391 |
| random insert top100 | 0.665303 | +0.000701 | 2/8 | 0.383 |
| guided insert top100 | 0.665594 | +0.000993 | 2/8 | 0.109 |
| online insert top100 (linear logistic SGD) | 0.666286 | +0.001685 | 2/8 | 0.109 |
| learn f1 (swap only) | 0.665683 | +0.001082 | 2/8 | 0.0391 |
| learn f3 (swap + insert) | 0.665240 | +0.000638 | 3/8 | 0.312 |
| learn f5 (swap + swap+rotate) | 0.664637 | +0.000036 | 3/8 | 0.945 |
| learn f7 (swap + insert + swap+rotate) | 0.665586 | +0.000985 | 3/8 | 0.25 |
| learn swap-only, rankFrac=0.25 | 0.665635 | +0.001034 | 3/8 | 0.109 |
| learn insert top200 (n200 only) | 0.680898 | +0.000749 | 0/4 | 0.125 |
| learn insert top1000 (n200 only) | 0.680898 | +0.000749 | 0/4 | 0.125 |

- insert-ranked, rankFrac 0.25 vs 0.50: 8/8 runs identical
- f3-ranked, rankFrac 0.25 vs 0.50: 1/8 runs identical

## Eval-to-target (post traces, n200/n300 seeds 1-4; `learn_insert` = archived main12 runs)

| instance | seed | static final | learn final | learn - static | static evals | learn evals to static final | speedup | AUC static | AUC learn |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| n200 | 1 | 0.681258 | 0.682752 | +0.001494 | 193122 |  |  | 1635 | 1332 |
| n200 | 2 | 0.678497 | 0.673968 | -0.004529 | 198375 | 86096 | 2.30x | 671 | 1180 |
| n200 | 3 | 0.680705 | 0.682337 | +0.001631 | 194385 |  |  | 1164 | 754 |
| n200 | 4 | 0.680133 | 0.681543 | +0.001409 | 195149 |  |  | 1471 | 828 |
| n300 | 1 | 0.650914 | 0.651208 | +0.000294 | 279507 |  |  | 1883 | 1291 |
| n300 | 2 | 0.652308 | 0.657279 | +0.004971 | 277557 |  |  | 2856 | 1572 |
| n300 | 3 | 0.648248 | 0.648784 | +0.000536 | 276157 |  |  | 1864 | 1260 |
| n300 | 4 | 0.644749 | 0.645382 | +0.000633 | 277559 |  |  | 1565 | 1403 |

- learned run ends below the static final cost in 1/8 pairs; it reaches the static final cost within the post budget in 1/8
- mean speedup among reached pairs: 2.30x
- mean gain AUC: n200 [1235.0, 1024.0], n300 [2042.0, 1381.0] (static, learn)

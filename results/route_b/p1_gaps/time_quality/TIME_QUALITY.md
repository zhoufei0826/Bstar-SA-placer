# Route B time-quality / overhead analysis

## Modern designs: wall-clock vs quality (20 seeds, 1.0E)

| method | mean cost | mean time (s) | time / static |
|---|---:|---:|---:|
| static_swap | 0.597478 | 69.3 | 1.00x |
| learn_insert | 0.596816 | 80.2 | 1.16x |
| learn_swap | 0.597571 | 82.0 | 1.18x |
| random_insert | 0.597227 | 79.0 | 1.14x |

## Post-compaction quality curves

![time-quality](time_quality_modern.png)

Curves average the 4 modern designs × 20 seeds; x is fraction of the post-compaction evaluation budget (0.4E).

## Eval-to-target on modern traces (20 seeds)

- reached static final cost: 69%
- mean speedup among reached: 2.16x

## Refresh-interval sensitivity: n200/n300 (4 seeds)

| refresh_min | cost | delta vs refresh=1 | time (s) | time vs refresh=1 |
|---:|---:|---:|---:|---:|
| 1 | 0.759236 | +0.000000 | 38.5 | 1.00x |
| 10 | 0.759236 | +0.000000 | 38.3 | 0.99x |
| 50 | 0.759496 | +0.000260 | 37.4 | 0.97x |
| 100 | 0.759731 | +0.000495 | 36.6 | 0.95x |
| 1000 | 0.760667 | +0.001431 | 28.1 | 0.73x |

## Refresh-interval sensitivity: modern (4 designs x 3 seeds)

| refresh_min | cost | delta vs refresh=1 | time (s) | time vs refresh=1 |
|---:|---:|---:|---:|---:|
| 1 | 0.597219 | +0.000000 | 68.9 | 1.00x |
| 10 | 0.597219 | +0.000000 | 68.0 | 0.99x |
| 50 | 0.596993 | -0.000225 | 68.0 | 0.99x |
| 100 | 0.597312 | +0.000094 | 63.4 | 0.92x |
| 1000 | 0.597390 | +0.000172 | 56.1 | 0.82x |


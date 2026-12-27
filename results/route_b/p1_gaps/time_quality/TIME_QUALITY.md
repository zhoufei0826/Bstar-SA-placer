# Route B time-quality / overhead analysis

## Modern designs: wall-clock vs quality (20 seeds, 1.0E)

| method | mean cost | mean time (s) | time / static |
|---|---:|---:|---:|
| static_swap | 0.600535 | 223.6 | 1.00x |
| learn_insert | 0.599166 | 271.2 | 1.21x |
| learn_swap | 0.600296 | 234.0 | 1.05x |
| random_insert | 0.599547 | 239.2 | 1.07x |

## Post-compaction quality curves

![time-quality](time_quality_modern.png)

Curves average the 4 modern designs × 20 seeds; x is fraction of the post-compaction evaluation budget (0.4E).

## Eval-to-target on modern traces (20 seeds)

- reached static final cost: 74%
- mean speedup among reached: 3.08x

## Refresh-interval sensitivity: n200/n300 (4 seeds)

| refresh_min | cost | delta vs refresh=1 | time (s) | time vs refresh=1 |
|---:|---:|---:|---:|---:|
| 1 | 0.665407 | +0.000000 | 97.4 | 1.00x |
| 10 | 0.665407 | +0.000000 | 97.8 | 1.00x |
| 50 | 0.665407 | +0.000000 | 96.8 | 0.99x |
| 100 | 0.665434 | +0.000027 | 91.7 | 0.94x |
| 1000 | 0.666151 | +0.000744 | 73.1 | 0.75x |

## Refresh-interval sensitivity: modern (4 designs x 3 seeds)

| refresh_min | cost | delta vs refresh=1 | time (s) | time vs refresh=1 |
|---:|---:|---:|---:|---:|
| 1 | 0.599513 | +0.000000 | 174.5 | 1.00x |
| 10 | 0.599337 | -0.000175 | 175.0 | 1.00x |
| 50 | 0.599571 | +0.000059 | 174.6 | 1.00x |
| 100 | 0.599736 | +0.000224 | 156.4 | 0.90x |
| 1000 | 0.599988 | +0.000475 | 139.7 | 0.80x |


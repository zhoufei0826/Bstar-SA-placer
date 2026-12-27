# Route B analysis (results/route_b/large)

Baseline: `static_swap`

## learn_insert

- pairs=8 mean_cost=0.633707 delta_vs_base=+0.002533 wins/losses=0/8 wilcoxon_p=0.007812
- mean post_gain=0.01493 post_evals=80000 time_ms=177195

| instance | n | base | variant | delta | wins | losses | p |
|---|---:|---:|---:|---:|---:|---:|---:|
| n1000 | 4 | 0.640920 | 0.644133 | +0.003214 | 0 | 4 | 0.125 (Holm 0.25) |
| n500 | 4 | 0.621427 | 0.623280 | +0.001853 | 0 | 4 | 0.125 (Holm 0.25) |

## learn_swap_only

- pairs=8 mean_cost=0.626221 delta_vs_base=-0.004952 wins/losses=8/0 wilcoxon_p=0.007812
- mean post_gain=0.02242 post_evals=80000 time_ms=164738

| instance | n | base | variant | delta | wins | losses | p |
|---|---:|---:|---:|---:|---:|---:|---:|
| n1000 | 4 | 0.640920 | 0.636884 | -0.004036 | 4 | 0 | 0.125 (Holm 0.25) |
| n500 | 4 | 0.621427 | 0.615559 | -0.005868 | 4 | 0 | 0.125 (Holm 0.25) |

## Summary

| variant | mean cost | delta | wins | losses | p |
|---|---:|---:|---:|---:|---:|
| learn_insert | 0.633707 | +0.002533 | 0 | 8 | 0.00781 |
| learn_swap_only | 0.626221 | -0.004952 | 8 | 0 | 0.00781 |

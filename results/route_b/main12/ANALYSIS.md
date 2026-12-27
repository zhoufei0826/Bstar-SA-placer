# Route B analysis (/mnt/d/zcode-workspace/EDA/Bstar-SA-placer/results/a0fix/route_b/main12_base)

Baseline: `static_swap`

## learn_insert

- pairs=132 mean_cost=0.751731 delta_vs_base=-0.000290 wins/losses=35/17 wilcoxon_p=0.07576
- mean post_gain=0.00377 post_evals=58248 time_ms=26637

| instance | n | base | variant | delta | wins | losses | p |
|---|---:|---:|---:|---:|---:|---:|---:|
| ami33 | 12 | 0.775271 | 0.774466 | -0.000804 | 6 | 0 | 0.0277 (Holm 0.305) |
| ami49 | 12 | 0.684234 | 0.684020 | -0.000214 | 3 | 0 | 0.109 (Holm 1) |
| apte | 12 | 0.820890 | 0.820680 | -0.000211 | 1 | 0 | 0.317 (Holm 1) |
| hp | 12 | 0.798634 | 0.798113 | -0.000521 | 2 | 0 | 0.18 (Holm 1) |
| n10 | 12 | 0.811700 | 0.811901 | +0.000201 | 0 | 1 | 0.317 (Holm 1) |
| n100 | 12 | 0.715518 | 0.715126 | -0.000391 | 9 | 2 | 0.213 (Holm 1) |
| n200 | 12 | 0.681067 | 0.680694 | -0.000373 | 7 | 5 | 0.91 (Holm 1) |
| n30 | 12 | 0.781744 | 0.781744 | +0.000000 | 0 | 0 | 1 (Holm 1) |
| n300 | 12 | 0.652500 | 0.653741 | +0.001241 | 3 | 9 | 0.129 (Holm 1) |
| n50 | 12 | 0.728210 | 0.727915 | -0.000294 | 2 | 0 | 0.18 (Holm 1) |
| xerox | 12 | 0.822458 | 0.820636 | -0.001822 | 2 | 0 | 0.18 (Holm 1) |

## Summary

| variant | mean cost | delta | wins | losses | p |
|---|---:|---:|---:|---:|---:|
| learn_insert | 0.751731 | -0.000290 | 35 | 17 | 0.0758 |

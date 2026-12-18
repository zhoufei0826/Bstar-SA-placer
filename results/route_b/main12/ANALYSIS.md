# Route B analysis (results/route_b/main12)

Baseline: `static_swap`

## learn_insert

- pairs=132 mean_cost=0.769514 delta_vs_base=-0.000775 wins/losses=39/13 wilcoxon_p=0.0001215
- mean post_gain=0.00523 post_evals=nan time_ms=nan

| instance | n | base | variant | delta | wins | losses | p |
|---|---:|---:|---:|---:|---:|---:|---:|
| ami33 | 12 | 0.775271 | 0.773953 | -0.001318 | 6 | 0 | 0.0312 (Holm 0.312) |
| ami49 | 12 | 0.684234 | 0.684020 | -0.000214 | 3 | 0 | 0.25 (Holm 1) |
| apte | 12 | 0.820890 | 0.820680 | -0.000211 | 1 | 0 | 1 (Holm 1) |
| hp | 12 | 0.798634 | 0.798113 | -0.000521 | 2 | 0 | 0.5 (Holm 1) |
| n10 | 12 | 0.811700 | 0.811901 | +0.000201 | 0 | 1 | 1 (Holm 1) |
| n100 | 12 | 0.718412 | 0.717386 | -0.001026 | 8 | 2 | 0.00977 (Holm 0.107) |
| n200 | 12 | 0.764709 | 0.762591 | -0.002118 | 8 | 4 | 0.151 (Holm 1) |
| n30 | 12 | 0.781744 | 0.781744 | +0.000000 | 0 | 0 | 1 (Holm 1) |
| n300 | 12 | 0.759471 | 0.758067 | -0.001404 | 6 | 6 | 0.339 (Holm 1) |
| n50 | 12 | 0.735654 | 0.735564 | -0.000090 | 3 | 0 | 0.25 (Holm 1) |
| xerox | 12 | 0.822458 | 0.820636 | -0.001822 | 2 | 0 | 0.5 (Holm 1) |

## static_trace

- pairs=8 mean_cost=0.762957 delta_vs_base=+0.000000 wins/losses=0/0 wilcoxon_p=1
- mean post_gain=0.01249 post_evals=nan time_ms=nan

| instance | n | base | variant | delta | wins | losses | p |
|---|---:|---:|---:|---:|---:|---:|---:|
| n200 | 4 | 0.764780 | 0.764780 | +0.000000 | 0 | 0 | 1 (Holm 1) |
| n300 | 4 | 0.761133 | 0.761133 | +0.000000 | 0 | 0 | 1 (Holm 1) |

## Summary

| variant | mean cost | delta | wins | losses | p |
|---|---:|---:|---:|---:|---:|
| learn_insert | 0.769514 | -0.000775 | 39 | 13 | 0.000121 |
| static_trace | 0.762957 | +0.000000 | 0 | 0 | 1 |

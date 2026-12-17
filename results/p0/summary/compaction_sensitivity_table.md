# Compaction sensitivity (static SA, 20 seeds, 11 instances)

- no-compaction reference mean cost: 0.7737

| config | post_frac | swap_frac | post_mode | cost | Δ vs none | post_evals | post_gain |
|---|---:|---:|---|---:|---:|---:|---:|
| none | - | - | none | 0.7737 | +0.00000 | 0 | 0.00000 |
| pf10 | 0.1 | 1.0 | systematic | 0.7705 | -0.00321 | 17351 | 0.00321 |
| pf20 | 0.2 | 1.0 | systematic | 0.7700 | -0.00380 | 31126 | 0.00380 |
| pf30 | 0.3 | 1.0 | systematic | 0.7696 | -0.00413 | 44270 | 0.00413 |
| pf40 | 0.4 | 1.0 | systematic | 0.7695 | -0.00429 | 56394 | 0.00429 |
| pf60 | 0.6 | 1.0 | systematic | 0.7691 | -0.00460 | 78933 | 0.00460 |
| sf00 | 0.4 | 0.0 | systematic | 0.7711 | -0.00269 | 55243 | 0.00269 |
| sf25 | 0.4 | 0.25 | systematic | 0.7698 | -0.00400 | 56394 | 0.00400 |
| sf50 | 0.4 | 0.5 | systematic | 0.7695 | -0.00422 | 56394 | 0.00422 |
| sf75 | 0.4 | 0.75 | systematic | 0.7694 | -0.00430 | 56394 | 0.00430 |
| rg40 | 0.4 | - | random-greedy | 0.7695 | -0.00429 | 98327 | 0.00429 |

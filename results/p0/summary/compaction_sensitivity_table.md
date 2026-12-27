# Compaction sensitivity (static SA, 20 seeds, 11 instances)

- no-compaction reference mean cost: 0.7545

| config | post_frac | swap_frac | post_mode | cost | Δ vs none | post_evals | post_gain |
|---|---:|---:|---|---:|---:|---:|---:|
| none | - | - | none | 0.7545 | +0.00000 | 0 | 0.00000 |
| pf10 | 0.1 | 1.0 | systematic | 0.7518 | -0.00270 | 17340 | 0.00270 |
| pf20 | 0.2 | 1.0 | systematic | 0.7514 | -0.00312 | 31146 | 0.00312 |
| pf30 | 0.3 | 1.0 | systematic | 0.7512 | -0.00329 | 44138 | 0.00329 |
| pf40 | 0.4 | 1.0 | systematic | 0.7511 | -0.00340 | 56105 | 0.00340 |
| pf60 | 0.6 | 1.0 | systematic | 0.7510 | -0.00351 | 78718 | 0.00351 |
| sf00 | 0.4 | 0.0 | systematic | 0.7528 | -0.00173 | 55379 | 0.00173 |
| sf25 | 0.4 | 0.25 | systematic | 0.7515 | -0.00299 | 56105 | 0.00299 |
| sf50 | 0.4 | 0.5 | systematic | 0.7513 | -0.00326 | 56105 | 0.00326 |
| sf75 | 0.4 | 0.75 | systematic | 0.7512 | -0.00334 | 56105 | 0.00334 |
| rg40 | 0.4 | - | random-greedy | 0.7513 | -0.00323 | 98327 | 0.00323 |

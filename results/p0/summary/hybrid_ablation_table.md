# Hybrid component ablation (30 seeds, 11 instances)

| config | mean cost | ws (%) | HPWL | Δ vs static_ref | Δ vs adaptive_best2 |
|---|---:|---:|---:|---:|---:|
| static_ref | 0.7545 | 6.53 | 359124 | +0.00000 | -0.00161 |
| hybrid | 0.7553 | 6.64 | 357795 | +0.00073 | -0.00089 |
| late | 0.7556 | 6.67 | 358036 | +0.00103 | -0.00058 |
| prior | 0.7559 | 6.72 | 357199 | +0.00137 | -0.00024 |
| late_prior | 0.7561 | 6.78 | 357409 | +0.00158 | -0.00003 |
| adaptive_best2 | 0.7561 | 6.87 | 357614 | +0.00161 | +0.00000 |
| prior_band | 0.7562 | 6.76 | 358193 | +0.00167 | +0.00006 |

Friedman chi2=4.987, p=5.455e-01, CD=2.716

| rank | config | mean rank | mean cost |
|---:|---|---:|---:|
| 1 | static_ref | 2.91 | 0.7545 |
| 2 | hybrid | 3.55 | 0.7553 |
| 3 | late | 4.00 | 0.7556 |
| 4 | prior | 4.09 | 0.7559 |
| 5 | late_prior | 4.45 | 0.7561 |
| 6 | prior_band | 4.45 | 0.7562 |
| 7 | adaptive_best2 | 4.55 | 0.7561 |

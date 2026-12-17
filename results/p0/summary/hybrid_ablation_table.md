# Hybrid component ablation (30 seeds, 11 instances)

| config | mean cost | ws (%) | HPWL | Δ vs static_ref | Δ vs adaptive_best2 |
|---|---:|---:|---:|---:|---:|
| static_ref | 0.7737 | 7.27 | 474223 | +0.00000 | -0.00198 |
| hybrid | 0.7745 | 7.42 | 471239 | +0.00083 | -0.00115 |
| prior_band | 0.7747 | 7.45 | 472091 | +0.00099 | -0.00099 |
| late | 0.7753 | 7.46 | 474100 | +0.00157 | -0.00041 |
| late_prior | 0.7753 | 7.53 | 473244 | +0.00162 | -0.00036 |
| prior | 0.7755 | 7.43 | 473889 | +0.00183 | -0.00015 |
| adaptive_best2 | 0.7757 | 7.66 | 472730 | +0.00198 | +0.00000 |

Friedman chi2=7.831, p=2.507e-01, CD=2.716

| rank | config | mean rank | mean cost |
|---:|---|---:|---:|
| 1 | static_ref | 2.64 | 0.7737 |
| 2 | prior_band | 3.45 | 0.7747 |
| 3 | hybrid | 3.91 | 0.7745 |
| 4 | late_prior | 4.27 | 0.7753 |
| 5 | late | 4.45 | 0.7753 |
| 6 | prior | 4.45 | 0.7755 |
| 7 | adaptive_best2 | 4.82 | 0.7757 |

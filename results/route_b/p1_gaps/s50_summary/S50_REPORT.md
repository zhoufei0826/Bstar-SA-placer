# 50-seed key-pair confirmation (Route B)

Seeds 1-30 are the existing clean/main30/modern results; seeds 31-50 are new (`p1_gaps/s50_main`, `p1_gaps/s50_modern`). For 11-instance seeds 31-50, both clean fold models never saw the seed; fold A (`ranker_seed1_15.txt`) is used consistently.

## 11 instances (MCNC + GSRC), 50 seeds

| comparison | n | mean diff | 95% CI | wins/losses/ties | p | dz | rank-biserial | Holm-sig inst |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| learn_insert vs static_swap | 550 | -0.000577 | [-0.000796, -0.000358] | 142/62/346 | 1.35e-08 | -0.220 | -0.459 | 4 |
| random_insert vs static_swap | 550 | -0.000326 | [-0.000556, -0.000097] | 130/67/353 | 1.22e-05 | -0.119 | -0.359 | 2 |
| learn_insert vs random_insert | 550 | -0.000251 | [-0.000444, -0.000057] | 91/64/395 | 0.0304 | -0.108 | -0.200 | 0 |
| hybrid_swap vs static_swap | 550 | -0.000177 | [-0.001461, +0.001107] | 273/255/22 | 0.921 | -0.012 | -0.005 | 0 |
| learn_insert vs hybrid_swap | 550 | -0.000400 | [-0.001688, +0.000888] | 269/262/19 | 0.341 | -0.026 | -0.048 | 0 |

| method | mean cost |
|---|---:|
| static_swap | 0.769717 |
| hybrid_swap | 0.769540 |
| random_insert | 0.769390 |
| learn_insert | 0.769140 |

## Modern designs (ariane, blackparrot, mempool, nvdla), 50 seeds

| comparison | n | mean diff | 95% CI | wins/losses/ties | p | dz | rank-biserial | Holm-sig inst |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| learn_insert vs static_swap | 200 | -0.000554 | [-0.000725, -0.000382] | 116/68/16 | 1.28e-07 | -0.447 | -0.449 | 2 |
| random_insert vs static_swap | 200 | -0.000346 | [-0.000518, -0.000174] | 104/76/20 | 0.000253 | -0.279 | -0.314 | 2 |
| learn_insert vs random_insert | 200 | -0.000208 | [-0.000379, -0.000036] | 101/64/35 | 0.00163 | -0.168 | -0.283 | 1 |
| hybrid_swap vs static_swap | 200 | +0.000542 | [-0.000811, +0.001896] | 91/109/0 | 0.515 | +0.056 | +0.053 | 0 |
| learn_insert vs hybrid_swap | 200 | -0.001096 | [-0.002449, +0.000256] | 112/88/0 | 0.097 | -0.112 | -0.135 | 0 |

| method | mean cost |
|---|---:|
| static_swap | 0.596158 |
| hybrid_swap | 0.596700 |
| random_insert | 0.595812 |
| learn_insert | 0.595604 |


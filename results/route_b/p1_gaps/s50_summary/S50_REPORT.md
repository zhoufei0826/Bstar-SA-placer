# 50-seed key-pair confirmation (Route B)

Seeds 1-30 are the existing clean/main30/modern results; seeds 31-50 are new (`p1_gaps/s50_main`, `p1_gaps/s50_modern`). For 11-instance seeds 31-50, both clean fold models never saw the seed; fold A (`ranker_seed1_15.txt`) is used consistently.

## 11 instances (MCNC + GSRC), 50 seeds

| comparison | n | mean diff | 95% CI | wins/losses/ties | p | dz | rank-biserial | Holm-sig inst |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| learn_insert vs static_swap | 550 | -0.000147 | [-0.000308, +0.000014] | 112/82/356 | 0.0486 | -0.076 | -0.163 | 0 |
| random_insert vs static_swap | 550 | -0.000093 | [-0.000283, +0.000097] | 109/83/358 | 0.0813 | -0.041 | -0.145 | 0 |
| learn_insert vs random_insert | 550 | -0.000054 | [-0.000218, +0.000110] | 73/80/397 | 0.539 | -0.028 | +0.057 | 0 |
| hybrid_swap vs static_swap | 550 | -0.000047 | [-0.001308, +0.001215] | 264/264/22 | 0.906 | -0.003 | +0.006 | 0 |
| learn_insert vs hybrid_swap | 550 | -0.000100 | [-0.001361, +0.001160] | 262/269/19 | 0.775 | -0.007 | -0.014 | 0 |

| method | mean cost |
|---|---:|
| static_swap | 0.751389 |
| hybrid_swap | 0.751342 |
| random_insert | 0.751296 |
| learn_insert | 0.751242 |

## Modern designs (ariane, blackparrot, mempool, nvdla), 50 seeds

| comparison | n | mean diff | 95% CI | wins/losses/ties | p | dz | rank-biserial | Holm-sig inst |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| learn_insert vs static_swap | 200 | -0.000973 | [-0.001327, -0.000619] | 135/54/11 | 4.32e-13 | -0.381 | -0.608 | 3 |
| random_insert vs static_swap | 200 | -0.000734 | [-0.000981, -0.000488] | 136/52/12 | 2.29e-12 | -0.412 | -0.590 | 4 |
| learn_insert vs random_insert | 200 | -0.000239 | [-0.000501, +0.000024] | 111/69/20 | 0.00203 | -0.126 | -0.265 | 1 |
| hybrid_swap vs static_swap | 200 | +0.000507 | [-0.001054, +0.002068] | 93/107/0 | 0.605 | +0.045 | +0.042 | 0 |
| learn_insert vs hybrid_swap | 200 | -0.001480 | [-0.003034, +0.000074] | 120/80/0 | 0.0463 | -0.132 | -0.162 | 0 |

| method | mean cost |
|---|---:|
| static_swap | 0.600245 |
| hybrid_swap | 0.600752 |
| random_insert | 0.599511 |
| learn_insert | 0.599272 |


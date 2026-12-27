# Eval-to-target on modern designs (post-compaction traces, seeds 1-20)

| variant | instance | n | reached | mean static final | mean learn final | mean speedup | AUC static | AUC learn |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| learn_insert | ariane | 20 | 55% | 0.6291 | 0.6274 | 4.89× | 398 | 566 |
| learn_insert | blackparrot | 20 | 85% | 0.5805 | 0.5789 | 3.83× | 809 | 1031 |
| learn_insert | mempool | 20 | 85% | 0.5765 | 0.5742 | 2.46× | 2251 | 2375 |
| learn_insert | nvdla | 20 | 70% | 0.6160 | 0.6161 | 1.48× | 274 | 236 |
| learn_insert | ALL | 80 | 74% | 0.6005 | 0.5992 | 3.08× | 933 | 1052 |
| learn_swap | ariane | 20 | 55% | 0.6291 | 0.6291 | 3.32× | 393 | 411 |
| learn_swap | blackparrot | 20 | 70% | 0.5805 | 0.5799 | 3.08× | 809 | 910 |
| learn_swap | mempool | 20 | 55% | 0.5765 | 0.5762 | 4.54× | 2251 | 2460 |
| learn_swap | nvdla | 20 | 75% | 0.6160 | 0.6160 | 3.67× | 262 | 277 |
| learn_swap | ALL | 80 | 64% | 0.6005 | 0.6003 | 3.62× | 929 | 1014 |
| random_insert | ariane | 20 | 65% | 0.6291 | 0.6278 | 2.70× | 399 | 511 |
| random_insert | blackparrot | 20 | 85% | 0.5805 | 0.5792 | 2.60× | 809 | 926 |
| random_insert | mempool | 20 | 85% | 0.5765 | 0.5755 | 2.04× | 2251 | 1990 |
| random_insert | nvdla | 20 | 80% | 0.6160 | 0.6157 | 1.40× | 280 | 275 |
| random_insert | ALL | 80 | 79% | 0.6005 | 0.5995 | 2.17× | 935 | 926 |

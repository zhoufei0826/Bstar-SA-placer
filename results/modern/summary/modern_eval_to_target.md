# Eval-to-target on modern designs (post-compaction traces, seeds 1-20)

| variant | instance | n | reached | mean static final | mean learn final | mean speedup | AUC static | AUC learn |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| learn_insert | ariane | 20 | 60% | 0.6074 | 0.6072 | 3.18× | 227 | 226 |
| learn_insert | blackparrot | 20 | 75% | 0.5927 | 0.5916 | 2.39× | 1050 | 1103 |
| learn_insert | mempool | 20 | 75% | 0.5997 | 0.5984 | 1.79× | 1919 | 1822 |
| learn_insert | nvdla | 20 | 65% | 0.5902 | 0.5901 | 1.38× | 176 | 159 |
| learn_insert | ALL | 80 | 69% | 0.5975 | 0.5968 | 2.16× | 843 | 827 |
| learn_swap | ariane | 20 | 60% | 0.6074 | 0.6075 | 12.11× | 222 | 225 |
| learn_swap | blackparrot | 20 | 40% | 0.5927 | 0.5927 | 3.31× | 1050 | 1063 |
| learn_swap | mempool | 20 | 35% | 0.5997 | 0.5999 | 2.90× | 1919 | 2002 |
| learn_swap | nvdla | 20 | 70% | 0.5902 | 0.5902 | 4.63× | 161 | 161 |
| learn_swap | ALL | 80 | 51% | 0.5975 | 0.5976 | 6.26× | 838 | 863 |
| random_insert | ariane | 20 | 55% | 0.6074 | 0.6074 | 1.51× | 227 | 181 |
| random_insert | blackparrot | 20 | 55% | 0.5927 | 0.5925 | 2.13× | 1050 | 920 |
| random_insert | mempool | 20 | 75% | 0.5997 | 0.5989 | 1.54× | 1919 | 1603 |
| random_insert | nvdla | 20 | 70% | 0.5902 | 0.5901 | 1.23× | 181 | 158 |
| random_insert | ALL | 80 | 64% | 0.5975 | 0.5972 | 1.57× | 844 | 716 |

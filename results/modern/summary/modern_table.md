# Modern-design benchmark results (Ariane, BlackParrot, MemPool, NVDLA)

- instances: ariane, blackparrot, mempool, nvdla; seeds per cell: 20

## Per-instance mean cost

| method | ariane | blackparrot | mempool | nvdla | overall | ws (%) | HPWL | time (s) |
|---|---|---|---|---|---|---|---|---|
| Hybrid + swap comp. | 0.6015 | 0.5934 | 0.5985 | 0.5892 | 0.5956 | 4.87 | 5025923 | 81.8 |
| Static + swap comp. | 0.6074 | 0.5927 | 0.5997 | 0.5902 | 0.5975 | 5.07 | 4962916 | 85.7 |
| Static + insertion comp. | 0.6084 | 0.5968 | 0.6062 | 0.5912 | 0.6007 | 5.21 | 5270906 | 71.9 |
| Adaptive best2 | 0.6082 | 0.5996 | 0.6070 | 0.5922 | 0.6018 | 5.17 | 5389906 | 62.6 |
| Static-tuned SA | 0.6092 | 0.5987 | 0.6078 | 0.5917 | 0.6018 | 5.22 | 5388991 | 63.3 |
| Adaptive (official) | 0.6061 | 0.6053 | 0.6084 | 0.5951 | 0.6037 | 5.34 | 5569271 | 54.4 |
| Baseline SA | 0.6104 | 0.6060 | 0.6115 | 0.5922 | 0.6050 | 5.30 | 5654576 | 63.8 |
| Ablation (eps=0) | 0.6093 | 0.6051 | 0.6103 | 0.6036 | 0.6071 | 5.64 | 5646336 | 64.3 |
| Parquet-style fast-SA | 0.6228 | 0.6110 | 0.6221 | 0.5961 | 0.6130 | 6.87 | 5161227 | 67.5 |
| Sequence-Pair SA | 0.6279 | 0.6082 | 0.6164 | 0.6195 | 0.6180 | 7.06 | 5847669 | 76.8 |

## Friedman / Nemenyi

- chi2=31.255, p=2.677e-04, CD=6.773 (k=10, N=4)

| rank | method | mean rank | mean cost |
|---:|---|---:|---:|
| 1 | Hybrid + swap comp. | 1.25 | 0.5956 |
| 2 | Static + swap comp. | 2.00 | 0.5975 |
| 3 | Static + insertion comp. | 3.50 | 0.6007 |
| 4 | Static-tuned SA | 4.75 | 0.6018 |
| 5 | Adaptive best2 | 4.75 | 0.6018 |
| 6 | Adaptive (official) | 5.50 | 0.6037 |
| 7 | Baseline SA | 7.25 | 0.6050 |
| 8 | Ablation (eps=0) | 7.25 | 0.6071 |
| 9 | Parquet-style fast-SA | 9.25 | 0.6130 |
| 10 | Sequence-Pair SA | 9.50 | 0.6180 |

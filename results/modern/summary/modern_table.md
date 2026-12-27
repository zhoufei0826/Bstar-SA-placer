# Modern-design benchmark results (Ariane, BlackParrot, MemPool, NVDLA)

- instances: ariane, blackparrot, mempool, nvdla; seeds per cell: 20

## Per-instance mean cost

| method | ariane | blackparrot | mempool | nvdla | overall | ws (%) | HPWL | time (s) |
|---|---|---|---|---|---|---|---|---|
| Hybrid + swap comp. | 0.6262 | 0.5807 | 0.5780 | 0.6172 | 0.6005 | 8.20 | 2344046 | 164.7 |
| Static + swap comp. | 0.6291 | 0.5805 | 0.5765 | 0.6160 | 0.6005 | 8.24 | 2322292 | 169.7 |
| Static + insertion comp. | 0.6310 | 0.5832 | 0.5829 | 0.6173 | 0.6036 | 8.29 | 2646993 | 143.2 |
| Baseline SA | 0.6273 | 0.5883 | 0.5844 | 0.6169 | 0.6042 | 7.72 | 2931402 | 117.5 |
| Static-tuned SA | 0.6327 | 0.5852 | 0.5851 | 0.6183 | 0.6053 | 8.35 | 2756222 | 110.0 |
| Adaptive best2 | 0.6320 | 0.5883 | 0.5867 | 0.6226 | 0.6074 | 8.53 | 2792534 | 114.2 |
| Adaptive (official) | 0.6326 | 0.5908 | 0.5888 | 0.6184 | 0.6077 | 8.60 | 2818234 | 114.2 |
| Parquet-style fast-SA | 0.6366 | 0.5960 | 0.5876 | 0.6207 | 0.6102 | 9.16 | 2517279 | 121.9 |
| Ablation (eps=0) | 0.6447 | 0.5911 | 0.5976 | 0.6280 | 0.6154 | 9.56 | 2897880 | 114.4 |
| Sequence-Pair SA | 0.6748 | 0.5919 | 0.6082 | 0.6590 | 0.6335 | 12.02 | 3096407 | 153.0 |

## Friedman / Nemenyi

- chi2=32.455, p=1.661e-04, CD=6.773 (k=10, N=4)

| rank | method | mean rank | mean cost |
|---:|---|---:|---:|
| 1 | Static + swap comp. | 1.50 | 0.6005 |
| 2 | Hybrid + swap comp. | 2.00 | 0.6005 |
| 3 | Baseline SA | 3.25 | 0.6042 |
| 4 | Static + insertion comp. | 3.50 | 0.6036 |
| 5 | Static-tuned SA | 5.25 | 0.6053 |
| 6 | Adaptive best2 | 6.25 | 0.6074 |
| 7 | Adaptive (official) | 6.75 | 0.6077 |
| 8 | Parquet-style fast-SA | 8.00 | 0.6102 |
| 9 | Ablation (eps=0) | 8.75 | 0.6154 |
| 10 | Sequence-Pair SA | 9.75 | 0.6335 |

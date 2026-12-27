# 30-seed main table (11 instances)

- methods: 16, seeds: 30, instances: 11

## Overall mean cost

| method | mean cost | ws (%) | HPWL | Δ vs static_ref | Δ vs static_swap |
|---|---:|---:|---:|---:|---:|
| Static + swap comp. | 0.7511 | 6.39 | 351904 | -0.00344 | +0.00000 |
| Hybrid + swap comp. | 0.7517 | 6.52 | 350450 | -0.00281 | +0.00063 |
| Adaptive best2 + swap comp. | 0.7524 | 6.73 | 349736 | -0.00211 | +0.00133 |
| Static + insertion comp. | 0.7529 | 6.45 | 356561 | -0.00168 | +0.00175 |
| Hybrid + ins. comp. | 0.7532 | 6.58 | 354800 | -0.00133 | +0.00211 |
| Adaptive best2 + ins. comp. | 0.7542 | 6.80 | 354971 | -0.00038 | +0.00306 |
| Adaptive + restart | 0.7542 | 6.79 | 354243 | -0.00037 | +0.00307 |
| Static-tuned SA | 0.7545 | 6.53 | 359124 | +0.00000 | +0.00344 |
| Hybrid adaptive | 0.7553 | 6.64 | 357795 | +0.00073 | +0.00416 |
| Sequence-Pair SA | 0.7555 | 6.50 | 359882 | +0.00093 | +0.00437 |
| Baseline SA | 0.7557 | 6.44 | 361338 | +0.00113 | +0.00457 |
| Adaptive best2 | 0.7561 | 6.87 | 357614 | +0.00161 | +0.00505 |
| Adaptive + composite | 0.7572 | 6.85 | 357105 | +0.00267 | +0.00611 |
| Adaptive (official) | 0.7576 | 6.64 | 363058 | +0.00311 | +0.00655 |
| Ablation (eps=0) | 0.7618 | 7.09 | 369249 | +0.00729 | +0.01073 |
| Parquet-style fast-SA | 0.7627 | 7.51 | 361181 | +0.00814 | +0.01158 |

## Per-instance mean cost (selected)

| instance | Baseline SA | Static-tuned SA | Static + swap comp. | Hybrid + swap comp. | Adaptive (official) | Ablation (eps=0) | Parquet-style fast-SA | Sequence-Pair SA |
|---|---|---|---|---|---|---|---|---|
| apte | 0.8255 | 0.8249 | 0.8218 | 0.8240 | 0.8296 | 0.8260 | 0.8273 | 0.8226 |
| xerox | 0.8231 | 0.8283 | 0.8251 | 0.8207 | 0.8235 | 0.8208 | 0.8227 | 0.8336 |
| hp | 0.7991 | 0.8001 | 0.7924 | 0.7930 | 0.7999 | 0.7976 | 0.8140 | 0.8199 |
| ami33 | 0.7707 | 0.7706 | 0.7697 | 0.7731 | 0.7785 | 0.7846 | 0.7834 | 0.7686 |
| ami49 | 0.6863 | 0.6856 | 0.6847 | 0.6838 | 0.6852 | 0.6924 | 0.6969 | 0.6805 |
| n10 | 0.8095 | 0.8105 | 0.8085 | 0.8124 | 0.8126 | 0.8138 | 0.8139 | 0.8140 |
| n30 | 0.7868 | 0.7836 | 0.7833 | 0.7875 | 0.7894 | 0.7960 | 0.7930 | 0.7797 |
| n50 | 0.7323 | 0.7291 | 0.7286 | 0.7279 | 0.7328 | 0.7404 | 0.7409 | 0.7257 |
| n100 | 0.7205 | 0.7185 | 0.7160 | 0.7159 | 0.7228 | 0.7284 | 0.7270 | 0.7147 |
| n200 | 0.6916 | 0.6857 | 0.6792 | 0.6791 | 0.6916 | 0.7014 | 0.6966 | 0.6871 |
| n300 | 0.6669 | 0.6632 | 0.6528 | 0.6516 | 0.6682 | 0.6787 | 0.6737 | 0.6637 |

## Friedman / Nemenyi

- chi2=71.815, p=2.118e-09, CD=6.955 (k=16, N=11)

| rank | method | mean rank | mean cost |
|---:|---|---:|---:|
| 1 | Static + swap comp. | 4.05 | 0.7511 |
| 2 | Hybrid + swap comp. | 4.18 | 0.7517 |
| 3 | Hybrid + ins. comp. | 5.36 | 0.7532 |
| 4 | Static + insertion comp. | 5.50 | 0.7529 |
| 5 | Adaptive best2 + swap comp. | 5.55 | 0.7524 |
| 6 | Sequence-Pair SA | 7.09 | 0.7555 |
| 7 | Adaptive best2 + ins. comp. | 7.18 | 0.7542 |
| 8 | Static-tuned SA | 8.36 | 0.7545 |
| 9 | Baseline SA | 8.82 | 0.7557 |
| 10 | Adaptive + restart | 9.09 | 0.7542 |
| 11 | Hybrid adaptive | 9.45 | 0.7553 |
| 12 | Adaptive best2 | 11.09 | 0.7561 |
| 13 | Adaptive + composite | 11.27 | 0.7572 |
| 14 | Adaptive (official) | 12.09 | 0.7576 |
| 15 | Ablation (eps=0) | 13.00 | 0.7618 |
| 16 | Parquet-style fast-SA | 13.91 | 0.7627 |

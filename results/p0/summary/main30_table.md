# 30-seed main table (11 instances)

- methods: 16, seeds: 30, instances: 11

## Overall mean cost

| method | mean cost | ws (%) | HPWL | Δ vs static_ref | Δ vs static_swap |
|---|---:|---:|---:|---:|---:|
| Static + swap comp. | 0.7693 | 7.04 | 462453 | -0.00439 | +0.00000 |
| Hybrid + swap comp. | 0.7700 | 7.23 | 459139 | -0.00370 | +0.00069 |
| Adaptive best2 + swap comp. | 0.7706 | 7.41 | 459194 | -0.00311 | +0.00128 |
| Static + insertion comp. | 0.7715 | 7.16 | 469400 | -0.00220 | +0.00220 |
| Hybrid + ins. comp. | 0.7720 | 7.34 | 466070 | -0.00170 | +0.00269 |
| Adaptive best2 + ins. comp. | 0.7731 | 7.55 | 467885 | -0.00058 | +0.00381 |
| Adaptive + restart | 0.7736 | 7.53 | 470142 | -0.00008 | +0.00432 |
| Static-tuned SA | 0.7737 | 7.27 | 474223 | +0.00000 | +0.00439 |
| Hybrid adaptive | 0.7745 | 7.42 | 471239 | +0.00083 | +0.00522 |
| Baseline SA | 0.7752 | 7.30 | 477581 | +0.00148 | +0.00587 |
| Adaptive best2 | 0.7757 | 7.66 | 472730 | +0.00198 | +0.00637 |
| Sequence-Pair SA | 0.7762 | 7.28 | 483709 | +0.00251 | +0.00690 |
| Adaptive + composite | 0.7773 | 7.67 | 473944 | +0.00359 | +0.00798 |
| Adaptive (official) | 0.7779 | 7.50 | 480679 | +0.00424 | +0.00863 |
| Parquet-style fast-SA | 0.7827 | 8.43 | 474103 | +0.00897 | +0.01336 |
| Ablation (eps=0) | 0.7827 | 7.95 | 489854 | +0.00902 | +0.01341 |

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
| n50 | 0.7318 | 0.7338 | 0.7334 | 0.7337 | 0.7370 | 0.7423 | 0.7384 | 0.7276 |
| n100 | 0.7266 | 0.7218 | 0.7198 | 0.7205 | 0.7286 | 0.7380 | 0.7320 | 0.7189 |
| n200 | 0.7772 | 0.7717 | 0.7617 | 0.7601 | 0.7830 | 0.7977 | 0.7897 | 0.7752 |
| n300 | 0.7904 | 0.7799 | 0.7620 | 0.7614 | 0.7903 | 0.8008 | 0.7982 | 0.7977 |

## Friedman / Nemenyi

- chi2=73.592, p=1.016e-09, CD=6.955 (k=16, N=11)

| rank | method | mean rank | mean cost |
|---:|---|---:|---:|
| 1 | Static + swap comp. | 3.68 | 0.7693 |
| 2 | Hybrid + swap comp. | 4.55 | 0.7700 |
| 3 | Static + insertion comp. | 5.05 | 0.7715 |
| 4 | Adaptive best2 + swap comp. | 5.55 | 0.7706 |
| 5 | Hybrid + ins. comp. | 5.64 | 0.7720 |
| 6 | Adaptive best2 + ins. comp. | 7.45 | 0.7731 |
| 7 | Sequence-Pair SA | 7.45 | 0.7762 |
| 8 | Static-tuned SA | 7.91 | 0.7737 |
| 9 | Baseline SA | 8.27 | 0.7752 |
| 10 | Adaptive + restart | 8.82 | 0.7736 |
| 11 | Hybrid adaptive | 9.91 | 0.7745 |
| 12 | Adaptive best2 | 10.82 | 0.7757 |
| 13 | Adaptive (official) | 12.00 | 0.7779 |
| 14 | Adaptive + composite | 12.00 | 0.7773 |
| 15 | Ablation (eps=0) | 13.09 | 0.7827 |
| 16 | Parquet-style fast-SA | 13.82 | 0.7827 |

# Official external SOTA under the unified evaluation

Every external layout was produced by the **official tool** (versions and commands in `ENVIRONMENT.md` and the README section) and scored by `bin/floorplan.exe --eval-placement` exactly like our own runs (fixed outline: `HPWL/HPWL0 + 10*overflow`, die side `sqrt((1+util)*A0)`; free outline: `0.5*A/A0 + 0.5*HPWL/HPWL0`).  The external tools optimise their own objectives (HPWL / density / PPA proxies) inside the given die and do not share our evaluation budget, so only cost, legality and feasibility are compared here; runtime is reported separately.

> **Pre-fix data (2026-12-27).** This report was generated before the GSRC loader
> fix and is kept unchanged as a record. On n50/n100/n200/n300 all rows -- the
> external tools, the `ours` rows and the `--eval-placement` scoring -- used the
> inflated module sizes of the pre-fix loader, so the table is internally
> consistent but those four instances are not comparable with the corrected
> results elsewhere in `results/`. Labels below predate two corrections now in
> `analyze_official.py`: the fixed-outline row `our static_swap (30 seeds)` is
> the no-compaction `static` SA (`u*_static.csv`), and `static_swap_rb` is
> `static_swap`. Post-fix references: `static` (no compaction, 30 seeds) at util
> 0.50/0.60/0.70/0.80 = 0.4100/0.4067/0.4050/0.4033; `static_swap` (full compaction,
> 10 seeds) = 0.3929/0.3909/0.3912/0.3860. Do not regenerate this report before
> the external tools are re-run on the corrected benchmarks.

## Fixed outline (11 instances, mean of per-instance seed means)

| util | method | runs | scored | legal | feasible | mean cost | tool time (s) | vs static_swap | vs learn_insert |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.50 | autodmp | 33 | 0 | 0.0% | 0.0% | nan | 1184.25 | - | - |
| 0.50 | dreamplace | 33 | 33 | 57.6% | 57.6% | 0.4919 | 38.10 | +0.0537 (3/8, p=0.123) | +0.0742 (2/9, p=0.00684) |
| 0.50 | dreamplace[bins512] | 33 | 33 | 100.0% | 100.0% | 0.4560 | 32.32 | +0.0178 (5/6, p=0.52) | +0.0382 (2/9, p=0.0674) |
| 0.50 | replace[openroad_default] | 11 | 9 | 100.0% | 88.9% | 0.7079 | 4.74 | +0.2467 (0/9, p=0.00391) | +0.2619 (0/9, p=0.00391) |
| 0.50 | replace[standalone_default] | 11 | 5 | 100.0% | 100.0% | 0.5365 | 91.84 | +0.0702 (0/5, p=0.0625) | +0.1007 (0/5, p=0.0625) |
| 0.50 | **our static_swap (30 seeds)** | 330 | 330 | 100.0% | 99.4% | 0.4382 | 4.30 | - | - |
| 0.50 | **our learn_insert (fixed, Route B)** | 110 | 110 | 100.0% | 99.1% | 0.4178 | 15.25 | - | - |
| 0.60 | autodmp | 33 | 0 | 0.0% | 0.0% | nan | 74.32 | - | - |
| 0.60 | autodmp[tuned] | 11 | 0 | 0.0% | 0.0% | nan | nan | - | - |
| 0.60 | dreamplace | 33 | 33 | 72.7% | 72.7% | 0.5321 | 44.15 | +0.0975 (2/9, p=0.0244) | +0.1161 (2/9, p=0.00684) |
| 0.60 | dreamplace[bins512] | 33 | 33 | 100.0% | 100.0% | 0.4681 | 32.70 | +0.0335 (3/8, p=0.24) | +0.0521 (2/9, p=0.0244) |
| 0.60 | replace[openroad_default] | 11 | 9 | 100.0% | 88.9% | 0.6587 | 3.72 | +0.2015 (0/9, p=0.00391) | +0.2149 (0/9, p=0.00391) |
| 0.60 | replace[standalone_default] | 11 | 5 | 100.0% | 100.0% | 0.5287 | 6.56 | +0.0685 (0/5, p=0.0625) | +0.1035 (0/5, p=0.0625) |
| 0.60 | **our static_swap (30 seeds)** | 330 | 330 | 100.0% | 99.1% | 0.4347 | 4.25 | - | - |
| 0.60 | **our learn_insert (fixed, Route B)** | 110 | 110 | 100.0% | 100.0% | 0.4160 | 15.18 | - | - |
| 0.70 | autodmp | 33 | 0 | 0.0% | 0.0% | nan | 75.43 | - | - |
| 0.70 | dreamplace | 33 | 33 | 81.8% | 81.8% | 0.5120 | 397.20 | +0.0788 (2/9, p=0.0537) | +0.0949 (2/9, p=0.00488) |
| 0.70 | dreamplace[bins512] | 33 | 33 | 97.0% | 97.0% | 0.4781 | 48.04 | +0.0449 (4/7, p=0.206) | +0.0610 (2/9, p=0.0186) |
| 0.70 | replace[openroad_default] | 11 | 9 | 100.0% | 100.0% | 0.6030 | 2.54 | +0.1464 (0/9, p=0.00391) | +0.1573 (0/9, p=0.00391) |
| 0.70 | replace[standalone_default] | 11 | 5 | 100.0% | 100.0% | 0.5242 | 5.62 | +0.0651 (0/5, p=0.0625) | +0.0960 (0/5, p=0.0625) |
| 0.70 | **our static_swap (30 seeds)** | 330 | 330 | 100.0% | 100.0% | 0.4332 | 4.27 | - | - |
| 0.70 | **our learn_insert (fixed, Route B)** | 110 | 110 | 100.0% | 100.0% | 0.4171 | 15.60 | - | - |
| 0.80 | autodmp | 33 | 0 | 0.0% | 0.0% | nan | 143.75 | - | - |
| 0.80 | dreamplace | 33 | 33 | 81.8% | 81.8% | 0.5358 | 1052.06 | +0.1042 (2/9, p=0.0322) | +0.1249 (1/10, p=0.00293) |
| 0.80 | dreamplace[bins512] | 33 | 33 | 90.9% | 90.9% | 0.4839 | 31.95 | +0.0523 (4/7, p=0.175) | +0.0730 (2/9, p=0.0137) |
| 0.80 | replace[openroad_default] | 11 | 9 | 100.0% | 100.0% | 0.5792 | 2.88 | +0.1243 (0/9, p=0.00391) | +0.1405 (0/9, p=0.00391) |
| 0.80 | replace[standalone_default] | 11 | 4 | 100.0% | 100.0% | 0.4825 | 1.01 | +0.0626 (0/4, p=0.125) | +0.1085 (0/4, p=0.125) |
| 0.80 | **our static_swap (30 seeds)** | 330 | 330 | 100.0% | 100.0% | 0.4316 | 4.28 | - | - |
| 0.80 | **our learn_insert (fixed, Route B)** | 110 | 110 | 100.0% | 100.0% | 0.4110 | 13.72 | - | - |

## Per-instance fixed-outline cost (mean over seeds, all runs incl. failures)

| instance | autodmp | autodmp[tuned] | dreamplace | dreamplace[bins512] | replace[openroad_default] | replace[standalone_default] | static_swap |
|---|---:|---:|---:|---:|---:|---:|---:|
| apte | - | - | 0.893 (12) | 0.757 (12) | 1.265 (4) | 0.743 (3) | 0.608 |
| xerox | - | - | 0.714 (12) | 0.762 (12) | 0.643 (4) | - | 0.544 |
| hp | - | - | 0.630 (12) | 0.555 (12) | 0.530 (4) | 0.547 (3) | 0.510 |
| ami33 | - | - | 0.466 (12) | 0.442 (12) | 0.597 (4) | - | 0.409 |
| ami49 | - | - | 0.309 (12) | 0.251 (12) | - | - | 0.233 |
| n10 | - | - | 0.690 (12) | 0.597 (12) | 0.654 (4) | 0.589 (1) | 0.523 |
| n30 | - | - | 0.516 (12) | 0.462 (12) | 0.653 (4) | - | 0.424 |
| n50 | - | - | 0.435 (12) | 0.345 (12) | 0.507 (4) | - | 0.342 |
| n100 | - | - | 0.347 (12) | 0.330 (12) | 0.419 (4) | 0.418 (4) | 0.339 |
| n200 | - | - | 0.366 (12) | 0.357 (12) | 0.467 (4) | 0.472 (4) | 0.417 |
| n300 | - | - | 0.333 (12) | 0.328 (12) | - | 0.464 (4) | 0.429 |

## Free-outline cost of the same layouts (alpha = 0.5)

| util (die) | method | mean free cost | vs static_swap | vs learn_insert |
|---|---|---:|---:|---:|
| 0.50 | autodmp | nan | - | - |
| 0.50 | dreamplace | 0.9720 | +0.2027 | +0.2033 |
| 0.50 | dreamplace[bins512] | 0.9670 | +0.1977 | +0.1983 |
| 0.50 | replace[openroad_default] | 0.9621 | +0.1826 | +0.1831 |
| 0.50 | replace[standalone_default] | 0.8912 | +0.1164 | +0.1173 |
| 0.60 | autodmp | nan | - | - |
| 0.60 | autodmp[tuned] | nan | - | - |
| 0.60 | dreamplace | 1.0218 | +0.2525 | +0.2531 |
| 0.60 | dreamplace[bins512] | 1.0220 | +0.2526 | +0.2532 |
| 0.60 | replace[openroad_default] | 0.9609 | +0.1814 | +0.1819 |
| 0.60 | replace[standalone_default] | 0.8970 | +0.1255 | +0.1264 |
| 0.70 | autodmp | nan | - | - |
| 0.70 | dreamplace | 1.0569 | +0.2876 | +0.2882 |
| 0.70 | dreamplace[bins512] | 1.0695 | +0.3002 | +0.3007 |
| 0.70 | replace[openroad_default] | 0.9632 | +0.1836 | +0.1842 |
| 0.70 | replace[standalone_default] | 0.9034 | +0.1318 | +0.1328 |
| 0.80 | autodmp | nan | - | - |
| 0.80 | dreamplace | 1.1127 | +0.3434 | +0.3440 |
| 0.80 | dreamplace[bins512] | 1.1132 | +0.3439 | +0.3445 |
| 0.80 | replace[openroad_default] | 0.9484 | +0.1689 | +0.1694 |
| 0.80 | replace[standalone_default] | 0.8658 | +0.1068 | +0.1080 |
| - | **our static_swap** | 0.7693 | - | - |
| - | **our hybrid_swap** | 0.7700 | - | - |
| - | **our learn_insert** | 0.7687 | - | - |

## Runtime (per run, tool time as measured by the runner)

| method | mean | median | max |
|---|---:|---:|---:|
| autodmp | 369.44 s | 82.18 s | 36696.28 s |
| dreamplace | 382.88 s | 14.72 s | 26517.26 s |
| dreamplace[bins512] | 36.25 s | 30.81 s | 597.65 s |
| replace[openroad_default] | 3.47 s | 0.52 s | 32.70 s |
| replace[standalone_default] | 26.25 s | 0.92 s | 868.74 s |

## Runs that failed, were illegal or did not fit the outline

| method | instance | util | seed | legal | feasible | note |
|---|---|---|---:|---|---|---|
| autodmp | n100 | 0.5 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.5 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.5 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.5 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.6 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.6 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.6 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.7 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.7 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.7 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.8 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.8 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | apte | 0.8 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.5 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.5 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.5 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.6 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.6 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.6 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.7 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.7 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.7 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.8 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.8 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | xerox | 0.8 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.5 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.5 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.5 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.6 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.6 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.6 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.7 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.7 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.7 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.8 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.8 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | hp | 0.8 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.5 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.5 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.5 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.6 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.6 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.6 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.7 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.7 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.7 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.8 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.8 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | ami33 | 0.8 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.5 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.5 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.5 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.6 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.6 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.6 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.7 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.7 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.7 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.8 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.8 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | ami49 | 0.8 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.5 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.5 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.5 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.6 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.6 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.6 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.7 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.7 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.7 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.8 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.8 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n10 | 0.8 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n30 | 0.5 | 1 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.5 | 2 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.5 | 3 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.6 | 1 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.6 | 2 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.6 | 3 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.7 | 1 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.7 | 2 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.7 | 3 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.8 | 1 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.8 | 2 | nan | nan | no result .pl (rc=-6) |
| autodmp | n30 | 0.8 | 3 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.5 | 1 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.5 | 2 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.5 | 3 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.6 | 1 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.6 | 2 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.6 | 3 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.7 | 1 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.7 | 2 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.7 | 3 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.8 | 1 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.8 | 2 | nan | nan | no result .pl (rc=-6) |
| autodmp | n50 | 0.8 | 3 | nan | nan | no result .pl (rc=-6) |
| autodmp | n100 | 0.5 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.5 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.6 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.6 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.6 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.7 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.7 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.7 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.8 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.8 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n100 | 0.8 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.5 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.5 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.5 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.6 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.6 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.6 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.7 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.7 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.7 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.8 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.8 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n200 | 0.8 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.5 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.5 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.5 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.6 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.6 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.6 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.7 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.7 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.7 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.8 | 1 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.8 | 2 | nan | nan | no result .pl (rc=0) |
| autodmp | n300 | 0.8 | 3 | nan | nan | no result .pl (rc=0) |
| autodmp[tuned] | apte | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | xerox | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | hp | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | ami33 | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | ami49 | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | n10 | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | n30 | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | n50 | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | n100 | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | n200 | 0.6 | 1 | nan | nan | nan |
| autodmp[tuned] | n300 | 0.6 | 1 | nan | nan | nan |
| dreamplace[bins512] | apte | 0.8 | 1 | ILLEGAL: overlap between modules 4 and 5 | False | nan |
| dreamplace[bins512] | apte | 0.8 | 2 | ILLEGAL: overlap between modules 4 and 5 | False | nan |
| dreamplace[bins512] | apte | 0.8 | 3 | ILLEGAL: overlap between modules 4 and 5 | False | nan |
| dreamplace[bins512] | hp | 0.7 | 3 | ILLEGAL: overlap between modules 0 and 3 | False | nan |
| dreamplace | apte | 0.5 | 1 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | apte | 0.5 | 2 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | apte | 0.5 | 3 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | apte | 0.6 | 1 | ILLEGAL: overlap between modules 0 and 4 | False | nan |
| dreamplace | apte | 0.6 | 2 | ILLEGAL: overlap between modules 0 and 4 | False | nan |
| dreamplace | apte | 0.6 | 3 | ILLEGAL: overlap between modules 0 and 4 | False | nan |
| dreamplace | apte | 0.7 | 1 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | apte | 0.7 | 2 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | apte | 0.7 | 3 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | apte | 0.8 | 1 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | apte | 0.8 | 2 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | apte | 0.8 | 3 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.5 | 1 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.5 | 2 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.5 | 3 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.6 | 1 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.6 | 2 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.6 | 3 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.7 | 1 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.7 | 2 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.7 | 3 | ILLEGAL: overlap between modules 2 and 3 | False | nan |
| dreamplace | xerox | 0.8 | 1 | ILLEGAL: overlap between modules 6 and 9 | False | nan |
| dreamplace | xerox | 0.8 | 2 | ILLEGAL: overlap between modules 6 and 9 | False | nan |
| dreamplace | xerox | 0.8 | 3 | ILLEGAL: overlap between modules 6 and 9 | False | nan |
| dreamplace | ami33 | 0.5 | 2 | ILLEGAL: overlap between modules 0 and 26 | False | nan |
| dreamplace | ami33 | 0.5 | 3 | ILLEGAL: overlap between modules 0 and 26 | False | nan |
| dreamplace | ami33 | 0.6 | 3 | ILLEGAL: overlap between modules 23 and 24 | False | nan |
| dreamplace | n10 | 0.5 | 1 | ILLEGAL: overlap between modules 1 and 3 | False | nan |
| dreamplace | n10 | 0.5 | 2 | ILLEGAL: overlap between modules 1 and 3 | False | nan |
| dreamplace | n10 | 0.5 | 3 | ILLEGAL: overlap between modules 1 and 3 | False | nan |
| dreamplace | n10 | 0.6 | 1 | ILLEGAL: overlap between modules 1 and 5 | False | nan |
| dreamplace | n10 | 0.6 | 2 | ILLEGAL: overlap between modules 1 and 5 | False | nan |
| dreamplace | n30 | 0.5 | 3 | ILLEGAL: overlap between modules 9 and 16 | False | nan |
| dreamplace | n50 | 0.5 | 1 | ILLEGAL: overlap between modules 11 and 19 | False | nan |
| dreamplace | n50 | 0.5 | 3 | ILLEGAL: overlap between modules 1 and 43 | False | nan |
| replace[openroad_default] | apte | 0.5 | 1 | legal | False | nan |
| replace[openroad_default] | apte | 0.6 | 1 | legal | False | nan |
| replace[openroad_default] | ami49 | 0.5 | 1 | nan | nan | openroad failed (rc=1) |
| replace[openroad_default] | ami49 | 0.6 | 1 | nan | nan | openroad failed (rc=1) |
| replace[openroad_default] | ami49 | 0.7 | 1 | nan | nan | openroad failed (rc=1) |
| replace[openroad_default] | ami49 | 0.8 | 1 | nan | nan | openroad failed (rc=1) |
| replace[openroad_default] | n300 | 0.5 | 1 | nan | nan | openroad failed (rc=1) |
| replace[openroad_default] | n300 | 0.6 | 1 | nan | nan | openroad failed (rc=1) |
| replace[openroad_default] | n300 | 0.7 | 1 | nan | nan | openroad failed (rc=1) |
| replace[openroad_default] | n300 | 0.8 | 1 | nan | nan | openroad failed (rc=1) |
| replace[standalone_default] | apte | 0.8 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | xerox | 0.5 | 1 | nan | nan | standalone failed (rc=-1) |
| replace[standalone_default] | xerox | 0.6 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | xerox | 0.7 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | xerox | 0.8 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | hp | 0.5 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | ami33 | 0.5 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | ami33 | 0.6 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | ami33 | 0.7 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | ami33 | 0.8 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | ami49 | 0.5 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | ami49 | 0.6 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | ami49 | 0.7 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | ami49 | 0.8 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n10 | 0.6 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n10 | 0.7 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n10 | 0.8 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n30 | 0.5 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n30 | 0.6 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n30 | 0.7 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n30 | 0.8 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n50 | 0.5 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n50 | 0.6 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n50 | 0.7 | 1 | nan | nan | standalone failed (rc=1) |
| replace[standalone_default] | n50 | 0.8 | 1 | nan | nan | standalone failed (rc=1) |


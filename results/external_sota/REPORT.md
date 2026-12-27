# External-SOTA-style comparison (unified cost / legality)

> **SUPERSEDED (2026-12-23).**  The official DREAMPlace / RePlAce / AutoDMP tools have
> since been built and run; the authoritative external comparison now lives in
> `../external_sota_official/` (see its `OFFICIAL_REPORT.md` and `ENVIRONMENT.md`).
> This directory documents the earlier *analytical reimplementations*, which are kept
> for reference only -- they are not official-tool results.
>
> **Pre-fix data.** Measured before the GSRC loader fix of 2026-12-26 on the inflated
> n50–n300 instances; not comparable with the corrected results elsewhere in `results/`.

External methods are reproducible analytical-placement reimplementations (RePlAce-style Nesterov WA+density, DREAMPlace-style Adam WA+density, AutoDMP-style per-design 8-config search); every placement is legalized and scored by `floorplan.exe --eval-placement` with the repository's exact cost and legality checker. Seeds 1-3 are external initializations; our results use 30 seeds (P0 static) or 10 seeds (Route B fixed-outline).

## Fixed-outline comparison (11 instances)

| util | method | mean cost | feasible | time (s) | vs static_swap | vs learn_insert |
|---|---|---:|---:|---:|---:|---:|
| 0.50 | replace_style | 0.6053 | 84.8% | 1.02 | +0.1672 (p=0.000977) | +0.1876 (p=0.000977) |
| 0.50 | dreamplace_style | 0.5460 | 100.0% | 0.71 | +0.1079 (p=0.00195) | +0.1283 (p=0.000977) |
| 0.50 | autodmp_style | 0.5158 | 97.0% | 6.80 | +0.0777 (p=0.00293) | +0.0981 (p=0.000977) |
| 0.50 | our static_swap (P0, 30 seeds) | 0.4382 | 99.4% | 4.30 | - | - |
| 0.50 | our learn_insert (Route B, 10 seeds) | 0.4178 | 99.1% | 15.25 | - | - |
| 0.60 | replace_style | 0.6000 | 84.8% | 1.02 | +0.1653 (p=0.000977) | +0.1839 (p=0.000977) |
| 0.60 | dreamplace_style | 0.5503 | 90.9% | 0.72 | +0.1157 (p=0.000977) | +0.1343 (p=0.000977) |
| 0.60 | autodmp_style | 0.5187 | 90.9% | 6.81 | +0.0840 (p=0.00195) | +0.1026 (p=0.000977) |
| 0.60 | our static_swap (P0, 30 seeds) | 0.4347 | 99.1% | 4.25 | - | - |
| 0.60 | our learn_insert (Route B, 10 seeds) | 0.4160 | 100.0% | 15.18 | - | - |
| 0.70 | replace_style | 0.6029 | 81.8% | 0.89 | +0.1697 (p=0.000977) | +0.1858 (p=0.000977) |
| 0.70 | dreamplace_style | 0.5582 | 100.0% | 0.74 | +0.1250 (p=0.000977) | +0.1411 (p=0.000977) |
| 0.70 | autodmp_style | 0.5272 | 97.0% | 6.77 | +0.0939 (p=0.00195) | +0.1100 (p=0.000977) |
| 0.70 | our static_swap (P0, 30 seeds) | 0.4332 | 100.0% | 4.27 | - | - |
| 0.70 | our learn_insert (Route B, 10 seeds) | 0.4171 | 100.0% | 15.60 | - | - |
| 0.80 | replace_style | 0.6075 | 100.0% | 0.63 | +0.1759 (p=0.000977) | +0.1966 (p=0.000977) |
| 0.80 | dreamplace_style | 0.5596 | 100.0% | 0.79 | +0.1280 (p=0.000977) | +0.1487 (p=0.000977) |
| 0.80 | autodmp_style | 0.5367 | 97.0% | 6.73 | +0.1050 (p=0.00195) | +0.1257 (p=0.000977) |
| 0.80 | our static_swap (P0, 30 seeds) | 0.4316 | 100.0% | 4.28 | - | - |
| 0.80 | our learn_insert (Route B, 10 seeds) | 0.4110 | 100.0% | 13.72 | - | - |

## Free-outline cost of external placements (same placements, alpha=0.5)

| gen util | method | mean free cost | vs static_swap | vs learn_insert |
|---|---|---:|---:|---:|
| 0.50 | replace_style | 0.9559 | +0.1866 | +0.1871 |
| 0.50 | dreamplace_style | 0.9180 | +0.1487 | +0.1493 |
| 0.50 | autodmp_style | 0.8987 | +0.1294 | +0.1300 |
| 0.60 | replace_style | 0.9536 | +0.1843 | +0.1848 |
| 0.60 | dreamplace_style | 0.9274 | +0.1581 | +0.1586 |
| 0.60 | autodmp_style | 0.9008 | +0.1315 | +0.1320 |
| 0.70 | replace_style | 0.9635 | +0.1942 | +0.1948 |
| 0.70 | dreamplace_style | 0.9451 | +0.1758 | +0.1764 |
| 0.70 | autodmp_style | 0.9145 | +0.1451 | +0.1457 |
| 0.80 | replace_style | 0.9573 | +0.1880 | +0.1886 |
| 0.80 | dreamplace_style | 0.9398 | +0.1704 | +0.1710 |
| 0.80 | autodmp_style | 0.9313 | +0.1620 | +0.1625 |
| - | our static_swap | 0.7693 | - | - |
| - | our hybrid_swap | 0.7700 | - | - |
| - | our learn_insert | 0.7687 | - | - |

## Generation runtime

| method | mean placement-generation time (s) |
|---|---:|
| replace_style | 0.89 |
| dreamplace_style | 0.74 |
| autodmp_style | 6.78 |
## Modern designs: free-outline cost of external placements (util 0.5)
| method | mean free cost | vs static_swap | vs learn_insert |
|---|---:|---:|---:|
| replace_style | 0.7624 | +0.1650 | +0.1656 |
| dreamplace_style | 0.7245 | +0.1270 | +0.1277 |
| autodmp_style | 0.7090 | +0.1115 | +0.1121 |
| our static_swap | 0.5975 | - | - |
| our hybrid_swap | 0.5956 | - | - |
| our learn_insert | 0.5968 | - | - |


Our solver runtimes for reference (30 seeds, 11 instances): `static_swap` 20.69s, `hybrid_swap` 21.19s, `learn_insert` 34.99s per run (including the evaluation budget). External tools use their own fixed iteration counts and do not share our evaluation budget, so runtime is reported separately rather than used as a matched budget.


# Leave-one-design-out domain adaptation (Route B, modern designs)

Adapted model: trained on candidate logs of the other three modern designs (seeds 1-3, insert candidates), evaluated on the held-out design (seeds 1-10).

| held-out | static_swap | zero-shot learn_insert | adapted learn_insert | adapted vs zero-shot | adapted vs static_swap |
|---|---:|---:|---:|---:|---:|
| ariane | 0.6273 | 0.6258 | 0.6250 | -0.00078 (p=0.953) | -0.00232 (p=0.105) |
| blackparrot | 0.5800 | 0.5784 | 0.5789 | +0.00049 (p=0.322) | -0.00107 (p=0.0488) |
| mempool | 0.5766 | 0.5729 | 0.5750 | +0.00207 (p=0.00977) | -0.00161 (p=0.00195) |
| nvdla | 0.6162 | 0.6164 | 0.6163 | -0.00014 (p=0.0431) | +0.00008 (p=0.26) |

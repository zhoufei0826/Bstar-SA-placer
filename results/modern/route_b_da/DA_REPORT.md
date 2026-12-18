# Leave-one-design-out domain adaptation (Route B, modern designs)

Adapted model: trained on candidate logs of the other three modern designs (seeds 1-3, insert candidates), evaluated on the held-out design (seeds 1-10).

| held-out | static_swap | zero-shot learn_insert | adapted learn_insert | adapted vs zero-shot | adapted vs static_swap |
|---|---:|---:|---:|---:|---:|
| ariane | 0.6061 | 0.6055 | 0.6061 | +0.00061 (p=0.0625) | +0.00007 (p=0.945) |
| blackparrot | 0.5939 | 0.5922 | 0.5924 | +0.00017 (p=0.322) | -0.00152 (p=0.00391) |
| mempool | 0.6004 | 0.5996 | 0.5989 | -0.00071 (p=0.557) | -0.00149 (p=0.0273) |
| nvdla | 0.5915 | 0.5913 | 0.5913 | -0.00002 (p=0.625) | -0.00021 (p=0.359) |

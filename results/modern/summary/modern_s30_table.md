# Modern-design key comparison (30 seeds, 4 instances)

| method | ariane | blackparrot | mempool | nvdla | overall | ws (%) | time (s) |
|---|---|---|---|---|---|---|---|
| Learn insert (Route B) | 0.6043 | 0.5920 | 0.5986 | 0.5889 | 0.5960 | 5.00 | 80.7 |
| Hybrid + swap comp. | 0.6033 | 0.5934 | 0.5983 | 0.5899 | 0.5962 | 4.90 | 79.8 |
| Random insert | 0.6046 | 0.5925 | 0.5990 | 0.5889 | 0.5963 | 5.01 | 78.2 |
| Static + swap comp. | 0.6045 | 0.5929 | 0.5997 | 0.5890 | 0.5965 | 5.01 | 82.1 |
| Learn swap (Route B) | 0.6045 | 0.5929 | 0.6002 | 0.5890 | 0.5966 | 5.02 | 81.7 |
| Static-tuned SA | 0.6063 | 0.5987 | 0.6081 | 0.5905 | 0.6009 | 5.15 | 60.2 |
| Parquet-style fast-SA | 0.6188 | 0.6135 | 0.6211 | 0.5958 | 0.6123 | 6.85 | 64.5 |
| Sequence-Pair SA | 0.6293 | 0.6080 | 0.6163 | 0.6189 | 0.6181 | 7.02 | 72.4 |

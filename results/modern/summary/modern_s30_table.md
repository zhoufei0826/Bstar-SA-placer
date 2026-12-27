# Modern-design key comparison (30 seeds, 4 instances)

| method | ariane | blackparrot | mempool | nvdla | overall | ws (%) | time (s) |
|---|---|---|---|---|---|---|---|
| Learn insert (Route B) | 0.6273 | 0.5785 | 0.5749 | 0.6150 | 0.5989 | 8.06 | 237.8 |
| Random insert | 0.6273 | 0.5789 | 0.5756 | 0.6147 | 0.5992 | 8.07 | 209.6 |
| Learn swap (Route B) | 0.6285 | 0.5793 | 0.5767 | 0.6150 | 0.5999 | 8.15 | 211.3 |
| Static + swap comp. | 0.6285 | 0.5798 | 0.5769 | 0.6150 | 0.6000 | 8.16 | 161.8 |
| Hybrid + swap comp. | 0.6271 | 0.5797 | 0.5775 | 0.6177 | 0.6005 | 8.21 | 160.9 |
| Static-tuned SA | 0.6323 | 0.5845 | 0.5850 | 0.6169 | 0.6047 | 8.26 | 110.2 |
| Parquet-style fast-SA | 0.6352 | 0.5953 | 0.5874 | 0.6210 | 0.6097 | 9.07 | 118.6 |
| Sequence-Pair SA | 0.6744 | 0.5916 | 0.6098 | 0.6587 | 0.6336 | 12.04 | 147.3 |

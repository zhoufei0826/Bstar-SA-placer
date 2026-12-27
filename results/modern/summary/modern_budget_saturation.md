# Budget-saturation results on modern designs (20 seeds)

| budget | method | mean cost | time (s) | ariane | blackparrot | mempool | nvdla |
|---|---|---:|---:|---|---|---|---|
| 0.25E | Learn insert (Route B) | 0.6179 | 66.7 | 0.6408 | 0.6010 | 0.6011 | 0.6288 |
| 0.25E | Random insert | 0.6185 | 63.3 | 0.6423 | 0.6002 | 0.6020 | 0.6294 |
| 0.25E | Learn swap (Route B) | 0.6193 | 75.4 | 0.6438 | 0.6016 | 0.6022 | 0.6297 |
| 0.25E | Static + swap comp. | 0.6196 | 60.5 | 0.6434 | 0.6023 | 0.6029 | 0.6296 |
| 0.50E | Learn insert (Route B) | 0.6081 | 113.1 | 0.6306 | 0.5904 | 0.5869 | 0.6246 |
| 0.50E | Random insert | 0.6090 | 137.0 | 0.6325 | 0.5904 | 0.5881 | 0.6250 |
| 0.50E | Static + swap comp. | 0.6098 | 112.9 | 0.6330 | 0.5919 | 0.5892 | 0.6252 |
| 0.50E | Learn swap (Route B) | 0.6099 | 162.6 | 0.6341 | 0.5915 | 0.5891 | 0.6250 |
| 1.00E | Learn insert (Route B) | 0.5992 | 271.2 | 0.6274 | 0.5789 | 0.5742 | 0.6161 |
| 1.00E | Random insert | 0.5995 | 239.2 | 0.6278 | 0.5792 | 0.5755 | 0.6157 |
| 1.00E | Learn swap (Route B) | 0.6003 | 234.0 | 0.6291 | 0.5799 | 0.5762 | 0.6160 |
| 1.00E | Static + swap comp. | 0.6005 | 223.6 | 0.6291 | 0.5805 | 0.5765 | 0.6160 |

## Paired deltas vs static_swap at each budget

| budget | method | mean diff | wins/losses | p |
|---|---|---:|---:|---:|
| 1.00E | Learn insert (Route B) | -0.00137 | 53/21 | 6.59e-06 |
| 1.00E | Learn swap (Route B) | -0.00024 | 42/29 | 0.0202 |
| 1.00E | Random insert | -0.00099 | 57/17 | 3.67e-07 |
| 0.50E | Learn insert (Route B) | -0.00171 | 67/13 | 1.23e-09 |
| 0.50E | Learn swap (Route B) | +0.00009 | 44/35 | 0.228 |
| 0.50E | Random insert | -0.00084 | 51/29 | 7.44e-05 |
| 0.25E | Learn insert (Route B) | -0.00162 | 65/15 | 8.88e-09 |
| 0.25E | Learn swap (Route B) | -0.00023 | 43/37 | 0.55 |
| 0.25E | Random insert | -0.00108 | 50/29 | 0.00112 |

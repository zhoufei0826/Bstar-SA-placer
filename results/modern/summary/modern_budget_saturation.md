# Budget-saturation results on modern designs (20 seeds)

| budget | method | mean cost | time (s) | ariane | blackparrot | mempool | nvdla |
|---|---|---:|---:|---|---|---|---|
| 0.25E | Learn insert (Route B) | 0.6183 | 23.7 | 0.6212 | 0.6147 | 0.6257 | 0.6119 |
| 0.25E | Random insert | 0.6189 | 20.2 | 0.6221 | 0.6149 | 0.6261 | 0.6126 |
| 0.25E | Static + swap comp. | 0.6189 | 20.1 | 0.6223 | 0.6152 | 0.6254 | 0.6127 |
| 0.25E | Learn swap (Route B) | 0.6190 | 21.1 | 0.6224 | 0.6154 | 0.6253 | 0.6127 |
| 0.50E | Learn insert (Route B) | 0.6044 | 43.7 | 0.6103 | 0.6016 | 0.6068 | 0.5990 |
| 0.50E | Random insert | 0.6049 | 41.1 | 0.6107 | 0.6010 | 0.6083 | 0.5995 |
| 0.50E | Static + swap comp. | 0.6054 | 40.3 | 0.6109 | 0.6030 | 0.6086 | 0.5992 |
| 0.50E | Learn swap (Route B) | 0.6054 | 41.9 | 0.6109 | 0.6026 | 0.6090 | 0.5993 |
| 1.00E | Learn insert (Route B) | 0.5968 | 80.2 | 0.6072 | 0.5916 | 0.5984 | 0.5901 |
| 1.00E | Random insert | 0.5972 | 79.0 | 0.6074 | 0.5925 | 0.5989 | 0.5901 |
| 1.00E | Static + swap comp. | 0.5975 | 69.3 | 0.6074 | 0.5927 | 0.5997 | 0.5902 |
| 1.00E | Learn swap (Route B) | 0.5976 | 82.0 | 0.6075 | 0.5927 | 0.5999 | 0.5902 |

## Paired deltas vs static_swap at each budget

| budget | method | mean diff | wins/losses | p |
|---|---|---:|---:|---:|
| 1.00E | Learn insert (Route B) | -0.00066 | 47/25 | 0.00021 |
| 1.00E | Learn swap (Route B) | +0.00009 | 33/39 | 0.158 |
| 1.00E | Random insert | -0.00025 | 41/29 | 0.0364 |
| 0.50E | Learn insert (Route B) | -0.00098 | 60/18 | 1.97e-07 |
| 0.50E | Learn swap (Route B) | +0.00001 | 40/40 | 0.507 |
| 0.50E | Random insert | -0.00054 | 43/34 | 0.0126 |
| 0.25E | Learn insert (Route B) | -0.00056 | 53/27 | 0.0103 |
| 0.25E | Learn swap (Route B) | +0.00007 | 37/43 | 0.816 |
| 0.25E | Random insert | -0.00000 | 41/39 | 0.939 |

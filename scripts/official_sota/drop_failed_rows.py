#!/usr/bin/env python3
"""Drop failed rows (rc != 0) from a runs CSV so the runner re-attempts them.

A row with rc != 0 carries no information worth keeping across a repair: the
runner re-runs every (instance, util, seed) that is not recorded with rc == 0,
so the fresh outcome (success or a genuine tool failure) is appended again.
"""
import csv
import sys

p = sys.argv[1]
with open(p, newline="", encoding="utf-8") as f:
    rows = list(csv.reader(f))
header, body = rows[0], rows[1:]
i_inst, i_util, i_seed, i_rc = (header.index(k) for k in ("instance", "util", "seed", "rc"))
kept = [r for r in body if r[i_rc] == "0"]
dropped = len(body) - len(kept)
with open(p, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(header)
    w.writerows(kept)
print("kept %d rows, dropped %d failed rows" % (len(kept), dropped))

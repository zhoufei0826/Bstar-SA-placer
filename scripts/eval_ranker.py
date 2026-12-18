#!/usr/bin/env python3
"""Evaluate an exported Route B ranker model on candidate log CSV(s).

Usage: python eval_ranker.py --model results/route_b/ranker_model.txt \
           --logs results/route_b/logs_test/n300_s1.csv
Reports per-state precision/recall at top-k fractions and lift.
"""
from __future__ import annotations

import argparse
import glob
import os

import numpy as np
import pandas as pd


def load_trees(path: str):
    toks = open(path, encoding="utf-8").read().split()
    assert toks[0] == "trees", "only tree models supported"
    ntrees = int(toks[1]); base = float(toks[2]); pos = 3
    trees = []
    for _ in range(ntrees):
        assert toks[pos] == "tree"; pos += 1
        nn = int(toks[pos]); pos += 1
        feat = np.zeros(nn, dtype=np.int32)
        thr = np.zeros(nn, dtype=np.float32)
        left = np.zeros(nn, dtype=np.int32)
        right = np.zeros(nn, dtype=np.int32)
        val = np.zeros(nn, dtype=np.float32)
        leaf = np.zeros(nn, dtype=bool)
        for i in range(nn):
            feat[i] = int(toks[pos]); thr[i] = float(toks[pos + 1])
            left[i] = int(toks[pos + 2]); right[i] = int(toks[pos + 3])
            val[i] = float(toks[pos + 4]); leaf[i] = int(toks[pos + 5]) != 0
            pos += 6
        trees.append((feat, thr, left, right, val, leaf))
    return base, trees


def score_trees(X: np.ndarray, base: float, trees) -> np.ndarray:
    n = X.shape[0]
    out = np.full(n, base, dtype=np.float64)
    ar = np.arange(n)
    for feat, thr, left, right, val, leaf in trees:
        idx = np.zeros(n, dtype=np.int32)
        active = ~leaf[idx]
        while active.any():
            a = ar[active]
            cur = idx[active]
            go_left = X[a, feat[cur]] <= thr[cur]
            idx[a] = np.where(go_left, left[cur], right[cur])
            active = ~leaf[idx]
        out += val[idx]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="results/route_b/ranker_model.txt")
    ap.add_argument("--logs", required=True)
    a = ap.parse_args()
    base, trees = load_trees(a.model)
    files = sorted(glob.glob(a.logs)) if any(c in a.logs for c in "*?[") else [a.logs]
    for f in files:
        df = pd.read_csv(f)
        X = df[[f"f{i}" for i in range(41)]].values.astype(np.float32)
        y = df["improved"].values.astype(int)
        p = score_trees(X, base, trees)
        order = np.argsort(-p)
        print(f"== {os.path.basename(f)} rows={len(df)} pos={int(y.sum())} "
              f"rate={y.mean():.5f} AUC={_auc(y, p):.4f}")
        for q in (0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5):
            k = max(1, int(len(y) * q))
            idx = order[:k]
            prec = y[idx].mean()
            rec = y[idx].sum() / max(1, y.sum())
            print(f"  top {q*100:5.1f}%: prec={prec:.4f} recall={rec:.3f} "
                  f"lift={prec/max(y.mean(),1e-12):.0f}x")
        # by candidate type
        for t in sorted(df["cand_type"].unique()):
            m = df["cand_type"].values == t
            if m.sum() == 0:
                continue
            o = np.argsort(-p[m])
            k = max(1, int(m.sum() * 0.1))
            print(f"  type {t}: n={int(m.sum())} pos={int(y[m].sum())} "
                  f"prec@10%={y[m][o[:k]].mean():.4f}")


def _auc(y, p):
    from sklearn.metrics import roc_auc_score
    if y.sum() == 0 or y.sum() == len(y):
        return float("nan")
    return roc_auc_score(y, p)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Train the offline candidate ranker for budget-saturated compaction (Route B).

Reads candidate feature/label logs produced by `floorplan --log-candidates`,
trains a gradient-boosted tree ranker (HistGradientBoostingClassifier), reports
ranking metrics on held-out seeds, and exports the trees to the compact text
format read by src/ranker.cpp (`trees N base ...`).
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score

FEATS = [f"f{i}" for i in range(41)]
# Features 37-40 are instance/global (whitespace, log n, layout aspect, raw
# cost).  Dropping them improves cross-size transfer to unseen n200/n300.
LOCAL_FEATS = [f"f{i}" for i in range(37)]


def load_logs(logs_dir: str) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(logs_dir, "*.csv")))
    if not files:
        raise SystemExit(f"no logs in {logs_dir}")
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df["seed"] = df["seed"].astype(int)
    return df


def export_trees(model: HistGradientBoostingClassifier, path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    base = float(np.ravel(model._baseline_prediction)[0])
    predictors = [tp for stage in model._predictors for tp in stage]
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"trees {len(predictors)} {base:.9g}\n")
        for tp in predictors:
            nodes = tp.nodes
            f.write(f"tree {len(nodes)}\n")
            for nd in nodes:
                f.write(
                    f"{int(nd['feature_idx'])} {float(nd['num_threshold']):.9g} "
                    f"{int(nd['left'])} {int(nd['right'])} "
                    f"{float(nd['value']):.9g} {int(nd['is_leaf'])}\n"
                )


def rank_metrics(y: np.ndarray, p: np.ndarray) -> dict:
    out = {
        "auc": float(roc_auc_score(y, p)),
        "ap": float(average_precision_score(y, p)),
        "pos_rate": float(y.mean()),
        "n": int(len(y)),
        "pos": int(y.sum()),
    }
    for q in (0.001, 0.005, 0.01, 0.05):
        k = max(1, int(len(y) * q))
        idx = np.argsort(-p)[:k]
        out[f"prec@{q*100:g}%"] = float(y[idx].mean())
        out[f"recall@{q*100:g}%"] = float(y[idx].sum() / max(1, y.sum()))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs-dir", default="results/route_b/logs")
    ap.add_argument("--out-model", default="results/route_b/ranker_model.txt")
    ap.add_argument("--train-seeds", default="1-15", help="seed split for validation model")
    ap.add_argument("--val-seeds", default="16-20")
    ap.add_argument("--final-all-seeds", action="store_true",
                    help="after validation, retrain on all seeds and export that model")
    ap.add_argument("--max-iter", type=int, default=200)
    ap.add_argument("--max-leaf-nodes", type=int, default=31)
    ap.add_argument("--max-depth", type=int, default=5)
    ap.add_argument("--lr", type=float, default=0.06)
    ap.add_argument("--min-samples-leaf", type=int, default=20)
    ap.add_argument("--drop-global", action="store_true",
                    help="use only local/pair features f0..f36 (better cross-size transfer)")
    a = ap.parse_args()
    feats = LOCAL_FEATS if a.drop_global else FEATS

    def parse_seeds(s: str):
        out = set()
        for part in s.split(","):
            if "-" in part:
                x, y = part.split("-")
                out.update(range(int(x), int(y) + 1))
            else:
                out.add(int(part))
        return out

    df = load_logs(a.logs_dir)
    tr = df[df["seed"].isin(parse_seeds(a.train_seeds))]
    va = df[df["seed"].isin(parse_seeds(a.val_seeds))]
    print(f"logs: {len(df)} rows, {int(df['improved'].sum())} positives; "
          f"train {len(tr)}/{int(tr['improved'].sum())} val {len(va)}/{int(va['improved'].sum())}")

    def fit(frame: pd.DataFrame):
        clf = HistGradientBoostingClassifier(
            max_iter=a.max_iter, learning_rate=a.lr, max_leaf_nodes=a.max_leaf_nodes,
            max_depth=a.max_depth, min_samples_leaf=a.min_samples_leaf,
            class_weight="balanced", early_stopping=False, random_state=0,
        )
        clf.fit(frame[feats].values, frame["improved"].values)
        return clf

    val_model = fit(tr)
    p = val_model.predict_proba(va[feats].values)[:, 1]
    m = rank_metrics(va["improved"].values, p)
    print("validation:", " ".join(f"{k}={v:.5g}" if isinstance(v, float) else f"{k}={v}"
                                  for k, v in m.items()))

    final = fit(df) if a.final_all_seeds else val_model
    export_trees(final, a.out_model)
    print(f"exported {len(final._predictors)} stages -> {a.out_model}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

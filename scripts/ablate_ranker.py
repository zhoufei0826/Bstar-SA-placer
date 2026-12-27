#!/usr/bin/env python3
"""Feature-group and training-instance-size ablations for the Route B ranker.

Reads candidate logs (results/route_b/p1_gaps/logs, 9 training instances x 20
seeds) and held-out diagnostic logs (logs_test: n200/n300 seeds 1-4), trains
HistGradientBoosting models with the clean hyper-parameters, and reports:

  * feature-group ablation (drop position / area / HPWL-net / tree / pair / type);
  * training-instance scaling (3 / 6 / 9 instances) with held-out instances;
  * ranking metrics (AUC, AP, top-5% recall, lift) on validation seeds 16-20
    and on unseen n200/n300;
  * exported text tree models for downstream compaction runs.

Outputs: results/route_b/p1_gaps/ranker_ablation/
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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "results", "route_b", "p1_gaps")
LOGS = os.path.join(BASE, "logs")
DIAG = os.path.join(BASE, "logs_test")
OUT = os.path.join(BASE, "ranker_ablation")
FEATS = [f"f{i}" for i in range(41)]
LOCAL = [f"f{i}" for i in range(37)]

POSITION = {5, 6, 7, 17, 18, 19, 25, 26}
AREA = {0, 1, 11, 12, 13, 23, 24}
HPWL_NET = {2, 3, 4, 8, 9, 10, 14, 15, 16, 20, 21, 22, 27, 28, 29, 30, 31}
TREE = {8, 9, 10, 20, 21, 22}
PAIR = set(range(24, 32))
TYPE = {32, 33, 34, 35, 36}

GROUPS = {
    "full_local_37": [],
    "drop_position": sorted(POSITION),
    "drop_area_aspect": sorted(AREA),
    "drop_hpwl_net": sorted(HPWL_NET),
    "drop_tree": sorted(TREE),
    "drop_pair": sorted(PAIR),
    "drop_type": sorted(TYPE),
    "module_only": list(range(0, 24)),
    "pair_type_only": list(range(24, 37)),
}

TRAIN_SETS = {
    "inst3": ["apte", "xerox", "hp"],
    "inst6": ["apte", "xerox", "hp", "ami33", "ami49", "n10"],
    "inst9": ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100"],
}


def metrics(y, p):
    y = np.asarray(y, dtype=int)
    p = np.asarray(p, dtype=float)
    if len(y) == 0:
        return {"n": 0, "pos": 0, "auc": np.nan, "ap": np.nan,
                "recall@5%": np.nan, "prec@5%": np.nan, "lift@5%": np.nan}
    out = {"n": int(len(y)), "pos": int(y.sum())}
    out["auc"] = float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else float("nan")
    out["ap"] = float(average_precision_score(y, p)) if y.sum() > 0 else float("nan")
    k = max(1, int(len(y) * 0.05))
    idx = np.argsort(-p)[:k]
    prec = float(y[idx].mean())
    out["recall@5%"] = float(y[idx].sum() / max(1, y.sum()))
    out["prec@5%"] = prec
    out["lift@5%"] = float(prec / max(y.mean(), 1e-12))
    return out


def export_trees(model: HistGradientBoostingClassifier, path: str):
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


def fit(frame, feats):
    clf = HistGradientBoostingClassifier(
        max_iter=50, learning_rate=0.08, max_leaf_nodes=15, max_depth=4,
        min_samples_leaf=20, class_weight="balanced",
        early_stopping=False, random_state=0,
    )
    clf.fit(frame[feats].values, frame["improved"].values)
    return clf


def load_logs():
    files = sorted(glob.glob(os.path.join(LOGS, "*.csv")))
    if not files:
        raise SystemExit(f"no logs in {LOGS}")
    frames = [pd.read_csv(f, usecols=["instance", "seed", "cand_type", "improved"] + FEATS)
              for f in files]
    df = pd.concat(frames, ignore_index=True)
    df["seed"] = df["seed"].astype(int)
    return df


def load_diag():
    files = sorted(glob.glob(os.path.join(DIAG, "*.csv")))
    if not files:
        return pd.DataFrame()
    frames = [pd.read_csv(f, usecols=["instance", "seed", "cand_type", "improved"] + FEATS)
              for f in files]
    return pd.concat(frames, ignore_index=True)


def main() -> int:
    global LOGS, DIAG
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--logs", default=LOGS,
                    help="candidate logs of the 9 training instances (seeds 1-15/16-20 are used)")
    ap.add_argument("--diag", default=DIAG, help="held-out diagnostic logs (n200/n300)")
    a = ap.parse_args()
    LOGS, DIAG = a.logs, a.diag
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(os.path.join(a.out, "models"), exist_ok=True)

    df = load_logs()
    diag = load_diag()
    print(f"logs {len(df)} rows / {int(df['improved'].sum())} pos; diag {len(diag)} rows")
    tr = df[df["seed"] <= 15]
    va = df[(df["seed"] >= 16) & (df["seed"] <= 20)]
    rows = []

    def evaluate(tag, model, feats, train_instances, val_frame):
        p_val = model.predict_proba(val_frame[feats].values)[:, 1]
        m_all = metrics(val_frame["improved"].values, p_val)
        # insert-only subset
        mask_ins = val_frame["cand_type"].values == 1
        m_ins = metrics(val_frame["improved"].values[mask_ins], p_val[mask_ins])
        # unseen instances among the 9 validation instances
        unseen = val_frame[~val_frame["instance"].isin(train_instances)]
        if len(unseen):
            p_u = model.predict_proba(unseen[feats].values)[:, 1]
            m_unseen = metrics(unseen["improved"].values, p_u)
        else:
            m_unseen = {}
        m_diag = {}
        if len(diag):
            p_d = model.predict_proba(diag[feats].values)[:, 1]
            m_diag = metrics(diag["improved"].values, p_d)
            mask_di = diag["cand_type"].values == 1
            m_diag_ins = metrics(diag["improved"].values[mask_di], p_d[mask_di])
        else:
            m_diag_ins = {}
        row = {"tag": tag, "n_feats": len(feats)}
        for pre, mm in [("val_all", m_all), ("val_insert", m_ins),
                        ("val_unseen_inst", m_unseen), ("diag_all", m_diag),
                        ("diag_insert", m_diag_ins)]:
            for k, v in mm.items():
                row[f"{pre}_{k}"] = v
        rows.append(row)
        print(tag, "val_all auc=%.3f rec5=%.3f | diag auc=%.3f rec5=%.3f" % (
            m_all.get("auc", float("nan")), m_all.get("recall@5%", float("nan")),
            m_diag.get("auc", float("nan")), m_diag.get("recall@5%", float("nan"))))

    # ---- feature-group ablation (all 9 instances, seeds 1-15) ----
    for name, drop in GROUPS.items():
        feats = [f for f in LOCAL if int(f[1:]) not in set(drop)]
        model = fit(tr, feats)
        evaluate(name, model, feats, TRAIN_SETS["inst9"], va)
        export_trees(model, os.path.join(a.out, "models", f"feat_{name}.txt"))

    # ---- training-instance scaling ----
    for name, insts in TRAIN_SETS.items():
        sub = tr[tr["instance"].isin(insts)]
        model = fit(sub, LOCAL)
        evaluate(name, model, LOCAL, insts, va)
        export_trees(model, os.path.join(a.out, "models", f"size_{name}.txt"))

    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(a.out, "ranker_ablation.csv"), index=False)
    cols = ["tag", "n_feats", "val_all_auc", "val_all_ap", "val_all_recall@5%", "val_all_lift@5%",
            "val_insert_auc", "val_insert_recall@5%", "val_unseen_inst_auc",
            "diag_all_auc", "diag_all_recall@5%", "diag_insert_auc", "diag_insert_recall@5%"]
    cols = [c for c in cols if c in res.columns]
    lines = ["# Route B ranker ablation (feature groups and training-instance scaling)\n",
             f"- training logs: {len(df)} rows, seeds 1-15 train / 16-20 val; "
             f"diag logs: {len(diag)} rows (n200/n300 seeds 1-4)\n",
             "| config | feats | val AUC | val AP | val rec@5% | val lift@5% | diag AUC | diag rec@5% |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in res.iterrows():
        lines.append(f"| {r.tag} | {int(r.n_feats)} | {r.val_all_auc:.3f} | {r.val_all_ap:.4f} | "
                     f"{r['val_all_recall@5%']:.3f} | {r['val_all_lift@5%']:.1f} | "
                     f"{r.get('diag_all_auc', float('nan')):.3f} | "
                     f"{r.get('diag_all_recall@5%', float('nan')):.3f} |")
    with open(os.path.join(a.out, "RANKER_ABLATION.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())

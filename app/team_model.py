# Rebuilds the team's DL representative into the three files the app reads.
# Source: team repo origin/main e37de8f, notebooks/dl/05_lightgbm_tuning.ipynb and 06_threshold_selection.ipynb.
# The Test split is never scored. Run: python team_model.py (needs lightgbm==4.7.0).
import json

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, early_stopping
from sklearn.compose import ColumnTransformer
from sklearn.impute import MissingIndicator, SimpleImputer
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score, precision_score, recall_score,
                             roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

import config
import core

SEED = 42
# 06#cell=6: the best 05 Optuna trial, full precision.
OPTUNA_PARAMS = {"num_leaves": 21, "min_child_samples": 185, "subsample": 0.9119583115288965, "subsample_freq": 1,
                 "colsample_bytree": 0.5371483881145941, "reg_lambda": 0.0015202496154835764}
GRID = np.round(np.arange(0.05, 0.96, 0.01), 2)  # 06#cell=8
# 06#cell=13: threshold, F1, Recall, Precision, ROC-AUC, FN, FP at each model's own F1-max threshold.
# Trees: best_iteration_ from 05#cell=10.
TEAM = {
    "LightGBM Optuna": {"params": OPTUNA_PARAMS, "trees": 124, "row": (0.42, 0.7792, 0.8985, 0.6879, 0.7633, 524, 2105)},
    "LightGBM leaves 7": {"params": {"num_leaves": 7}, "trees": 438, "row": (0.43, 0.7772, 0.8881, 0.6910, 0.7623, 578, 2051)},
}
# The app env has no torch, so the MLP row is the team's printed value (06#cell=13), not a rebuild.
MLP = {"model": "MLP 64-32+ES", "family": "DL", "threshold": 0.41, "f1": 0.7765, "recall": 0.8943,
       "precision": 0.6861, "roc_auc": 0.7611, "chosen": False, "note": "팀 06 노트북 수치 · 앱에서 다시 학습하지 않음"}

# modeling_rules.md §1 = 06#cell=4: sort by user_id, then 70/15/15 stratified on churn.
table = pd.read_csv(config.DATA_CSV).sort_values("user_id").reset_index(drop=True)
train, rest = train_test_split(table, test_size=0.3, stratify=table["churn"], random_state=SEED)
val, _test = train_test_split(rest, test_size=0.5, stratify=rest["churn"], random_state=SEED)  # _test stays unused
assert list(train["user_id"].head(3)) == ["u:itjc", "u:iSNN", "u:diur"]
assert (len(train), len(val), int(val["churn"].sum())) == (41854, 8969, 5164)
features = [c for c in table.columns if c not in ("user_id", "churn")]  # the 17 raw columns core.predict passes
gap = features.index("session_gap_hours")


def fit(params):
    """06#cell=4 + #cell=6 as one Pipeline: train-median gap fill, gap_missing as the 18th column, ES on Val."""
    prep = ColumnTransformer([
        ("before", "passthrough", features[:gap]),
        ("gap", SimpleImputer(strategy="median"), ["session_gap_hours"]),
        ("after", "passthrough", features[gap + 1:]),
        ("gap_missing", MissingIndicator(features="all"), ["session_gap_hours"]),
    ])
    model = LGBMClassifier(n_estimators=2000, learning_rate=0.05, random_state=SEED, verbose=-1, **params)
    model.fit(prep.fit_transform(train[features]), train["churn"],
              eval_X=(prep.transform(val[features]),), eval_y=(val["churn"],), eval_metric="binary_logloss",
              callbacks=[early_stopping(50, verbose=False)])
    return Pipeline([("prep", prep), ("model", model)])


def scores(target, prob, threshold):
    pred = prob >= threshold
    _, fp, fn, tp = confusion_matrix(target, pred).ravel()
    return {"f1": f1_score(target, pred), "recall": recall_score(target, pred),
            "precision": precision_score(target, pred), "roc_auc": roc_auc_score(target, prob),
            "ap": average_precision_score(target, prob), "fn": int(fn), "fp": int(fp), "tp": int(tp)}


experiments, pipelines = [], {}
for name, team in TEAM.items():
    pipe = fit(team["params"])
    prob = pipe.predict_proba(val[features])[:, 1]
    f1 = [f1_score(val["churn"], prob >= t) for t in GRID]
    threshold = float(GRID[int(np.argmax(f1))])  # first maximum, same tie rule as idxmax in 06#cell=8
    s = scores(val["churn"], prob, threshold)
    got = (threshold, *(round(s[k], 4) for k in ("f1", "recall", "precision", "roc_auc")), s["fn"], s["fp"])
    assert got == team["row"] and pipe[-1].best_iteration_ == team["trees"], (name, got, pipe[-1].best_iteration_)
    pipelines[name] = (pipe, prob, threshold, s)
    experiments.append({"model": name, "family": "DL", "threshold": threshold,
                        **{k: round(s[k], 4) for k in ("f1", "recall", "precision", "roc_auc", "ap")},
                        "chosen": False, "note": f"팀 06 노트북 재현 · 나무 {team['trees']}그루 · AP는 앱 재계산"})
experiments.append(MLP)

# modeling_rules.md §4 as applied in 06#cell=13: within 0.01 of the top F1, the highest Recall wins.
top = max(r["f1"] for r in experiments)
chosen = max((r for r in experiments if r["f1"] >= top - 0.01), key=lambda r: r["recall"])
assert chosen["model"] == "LightGBM Optuna"
chosen["chosen"] = True
experiments.sort(key=lambda r: r["f1"], reverse=True)
model, prob, threshold, s = pipelines[chosen["model"]]
half = scores(val["churn"], prob, 0.5)
assert (s["tp"], s["fn"], s["fp"], half["tp"], half["fn"], half["fp"]) == (4640, 524, 2105, 4282, 882, 1700)  # 06#cell=15

# core.answer_rules() takes every non-Val row (Train and Test features, no labels or scores). Mirror it so the
# answer_check below equals what the frozen test in tests/test_core.py recomputes.
others = table.loc[~table["user_id"].isin(val["user_id"])]
window = json.loads(config.ANSWER_WINDOW_FILE.read_text(encoding="utf-8"))
rules = core.build_answer_rules(others, others[features].median().to_dict(), window)
reconstructed = []
for row in val.itertuples(index=False):
    answers, _ = core._answers_from_row(row)
    made = core._recalled_features(**answers, rules=rules)
    reconstructed.append(core._complete_answer_row(made, rules["medians"]))
answer_prob = model.predict_proba(pd.DataFrame(reconstructed, columns=features))[:, 1]
diff = np.abs(answer_prob - prob)
train_prob = model.predict_proba(train[features])[:, 1]
meta = {
    "features": features,
    "threshold": threshold,
    "metrics": {k: round(s[k], 4) for k in ("roc_auc", "ap", "recall", "precision", "f1")},
    "temporary": False,
    "answer_window": window,
    "answer_check": {"median_abs_diff": float(np.median(diff)), "p95_abs_diff": float(np.quantile(diff, 0.95)),
                     "flips": int(np.count_nonzero((answer_prob >= threshold) != (prob >= threshold))), "n": len(val)},
    "threshold_reason": (
        f"팀 06 노트북처럼 검증셋에서 {GRID[0]:.0%}부터 {GRID[-1]:.0%}까지 1%p 간격으로 비교했어요. "
        "재현율과 정밀도의 조화평균인 F1이 가장 높은 기준을 골랐고, 동점이면 낮은 기준을 택했어요."
    ),
    "train_val": {"train": {"roc_auc": round(roc_auc_score(train["churn"], train_prob), 4),
                            "ap": round(average_precision_score(train["churn"], train_prob), 4)},
                  "val": {k: round(s[k], 4) for k in ("roc_auc", "ap")}},
    "experiments": experiments,
    "next_steps": ["ML 파트 대표와 같은 검증 F1로 비교해 최종 모델을 정해요.",
                   "최종 모델과 기준이 정해진 뒤 테스트셋으로 한 번만 평가해요."],
}
config.MODEL_DIR.mkdir(exist_ok=True)
joblib.dump(model, config.MODEL_FILE)
pd.DataFrame({"user_id": val["user_id"], "churn": val["churn"], "prob": prob}).to_csv(config.VAL_FILE, index=False)
config.META_FILE.write_text(json.dumps(meta, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
print(json.dumps({k: meta[k] for k in ("threshold", "metrics", "answer_check", "train_val")}, ensure_ascii=False))

"""팀 최종 모델과 검증 자료를 다시 만들어요. 저장소 루트에서 python app/team_model.py로 실행해요."""
import json
import re
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import pandas as pd
import shap
from lightgbm import LGBMClassifier, early_stopping
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.impute import MissingIndicator, SimpleImputer
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix, f1_score, log_loss,
                             precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline

import config
import core

ROOT = config.BASE.parent
FINAL = "notebooks/final/01_final_model_selection.ipynb"
MODELING_A = "notebooks/modeling_a/06_threshold_selection.ipynb"
MODELING_B = "notebooks/modeling_b/12_final_model.ipynb"
GRID = np.round(np.arange(0.05, 0.96, 0.01), 2)
GAP = "session_gap_hours"
SEED = 42
OPTUNA_PARAMS = {"num_leaves": 21, "min_child_samples": 185, "subsample": 0.9119583115288965, "subsample_freq": 1,
                 "colsample_bytree": 0.5371483881145941, "reg_lambda": 0.0015202496154835764}
METRICS = ("f1", "recall", "precision", "roc_auc")
COUNTS = ("tp", "fn", "fp", "tn", "n")
TEST_NOTE = "팀 final/01 셀 10의 1회 평가를 그대로 재현 (선택·튜닝에 쓰지 않음)"


def notebook_matrix(raw, gap_fill):
    frame = raw.copy()
    frame["gap_missing"] = frame[GAP].isna().astype(int)
    frame[GAP] = frame[GAP].fillna(gap_fill)
    return frame


def fit_final(raw_train, raw_val, y_train, params):
    features = raw_train.columns.tolist()
    gap = features.index(GAP)
    prep = ColumnTransformer([
        ("before", "passthrough", features[:gap]),
        ("gap", SimpleImputer(strategy="median"), [GAP]),
        ("after", "passthrough", features[gap + 1:]),
        ("gap_missing", MissingIndicator(features="all"), [GAP]),
    ])
    gb = GradientBoostingClassifier(**params)
    pipe = Pipeline([("prep", prep), ("model", gb)]).fit(raw_train, y_train)

    # final/01 셀 3, 5처럼 별도로 학습해 열 순서와 확률까지 검산해요.
    gap_fill = raw_train[GAP].median()
    assert prep.named_transformers_["gap"].statistics_[0] == gap_fill
    x_train = notebook_matrix(raw_train, gap_fill)
    x_val = notebook_matrix(raw_val, gap_fill)
    np.testing.assert_array_equal(prep.transform(raw_train), x_train.to_numpy())
    np.testing.assert_array_equal(prep.transform(raw_val), x_val.to_numpy())
    reference = clone(gb).fit(x_train, y_train)
    val_prob = pipe.predict_proba(raw_val)[:, 1]
    reference_prob = reference.predict_proba(x_val)[:, 1]
    np.testing.assert_array_equal(val_prob, reference_prob)
    return pipe, val_prob, x_train, x_val, float(np.max(np.abs(val_prob - reference_prob)))


def fit_lightgbm(x_train, y_train, x_val, y_val, params):
    model = LGBMClassifier(n_estimators=2000, learning_rate=0.05, random_state=SEED, verbose=-1, **params)
    return model.fit(x_train, y_train, eval_X=(x_val,), eval_y=(y_val,),
                     eval_metric="binary_logloss", callbacks=[early_stopping(50, verbose=False)])


def best_threshold(y, prob):
    values = [f1_score(y, prob >= t) for t in GRID]
    return float(GRID[np.argmax(values)])


def scores(y, prob, threshold):
    pred = prob >= threshold
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"f1": f1_score(y, pred), "recall": recall_score(y, pred), "precision": precision_score(y, pred),
            "roc_auc": roc_auc_score(y, prob), "ap": average_precision_score(y, prob), "accuracy": accuracy_score(y, pred),
            "tp": int(tp), "fn": int(fn), "fp": int(fp), "tn": int(tn), "n": len(y)}


def published_scores(s):
    return {**{k: round(s[k], 4) for k in METRICS}, "fn": s["fn"], "fp": s["fp"]}


def baseline(y):
    pred = np.ones(len(y), dtype=int)
    return {"f1": round(f1_score(y, pred), 4), "accuracy": round(accuracy_score(y, pred), 4),
            "precision": round(precision_score(y, pred), 4), "recall": round(recall_score(y, pred), 4)}


def cell_outputs(path, cell):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))["cells"][cell]["outputs"]


def final_candidates():
    # modeling_b/12 셀 11이 출력한 후보 표(두 단으로 나뉘어 있어요)에 셀 7의 하이퍼파라미터를 붙여요.
    text = "".join(cell_outputs(MODELING_B, 11)[0]["data"]["text/plain"]).replace("\\", " ")
    table = pd.concat([pd.read_fwf(StringIO(part), index_col=0) for part in text.split("\n\n")], axis=1)
    log = "".join("".join(output["text"]) for output in cell_outputs(MODELING_B, 7))
    params = dict(re.findall(r"^(\S+) (\{.*\}) ", log, flags=re.MULTILINE))
    return table.assign(params=table["trial_id"].map(params)).set_index("model")


def threshold_candidates():
    # modeling_a/06 셀 12가 출력한 고정폭 표를 읽어 MLP도 팀 수치 그대로 실어요.
    table = "".join(cell_outputs(MODELING_A, 12)[0]["text"]).split("\n\n", 1)[0]
    return pd.read_fwf(StringIO(table)).set_index("model")


def candidate_rows(modeling_a, modeling_b, live_scores, chosen):
    rows = []
    for table, source in ((modeling_b, "modeling_b/12 셀 11"), (modeling_a, "modeling_a/06 셀 12")):
        for name, row in table.iterrows():
            metrics = {k: float(row[f"val_{k}"]) for k in METRICS}
            note = f"{source} · {row['trial_id']}" if "trial_id" in row else source
            if name in live_scores:
                measured = live_scores[name]
                assert published_scores(measured) == {**metrics, "fn": row["fn"], "fp": row["fp"]}, name
                metrics["ap"] = round(measured["ap"], 4)
            rows.append({"model": name, "threshold": float(row["threshold"]), **metrics,
                         "chosen": name == chosen, "note": note})
    return sorted(rows, key=lambda r: (not r["chosen"], -r["f1"]))


def learning_curve(gb, train_x, y_train, val_x, y_val, threshold):
    curve = {"n_trees": [], "train_logloss": [], "val_logloss": [], "val_f1": [],
             "note": f"나무를 한 그루씩 더할 때마다 학습·검증 손실과 기준 {threshold:g}에서의 검증 F1을 계산했어요."}
    stages = zip(gb.staged_predict_proba(train_x), gb.staged_predict_proba(val_x), strict=True)
    for n, (train_p, val_p) in enumerate(stages, start=1):
        curve["n_trees"].append(n)
        curve["train_logloss"].append(round(log_loss(y_train, train_p), 5))
        curve["val_logloss"].append(round(log_loss(y_val, val_p), 5))
        curve["val_f1"].append(round(f1_score(y_val, val_p[:, 1] >= threshold), 5))
    assert curve["n_trees"][-1] == gb.n_estimators_
    return curve


def shap_summary(gb, val_x, columns, prob):
    sv = shap.TreeExplainer(gb)(val_x)
    logits = np.log(prob / (1 - prob))
    error = float(np.max(np.abs(sv.base_values + sv.values.sum(axis=1) - logits)))
    assert error < 1e-9, error
    magnitudes = np.abs(sv.values).mean(axis=0)
    total = magnitudes.sum()
    rows = []
    for i, feature in enumerate(columns):
        with np.errstate(invalid="ignore"):
            corr = np.corrcoef(val_x[:, i], sv.values[:, i])[0, 1]
        rows.append({"feature": feature, "label": core.FEATURE_LABELS[feature], "mean_abs": float(magnitudes[i]),
                     "share": float(magnitudes[i] / total), "direction_corr": float(corr) if np.isfinite(corr) else None})
    return {"base_value": float(sv.base_values[0]), "n": len(val_x), "additivity_max_err": error,
            "mean_abs": sorted(rows, key=lambda r: -r["mean_abs"])}


def error_by_active_days(val, pred):
    frame = val[["n_active_days", "churn"]].assign(pred=pred)
    segments = pd.cut(frame.n_active_days, [0, 1, 2, 3, 5, 8],
                      labels=["1일", "2일", "3일", "4~5일", "6~8일"], include_lowest=True)
    rows = []
    for segment, group in frame.groupby(segments, observed=True):
        churn = group.churn == 1
        rows.append({"segment": segment, "n": len(group), "churn_rate": float(churn.mean()),
                     "pred_rate": float(group.pred.mean()), "fn": int((churn & ~group.pred).sum()),
                     "fp": int((~churn & group.pred).sum())})
    assert sum(r["n"] for r in rows) == len(val)
    return rows


def answer_check(train, val, features, window, model, prob, threshold):
    rules = core.build_answer_rules(train, train[features].median().to_dict(), window)
    rows = []
    for user in val.itertuples(index=False):
        answers, _ = core._answers_from_row(user)
        made = core._recalled_features(**answers, rules=rules)
        rows.append(core._complete_answer_row(made, rules["medians"]))
    recalled = model.predict_proba(pd.DataFrame(rows, columns=features))[:, 1]
    diff = np.abs(recalled - prob)
    return {"median_abs_diff": float(np.median(diff)), "p95_abs_diff": float(np.quantile(diff, 0.95)),
            "flips": int(np.count_nonzero((recalled >= threshold) != (prob >= threshold))), "n": len(val)}


def main():
    table = pd.read_csv(config.DATA_CSV)
    train, val, test = core.team_split(table)
    assert (len(train), len(val), len(test)) == (41854, 8969, 8969)
    assert list(train["user_id"].head(3)) == ["u:itjc", "u:iSNN", "u:diur"]
    features = [c for c in table if c not in ("user_id", "churn")]
    assert len(features) == 17 and val["churn"].sum() == 5164
    y_train, y_val = train.churn.to_numpy(), val.churn.to_numpy()
    modeling_a = threshold_candidates()
    modeling_b = final_candidates()
    gb_name, lgbm_name = "Gradient Boosting", "LightGBM Optuna"
    trial = modeling_b.loc[gb_name]
    assert trial["trial_id"] == "GB-R2-02" and trial["selected"] == "Y"
    params = {"random_state": SEED, **json.loads(trial["params"])}
    pipe, prob, x_train, x_val, parity_error = fit_final(train[features], val[features], y_train, params)
    threshold = best_threshold(y_val, prob)
    assert threshold == trial["threshold"] == 0.38
    val_scores = scores(y_val, prob, threshold)
    assert tuple(published_scores(val_scores).values()) == (0.7774, 0.9200, 0.6730, 0.7608, 413, 2308)

    optuna = fit_lightgbm(x_train, y_train, x_val, y_val, OPTUNA_PARAMS)
    lgbm_prob = optuna.predict_proba(x_val)[:, 1]
    lgbm_threshold = best_threshold(y_val, lgbm_prob)
    assert lgbm_threshold == modeling_a.loc[lgbm_name, "threshold"] == 0.42 and optuna.best_iteration_ == 124
    lgbm_scores = scores(y_val, lgbm_prob, lgbm_threshold)
    assert tuple(published_scores(lgbm_scores).values()) == (0.7792, 0.8985, 0.6879, 0.7633, 524, 2105)
    leaves = fit_lightgbm(x_train, y_train, x_val, y_val, {"num_leaves": 7})
    leaves_prob = leaves.predict_proba(x_val)[:, 1]
    leaves_threshold = best_threshold(y_val, leaves_prob)
    assert leaves_threshold == modeling_a.loc["LightGBM leaves 7", "threshold"] and leaves.best_iteration_ == 438
    live_scores = {gb_name: val_scores, lgbm_name: lgbm_scores,
                   "LightGBM leaves 7": scores(y_val, leaves_prob, leaves_threshold)}

    # final/01 셀 7의 선택은 반올림 전 검증 점수만 사용해요.
    reps = [(gb_name, threshold, val_scores), (lgbm_name, lgbm_threshold, lgbm_scores)]
    best_f1 = max(s["f1"] for _, _, s in reps)
    chosen, _, _ = max((rep for rep in reps if rep[2]["f1"] >= best_f1 - 0.01), key=lambda rep: rep[2]["recall"])
    assert chosen == gb_name

    # 여기부터 Test는 final/01 셀 10의 발표용 수치 재현에만 사용해요.
    y_test = test.churn.to_numpy()
    test_scores = scores(y_test, pipe.predict_proba(test[features])[:, 1], threshold)
    x_test = notebook_matrix(test[features], train[GAP].median())
    lgbm_test = scores(y_test, optuna.predict_proba(x_test)[:, 1], lgbm_threshold)
    assert tuple(published_scores(test_scores).values()) == (0.7780, 0.9171, 0.6755, 0.7578, 428, 2275)
    assert tuple(published_scores(lgbm_test).values()) == (0.7781, 0.8919, 0.6900, 0.7589, 558, 2069)
    rep_test = {gb_name: test_scores, lgbm_name: lgbm_test}
    selection = {"rule": "Val F1 최고, 0.01 이내면 재현율 높은 모델", "chosen": chosen,
                 "rows": [{"model": name, "threshold": t, "val": published_scores(s),
                           "test": published_scores(rep_test[name]), "chosen": name == chosen}
                          for name, t, s in reps],
                 "source": ["docs/modeling_rules.md#4", f"{FINAL}#cell=5", f"{FINAL}#cell=7", f"{FINAL}#cell=10",
                            f"{MODELING_B}#cell=11", f"{MODELING_A}#cell=12"]}

    prep, gb = pipe.named_steps["prep"], pipe.named_steps["model"]
    train_x, val_x = prep.transform(train[features]), prep.transform(val[features])
    train_prob = gb.predict_proba(train_x)[:, 1]
    window = json.loads(config.ANSWER_WINDOW_FILE.read_text(encoding="utf-8"))
    meta = {
        "features": features, "threshold": threshold, "temporary": False,
        "model": {"name": gb_name, "trial_id": trial["trial_id"], "params": params,
                  "n_trees": gb.n_estimators_, "source": [f"{MODELING_B}#cell=7", f"{MODELING_B}#cell=9",
                                                          f"{FINAL}#cell=3", f"{FINAL}#cell=5"]},
        "metrics": {k: round(val_scores[k], 4) for k in ("roc_auc", "ap", "recall", "precision", "f1", "accuracy")},
        "confusion": {name: {k: s[k] for k in COUNTS} for name, s in (("val", val_scores), ("test", test_scores))},
        "test": {**published_scores(test_scores), "accuracy": round(test_scores["accuracy"], 4),
                 **{k: test_scores[k] for k in COUNTS}, "note": TEST_NOTE},
        "baseline": {"rule": "모두 이탈로 예측", "val": baseline(y_val), "test": baseline(y_test)},
        "selection": selection, "experiments": candidate_rows(modeling_a, modeling_b, live_scores, chosen),
        "learning_curve": learning_curve(gb, train_x, y_train, val_x, y_val, threshold),
        "shap": shap_summary(gb, val_x, x_val.columns, prob),
        "error_by_active_days": error_by_active_days(val, prob >= threshold),
        "answer_window": window, "answer_check": answer_check(train, val, features, window, pipe, prob, threshold),
        "threshold_reason": (f"검증셋에서 기준을 {GRID[0]:.0%}부터 {GRID[-1]:.0%}까지 1%p씩 바꿔 봤어요. "
                             f"Gradient Boosting의 이탈 F1이 가장 높은 첫 기준인 {threshold:.0%}를 골랐어요."),
        "train_val": {"train": {"roc_auc": round(roc_auc_score(y_train, train_prob), 4),
                                "ap": round(average_precision_score(y_train, train_prob), 4)},
                      "val": {k: round(val_scores[k], 4) for k in ("roc_auc", "ap")}},
        "next_steps": ["실제 기록과 여섯 답의 판정이 엇갈리는 학습자를 살펴 질문을 다듬어요.",
                       "저녁 알림이 학습 복귀에 도움이 되는지 A/B 실험으로 확인해요.",
                       "꾸준히 연습하다가 이탈한 학습자를 더 잘 찾을 수 있는 학습 패턴을 살펴봐요."],
    }
    predictions = pd.DataFrame({"user_id": val.user_id, "churn": y_val, "prob": prob})
    config.MODEL_DIR.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=config.MODEL_DIR) as tmp:
        directory = Path(tmp)
        joblib.dump(pipe, directory / config.MODEL_FILE.name)
        predictions.to_csv(directory / config.VAL_FILE.name, index=False)
        (directory / config.META_FILE.name).write_text(json.dumps(meta, ensure_ascii=False, indent=2, allow_nan=False),
                                                       encoding="utf-8")
        for path in (config.MODEL_FILE, config.VAL_FILE, config.META_FILE):
            (directory / path.name).replace(path)
    print(json.dumps({"chosen": chosen, "threshold": threshold, "metrics": meta["metrics"],
                      "test": meta["test"], "val_probability_max_diff": parity_error,
                      "gap_train_median": train[GAP].median(), "lgbm_best_iteration": optuna.best_iteration_,
                      "shap_additivity_max_err": meta["shap"]["additivity_max_err"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()

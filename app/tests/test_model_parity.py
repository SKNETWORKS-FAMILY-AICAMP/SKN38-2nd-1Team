"""팀의 최종 노트북과 앱에서 실제로 읽는 모델·검증 결과를 대조해요."""
import json

import joblib
import numpy as np
import pandas as pd
import pytest
import shap
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix, f1_score, log_loss,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

import config
import core
from components.home import pick_learners


@pytest.fixture(scope="module")
def splits():
    data = pd.read_csv(config.DATA_CSV).sort_values("user_id").reset_index(drop=True)
    train, rest = train_test_split(data, test_size=0.3, stratify=data.churn, random_state=42)
    val, test = train_test_split(rest, test_size=0.5, stratify=rest.churn, random_state=42)
    assert (len(train), len(val), len(test)) == (41854, 8969, 8969)
    assert list(train.user_id.head(3)) == ["u:itjc", "u:iSNN", "u:diur"]
    return tuple(frame.set_index("user_id") for frame in (train, val, test))


@pytest.fixture(scope="module")
def pipeline():
    return joblib.load(config.MODEL_FILE)


@pytest.fixture(scope="module")
def meta():
    return json.loads(config.META_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def notebook_reference(splits):
    # notebooks/final/01_final_model_selection.ipynb 셀 3, 5의 수동 전처리와 학습
    train, _, _ = splits
    gap_fill = train.session_gap_hours.median()
    matrices = []
    for frame in splits:
        x = frame.drop(columns="churn")
        x["gap_missing"] = x.session_gap_hours.isna().astype(int)
        x["session_gap_hours"] = x.session_gap_hours.fillna(gap_fill)
        matrices.append(x)
    model = GradientBoostingClassifier(random_state=42, learning_rate=0.05, max_depth=2, max_features=None,
                                       min_samples_leaf=200, n_estimators=300, subsample=0.7)
    model.fit(matrices[0], train.churn.to_numpy())
    return model, matrices


def test_saved_pipeline_and_predictions_equal_notebook(meta, pipeline, splits, notebook_reference):
    train, val, _ = splits
    model, (_, x_val, _) = notebook_reference
    raw = val.drop(columns="churn")
    assert isinstance(pipeline, Pipeline) and list(pipeline.named_steps) == ["prep", "model"]
    assert isinstance(pipeline["prep"], ColumnTransformer) and isinstance(pipeline["model"], GradientBoostingClassifier)
    assert list(raw) == meta["features"] and len(raw.columns) == 17
    assert list(x_val) == [*raw.columns, "gap_missing"]
    params = model.get_params()
    assert pipeline["model"].get_params() == params
    published_params = ("random_state", "learning_rate", "max_depth", "max_features", "min_samples_leaf", "n_estimators", "subsample")
    assert meta["model"]["params"] == {k: params[k] for k in published_params}
    transformed = pipeline["prep"].transform(raw)
    np.testing.assert_array_equal(transformed, x_val.to_numpy())
    missing_gap = raw.session_gap_hours.isna()
    assert missing_gap.any()
    assert (transformed[missing_gap, raw.columns.get_loc("session_gap_hours")] == train.session_gap_hours.median()).all()

    reference_prob = model.predict_proba(x_val)[:, 1]
    np.testing.assert_array_equal(pipeline.predict_proba(raw)[:, 1], reference_prob)
    # 기록된 십진 확률을 원래 float와 같은 정밀도로 읽어요.
    exported = pd.read_csv(config.VAL_FILE, converters={"prob": float})
    assert list(exported) == ["user_id", "churn", "prob"]
    np.testing.assert_array_equal(exported.user_id, val.index)
    np.testing.assert_array_equal(exported.churn, val.churn)
    np.testing.assert_array_equal(exported.prob, reference_prob)


def test_val_threshold_and_final_evaluation(meta, splits, notebook_reference):
    _, val, test = splits
    model, (_, x_val, x_test) = notebook_reference
    val_prob = model.predict_proba(x_val)[:, 1]
    grid = np.round(np.arange(0.05, 0.96, 0.01), 2)
    threshold = grid[np.argmax([f1_score(val.churn, val_prob >= t) for t in grid])]
    assert meta["threshold"] == threshold == 0.38
    # Test 점수는 팀이 확정한 모델·기준의 final/01 셀 10 출력과 대조해요.
    assert meta["test"]["note"] == "팀 final/01 셀 10의 1회 평가를 그대로 재현 (선택·튜닝에 쓰지 않음)"
    chosen = next(row for row in meta["selection"]["rows"] if row["chosen"])
    for name, frame, prob, published in [
        ("val", val, val_prob, (0.7774, 0.9200, 0.6730, 0.7608, 413, 2308)),
        ("test", test, model.predict_proba(x_test)[:, 1], (0.7780, 0.9171, 0.6755, 0.7578, 428, 2275)),
    ]:
        y, pred = frame.churn, prob >= threshold
        tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
        counts = {"tp": tp, "fn": fn, "fp": fp, "tn": tn, "n": len(frame)}
        metrics = {"f1": round(f1_score(y, pred), 4), "recall": round(recall_score(y, pred), 4),
                   "precision": round(precision_score(y, pred), 4), "roc_auc": round(roc_auc_score(y, prob), 4)}
        assert (*metrics.values(), fn, fp) == published
        assert chosen[name] == {**metrics, "fn": fn, "fp": fp}
        assert meta["confusion"][name] == counts
        metrics["accuracy"] = round(accuracy_score(y, pred), 4)
        if name == "val":
            assert meta["metrics"] == {**metrics, "ap": round(average_precision_score(y, prob), 4)}
        else:
            assert meta["test"] == {**metrics, **counts, "note": meta["test"]["note"]}


def test_predict_missing_gap_and_missing_column(splits, notebook_reference):
    _, val, _ = splits
    model, (_, x_val, _) = notebook_reference
    raw = val.loc[val.session_gap_hours.isna()].drop(columns="churn").iloc[:1]
    np.testing.assert_array_equal(core.predict(raw), model.predict_proba(x_val.loc[raw.index])[:, 1])
    with pytest.raises(KeyError, match="session_gap_hours"):
        core.predict(raw.drop(columns="session_gap_hours"))


@pytest.mark.parametrize("count", [-1, config.INPUT_MAX + 1, 1.5])
def test_invalid_daily_counts_have_a_clear_error(count):
    days = [0] * config.INPUT_DAYS
    days[0] = count
    with pytest.raises(ValueError, match="정수"):
        core.features_from_input(days)


@pytest.fixture(scope="module")
def validation_shap(pipeline, splits):
    raw = splits[1].drop(columns="churn")
    transformed = pipeline["prep"].transform(raw)
    sv = shap.TreeExplainer(pipeline["model"])(transformed)
    columns = [*raw, "gap_missing"]
    matrix = pd.DataFrame(np.asarray(transformed), index=raw.index, columns=columns)
    values = pd.DataFrame(sv.values, index=raw.index, columns=columns)
    return matrix, values, sv.base_values


def test_population_shap_matches_all_features_and_notebook(meta, pipeline, splits, validation_shap):
    matrix, values, bases = validation_shap
    summary = meta["shap"]
    rows = summary["mean_abs"]
    assert summary["n"] == len(values) == 8969
    np.testing.assert_allclose(bases, summary["base_value"], atol=1e-9, rtol=0)
    prob = pipeline.predict_proba(splits[1].drop(columns="churn"))[:, 1]
    errors = np.abs(values.sum(axis=1) + bases - np.log(prob / (1 - prob)))
    assert errors.max() < 1e-9 and 0 <= summary["additivity_max_err"] < 1e-9
    assert summary["additivity_max_err"] == pytest.approx(errors.max(), abs=1e-15)

    means = values.abs().mean()
    assert len(rows) == len(means) == 18
    assert {r["feature"] for r in rows} == set(matrix)
    assert [r["mean_abs"] for r in rows] == sorted((r["mean_abs"] for r in rows), reverse=True)
    for row in rows:
        f = row["feature"]
        assert row["label"] == core.FEATURE_LABELS[f]
        assert row["mean_abs"] == pytest.approx(means[f], abs=5e-6)
        assert row["share"] == pytest.approx(means[f] / means.sum(), abs=5e-6)
        if values[f].nunique() == 1:
            assert row["direction_corr"] is None
        else:
            assert row["direction_corr"] == pytest.approx(matrix[f].corr(values[f]), abs=5e-6)

    # notebooks/final/02_final_model_interpretation.ipynb 셀 5의 검증셋 출력
    assert [(r["feature"], round(r["mean_abs"], 3)) for r in rows[:10]] == [
        ("n_active_days", 0.320), ("hours_since_last", 0.282), ("span_days", 0.161),
        ("sessions_last48h", 0.156), ("n_lexemes", 0.115), ("n_sessions", 0.112),
        ("hist_seen_max", 0.109), ("delta_median_days", 0.105), ("session_gap_hours", 0.060), ("n_rows", 0.054),
    ]
    assert [round(r["direction_corr"], 3) for r in rows[:4]] == [-0.971, 0.922, -0.654, -0.793]


def test_learner_explanations_fold_gap_and_add_to_log_odds(meta, splits, validation_shap):
    _, values, _ = validation_shap
    raw = splits[1].drop(columns="churn")
    learners = pick_learners()
    assert len(learners) == 3
    for uid in [*learners, *raw.sample(n=20, random_state=42).index]:
        X = raw.loc[[uid]]
        expected = values.loc[uid].copy()
        expected["session_gap_hours"] += expected.pop("gap_missing")
        items = core.explain(X, top=len(X.columns))
        assert len(items) == len(expected) and {item["feature"] for item in items} == set(X)
        strengths = [abs(item["shap"]) for item in items]
        assert strengths == sorted(strengths, reverse=True)
        for item in items:
            f = item["feature"]
            assert item["shap"] == pytest.approx(expected[f], abs=1e-12)
            assert item["direction"] == ("이탈 쪽" if expected[f] > 0 else "유지 쪽")
            assert item["label"] == core.FEATURE_LABELS[f]
            if pd.isna(X.at[uid, f]):
                assert pd.isna(item["value"])
            else:
                assert item["value"] == X.at[uid, f]
        probability = core.predict(X)[0]
        total = meta["shap"]["base_value"] + sum(item["shap"] for item in items)
        assert total == pytest.approx(np.log(probability / (1 - probability)), rel=0, abs=1e-9)


def test_learning_curve_uses_each_boosting_stage(meta, pipeline, splits):
    train, val, _ = splits
    curve = meta["learning_curve"]
    assert curve["n_trees"] == list(range(1, 301)) and curve["note"]
    stages = [pipeline["model"].staged_predict_proba(pipeline["prep"].transform(d.drop(columns="churn")))
              for d in (train, val)]
    expected = {"train_logloss": [], "val_logloss": [], "val_f1": []}
    for train_p, val_p in zip(*stages, strict=True):
        expected["train_logloss"].append(round(log_loss(train.churn, train_p), 5))
        expected["val_logloss"].append(round(log_loss(val.churn, val_p), 5))
        expected["val_f1"].append(round(f1_score(val.churn, val_p[:, 1] >= 0.38), 5))
    for metric, series in expected.items():
        assert curve[metric] == series


def test_errors_follow_active_day_segments(meta, splits, pipeline):
    val = splits[1]
    flagged = pipeline.predict_proba(val.drop(columns="churn"))[:, 1] >= meta["threshold"]
    segments = [("1일", 1, 1), ("2일", 2, 2), ("3일", 3, 3), ("4~5일", 4, 5), ("6~8일", 6, 8)]
    for row, (name, low, high) in zip(meta["error_by_active_days"], segments, strict=True):
        members = val.n_active_days.between(low, high)
        actual, predicted = val.churn[members].eq(1), flagged[members]
        assert row["segment"] == name and row["n"] == len(actual)
        assert row["churn_rate"] == pytest.approx(actual.mean(), abs=0.0005)
        assert row["pred_rate"] == pytest.approx(predicted.mean(), abs=0.0005)
        assert row["fn"] == (actual & ~predicted).sum()
        assert row["fp"] == (~actual & predicted).sum()


def test_baseline_and_selection_contract(meta, splits):
    assert meta["temporary"] is False
    model = meta["model"]
    assert (model["family"], model["name"], model["trial_id"], model["n_trees"]) == (
        "ML", "Gradient Boosting", "GB-R2-02", 300)
    assert model["source"] and meta["selection"]["source"]
    assert meta["baseline"]["rule"] == "모두 이탈로 예측"
    for name, frame in zip(("val", "test"), splits[1:], strict=True):
        baseline = meta["baseline"][name]
        for key, metric in (("f1", f1_score), ("accuracy", accuracy_score),
                            ("precision", precision_score), ("recall", recall_score)):
            assert round(baseline[key], 4) == round(metric(frame.churn, np.ones(len(frame))), 4)

    # notebooks/modeling_b/12_final_model.ipynb 셀 11과 notebooks/modeling_a/06_threshold_selection.ipynb 셀 12에
    # 출력한 후보별 최적 기준과 검증 점수
    expected = {
        ("ML", "Gradient Boosting"): (0.38, 0.7774, 0.9200, 0.6730, 0.7608),
        ("ML", "Random Forest"): (0.41, 0.7778, 0.9018, 0.6837, 0.7605),
        ("ML", "Logistic Regression"): (0.41, 0.7734, 0.9129, 0.6708, 0.7523),
        ("DL", "LightGBM Optuna"): (0.42, 0.7792, 0.8985, 0.6879, 0.7633),
        ("DL", "LightGBM leaves 7"): (0.43, 0.7772, 0.8881, 0.6910, 0.7623),
        ("DL", "MLP 64-32+ES"): (0.41, 0.7765, 0.8943, 0.6861, 0.7611),
    }
    experiments = meta["experiments"]
    assert len(experiments) == len(expected) == 6
    assert {(r["family"], r["model"]): tuple(round(r[k], 4) for k in ("threshold", "f1", "recall", "precision", "roc_auc"))
            for r in experiments} == expected
    assert [r["model"] for r in experiments if r["chosen"]] == ["Gradient Boosting"]
    representatives = meta["selection"]["rows"]
    assert {(r["family"], r["model"]) for r in representatives} == {("ML", "Gradient Boosting"), ("DL", "LightGBM Optuna")}
    assert meta["selection"]["rule"] == "Val F1 최고, 0.01 이내면 재현율 높은 모델"
    for row in representatives:
        scores = tuple(round(row["val"][k], 4) for k in ("f1", "recall", "precision", "roc_auc"))
        assert (row["threshold"], *scores) == expected[row["family"], row["model"]]
    dl = next(r for r in representatives if r["family"] == "DL")
    assert (dl["val"]["fn"], dl["val"]["fp"]) == (524, 2105)
    assert tuple(round(dl["test"][k], 4) for k in ("f1", "recall", "precision", "roc_auc", "fn", "fp")) == (
        0.7781, 0.8919, 0.6900, 0.7589, 558, 2069)
    best_f1 = max(r["val"]["f1"] for r in representatives)
    pool = [r for r in representatives if best_f1 - r["val"]["f1"] <= 0.01]
    chosen = max(pool, key=lambda r: r["val"]["recall"])
    assert [r for r in representatives if r["chosen"]] == [chosen]
    assert meta["selection"]["chosen"] == f'{chosen["family"]} · {chosen["model"]}' == "ML · Gradient Boosting"

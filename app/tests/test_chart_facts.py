import json
import math
import re
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

APP = Path(__file__).resolve().parents[1]
# Independent four-decimal anchors for the full validation set in the DL representative (LightGBM Optuna, DL-17).
ALL_MEANS = {
    "n_active_days": 0.349, "hours_since_last": 0.2382, "span_days": 0.1694, "sessions_last48h": 0.1595,
    "n_sessions": 0.1374, "delta_median_days": 0.1026, "hist_seen_max": 0.096, "n_lexemes": 0.0885,
    "session_gap_hours": 0.0536, "accuracy": 0.0469, "n_rows": 0.0455, "obs_days": 0.0432,
    "hist_accuracy": 0.0298, "n_attempts": 0.0247, "sessions_prev48h": 0.0166, "sessions_per_active_day": 0.0111,
    "n_languages": 0.0008, "gap_missing": 0.0005,
}
INPUT_SHA256 = "0d7dc915a6563187da0ac9cacf8f282da3f23053b51bfdc644bba807b69db4c1"


@pytest.fixture(scope="module")
def facts():
    return json.loads((APP / "chart_facts.json").read_text(encoding="utf-8"))


def test_sources_and_ownership(facts):
    assert facts["exporter_version"]
    assert re.fullmatch(r"[0-9a-f]{64}", facts["source_sha256"])
    story = json.loads((APP / "story_facts.json").read_text(encoding="utf-8"))
    assert facts.keys().isdisjoint(story)
    comparison = facts["model_comparison"]
    for group in [comparison[k] for k in ("baseline", "mlp", "boosting", "ml_cv")] + [
        facts["selection"], facts["gain"], facts["shap"],
    ]:
        source = group["source"]
        assert source["branch"] == "origin/main"
        assert source["commit"] == "e37de8f9cacf3de4932f879b5f99c1256a4eb641"
        assert source["input_sha256"] == INPUT_SHA256
        assert source["cells"] and all(re.fullmatch(r"origin/main:notebooks/.+\.ipynb#cell=\d+", c)
                                       for c in source["cells"])
        assert source["split"] and source["model"] and source["unit"]
    assert "waterfalls" not in facts  # leaves-31 waterfalls no longer match the SHAP model and were never on screen
    for key in ("gain", "shap"):
        assert facts[key]["source"]["method"] == "recompute"
        assert "--check" in facts[key]["source"]["recompute"]
    assert facts["team_split"] == {"seed": 42, "train_n": 41854, "val_n": 8969, "test_n": 8969, "threshold": 0.5}
    private = json.dumps(facts)
    assert '"user_id"' not in private and '"u:' not in private


def test_model_comparisons(facts):
    c = facts["model_comparison"]
    assert [(r["id"], r["val_f1"], r["val_roc_auc"]) for r in c["baseline"]["rows"]] == [
        ("dummy", 0.7308, 0.5), ("DL-00", 0.7651, 0.7530), ("DL-01", 0.7681, 0.7561),
    ]
    assert [(r["id"], r["val_f1"]) for r in c["mlp"]["rows"]] == [
        ("DL-02", 0.7657), ("DL-03", 0.7662), ("DL-04", 0.7643),
        ("DL-05", 0.7677), ("DL-06", 0.7679), ("DL-07", 0.7683),
    ]
    assert [(r["id"], r["val_f1"], r["val_roc_auc"], r["gap"]) for r in c["boosting"]["rows"]] == [
        ("DL-09", 0.7579, 0.7495, 0.0769), ("DL-10", 0.7668, 0.7601, 0.0196),
        ("DL-11", 0.7689, 0.7623, 0.0020), ("DL-12", 0.7677, 0.7614, 0.0051),
        ("DL-13", 0.7669, 0.7616, 0.0166), ("DL-14", 0.7698, 0.7623, 0.0031),
        ("DL-15", 0.7689, 0.7626, 0.0076), ("DL-16", 0.7684, 0.7616, 0.0124),
        ("DL-17", 0.7683, 0.7633, 0.0051),
    ]
    assert c["gap_cutoff"] == 0.05 and c["winner_minus_lr"] == 0.0047
    assert c["overfit"]["title"] == "학습 F1에서 검증 F1을 뺀 차이" and c["overfit"]["cell"].endswith("#cell=13")
    assert [r["abbreviation"] for r in c["ml_cv"]["rows"]] == ["GB", "LR", "RF", "KNN", "DT"]


def test_selection_follows_team_rule(facts):
    sel = facts["selection"]
    assert [(r["model"], r["threshold"], r["val_f1"], r["val_recall"], r["fn"], r["fp"]) for r in sel["rows"]] == [
        ("MLP 64-32+ES", 0.41, 0.7765, 0.8943, 546, 2113), ("LightGBM leaves 7", 0.43, 0.7772, 0.8881, 578, 2051),
        ("LightGBM Optuna", 0.42, 0.7792, 0.8985, 524, 2105),
    ]
    assert sel["chosen"] == "LightGBM Optuna" and sel["source"]["cells"][-2].endswith("06_threshold_selection.ipynb#cell=13")
    assert sel["confusion"] == [{"threshold": 0.5, "fn": 882, "fp": 1700, "tp": 4282},
                                {"threshold": 0.42, "fn": 524, "fp": 2105, "tp": 4640}]


def test_gain_uses_the_representative_for_all_features(facts):
    gain = facts["gain"]
    assert (gain["model_id"], gain["model"], gain["num_leaves"], gain["n_trees"], gain["val_f1"]) == (
        "DL-17", "LightGBM Optuna", 21, 124, 0.7683)
    rows = gain["rows"]
    assert len(rows) == 18 and {r["feature"] for r in rows} == set(ALL_MEANS)
    assert rows[-1]["feature"] == "gap_missing" and rows[-1]["label"] == "연습 간격 기록 없음"
    assert gain["source"]["labels"]["gap_missing"]["cell"].endswith("01_data_preprocessing.ipynb#cell=10")
    assert [(r["feature"], r["display_percent"]) for r in rows[:8]] == [
        ("n_active_days", "31.6"), ("n_sessions", "13.2"), ("hours_since_last", "10.4"), ("span_days", "10.2"),
        ("sessions_last48h", "9.3"), ("n_lexemes", "5.7"), ("delta_median_days", "3.8"), ("hist_seen_max", "3.1"),
    ]
    assert all(a["gain_percent"] >= b["gain_percent"] for a, b in zip(rows, rows[1:]))
    total = math.fsum(r["raw_gain"] for r in rows)
    for r in rows:
        assert r["gain_percent"] == pytest.approx(100 * r["raw_gain"] / total, abs=1e-12)
        assert r["display_percent"] == format(r["gain_percent"], ".1f")
        assert re.search("[가-힣]", r["label"])


def check_additivity(series):
    sums = defaultdict(list)
    for p in series["points"]:
        sums[p["row_id"]].append(p["shap"])
    margins = {m["row_id"]: m["raw_margin"] for m in series["margins"]}
    assert sums.keys() == margins.keys()
    for row_id, values in sums.items():
        error = abs(series["expected_value"] + math.fsum(values) - margins[row_id])
        assert error <= 1e-6, f"SHAP additivity at validation row {row_id}"


def check_means(series):
    grouped = defaultdict(list)
    for p in series["points"]:
        grouped[p["feature"]].append(abs(p["shap"]))
    assert set(grouped) == set(ALL_MEANS)
    for r in series["means"]:
        feature = r["feature"]
        assert round(r["mean_abs_all"], 4) == ALL_MEANS[feature]
        sample = grouped[feature]
        assert len(sample) == 600
        assert abs(math.fsum(sample) / len(sample) - r["mean_abs_sample"]) <= 1e-12, f"sample SHAP mean for {feature}"


def test_shap_sample_and_full_validation_means(facts):
    s = facts["shap"]
    assert (s["model"], s["num_leaves"], s["n_trees"], s["shape"], s["seed"], s["sample_size"]) == (
        "LightGBM Optuna", 21, 124, [8969, 18], 42, 600)
    ids = set(np.random.default_rng(42).choice(8969, size=600, replace=False).tolist())
    assert len(s["margins"]) == 600 and {r["row_id"] for r in s["margins"]} == ids
    assert len(s["points"]) == 10800
    by_row = defaultdict(set)
    for p in s["points"]:
        assert set(p) == {"row_id", "feature", "value", "shap"} and type(p["row_id"]) is int
        assert math.isfinite(p["value"]) and math.isfinite(p["shap"])
        by_row[p["row_id"]].add(p["feature"])
    assert set(by_row) == ids and all(features == set(ALL_MEANS) for features in by_row.values())
    assert [m["feature"] for m in s["means"]] == list(ALL_MEANS)
    assert [round(m["mean_abs_all"], 2) for m in s["means"][:5]] == [0.35, 0.24, 0.17, 0.16, 0.14]
    check_additivity(s)
    check_means(s)


def test_shap_feature_swap_fails_means(facts):
    s = deepcopy(facts["shap"])
    other = {"n_active_days": "hours_since_last", "hours_since_last": "n_active_days"}
    original = {(p["row_id"], p["feature"]): p["shap"] for p in facts["shap"]["points"] if p["feature"] in other}
    for p in s["points"]:
        if p["feature"] in other:
            p["shap"] = original[(p["row_id"], other[p["feature"]])]
    check_additivity(s)
    with pytest.raises(AssertionError, match="sample SHAP mean"):
        check_means(s)


def test_shap_sign_flip_fails_additivity(facts):
    s = deepcopy(facts["shap"])
    point = max(s["points"], key=lambda p: abs(p["shap"]))
    point["shap"] *= -1
    check_means(s)
    with pytest.raises(AssertionError, match="SHAP additivity"):
        check_additivity(s)

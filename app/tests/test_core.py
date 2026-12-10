import sys
from math import isnan
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import config  # noqa: E402
import core  # noqa: E402


def test_metrics_at_threshold_ends():
    low, high = core.metrics_at(0.0), core.metrics_at(1.01)
    assert low["recall"] == 1 and low["missed"] == 0
    assert high["flagged"] == 0 and high["precision"] is None and high["missed"] == high["n_churn"]


def test_features_from_input():
    X, filled = core.features_from_input([3, 0, 1, 0])
    assert list(X.columns) == core.features() and len(X) == 1
    assert X["sessions_last48h"].iloc[0] == 3 and X["sessions_prev48h"].iloc[0] == 1
    assert X["hours_since_last"].iloc[0] == 12
    assert "n_sessions" in filled and "sessions_last48h" not in filled
    assert 0 <= core.predict(X)[0] <= 1


def test_features_from_input_edges():
    assert core.features_from_input([0] * config.INPUT_DAYS) == (None, [])
    for bad in ([1, 1], [-1, 0, 0, 0], [-0.5, 1, 0, 0], [1.5, 0, 0, 0], [config.INPUT_MAX + 1, 0, 0, 0],
                [True, 0, 0, 0], [None, 0, 0, 0], [float("nan"), 0, 0, 0], ["두 번", 0, 0, 0]):
        with pytest.raises(ValueError, match="정수"):
            core.features_from_input(bad)


def test_user_features_matches_val_prob():
    val = core.load_val().iloc[0]
    prob = core.predict(core.user_features(val["user_id"]))[0]
    assert abs(prob - val["prob"]) < 1e-9


def test_answer_rules_and_clock():
    from datetime import datetime, timedelta, timezone

    rules = core.answer_rules()
    assert rules["count_p99"] == [24, 24, 35]
    assert [round(rules["accuracy_medians"][i], 4) for i in range(4)] == [0.6062, 0.8166, 0.9059, 0.9810]
    assert round(rules["medians"]["accuracy"], 4) == 0.9091
    assert rules["medians"]["session_gap_hours"] == 0.190556
    now = datetime(2026, 12, 8, 19, 15, tzinfo=timezone(timedelta(hours=9)))
    slots = core.answer_slots(now)
    assert len(slots) == 8 and slots[0][1] == now
    assert all(end - start == timedelta(days=1) for start, end in slots[:-1])
    assert all(older[1] == newer[0] for newer, older in zip(slots, slots[1:]))
    assert slots[-1][1] - slots[-1][0] == timedelta(hours=21, minutes=46, seconds=56)


def test_six_answers_demo_and_skips():
    X, mine, warnings = core.features_from_answers(range(6), [10, 10, 3], 1, 2)
    assert list(X.columns) == core.features() and len(mine) == 10 and not warnings
    assert X.at[0, "n_sessions"] == 23 and X.at[0, "sessions_per_active_day"] == 23 / 6
    assert X.at[0, "obs_days"] == 5.5 and X.at[0, "span_days"] == 5
    assert X.at[0, "hours_since_last"] == 12
    assert X.at[0, "session_gap_hours"] == core.train_medians()["session_gap_hours"]
    assert "session_gap_hours" not in mine and len(set(X) - set(mine)) == 7
    X, mine, warnings = core.features_from_answers([0], [1, None, None])
    assert len(mine) == 8 and not warnings
    assert X.at[0, "span_days"] == 0 and X.at[0, "sessions_prev48h"] == 0
    assert isnan(X.at[0, "session_gap_hours"]) and 0 <= core.predict(X)[0] <= 1
    assert X.at[0, "accuracy"] == core.train_medians()["accuracy"]
    assert X.at[0, "n_languages"] == core.train_medians()["n_languages"]
    X, _, _ = core.features_from_answers([0], [2, 0, 0])
    assert X.at[0, "hours_since_last"] == 8 and X.at[0, "obs_days"] == 16 / 24
    X, _, _ = core.features_from_answers([0, 7], [1, 0, 1])
    assert X.at[0, "obs_days"] == pytest.approx(7 + (21 * 3600 + 46 * 60 + 56) / (2 * 86400))


@pytest.mark.parametrize(("slots", "counts", "langs", "reason"), [
    (None, [None] * 3, None, "unknown_slots"),
    ([], [None] * 3, None, "no_recent_activity"),
    ([4], [0, 0, 2], 1, "no_recent_activity"),
    ([0], [None, 0, 0], 1, "unknown_count_0"),
    ([0, 1], [1, 0, 0], 1, "too_few_sessions_0"),
    ([0], [1, 3, 0], 1, "count_without_slot_1"),
    ([0, 2], [30, 30, 0], 1, "sessions_exceed_imputed_rows"),
    ([0], [999, 0, 0], 1, "count_out_of_range_0"),
    ([0], [10, 0, 0], 6, "languages_out_of_range"),
    ([0], [1, 0, 0], 2, "more_languages_than_sessions"),
])
def test_six_answers_hold_score(slots, counts, langs, reason):
    X, mine, warnings = core.features_from_answers(slots, counts, langs)
    assert X is None and mine == [] and reason in warnings


def test_six_answers_accept_actual_rare_counts_and_language():
    for slots, counts, period in [([0], [25, 0, 0], 0), ([2], [0, 25, 0], 1), ([0, 4], [1, 0, 36], 2)]:
        X, _, warnings = core.features_from_answers(slots, counts, 3)
        assert warnings == [f"rare_count_{period}", "rare_languages"]
        assert X.at[0, "n_sessions"] == sum(counts)


def test_example_answers_compare_both_probabilities():
    val = core.load_val().set_index("user_id")
    table = core.load_table().set_index("user_id").loc[val.index]
    for hold in [False, True]:
        uid = table.index[(table.n_sessions > core.train_medians()["n_rows"]) == hold][0]
        example = core.answers_from_user(uid)
        X, _, warnings = core.features_from_answers(**example["answers"])
        assert example["record_prob"] == pytest.approx(val.at[uid, "prob"], abs=1e-9)
        assert example["warnings"] == warnings
        if hold:
            assert example["answers_prob"] is None and "sessions_exceed_imputed_rows" in warnings
        else:
            assert example["answers_prob"] == pytest.approx(core.predict(X)[0])


def test_full_validation_recall_before_display_holds():
    import numpy as np
    import pandas as pd

    val = core.load_val().set_index("user_id")
    observed = core.load_table().set_index("user_id").loc[val.index]
    rules = core.answer_rules()
    rows = []
    for user in observed.itertuples():
        answers, _ = core._answers_from_row(user)
        recalled = core._recalled_features(**answers, rules=rules)
        assert recalled["n_active_days"] == user.n_active_days and recalled["n_sessions"] == user.n_sessions
        gap = float("nan") if user.n_sessions == 1 else rules["medians"]["session_gap_hours"]
        rows.append({**rules["medians"], **recalled, "session_gap_hours": gap})
    # 원래 모의실험처럼 대체 행 수 등으로 표시를 보류하는 사용자도 여기에 포함해요.
    prob = core.predict(pd.DataFrame(rows, columns=core.features()))
    meta = core.load_meta()
    check = meta["answer_check"]
    diff = abs(prob - val.prob)
    assert check["n"] == len(val)
    assert check["median_abs_diff"] == pytest.approx(np.median(diff))
    assert check["p95_abs_diff"] == pytest.approx(np.quantile(diff, 0.95))
    assert check["flips"] == ((prob >= meta["threshold"]) != (val.prob >= meta["threshold"])).sum()


def test_answer_boundaries_and_ambiguous_example_slots():
    from types import SimpleNamespace

    # 정확히 48시간 전은 최근 48시간에 들어가고, 96시간 전은 그 전 48시간에 들어가요.
    row = SimpleNamespace(hours_since_last=48, obs_days=4, n_sessions=2, n_active_days=2,
                          sessions_last48h=1, sessions_prev48h=1, n_languages=1, accuracy=0.85)
    answers, estimated = core._answers_from_row(row)
    assert answers["slots"] == [1, 3] and answers["accuracy_band"] == 2 and not estimated
    row.hours_since_last, row.obs_days, row.n_active_days = 12, 5.5, 3
    row.n_sessions = 3
    answers, estimated = core._answers_from_row(row)
    assert estimated and answers["slots"] in ([0, 2, 5], [0, 3, 5])
    X, _, warnings = core.features_from_answers(**answers)
    assert X is not None and not warnings
    X, _, warnings = core.features_from_answers([0], [24, 0, 0])
    assert X.at[0, "sessions_last48h"] == 24 and not warnings


@pytest.mark.parametrize("overrides", [
    {"slots": [0, 0]}, {"slots": [-1]}, {"slots": [8]},
    {"counts": [1, 0]}, {"counts": [1.5, 0, 0]}, {"counts": [True, 0, 0]},
    {"counts": [-1, 0, 0]}, {"counts": ["두 번", 0, 0]}, {"counts": [float("nan"), 0, 0]},
    {"n_languages": 0}, {"n_languages": -1}, {"accuracy_band": 4},
])
def test_malformed_six_answers(overrides):
    answers = {"slots": [0], "counts": [1, 0, 0], **overrides}
    with pytest.raises(ValueError):
        core.features_from_answers(**answers)


@pytest.mark.parametrize("field,value", [("slots", 0), ("slots", ""), ("slots", {}),
                                          ("counts", None), ("counts", 1), ("counts", "100")])
def test_answer_container_errors_have_a_message(field, value):
    with pytest.raises(ValueError):
        core.features_from_answers(**{"slots": [0], "counts": [1, 0, 0], field: value})


def test_subset_model_uses_full_observations(monkeypatch):
    uid = core.load_val()["user_id"].iloc[0]
    monkeypatch.setattr(core, "features", lambda: ["hours_since_last"])
    rules = {**core.answer_rules(), "medians": {"hours_since_last": 12}, "accuracy_medians": {}}
    monkeypatch.setattr(core, "answer_rules", lambda: rules)
    monkeypatch.setattr(core, "predict", lambda X: [0.5] * len(X))
    example = core.answers_from_user(uid)
    X, answered, _ = core.features_from_answers(**example["answers"])
    assert answered == list(X.columns) == ["hours_since_last"]
    assert example["record_prob"] == example["answers_prob"] == 0.5


def test_metadata_window_overrides_legacy_boundaries(monkeypatch):
    window = {"first_record_utc": "2025-01-01T12:00:00+00:00", "reference_utc": "2025-01-09T00:00:00+00:00"}
    monkeypatch.setattr(core, "load_meta", lambda: {"answer_window": window, "features": ["n_sessions"]})
    assert core.answer_rules.__wrapped__()["edges_seconds"][-1] == 7.5 * 86400


def test_what_if_is_recomputed_without_changing_answers():
    answers = {"slots": [2], "counts": [None, 1, 0], "n_languages": 1, "accuracy_band": 1}
    X, _, _ = core.features_from_answers(**answers)
    base = core.predict(X)[0]
    variants = core.what_if(answers)
    assert len(variants) == len({v["id"] for v in variants}) == 3
    assert all(v["answers"]["counts"][1:] == answers["counts"][1:] for v in variants)  # 지난 기간은 못 바꿔요
    first = variants[0]["answers"]
    assert first["slots"] == [0, 2] and first["counts"] == [1, 1, 0]
    for variant in variants:
        X, _, _ = core.features_from_answers(**variant["answers"])
        assert core.predict(X)[0] == pytest.approx(variant["prob"])
        assert variant["delta"] == pytest.approx(variant["prob"] - base)
    assert answers["counts"] == [None, 1, 0] and answers["slots"] == [2]
    assert core.what_if({"slots": []}) == []
    limit = int(core.train_medians()["n_rows"])
    assert core.what_if({"slots": [0], "counts": [limit, 0, 0]}) == []


def _single_session_record(practiced_today):
    val = core.load_val().merge(core.load_table(), on=["user_id", "churn"])
    possible = val[(val.n_sessions == 1) & (val.hours_since_last <= 48) & (val.accuracy < core.ACCURACY_CUTS[-1])]
    uid = possible.loc[(possible.hours_since_last <= 24) == practiced_today, "user_id"].iloc[0]
    return core.user_features(uid), core.answers_from_user(uid)["answers"]


@pytest.mark.parametrize("practiced_today", [False, True], ids=["new-day", "already-active"])
def test_record_what_if_scores_only_the_edited_record_columns(monkeypatch, practiced_today):
    record, answers = _single_session_record(practiced_today)
    assert (0 in answers["slots"]) == practiced_today
    original = record.copy()
    predict = core.predict
    scored = []

    def observe(frame):
        scored.extend(row.copy() for _, row in frame[record.columns].iterrows())
        return predict(frame)

    with monkeypatch.context() as patch:
        patch.setattr(core, "predict", observe)
        actual = {v["id"]: v for v in core.what_if_record(record, answers)}
    assert record.equals(original)
    labels = {v["id"]: v["label"] for v in core.what_if(answers)}
    assert set(actual) == set(labels) == {"today_plus_one", "today_plus_two", "accuracy_up"}
    base = float(predict(original)[0])
    rules = core.answer_rules()
    start, end = core.answer_slots(rules["reference"])[0]
    slot_midpoint_hours = (end - start).total_seconds() / 3600 / 2
    for key, extra in (("today_plus_one", 1), ("today_plus_two", 2), ("accuracy_up", 0)):
        expected = original.iloc[0].copy()
        if extra:
            expected["n_sessions"] += extra
            expected["sessions_last48h"] += extra
            if not practiced_today:
                expected["n_active_days"] += 1
                expected["hours_since_last"] = min(expected["hours_since_last"], slot_midpoint_hours)
                expected["span_days"] = expected["obs_days"] - expected["hours_since_last"] / 24
            expected["sessions_per_active_day"] = expected["n_sessions"] / expected["n_active_days"]
        else:
            expected["accuracy"] = rules["accuracy_medians"][answers["accuracy_band"] + 1]
        assert any(row.equals(expected) for row in scored), key
        probability = float(predict(expected.to_frame().T)[0])
        assert actual[key]["label"] == labels[key]
        assert actual[key]["prob"] == pytest.approx(probability, abs=1e-12, rel=0)
        assert actual[key]["delta"] == pytest.approx(probability - base, abs=1e-12, rel=0)


def test_record_what_if_drops_an_accuracy_target_already_met():
    record, answers = _single_session_record(True)
    answers = {**answers, "accuracy_band": 0}
    target = core.answer_rules()["accuracy_medians"][1]
    assert "accuracy_up" in {v["id"] for v in core.what_if(answers)}
    for accuracy in (target, 1.0):
        variants = core.what_if_record(record.assign(accuracy=accuracy), answers)
        assert {v["id"] for v in variants} == {"today_plus_one", "today_plus_two"}


def test_explain_folds_gap_before_ranking_and_preserves_input(monkeypatch):
    from types import SimpleNamespace

    import numpy as np

    X, _, _ = core.features_from_answers([0], [1, 0, 0])
    original = X.copy()
    values = np.zeros((1, len(X.columns) + 1))
    values[0, X.columns.get_loc("session_gap_hours")] = 0.25
    values[0, -1] = -1.0
    values[0, X.columns.get_loc("n_active_days")] = 0.5
    monkeypatch.setattr(core, "_tree_explainer", lambda: lambda matrix: SimpleNamespace(values=values))

    gap, days = core.explain(X, top=2)
    assert gap["feature"] == "session_gap_hours" and isnan(gap["value"])
    assert gap["label"] == core.FEATURE_LABELS["session_gap_hours"]
    assert (gap["shap"], gap["direction"]) == (-0.75, "유지 쪽")
    assert days == {"feature": "n_active_days", "label": core.FEATURE_LABELS["n_active_days"],
                    "value": 1, "shap": 0.5, "direction": "이탈 쪽"}
    assert X.equals(original) and core.explain(X, top=0) == []
    with pytest.raises(ValueError):
        core.explain(X, top=-1)
    with pytest.raises(ValueError):
        core.explain(X.iloc[0:0])


def test_missing_accuracy_band_holds_only_an_answered_score(monkeypatch):
    rules = {**core.answer_rules(), "accuracy_medians": {}}
    monkeypatch.setattr(core, "answer_rules", lambda: rules)
    X, _, warnings = core.features_from_answers([0], [1, 0, 0], accuracy_band=1)
    assert X is None and warnings == ["unobserved_accuracy_band"]
    X, answered, warnings = core.features_from_answers([0], [1, 0, 0])
    assert X is not None and "accuracy" not in answered and not warnings

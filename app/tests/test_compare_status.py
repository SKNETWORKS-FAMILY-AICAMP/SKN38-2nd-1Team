import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core
from components.compare_status import _group_means, compare_status
from components.start import PER_DAY, _answer_row


def test_full_table_and_portable_group_means(monkeypatch):
    table = core.load_table()
    expected = table.assign(accuracy=10 * table.accuracy).groupby("churn")[
        ["n_active_days", "accuracy", "sessions_per_active_day"]
    ].mean()

    def missing_table():
        raise FileNotFoundError

    for loader in (core.load_table, missing_table):
        _group_means.cache_clear()
        monkeypatch.setattr(core, "load_table", loader)
        total, means = _group_means()
        assert total == len(table) == 59792
        for key in expected:
            assert means[key] == pytest.approx(tuple(expected[key]), abs=1e-12)
        assert _group_means()[1] is means
    _group_means.cache_clear()


@pytest.mark.parametrize(("answers", "steps", "me_text", "action"), [
    (([3], 1, 1), [([0, 3], 1, 1), ([3], 1, 2), ([3], 2, 1)],
     ["1일", "8.2개", "1회"], "오늘 연습하면 학습한 날이 2일이 되고,"),
    (([1, 2], 3, 2), [([0, 1, 2], 3, 2), ([1, 2], 5, 2)],
     ["2일", "9.1개", "3회"], "오늘 연습하면 학습한 날이 3일이 되고,"),
    (([0, 1, 2], 1, 2), [([0, 1, 2], 2, 2)],
     ["3일", "9.1개", "1회"], "하루 공부 횟수를 1회에서 2회로 늘리면"),
    (([0], 3, 3), [([0], 5, 3)],
     ["1일", "9.8개", "3회"], "하루 공부 횟수를 3회에서 4회 이상으로 늘리면"),
])
def test_largest_risk_drop_and_phone_rescore(answers, steps, me_text, action):
    current = _answer_row(*answers)[0]
    alternatives = [_answer_row(*step)[0] for step in steps]
    rescored = [float(core.predict(frame)[0]) for frame in alternatives]
    after = min(rescored)
    before = float(core.predict(current)[0])
    assert after < before
    calls = []

    def build(slots, per_day, band):
        calls.append((slots, per_day, band))
        return _answer_row(slots, per_day, band)

    slots, per_day, band = answers
    card = compare_status(current.iloc[0], before, core.load_meta()["threshold"], slots=slots,
                          per_day=per_day, band=band, answer_row=build, per_day_options=PER_DAY)
    assert sorted(calls) == sorted(steps)
    assert card["total"] == 59792
    assert [habit["label"] for habit in card["habits"]] == ["학습한 날", "10문제 중 정답", "하루 공부 횟수"]
    assert [habit["me_text"] for habit in card["habits"]] == me_text
    assert card["tip"] == f"{action} 위험도가 {100 * before:.1f}%에서 {100 * after:.1f}%로 내려가요."
    for habit, feature, unit in zip(card["habits"], ["n_active_days", "accuracy", "sessions_per_active_day"],
                                    ["일", "개", "회"], strict=True):
        assert habit["key"] == feature
        scale = 10 if feature == "accuracy" else 1
        values = (current.iloc[0][feature] * scale, *_group_means()[1][feature])
        for name, value in zip(("me", "kept", "left"), values, strict=True):
            assert habit[name] == round(float(value), 1)
            if name != "me":
                assert habit[name + "_text"] == f"{value:.1f}{unit}"


@pytest.mark.parametrize(("prob", "new_prob", "expected"), [
    (0.38, 0.3796967, "위험도가 38.0%에서 37.9%로 내려가요."),
    (0.3796967, 0.3782, "위험도가 37.9%에서 37.8%로 내려가요."),
    (0.42, 0.41999, "계속한 학습자는 하루 공부 횟수가 평균 3.8회예요."),
    (0.42, 0.42, "계속한 학습자는 하루 공부 횟수가 평균 3.8회예요."),
    (0.42, 0.43, "계속한 학습자는 하루 공부 횟수가 평균 3.8회예요."),
])
def test_effect_requires_a_visible_risk_drop(monkeypatch, prob, new_prob, expected):
    current = _answer_row([3], 1, 1)[0]
    monkeypatch.setattr(core, "predict", lambda frame: [new_prob] * len(frame))
    card = compare_status(current.iloc[0], prob, 0.38, slots=[3], per_day=1, band=1,
                          answer_row=_answer_row, per_day_options=PER_DAY)
    if expected.startswith("위험도"):
        assert card["tip"].endswith(expected)
    else:
        assert card["tip"] == expected


def test_raw_risk_breaks_a_displayed_tie(monkeypatch):
    current = _answer_row([3], 1, 1)[0]

    def predict(frame):
        return [0.4001 if row.accuracy > current.iloc[0].accuracy else 0.4004 for row in frame.itertuples()]

    monkeypatch.setattr(core, "predict", predict)
    card = compare_status(current.iloc[0], 0.5, 0.38, slots=[3], per_day=1, band=1,
                          answer_row=_answer_row, per_day_options=PER_DAY)
    assert card["tip"] == "10문제 중 정답을 8.2개에서 9.1개로 늘리면 위험도가 50.0%에서 40.0%로 내려가요."


def test_fallback_includes_a_shortfall_without_an_available_step(monkeypatch):
    current = _answer_row([0], 3, 3)[0]
    monkeypatch.setattr(core, "predict", lambda frame: [0.6] * len(frame))
    card = compare_status(current.iloc[0], 0.5, 0.38, slots=[0], per_day=3, band=3,
                          answer_row=_answer_row, per_day_options=PER_DAY)
    assert card["tip"] == "계속한 학습자는 학습한 날이 평균 3.0일이에요."


@pytest.mark.parametrize(("slots", "expected"), [
    ([0, 2], "계속한 학습자는 학습한 날이 평균 3.0일이에요."),
    ([0, 1, 2, 3, 4], "세 가지 모두 계속한 학습자 평균 이상이에요. 지금처럼 이어 가요."),
])
def test_no_eligible_improvement(slots, expected):
    current = _answer_row(slots, 5, 3)[0]
    card = compare_status(current.iloc[0], core.predict(current)[0], 0.38, slots=slots, per_day=5,
                          band=3, answer_row=pytest.fail, per_day_options=PER_DAY)
    assert card["tip"] == expected
    frequency = next(habit for habit in card["habits"] if habit["key"] == "sessions_per_active_day")
    assert frequency["me_text"] == "4회 이상"
    assert frequency["me"] == 5

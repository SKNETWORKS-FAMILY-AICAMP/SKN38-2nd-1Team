"""저녁 알림 함수"""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

import config
from components.reminder import push_reminder

T = 0.38


def row(days, hours, last48=1, prev48=1):
    return {"n_active_days": days, "hours_since_last": hours, "sessions_last48h": last48, "sessions_prev48h": prev48}


@pytest.mark.parametrize(("prob", "days", "hours", "level"), [
    (T, 1, 36.4, "light"),        # 위험은 기준과 같을 때부터
    (0.83, 2, 5.0, "light"),      # 1~2일
    (0.60, 3, 5.0, "coach"),      # 3일부터 적극 코칭
    (0.60, 8, 80.0, "coach"),
    (0.37, 4, 24.0, "prevent"),   # 위험 낮음 + 4일 이상 + 24시간 이상
    (0.10, 8, 50.0, "prevent"),
    (0.37, 3, 50.0, "none"),      # 3일은 예방 알림 대상이 아님
    (0.37, 4, 23.9, "none"),      # 24시간 미만
    (0.37, 1, 80.0, "none"),
])
def test_level_by_risk_days_and_hours(prob, days, hours, level):
    assert push_reminder(row(days, hours), prob, T)[1] == level


def test_validation_tiers_and_prevent_evidence():
    threshold = json.loads(config.META_FILE.read_text(encoding="utf-8"))["threshold"]
    assert threshold == T
    columns = ["user_id", "n_active_days", "hours_since_last", "sessions_last48h", "sessions_prev48h"]
    features = pd.read_csv(config.DATA_CSV, usecols=columns)
    val = pd.read_csv(config.VAL_FILE).merge(features, on="user_id", validate="one_to_one")
    assert len(val) == 8969
    val["tier"] = [push_reminder(r, r["prob"], threshold)[1] for r in val.to_dict("records")]
    assert val.tier.value_counts().to_dict() == {"light": 5809, "coach": 1250, "prevent": 326, "none": 1584}

    risk = val.prob >= threshold
    fp = risk & val.churn.eq(0)
    fn = ~risk & val.churn.eq(1)
    assert (fp.sum(), (fp & val.n_active_days.le(2)).sum()) == (2308, 1694)
    assert (fn.sum(), (fn & val.n_active_days.ge(4)).sum()) == (413, 262)
    eligible = ~risk & val.n_active_days.ge(4)
    long_gap = val.hours_since_last.ge(24)
    assert eligible.sum() == 1379
    assert (val.tier == "prevent").equals(eligible & long_gap)
    for group, n, churners in ((eligible & long_gap, 326, 83), (eligible & ~long_gap, 1053, 179)):
        assert (group.sum(), val.loc[group, "churn"].sum()) == (n, churners)


def test_messages():
    assert push_reminder(row(1, 36.4), 0.83, T)[0] == "오늘은 가볍게 5분만 복습해 볼까요? 조금씩 학습 습관을 만들어 보세요."
    assert push_reminder(row(5, 36.4), 0.20, T)[0] == "마지막 연습 후 36.4시간이 지났어요. 꾸준히 이어 온 학습을 다시 시작해 볼까요?"
    assert push_reminder(row(3, 2.0), 0.20, T)[0] == "요즘 학습 흐름이 좋아요. 오늘도 한 걸음 이어 가요!"


@pytest.mark.parametrize(("hours", "last48", "prev48", "reason"), [
    (30.2, 1, 5, "마지막 연습 후 30.2시간이 지났어요. "),
    (28.049722, 1, 5, "마지막 연습 후 28.0시간이 지났어요. "),
    (5.0, 1, 5, "최근 연습 횟수가 줄어들었어요. "),
    (5.0, 5, 1, ""),
])
def test_coach_message_names_the_reason(hours, last48, prev48, reason):
    message, level = push_reminder(row(4, hours, last48, prev48), 0.70, T)
    assert level == "coach"
    assert message == f"{reason}최근 일주일 중 4일 연습했어요. 하루 한 번 복습을 추천해요."


@pytest.mark.parametrize("days,oldest,week_days", [(6, 7.0, 6), (6, 7.5, 5), (8, 7.5, 7)])
def test_coach_message_counts_the_last_seven_days(days, oldest, week_days):
    message, level = push_reminder({**row(days, 36.4), "obs_days": oldest}, 0.70, T)
    assert level == "coach"
    assert f"최근 일주일 중 {week_days}일 연습했어요." in message


def test_accepts_a_pandas_row():
    """home.py 는 사용자 표 한 줄(pandas Series)을 넘겨요."""
    for args in [(6, 0.3), (5, 36.4)]:
        for prob in (0.20, 0.70):
            assert push_reminder(pd.Series(row(*args)), prob, T) == push_reminder(row(*args), prob, T)


def test_module_runs_without_streamlit():
    code = "import sys, components.reminder; assert 'streamlit' not in sys.modules"
    subprocess.run([sys.executable, "-B", "-c", code], check=True, cwd=Path(__file__).parents[1])

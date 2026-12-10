"""저녁 알림 함수"""
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from components.reminder import push_reminder

T = 0.42


def row(days, hours, last48=1, prev48=1):
    return {"n_active_days": days, "hours_since_last": hours, "sessions_last48h": last48, "sessions_prev48h": prev48}


@pytest.mark.parametrize(("prob", "days", "hours", "level"), [
    (0.42, 1, 36.4, "light"),     # 위험은 기준과 같을 때부터
    (0.83, 2, 5.0, "light"),      # 1~2일
    (0.60, 3, 5.0, "coach"),      # 3일부터 적극 코칭
    (0.60, 8, 80.0, "coach"),
    (0.41, 4, 24.0, "prevent"),   # 위험 낮음 + 4일 이상 + 24시간 이상
    (0.10, 8, 50.0, "prevent"),
    (0.41, 3, 50.0, "none"),      # 3일은 예방 알림 대상이 아님
    (0.41, 4, 23.9, "none"),      # 24시간 미만
    (0.41, 1, 80.0, "none"),
])
def test_level_by_risk_days_and_hours(prob, days, hours, level):
    assert push_reminder(row(days, hours), prob, T)[1] == level


def test_messages():
    assert push_reminder(row(1, 36.4), 0.83, T)[0] == "오늘은 가볍게 5분만 복습해 볼까요? 조금씩 학습 습관을 만들어 보세요."
    assert push_reminder(row(5, 36.4), 0.20, T)[0] == "마지막 연습 후 36시간이 지났어요. 꾸준히 이어 온 학습을 다시 시작해 볼까요?"
    assert push_reminder(row(3, 2.0), 0.20, T)[0] == "요즘 학습 흐름이 좋아요. 오늘도 한 걸음 이어 가요!"


@pytest.mark.parametrize(("hours", "last48", "prev48", "reason"), [
    (30.2, 1, 5, "마지막 연습 후 30시간이 지났어요. "),   
    (5.0, 1, 5, "최근 연습 횟수가 줄어들었어요. "),
    (5.0, 5, 1, ""),
])
def test_coach_message_names_the_reason(hours, last48, prev48, reason):
    message, level = push_reminder(row(4, hours, last48, prev48), 0.70, T)
    assert level == "coach"
    assert message == f"{reason}4일 동안 쌓아 온 학습 습관을 이어 갈 수 있도록 하루 한 번 복습을 추천해요."


def test_accepts_a_pandas_row():
    """home.py 는 사용자 표 한 줄(pandas Series)을 넘겨요."""
    for args in [(6, 0.3), (5, 36.4)]:
        for prob in (0.20, 0.70):
            assert push_reminder(pd.Series(row(*args)), prob, T) == push_reminder(row(*args), prob, T)


def test_module_runs_without_streamlit():
    code = "import sys, components.reminder; assert 'streamlit' not in sys.modules"
    subprocess.run([sys.executable, "-B", "-c", code], check=True, cwd=Path(__file__).parents[1])

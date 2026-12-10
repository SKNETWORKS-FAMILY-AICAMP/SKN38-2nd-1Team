"""저녁 알림 함수. 팀 백엔드가 이 함수 본문만 바꿔 끼우니 Streamlit 없이 혼자 돌아가야 해요."""
import subprocess
import sys
from pathlib import Path

import pytest

from components.reminder import push_reminder

ROW = {"hours_since_last": 36.4, "n_active_days": 1}


@pytest.mark.parametrize(("prob", "level"), [(0.41, "none"), (0.42, "remind"), (0.83, "remind")])
def test_level_follows_the_threshold_below_at_and_above(prob, level):
    message, got = push_reminder(ROW, prob, 0.42)
    assert got == level
    assert message == ("" if level == "none" else "마지막 연습 후 36시간이 지났어요. 영단어 한 문제 풀어 볼까요?")


def test_module_runs_without_streamlit():
    code = "import sys, components.reminder; assert 'streamlit' not in sys.modules"
    subprocess.run([sys.executable, "-B", "-c", code], check=True, cwd=Path(__file__).parents[1])

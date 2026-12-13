import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core
from components.reminder import LIGHT_MAX_DAYS, PREVENT_MIN_DAYS, PREVENT_MIN_HOURS, push_reminder
from components.tier_status import tier_status


@pytest.mark.parametrize(("days", "hours", "prob", "expected"), [
    (LIGHT_MAX_DAYS, 0, 0.38, "light"),
    (LIGHT_MAX_DAYS + 1, 0, 0.543, "coach"),
    (PREVENT_MIN_DAYS, PREVENT_MIN_HOURS, 0.3796967, "prevent"),
    (PREVENT_MIN_DAYS, PREVENT_MIN_HOURS - 0.01, 0.32, "none"),
    (PREVENT_MIN_DAYS - 1, PREVENT_MIN_HOURS, 0.32, "none"),
])
def test_tier_status(days, hours, prob, expected):
    threshold = core.load_meta()["threshold"]
    row = {"n_active_days": days, "hours_since_last": hours, "sessions_last48h": 1, "sessions_prev48h": 1}
    status = tier_status(row, prob, threshold)
    assert status["level"] == push_reminder(row, prob, threshold)[1] == expected
    tiers = status["tiers"]
    assert [tier["level"] for tier in tiers] == ["light", "coach", "prevent", "none"]
    assert [tier["group"] for tier in tiers] == ["high", "high", "low", "low"]
    assert status["name"] == next(t["name"] for t in tiers if t["level"] == expected)
    val = core.load_val()
    assert sum(t["count"] for t in tiers) == status["total"] == len(val)
    assert sum(t["share"] for t in tiers) == pytest.approx(100, abs=0.2)
    assert status["higher"] == round(100 * (val["prob"] > prob).mean())
    assert 0 <= status["higher"] <= 100
    if expected == "prevent":
        assert status["risk"] == 37.9
        assert status["checks"] == ["위험도 37.9% · 기준 38.0% 미만",
                                    f"학습한 날 {days}일 · {PREVENT_MIN_DAYS}일 이상",
                                    f"마지막 연습 후 {hours:.1f}시간 · {PREVENT_MIN_HOURS}시간 이상"]
    if expected == "none":
        reason = (f"학습한 날 {days}일 · {PREVENT_MIN_DAYS - 1}일 이하" if days < PREVENT_MIN_DAYS
                  else f"마지막 연습 후 {PREVENT_MIN_HOURS - 0.1:.1f}시간 · {PREVENT_MIN_HOURS}시간 미만")
        assert status["checks"][1:] == [reason]

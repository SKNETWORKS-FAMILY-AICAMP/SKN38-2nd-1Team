import numpy as np

import core
from components.start import flow_result


def _phone(slots, per_day, band, *, today_index=0, assumed_today=False):
    result = flow_result(slots, per_day, band, today_index=today_index, assumed_today=assumed_today)
    service = result["service"]
    assert service["threshold"] == 38.0
    for row in service["history"]:
        assert row["risk"] is not None
        if not row["send"]:
            assert row["risk"] < 38.0
    mornings = [service["next"]]
    for goals in (result["next_by_goal"], result.get("next_today_by_goal", {})):
        for outcomes in goals.values():
            mornings.extend(outcomes.values())
    for morning in mornings:
        if not morning["send"]:
            assert morning["risk"] is None or morning["risk"] < 38.0
    for row in [*service["history"], *mornings]:
        if row.get("level") in ("light", "coach"):
            assert row["risk"] >= 38.0
        elif row.get("level") == "prevent":
            assert row["risk"] < 38.0
    return result


def test_h5_raw_decision():
    result = _phone([0, 2, 6], 2, 2)
    service = result["service"]
    assert result["risk"] is False
    assert result["prob"] == 0.379
    assert service["today"]["risk"] == result["tier"]["risk"] == 37.9
    assert service["history"][0]["risk"] == 37.9
    assert service["history"][0]["send"] is False
    assert service["alarm"]["days"] == 1
    assert _phone([3], 2, 1)["service"]["practice"]["after_today"][1] == 37.9

    control = _phone([1], 1, 0)["service"]
    assert control["today"]["risk"] == 77.0
    assert control["practice"]["after_today"] == [30.0] * 6
    assert control["alarm"]["days"] == 0
    assert control["evening"]["time"] == "20:30"
    assert _phone([0], 1, 0, assumed_today=True)["service"]["today"]["risk"] == 64.6
    assert _phone([1, 2, 3, 4], 3, 2)["service"]["today"]["risk"] == 37.3


def test_h4_outside_window():
    result = _phone([3], 1, 1)
    service = result["service"]
    assert result["rest"] is None
    assert service["today"]["risk"] == 79.8
    assert service["alarm"]["curve"] == [None] * 7
    morning = service["next"]
    assert morning["risk"] == morning["with_practice"] == 61.2
    assert morning["send"] is True
    assert morning["without_practice"] is None
    for goal in range(1, 8):
        outcomes = result["next_by_goal"][str(goal)]
        assert outcomes["skip"]["risk"] is None
        assert outcomes["skip"]["send"] is False
        assert all(path["without_practice"] is None for path in outcomes.values())


def test_h1_tier_dispatch(monkeypatch):
    prevent = _phone([1, 2, 3, 4], 3, 2)["service"]
    assert prevent["alarm"]["days"] == 0
    assert prevent["alarm"]["level"] == prevent["evening"]["level"] == "prevent"
    title = "다시 연습할 시간이에요"
    assert prevent["history"] == [{
        "offset": 0, "risk": 37.3, "send": True, "level": "prevent", "title": title,
        "body": "마지막 연습 후 36.0시간이 지났어요. 꾸준히 이어 온 학습을 다시 시작해 볼까요?",
    }]
    six_days = _phone([1, 2, 3, 4, 5, 6], 2, 2)["service"]
    assert six_days["today"]["risk"] == 24.4
    assert six_days["alarm"]["days"] == 0
    assert six_days["alarm"]["level"] == six_days["evening"]["level"] == "prevent"

    sunday = _phone([0, 3, 4, 6], 2, 2, today_index=6)
    boundary = _phone([0, 2, 6], 2, 2)
    first = boundary["service"]["history"][0]
    assert first["title"] == first["body"] == ""
    assert boundary["service"]["alarm"]["level"] == "coach"
    for goal in range(1, 8):
        morning = sunday["next_today_by_goal"][str(goal)]["1"]
        assert morning["risk"] == 37.6
        assert morning["level"] == "prevent"
        assert morning["send"] is True
        assert morning["title"] == title
        assert boundary["next_today_by_goal"][str(goal)]["skip"]["level"] == "coach"
        assert boundary["next_by_goal"][str(goal)]["skip"]["level"] == "light"

    saturday = _phone(list(range(7)), 5, 3, today_index=5)
    service = saturday["service"]
    assert service["alarm"]["days"] == 1
    assert service["alarm"]["risk"] == 14.6
    assert service["alarm"]["level"] == service["evening"]["level"] == "prevent"
    assert "36.0시간" in service["evening"]["body"]
    assert [row["offset"] for row in service["history"]] == [0, 1]
    assert service["next"]["send"] is True
    assert service["next"]["streak"] == 8
    options = saturday["next_by_goal"]["6"]
    assert options["5"]["send"] is True
    assert options["0"]["streak"] == options["5"]["streak"] == 8
    assert options["5"]["week"] == [True] * 7
    assert options["skip"]["risk"] == options["5"]["without_practice"] == 36.3

    expiry = _phone([3], 1, 1)["service"]
    assert expiry["next"]["level"] == "light"
    assert expiry["alarm"] == {"days": 0, "risk": 79.8, "curve": [None] * 7, "level": "light"}
    monkeypatch.setattr(core, "predict", lambda rows: np.full(len(rows), 0.25))
    quiet = _phone([3], 1, 1)["service"]
    assert quiet["alarm"] == {"days": None, "risk": 25.0, "curve": [None] * 7, "level": None}
    assert quiet["history"] == [{"offset": 0, "risk": 25.0, "send": False, "level": "none", "title": "", "body": ""}]


def test_tier_notification_agreement():
    for slots, per_day, band, expected_level in (
        ([0], 1, 0, "light"),
        ([0, 1, 2], 1, 0, "coach"),
        ([1, 2, 3, 4], 3, 2, "prevent"),
        ([0, 1], 5, 1, "none"),
        ([0, 2, 6], 2, 2, "none"),
    ):
        result = _phone(slots, per_day, band)
        first = result["service"]["history"][0]
        assert first["offset"] == 0
        assert result["tier"]["level"] == first["level"] == expected_level
        assert first["send"] is (expected_level != "none")

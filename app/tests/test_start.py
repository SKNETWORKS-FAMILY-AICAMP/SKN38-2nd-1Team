import json
from itertools import product
from math import exp

import pandas as pd
import pytest
from streamlit.components.v2.bidi_component.main import _make_trigger_id
from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest

import config
import core
from components import start
from components.home import VOCAB_LESSONS
from components.reminder import push_reminder
from test_home import _submit


ASK = {"id": "first", "slots": [2, 3], "per_day": 1, "band": 2}


def test_each_asset_edit_refreshes_both_markup_and_component_data(monkeypatch):
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    widget = app.get_by_key(start.KEY).proto
    revision = json.loads(widget.json)["revision"]
    assert f'data-revision="{revision}"' in widget.html_content

    monkeypatch.setattr(start.st.components.v2, "component", lambda name, **parts: parts["html"])
    assets = {"html": "<main></main>", "css": ".flow {}", "js": "export default () => {}"}
    original = start._start_component(**assets)
    assert start._start_component(**assets) == original
    for name, value in assets.items():
        markup, changed = start._start_component(**{**assets, name: value + "\n"})
        assert changed != original[1]
        assert f'data-revision="{changed}"' in markup


def test_evidence_in_the_component_matches_the_model_export():
    source = json.loads(config.META_FILE.read_text(encoding="utf-8"))
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    data = json.loads(app.get_by_key(start.KEY).proto.json)
    evidence = data["meta"]["evidence"]
    assert [(d["label"], d["rate"], d["n"]) for d in evidence["days"]] == [
        (d["segment"], d["churn_rate"], d["n"]) for d in source["error_by_active_days"]
    ]
    top = sorted(source["shap"]["mean_abs"], key=lambda row: row["share"], reverse=True)[:5]
    assert evidence["signals"] == [{"label": s["label"], "share": s["share"]} for s in top]
    test = source["test"]
    assert evidence["test"] == {"recall": test["recall"], "precision": test["precision"],
                                "stopped": test["tp"] + test["fn"], "found": test["tp"],
                                "flagged": test["tp"] + test["fp"]}
    for pose in ("cheer", "worried"):
        assert data["mascots"][pose] == f"app/static/img/start/pose-{pose}.webp"


def test_valid_ask_checks_the_entire_event_before_using_it():
    assert start.valid_ask(ASK)
    assert start.valid_ask({**ASK, "id": "k" * 64, "slots": [6, 0], "per_day": 5, "band": 0})
    assert start.valid_ask({**ASK, "slots": [0, 6], "today_index": 0, "assumed_today": True})
    for bad in (None, [], {}, {k: v for k, v in ASK.items() if k != "id"}):
        assert not start.valid_ask(bad)
    for fields in (
        {"id": ""}, {"id": "k" * 65}, {"id": 1}, {"extra": 1},
        {"slots": []}, {"slots": None}, {"slots": [7]}, {"slots": [-1]}, {"slots": [1, 1]},
        {"slots": [False]}, {"slots": [1.0]}, {"slots": ["2"]}, {"slots": [[1]]},
        {"slots": list(range(8))}, {"band": "1"}, {"band": True}, {"band": -1}, {"band": 4},
        {"per_day": 0}, {"per_day": 4}, {"per_day": 6}, {"per_day": True}, {"per_day": 1.0},
        {"today_index": True}, {"today_index": 7}, {"today_index": -1},
        {"assumed_today": 1}, {"assumed_today": True}, {"slots": [0, 1], "assumed_today": True},
    ):
        assert not start.valid_ask({**ASK, **fields}), fields


def test_component_handles_later_answers_invalid_events_and_page_changes(monkeypatch):
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    initial = json.loads(app.get_by_key(start.KEY).proto.json)
    assert initial["result"] is None
    meta = core.load_meta()
    story = json.loads((config.BASE / "story_facts.json").read_text(encoding="utf-8"))
    assert initial["meta"]["learners"] == story["data"]["cohort"]["value"]
    assert initial["meta"]["base_prob"] == pytest.approx(1 / (1 + exp(-meta["shap"]["base_value"])))
    assert initial["meta"]["threshold"] == meta["threshold"]
    assert initial["meta"]["active_rates"] == [r["churn_rate"] for r in meta["error_by_active_days"]]

    def submit(event):
        return _submit(app, event, key=start.KEY, trigger="ask")["result"]

    assert submit({**ASK, "per_day": 4}) is None
    result = submit(ASK)
    row, made, _ = core.features_from_answers([2, 3], [0, 2, 0], accuracy_band=2)
    assert result["id"] == ASK["id"] and result["ok"]
    assert result["prob"] == round(float(core.predict(row)[0]), 3)
    ranked = [r for r in core.explain(row, top=len(core.features())) if r["feature"] in made][:3]
    assert [(r["feature"], r["shap"], r["up"]) for r in result["reasons"]] == [
        (r["feature"], round(r["shap"], 3), r["shap"] > 0) for r in ranked
    ]
    assert submit({**ASK, "id": "ignored", "slots": [True]}) == result
    second = submit({**ASK, "id": "second", "slots": [0, 1, 2], "per_day": 2})
    assert second["id"] == "second" and second["prob"] == 0.342
    app.switch_page("views/service.py").run()
    app.switch_page("views/start.py").run()
    assert not app.exception
    assert json.loads(app.get_by_key(start.KEY).proto.json)["result"] == second
    assert submit({**ASK, "id": "older", "slots": [4, 6]}) == {
        "id": "older", "ok": False, "error": "no_recent_activity",
    }

    def bad_row(*args, **kwargs):
        raise ValueError("invalid input")

    with monkeypatch.context() as patch:
        patch.setattr(core, "features_from_answers", bad_row)
        assert submit({**ASK, "id": "failure"}) == {"id": "failure", "ok": False, "error": "bad_input"}
    assert submit({**ASK, "id": "retry"}) == {**result, "id": "retry"}


def test_existing_tab_can_submit_on_the_first_run_of_a_new_session():
    previous = AppTest.from_file("../app.py", default_timeout=30).run()
    event_id = _make_trigger_id(previous.get_by_key(start.KEY).proto.id, "events")
    state = WidgetStates()
    state.widgets.add(id=event_id, json_trigger_value=json.dumps([{"event": "ask", "value": ASK}]))

    resumed = AppTest.from_file("../app.py", default_timeout=30)
    resumed._run(widget_state=state)
    assert not resumed.exception
    result = json.loads(resumed.get_by_key(start.KEY).proto.json)["result"]
    assert result["id"] == ASK["id"] and result["ok"]
    assert result["prob"] == start.flow_result(ASK["slots"], ASK["per_day"], ASK["band"])["prob"]


def test_service_scores_the_quiz_and_the_following_day_with_the_same_model():
    result = start.flow_result([1, 2], 1, 1, today_index=1)
    service = result["service"]
    current = core.features_from_answers([1, 2], [1, 1, 0], accuracy_band=1)[0]
    base = current.iloc[0]
    probability = float(core.predict(current)[0])
    threshold = core.load_meta()["threshold"]
    body, level = push_reminder(base, probability, threshold, minutes=1)
    assert service["threshold"] == round(100 * threshold, 1)
    assert service["today"]["risk"] == service["evening"]["risk"] == round(100 * probability, 1)
    assert service["evening"]["send"] and service["evening"]["level"] == level
    assert service["evening"]["body"] == body and service["evening"]["title"]
    assert service["today"]["week"] == [True, False, False, False, False, False, False]
    assert service["today"]["streak"] == 2

    items = service["practice"]["items"]
    assert len(items) == 5
    for item, lesson in zip(items, VOCAB_LESSONS.values(), strict=True):
        assert item["prompt"] == lesson["prompt"] and item["choices"][item["answer"]] == lesson["answer"]
        assert len(set(item["choices"])) == len(item["choices"]) == 4
        assert set(lesson["choices"]) <= set(item["choices"])
    after = current.assign(n_sessions=3, n_active_days=3, sessions_per_active_day=1,
                           hours_since_last=0, span_days=base.obs_days, sessions_last48h=2,
                           n_attempts=base.n_attempts + 5, n_rows=base.n_rows + 5)
    for correct in range(6):
        after["accuracy"] = (base.accuracy * base.n_attempts + correct) / (base.n_attempts + 5)
        tomorrow = after.assign(obs_days=base.obs_days + 1, hours_since_last=24, sessions_last48h=1, sessions_prev48h=2)
        immediate, following = [round(float(p) * 100, 1) for p in core.predict(pd.concat([after, tomorrow]))]
        assert service["practice"]["after"][correct] == immediate
        for days in start.GOAL_DAYS:
            next_day = result["next_by_goal"][str(days)][str(correct)]
            assert next_day["risk"] == following and next_day["goal_days"] == days
            assert next_day["week"] == [True, True, False, False, False, False, False]
            assert next_day["done_days"] == 2 and next_day["left_days"] == max(0, days - 2)
            assert next_day["streak"] == 3
    assert service["today"]["if_practice"] == service["practice"]["after"][round(5 * base.accuracy)]
    skip = result["next_by_goal"]["7"]["skip"]
    assert skip["week"] == service["today"]["week"] and skip["done_days"] == 1
    assert skip["streak"] == 0
    assert skip["risk"] == round(result["rest"] * 100, 1)
    suggestion = result["next_by_goal"]["7"]["0"]["suggest"]
    assert suggestion["goal_days"] == 5
    planned = after.assign(n_sessions=6, n_active_days=6, sessions_last48h=2, sessions_prev48h=2,
                           obs_days=base.obs_days + 3, span_days=base.obs_days + 3,
                           n_attempts=base.n_attempts + 20, n_rows=base.n_rows + 20,
                           accuracy=base.accuracy * (base.n_attempts + 15) / (base.n_attempts + 20))
    assert suggestion["risk"] == round(float(core.predict(planned)[0]) * 100, 1)


def test_service_counts_only_recorded_days_on_each_calendar_week():
    result = start.flow_result([0, 1, 2], 2, 2, today_index=0)
    assert result["service"]["today"]["streak"] == 3
    for path in ("0", "5", "skip"):
        assert result["next_today_by_goal"]["3"][path]["week"] == [True, False, False, False, False, False, False]
        assert result["next_today_by_goal"]["3"][path]["done_days"] == 1
        assert result["next_today_by_goal"]["3"][path]["streak"] == 3
    restarted = start.flow_result([0, 4, 5], 5, 3, today_index=6, assumed_today=True)
    assert restarted["service"]["today"]["streak"] == 0
    assert "최근 일주일 중 2일 연습했어요." in restarted["service"]["evening"]["body"]
    week = restarted["service"]["today"]["week"]
    assert week == [False, True, True, False, False, False, False]
    skip = restarted["next_today_by_goal"]["5"]["skip"]
    assert skip["week"] == week and skip["risk"] == round(restarted["rest"] * 100, 1)
    assert skip["previous_week"] == {"done_days": 2, "goal_days": 5}
    assert skip["streak"] == 0
    assert restarted["next_today_by_goal"]["5"]["0"]["streak"] == 1
    assert restarted["next_by_goal"]["5"]["0"]["streak"] == 1
    assert restarted["next_today_by_goal"]["5"]["0"]["week"] == [*week[:-1], True]
    assert restarted["next_today_by_goal"]["5"]["0"]["previous_week"] == {"done_days": 3, "goal_days": 5}
    assert restarted["next_by_goal"]["5"]["skip"]["week"] == [False] * 7
    assert restarted["next_by_goal"]["5"]["0"]["week"] == [True] + [False] * 6


@pytest.mark.parametrize("today_index,monday_path,other_path,practiced_days", [
    (5, "next_by_goal", "next_today_by_goal", 4),
    (6, "next_today_by_goal", "next_by_goal", 3),
])
def test_monday_morning_includes_the_finished_week(today_index, monday_path, other_path, practiced_days):
    result = start.flow_result([0, 1, 2], 2, 2, today_index=today_index)
    assert result["service"]["alarm"]["days"] == 1
    for goal in range(1, 8):
        for outcome in ("skip", "0", "1", "2", "3", "4", "5"):
            morning = result[monday_path][str(goal)][outcome]
            assert morning["previous_week"] == {
                "done_days": 3 if outcome == "skip" else practiced_days,
                "goal_days": goal,
            }
            assert "previous_week" not in result[other_path][str(goal)][outcome]
    default = result["service"]["next"]
    if today_index == 5:
        assert default["previous_week"] == {"done_days": 4, "goal_days": 3}
    else:
        assert "previous_week" not in default


def test_first_reminder_and_practice_compare_the_same_following_morning():
    slots = [0, 1, 2]
    result = start.flow_result(slots, 2, 2, today_index=6)
    service = result["service"]
    rows = [core.features_from_answers([s + day for s in slots], counts, accuracy_band=2)[0]
            for day, counts in enumerate(([4, 2, 0], [2, 4, 0], [0, 4, 2], [0, 2, 4]))]
    risks = [round(float(p) * 100, 1) for p in core.predict(pd.concat(rows))]
    assert service["alarm"] == {"days": 1, "level": "coach", "risk": risks[1], "curve": [*risks[1:], *([None] * 4)]}
    evening = rows[1].iloc[0]
    threshold = core.load_meta()["threshold"]
    message, level = push_reminder(evening, core.predict(rows[1])[0], threshold, minutes=1)
    assert service["evening"]["risk"] == risks[1] and service["evening"]["send"]
    assert (service["evening"]["body"], service["evening"]["level"]) == (message, level)
    assert service["history"] == [
        {"offset": 0, "risk": risks[0], "send": False, "level": "none", "title": "", "body": ""},
        {"offset": 1, "risk": risks[1], "send": True, "level": level, "title": service["evening"]["title"],
         "body": message},
    ]
    morning = rows[2].iloc[0]
    for correct in range(6):
        with_quiz = rows[2].assign(n_sessions=7, n_active_days=4, sessions_per_active_day=7 / 4,
                                   sessions_last48h=1, hours_since_last=24, span_days=morning.obs_days - 1,
                                   n_rows=morning.n_rows + 5, n_attempts=morning.n_attempts + 5,
                                   accuracy=(morning.accuracy * morning.n_attempts + correct) / (morning.n_attempts + 5))
        probability = float(core.predict(with_quiz)[0])
        expected = round(probability * 100, 1)
        _, expected_level = push_reminder(with_quiz.iloc[0], probability, threshold, minutes=1)
        for goal in range(1, 8):
            path = result["next_by_goal"][str(goal)][str(correct)]
            assert path["risk"] == path["with_practice"] == expected
            assert path["level"] == expected_level and path["send"] is (expected_level != "none")
            assert path["without_practice"] == risks[2]
            assert path["streak"] == 4
            assert path["goal_days"] == goal and path["practice_index"] == 0
            assert path["week"] == [True] + [False] * 6
    skip = result["next_by_goal"]["4"]["skip"]
    expected_score = round(5 * evening.accuracy)
    assert skip["risk"] == skip["without_practice"] == risks[2]
    assert skip["streak"] == 0
    assert skip["with_practice"] == result["next_by_goal"]["4"][str(expected_score)]["with_practice"]
    assert service["practice"]["after"] != service["practice"]["after_today"]
    assert service["today"]["if_practice"] == service["practice"]["after_today"][expected_score]
    near = start.flow_result([0, 2, 6], 2, 2, today_index=0)["service"]
    assert near["today"]["risk"] == 37.9 < near["threshold"] and near["alarm"]["days"] == 1
    assert [row["send"] for row in near["history"]] == [False, True]


@pytest.mark.parametrize("slots,per_day,correct,expected_send", [
    ([0, 1, 2], 3, 3, False),
    ([0, 3, 4, 6], 2, 0, True),
])
def test_next_send_uses_the_raw_home_probability_at_the_displayed_threshold(slots, per_day, correct, expected_send):
    result = start.flow_result(slots, per_day, 2, today_index=6)
    for goal in result["next_today_by_goal"].values():
        morning = goal[str(correct)]
        assert morning["risk"] == (38.0 if expected_send else 37.9)
        assert morning["send"] is expected_send


def test_alarm_today_no_crossing_and_expired_observations(monkeypatch):
    slots = [3]
    current = core.features_from_answers(slots, [0, 1, 0], accuracy_band=1)[0]
    probability = float(core.predict(current)[0])
    meta = core.load_meta()
    for threshold, expected_day in ((probability, 0), (1.0, None)):
        monkeypatch.setattr(core, "load_meta", lambda: {**meta, "threshold": threshold})
        result = start.flow_result(slots, 1, 1, today_index=4)
        service = result["service"]
        pct = round(100 * probability, 1)
        assert service["alarm"] == {"days": expected_day, "level": "light" if expected_day == 0 else None,
                                    "risk": pct, "curve": [None] * 7}
        assert service["evening"]["risk"] == pct
        assert service["evening"]["send"] == (expected_day is not None)
        for choices in result["next_by_goal"].values():
            assert choices["skip"]["send"] is False and choices["skip"]["risk"] is None
            assert all(path["without_practice"] is None for path in choices.values())
        if expected_day is None:
            assert service["history"] == [
                {"offset": 0, "risk": pct, "send": False, "level": "none", "title": "", "body": ""}
            ]
            assert service["evening"]["level"] == "none" and not service["evening"]["title"]
        else:
            body, level = push_reminder(current.iloc[0], probability, threshold, minutes=1)
            assert service["history"] == [
                {"offset": 0, "risk": pct, "send": True, "level": level, "title": service["evening"]["title"],
                 "body": body}
            ]
        assert service["next"]["without_practice"] is None
        assert service["next"]["risk"] == service["next"]["with_practice"] == 61.2


def test_notification_history_tracks_each_idle_day_when_no_alarm_is_planned(monkeypatch):
    meta = core.load_meta()
    monkeypatch.setattr(core, "load_meta", lambda: {**meta, "threshold": 1.0})
    service = start.flow_result([0, 1, 2], 2, 2, today_index=0)["service"]
    risks = [service["today"]["risk"], *service["alarm"]["curve"][:3]]
    assert service["alarm"]["days"] is None and risks[0] != risks[1]
    assert service["history"] == [
        {"offset": day, "risk": risk, "send": False, "level": "none", "title": "", "body": ""}
        for day, risk in enumerate(risks)
    ]


def test_four_days_of_practice_can_trigger_a_preventive_reminder_below_the_cutoff(monkeypatch):
    meta = core.load_meta()
    monkeypatch.setattr(core, "load_meta", lambda: {**meta, "threshold": 1.0})
    service = start.flow_result([0, 1, 2, 3], 2, 2, today_index=0)["service"]
    assert service["alarm"]["days"] == 1 and service["alarm"]["level"] == "prevent"
    assert [row["send"] for row in service["history"]] == [False, True]


def test_saturday_forecast_uses_sundays_preventive_reminder_and_practice_week():
    result = start.flow_result(list(range(7)), 5, 3, today_index=5)
    service = result["service"]
    alarm = service["alarm"]
    assert alarm == {"days": 1, "level": "prevent", "risk": 14.6,
                     "curve": [14.6, 36.3, 47.7, None, None, None, None]}
    assert service["evening"]["body"] == "마지막 연습 후 36.0시간이 지났어요. 꾸준히 이어 온 학습을 다시 시작해 볼까요?"
    assert service["history"][-1]["body"] == service["evening"]["body"]
    assert [row["offset"] for row in service["history"]] == [0, 1]
    assert [row["risk"] for row in service["history"]] == [service["today"]["risk"], 14.6]
    assert [row["send"] for row in service["history"]] == [False, True]
    assert service["next"]["send"] is True
    assert service["today"]["streak"] == 7 and service["next"]["streak"] == 8
    options = result["next_by_goal"]["6"]
    assert options["5"]["send"] is options["skip"]["send"] is True
    assert options["5"]["level"] == options["skip"]["level"] == "prevent"
    assert options["0"]["streak"] == options["5"]["streak"] == 8
    assert options["skip"]["streak"] == 0 and result["next_today_by_goal"]["6"]["5"]["streak"] == 7
    assert options["skip"]["week"] == [True] * 6 + [False]
    assert options["5"]["week"] == [True] * 7
    assert options["5"]["previous_week"] == {"done_days": 7, "goal_days": 6}
    assert options["skip"]["previous_week"] == {"done_days": 6, "goal_days": 6}
    assert options["5"]["without_practice"] == options["skip"]["risk"] == 36.3
    assert options["5"]["risk"] == options["5"]["with_practice"] == 17.3


def test_warmup_is_shared_but_a_new_visitor_starts_without_a_result(monkeypatch):
    first = AppTest.from_file("../app.py", default_timeout=30).run()
    result = _submit(first, ASK, key=start.KEY, trigger="ask")["result"]
    assert result["ok"]

    def already_warm(*args, **kwargs):
        pytest.fail("A new session repeated the model warmup")

    monkeypatch.setattr(core, "_tree_explainer", already_warm)
    second = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not second.exception
    assert json.loads(second.get_by_key(start.KEY).proto.json)["result"] is None
    assert json.loads(first.get_by_key(start.KEY).proto.json)["result"] == result


def test_portable_answer_statistics_score_without_the_learner_table(monkeypatch, tmp_path):
    original = core.answer_rules()
    portable = start._portable_rules()
    assert portable["medians"] == original["medians"]
    assert portable["edges_seconds"] == original["edges_seconds"]
    assert portable["accuracy_medians"] == [original["accuracy_medians"][i] for i in range(4)]
    cases = [([0], 1, 2), ([0, 1, 2], 2, 2), ([3], 1, 1), ([4, 6], 5, 0), (list(range(7)), 5, 3)]
    before = [start.flow_result(*case) for case in cases]
    monkeypatch.setattr(config, "DATA_CSV", tmp_path / "missing.csv")
    monkeypatch.setattr(config, "VAL_FILE", tmp_path / "missing-validation.csv")
    monkeypatch.setattr(core, "load_table", lambda: pytest.fail("Read the missing learner table"))
    start.warm.clear()
    story = json.loads((config.BASE / "story_facts.json").read_text(encoding="utf-8"))
    assert start.warm()["learners"] == story["data"]["cohort"]["value"]
    assert [start.flow_result(*case) for case in cases] == before
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception and not app.error
    result = _submit(app, {**ASK, "slots": [0, 1, 2], "per_day": 2}, key=start.KEY, trigger="ask")["result"]
    assert result["id"] == ASK["id"] and result["prob"] == before[1]["prob"]
    app.switch_page("views/service.py").run()
    assert not app.exception and app.error


def test_late_poses_and_calendar_use_the_available_art(tmp_path):
    for pose in ("cheer", "note-up"):
        (tmp_path / f"pose-{pose}.webp").touch()
    data = start._art_data(tmp_path)
    assert data["mascots"]["hello"] == data["mascots"]["cheer"]
    assert data["mascots"]["note-up"] == data["mascots"]["note-down"] == data["mascots"]["cheer"]
    assert data["mascots"]["worried"] == data["mascots"]["explain"] == "app/static/img/start/pose-note-up.webp"
    assert data["calendar_page"] is None
    corners = [[10, 20], [80, 22], [82, 90], [9, 88]]
    (tmp_path / "calendar.json").write_text(json.dumps(corners), encoding="utf-8")
    (tmp_path / "pose-calendar.webp").touch()
    assert start._art_data(tmp_path)["calendar_page"] == corners


@pytest.mark.parametrize(("slots", "per_day", "band", "prob", "rest", "goals"), [
    ([2, 3], 1, 2, .681, .726, [.461, .288, .212, .159]),
    ([2, 3, 4, 5, 6], 2, 2, .473, .517, [.185, .170, .165, .124]),
    ([0, 1, 2], 2, 2, .342, .470, [.285, .167, .121, .121]),
    ([0, 1, 2, 3, 4, 5], 3, 3, .153, .228, [.105, .102, .102, .102]),
    ([3], 1, 1, .798, None, [.561, .378, .292, .168]),
    ([0], 1, 2, .588, .732, [.455, .349, .214, .151]),
])
def test_presenter_examples(slots, per_day, band, prob, rest, goals):
    result = start.flow_result(slots, per_day, band)
    assert result["ok"] and result["prob"] == prob and result["rest"] == rest
    assert result["goals"] == [{"days": d, "prob": p} for d, p in zip((1, 3, 5, 7), goals, strict=True)]


@pytest.mark.parametrize(("per_day", "band"), list(product((1, 2, 3, 5), range(4))))
def test_all_calendar_answers_and_their_future_windows_match_the_model(per_day, band):
    # 여덟 칸짜리 모델 창을 직접 예측해, 일곱 날짜의 답과 미래 연습·휴식 시나리오를 대조해요.
    rows, masks, made = [], [], set()
    for mask in range(1, 256):
        slots = [day for day in range(8) if mask & (1 << day)]
        counts = [per_day * (mask & period).bit_count() for period in (0b11, 0b1100, 0b11110000)]
        row, columns, warnings = core.features_from_answers(slots, counts, accuracy_band=band)
        if min(slots) >= 4:
            assert row is None and warnings == ["no_recent_activity"]
        else:
            assert row is not None and not warnings
            masks.append(mask)
            rows.append(row)
            made.update(columns)
    raw = dict(zip(masks, core.predict(pd.concat(rows)), strict=True))
    threshold = core.load_meta()["threshold"]
    expected = {mask: min(round(float(prob), 3), round(threshold - 0.001, 3)) if prob < threshold
                else round(float(prob), 3) for mask, prob in raw.items()}
    assert len(expected) == 240
    for mask in range(1, 128):
        slots = [day for day in range(7) if mask & (1 << day)]
        assert start.valid_ask({"id": "week", "slots": slots, "per_day": per_day, "band": band})
        run = start.flow_result(slots, per_day, band)
        if mask not in expected:
            assert run == {"ok": False, "error": "no_recent_activity"}
            continue
        assert run["ok"] and run["prob"] == expected[mask]
        assert run["risk"] == (raw[mask] >= run["threshold"])
        assert run["rest"] == expected.get(mask << 1)
        assert (run["rest"] is None) == (min(slots) == 3)
        assert run["rest"] is None or run["rest"] > run["prob"]
        assert [goal["days"] for goal in run["goals"]] == [1, 3, 5, 7]
        for goal in run["goals"]:
            days = goal["days"]
            future = ((mask << days) | ((1 << days) - 1)) & 255
            assert goal["prob"] == expected[future] < run["prob"]
        reasons = run["reasons"]
        assert len({r["feature"] for r in reasons}) == len(reasons) == 3
        assert all(r["feature"] in made and r["text"] for r in reasons)
        assert [abs(r["shap"]) for r in reasons] == sorted([abs(r["shap"]) for r in reasons], reverse=True)

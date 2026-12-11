import json
from itertools import product
from math import exp

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import config
import core
from components import start
from test_home import _submit


ASK = {"id": "first", "slots": [2, 3], "per_day": 1, "band": 2}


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
    for bad in (None, [], {}, {k: v for k, v in ASK.items() if k != "id"}):
        assert not start.valid_ask(bad)
    for fields in (
        {"id": ""}, {"id": "k" * 65}, {"id": 1}, {"extra": 1},
        {"slots": []}, {"slots": None}, {"slots": [7]}, {"slots": [-1]}, {"slots": [1, 1]},
        {"slots": [False]}, {"slots": [1.0]}, {"slots": ["2"]}, {"slots": [[1]]},
        {"slots": list(range(8))}, {"band": "1"}, {"band": True}, {"band": -1}, {"band": 4},
        {"per_day": 0}, {"per_day": 4}, {"per_day": 6}, {"per_day": True}, {"per_day": 1.0},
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
    app.switch_page("views/model.py").run()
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
    expected = dict(zip(masks, (round(float(p), 3) for p in core.predict(pd.concat(rows))), strict=True))
    assert len(expected) == 240
    for mask in range(1, 128):
        slots = [day for day in range(7) if mask & (1 << day)]
        assert start.valid_ask({"id": "week", "slots": slots, "per_day": per_day, "band": band})
        run = start.flow_result(slots, per_day, band)
        if mask not in expected:
            assert run == {"ok": False, "error": "no_recent_activity"}
            continue
        assert run["ok"] and run["prob"] == expected[mask]
        assert run["risk"] == (run["prob"] >= run["threshold"])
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

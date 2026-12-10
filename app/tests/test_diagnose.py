import json
import re
from pathlib import Path

import pytest
from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest

import core
import ui


@pytest.fixture
def app():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.switch_page("views/diagnose.py").run()
    assert not at.exception
    return at


def lesson_node(at):
    # 위 메뉴(_nav)도 CCv2 라 첫 원소가 아니다. key 로 고른다
    return at.get_by_key("_lesson_user" if at.session_state["diag_mode"] == "user" else "_lesson_input")


def payload(at):
    return json.loads(lesson_node(at).proto.json)


def progress(at, answers, step=6):
    # AppTest가 직접 실행하지 않는 CCv2 프런트엔드의 상태 메시지예요.
    state = WidgetStates()
    state.widgets.add(id=lesson_node(at).proto.id,
                      json_value=json.dumps({"progress": {"step": step, "answers": answers}}))
    at._run(widget_state=state)
    assert not at.exception
    return payload(at)


def test_question_and_mid_lesson_round_trip(app):
    initial = payload(app)
    assert initial["progress"]["step"] == 0 and initial["mode"] == "input"
    assert initial["caps"] == core.answer_rules()["count_p99"]
    slots = core.answer_slots(app.session_state["lesson_started_at"])
    assert initial["periods"][0]["week"] == "오늘"
    assert [p["day"] for p in initial["periods"]] == [end.strftime("%m/%d") for _, end in slots]
    assert [p["range"] for p in initial["periods"]] == [
        f"{start:%m/%d %H:%M} ~ {end:%m/%d %H:%M}" for start, end in slots
    ]
    answers = {"slots": [0], "counts": [1, 0, 0], "n_languages": None, "accuracy_band": None}
    entered = progress(app, answers, step=1)
    app.switch_page("views/showcase.py").run()
    app.switch_page("views/diagnose.py").run()
    assert payload(app)["progress"] == entered["progress"]
    assert payload(app)["periods"] == initial["periods"]
    assert app.session_state["diagnosis"] is None


@pytest.mark.parametrize(("slots", "counts"), [(range(6), [10, 10, 3]), ([0], [1, 0, 0]), ([0], [25, 0, 0])],
                         ids=["keep", "risk", "above-quick-limit"])
def test_answers_result_and_coaching_round_trip(app, slots, counts):
    answers = {"slots": list(slots), "counts": counts, "n_languages": 1, "accuracy_band": 2}
    X, answered, warnings = core.features_from_answers(**answers)
    expected = core.predict(X)[0]
    outcome = progress(app, answers)["outcome"]
    assert outcome["prob"] == pytest.approx(expected)
    assert outcome["threshold"] == app.session_state["threshold"]
    assert [s["prob"] for s in outcome["scenarios"]] == [s["prob"] for s in core.what_if(answers)[:3]]
    assert len(outcome["prompts"]) == len(warnings)
    diagnosis = {"source": "answers", "user_id": None, "answers": answers,
                 "prob": pytest.approx(expected), "record_prob": None, "answered": answered, "warnings": warnings}
    assert app.session_state["diagnosis"] == diagnosis
    assert {m.label: m.value for m in app.metric}["답 6개 기준"] == ui.pct(expected)
    app.button(key="_to_coach").click().run()
    assert not app.exception and app.session_state["diagnosis"] == diagnosis
    app.switch_page("views/diagnose.py").run()
    assert payload(app)["progress"]["step"] == 6 and app.session_state["diagnosis"] == diagnosis


@pytest.mark.parametrize(("slots", "counts", "step"), [([], [0, 0, 0], 0), ([0], [None, 0, 0], 1),
                                                       ([0, 2], [30, 30, 0], 1)])
def test_hold_explains_where_to_edit_and_clears_result(app, slots, counts, step):
    progress(app, {"slots": [0], "counts": [1, 0, 0], "n_languages": 1, "accuracy_band": 2})
    outcome = progress(app, {"slots": slots, "counts": counts, "n_languages": None, "accuracy_band": None})["outcome"]
    assert outcome["prob"] is None and any(p["step"] == step for p in outcome["prompts"])
    assert app.session_state["diagnosis"] is None and not app.metric
    assert any(outcome["prompts"][0]["text"] in notice.value for notice in app.info)


def test_example_separates_record_and_answers(app):
    app.segmented_control(key="_diag_mode").select("user").run()
    assert not app.exception
    uid = app.session_state["diag_user"]
    example = core.answers_from_user(uid)
    data = payload(app)
    assert app.selectbox(key="_diag_user").proto.placeholder == "학습자를 고르거나 아이디를 입력해 주세요"
    assert data["mode"] == "user" and data["progress"]["step"] == 6
    assert tuple(data["progress"]["answers"]["counts"]) == example["answers"]["counts"]
    assert app.session_state["diagnosis"]["source"] == "user"
    assert app.session_state["diagnosis"]["user_id"] == uid
    assert app.session_state["diagnosis"]["record_prob"] == example["record_prob"]
    assert {m.label: m.value for m in app.metric} == {
        "실제 기록 기준": ui.pct(example["record_prob"]), "답 6개 기준": ui.pct(example["answers_prob"]),
    }
    bar_caption, = [c.value for c in app.caption if "막대가 길수록" in c.value]
    assert "여섯 답으로 계산한 예측" in bar_caption
    gauges = [node.proto.body for node in app.get("html") if 'class="dg-gauge"' in node.proto.body]
    assert len(gauges) == 2
    for gauge, score in zip(gauges, [example["record_prob"], example["answers_prob"]]):
        assert f'확률 막대: {ui.pct(score)}, 경고 기준 {ui.pct(data["outcome"]["threshold"])}' in gauge
    assert data["outcome"]["push_time"] == app.session_state["coach"]["push_time"]
    app.segmented_control(key="_diag_mode").select("input").run()
    assert payload(app)["progress"]["step"] == 0 and app.session_state["diagnosis"] is None


def test_contribution_bars_use_answer_shap_direction_and_relative_size(app):
    answers = {"slots": [0], "counts": [1, 0, 0], "n_languages": 1, "accuracy_band": 2}
    progress(app, answers)
    bars, = [node.proto.body for node in app.get("html") if '<ul class="dg-bars">' in node.proto.body]
    X, _, _ = core.features_from_answers(**answers)
    items = core.explain(X)
    rows = re.findall(r"<li .*?</li>", bars)
    assert len(items) == len(rows) == 3
    for item, row in zip(items, rows, strict=True):
        assert item["label"] in row and ui.feature_value(item["feature"], item["value"]) in row
        assert item["direction"] in row
        assert f'width: {abs(item["shap"] / items[0]["shap"]):.0%}' in row
    assert "%p" not in bars and "로그" not in bars


def test_answer_comparison_caption_uses_optional_model_metadata(app, monkeypatch):
    meta = core.load_meta().copy()
    monkeypatch.setattr(core, "load_meta", lambda: meta)
    progress(app, {"slots": [0], "counts": [1, 0, 0], "n_languages": 1, "accuracy_band": 2})
    check = meta.pop("answer_check")
    caption, = [c.value for c in app.caption if "같은 검증 기록" in c.value]
    assert f"{check['median_abs_diff'] * 100:.2f}%p" in caption
    assert f"{check['n']:,}명 중 {check['flips']:,}명" in caption
    app.run()
    assert not app.exception and not any("같은 검증 기록" in c.value for c in app.caption)


def phone_action(at, name, step=0):
    from streamlit.components.v2.bidi_component.main import _make_trigger_id

    node_id = lesson_node(at).proto.id
    event = {"event": "action", "value": {"name": name, "step": step}}
    state = WidgetStates()
    state.widgets.add(id=_make_trigger_id(node_id, "events"), json_trigger_value=json.dumps([event]))
    at._run(widget_state=state)
    assert not at.exception


def test_phone_example_restart_and_continue_actions(app):
    progress(app, {"slots": [], "counts": [0, 0, 0], "n_languages": None, "accuracy_band": None})
    phone_action(app, "example")
    assert payload(app)["mode"] == "user" and app.session_state["diagnosis"]["record_prob"] is not None
    phone_action(app, "restart")
    assert payload(app)["mode"] == "input" and payload(app)["progress"]["step"] == 0
    progress(app, {"slots": [0], "counts": [3, 0, 0], "n_languages": 1, "accuracy_band": None})
    result = app.session_state["diagnosis"].copy()
    phone_action(app, "coach")
    assert app.session_state["diagnosis"] == result
    assert not any(e.value == "나도 해 보기" for e in app.title)


def test_lesson_glyphs_have_web_fonts():
    # 둥근미소에 없는 · ✓ 는 SUIT 가 그리고, 두 글꼴 모두 없는 − 는 쓰지 않는다(시스템 글꼴로 빠짐)
    here = Path(__file__).parents[1] / "components"
    assert "\u2212" not in (here / "lesson.js").read_text(encoding="utf-8")
    css = (here / "lesson.css").read_text(encoding="utf-8")
    tokens = (here.parent / "static" / "style.css").read_text(encoding="utf-8")
    # R16: lesson.css uses the design token; the token itself must keep SUIT right after 둥근미소
    assert "var(--font-display)" in css and not re.search(r'"Dunggeunmiso",\s*sans-serif', css)
    assert re.search(r'--font-display:\s*"Dunggeunmiso",\s*"SUIT"', tokens)

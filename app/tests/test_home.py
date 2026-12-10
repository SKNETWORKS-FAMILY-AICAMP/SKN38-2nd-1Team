"""휴대폰의 샘플 전환, 직접 입력, 학습 경로를 확인해요."""
import json
from datetime import datetime, timedelta
import re
import subprocess

import pytest
from streamlit.components.v2.bidi_component.main import _make_trigger_id
from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest

import core
import ui
from components.frame import FRAME_CSS
from components.home import (
    HERE, HOME_JS, KST, LEARNING_PATH, VOCAB_LESSONS, _phone_reasons, phone_payload, pick_learners, stage_phone_payload,
    streak,
)
from components.lesson import DIAG_QUESTIONS, DIAG_TERMS, KG_DIAG_JS, LESSON_JS, warning_prompt
from components.reminder import push_reminder


@pytest.fixture(scope="module")
def learner():
    table = core.load_table().set_index("user_id")
    threshold = core.load_meta()["threshold"]

    def get(label="위험 높음"):
        uid = next(u for u, name in pick_learners().items() if name == label)
        return table.loc[uid], core.answers_from_user(uid), threshold

    return get


def test_learners_follow_rules_from_files():
    picks = pick_learners(include_prevent=True)
    original = pick_learners()
    assert list(original.values()) == ["위험 높음", "경계", "유지 예상"]
    assert list(picks.items())[:3] == list(original.items())
    val = core.load_val().set_index("user_id")
    high, edge, keep, prevent = picks
    assert set(picks) <= set(val.index)
    t = core.load_meta()["threshold"]
    assert val.prob[high] >= t and val.churn[high] == 1
    assert val.prob[edge] >= t and val.prob[edge] < val.prob[high]
    assert val.prob[keep] < t and val.churn[keep] == 0
    row = core.user_features(prevent)
    assert push_reminder(row.iloc[0], core.predict(row)[0], t)[1] == "prevent"


def test_selection_keeps_three_real_samples_when_no_prevent_learner_is_available(monkeypatch):
    expected = pick_learners()
    val = core.load_val()
    monkeypatch.setattr(core, "load_val", lambda: val[val.user_id.isin(expected)])
    assert pick_learners.__wrapped__(include_prevent=True) == expected


def _assert_prediction(data, features, threshold, basis):
    prob = float(core.predict(features)[0])
    assert data["trace"] == {"prob": prob, "threshold": threshold, "basis": basis}
    message, level = push_reminder(features.iloc[0], prob, threshold)
    assert data["push"] == {"message": message, "level": level}
    expected = core.explain(features, top=3)
    assert len(data["reasons"]) == len(expected) == 3
    scale = max(abs(item["shap"]) for item in expected)
    for reason, item in zip(data["reasons"], expected, strict=True):
        assert reason == {
            "feature": item["feature"], "label": item["label"], "direction": item["direction"],
            "value": ui.feature_value(item["feature"], item["value"]),
            "strength": pytest.approx(abs(item["shap"]) / scale if scale else 0),
        }


def test_reason_formatting_handles_missing_gap_and_zero_effects():
    row = core.features_from_answers([0], [1, 0, 0])[0]
    impacts = core.explain(row, top=len(row.columns))
    gap = next(item for item in impacts if item["feature"] == "session_gap_hours")
    assert _phone_reasons([gap])[0]["value"] == "간격 없음"
    zero = next(item for item in impacts if item["shap"] == 0)
    assert _phone_reasons([zero])[0]["strength"] == 0


def test_temporary_model_predicts_without_requesting_tree_explanations(monkeypatch, learner):
    row, example, threshold = learner()
    meta = {**core.load_meta(), "temporary": True, "model": None, "experiments": []}
    monkeypatch.setattr(core, "load_meta", lambda: meta)
    monkeypatch.setattr(core, "explain", lambda *args, **kwargs: pytest.fail("임시 모델에 트리 설명을 요청했어요."))
    answers = example["answers"]
    edit = {"id": "edit", "step": 6, "answers": answers}
    for event, features in ((None, core.user_features(row.name)), (edit, core.features_from_answers(**answers)[0])):
        data = phone_payload(row, example, threshold, event)
        assert data["trace"]["prob"] == float(core.predict(features)[0])
        assert data["reasons"] == [] and data["model_label"] is None


def _assert_scenario(data, answers, record=None):
    if record is None:
        variants = core.what_if(answers)
        features = core.features_from_answers(**answers)[0]
    else:
        variants = core.what_if_record(record, answers)
        features = record
    best = min(variants, key=lambda row: row["delta"])
    scenario = data["scenario"]
    assert scenario["id"] == best["id"] and scenario["label"] == best["label"]
    assert scenario["base_prob"] == data["trace"]["prob"] == float(core.predict(features)[0])
    assert scenario["prob"] == pytest.approx(best["prob"])
    assert scenario["delta"] == pytest.approx(best["delta"])
    assert scenario["prob"] - scenario["base_prob"] == pytest.approx(scenario["delta"])


def test_stage_still_opens_on_its_record_and_accepts_existing_diagnosis(learner):
    row, example, threshold = learner()
    data = stage_phone_payload(3, row, example, threshold)
    assert data["view"] == "app" and data["user"] == row.name and "scene" not in data
    assert data["push_time"] == "20:00" and data["event_id"] is None
    _assert_prediction(data, core.user_features(row.name), threshold, "record")
    json.dumps(data, allow_nan=False)
    answers = {"slots": [1, 2, 3, 4, 5], "counts": [2, 4, 4], "n_languages": 1, "accuracy_band": 2}
    live = stage_phone_payload(3, row, example, threshold, {"id": "p", "step": 6, "answers": answers})
    _assert_prediction(live, core.features_from_answers(**answers)[0], threshold, "answers")
    assert live["event_id"] == "p" and live["trace"]["prob"] < threshold and live["push"]["level"] == "prevent"


def test_phone_names_each_24h_slot_by_the_day_it_starts(learner):
    """칸은 예측 시점(토 01:14 KST)에서 거꾸로 센 24시간. 끝난 날로 부르면 목요일 03:13 연습이 금요일 칸에 찍혀요."""
    row, example, threshold = learner()
    d = phone_payload(row, example, threshold)
    reference = core.answer_rules()["reference"]
    starts = [s.astimezone(KST) for s, _ in core.answer_slots(reference.astimezone(KST))]
    days = "월화수목금토일"
    assert d["date"] == f"{starts[0].month}월 {starts[0].day}일 {days[starts[0].weekday()]}요일"
    assert [w["day"] for w in reversed(d["week"])] == [days[s.weekday()] for s in starts[:7]]
    periods = d["periods"]
    assert [p["week"] for p in periods] == ["오늘", *(days[s.weekday()] for s in starts[1:])]
    assert len(periods) == len(starts) == 8
    assert [p["day"] for p in periods] == [f"{s:%m/%d}" for s in starts]
    assert len(d["bands"]) == len(core.ACCURACY_CUTS) + 1
    last = (reference - timedelta(hours=float(row.hours_since_last))).astimezone(KST)
    k = min(example["answers"]["slots"])
    assert d["week"][-1 - k]["on"] and d["week"][-1 - k]["day"] == days[last.weekday()]


def test_phone_displays_the_selected_model_and_observed_limits(learner):
    data = phone_payload(*learner())
    meta = core.load_meta()
    assert data["model_label"] == meta["model"]["trial_id"] == "GB-R2-02"
    assert data["trace"]["threshold"] == meta["threshold"] == 0.38
    assert data["language_max"] == core.answer_rules()["language_max"]
    funnel = json.loads((HERE.parent / "assets/showcase/facts.json").read_text(encoding="utf-8"))["funnel"]
    horizon = datetime.fromisoformat(funnel["last_utc"]) - datetime.fromisoformat(funnel["ref_utc"])
    assert data["horizon_days"] == horizon / timedelta(days=1)


@pytest.mark.parametrize(("slots", "expected"), [([0, 1, 2, 5], 3), ([1, 2], 2), ([2, 3], 0), ([], 0)])
def test_streak_and_week_follow_the_active_input(learner, slots, expected):
    row, example, threshold = learner()
    answers = {**example["answers"], "slots": slots}
    d = phone_payload(row, example, threshold, {"id": "days", "step": 6, "answers": answers})
    assert d["initial"]["streak"] == streak(set(slots)) == expected
    assert d["initial"]["today_practiced"] == (0 in slots)
    assert d["initial"]["xp"] == 0 and d["initial"]["done_nodes"] == []
    assert len(d["week"]) == 7 and [day["on"] for day in reversed(d["week"])] == [k in slots for k in range(7)]


def test_paths_offer_real_questions_and_mark_upcoming_lessons(learner):
    available, *upcoming = LEARNING_PATH
    data = stage_phone_payload(0, *learner())
    assert data["course"] == "기초 영단어" and available["title"] == "습관 만들기 단어"
    assert data["lessons"] == VOCAB_LESSONS and data["initial"]["lesson_xp"] == 20
    assert available["items"] == list(VOCAB_LESSONS)
    assert [(item["kind"], item["prompt"]) for item in VOCAB_LESSONS.values()] == [
        ("meaning", "habit"), ("meaning", "practice"), ("fill", "Don't ____ up!"),
        ("meaning", "review"), ("fill", "Keep ____!"),
    ]
    assert [node["title"] for node in upcoming] == ["자주 쓰는 표현", "문장 순서 맞추기"]
    assert all(not node["items"] for node in upcoming)


@pytest.mark.parametrize("quiz", VOCAB_LESSONS.values(), ids=VOCAB_LESSONS.keys())
def test_each_word_has_one_explained_answer_and_the_right_choice_language(quiz):
    assert len(set(quiz["choices"])) == len(quiz["choices"]) == 3
    assert quiz["choices"].count(quiz["answer"]) == 1 and quiz["hint"]
    if quiz["kind"] == "fill":
        assert quiz["prompt"].count("____") == 1 and quiz["translation"]
        assert all(choice.isascii() and choice.isalpha() for choice in quiz["choices"])
        assert quiz["prompt"].replace("____", quiz["answer"]) in quiz["explanation"]
        assert quiz["translation"] in quiz["explanation"]
    else:
        assert quiz["kind"] == "meaning" and not quiz.get("translation")
        assert quiz["prompt"].isascii() and quiz["prompt"].isalpha()
        assert all(re.fullmatch(r"[가-힣]+", choice) for choice in quiz["choices"])
        assert quiz["prompt"] in quiz["explanation"] and quiz["answer"] in quiz["explanation"]


def _assert_inline_prompts(data, answers, expected_steps):
    features, _, codes = core.features_from_answers(**answers)
    assert set(expected_steps) <= set(codes)
    assert data["prompts"] == [warning_prompt(code) for code in codes]
    for code, step in expected_steps.items():
        hint = warning_prompt(code)
        assert hint["step"] == step and hint["text"]
    if features is None:
        assert data["trace"]["basis"] == "answers" and data["trace"]["prob"] is None
        assert data["scenario"] is None and data["push"] is None
        assert data["reasons"] == []
    else:
        _assert_prediction(data, features, core.load_meta()["threshold"], "answers")


@pytest.mark.parametrize(("slots", "counts", "languages", "expected_steps"), [
    (None, [1, 0, 0], 1, {"unknown_slots": 0}),
    ([], [0, 0, 0], 1, {"no_recent_activity": 0}),
    ([0, 4], [1, 0, None], 1, {"unknown_count_2": 3}),
    ([0], [1, 1, 0], 1, {"count_without_slot_1": 2}),
    ([0, 1], [1, 0, 0], 1, {"too_few_sessions_0": 1}),
    ([0], [999, 0, 0], 1, {"count_out_of_range_0": 1, "rare_count_0": 1}),
    ([2], [0, 25, 0], 3, {"rare_count_1": 2, "rare_languages": 4}),
    ([0, 4], [1, 0, 36], 1, {"rare_count_2": 3}),
    ([0], [10, 0, 0], 6, {"languages_out_of_range": 4, "rare_languages": 4}),
    ([0], [1, 0, 0], 2, {"more_languages_than_sessions": 4}),
    ([0, 2], [30, 30, 0], 1, {"sessions_exceed_imputed_rows": 1}),
])
def test_live_warnings_are_attached_to_the_offending_control(learner, slots, counts, languages, expected_steps):
    answers = {"slots": slots, "counts": counts, "n_languages": languages, "accuracy_band": None}
    data = phone_payload(*learner(), {"id": "edit", "step": 6, "answers": answers})
    _assert_inline_prompts(data, answers, expected_steps)


def test_total_session_limit_warns_on_combined_counts(learner):
    rules = core.answer_rules()
    answers = {"slots": [0, 2, 4], "counts": rules["count_max"], "n_languages": 1, "accuracy_band": None}
    assert sum(answers["counts"]) > rules["session_max"]
    data = phone_payload(*learner(), {"id": "total", "step": 6, "answers": answers})
    _assert_inline_prompts(data, answers, {"sessions_out_of_range": 1, "sessions_exceed_imputed_rows": 1})


def test_unobserved_accuracy_band_warns_at_accuracy_control(monkeypatch, learner):
    args = learner()
    rules = {**core.answer_rules(), "accuracy_medians": {}}
    monkeypatch.setattr(core, "answer_rules", lambda: rules)
    answers = {"slots": [1, 3], "counts": [2, 4, 0], "n_languages": 1, "accuracy_band": 0}
    data = phone_payload(*args, {"id": "accuracy", "step": 6, "answers": answers})
    _assert_inline_prompts(data, answers, {"unobserved_accuracy_band": 5})


def test_shared_diagnosis_terms_still_match_the_operator_questions():
    assert all(term in question for term, question in zip(DIAG_TERMS, DIAG_QUESTIONS, strict=True))
    assert DIAG_TERMS[4] == "실제로 연습한 언어 수"
    assert "data.terms.map" in KG_DIAG_JS and "예측 모델은 언어 학습 기록으로 학습했어요" in KG_DIAG_JS


def test_valid_answers_keep_their_score_when_no_what_if_is_available(learner):
    row, example, threshold = learner()
    rules = core.answer_rules()
    maximum = min(int(rules["medians"]["n_rows"]), rules["session_max"], rules["count_max"][0])
    answers = {**example["answers"], "slots": [0], "counts": [maximum, 0, 0], "accuracy_band": len(core.ACCURACY_CUTS)}
    data = phone_payload(row, example, threshold, {"id": "limit", "step": 6, "answers": answers})
    assert core.what_if(answers) == [] and data["scenario"] is None
    _assert_prediction(data, core.features_from_answers(**answers)[0], threshold, "answers")


def test_app_uses_original_local_mascots_and_font_tokens(learner):
    d = stage_phone_payload(0, *learner())
    for url in d["mascots"].values():
        path = HERE.parent / url.removeprefix("app/")
        assert path.name.startswith("A-") and path.read_bytes().startswith(bytes.fromhex("89504e470d0a1a0a"))
    css = FRAME_CSS + (HERE / "home.css").read_text() + (HERE / "lesson.css").read_text()
    assert not re.search(r"<[/\w!]", css)
    assert all("var(--font-" + role + ")" in css for role in ("body", "display"))
    home_style = (HERE / "home.css").read_text()
    for selector in (r"\.word-card", r"\.word-card \.translation"):
        assert re.search(selector + r"\s*\{[^}]*var\(--(?:ui-font\)|font-body,\s*var\(--ui-font\)\))", home_style)
    assert not re.search(r"ui-monospace|Menlo|Dunggeunmiso|SUIT", css)


@pytest.mark.parametrize(("name", "combined"), [("home", HOME_JS), ("lesson", LESSON_JS)], ids=["home", "lesson"])
def test_registered_module_has_one_export_and_parses(name, combined):
    assert combined.count("export default") == 1 and "export default" not in KG_DIAG_JS
    assert combined.count(KG_DIAG_JS) == (1 if name == "lesson" else 0)
    subprocess.run(["node", "--check", "--input-type=module"], input=combined, text=True, check=True)


def test_app_keeps_reduced_motion_and_shared_feature_formatting():
    assert "prefers-reduced-motion" in (HERE / "home.css").read_text()
    assert ui.feature_value("hours_since_last", 37.333056) == "37시간"


def test_rehearsal_answers_reproduce_the_gauge_and_both_practice_scenarios(learner):
    row, example, threshold = learner()
    answers = {"slots": [1], "counts": [1, 0, 0], "n_languages": 1, "accuracy_band": 0}
    data = stage_phone_payload(7, row, example, threshold, {"id": "rehearsal", "step": 6, "answers": answers})
    _assert_scenario(data, answers)
    outcomes = {s["id"]: s["prob"] for s in core.what_if(answers)}
    assert [f"{p:.1%}" for p in (data["trace"]["prob"], outcomes["today_plus_one"], outcomes["today_plus_two"])] == [
        "77.0%", "50.7%", "49.3%",
    ]


def test_total_count_warnings_name_the_total_across_all_three_periods():
    for code in ("sessions_out_of_range", "sessions_exceed_imputed_rows"):
        assert warning_prompt(code)["text"].startswith("전체 연습 횟수")


# 한 장 페이지 오른쪽 휴대폰(phone_column). 페이지 파일 없이 이 함수만 띄워 확인한다
def _phone_page():
    from components.home import phone_column
    phone_column()


def _phone_app():
    at = AppTest.from_function(_phone_page, default_timeout=30).run()
    assert not at.exception
    return at


def _phone(at, key="_showcase_phone"):
    return json.loads(at.get_by_key(key).proto.json)


def _submit(at, event, key="_showcase_phone"):
    state = WidgetStates()
    state.widgets.add(id=_make_trigger_id(at.get_by_key(key).proto.id, "events"),
                      json_trigger_value=json.dumps([{"event": "diagnosis", "value": event}]))
    at._run(widget_state=state)
    assert not at.exception
    return _phone(at, key)


def test_phone_column_mounts_the_high_risk_learner_once(learner):
    row, example, _ = learner()
    at = _phone_app()
    data = _phone(at)
    assert data["user"] == row.name and data["view"] == "app" and "scene" not in data
    assert data["trace"]["basis"] == "record" and data["push"]["level"] == "light"
    assert data["event_id"] is None and data["answers"] == json.loads(json.dumps(example["answers"]))
    assert len([n for n in at.get("bidi_component") if n.proto.id.endswith("-_showcase_phone")]) == 1


def test_keyed_phones_keep_separate_records_in_ordinary_containers():
    def two_phones():
        import streamlit as st
        from components.home import phone_column
        with st.container():
            phone_column()
        with st.columns(2)[1]:
            phone_column("dashboard_phone")

    app = AppTest.from_function(two_phones, default_timeout=30).run()
    assert not app.exception
    initial = _phone(app)
    other = initial["profiles"][1]["user"]
    right = _submit(app, {"user": other, "id": "select-right"}, "dashboard_phone")
    assert right["user"] == other and _phone(app) == initial
    left = _submit(app, {"user": initial["user"], "id": "edit-left", "step": 6, "answers": initial["answers"]})
    assert left["trace"]["basis"] == "answers" and _phone(app, "dashboard_phone") == right
    app.run()
    assert not app.exception
    assert _phone(app) == left and _phone(app, "dashboard_phone") == right


def test_each_persona_preview_matches_its_acknowledged_record_and_seeded_answers():
    at = _phone_app()
    profiles = _phone(at)["profiles"]
    assert [(p["user"], p["label"]) for p in profiles] == list(pick_learners(include_prevent=True).items())
    assert {p["level"] for p in profiles} == {"light", "coach", "prevent", "none"}
    threshold = core.load_meta()["threshold"]
    for profile in profiles:
        uid = profile["user"]
        record = _submit(at, {"user": uid, "id": "pick-" + uid})
        example = core.answers_from_user(uid)
        answers = json.loads(json.dumps(example["answers"]))
        assert record["user"] == uid and record["event_id"] == "pick-" + uid
        assert record["answers"] == answers and record["slots_estimated"] == example["slots_estimated"]
        assert [day["on"] for day in reversed(record["week"])] == [k in answers["slots"] for k in range(7)]
        assert record["initial"]["streak"] == streak(set(answers["slots"]))
        assert record["initial"]["today_practiced"] == (0 in answers["slots"])
        features = core.user_features(uid)
        _assert_prediction(record, features, threshold, "record")
        _assert_scenario(record, answers, features)
        assert profile["level"] == record["push"]["level"]
        for key in ("answers", "initial", "week", "trace", "reasons", "scenario", "push", "prompts", "slots_estimated"):
            assert profile["record"][key] == record[key]

        live = _submit(at, {"user": uid, "id": "edit-" + uid, "step": 6, "answers": answers})
        assert live["event_id"] == "edit-" + uid and live["answers"] == answers
        assert live["slots_estimated"] == example["slots_estimated"]
        _assert_prediction(live, core.features_from_answers(**answers)[0], threshold, "answers")
        assert live["prompts"] == [warning_prompt(code) for code in example["warnings"]]
        for key in ("trace", "reasons", "prompts", "push", "scenario"):
            assert profile["direct"][key] == live[key]
        _assert_scenario(live, answers)


def test_estimated_calendar_is_cleared_on_day_edits_and_restored_on_reset():
    at = _phone_app()
    sample = next(p for p in _phone(at)["profiles"] if p["record"]["slots_estimated"])
    uid = sample["user"]
    record = _submit(at, {"user": uid, "id": "sample"})
    answers = {**record["answers"], "accuracy_band": None}
    same_days = _submit(at, {"user": uid, "id": "accuracy", "step": 6, "answers": answers})
    assert same_days["slots_estimated"] and same_days["trace"]["basis"] == "answers"

    changed = {**answers, "slots": [0], "counts": [1, 0, 0], "n_languages": 1}
    assert changed["slots"] != record["answers"]["slots"]
    actual_days = _submit(at, {"user": uid, "id": "days", "step": 6, "answers": changed})
    assert actual_days["event_id"] == "days" and not actual_days["slots_estimated"]
    restored = _submit(at, {"user": uid, "id": "restore"})
    assert restored["slots_estimated"] and restored["answers"] == record["answers"]


def test_live_score_clears_and_recovers_as_two_controls_change():
    at = _phone_app()
    initial = _phone(at)
    uid, threshold = initial["user"], core.load_meta()["threshold"]
    first = {"slots": [0, 1], "counts": [2, 0, 0], "n_languages": 1, "accuracy_band": 1}
    edit = {"id": "first", "user": uid, "step": 6, "answers": first}
    scored = _submit(at, edit)
    _assert_prediction(scored, core.features_from_answers(**first)[0], threshold, "answers")
    assert scored["answers"] == first and scored["initial"]["streak"] == 2

    fewer = {**first, "counts": [1, 0, 0]}
    held = _submit(at, {**edit, "id": "held", "answers": fewer})
    assert held["event_id"] == "held" and held["answers"] == fewer
    _assert_inline_prompts(held, fewer, {"too_few_sessions_0": 1})

    fixed = {**fewer, "slots": [0]}
    repair = {**edit, "id": "fixed", "answers": fixed}
    ready = _submit(at, repair)
    assert ready["answers"] == fixed and ready["prompts"] == [] and ready["event_id"] == "fixed"
    assert ready["initial"]["streak"] == 1 and ready["trace"]["prob"] != scored["trace"]["prob"]
    _assert_prediction(ready, core.features_from_answers(**fixed)[0], threshold, "answers")
    _assert_scenario(ready, fixed)
    assert _submit(at, repair) == ready
    reset = _submit(at, {"id": "reset", "user": uid})
    assert reset["event_id"] == "reset" and reset["answers"] == initial["answers"]
    _assert_prediction(reset, core.user_features(uid), threshold, "record")


@pytest.mark.parametrize("counts", [[1, 0, 0], [0, 0, 0]], ids=["scored", "held"])
def test_existing_editor_session_restores_its_own_explanation(counts):
    at = _phone_app()
    record = _phone(at)
    answers = {**record["answers"], "slots": [0], "counts": counts}
    event = {"id": "editing", "user": record["user"], "step": 6, "answers": answers}
    live = _submit(at, event)
    assert live["reasons"] != record["reasons"]
    # 이전 버전에서 저장한 입력 결과에는 근거 목록이 없어요.
    saved = at.session_state["showcase_phone_result"].copy()
    del saved["reasons"]
    at.session_state["showcase_phone_result"] = saved
    at.run()
    assert not at.exception and _phone(at) == live


def test_malformed_events_and_edits_from_the_previous_persona_are_ignored():
    at = _phone_app()
    old = _phone(at)
    uid = old["profiles"][1]["user"]
    active = _submit(at, {"id": "switch", "user": uid})
    answers = active["answers"]
    edit = {"id": "edit", "user": uid, "step": 6, "answers": answers}
    for event in (
        {"user": uid}, {"id": "missing-user"}, {"id": "unknown-user", "user": "unknown"},
        {**edit, "step": 4}, {**edit, "answers": {}}, {**edit, "answers": {**answers, "slots": [-1]}},
        {**edit, "answers": {**answers, "xp": 99}}, {**edit, "prob": 1},
        {**edit, "answers": {**answers, "slots": None, "counts": {}, "accuracy_band": 99}},
        {**edit, "user": old["user"], "answers": old["answers"]},
    ):
        assert _submit(at, event) == active

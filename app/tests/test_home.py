"""무대 앱의 입력 경계, 학습 경로, 두 CCv2 진입점을 확인한다."""
import json
from datetime import timedelta
import re
import subprocess

import pytest
from streamlit.components.v2.bidi_component.main import _make_trigger_id
from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest

import core
import ui
from components.frame import FRAME_CSS
from components.home import HERE, HOME_JS, KST, LEARNING_PATH, VOCAB_LESSONS, phone_payload, pick_learners, stage_phone_payload, streak
from components.lesson import (DIAG_QUESTIONS, DIAG_TERMS, KG_DIAG_JS, LEARNER_QUESTIONS, LESSON_JS, initial_progress,
                               warning_prompt)
from components.reminder import push_reminder


@pytest.fixture(scope="module")
def learner():
    def get(label="위험 높음"):
        uid = next(u for u, name in pick_learners().items() if name == label)
        row = core.load_table().set_index("user_id").loc[uid]
        return row, core.answers_from_user(uid), core.load_meta()["threshold"]
    return get


def test_learners_follow_rules_from_files():
    picks = pick_learners()
    assert list(picks.values()) == ["위험 높음", "경계", "유지 예상"]
    val = core.load_val().set_index("user_id")
    high, edge, keep = picks
    t = core.load_meta()["threshold"]
    assert val.prob[high] >= t and val.churn[high] == 1
    assert val.prob[edge] >= t and val.prob[edge] < val.prob[high]
    assert val.prob[keep] < t and val.churn[keep] == 0


@pytest.mark.parametrize("label", ["위험 높음", "경계", "유지 예상"])
def test_payload_is_one_app_with_a_model_trace_and_a_reminder(learner, label):
    row, example, threshold = learner(label)
    data = phone_payload(row, example, threshold)
    assert data["view"] == "app" and data["user"] == row.name and "scene" not in data and "alert" not in data
    assert data["diagnosis"]["progress"] == initial_progress()
    assert data["trace"] == {"prob": example["record_prob"], "threshold": threshold, "basis": "record"}
    assert data["push"] == dict(zip(("message", "level"), push_reminder(row, example["record_prob"], threshold)))
    assert stage_phone_payload(3, row, example, threshold) == data
    json.dumps(data, allow_nan=False)


def test_evening_reminder_follows_the_latest_model_probability(learner):
    row, example, threshold = learner()
    phone = phone_payload(row, example, threshold)
    assert phone["push_time"] == "20:00" and phone["date"] == "3월 8일 금요일"
    assert phone["push"] == {"message": "오늘은 가볍게 5분만 복습해 볼까요? 조금씩 학습 습관을 만들어 보세요.", "level": "light"}
    assert phone_payload(*learner("유지 예상"))["push"]["level"] == "none"
    answers = example["answers"]
    after = phone_payload(row, example, threshold, {"id": "a", "step": 6, "answers": answers})
    X = core.features_from_answers(**answers)[0]
    prob = float(core.predict(X)[0])
    assert after["trace"] == {"prob": prob, "threshold": threshold, "basis": "answers"}
    assert after["push"] == dict(zip(("message", "level"), push_reminder(X.iloc[0], prob, threshold)))


def test_diagnosis_preview_gets_the_same_alert_as_the_phone(learner):
    """기준 아래라도 예방 알림이 가는 답: 진단 미리보기가 기준만 보면 '알림을 쉬어요'로 휴대폰과 어긋나요."""
    row, example, threshold = learner()
    answers = {"slots": [1, 2, 3, 4, 5], "counts": [2, 4, 4], "n_languages": 1, "accuracy_band": 2}
    phone = phone_payload(row, example, threshold, {"id": "p", "step": 6, "answers": answers})
    outcome = phone["diagnosis"]["outcome"]
    assert outcome["prob"] < threshold and outcome["push"] == phone["push"] and phone["push"]["level"] == "prevent"


def test_phone_names_each_24h_slot_by_the_day_it_starts(learner):
    """칸은 예측 시점(토 01:14 KST)에서 거꾸로 센 24시간. 끝난 날로 부르면 목요일 03:13 연습이 금요일 칸에 찍혀요."""
    row, example, threshold = learner()
    d = phone_payload(row, example, threshold)
    reference = core.answer_rules()["reference"]
    starts = [s.astimezone(KST) for s, _ in core.answer_slots(reference.astimezone(KST))]
    days = "월화수목금토일"
    assert d["date"] == f"{starts[0].month}월 {starts[0].day}일 {days[starts[0].weekday()]}요일"
    assert [w["day"] for w in reversed(d["week"])] == [days[s.weekday()] for s in starts[:7]]
    periods = d["diagnosis"]["periods"]
    assert periods[0]["week"] == "오늘" and [p["day"] for p in periods] == [f"{s:%m/%d}" for s in starts]
    last = (reference - timedelta(hours=float(row.hours_since_last))).astimezone(KST)
    k = min(example["answers"]["slots"])
    assert d["week"][-1 - k]["on"] and d["week"][-1 - k]["day"] == days[last.weekday()]


@pytest.mark.parametrize(("slots", "expected"), [([0, 1, 2, 5], 3), ([1, 2], 2), ([2, 3], 0), ([], 0)])
def test_streak_and_initial_day_come_from_real_slots(learner, slots, expected):
    row, example, threshold = learner()
    example = {**example, "answers": {**example["answers"], "slots": slots}}
    d = stage_phone_payload(0, row, example, threshold)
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


def test_only_submitted_habit_fields_reach_the_model(monkeypatch, learner):
    args = learner()
    calls = []
    score = core.features_from_answers

    def observe(**answers):
        calls.append(answers.copy())
        return score(**answers)

    monkeypatch.setattr(core, "features_from_answers", observe)
    for index in range(8):
        stage_phone_payload(index, *args)
    assert not calls
    answers = args[1]["answers"]
    submitted = {"id": "attempt", "step": 6, "answers": {**answers, "vocab_choice": VOCAB_LESSONS["habit"]["answer"], "xp": 99}}
    check = stage_phone_payload(4, *args, submitted)["diagnosis"]
    assert calls[0] == answers
    assert all(set(call) == set(initial_progress()["answers"]) for call in calls)
    assert check["id"] == "attempt" and check["progress"] == {"step": 6, "answers": answers}
    assert check["outcome"]["prob"] == pytest.approx(args[1]["answers_prob"])


@pytest.mark.parametrize(("index", "warning"), [(0, "unknown_slots"), (1, "unknown_count_0"), (2, "rare_count_1"),
                                                 (3, "too_few_sessions_2"), (4, "rare_languages"),
                                                 (4, "languages_out_of_range"), (4, "more_languages_than_sessions"),
                                                 (5, "unobserved_accuracy_band")])
def test_same_feature_term_in_question_warning_and_result(learner, index, warning):
    row, example, threshold = learner()
    check = phone_payload(row, example, threshold)["diagnosis"]
    term = DIAG_TERMS[index]
    assert term in DIAG_QUESTIONS[index] and check["questions"] == LEARNER_QUESTIONS
    prompt = warning_prompt(warning)
    assert term in prompt["text"] and prompt["step"] == index
    assert check["terms"][index] == term and "data.terms.map" in KG_DIAG_JS
    assert "예측 모델은 언어 학습 기록으로 학습했어요" in KG_DIAG_JS
    assert DIAG_TERMS[4] == "실제로 연습한 언어 수"


def test_invalid_submission_is_returned_to_its_own_attempt(learner):
    bad = {"id": "empty", "step": 6, "answers": {**initial_progress()["answers"], "slots": []}}
    check = stage_phone_payload(5, *learner(), bad)["diagnosis"]
    assert check["id"] == "empty" and check["outcome"]["prob"] is None
    assert any(w["step"] == 0 for w in check["outcome"]["prompts"])


def test_diagnosis_can_score_valid_answers_without_an_extra_practice_scenario(learner):
    row, example, threshold = learner()
    rules = core.answer_rules()
    maximum = min(int(rules["medians"]["n_rows"]), rules["session_max"], rules["count_max"][0])
    answers = {**example["answers"], "slots": [0], "counts": [maximum, 0, 0]}
    check = stage_phone_payload(3, row, example, threshold, {"id": "limit", "step": 6, "answers": answers})["diagnosis"]
    assert all(option["id"] != "today_plus_one" for option in check["outcome"]["scenarios"])
    assert check["outcome"]["prob"] == float(core.predict(core.features_from_answers(**answers)[0])[0])


def test_app_uses_original_local_mascots_and_font_tokens(learner):
    d = stage_phone_payload(0, *learner())
    for url in d["mascots"].values():
        path = HERE.parent / url.removeprefix("app/")
        assert path.name.startswith("A-") and path.read_bytes().startswith(bytes.fromhex("89504e470d0a1a0a"))
    css = FRAME_CSS + (HERE / "home.css").read_text() + (HERE / "lesson.css").read_text()
    assert not re.search(r"<[/\w!]", css)
    assert all("var(--font-" + role + ")" in css for role in ("body", "display"))
    assert re.search(r"\.word-card\s*\{[^}]*var\(--font-body\)", css)
    assert not re.search(r"ui-monospace|Menlo|Dunggeunmiso|SUIT", css)


@pytest.mark.parametrize(("name", "combined"), [("home", HOME_JS), ("lesson", LESSON_JS)], ids=["home", "lesson"])
def test_registered_module_has_one_export_and_parses(tmp_path, name, combined):
    assert combined.count("export default") == 1 and "export default" not in KG_DIAG_JS
    assert combined.count(KG_DIAG_JS) == 1
    script = tmp_path / (name + ".mjs")
    script.write_text(combined, encoding="utf-8")
    subprocess.run(["node", "--check", str(script)], check=True)


def test_app_submits_only_the_habit_check_and_offers_a_retry_after_four_seconds():
    app_js = (HERE / "home.js").read_text()
    assert app_js.count('mount.emit(') == 1 and 'mount.emit("diagnosis",' in app_js
    assert "RETRY_MS = 4000" in app_js and 'name === "retry"' in app_js and 'button("retry", "다시 시도"' in KG_DIAG_JS
    assert "kgDawn" not in app_js and "scene" not in app_js
    assert 'setTriggerValue' not in KG_DIAG_JS
    assert "prefers-reduced-motion" in (HERE / "home.css").read_text() and "phoneStill()" in app_js
    assert ui.feature_value("hours_since_last", 37.333056) == "37시간"


def test_rehearsal_answers_reproduce_the_gauge_and_both_practice_scenarios(learner):
    row, example, threshold = learner()
    answers = {"slots": [1], "counts": [1, 0, 0], "n_languages": 1, "accuracy_band": 0}
    check = stage_phone_payload(7, row, example, threshold, {"id": "rehearsal", "answers": answers})["diagnosis"]
    outcomes = {s["id"]: s["prob"] for s in check["outcome"]["scenarios"]}
    assert [f"{p:.1%}" for p in (check["outcome"]["prob"], outcomes["today_plus_one"], outcomes["today_plus_two"])] == [
        "74.2%", "50.1%", "48.5%",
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


def _phone(at):
    return json.loads(at.get_by_key("_showcase_phone").proto.json)


def _submit(at, event):
    state = WidgetStates()
    state.widgets.add(id=_make_trigger_id(at.get_by_key("_showcase_phone").proto.id, "events"),
                      json_trigger_value=json.dumps([{"event": "diagnosis", "value": event}]))
    at._run(widget_state=state)
    assert not at.exception
    return _phone(at)["diagnosis"]


def test_phone_column_mounts_the_high_risk_learner_once(learner):
    row, example, _ = learner()
    at = _phone_app()
    data = _phone(at)
    assert data["user"] == row.name and data["view"] == "app" and "scene" not in data
    assert data["trace"]["basis"] == "record" and data["push"]["level"] == "light"
    assert data["diagnosis"]["example_answers"] == json.loads(json.dumps(example["answers"]))
    assert len([n for n in at.get("bidi_component") if n.proto.id.endswith("-_showcase_phone")]) == 1


def test_phone_column_takes_only_a_finished_habit_check(learner):
    answers = learner()[1]["answers"]
    X, _, _ = core.features_from_answers(**answers)
    at = _phone_app()
    done = _submit(at, {"id": "ok-1", "step": 6, "answers": answers})
    assert done["id"] == "ok-1" and done["outcome"]["prob"] == float(core.predict(X)[0])
    assert _phone(at)["trace"] == {"prob": done["outcome"]["prob"], "threshold": done["outcome"]["threshold"], "basis": "answers"}
    for event in ({"id": "draft", "step": 4, "answers": {}}, {"id": "missing", "step": 6, "answers": {"counts": []}},
                  {"id": "bad", "step": 6, "answers": {"slots": [-1], "counts": [1, 0, 0], "n_languages": 1, "accuracy_band": 1}}):
        fresh = _phone_app()
        assert _submit(fresh, event)["id"] is None
        assert "showcase_diagnosis" not in fresh.session_state

"""무대 앱의 입력 경계, 학습 경로, 두 CCv2 진입점을 확인한다."""
import json
import re
import subprocess

import pytest

import core
import ui
from components.frame import FRAME_CSS
from components.home import HERE, HOME_JS, LEARNING_PATH, VOCAB_LESSONS, pick_learners, stage_phone_payload, streak
from components.lesson import DIAG_QUESTIONS, DIAG_TERMS, KG_DIAG_JS, LESSON_JS, initial_progress, warning_prompt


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
def test_each_scene_signals_one_app_without_replacing_its_data(learner, label):
    args = learner(label)
    initial = stage_phone_payload(0, *args)
    assert initial["view"] == "app" and initial["user"] == args[0].name
    assert initial["diagnosis"]["progress"] == initial_progress()
    for index in range(8):
        data = stage_phone_payload(index, *args)
        assert data == {**initial, "scene": index}
        json.dumps(data, allow_nan=False)


def test_lock_uses_the_actual_record_threshold_and_evening_time(learner):
    row, example, threshold = learner()
    phone = stage_phone_payload(6, row, example, threshold)
    assert phone["push_time"] == "20:00"
    assert phone["alert"] == f"마지막 연습 후 {round(row.hours_since_last)}시간이 지났어. 영단어 한 문제 같이 풀어 볼까?"
    assert stage_phone_payload(6, *learner("유지 예상"))["alert"] is None


def test_only_the_lock_screen_alert_can_float_outside_its_frame():
    css = (HERE / "home.css").read_text(encoding="utf-8")
    assert re.search(r"\.dg-phone\.locked \.dg-phone-scr:has\(\.notification\)\s*\{\s*overflow: visible", css)
    assert re.search(r"@media \(prefers-reduced-motion: no-preference\)\s*\{\s*\.notification\s*\{\s*animation:", css)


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
    check = stage_phone_payload(2, row, example, threshold)["diagnosis"]
    term = DIAG_TERMS[index]
    assert term in DIAG_QUESTIONS[index] == check["questions"][index]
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


def test_stage_actions_leave_key_navigation_to_nav_and_only_submit_the_habit_check():
    app_js = (HERE / "home.js").read_text()
    assert "keydown" not in app_js and 'role="tab"' not in app_js
    assert app_js.count('mount.emit(') == 1 and 'mount.emit("diagnosis",' in app_js
    assert 'addEventListener("kg-dawn"' in app_js and 'removeEventListener("kg-dawn"' in app_js
    assert 'if (app.scene === 7) kgDawn();' in app_js
    assert 'data-act="submit"' in app_js and 'inert' in app_js
    assert 'setTriggerValue' not in KG_DIAG_JS
    assert "prefers-reduced-motion" in (HERE / "home.css").read_text()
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


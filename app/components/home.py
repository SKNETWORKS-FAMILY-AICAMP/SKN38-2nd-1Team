"""한 장 페이지 오른쪽 킵고 앱. 학습 경로, 학습자 기록, 제출된 습관 점검 결과, 저녁 알림(reminder.push_reminder)을 공급해요."""
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

import core
import ui
from components.frame import FRAME_CSS, PHONE_ICONS_JS, PHONE_MOTION_JS, phone
from components.lesson import KG_DIAG_JS, LEARNER_QUESTIONS, LESSON_CSS, initial_progress, lesson_payload
from components.reminder import push_reminder

HERE = Path(__file__).parent
KST = ZoneInfo("Asia/Seoul")
WEEK = 7
REMINDER_TIME = "20:00"
VOCAB_LESSONS = {
    "habit": {
        "kind": "meaning", "prompt": "habit", "choices": ["습관", "취미", "약속"], "answer": "습관",
        "hint": "매일 되풀이해서 몸에 밴 행동이에요.",
        "explanation": "habit은 '습관'이에요. a good habit은 '좋은 습관'이에요.",
    },
    "practice": {
        "kind": "meaning", "prompt": "practice", "choices": ["기다리다", "연습하다", "청소하다"], "answer": "연습하다",
        "hint": "실력을 늘리려고 여러 번 해 보는 거예요.",
        "explanation": "practice는 '연습하다'예요. practice every day는 '매일 연습하다'예요.",
    },
    "give_up": {
        "kind": "fill", "prompt": "Don't ____ up!", "translation": "포기하지 마!",
        "choices": ["take", "make", "give"], "answer": "give",
        "hint": "'포기하다'는 영어로 ○○ up이에요.",
        "explanation": "give up은 '포기하다'예요. Don't give up!은 '포기하지 마!'예요.",
    },
    "review": {
        "kind": "meaning", "prompt": "review", "choices": ["예약하다", "복습하다", "출발하다"], "answer": "복습하다",
        "hint": "배운 것을 다시 살펴보는 거예요.",
        "explanation": "review는 '복습하다'예요. review new words는 '새 단어를 복습하다'예요.",
    },
    "keep_going": {
        "kind": "fill", "prompt": "Keep ____!", "translation": "계속 해 보자!",
        "choices": ["going", "go", "gone"], "answer": "going",
        "hint": "keep 뒤에는 -ing 모양이 와요.",
        "explanation": "keep -ing는 '계속 ~하다'예요. Keep going!은 '계속 해 보자!'라는 응원이에요.",
    },
}

LEARNING_PATH = (
    {"title": "습관 만들기 단어", "items": list(VOCAB_LESSONS)},
    {"title": "자주 쓰는 표현", "items": []},
    {"title": "문장 순서 맞추기", "items": []},
)
DEMO_START = {"xp": 0, "done_nodes": [], "daily_goal": 1, "lesson_xp": 20}

HOME_JS = PHONE_MOTION_JS + PHONE_ICONS_JS + KG_DIAG_JS + (HERE / "home.js").read_text(encoding="utf-8")
home_phone = st.components.v2.component(
    "dongo_home",
    # 기기 아래 phone-rail = 모델 한 줄(확률 · 기준 · 판정)과 "8시 알림 보기". home.js 가 채워요
    html='<div class="dg-home-device">' + phone('<div class="dg-home"></div>', "킵고 학습자 화면")
    + '<div class="phone-rail" aria-live="polite"></div></div>',
    css=FRAME_CSS + "\n" + LESSON_CSS + "\n" + (HERE / "home.css").read_text(encoding="utf-8"),
    js=HOME_JS,
)


@st.cache_data
def pick_learners():
    """검증셋에서 위험 높음 · 경계 · 유지 예상 1명씩 (r2 make_data.py 규칙). 6문항 예시와 what_if 가 되는 사람만."""
    val = core.load_val().merge(core.load_table(), on=["user_id", "churn"])
    t = core.load_meta()["threshold"]
    ok = val[val.n_sessions <= core.answer_rules()["medians"]["n_rows"]]
    rules = {
        "위험 높음": (ok[(ok.churn == 1) & (ok.sessions_last48h > 0)], val.prob.quantile(0.9)),
        "경계": (ok[ok.prob >= t], t + 0.03),
        "유지 예상": (ok[(ok.churn == 0) & (ok.n_active_days >= 5)], val.prob.quantile(0.1)),
    }
    picks = {}
    for label, (group, target) in rules.items():
        for uid in group.user_id.iloc[(group.prob - target).abs().argsort()]:
            try:
                answers = core.answers_from_user(uid)["answers"]
            except ValueError:
                continue
            if any(w["id"] == "today_plus_one" for w in core.what_if(answers)):
                picks[uid] = label
                break
    return picks


def streak(slots):
    """가장 최근 칸부터 이어진 연습 칸 수. 오늘 칸이 비어 있으면 하루가 안 끝났으니 어제부터 센다."""
    k = 0 if 0 in slots else 1
    n = 0
    while k + n in slots:
        n += 1
    return n


def phone_payload(row, example, threshold, diagnosis=None):
    """앱 데이터. 모델 입력은 제출된 학습 습관 답 여섯 개로만 만들고, 답이 없으면 학습자 기록의 예측을 써요.
    오늘 = 기준 시각에서 끝나는 24시간 칸. 칸 이름은 칸이 시작한 날(칸 대부분이 그날)이라, 휴대폰 날짜 · 요일 줄 ·
    점검 달력이 같은 날을 가리켜요. 끝난 날로 부르면 하루씩 밀려요(목요일 연습이 금요일로 보임)."""
    answers = example["answers"]
    slots = set(answers["slots"])
    progress = initial_progress()
    if diagnosis is not None:
        fields = ("slots", "counts", "n_languages", "accuracy_band")
        progress = {"step": 6, "answers": {k: diagnosis["answers"][k] for k in fields}}
    reference = core.answer_rules()["reference"].astimezone(KST)
    starts = [start.astimezone(KST) for start, _ in core.answer_slots(reference)]
    weekdays = "월화수목금토일"
    today = starts[0]
    check = {**lesson_payload("input", row.name, progress, reference, threshold, REMINDER_TIME), "questions": LEARNER_QUESTIONS}
    check["periods"] = [{**p, "day": f"{s:%m/%d}", "week": "오늘" if k == 0 else weekdays[s.weekday()]}
                        for k, (p, s) in enumerate(zip(check["periods"], starts))]  # 운영자 진단 페이지는 끝난 날 + 시간 범위 그대로
    prob, basis, state = check["outcome"]["prob"], "answers", None
    if prob is None:
        prob, basis, state = example["record_prob"], "record", row
    else:
        state = core.features_from_answers(**progress["answers"])[0].iloc[0]
    message, level = push_reminder(state, prob, threshold)
    return {
        "view": "app", "user": row.name, "time": "9:30", "push_time": REMINDER_TIME,
        "date": f"{today.month}월 {today.day}일 {weekdays[today.weekday()]}요일",
        "mascots": {name: ui.mascot_url(name) for name in ("basic", "happy", "worried", "cheer", "sleepy")},
        "initial": {**DEMO_START, "streak": streak(slots), "today_practiced": 0 in slots},
        "week": [{"day": weekdays[starts[k].weekday()], "on": k in slots} for k in reversed(range(WEEK))],
        "course": "기초 영단어", "path": LEARNING_PATH, "lessons": VOCAB_LESSONS,
        "push": {"message": message, "level": level},
        "trace": {"prob": prob, "threshold": threshold, "basis": basis},
        "diagnosis": {**check, "id": diagnosis["id"] if diagnosis else None, "example_answers": answers},
    }


def stage_phone_payload(scene, *args):
    """옛 발표 무대(views/stage.py, 메뉴에서 빠짐)가 부르던 이름. 장면 번호는 이제 쓰지 않아요."""
    return phone_payload(*args)


@st.fragment
def phone_column():
    """한 장 페이지 오른쪽 휴대폰. 위험 높음 학습자 기록으로 띄우고, 끝까지 답한 학습 습관 점검만 받아요.
    fragment 라 점검 결과가 오면 휴대폰만 다시 그려요 (왼쪽 문서는 그대로)."""
    uid = next(u for u, label in pick_learners().items() if label == "위험 높음")
    example = core.answers_from_user(uid)
    state = st.session_state

    def on_phone_diagnosis():
        submitted = state["_showcase_phone"].diagnosis
        if not isinstance(submitted, dict) or submitted.get("step") != 6 or not submitted.get("id"):
            return
        answers = submitted.get("answers")
        if not isinstance(answers, dict) or answers.keys() != example["answers"].keys():
            return
        try:
            core.features_from_answers(**answers)
        except (TypeError, ValueError):
            return
        state["showcase_diagnosis"] = submitted

    row = core.load_table().set_index("user_id").loc[uid]
    data = phone_payload(row, example, core.load_meta()["threshold"], state.get("showcase_diagnosis"))
    home_phone(key="_showcase_phone", data=data, on_diagnosis_change=on_phone_diagnosis)

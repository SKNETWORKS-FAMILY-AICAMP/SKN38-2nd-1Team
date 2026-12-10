from pathlib import Path

import streamlit as st

import core
import ui
from components.frame import FRAME_CSS, PHONE_ICONS_JS, PHONE_MOTION_JS, phone
from components.reminder import push_reminder

HERE = Path(__file__).parent
KG_DIAG_JS = (HERE / "lesson.js").read_text(encoding="utf-8")
LESSON_CSS = (HERE / "lesson.css").read_text(encoding="utf-8")
LESSON_JS = PHONE_MOTION_JS + PHONE_ICONS_JS + KG_DIAG_JS + """
export default function ({parentElement, data, setStateValue, setTriggerValue}) {
  return KGDiag.renderDiagnosis(parentElement.querySelector(".dg-lesson"), data, {
    progress: value => setStateValue("progress", value),
    action: value => setTriggerValue("action", value)
  });
}
"""
DIAG_TERMS = ("연습한 시간대", "최근 이틀 연습 횟수", "그 전 이틀 연습 횟수", "나머지 기간 연습 횟수", "실제로 연습한 언어 수", "정답률")
DIAG_QUESTIONS = tuple(term + ending for term, ending in zip(
    DIAG_TERMS, ("를 모두 골라 주세요", "는 몇 회예요?", "는 몇 회예요?", "는 몇 회예요?", "는 몇 개예요?", "은 어느 정도였어요?"),
))
_LOW, _MID, _HIGH = core.ACCURACY_CUTS
ACCURACY_BANDS = [f"{_LOW:.0%} 미만", f"{_LOW:.0%} 이상 {_MID:.0%} 미만",
                  f"{_MID:.0%} 이상 {_HIGH:.0%} 미만", f"{_HIGH:.0%} 이상"]
lesson = st.components.v2.component(
    "dongo_lesson",
    html='<div class="dg-lesson-device">' + phone(
        '<section class="dg-lesson" aria-label="학습 습관 질문"></section>', "킵고 학습 습관 진단"
    ) + '</div>',
    css=FRAME_CSS + "\n" + LESSON_CSS,
    js=LESSON_JS,
)


def lesson_payload(mode, user, progress, reference, threshold, push_time):
    """lesson 컴포넌트 data. 진단 페이지와 무대 진단 장면이 같이 쓴다. 숫자는 core 에서만."""
    answers = progress["answers"]
    X, _, warnings = core.features_from_answers(**answers) if progress["step"] == 6 else (None, [], [])
    periods = [
        {"day": end.strftime("%m/%d"),
         "week": "오늘" if mode == "input" and end == reference else "월화수목금토일"[end.weekday()],
         "range": f"{start:%m/%d %H:%M} ~ {end:%m/%d %H:%M}"}
        for start, end in core.answer_slots(reference)
    ]
    prob = None if X is None else float(core.predict(X)[0])
    push = None if X is None else dict(zip(("message", "level"), push_reminder(X.iloc[0], prob, threshold)))
    return {
        "mode": mode, "user": user, "questions": DIAG_QUESTIONS, "terms": DIAG_TERMS, "periods": periods, "caps": core.answer_rules()["count_p99"],
        "bands": ACCURACY_BANDS,
        "progress": progress, "logo": ui.mascot_url("basic"), "happy": ui.mascot_url("happy"), "worried": ui.mascot_url("worried"),
        "outcome": {"prob": prob, "threshold": threshold, "push": push,
                    "prompts": [warning_prompt(code) for code in warnings],
                    "scenarios": core.what_if(answers)[:3] if X is not None else [], "push_time": push_time},
    }


def initial_progress():
    return {"step": 0, "answers": {"slots": None, "counts": [None] * 3,
                                   "n_languages": None, "accuracy_band": None}}


def warning_prompt(code):
    """코드별로 킵고가 설명하고, 바로 고칠 수 있는 질문 번호(0부터)를 돌려줘요."""
    period = code.rsplit("_", 1)
    if period[-1] in ("0", "1", "2"):
        i = int(period[-1])
        reasons = {
            "unknown_count": "연습한 날이 있어요. 이 기간의 횟수를 골라 주세요.",
            "count_without_slot": "횟수를 적었다면 이 기간에 연습한 날도 골라 주세요.",
            "too_few_sessions": "연습한 날보다 횟수가 적어요. 횟수를 확인해 주세요.",
            "rare_count": "기록에서 드문 횟수예요. 맞게 적었는지 확인해 주세요.",
            "count_out_of_range": "학습 기록에서 본 범위를 넘었어요. 횟수를 다시 확인해 주세요.",
        }
        return {"step": i + 1, "text": f"{DIAG_TERMS[i + 1]} · {reasons[period[0]]}"}
    prompts = {
        "no_recent_activity": (0, "최근 나흘 안에 연습한 날이 있어야 예측할 수 있어요."),
        "unknown_slots": (0, "연습한 날을 골라 주세요."),
        "rare_languages": (4, "기록에서 드문 언어 수예요. 실제로 연습한 언어만 세어 주세요."),
        "languages_out_of_range": (4, "학습 기록에서 본 범위를 넘었어요. 언어 수를 확인해 주세요."),
        "more_languages_than_sessions": (4, "연습 횟수보다 언어가 많아요. 언어 수를 확인해 주세요."),
        "unobserved_accuracy_band": (5, "학습 기록에 없는 구간이에요. 정답률을 다시 확인해 주세요."),
        "sessions_out_of_range": (1, "학습 기록에서 본 횟수를 넘었어요. 기간별 횟수를 확인해 주세요."),
        "sessions_exceed_imputed_rows": (1, "횟수 합이 예측에 쓸 수 있는 기록 수보다 많아요. 기간별 횟수를 확인해 주세요."),
    }
    step, text = prompts.get(code, (0, "입력한 내용을 다시 확인해 주세요."))
    label = "전체 연습 횟수" if code in ("sessions_out_of_range", "sessions_exceed_imputed_rows") else DIAG_TERMS[step]
    return {"step": step, "text": f"{label} · {text}"}

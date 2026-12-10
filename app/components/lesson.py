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
# 학습자 앱(휴대폰 리듬 점검)에서 쓰는 같은 여섯 질문의 학습자 말투. 운영 진단 화면은 위 DIAG_QUESTIONS 를 그대로 써요
LEARNER_QUESTIONS = ("지난 8일 중 연습한 날을 골라 주세요", "최근 이틀 동안 몇 번 연습했어요?", "그 전 이틀 동안은 몇 번 했어요?",
                     "그보다 전에는 몇 번 했어요?", "요즘 연습하는 언어는 몇 개예요?", "문제를 얼마나 맞히는 편이에요?")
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
    low, mid, high = core.ACCURACY_CUTS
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
        "bands": [f"{low:.0%} 미만", f"{low:.0%} 이상 {mid:.0%} 미만", f"{mid:.0%} 이상 {high:.0%} 미만", f"{high:.0%} 이상"],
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
            "unknown_count": "횟수가 기억나지 않는구나.",
            "count_without_slot": "횟수는 있는데 고른 시간대가 없어.",
            "too_few_sessions": "횟수가 고른 칸 수보다 적어.",
            "rare_count": "학습 기록에서 드문 횟수야.",
            "count_out_of_range": "학습 기록에서 본 횟수 범위를 넘었어.",
        }
        return {"step": i + 1, "text": f"{DIAG_TERMS[i + 1]} · {reasons[period[0]]} 다시 확인해 볼까?"}
    prompts = {
        "no_recent_activity": (0, "최근 나흘 동안 연습한 칸이 없어. 시간대를 다시 볼까?"),
        "unknown_slots": (0, "시간대가 기억나지 않는구나. 칸을 다시 보거나 예시로 해 볼래?"),
        "rare_languages": (4, "학습 기록에서 드문 언어 수야. 연습한 언어만 다시 세어 볼까?"),
        "languages_out_of_range": (4, "학습 기록에서 본 언어 수 범위를 넘었어. 다시 세어 볼까?"),
        "more_languages_than_sessions": (4, "언어 수가 연습 횟수보다 많아. 언어 수를 다시 볼까?"),
        "unobserved_accuracy_band": (5, "이 정답률 구간은 학습 기록에 없어. 답을 확인하거나 건너뛸래?"),
        "sessions_out_of_range": (1, "전체 연습 횟수가 학습 기록 범위를 넘었어. 횟수를 다시 볼까?"),
        "sessions_exceed_imputed_rows": (1, "횟수 합이 학습셋에서 채운 기록 행 수보다 많아. 기간별 횟수를 다시 볼까?"),
    }
    step, text = prompts.get(code, (0, "답을 한 번 더 확인해 볼까?"))
    label = "전체 연습 횟수" if code in ("sessions_out_of_range", "sessions_exceed_imputed_rows") else DIAG_TERMS[step]
    return {"step": step, "text": f"{label} · {text}"}

from datetime import datetime
from functools import partial
from zoneinfo import ZoneInfo

import streamlit as st

import core
import ui
from components.lesson import initial_progress, lesson, lesson_payload


state = st.session_state
kst = ZoneInfo("Asia/Seoul")
if "lesson_progress" not in state:
    state["lesson_progress"] = initial_progress()
    state["lesson_started_at"] = datetime.now(kst)
    if not state["diag_user"]:
        state["diag_mode"] = "input"


def keep_progress():
    state["lesson_progress"] = state["_lesson_input"]["progress"]


def keep_action(key):
    state["lesson_action"] = state[key]["action"]


action = state.pop("lesson_action", None)
if action:
    if action["name"] == "coach" and state["diagnosis"]:
        st.switch_page("views/coach.py")
    elif action["name"] == "example":
        state["diag_mode"] = "user"
    elif action["name"] in ("restart", "edit"):
        if action["name"] == "edit":
            example = core.answers_from_user(state["diag_user"])
            state["lesson_progress"] = {"step": action["step"], "answers": example["answers"]}
        else:
            state["lesson_progress"] = initial_progress()
        state["lesson_started_at"] = datetime.now(kst)
        state["diag_mode"] = "input"

explanation, device = ui.stage("나도 해 보기")
state["_diag_mode"] = state["diag_mode"]
mode = explanation.segmented_control(
    "진단 방식", ["input", "user"], format_func={"input": "직접 입력", "user": "예시 학습자"}.get,
    required=True, key="_diag_mode", on_change=core.keep, args=("diag_mode",),
    label_visibility="collapsed",
)
rules = core.answer_rules()
threshold = state["threshold"]
user_id = None
record_prob = None
estimated = False
reference = state["lesson_started_at"]
progress = state["lesson_progress"]
if mode == "user":
    val = core.load_val().set_index("user_id")
    # 예시 버튼에서는 실제 기록과 답 기반 점수를 모두 비교할 수 있는 사람을 골라요.
    table = core.load_table().set_index("user_id").loc[val.index]
    scores = val.loc[table.n_sessions <= rules["medians"]["n_rows"], "prob"]
    labels = {
        scores.idxmax(): "위험 높음", (scores - threshold).abs().idxmin(): "기준 근처",
        scores.idxmin(): "위험 낮음",
    }
    if state["diag_user"] is None:
        state["diag_user"] = scores.idxmax()
    state["_diag_user"] = state["diag_user"]
    options = list(dict.fromkeys([*labels, state["diag_user"]]))
    explanation.selectbox("검증셋 학습자를 고르거나 아이디를 입력해 주세요", options,
                 format_func=lambda uid: f"{labels[uid]} · {uid}" if uid in labels else uid,
                 placeholder="학습자를 고르거나 아이디를 입력해 주세요",
                 accept_new_options=True, key="_diag_user", on_change=core.keep, args=("diag_user",))
    user_id = state["diag_user"]
    if user_id not in val.index:
        state["diagnosis"] = None
        explanation.info("검증셋에 없는 아이디예요. 다른 학습자를 골라 주세요.")
        st.stop()
    example = core.answers_from_user(user_id)
    progress = {"step": 6, "answers": example["answers"]}
    reference = rules["reference"].astimezone(kst)
    record_prob = example["record_prob"]
    estimated = example["slots_estimated"]

answers = progress["answers"]
data = lesson_payload(mode, user_id, progress, reference, threshold, state["coach"]["push_time"])
periods, accuracy_labels, prob = data["periods"], data["bands"], data["outcome"]["prob"]
finished = progress["step"] == 6
X, answered, warnings = core.features_from_answers(**answers) if finished else (None, [], [])
state["diagnosis"] = None if prob is None else {
    "source": "user" if mode == "user" else "answers", "user_id": user_id,
    "answers": answers, "prob": prob, "record_prob": record_prob,
    "answered": answered, "warnings": warnings,
}
with device:
    key = "_lesson_user" if mode == "user" else "_lesson_input"
    lesson(key=key, data=data, on_action_change=partial(keep_action, key),
           **({"on_progress_change": keep_progress} if mode == "input" else {}))

with explanation:
    with st.container(key="kg-diagnosis"):
        if not finished:
            st.subheader("최근 학습 습관", anchor=False)
            with st.container(key="kg-report-hero"):
                st.metric("현재 질문", f"{progress['step'] + 1} / 6")
            st.write("최근에 언제, 얼마나 연습했는지 휴대폰에 입력해 주세요.")
            st.caption("시간대는 한국 시각 기준이에요. 레슨이나 연습 하나를 마치면 한 번으로 세요.")
        else:
            st.subheader("진단 결과", anchor=False)
        scores_to_show = [(label, score) for label, score in
                          (("실제 기록 기준", record_prob), ("답 6개 기준", prob)) if score is not None]
        if scores_to_show:
            st.caption("다음 나흘 동안 학습 기록이 없을 확률이에요.")
            with st.container(key="kg-diag-scores"):
                for column, (label, score) in zip(st.columns(len(scores_to_show)), scores_to_show):
                    with column:
                        st.metric(label, ui.pct(score))
                        ui.gauge(score, threshold)
        if prob is not None:
            ui.risk_badge(prob, threshold)
        elif finished:
            prompts = data["outcome"]["prompts"]
            st.info(" ".join(p["text"] for p in prompts) or "휴대폰에서 답을 다시 확인해 주세요.",
                    title="답 6개 기준 판정을 보류했어요")
        if estimated:
            st.caption("예시의 일부 중간 시간대는 집계된 횟수에 맞춰 복원한 칸이에요.")
        details = st.container(horizontal=True, vertical_alignment="center")
        if finished:
            with details, st.popover("여섯 답 보기"):
                slots = answers["slots"]
                chosen = [periods[k]["range"] for k in slots or []]
                st.write("연습한 시간대 · " + (", ".join(chosen) or ("기억 안 남" if slots is None else "연습 없음")))
                for name, count in zip(("최근 48시간", "그 전 48시간", "나머지 기간"), answers["counts"]):
                    st.write(f"{name} · {count}회" if count is not None else f"{name} · 미응답")
                langs = answers["n_languages"]
                st.write(f"연습한 언어 · {langs}개" if langs else "연습한 언어 · 미응답")
                band = answers["accuracy_band"]
                st.write("정답률 · " + (accuracy_labels[band] if band is not None else "미응답"))
    if X is not None:
        meta = core.load_meta()
        if not meta.get("temporary"):
            with details, st.popover("모델이 크게 본 입력"):
                st.caption("여섯 답으로 계산한 예측에서 각 입력이 어느 쪽으로 작용했는지 보여 줘요. 막대가 길수록 영향이 커요.")
                ui.contrib_bars(core.explain(X))
        with details, st.popover("입력과 대체값 보기"):
            filled = [f for f in core.features() if f not in answered]
            st.write(f"{len(X.columns)}개 중 {len(answered)}개는 내 답이에요. 나머지 {len(filled)}개는 "
                     "학습셋에서 숫자는 중앙값, 문자는 가장 자주 나온 값으로 채워요.")
            st.markdown("**내 답** · " + ", ".join(core.FEATURE_LABELS.get(f, f) for f in answered))
            st.markdown("**학습셋에서 채운 값** · " + ", ".join(core.FEATURE_LABELS.get(f, f) for f in filled))
            if "session_gap_hours" in filled and X["session_gap_hours"].isna().iloc[0]:
                gap_note = "연습이 한 번이면 간격을 잴 수 없어 학습셋 중앙값으로 채워요."
                if not meta.get("temporary"):
                    gap_note += " 간격이 비어 있었다는 정보도 함께 입력해요."
                st.caption(gap_note)
            check = meta.get("answer_check")
            if check:
                st.caption(f"같은 검증 기록을 여섯 답으로 복원했을 때 실제 기록과의 예측 차이(절댓값)는 "
                           f"중앙값 {100 * check['median_abs_diff']:.2f}%p, 95분위 {100 * check['p95_abs_diff']:.2f}%p예요. "
                           f"기본 경고 기준 {ui.pct(meta['threshold'])}에서 판정이 바뀐 학습자는 "
                           f"{check['n']:,}명 중 {check['flips']:,}명이에요.")
        if st.button("학습 코칭으로 가기", key="_to_coach", type="primary"):
            st.switch_page("views/coach.py")

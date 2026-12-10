"""왼쪽 발표와 오른쪽 앱은 장면 이동과 학습 상태를 각각 관리한다."""

import streamlit as st

import core
from components.home import home_phone, stage_phone_payload
from components.stage import (BEATS, PRESENTATION_CUT, chart_payload, forest_people, set_scene, stage_data, stage_slides,
                              story, story_uid, threshold_table)

state = st.session_state
uid = story_uid()
initial = stage_data(uid)
example = initial["example"]
d = stage_data(uid, state["stage_done"]) if state.get("stage_done") is not None else initial


def on_phone_diagnosis():
    submitted = state["_stage_phone"].diagnosis
    if not isinstance(submitted, dict) or submitted.get("step") != 6 or not submitted.get("id"):
        return
    answers = submitted.get("answers")
    if not isinstance(answers, dict) or answers.keys() != example["answers"].keys():
        return
    try:
        X, _, _ = core.features_from_answers(**answers)
    except (TypeError, ValueError):
        return
    state["stage_phone_diagnosis"] = submitted
    if X is not None:
        state["stage_diagnosis_done"] = answers
        if any(row["id"] == "today_plus_one" for row in core.what_if(answers)):
            state["stage_done"] = answers


i = set_scene(state["scene"])
visual_data = {}
if i in (5, 6):
    validation = core.load_val()
    visual_data = {"curve": threshold_table(validation), "initial_cut": PRESENTATION_CUT,
                   "threshold": d["threshold"], "threshold_reason": d["threshold_reason"],
                   "example": {"record_prob": example["record_prob"]}}
    if i == 6:
        visual_data["forest"] = forest_people(validation)
elif i == 7:
    variants = [{k: row[k] for k in ("id", "prob", "delta")} for row in d["example"]["what_if"]]
    visual_data = {"threshold": d["threshold"], "example": {"what_if": variants},
                   "previous_answers": state.get("stage_diagnosis_done", d["example"]["answers"]) != d["example"]["answers"]}

chart_facts = chart_payload(i)

with st.container(horizontal=True, horizontal_alignment="center", gap=None, key="kg-stage"):
    with st.container(key="kg-stage-card"):
        stage_slides(key="_stage", data={"i": i, "scenes": story(d, chart_facts=chart_facts), "beats": BEATS,
                                        "d": visual_data, "chart_facts": chart_facts})
    with st.container(key="kg-stage-phone", width="content"):
        row = core.load_table().set_index("user_id").loc[uid]
        phone = stage_phone_payload(i, row, example, d["threshold"], state.get("stage_phone_diagnosis"))
        home_phone(key="_stage_phone", data=phone, on_diagnosis_change=on_phone_diagnosis)

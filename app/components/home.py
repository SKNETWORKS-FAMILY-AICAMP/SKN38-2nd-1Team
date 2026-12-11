"""검증 학습자의 실제 기록과 직접 입력을 같은 휴대폰에서 예측해요."""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

import core
import ui
from components.frame import FRAME_CSS, PHONE_ICONS_JS, PHONE_MOTION_JS, phone
from components.lesson import ACCURACY_BANDS, DIAG_TERMS, warning_prompt
from components.reminder import push_reminder
from components.showcase_charts import facts

HERE = Path(__file__).parent
KST = ZoneInfo("Asia/Seoul")
WEEK = 7
REMINDER_TIME = "20:00"
WEEKDAYS = "월화수목금토일"
ANSWER_FIELDS = ("slots", "counts", "n_languages", "accuracy_band")
PERSONA_NAMES = {"light": "보리", "coach": "다온", "prevent": "하늘", "none": "소라"}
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

HOME_JS = PHONE_MOTION_JS + PHONE_ICONS_JS + (HERE / "home.js").read_text(encoding="utf-8")
home_phone = st.components.v2.component(
    "dongo_home",
    html='<div class="kg-demo-body"><div class="dg-home-device">'
    + phone('<div class="dg-home"></div>', "킵고 학습자 화면", time="")
    + '<div class="phone-rail" aria-live="polite"></div></div>'
    + '<section class="kg-demo-why" aria-label="학습자 판단 근거" hidden></section></div>',
    css="\n".join((FRAME_CSS, (HERE / "home.css").read_text(encoding="utf-8"),
                   (HERE.parent / "static" / "learner_demo.css").read_text(encoding="utf-8"))),
    js=HOME_JS,
)


@st.cache_data(show_spinner=False)
def pick_learners(include_prevent=False):
    """검증셋에서 입력으로도 재현할 수 있는 학습자를 골라요."""
    val = core.load_val().merge(core.load_table(), on=["user_id", "churn"])
    t = core.load_meta()["threshold"]
    ok = val[val.n_sessions <= core.answer_rules()["medians"]["n_rows"]]
    rules = {
        "위험 높음": (ok[(ok.churn == 1) & (ok.sessions_last48h > 0) & (ok.prob >= t)], val.prob.quantile(0.9)),
        "경계": (ok[ok.prob >= t], t + 0.03),
        "유지 예상": (ok[(ok.churn == 0) & (ok.n_active_days >= 5) & (ok.prob < t)], val.prob.quantile(0.1)),
    }
    if include_prevent:
        rules["예방 알림"] = (ok[ok.prob < t], t)
    picks = {}
    for label, (group, target) in rules.items():
        for _, candidate in group.iloc[(group.prob - target).abs().argsort(kind="stable")].iterrows():
            uid = candidate.user_id
            if uid in picks:
                continue
            if label == "예방 알림" and push_reminder(candidate, candidate.prob, t)[1] != "prevent":
                continue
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


def _phone_reasons(items):
    """가장 큰 개인 기여도를 기준으로 표시할 막대 길이와 학습자용 값을 구해요."""
    scale = max((abs(item["shap"]) for item in items), default=0)
    return [
        {"feature": item["feature"], "label": item["label"], "value": ui.feature_value(item["feature"], item["value"]),
         "direction": item["direction"], "strength": abs(item["shap"]) / scale if scale else 0.0}
        for item in items
    ]


def _prediction(X, threshold, basis, warnings):
    """확률, 알림, 이유를 모두 같은 입력 행으로 계산해요."""
    prob = push = activity = None
    reasons = []
    if X is not None:
        prob = float(core.predict(X)[0])
        row = X.iloc[0]
        message, level = push_reminder(row, prob, threshold)
        push = {"message": message, "level": level}
        activity = {"days": int(row["n_active_days"]), "hours": float(row["hours_since_last"])}
        if not core.load_meta().get("temporary"):
            reasons = _phone_reasons(core.explain(X, top=3))
    return {"trace": {"prob": prob, "threshold": threshold, "basis": basis}, "push": push, "activity": activity, "reasons": reasons,
            "prompts": [warning_prompt(code) for code in warnings]}


def _practice_result(answers, threshold, periods, sample, *, record=None):
    """학습자가 보는 확률과 같은 기록에서 연습 조건을 바꿔 비교해요."""
    # 숫자로 확정되지 않은 입력은 그대로 보관해 학습자가 적은 자리에서 고칠 수 있어요.
    fields = (*answers["counts"], answers["n_languages"])
    invalid_steps = [step for step, value in enumerate(fields, 1) if isinstance(value, str)]
    if invalid_steps:
        result = _prediction(None, threshold, "answers", [])
        result["prompts"] = [
            {"code": "invalid_integer", "step": step,
             "text": f"{DIAG_TERMS[step]} 항목에 {1 if step == 4 else 0} 이상의 정수를 입력해 주세요."}
            for step in invalid_steps
        ]
        candidates = []
    elif record is None:
        answer_row, _, warnings = core.features_from_answers(**answers)
        result = _prediction(answer_row, threshold, "answers", warnings)
        candidates = core.what_if(answers) if answer_row is not None else []
    else:
        result = _prediction(record, threshold, "record", [])
        candidates = core.what_if_record(record, answers)
    comparisons = [{key: item[key] for key in ("id", "label", "prob", "delta")} for item in candidates]
    for item in comparisons:
        item["base_prob"] = result["trace"]["prob"]
    scenario = min(comparisons, key=lambda item: item["delta"], default=None)
    panel_scenario = scenario
    if record is not None:
        panel_scenario = next((item for item in comparisons if item["id"] == "today_plus_one"), None)
    slots = set(answers["slots"] or [])
    estimated = bool(sample.get("slots_estimated") and slots == set(sample["answers"]["slots"]))
    return {
        **result, "answers": answers, "scenario": scenario, "panel_scenario": panel_scenario, "slots_estimated": estimated,
        "initial": {**DEMO_START, "streak": streak(slots), "today_practiced": 0 in slots},
        "week": [{"day": periods[k]["weekday"], "on": k in slots} for k in reversed(range(WEEK))],
    }


def phone_payload(row, example, threshold, diagnosis=None):
    """샘플의 원본 기록 또는 입력한 연습 패턴을 휴대폰에 표시해요."""
    rules = core.answer_rules()
    reference = rules["reference"].astimezone(KST)
    funnel = facts()["funnel"]
    horizon = datetime.fromisoformat(funnel["last_utc"]) - datetime.fromisoformat(funnel["ref_utc"])
    meta = core.load_meta()
    model = meta.get("model") or {}
    selected = next((entry for entry in meta.get("experiments") or [] if entry.get("chosen")), {})
    model_label = model.get("trial_id") or model.get("name") or selected.get("model")
    windows = core.answer_slots(reference)
    # 기간 대부분이 속한 시작일로 이름을 붙여 주간 달력과 입력 화면의 요일을 맞춰요.
    today = windows[0][0]
    periods = [{"day": f"{s:%m/%d}", "weekday": WEEKDAYS[s.weekday()],
                "week": "오늘" if k == 0 else WEEKDAYS[s.weekday()], "range": f"{s:%m/%d %H:%M} ~ {e:%m/%d %H:%M}"}
               for k, (s, e) in enumerate(windows)]
    record = row[core.features()].to_frame().T
    source = diagnosis["answers"] if diagnosis is not None else example["answers"]
    result = _practice_result({key: source[key] for key in ANSWER_FIELDS}, threshold, periods, example,
                              record=record if diagnosis is None else None)
    if diagnosis is None:
        level = result["push"]["level"]
    else:
        _, level = push_reminder(row, float(core.predict(record)[0]), threshold)
    return {
        **result, "view": "app", "user": row.name, "event_id": diagnosis["id"] if diagnosis is not None else None,
        "profiles": [{"user": row.name, "name": PERSONA_NAMES[level], "label": "학습자 기록", "level": level}],
        "push_time": REMINDER_TIME,
        "date": f"{today.month}월 {today.day}일 {WEEKDAYS[today.weekday()]}요일",
        "periods": periods, "bands": ACCURACY_BANDS, "language_max": rules["language_max"],
        "horizon_days": horizon.days, "model_label": model_label,
        "mascots": {name: ui.mascot_url(name) for name in ("basic", "happy", "worried", "cheer", "sleepy")},
        "course": "기초 영단어", "path": LEARNING_PATH, "lessons": VOCAB_LESSONS,
    }


def stage_phone_payload(scene, *args):
    """옛 발표 무대(views/stage.py, 메뉴에서 빠짐)가 부르던 이름. 장면 번호는 이제 쓰지 않아요."""
    return phone_payload(*args)


def _valid_answer_event(answers, day_count):
    if not isinstance(answers, dict) or answers.keys() != set(ANSWER_FIELDS):
        return False
    days = answers["slots"]
    if days is not None and not (isinstance(days, list) and all(type(k) is int and 0 <= k < day_count for k in days)
                                 and len(days) == len(set(days))):
        return False

    def entered_number(value, minimum):
        return value is None or (type(value) is int and value >= minimum) or (isinstance(value, str) and bool(value))

    counts, languages, band = answers["counts"], answers["n_languages"], answers["accuracy_band"]
    return (isinstance(counts, list) and len(counts) == 3
            and all(entered_number(n, 0) for n in counts) and entered_number(languages, 1)
            and (band is None or (type(band) is int and 0 <= band < len(ACCURACY_BANDS))))


def _input_result(answers, sample, profiles):
    # JSON으로 비교해야 동일한 횟수 배열은 일치하고, 정수와 불리언은 구별돼요.
    if json.dumps(answers, sort_keys=True) == json.dumps(sample["answers"], sort_keys=True):
        profile = next(item for item in profiles if item["user"] == sample["user"])
        return {**profile["record"], **profile["direct"]}
    return _practice_result(answers, sample["trace"]["threshold"], sample["periods"], sample)


@st.fragment
def phone_column(key: str = "_showcase_phone"):
    """현재 컨테이너에 휴대폰을 그려요. 여러 대를 띄울 때는 서로 다른 키를 써요."""
    render_phone(key)


def render_phone(key: str = "_showcase_phone", *, panel_labels=None):
    """휴대폰을 그리고 같은 화면에서 판단을 설명할 수 있게 현재 결과를 돌려줘요."""
    samples, profiles = _sample_phones()
    first = profiles[0]["user"]
    state = st.session_state
    result_key = "showcase_phone_result" if key == "_showcase_phone" else f"keepgo_phone_result:{key}"
    active = state.get(result_key, {})
    if active.get("user", first) not in samples:
        active = state[result_key] = {}
    sample = samples[active.get("user", first)]
    saved_trace = active.get("trace", {})
    if saved_trace.get("basis") == "record":
        # 이전 화면에 저장된 기록 결과도 현재 샘플에서 다시 꺼내요.
        active = state[result_key] = {"user": sample["user"], "event_id": active.get("event_id")}
    elif "answers" in active:
        scenario = active.get("scenario")
        prob = saved_trace.get("prob")
        wrong_base = scenario is not None and (prob is None or scenario.get("base_prob") != prob)
        missing_result = not {"activity", "reasons", "scenario", "panel_scenario"} <= active.keys()
        if saved_trace.get("basis") != "answers" or missing_result or wrong_base or active.get("panel_scenario") != scenario:
            restored = _input_result(active["answers"], sample, profiles)
            active = state[result_key] = {**active, **restored}

    def on_phone_diagnosis():
        submitted = getattr(state.get(key), "diagnosis", None)
        if not isinstance(submitted, dict) or not isinstance(submitted.get("id"), str) or not submitted["id"]:
            return
        uid = submitted.get("user")
        if not isinstance(uid, str) or uid not in samples:
            return
        update = {"user": uid, "event_id": submitted["id"]}
        if submitted.keys() == {"user", "id", "step", "answers"}:
            current = state.get(result_key, {}).get("user", first)
            answers = submitted["answers"]
            if uid != current or submitted["step"] != 6 or not _valid_answer_event(answers, len(samples[uid]["periods"])):
                return
            sample = samples[uid]
            try:
                update.update(_input_result(answers, sample, profiles))
            except (TypeError, ValueError):
                return
        elif submitted.keys() != {"user", "id"}:
            return
        state[result_key] = update

    data = {**sample, **active, "profiles": profiles}
    if panel_labels is not None:
        data["panel_labels"] = panel_labels
    home_phone(key=key, data=data, on_diagnosis_change=on_phone_diagnosis)
    return data


@st.cache_data(show_spinner=False)
def _sample_phones():
    """선택 가능한 기록과 예측을 미리 계산해 직접 입력마다 원본 표를 다시 읽지 않아요."""
    table = core.load_table().set_index("user_id")
    threshold = core.load_meta()["threshold"]
    samples, profiles = {}, []
    for uid, label in pick_learners(include_prevent=True).items():
        sample = phone_payload(table.loc[uid], core.answers_from_user(uid), threshold)
        samples[uid] = sample
        fields = ("answers", "initial", "week", "trace", "reasons", "scenario", "panel_scenario", "push", "activity", "prompts", "slots_estimated")
        record = {key: sample[key] for key in fields}
        seeded = _practice_result(sample["answers"], threshold, sample["periods"], sample)
        direct = {key: seeded[key] for key in ("trace", "reasons", "prompts", "push", "activity", "scenario", "panel_scenario")}
        level = sample["push"]["level"]
        profiles.append({"user": uid, "name": PERSONA_NAMES[level], "label": label, "level": level,
                         "record": record, "direct": direct})
    return samples, profiles

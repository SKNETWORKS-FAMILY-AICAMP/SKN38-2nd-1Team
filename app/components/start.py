"""세 가지 답으로 현재, 내일 휴식, 연습 목표를 같은 모델에서 계산해요."""

from hashlib import sha256
import json
from math import exp
from pathlib import Path

import pandas as pd
import streamlit as st

import config
import core
from components.compare_status import compare_status
from components.service_result import display_risk, service_result
from components.tier_status import tier_status

HERE = Path(__file__).parent
ART = HERE.parent / "static" / "img" / "start"
KEY, RUN = "_start", "start_run"
PER_DAY = (1, 2, 3, 5)
GOAL_DAYS = (1, 3, 5, 7)
POSES = ("hello", "note-down", "note-up", "explain", "dance-1", "dance-2", "leap", "calendar", "cheer", "worried")
COPY = {
    "flow": "학습 습관 살펴보기",
    "today": "오늘 연습했어요", "yesterday": "마지막 연습이 어제예요", "last": "마지막 연습이 {days}일 전이에요",
    "one_day": "일주일 중 하루만 연습했어요", "days": "일주일 중 {days}일 연습했어요",
    "recent_none": "어제와 오늘은 연습하지 않았어요", "recent": "어제와 오늘 {count} 연습했어요",
    "total": "일주일 동안 모두 {count} 연습했어요", "count": "{n}번", "about": "{n}번쯤",
    "once": "다른 날 연습한 기록이 아직 없어요", "same_day": "하루에 여러 번 나눠 연습했어요",
    "returned": "하루로 끝내지 않고 다시 연습했어요", "accuracy": "맞힌 문제가 10개 중 7개보다 적어요",
}


def _read(name):
    return (HERE / name).read_text(encoding="utf-8")


def _start_component(html, css, js):
    label = COPY["flow"]
    fingerprint = sha256("\0".join((html, css, js, label)).encode())
    for source in (config.MODEL_FILE, config.META_FILE, Path(core.__file__), Path(__file__),
                   HERE / "compare_status.py", HERE / "tier_status.py", HERE / "service_result.py",
                   HERE / "reminder.py", HERE / "home.py", HERE / "start_priors.json"):
        fingerprint.update(sha256(source.read_bytes()).digest())
    revision = fingerprint.hexdigest()
    flow = (f'<section class="flow" id="start" tabindex="-1" aria-label="{label}" '
            f'data-revision="{revision}"></section>')
    return st.components.v2.component("keepgo_start", html=html + flow, css=css, js=js), revision


START, START_REVISION = _start_component(
    html=_read("start_hero.html"),
    css="\n".join((_read("start_hero.css"), _read("start_flow.css"),
                   _read("start_phone.css") if (HERE / "start_phone.css").is_file() else "",
                   _read("service_alarm.css"), _read("service_today.css"), _read("service_notify.css"),
                   _read("service_practice.css"), _read("service_streak.css"), _read("service_next.css"),
                   _read("service_path.css"), _read("service_my.css"), _read("service_compare.css"), _read("service_tier.css"),
                   ".hero {scroll-margin-top: var(--site-nav-h, 48px);}")),
    js="\n".join(_read(name) for name in ("start_copy.js", "service_compare.js", "service_tier.js", "start_hero.js", "start_flow.js",
                                         "service_alarm.js", "service_today.js", "service_notify.js",
                                         "service_practice.js", "service_streak.js", "service_next.js",
                                         "service_path.js", "service_my.js", "start.js")),
)


def _art_data(folder):
    available = {pose: f"pose-{pose}.webp" for pose in POSES if (folder / f"pose-{pose}.webp").is_file()}
    cheer = available.get("cheer", "app-flame.webp")
    note = available.get("note-up", cheer)
    images = {pose: available.get(pose, note if pose in ("explain", "worried") else cheer) for pose in POSES}
    if "note-up" not in available or "note-down" not in available:
        images["note-up"] = images["note-down"] = cheer
    page = folder / "calendar.json"
    corners = None
    if "calendar" in available and page.is_file():
        corners = json.loads(page.read_text(encoding="utf-8"))
    return {"mascots": {pose: f"app/static/img/start/{image}" for pose, image in images.items()}, "calendar_page": corners}


@st.cache_resource(show_spinner=False)
def _portable_rules():
    """원본 표가 없는 배포에서는 이 모델 학습셋에서 내보낸 집계값을 사용해요."""
    rules = json.loads(_read("start_priors.json"))
    if rules["model_sha256"] != sha256(config.MODEL_FILE.read_bytes()).hexdigest():
        raise ValueError("Model and answer statistics differ")
    return rules


def valid_ask(ask) -> bool:
    required = {"id", "slots", "per_day", "band"}
    if not isinstance(ask, dict) or not required <= ask.keys() <= required | {"today_index", "assumed_today"}:
        return False
    slots = ask["slots"]
    today_index = ask.get("today_index", 0)
    assumed_today = ask.get("assumed_today", False)
    return (
        isinstance(ask["id"], str) and 1 <= len(ask["id"]) <= 64
        and isinstance(slots, list) and 1 <= len(slots) <= 7
        and all(type(day) is int and 0 <= day <= 6 for day in slots)
        and len(set(slots)) == len(slots)
        and type(ask["per_day"]) is int and ask["per_day"] in PER_DAY
        and type(ask["band"]) is int and 0 <= ask["band"] <= len(core.ACCURACY_CUTS)
        and type(today_index) is int and 0 <= today_index < 7
        and type(assumed_today) is bool
        and (not assumed_today or (0 in slots and all(day == 0 or day >= 4 for day in slots)))
    )


def reason_text(feature: str, value: float, per_day: int) -> str:
    n = round(value)
    if feature == "hours_since_last":
        days = int(value // 24)
        if days < 2:
            return COPY[("today", "yesterday")[days]]
        return COPY["last"].format(days=days)
    if feature == "n_active_days":
        return COPY["one_day"] if n == 1 else COPY["days"].format(days=n)
    if feature in ("sessions_last48h", "n_sessions"):
        if feature == "sessions_last48h" and n == 0:
            return COPY["recent_none"]
        count = COPY["about" if per_day == 5 else "count"].format(n=n)
        return COPY["recent" if feature == "sessions_last48h" else "total"].format(count=count)
    if feature == "span_days":
        if value == 0:
            return COPY["once"]
        return COPY["same_day" if value < 1 else "returned"]
    if feature == "accuracy":
        return COPY["accuracy"]
    raise KeyError(feature)


def _answer_row(slots, per_day, band):
    counts = [per_day * days for days in core._slots_per_period(slots)]
    if config.DATA_CSV.is_file():
        return core.features_from_answers(slots, counts, accuracy_band=band)
    if not any(day < 4 for day in slots):
        return None, [], ["no_recent_activity"]
    # 이 흐름에서는 검증된 날짜·횟수만 들어와요. 원래 변환식과 중앙값으로 똑같은 입력 행을 만들어요.
    rules = _portable_rules()
    made = core._recalled_features(slots, counts, None, band, rules)
    row = core._complete_answer_row(made, rules["medians"])
    return pd.DataFrame([row], columns=core.features()), list(made), []


def flow_result(slots: list[int], per_day: int, band: int, *, today_index=None, assumed_today=False) -> dict:
    current, made, warnings = _answer_row(slots, per_day, band)
    if current is None:
        return {"ok": False, "error": "no_recent_activity" if "no_recent_activity" in warnings else "bad_input"}

    # 내일 쉬면 오늘의 기록도 한 칸 늙어요. 연습 목표에서는 미래의 각 날짜를 같은 횟수로 채워요.
    rest, _, _ = _answer_row([slot + 1 for slot in slots], per_day, band)
    rows = [current, rest]
    for days in GOAL_DAYS:
        later = [*range(days), *(slot + days for slot in slots if slot + days < 8)]
        rows.append(_answer_row(later, per_day, band)[0])
    predictions = core.predict(pd.concat([row for row in rows if row is not None], ignore_index=True))
    threshold = core.load_meta()["threshold"]
    values = iter(predictions)
    prob, tomorrow, *goals = [None if row is None else display_risk(next(values), threshold) for row in rows]

    # 학습셋 중앙값으로 채운 열은 본인의 답에서 나온 이유로 보여주지 않아요.
    ranked = core.explain(current, top=len(core.features()))
    reasons = [r for r in ranked if r["feature"] in made][:3]
    rules = core.answer_rules() if config.DATA_CSV.is_file() else _portable_rules()
    service = service_result(
        current.iloc[0], predictions[0], threshold, slots=slots, per_day=per_day, band=band,
        rules=rules, goals=GOAL_DAYS, today_index=today_index, assumed_today=assumed_today,
    )
    try:
        tier = tier_status(current.iloc[0], float(predictions[0]), threshold)
    except FileNotFoundError:
        tier = None
    return {
        "ok": True, "prob": prob, "threshold": threshold, "risk": bool(predictions[0] >= threshold), "rest": tomorrow,
        "compare": compare_status(
            current.iloc[0], float(predictions[0]), threshold,
            slots=slots, per_day=per_day, band=band,
            answer_row=_answer_row, per_day_options=PER_DAY,
        ),
        "tier": tier,
        **service,
        "goals": [{"days": days, "prob": value} for days, value in zip(GOAL_DAYS, goals, strict=True)],
        "reasons": [{"feature": r["feature"], "text": reason_text(r["feature"], r["value"], per_day),
                     "up": r["shap"] > 0, "shap": round(r["shap"], 3)} for r in reasons],
    }


def on_ask() -> bool:
    sent = getattr(st.session_state.get(KEY), "ask", None)
    if not valid_ask(sent) or (st.session_state.get(RUN) or {}).get("id") == sent["id"]:
        return False
    try:
        result = flow_result(sent["slots"], sent["per_day"], sent["band"],
                             today_index=sent.get("today_index"), assumed_today=sent.get("assumed_today", False))
    except ValueError:
        result = {"ok": False, "error": "bad_input"}
    st.session_state[RUN] = {"id": sent["id"], **result}
    return True


@st.cache_resource(show_spinner=False)
def warm():
    """첫 방문에 모델과 설명기를 불러오고, 화면에 쓰는 공통 수치를 한 번만 읽어요."""
    core.load_model()
    core._tree_explainer()
    if config.DATA_CSV.is_file():
        core.answer_rules()
    meta = core.load_meta()
    rates = meta["error_by_active_days"]
    signals = sorted(meta["shap"]["mean_abs"], key=lambda signal: signal["mean_abs"], reverse=True)[:5]
    test = meta["test"]
    return {
        "learners": json.loads((HERE.parent / "story_facts.json").read_text(encoding="utf-8"))["data"]["cohort"]["value"],
        "threshold": meta["threshold"],
        "base_prob": 1 / (1 + exp(-meta["shap"]["base_value"])),
        "active_rates": [day["churn_rate"] for day in rates],
        "evidence": {
            "days": [{"label": day["segment"], "rate": day["churn_rate"], "n": day["n"]} for day in rates],
            "signals": [{"label": signal["label"], "share": signal["share"]} for signal in signals],
            "test": {"recall": test["recall"], "precision": test["precision"], "stopped": test["tp"] + test["fn"],
                     "found": test["tp"], "flagged": test["tp"] + test["fp"]},
        },
    }


def start():
    START(key=KEY, on_ask_change=on_ask, data={
        "revision": START_REVISION, "result": st.session_state.get(RUN), "meta": warm(),
        **_art_data(ART),
    })
    if on_ask():
        st.rerun()

"""발표 무대의 분석 자료와 실제 서비스 예측을 장면 순서에 맞게 전달한다."""
import json
import math
from pathlib import Path

import numpy as np
import streamlit as st

import core
import ui
from components.home import pick_learners

HERE = Path(__file__).parent
NAV = ("킵고", "학습 기록", "이탈 정의", "모델 비교", "예측 변수", "경고 기준", "저녁 알림", "한 번 더")
LAST = len(NAV) - 1
# 장면별 전체 비트 수. 첫 화면도 한 비트로 센다.
BEATS = (1, 1, 2, 3, 2, 1, 1, 1)
SLOGAN = {"head": "포기하기 전에,\n킵고가 한 번 더",
          "sub": "이탈 예측 모델이 위험한 날을 찾고, 킵고가 그날 저녁 먼저 말을 걸어요."}

def _chart_asset(name):
    path = HERE / name
    return path.read_text(encoding="utf-8") if path.is_file() else ""


STAGE_JS = _chart_asset("charts.js") + "\n" + (HERE / "stage.js").read_text(encoding="utf-8")
STAGE_CSS = _chart_asset("charts.css") + "\n" + (HERE / "stage.css").read_text(encoding="utf-8")

stage_slides = st.components.v2.component(
    "keepgo_stage",
    html='<div class="kg-stage" aria-live="polite"></div>',
    css=STAGE_CSS, js=STAGE_JS,
)


def story_uid():
    return next(uid for uid, label in pick_learners().items() if label == "위험 높음")


def _plain(value):
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    return None if isinstance(value, float) and not math.isfinite(value) else value


PRESENTATION_CUT = .42  # tests/test_stage.py ties this to models/meta.json
FOREST_LIMIT = 169


@st.cache_data
def threshold_table(val):
    """검증셋 전체에서 경계값과 같은 사람도 경고에 포함한다."""
    left = val.churn.to_numpy() == 1
    prob = val.prob.to_numpy()
    thresholds = np.arange(5, 96) / 100
    positives, negatives = np.sort(prob[left]), np.sort(prob[~left])
    caught = len(positives) - np.searchsorted(positives, thresholds, side="left")
    false = len(negatives) - np.searchsorted(negatives, thresholds, side="left")
    rows = []
    for t, hit, alarm in zip(thresholds, caught.tolist(), false.tolist()):
        warned = hit + alarm
        rows.append({"t": float(t), "n": len(val), "n_churn": len(positives),
                     "flagged": warned, "caught": hit, "missed": len(positives) - hit, "false_alarm": alarm,
                     "recall": hit / len(positives) if len(positives) else None,
                     "precision": hit / warned if warned else None})
    return rows


@st.cache_data
def forest_people(val):
    """확률 구간과 실제 이탈 여부로 층화한다. 기둥 하나는 실제 검증 학습자 한 명이다."""
    ordered = val.sort_values("prob", kind="stable")
    if len(ordered) > FOREST_LIMIT:
        bins = np.minimum((ordered.prob * 10).astype(int), 9)
        groups = [group for _, group in ordered.groupby([bins, ordered.churn], sort=True)]
        capacity = np.array([len(group) - 1 for group in groups])
        quota = capacity * (FOREST_LIMIT - len(groups)) / capacity.sum()
        counts = 1 + np.floor(quota).astype(int)
        remainder = np.argsort(-(quota % 1), kind="stable")
        counts[remainder[:FOREST_LIMIT - counts.sum()]] += 1
        samples = []
        for group, count in zip(groups, counts):
            indices = np.linspace(0, len(group) - 1, count, dtype=int) if count > 1 else [len(group) // 2]
            samples.extend(group.iloc[indices][["prob", "churn"]].itertuples(index=False, name=None))
    else:
        samples = list(ordered[["prob", "churn"]].itertuples(index=False, name=None))
    # 같은 사람이 회전이나 기준 변경 뒤에도 같은 자리에 있게 한다.
    order = np.random.default_rng(17).permutation(len(samples))
    return [{"p": float(samples[i][0]), "churn": bool(samples[i][1])} for i in order]


@st.cache_data
def stage_data(uid, answers=None):
    """기록 기준 예측과 마지막으로 마친 진단 답의 조건별 예측을 함께 보관한다."""
    meta = core.load_meta()
    record = core.answers_from_user(uid)
    answers = answers or record["answers"]
    chosen = next((r for r in meta.get("experiments") or [] if r.get("chosen") is True), {})
    return _plain({
        "threshold": meta["threshold"], "threshold_reason": meta.get("threshold_reason"),
        "model": f"{'DL·부스팅' if chosen.get('family') == 'DL' else chosen.get('family', '팀')} 파트 대표 {chosen['model']}"
                 if chosen.get("model") else "시연용 임시 모델",
        "initial_metrics": core.metrics_at(PRESENTATION_CUT),
        "example": {"uid": uid, "record_prob": record["record_prob"], "answers": answers,
                    "what_if": core.what_if(answers)},
    })


def load_story_facts():
    path = HERE.parent / "story_facts.json"
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def fact_text(fact):
    """자료가 있으면 출처의 표시 자릿수를 유지한다."""
    if not fact or fact.get("value") in (None, "TODO"):
        return "미집계"
    return fact.get("display", str(fact["value"]))


@st.cache_data(max_entries=4, show_spinner=False)
def _chart_payload(path, modified_ns, index):
    # 파일이 교체되면 수정 시각이 달라져 캐시도 바뀐다.
    with path.open(encoding="utf-8") as f:
        facts = json.load(f)
    if index == 3:
        return {k: facts[k] for k in ("team_split", "model_comparison", "selection") if k in facts}
    shap = facts["shap"]
    points = [{**p, "value": round(p["value"], 3) if p["value"] is not None else None,
               "shap": round(p["shap"], 3)} for p in shap["points"]]
    # 평균·모델·출처를 함께 전송한다. 검산용 원 마진은 파일에만 둔다.
    shap_meta = {k: v for k, v in shap.items() if k not in ("margins", "points")}
    return {"gain": facts["gain"], "shap": {**shap_meta, "points": points}}


def chart_payload(index, path=None):
    path = path or HERE.parent / "chart_facts.json"
    if index not in (3, 4) or not path.is_file():
        return {}
    return _chart_payload(path, path.stat().st_mtime_ns, index)


def story(d, facts=None, chart_facts=None):
    facts = load_story_facts() if facts is None else facts
    data, label, splits = (facts.get(k, {}) for k in ("data", "label", "comparison"))
    charts = chart_facts or {}
    team = charts.get("team_split", {})
    # modeling_rules §4 as applied in 06#cell=13: each model at its own F1-max threshold; within 0.01 F1, higher recall.
    picked = charts.get("selection", {})
    chosen = next((row for row in picked.get("rows", []) if row["model"] == picked.get("chosen")), {})
    gain_data, shap_data = charts.get("gain", {}), charts.get("shap", {})
    gain_rows = gain_data.get("rows", [])
    gain = gain_rows[0]["gain_percent"] if gain_rows else None
    gain_model, shap_model = gain_data.get("model", "LightGBM"), shap_data.get("model", "LightGBM")
    gain_top = [row["feature"] for row in gain_rows[:2]]
    shap_top = [row["feature"] for row in shap_data.get("means", [])[:2]]
    agree = "상위 2개는 같아요." if gain_top == shap_top else "1위는 같아요." if gain_top[:1] == shap_top[:1] else "순위는 달라요."
    team_label = (f"팀 검증 {team['val_n']:,}명 · 모델별 F1 최대\nF1 0.01 안에서 재현율이 가장 높아요"
                  if chosen and "val_n" in team else "같은 검증 학습자에게서 이탈 F1을 비교했어요.")
    m = d["initial_metrics"]
    t = d["threshold"]
    cut = ui.pct(t).replace(".0%", "%")
    plus = next(w for w in d["example"]["what_if"] if w["id"] == "today_plus_one")
    after, delta = plus["prob"], plus["delta"]
    base = after - delta
    movement = "내려갔어요" if delta < 0 else "올라갔어요" if delta > 0 else "그대로예요"
    after_status = f"기준 {cut} 아래예요"
    if after >= t:
        after_status = ("아직 " if base >= t else "") + f"기준 {cut} 이상이에요"
    return [
        {"id": "title", "nav": NAV[0], "slogan": SLOGAN},
        {"id": "data", "nav": NAV[1], "q": "최근에 연습한 학습자를 골랐어요",
         "hero": fact_text(data.get("cohort")), "tone": "keep", "visual": data,
         "caption": f"기준 시점 직전 {fact_text(data.get('active_window'))} 안에\n단어를 연습한 학습자를 골랐어요."},
        {"id": "label", "nav": NAV[2], "q": "나흘간 연습 기록이 없으면 이탈이에요",
         "hero": fact_text(label.get("churn_share")), "tone": "risk", "visual": label,
         "caption": f"기준 시점 뒤 {fact_text(label.get('window_days'))} 동안\n연습 기록이 없었던 학습자의 비율이에요."},
        {"id": "models", "nav": NAV[3], "q": f"DL·부스팅 파트 대표는 {chosen['model']}예요" if chosen else "검증 F1로 모델을 비교했어요",
         "hero": f"{chosen['val_f1']:.4f}" if chosen else "",
         "tone": "keep", "caption": team_label,
         "policy": "ML 파트 대표와 비교해 최종 확정 · 테스트는 그 뒤 1회 평가"},
        {"id": "features", "nav": NAV[4], "q": "연습한 날 수가 예측에 가장 많이 쓰였어요",
         "hero": f"{gain:.1f}%" if isinstance(gain, (int, float)) else "", "tone": "keep",
         "caption": "분할로 줄인 손실 중 이 변수가 차지한 비율이에요.",
         "gain_source": f"팀 학습셋 · {gain_model} · 분할 손실 감소량 비율(%) · 앱 재계산",
         "shap_source": f"팀 검증셋 · {shap_model} · SHAP 기여도(로그 오즈) · 앱 재계산",
         "agree": f"{'같은' if gain_model == shap_model else '다른'} 모델 · 다른 방법,\n{agree}"},
        {"id": "threshold", "nav": NAV[5], "q": f"이탈 확률 {cut}부터 경고를 보내요",
         "hero": f"{PRESENTATION_CUT:.0%}", "tone": "flame", "caption": "",
         "split_note": (f"팀 분할 {fact_text(splits.get('team_split'))} · 검증 {m['n']:,}명 · {d['model']} · "
                        f"기준 {t:g} (검증 F1 최대)")},
        {"id": "notify", "nav": NAV[6], "q": "저녁 8시, 이탈 위험 학습자에게 알려요",
         "hero": f"{m['caught']:,}명", "tone": "keep",
         "caption": f"실제 이탈자 중\n{ui.pct(m['recall'])}를 미리 찾아요.",
         "source": f"{d['model']} · 검증 학습자의 예측 확률과 실제 이탈"},
        {"id": "again", "nav": NAV[7], "q": "연습 횟수를 바꾸면 예측도 달라져요",
         "hero": ui.pct(base), "tone": "risk" if base >= t else "keep",
         "caption": "지금 답으로 본 이탈 예측이에요.\n연습 횟수를 바꿔 보세요.",
         "a_after": f"추가 연습을 가정하니 예측이 {movement}.\n{after_status}.",
         "source": f"{d['model']} · 같은 학습자 답의 조건별 예측"},
    ]


def set_scene(i):
    """장면 번호를 0~LAST 로 잘라 state 와 주소(?scene=)에 쓴다. 주소는 다를 때만 쓴다."""
    i = min(max(int(i), 0), LAST)
    st.session_state["scene"] = i
    if st.query_params.get("scene") != str(i):
        st.query_params["scene"] = str(i)
    return i


def init_scene():
    """첫 실행에만: ?scene= 이 정수면 0~LAST 로 자르고, 아니면 0. 잘못된 값은 주소도 고친다. 주소가 없으면 그대로 둔다."""
    if "scene" in st.session_state:
        return
    raw = st.query_params.get("scene")
    if raw is None:
        st.session_state["scene"] = 0
        return
    try:
        i = int(raw)
    except ValueError:
        i = 0
    set_scene(i)

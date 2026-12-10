"""한 장 페이지(views/showcase.py)의 숫자 묶음과 Altair 차트 세 개.

숫자는 assets/showcase/facts.json(reports/scripts/export_showcase_facts.py 가 만듦), chart_facts.json,
models/meta.json, models/val_predictions.csv(core.metrics_at), ui.inference_cases() 에서만 가져와요.
"""
import json
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import core
import ui
from components.reminder import push_reminder

ROOT = Path(__file__).resolve().parent.parent
FACTS = ROOT / "assets" / "showcase" / "facts.json"
# 밝은 테마 색 (reports/scripts/contrast_tokens.py 로 대비 확인)
INK, MUTED, REF, MINT = "#1B2B1F", "#5B6B5F", "#6B7A72", "#EEF7E8"
BRAND_MARK, KEEP_MARK, ORANGE, RISK_MARK = "#1E9E48", "#1F7FD6", "#D2660C", "#C8303F"
METRICS = {"F1": BRAND_MARK, "재현율": KEEP_MARK, "정밀도": ORANGE}
# 글자는 선 색보다 진한 글자용 색 (흰 바탕 4.5:1 이상). 선은 METRICS 색 그대로
METRIC_TEXT = {"F1": "#0B6A2C", "재현율": "#1B6FBD", "정밀도": "#A84F06"}
LABEL = 14  # 그래프 안 글자 크기(px). 발표 화면에서도 읽히게
GRID = np.round(np.arange(0.05, 0.96, 0.01), 2)  # 06_threshold_selection 과 같은 기준 목록


@st.cache_data
def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def facts():
    return load_json(str(FACTS))


def chart_facts():
    return load_json(str(ROOT / "chart_facts.json"))


@st.cache_data
def threshold_frame():
    """검증셋 확률로 기준마다 F1 · 재현율 · 정밀도 · FN · FP. F1 = 2TP / (2TP + FP + FN)."""
    rows = []
    for t in GRID:
        m = core.metrics_at(float(t))
        tp, fn, fp = m["caught"], m["missed"], m["false_alarm"]
        rows.append({"기준": float(t), "F1": 2 * tp / (2 * tp + fp + fn), "재현율": tp / (tp + fn),
                     "정밀도": tp / (tp + fp) if tp + fp else None, "FN": fn, "FP": fp})
    return pd.DataFrame(rows)


def best_band(df, within=0.005):
    """F1 최대 기준과, F1 이 최대에서 within 안인 기준의 처음과 끝."""
    best = df.loc[df["F1"].idxmax()]
    near = df.loc[df["F1"] >= best["F1"] - within, "기준"]
    return float(best["기준"]), round(float(near.min()), 2), round(float(near.max()), 2)


@st.cache_data
def inference_frame():
    """앱 추론 테스트(ui.inference_cases)를 지금 모델로 다시 실행해요."""
    cases = pd.DataFrame(ui.inference_cases())
    kind = np.where(cases["결과"].str.startswith(("이탈 위험", "유지 예상")), "예측",
                    np.where(cases["결과"].str.startswith("보류"), "보류", "입력 오류"))
    return cases.assign(종류=kind)


@st.cache_data
def alert_levels(threshold):
    """검증셋 학습자마다 components/reminder.py 의 push_reminder 로 매긴 알림 단계별 인원."""
    val = core.load_val()[["user_id", "prob"]].merge(core.load_table(), on="user_id", validate="1:1")
    return pd.Series([push_reminder(r, r["prob"], threshold)[1] for r in val.to_dict("records")]).value_counts().to_dict()


def gain_frame(top=8):
    return pd.DataFrame([(r["label"], r["gain_percent"], r["display_percent"]) for r in chart_facts()["gain"]["rows"][:top]],
                        columns=["변수", "비율", "표시"])


def sized(chart, height):
    """height = 그림 영역 높이. 폭만 칸에 맞춰요(fit-x). fit 은 축 · 글자까지 높이 안에 넣느라 그림을 줄여요.
    축 글자는 테마 기본 회색(흰 바탕 3.7:1)이 아니라 MUTED(5.7:1)로 칠해요."""
    return chart.properties(height=height, autosize=alt.AutoSizeParams(type="fit-x", contains="padding")).configure_axis(
        labelColor=MUTED, titleColor=MUTED)


def active_days_chart(rows, average):
    df = pd.DataFrame(rows).assign(이탈률=lambda d: d["churn_rate"] * 100)
    df["표시"] = df["이탈률"].map(lambda v: f"{v:.1f}%")
    x = alt.X("n_active_days:O", title=f"연습한 날 수 (예측 시점 전 {len(df)}일 중)", axis=alt.Axis(labelAngle=0))
    bars = alt.Chart(df).mark_bar(color=RISK_MARK, cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=x, y=alt.Y("이탈률:Q", title="이탈률 (%)", scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip("n_active_days:O", title="연습한 날 수"), alt.Tooltip("learners:Q", title="학습자 수", format=","),
                 alt.Tooltip("이탈률:Q", title="이탈률 (%)", format=".2f")])
    labels = bars.mark_text(dy=-10, color=INK, fontWeight=700, fontSize=LABEL).encode(text="표시:N")
    avg = alt.Chart(pd.DataFrame({"y": [average * 100], "t": [f"학습셋 평균 {average * 100:.2f}%"], "x": [7]}))
    rule = avg.mark_rule(color=REF, strokeDash=[6, 4], strokeWidth=1.5).encode(y="y:Q")
    note = avg.mark_text(dy=-10, color=MUTED, fontWeight=700, fontSize=LABEL).encode(x=alt.X("x:O"), y="y:Q", text="t:N")
    return sized(bars + labels + rule + note, 220)


def gain_chart(df):
    base = alt.Chart(df).encode(y=alt.Y("변수:N", sort=None, title=None, axis=alt.Axis(labelLimit=400)),  # 이름이 잘리지 않게
                            x=alt.X("비율:Q", title="gain 비율 (%)"))
    bars = base.mark_bar(color=BRAND_MARK, size=20, cornerRadiusEnd=4).encode(
        tooltip=[alt.Tooltip("변수:N"), alt.Tooltip("표시:N", title="gain 비율 (%)")])
    labels = base.mark_text(align="left", dx=4, color=INK, fontWeight=700, fontSize=LABEL).encode(text=alt.Text("표시:N"))
    return sized(bars + labels, 30 * len(df))


def threshold_chart(df, chosen, band):
    long = df.melt(id_vars=["기준", "FN", "FP"], value_vars=list(METRICS), var_name="지표", value_name="값")
    xs, ys = alt.Scale(domain=[0.05, 0.95], nice=False, zero=False), alt.Scale(domain=[0, 1])
    x = alt.X("기준:Q", title="경고 기준 (이탈 확률)", scale=xs)
    y = alt.Y("값:Q", title=None, scale=ys)
    color = alt.Color("지표:N", scale=alt.Scale(domain=list(METRICS), range=list(METRICS.values())), legend=None)
    zone = alt.Chart(pd.DataFrame({"a": [band[0]], "b": [band[1]], "t": ["F1 최대와 0.005 안"]}))
    shade = zone.mark_rect(color=MINT).encode(x=alt.X("a:Q", scale=xs), x2="b:Q")
    shade_note = zone.mark_text(align="center", baseline="bottom", color=MUTED, fontWeight=700, fontSize=LABEL).encode(
        x=alt.X("mid:Q", scale=xs), y=alt.value(252), text="t:N").transform_calculate(mid="(datum.a + datum.b) / 2")
    pick = alt.Chart(pd.DataFrame({"x": [chosen], "t": [f"기준 {chosen:g}"]}))
    pick_rule = pick.mark_rule(color=REF, strokeDash=[6, 4], strokeWidth=1.5).encode(x=alt.X("x:Q", scale=xs))
    pick_note = pick.mark_text(align="left", baseline="top", dx=4, color=INK, fontWeight=700, fontSize=LABEL).encode(
        x=alt.X("x:Q", scale=xs), y=alt.value(4), text="t:N")
    lines = alt.Chart(long).mark_line(strokeWidth=2.5).encode(x=x, y=y, color=color)
    ends = alt.Chart(long[long["기준"] == 0.2].assign(글자색=lambda d: d["지표"].map(METRIC_TEXT))).mark_text(
        align="left", dx=6, dy=-10, fontWeight=800, fontSize=LABEL).encode(x=x, y=y, text="지표:N", color=alt.Color("글자색:N", scale=None))
    hover = alt.selection_point(fields=["기준"], nearest=True, on="pointerover", empty=False)
    tips = [alt.Tooltip("기준:Q", format=".2f"), alt.Tooltip("F1:Q", format=".4f"), alt.Tooltip("재현율:Q", format=".4f"),
            alt.Tooltip("정밀도:Q", format=".4f"), alt.Tooltip("FN:Q", title="놓친 이탈 FN", format=","),
            alt.Tooltip("FP:Q", title="잘못 잡은 유지 FP", format=",")]
    catcher = alt.Chart(df).mark_point(size=40, opacity=0).encode(x=x, y=alt.Y("F1:Q", scale=ys), tooltip=tips).add_params(hover)
    hover_rule = alt.Chart(df).mark_rule(color=REF, strokeWidth=1).encode(x=x).transform_filter(hover)
    dots = alt.Chart(long).mark_point(filled=True, size=60, opacity=1).encode(x=x, y=y, color=color).transform_filter(hover)
    return sized(shade + shade_note + pick_rule + pick_note + lines + ends + hover_rule + dots + catcher, 260)

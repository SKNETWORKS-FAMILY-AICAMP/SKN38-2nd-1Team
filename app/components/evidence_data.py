"""학습자 표와 전처리 집계를 데이터 페이지의 그림으로 옮겨요."""
from datetime import datetime
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import streamlit as st

import config
import core
from components import showcase_charts
from components.site import pct


PROJECT = "https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN38-2nd-1Team/blob/main"
PREPROCESSING = f"{PROJECT}/notebooks/modeling_a/01_data_preprocessing.ipynb"
FINAL_NOTEBOOK = f"{PROJECT}/notebooks/final/01_final_model_selection.ipynb"
FEATURE_GROUPS = {
    "활동량": ("n_sessions", "n_rows", "n_attempts", "n_active_days", "sessions_per_active_day"),
    "최근성": ("hours_since_last", "obs_days", "span_days", "sessions_last48h", "sessions_prev48h"),
    "간격": ("session_gap_hours", "gap_missing", "delta_median_days"),
    "정답률": ("accuracy", "hist_accuracy"),
    "어휘·언어": ("n_lexemes", "hist_seen_max", "n_languages"),
}
GREEN = "#0A7534"
GRAY = "#5C5C5C"
RISK = "#B42332"


def reading_style():
    st.html(config.BASE / "static" / "model_data.css")


def plot(chart, height, description):
    styled = (chart.properties(height=height)
              .configure_axis(labelFontSize=16, titleFontSize=16, labelColor=GRAY, titleColor=GRAY,
                              gridColor="#E6E6E6", labelPadding=7, titlePadding=12)
              .configure_legend(labelFontSize=16, titleFontSize=16, orient="top", symbolStrokeWidth=3)
              .configure_view(stroke=None))
    st.altair_chart(styled, width="stretch", theme=None, alt=description)


def window():
    period = core.load_meta()["answer_window"]
    stamps = (period["first_record_utc"], period["reference_utc"], showcase_charts.facts()["funnel"]["last_utc"])
    return tuple(datetime.fromisoformat(stamp).astimezone(ZoneInfo("Asia/Seoul")) for stamp in stamps)


@st.cache_data
def cohort_summary():
    table = core.load_table()
    train, val, test = core.team_split(table)
    days = (train.groupby("n_active_days")["churn"].agg(["size", "sum"])
            .rename_axis("연습한 날").rename(columns={"size": "학습자", "sum": "이탈자"}).reset_index())
    days["이탈률"] = days["이탈자"] / days["학습자"]
    split = [
        {"구분": name, "학습자": len(frame), "이탈자": int(frame.churn.sum())}
        for name, frame in (("학습", train), ("검증", val), ("시험", test))
    ]
    return {
        "size": len(table), "churn": int(table.churn.sum()), "days": days, "split": split,
        "missing": int(table.session_gap_hours.isna().sum()), "gap_median": train.session_gap_hours.median(),
    }


def funnel(facts, cohort):
    n, churn = cohort["size"], cohort["churn"]
    raw_rows, raw_learners = facts["raw_rows"], facts["raw_learners"]
    st.html(f"""
        <ol class="ev-funnel" aria-label="원시 학습 로그에서 예측 대상까지">
        <li><span>원시 학습 로그</span><b>약 {raw_rows / 10000:,.0f}만 행</b>
            <small>{raw_rows:,}행 중 중복 {facts['duplicate_rows_removed']:,}행을 제거했어요.</small></li>
        <li><span>전체 학습자</span><b>약 {raw_learners / 10000:.1f}만 명</b>
            <small>{raw_learners:,}명 중 조건 밖의 {raw_learners - n:,}명을 제외했어요.</small></li>
        <li><span>예측 대상</span><b>{n:,}명</b>
            <small>이탈 {churn:,}명 · 유지 {n - churn:,}명 · 이탈률 {pct(churn / n)}</small></li>
        </ol>""")


def timeline(start, reference, end):
    hours = round((end - reference).total_seconds() / 3600)
    share = (reference - start) / (end - start) * 100
    st.html(f"""
        <div class="ev-timeline" style="--observed:{share:.4f}%">
        <div><strong>모델 입력</strong><span>첫 기록부터 예측 시점 직전까지</span>
        <b>{start:%Y-%m-%d %H:%M}부터</b></div>
        <div><strong>이탈 여부 확인</strong><span>예측 시점부터 {hours}시간</span>
        <b>{end:%Y-%m-%d %H:%M}까지</b></div>
        </div><p class="ev-callout">예측 시점 {reference:%Y-%m-%d %H:%M} KST</p>""")


def active_chart(days, average):
    frame = days.assign(표시=days["이탈률"].map(pct))
    base = alt.Chart(frame).encode(
        x=alt.X("연습한 날:O", title="예측 시점 전 연습한 날 수 (일)", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("이탈률:Q", title="학습셋 이탈률", scale=alt.Scale(domain=[0, 1]),
                axis=alt.Axis(format=".0%", values=[0, .25, .5, .75, 1])),
    )
    bars = base.mark_bar(size=42).encode(
        color=alt.condition(alt.datum["이탈률"] > average, alt.value(RISK), alt.value(GREEN)),
        tooltip=["연습한 날:O", alt.Tooltip("학습자:Q", format=","), alt.Tooltip("이탈자:Q", format=","),
                 alt.Tooltip("표시:N", title="이탈률")],
    )
    values = base.mark_text(dy=-12, fontSize=17, fontWeight="bold").encode(text="표시:N")
    ref = alt.Chart(pd.DataFrame({"평균": [average]})).mark_rule(
        color=GRAY, strokeDash=[6, 4], strokeWidth=2).encode(y="평균:Q")
    return bars + ref + values


def feature_grid():
    groups = []
    for group, features in FEATURE_GROUPS.items():
        labels = [core.FEATURE_LABELS[key] if key != "gap_missing" else "연습 간격 빈 값 표시" for key in features]
        items = "".join(f"<li>{label}</li>" for label in labels)
        groups.append(f"<div><h3>{group} <small>{len(labels)}개</small></h3><ul>{items}</ul></div>")
    st.html('<div class="ev-features">' + "".join(groups) + "</div>")


def split_chart(splits):
    total = sum(row["학습자"] for row in splits)
    bars, labels = [], []
    for row in splits:
        name, n = row["구분"], row["학습자"]
        share = n / total
        bars.append(f'<span style="flex:{n}">{name} {share:.0%}</span>')
        labels.append(f'<div><b>{name} {n:,}명</b><span>이탈률 {pct(row["이탈자"] / n)}</span></div>')
    st.html('<div class="ev-split" aria-label="학습자 분할 비율">' + "".join(bars) + '</div>'
            '<div class="ev-split-labels">' + "".join(labels) + "</div>")

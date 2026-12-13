from math import ceil

import streamlit as st

import core
from components import evidence_outcomes as evidence
from components import reminder
from components.site import page_heading, pct, section


meta = core.load_meta()
threshold = meta["threshold"]
shap = meta["shap"]
evidence.load_style()
page_heading("판단 근거", "이탈 위험의 판단 근거",
             f"피처 {len(shap['mean_abs'])}개로 이탈 위험 예측")

section("SHAP 기반 피처 중요도", "평균 절대 SHAP 값 상위 피처 · 연습한 날 수, 마지막 연습 후 시간")
evidence.importance_chart(shap)
st.caption(f"검증 세트 {shap['n']:,}명 · 전체 피처의 평균 절대 SHAP 값 합계에서 각 피처가 차지하는 비중. 방향은 피처값과 SHAP 값의 상관관계 기준")

days, gap = reminder.PREVENT_MIN_DAYS, reminder.PREVENT_MIN_HOURS
long_gap, short_gap = evidence.preventive_groups(threshold)
long_rate = long_gap[1] / long_gap[0]
short_rate = short_gap[1] / short_gap[0]
rate_ticks = max(1, ceil(max(long_rate, short_rate) * 10))
section("저위험 학습자의 연습 공백과 이탈률",
        f"꾸준히 학습한 집단에서 마지막 연습 후 {gap}시간 이상 경과 시 이탈률 {pct(long_rate)}")
evidence.share_chart([
    (f"마지막 연습 후 {gap}시간 이상", long_rate, "warn", f"{long_gap[0]:,}명 중 {long_gap[1]:,}명 이탈"),
    (f"마지막 연습 후 {gap}시간 미만", short_rate, "neutral", f"{short_gap[0]:,}명 중 {short_gap[1]:,}명 이탈"),
], rate_ticks / 10, "마지막 연습 후 경과 시간별 이탈률", steps=rate_ticks)
st.caption(f"이탈 위험이 낮고 {days}일 이상 연습한 검증 세트 학습자 {long_gap[0] + short_gap[0]:,}명")

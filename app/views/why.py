from math import ceil

import streamlit as st

import core
from components import evidence_outcomes as evidence
from components import reminder
from components.home import REMINDER_TIME, _sample_phones
from components.showcase_charts import alert_levels
from components.site import page_heading, pct, section


meta = core.load_meta()
threshold = meta["threshold"]
shap = meta["shap"]
evidence.load_style()
page_heading("판단 근거", "모델은 이렇게 판단해요",
             f"학습 기록 {len(shap['mean_abs'])}가지로 이탈 위험을 살펴보고 저녁 알림 방식을 정해요.")

section("모델이 가장 크게 보는 기록", "연습한 날 수와 마지막 연습 후 시간이 예측에 가장 크게 기여해요.")
evidence.importance_chart(shap)
st.caption(f"검증 학습자 {shap['n']:,}명 · 전체 입력의 평균 절대 기여도 중 비중이에요.")

section("저녁 알림은 네 단계로 달라요", "이탈 확률에 학습일과 마지막 연습 후 경과 시간을 함께 봐요.")
counts = alert_levels(threshold)
total = sum(counts.values())
_, profiles = _sample_phones()
by_tier = {p["level"]: p for p in profiles}
days, gap = reminder.PREVENT_MIN_DAYS, reminder.PREVENT_MIN_HOURS
light_days = reminder.LIGHT_MAX_DAYS
rules = [
    ("light", "짧은 복습 추천", f"이탈 위험 · 학습 1~{light_days}일"),
    ("coach", "맞춤 코칭", f"이탈 위험 · 학습 {light_days + 1}일 이상"),
    ("prevent", "학습 패턴 변화 안내", f"위험 낮음 · 학습 {days}일 이상 · 마지막 연습 후 {gap}시간 이상"),
    ("none", "알림 없이 앱에서 응원", f"위험 낮음 · 학습 {days - 1}일 이하 또는 마지막 연습 후 {gap}시간 미만"),
]
group_rows = []
for tier, action, rule in rules:
    profile = by_tier[tier]
    n = counts.get(tier, 0)
    group_rows.append({
        "알림 단계": action,
        "조건": rule,
        "검증 인원": f"{n:,}명 ({pct(n / total)})",
        "예시 메시지": f'{profile["name"]} · {profile["record"]["push"]["message"]}',
    })
st.table(group_rows, hide_index=True, alt="위험도와 학습 습관에 따른 저녁 알림 네 단계")

long_gap, short_gap = evidence.preventive_groups(threshold)
long_rate = long_gap[1] / long_gap[0]
short_rate = short_gap[1] / short_gap[0]
rate_ticks = max(1, ceil(max(long_rate, short_rate) * 10))
section("위험이 낮아도 먼저 물어요",
        f"꾸준히 학습한 사람 중 마지막 연습 후 {gap}시간 이상 지난 집단의 이탈률은 {pct(long_rate)}예요.")
evidence.share_chart([
    (f"마지막 연습 후 {gap}시간 이상", long_rate, "warn", f"{long_gap[0]:,}명 중 {long_gap[1]:,}명 이탈"),
    (f"마지막 연습 후 {gap}시간 미만", short_rate, "neutral", f"{short_gap[0]:,}명 중 {short_gap[1]:,}명 이탈"),
], rate_ticks / 10, "마지막 연습 후 경과 시간별 이탈률", steps=rate_ticks)
st.caption(f"검증 학습자 중 위험이 낮고 {days}일 이상 연습한 {long_gap[0] + short_gap[0]:,}명을 비교했어요.")

section("하루가 끝나기 전에 말을 걸어요", "저녁 알림이 복귀를 늘리는지는 실제 알림 실험으로 확인할 거예요.")
st.html(f'<div class="out-clock"><strong>{REMINDER_TIME}</strong><span>서비스에서 정한 저녁 알림 시각</span></div>')

bori = by_tier["light"]
record = bori["record"]
name = bori["name"]
section(f"{name}의 이유 읽는 법",
        f"{name}의 이탈 확률은 {pct(record['trace']['prob'])}예요. 근거마다 실제 기록과 예측이 움직인 방향을 함께 봐요.")
evidence.share_chart([
    (f'{r["label"]} · {r["value"]}', r["strength"],
     "risk" if r["direction"] == "이탈 쪽" else "keep", r["direction"])
    for r in record["reasons"]
], 1, f"{name}의 세 가지 예측 근거")
st.caption("가장 큰 근거의 막대를 100%로 놓고 나머지 근거의 크기를 비교해요.")

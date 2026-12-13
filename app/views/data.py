import streamlit as st

import core
from components import evidence_data as evidence
from components import showcase_charts
from components.site import page_heading, pct, section


facts = showcase_charts.facts()
funnel = facts["funnel"]
cohort = evidence.cohort_summary()
first, reference, end = evidence.window()
hours = round((end - reference).total_seconds() / 3600)
evidence.reading_style()
page_heading("데이터", "실제 학습 기록에서 왔어요",
             f"Duolingo Spaced Repetition Data에서 학습자 {cohort['size']:,}명을 골랐어요.")

section("학습 기록에서 예측 대상을 골랐어요", f"예측 시점 직전 {hours}시간 안에 연습한 학습자만 남겼어요.")
evidence.funnel(funnel, cohort)
st.caption(f"예측 시점 이후에만 기록이 있는 {funnel['post_only_learners']:,}명과 "
           f"직전 {hours}시간 동안 기록이 없는 {funnel['excluded_inactive_96h']:,}명을 제외했어요. "
           "원시 행과 학습자 수는 원본 전처리 집계에서 가져왔어요. "
           "[Duolingo Spaced Repetition Data · Settles & Meeder, 2016](https://github.com/duolingo/halflife-regression)")

section("이탈은 이렇게 정했어요", f"예측 시점 이후 {hours}시간 동안 연습 기록이 없으면 이탈이에요.")
evidence.timeline(first, reference, end)
st.caption("시각은 UTC 기준이에요. 예측 시점 전에 남긴 기록으로 입력을 만들고, 이후 기록은 이탈 여부를 확인할 때만 썼어요. "
           f"[데이터 전처리 노트북]({evidence.PREPROCESSING})")

days = cohort["days"]
train = cohort["split"][0]
average = train["이탈자"] / train["학습자"]
few, many = days.iloc[0], days.iloc[-1]
section("연습한 날이 많을수록 이탈률이 낮았어요",
        f"{few['연습한 날']:.0f}일만 연습한 사람의 이탈률은 {pct(few['이탈률'])}, "
        f"{many['연습한 날']:.0f}일 연습한 사람은 {pct(many['이탈률'])}였어요.")
evidence.plot(evidence.active_chart(days, average), 255, "학습셋의 연습한 날 수별 이탈률, 1일부터 8일까지")
st.caption(f"학습셋 {train['학습자']:,}명 기준이에요. 점선은 학습셋 평균 이탈률 {pct(average)}예요. "
           "연습한 날은 예측 시점에서 거꾸로 나눈 24시간 구간으로 셌어요.")

raw_inputs = len(core.features())
section(f"입력 {raw_inputs + 1}가지로 정리했어요",
        f"한 번만 연습해 간격이 빈 {cohort['missing']:,}명은 학습셋 중앙값인 약 {cohort['gap_median']:.1f}시간으로 채웠어요.")
evidence.feature_grid()
st.caption(f"기록에서 구한 {raw_inputs}가지에 연습 간격이 비었는지 표시하는 입력을 하나 더했어요. "
           f"로지스틱 회귀와 MLP 실험에서는 큰 값에 치우친 {facts['notebook']['log1p_columns']['value']}개 입력에 "
           f"로그 변환을 적용했어요. [전처리 과정과 입력 분포]({evidence.PREPROCESSING})",
           help=f"전처리에 사용한 연습 간격의 중앙값은 약 {cohort['gap_median'] * 3600:.0f}초예요.")

section("먼저 나누고 나서 배웠어요", "빈 값을 채우는 수치와 변환에 쓰는 통계는 학습셋에서만 구했어요.")
evidence.split_chart(cohort["split"])
st.caption("학습자를 정렬한 뒤 이탈 여부로 층화해서 시드 42로 나눴어요. 검증셋으로 모델과 이탈 위험 판정 기준을 골랐고, "
           f"시험셋은 모델을 확정한 뒤 한 번 평가했어요. [팀의 공통 분할 규칙]({evidence.PROJECT}/docs/modeling_rules.md)")
st.page_link("views/results.py", label="검증 결과 보기 →")

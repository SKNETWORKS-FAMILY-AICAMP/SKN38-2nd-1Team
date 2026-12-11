"""학습자 휴대폰과 같은 예측으로 설명하는 서비스 체험 화면이에요."""
from pathlib import Path

import streamlit as st

from components.home import render_phone


DEMO_CSS = Path(__file__).resolve().parents[1] / "static" / "learner_demo.css"
REASON_LABELS = {
    "span_days": "처음부터 마지막 연습까지", "delta_median_days": "단어를 다시 본 간격",
    "hist_seen_max": "한 단어를 가장 많이 본 횟수", "obs_days": "처음 연습한 뒤 지난 날",
    "session_gap_hours": "연습 사이 간격", "sessions_per_active_day": "연습한 날 하루 평균 횟수",
    "n_rows": "학습 기록 수", "n_lexemes": "연습한 단어 수", "hist_accuracy": "지금까지 정답률",
    "gap_missing": "연습 간격 기록 없음",
}


@st.fragment
def render_demo():
    """원본 기록과 직접 입력을 같은 휴대폰과 판단 패널에서 확인해요."""
    st.html(DEMO_CSS)
    with st.container(key="kg-learner-demo"):
        st.html('<header class="kg-demo-heading"><div><p>라이브 데모</p><h2>왜 이렇게 판단했을까요?</h2></div>'
                '<span>휴대폰에서 학습자를 바꿔 보세요.</span></header>')
        data = render_phone(panel_labels=REASON_LABELS)
        threshold = data["trace"]["threshold"]
        with st.container(key="kg-demo-model-link", horizontal=True, horizontal_alignment="right"):
            st.page_link("views/model.py", label=f"{threshold:.0%} 기준을 정한 이유 →")

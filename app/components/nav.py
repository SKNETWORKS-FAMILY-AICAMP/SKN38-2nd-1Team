"""위 띠(진행 점 · 장면 표 n/8 · T) 컴포넌트. trigger go = 목표 장면 번호. 임시 모델 칩은 운영 화면에서만."""
from pathlib import Path

import streamlit as st

import ui
from components.stage import NAV

HERE = Path(__file__).parent
nav_bar = st.components.v2.component(
    "keepgo_nav",
    html='<div class="kg-nav"></div>',
    css=(HERE / "nav.css").read_text(encoding="utf-8"),
    js=(HERE / "nav.js").read_text(encoding="utf-8"),
)


def top_nav(current, temporary, on_go):
    """current = 지금 장면(무대가 아니면 None). on_go 는 인자 없는 콜백, 값은 st.session_state["_nav"] 에서 읽는다."""
    nav_bar(key="_nav", data={"labels": list(NAV), "current": current, "temporary": bool(temporary),
                              "logo": ui.mascot_url("basic")}, on_go_change=on_go)

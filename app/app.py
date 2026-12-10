import streamlit as st

import core
import ui

st.set_page_config(page_title="킵고 Keep GO", page_icon="static/img/mascot/favicon-64.png", layout="wide")
ui.load_css()

missing = core.missing_files()
if missing:
    st.error("이 파일이 없어요: " + ", ".join(str(p) for p in missing) + ". "
             "데이터는 config.py 의 DATA_CSV 자리에 두고, 모델이 아직 없으면 "
             "python team_model.py 로 팀 대표 모델 파일을 만들 수 있어요.",
             title="필요한 파일이 없어요")
    st.stop()

core.init_state()

# 기본 쪽은 한 장 페이지. 옛 발표 무대는 파일만 남기고 메뉴에서 뺐다
showcase = st.Page("views/showcase.py", title="킵고", default=True)
pg = st.navigation([showcase, st.Page("views/diagnose.py", title="학습 습관 진단"),
                    st.Page("views/coach.py", title="학습 코칭"),
                    st.Page("views/dashboard.py", title="운영자 대시보드")], position="hidden")

# 모든 쪽 위에 얇은 머리줄: 킵고(처음으로) · 다른 화면 링크
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="sc-top"):
    with st.container(key="sc-top-brand", width="content"):
        st.page_link(showcase, label="킵고")
    with st.container(horizontal=True, vertical_alignment="center", key="sc-top-links", width="content"):
        if core.load_meta().get("temporary"):
            st.caption("임시 모델")
        for path, label in (("diagnose", "학습 습관 진단"), ("coach", "학습 코칭"), ("dashboard", "운영자 대시보드")):
            st.page_link(f"views/{path}.py", label=label)

pg.run()

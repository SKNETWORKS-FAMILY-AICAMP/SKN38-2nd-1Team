from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import streamlit as st


STATIC = Path(__file__).resolve().parents[1] / "static"
REPOSITORY = "https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN38-2nd-1Team"
MEMBERS = ("andrewitsme", "jivvoow", "baegeungyu", "wjdgmdrl1997", "jjygo")
SITE_PAGES = (
    ("서비스", "views/start.py"),
)


def pct(fraction):
    value = (Decimal(str(fraction)) * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{value}%"


def navbar(home):
    with st.container(key="site-navigation", horizontal=True, vertical_alignment="center"):
        with st.container(key="site-brand", width="content"):
            st.page_link(home, label="**킵고** Keep GO")


def footer():
    people = " ".join(
        f'<a href="https://github.com/{name}" target="_blank" rel="noopener noreferrer">@{name}</a>'
        for name in MEMBERS
    )
    links = (
        ("전처리 결과서", "notebooks/modeling_a/01_data_preprocessing.ipynb"),
        ("최종 모델 노트북", "notebooks/final/01_final_model_selection.ipynb"),
        ("모델 파일", "models/churn_model.joblib"),
    )
    documents = " ".join(
        f'<a href="{REPOSITORY}/blob/main/{path}" target="_blank" rel="noopener noreferrer">{label}</a>'
        for label, path in links
    )
    st.html(f'<footer class="site-footer"><div class="site-wrap">'
            f'<div class="foot-row"><strong>킵고 <small>Keep GO</small></strong>'
            f'<span>SKN38 2차 프로젝트 · 1팀</span></div>'
            f'<div class="foot-row"><div class="foot-links">{people}</div>'
            f'<a href="{REPOSITORY}" target="_blank" rel="noopener noreferrer">팀 저장소</a></div>'
            f'<div class="foot-links foot-docs">{documents}</div>'
            f'<p>데이터 · Duolingo Spaced Repetition Data, Settles &amp; Meeder (2016), CC BY-NC 4.0</p>'
            f'<p>글꼴 · SUIT, 학교안심 둥근미소, Gmarket Sans, SIL Open Font License 1.1</p></div></footer>')

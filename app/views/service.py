import streamlit as st

import core
from components import site
from components.learner_demo import render_demo
from components.showcase_charts import facts


with st.container(key="site-hero"):
    with st.container(key="hero-grid", horizontal=True, vertical_alignment="center"):
        with st.container(key="hero-copy"):
            st.html('<p class="site-eyebrow">Keep GO · 학습 이탈 예측</p>'
                    '<h1 class="hero-title">포기하기 전에,<br><span>킵고가 한 번 더</span></h1>'
                    '<p class="hero-summary">이탈 예측 모델이 위험한 날을 찾고, 킵고가 그날 저녁 먼저 말을 걸어요.</p>')
            with st.container(key="hero-actions", horizontal=True, vertical_alignment="center"):
                st.html('<a class="hero-button" href="#demo" target="_self">직접 체험해 보기 <span aria-hidden="true">→</span></a>',
                        width="content")
                st.page_link("views/why.py", label="판단 근거 보기 →")
        with st.container(key="hero-art"):
            st.html('<figure class="flame-specimen" aria-hidden="true">'
                    '<video muted autoplay loop playsinline preload="metadata" poster="app/static/img/mascot/hero-flame-poster.png">'
                    '<source src="app/static/img/mascot/hero-flame-480.webm" type="video/webm" media="(prefers-reduced-motion: no-preference)">'
                    '</video><img src="app/static/img/mascot/hero-flame-poster.png" alt=""></figure>')

with st.container(key="site-demo-stage"):
    st.html('<div id="demo" tabindex="-1"></div>')
    render_demo()

meta = core.load_meta()
confusion = meta["confusion"]["test"]
caught = confusion["tp"]
positive = caught + confusion["fn"]
threshold = meta["threshold"]
chosen, standard = core.metrics_at(threshold), core.metrics_at(0.5)
funnel = facts()["funnel"]
with st.container(key="site-proof"):
    st.html('<h2>숫자로 확인해요</h2>')
    cards = (
        ("recall", site.pct(caught / positive), "이탈자 10명 중 9명을 미리 찾아요",
         f"시험 데이터 {positive:,}명 중 {caught:,}명을 찾았어요.", None),
        ("model", f"{threshold:.2f}", "놓치는 이탈자를 줄이는 기준값",
         f"0.50보다 놓친 이탈자가 {standard['missed'] - chosen['missed']:,}명 줄고, "
         f"헛경보는 {chosen['false_alarm'] - standard['false_alarm']:,}건 늘어요.", "모델 자세히 보기"),
        ("learners", f"{funnel['cohort_learners']:,}명", "실제 학습 기록으로 배웠어요",
         f"학습 기록 약 {funnel['raw_rows'] / 10000:,.0f}만 행에서 골랐어요.", None),
    )
    with st.container(key="proof-grid", horizontal=True):
        for slug, value, title, note, label in cards:
            with st.container(key=f"proof-{slug}"):
                st.html(f'<p class="proof-number">{value}</p><h3>{title}</h3><p>{note}</p>')
                if label:
                    st.page_link("views/model.py", label=label + " →")

if st.query_params.get("view") == "demo":
    st.html("""<script>requestAnimationFrame(() => {
        const demo = document.getElementById("demo");
        if (demo) {
            const url = new URL(location.href);
            url.hash = "demo";
            history.replaceState(history.state, "", url);
            demo.scrollIntoView({block: "start"});
        }
    });</script>""", unsafe_allow_javascript=True)

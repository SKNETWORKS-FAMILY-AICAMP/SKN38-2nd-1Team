import streamlit as st

import config
import core
import ui
from components import site

st.set_page_config(page_title="킵고 Keep GO", page_icon=str(site.STATIC / "img/start/app-keepgo.webp"), layout="wide")
ui.load_css()
st.html(site.STATIC / "site.css")

pages = [st.Page(path, title=title, default=index == 0) for index, (title, path) in enumerate(site.SITE_PAGES)]
# 기존 진단·코칭·운영 화면으로 연결되는 주소도 계속 쓸 수 있어요.
other_pages = [st.Page(f"views/{name}.py", title=title, visibility="hidden")
               for name, title in (("service", "이전 서비스 홈"), ("diagnose", "학습 습관 진단"),
                                   ("coach", "학습 코칭"), ("dashboard", "운영자 대시보드"))]
current = st.navigation([*pages, *other_pages], position="hidden")
site.navbar(pages, current)

missing = core.missing_files()
if current.url_path == "":
    missing = [path for path in missing if path in (config.MODEL_FILE, config.META_FILE)]
if missing:
    st.error("이 파일이 없어요: " + ", ".join(str(p) for p in missing) + ". "
             "데이터는 config.py 의 DATA_CSV 자리에 두고, 모델이 아직 없으면 "
             "python team_model.py 로 팀 대표 모델 파일을 만들 수 있어요.",
             title="필요한 파일이 없어요")
    st.stop()

core.init_state()
with st.container(key="site-home" if current.url_path in ("", "service") else "site-content"):
    current.run()
site.footer()

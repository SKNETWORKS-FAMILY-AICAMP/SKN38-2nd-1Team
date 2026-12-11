import sys
from pathlib import Path

import streamlit as st


@st.cache_resource(show_spinner=False)
def _loaded():
    return {}


def _reload_changed():
    """파일이 바뀌었으면 우리 모듈을 모두 새로 불러와요.

    배포 서버는 보는 사람이 없을 때 바뀐 모듈을 다시 읽지 않아서, 새 app.py 와 옛 모듈이 섞일 수 있어요.
    """
    app = Path(__file__).parent
    newest = max(path.stat().st_mtime_ns for folder in (app, app / "components", app / "views")
                 for path in folder.iterdir() if path.suffix in {".py", ".js", ".css", ".html", ".json"})
    if _loaded().setdefault("newest", newest) != newest:
        _loaded()["newest"] = newest
        ours = {path.stem for path in app.iterdir() if path.suffix in {"", ".py"}}
        for name in [name for name in sys.modules if name.partition(".")[0] in ours]:
            del sys.modules[name]


_reload_changed()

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

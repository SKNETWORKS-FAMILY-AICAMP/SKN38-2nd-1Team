"""한 장 페이지: 기본 쪽, 12 섹션, 오른쪽 휴대폰, 밝은 테마, 숫자 출처, 문구 규칙."""
import json
import re
from pathlib import Path

import pytest
from streamlit.components.v2.bidi_component.main import _make_trigger_id
from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest

import core
from components.stage import stage_data, story_uid

ROOT = Path(__file__).resolve().parent.parent
TITLES = ["비즈니스 문제와 CRISP-DM", "데이터 이해", "EDA", "결측치·이상치 처리", "피처 엔지니어링", "누수 없는 분할",
          "평가 지표 선정", "하이퍼파라미터 튜닝", "최종 모델 선정", "비즈니스 활용", "모델 추론 테스트", "결과 정리와 개선 방향"]
FIGURE_TYPES = ("image", "vega_lite_chart", "dataframe")
FILL_LATER = "팀 노트북 결과로 채울 예정이에요"


@pytest.fixture
def app():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not at.exception
    return at


def section(at, n):
    return at.get_by_key(f"sc-sec-{n}")


def texts(at, n):
    return " ".join(el.proto.body for el in section(at, n).children.values() if el.type == "html")


def phone(at):
    return json.loads(at.get_by_key("_showcase_phone").proto.json)


def submit(at, event):
    state = WidgetStates()
    state.widgets.add(id=_make_trigger_id(at.get_by_key("_showcase_phone").proto.id, "events"),
                      json_trigger_value=json.dumps([{"event": "diagnosis", "value": event}]))
    at._run(widget_state=state)
    assert not at.exception
    return phone(at)["diagnosis"]


def test_showcase_is_default_page_and_stage_is_not_in_navigation():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'st.Page("views/showcase.py", title="킵고", default=True)' in source
    assert "views/stage.py" not in source and (ROOT / "views" / "stage.py").is_file()  # 파일은 남김


def test_all_twelve_sections_render_in_order(app):
    assert [h.value for h in app.header] == [f"{n}. {t}" for n, t in enumerate(TITLES, 1)]
    assert [bool(section(app, n)) for n in range(1, 13)] == [True] * 12


def test_each_section_is_lean(app):
    for n in range(1, 13):
        kids = list(section(app, n).children.values())
        assert sum(k.type in FIGURE_TYPES for k in kids) <= 1, n
        for html in (k.proto.body for k in kids if k.type == "html"):
            if 'class="sc-facts"' in html:
                assert html.count("<li>") <= 3, n


def test_figures_are_copied_team_notebook_pngs_with_caption(app):
    images = app.get("image")
    assert len(images) == 4
    for image in images:
        caption = image.proto.imgs[0].caption
        assert re.search(r"팀 노트북 \d\d_\w+ 셀 \d+$", caption)
    names = {p.name for p in (ROOT / "assets" / "showcase").glob("*.png")}
    used = set(re.findall(r'_nb\("([\w.]+\.png)"', (ROOT / "views" / "showcase.py").read_text(encoding="utf-8")))
    assert names == used and len(used) == 4
    assert "03_mlp_regularization__c8__1.png" in used  # 튜닝 섹션의 EarlyStopping 곡선
    assert "EarlyStopping 동작 (64-32)" in " ".join(i.proto.imgs[0].caption for i in images)


def test_numbers_come_from_the_source_files(app):
    meta, charts = core.load_meta(), json.loads((ROOT / "chart_facts.json").read_text(encoding="utf-8"))
    story = json.loads((ROOT / "story_facts.json").read_text(encoding="utf-8"))
    m = core.metrics_at(0.42)
    assert (m["caught"], m["missed"], m["false_alarm"]) == (4640, 524, 2105)
    assert m["n"] - m["n_churn"] - m["false_alarm"] == 1700
    assert "TP 4,640 · FN 524 · FP 2,105 · TN 1,700" in texts(app, 10)
    split = charts["team_split"]
    assert (split["train_n"], split["val_n"], split["test_n"], split["seed"]) == (41854, 8969, 8969, 42)
    assert split["train_n"] + split["val_n"] + split["test_n"] == story["data"]["cohort"]["value"]
    assert "41,854명" in texts(app, 6) and "seed 42" in texts(app, 6)
    best = meta["experiments"][0]
    assert (best["model"], best["threshold"], best["f1"], best["recall"], best["precision"], best["roc_auc"]) == \
           ("LightGBM Optuna", 0.42, 0.7792, 0.8985, 0.6879, 0.7633)
    table = app.get_by_key("sc-sec-9").children[2].value
    assert [(r["모델"], r["임계값"], r["검증 F1"]) for r in table.to_dict("records")] == [
        ("MLP 64-32+ES", 0.41, 0.7765), ("LightGBM leaves 7", 0.43, 0.7772), ("LightGBM Optuna", 0.42, 0.7792)]
    assert "F1 0.7792 · 재현율 0.8985 · 정밀도 0.6879 · AUC 0.7633" in texts(app, 9)
    early = charts["model_comparison"]["mlp"]["rows"][0]
    assert f"{early['best_epoch']}번째 복원 · {early['epochs_run']}번째 중단" in texts(app, 8)


def test_undecided_items_and_fill_later_lines_are_honest(app):
    assert "아직 정해지지 않음: ML과 DL 최종 선택 · 테스트 점수 · SVM" in texts(app, 9)
    assert f"{FILL_LATER}" in texts(app, 2) and f"{FILL_LATER}" in texts(app, 4)
    assert "아직 정해지지 않았어요" in texts(app, 12)


def test_business_section_only_describes_the_push_idea(app):  # 로직은 팀원 몫, 휴대폰 알림 코드는 그대로
    assert "푸시 알림 세기를 다르게" in texts(app, 10) and "팀원이 백엔드에서" in texts(app, 10)


def test_header_links_reach_every_page_and_pages_render(app):
    assert [p.proto.label for p in app.get("page_link")][:4] == ["킵고", "학습 습관 진단", "학습 코칭", "운영자 대시보드"]
    for page in ("views/diagnose.py", "views/coach.py", "views/dashboard.py", "views/showcase.py"):
        app.switch_page(page).run()
        assert not app.exception
        assert [p.proto.label for p in app.get("page_link")][:4] == ["킵고", "학습 습관 진단", "학습 코칭", "운영자 대시보드"]


def test_phone_is_mounted_standalone_and_sticky_in_css(app):
    data = phone(app)
    assert data["user"] == story_uid() and data["view"] == "app" and data["scene"] == 1
    assert data["diagnosis"]["example_answers"] == stage_data(story_uid())["example"]["answers"]
    assert len([n for n in app.get("bidi_component") if n.proto.id.endswith("-_showcase_phone")]) == 1
    css = (ROOT / "static" / "style.css").read_text(encoding="utf-8")
    rule = css[css.index(".st-key-sc-main > :has(> .st-key-sc-phone) {"):]
    assert "position: sticky;" in rule[:rule.index("}")]


def test_finished_habit_check_reaches_the_phone_and_bad_events_are_ignored(app):
    answers = stage_data(story_uid())["example"]["answers"]
    X, _, _ = core.features_from_answers(**answers)
    done = submit(app, {"id": "ok-1", "step": 6, "answers": answers})
    assert done["id"] == "ok-1" and done["outcome"]["prob"] == float(core.predict(X)[0])
    for event in ({"id": "draft", "step": 4, "answers": {}}, {"id": "missing", "step": 6, "answers": {"counts": []}},
                  {"id": "bad", "step": 6, "answers": {"slots": [-1], "counts": [1, 0, 0], "n_languages": 1, "accuracy_band": 1}}):
        fresh = AppTest.from_file("../app.py", default_timeout=30).run()
        assert submit(fresh, event)["id"] is None
        assert "showcase_diagnosis" not in fresh.session_state


def test_every_page_is_bright_by_default():
    for js in (ROOT / "components").glob("*.js"):
        assert not re.search(r'dataset\.theme\s*=[^;]*"night"', js.read_text(encoding="utf-8")), js.name
    css = (ROOT / "static" / "style.css").read_text(encoding="utf-8")
    assert css.index(":root {  /* 낮") < css.index('html[data-theme="night"]')  # 낮 토큰이 기본값
    config = (ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    assert 'base = "light"' in config and 'backgroundColor = "#FFFFFF"' in config


# 문구 규칙: em dash 없음 · AI 도구나 회사 이름 없음 · 임시 표시 없음. 낱말을 []로 쪼개 이 파일은 걸리지 않게 한다
CHANGED = ["app.py", "views/showcase.py", "tests/test_showcase.py", "static/style.css", "components/nav.js", "components/stage.js"]
OWN = CHANGED[:3]  # 새로 쓴 파일. 옛 stage.js 는 자리표시 값을 거르는 옛 코드가 있어 낱말 검사에서 뺀다
EM_DASH = chr(0x2014)
VENDORS = re.compile(r"cl[a]ude|anthr[o]pic|open[a]i|chat[g]pt|\bg[p]t\b|gem[i]ni|cod[e]x|cop[i]lot", re.I)
MARKERS = re.compile(r"\bTO[D]O\b|FIX[M]E|HA[C]K")


@pytest.mark.parametrize("name", CHANGED)
def test_no_em_dash_and_no_vendor_names(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    assert EM_DASH not in text and not VENDORS.search(text)


@pytest.mark.parametrize("name", OWN)
def test_no_placeholder_markers(name):
    assert not MARKERS.search((ROOT / name).read_text(encoding="utf-8"))

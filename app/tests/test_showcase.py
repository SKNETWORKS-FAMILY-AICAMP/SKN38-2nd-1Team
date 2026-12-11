"""한 장 페이지: 기본 쪽, 12 섹션(같은 모양), 숫자 출처, 오른쪽 휴대폰, 밝은 테마, 문구 규칙."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import core
import ui
from components import showcase_charts as sc

ROOT = Path(__file__).resolve().parent.parent
TITLES = ["비즈니스 문제와 CRISP-DM", "데이터 이해", "EDA", "결측치·이상치 처리", "피처 엔지니어링", "누수 없는 분할",
          "평가 지표 선정", "하이퍼파라미터 튜닝", "최종 모델 선정", "비즈니스 활용", "모델 추론 테스트", "결과 정리와 개선 방향"]
PHASES = ["비즈니스 이해", "데이터 이해", "데이터 이해", "데이터 준비", "데이터 준비", "데이터 준비",
          "모델링", "모델링", "평가", "배포", "배포", "배포"]
FIGURE_TYPES = ("image", "vega_lite_chart", "dataframe")
FIGURES = {3: "vega_lite_chart", 4: "image", 5: "vega_lite_chart", 7: "vega_lite_chart", 8: "image", 10: "image",
           2: "dataframe", 9: "dataframe", 11: "dataframe"}  # 1 · 6 · 12 는 글만


@pytest.fixture(scope="module")
def app():
    at = AppTest.from_file("../views/showcase.py", default_timeout=60).run()
    assert not at.exception
    return at


@pytest.fixture
def site_app():
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.exception
    return at


@pytest.fixture(scope="module")
def facts():
    return json.loads((ROOT / "assets" / "showcase" / "facts.json").read_text(encoding="utf-8"))


def kids(at, n):
    return list(at.get_by_key(f"sc-sec-{n}").children.values())


def htmls(at, n):
    return [k.proto.body for k in kids(at, n) if k.type == "html"]


def text(at, n):
    return re.sub(r"<[^>]+>", " ", " ".join(htmls(at, n)))


def tiles(at, n):
    body = next(h for h in htmls(at, n) if 'class="sc-facts"' in h)
    return [(k, re.sub(r"<[^>]+>", "", v)) for k, v in re.findall(r"<li><span>(.*?)</span><b>(.*?)</b></li>", body)]


def test_service_is_default_and_has_a_demo_target(site_app):
    components = site_app.get("bidi_component")
    assert len(components) == 1 and components[0].proto.id.endswith("-_start")
    site_app.switch_page("views/service.py").run()
    markup = " ".join(node.proto.body for node in site_app.get("html"))
    assert "포기하기 전에,<br>" in markup and "킵고가 한 번 더" in markup
    assert 'href="#demo"' in markup and 'id="demo"' in markup


def test_twelve_sections_in_order_with_monotonic_crisp_dm_phases(app):
    assert [h.value for h in app.header] == [f"{n}. {t}" for n, t in enumerate(TITLES, 1)]
    phases = [re.search(r'class="sc-phase">(.*?)<', htmls(app, n)[0]).group(1) for n in range(1, 13)]
    assert phases == PHASES
    chips = re.findall(r'<a href="#sec-(\d+)">(.*?)</a>', next(h for h in htmls(app, 1) if "sc-chips" in h))
    assert chips == [("1", "비즈니스 이해"), ("2", "데이터 이해"), ("4", "데이터 준비"), ("7", "모델링"), ("9", "평가"), ("10", "배포")]


def test_every_section_has_the_same_lean_shape(app):
    for n in range(1, 13):
        children = kids(app, n)
        assert [k.type for k in children[:3]] == ["html", "header", "html"], n  # 단계 · 제목 · 한 줄 결론
        take = re.sub(r"<[^>]+>", "", htmls(app, n)[1])
        assert 'class="sc-take"' in htmls(app, n)[1] and len(take) <= 60, (n, len(take))
        figures = [k.type for k in children if k.type in FIGURE_TYPES]
        assert figures == ([FIGURES[n]] if n in FIGURES else []), n
        assert 1 <= len(tiles(app, n)) <= 3, n
        assert sum("sc-basis" in h for h in htmls(app, n)) == 1 and "근거 · " in text(app, n), n
        if n in FIGURES:  # 그림마다 캡션은 "출처:" 또는 "재계산:" 로 시작
            if FIGURES[n] == "image":
                caption = next(k for k in children if k.type == "image").proto.imgs[0].caption
            else:
                caption = re.sub(r"<[^>]+>", "", next(h for h in htmls(app, n) if 'class="sc-cap"' in h))
            assert caption.startswith(("출처: ", "재계산: ")), (n, caption)
    assert [k.type for k in kids(app, 2)].count("expander") == 1
    assert sum(k.type == "expander" for n in range(1, 13) for k in kids(app, n)) == 1


def test_selected_model_and_test_result_are_shown(app):
    pending = {n: re.findall(r'class="sc-pending">(.*?)</p>', " ".join(htmls(app, n))) for n in range(1, 13)}
    assert not any(pending.values())
    assert "Gradient Boosting" in text(app, 9)
    assert "검증 F1은 0.7774예요. 팀이 한 번 평가한 테스트셋의 F1은 0.7780예요." in text(app, 12)
    page = " ".join(text(app, n) for n in range(1, 13))
    assert "채울 예정" not in page and "채울 예정" not in (ROOT / "views" / "showcase.py").read_text(encoding="utf-8")


def test_facts_json_is_internally_consistent(facts):
    f, nb = facts["funnel"], {k: v["value"] for k, v in facts["notebook"].items()}
    split = nb["split"]
    assert f["churn_1"] + f["churn_0"] == f["cohort_learners"] == split["train"][0] + split["val"][0] + split["test"][0] == 59792
    assert (f["churn_1"], f["churn_0"]) == (34426, 25366) and split["val"][0] == split["test"][0] == 8969
    assert f["excluded_learners"] == f["raw_learners"] - f["cohort_learners"] == f["post_only_learners"] + f["excluded_inactive_96h"] == 55430
    assert f["pre_rows"] + f["post_rows"] == f["clean_rows"] == f["raw_rows"] - f["duplicate_rows_removed"]
    assert sum(r["learners"] for r in facts["eda"]["by_active_days"]) == facts["eda"]["train_n"] == split["train"][0]
    features = core.load_meta()["features"]
    assert list(facts["features"]["definitions"]) == features and "groups" not in facts["features"]  # 팀 자료에 없는 묶음은 안 씀
    assert nb["model_columns"] == len(features) + 1  # 17개 + gap_missing
    assert all(v["cell"].split("#")[1].isdigit() for v in facts["notebook"].values())
    assert facts["source"] == "reports/scripts/export_showcase_facts.py"


def test_data_sections_show_the_exported_numbers(app, facts):
    f, eda, nb = facts["funnel"], facts["eda"], {k: v["value"] for k, v in facts["notebook"].items()}
    assert dict(tiles(app, 1))["대상"] == "직전 96시간 안에 연습한 59,792명"
    assert dict(tiles(app, 1))["이탈 정의"] == ("예측 시점(2013-03-08 16:14 UTC) 뒤 4일, 데이터의 마지막 4일 동안 기록 없음. "
                                            "앞서 4일 쉰 학습자는 83.72%가 이 4일에도 안 왔어요")
    table = next(k for k in kids(app, 2) if k.type == "dataframe").value
    assert table.values.tolist() == [["연습한 날 수", "3", "1"], ["전체 연습 횟수", "7", "3"],
                                     ["마지막 연습 후 시간 (시간)", "22.3056", "43.9949"], ["정답률", "0.9111", "0.9074"]]
    assert dict(tiles(app, 2))["타깃 churn · 전체"] == "이탈 34,426명 · 유지 25,366명, 이탈률 57.58%"
    assert "연습한 날이 하루뿐이면 73.8%가 떠났고, 8일 모두 연습하면 2.0%만 떠났어요." in text(app, 3)
    assert eda["by_active_days"][0]["churn_rate"] == 0.738 and eda["by_active_days"][-1]["churn_rate"] == 0.0202
    assert dict(tiles(app, 3))["치우침 · 학습셋"] == "hist_seen_max 왜도 19.68, 최댓값 5,617"
    assert "14,314명" in text(app, 3) and f["single_session_learners"] == 14314
    assert dict(tiles(app, 4))["지운 행"] == "완전히 같은 81행 (12,854,226 → 12,854,145행)"
    assert "학습자(이탈률 78.88%)가 연달아 연습한 것처럼 읽혀요" in text(app, 4)
    assert "0.1906시간" in text(app, 4) and nb["gap_fill_hours"] == 0.1906
    assert "55,430명: 예측 시점 뒤 기록만 있는 26,783명 + 직전 96시간 연습 없는 28,647명 (그중 83.72%는 뒤 4일에도 안 옴)" in text(app, 4)
    assert "묶음" not in dict(tiles(app, 5))
    assert dict(tiles(app, 5))["만든 예 · 연습한 날 수"] == "예측 시점에서 거꾸로 센 24시간 칸 중 기록이 있는 칸 수 (달력 날짜 아님)"
    assert dict(tiles(app, 6))["분할 · 학습자"] == "학습 41,854 · 검증 8,969 · 테스트 8,969명, 층화로 세 곳 모두 이탈률 57.58%, seed 42"
    assert "8,666,443행" in text(app, 6) and "4,187,702행" in text(app, 6)


def test_c2_expander_explains_all_eighteen_columns(app, facts):
    expander = next(k for k in kids(app, 2) if k.type == "expander")
    assert expander.label == "변수 18개 뜻"
    table = expander.get("dataframe")[0].value
    assert len(table) == 18 and table["열"].tolist() == core.load_meta()["features"] + ["gap_missing"]
    assert table["이름"].tolist()[:17] == [core.FEATURE_LABELS[c] for c in core.load_meta()["features"]]
    assert table["뜻"].tolist()[:17] == list(facts["features"]["definitions"].values()) and all(table["뜻"])


def test_c5_bars_equal_chart_facts_gain_top_eight():
    gain = json.loads((ROOT / "chart_facts.json").read_text(encoding="utf-8"))["gain"]["rows"][:8]
    df = sc.gain_frame()
    assert df["변수"].tolist() == [r["label"] for r in gain] and df["비율"].tolist() == [r["gain_percent"] for r in gain]
    assert df["표시"].tolist() == ["31.6", "13.2", "10.4", "10.2", "9.3", "5.7", "3.8", "3.1"]


def test_c7_sweep_matches_the_team_threshold_notebook(app, facts):
    curve = sc.threshold_frame().set_index("기준")
    assert len(curve) == 91 and curve.index[0] == 0.05 and curve.index[-1] == 0.95
    assert round(curve.loc[0.38, "F1"], 4) == 0.7774 and (curve.loc[0.38, "FN"], curve.loc[0.38, "FP"]) == (413, 2308)
    assert (curve.loc[0.5, "FN"], curve.loc[0.5, "FP"]) == (850, 1706)
    chosen, lo, hi = sc.best_band(sc.threshold_frame())
    nb = facts["notebook"]
    assert (nb["best_threshold"]["value"], nb["band_0005"]["value"]) == (0.42, [0.34, 0.46])  # LightGBM Optuna 기록
    assert (chosen, lo, hi) == (0.38, 0.34, 0.48) and chosen == core.load_meta()["threshold"]
    assert "F1 0.7308 · ROC-AUC 0.5000. 앱 모델은 0.7774 · 0.7608" in text(app, 7) and "F1 최대 0.38" in text(app, 7)


def test_c8_facts_come_from_notebook_cells(app):
    assert "검증 손실이 10번 연속 나아지지 않으면 멈추고, 마지막으로 나아진 epoch 14로 되돌렸어요." in text(app, 8)
    facts8 = dict(tiles(app, 8))
    assert facts8["조기 종료 · MLP 64-32"] == "검증 손실 60 epoch 끝까지 0.5729 → 조기 종료 0.5687, 24 epoch에서 멈춤"
    assert facts8["부스팅 · XGBoost"] == "학습-검증 F1 차이 0.0769 → 0.0020 (깊이 3)"
    assert facts8["Optuna · LightGBM 30회"] == ("검증 logloss 0.5679 → 0.5670 (trial 27): num_leaves 21 · min_child_samples 185 · "
                                               "subsample 0.912 · colsample_bytree 0.5371 · reg_lambda 0.0015, 나무 124그루")
    image = next(k for k in kids(app, 8) if k.type == "image").proto.imgs[0]
    assert image.caption == "출처: 03_mlp_regularization 셀 8 · EarlyStopping 동작 (64-32)"


def test_c9_table_equals_the_team_selection_rows(app):
    rows = json.loads((ROOT / "chart_facts.json").read_text(encoding="utf-8"))["selection"]["rows"]
    element = next(k for k in kids(app, 9) if k.type == "dataframe")
    table = element.value
    assert element.proto.columns.count('"%.4f"') == 4  # 0.6910 이 0.691 로 줄지 않게 네 자리
    assert table.values.tolist() == [[r["model"], r["threshold"], r["val_f1"], r["val_recall"], r["val_precision"],
                                      r["val_roc_auc"], r["fn"]] for r in rows]
    assert [r["fn"] for r in rows] == [546, 578, 524]
    assert max(r["val_f1"] for r in rows) - min(r["val_f1"] for r in rows) < 0.01
    assert max(rows, key=lambda r: r["val_recall"])["model"] == "LightGBM Optuna"
    top = max(rows, key=lambda r: r["val_precision"])
    assert top["model"] != "LightGBM Optuna" and top["val_precision"] == 0.691
    facts = dict(tiles(app, 9))
    assert facts["성능"] == "F1 0.7774 · 재현율 0.9200 · 정밀도 0.6730"
    assert facts["비교 후보"] == "LightGBM Optuna의 검증 F1은 0.7792, 재현율은 0.8985예요."
    assert facts["선정 기준"] == core.load_meta()["selection"]["rule"]
    best, = [r for r in core.load_meta()["experiments"] if r["chosen"]]
    assert (best["model"], best["threshold"], best["f1"], best["recall"]) == ("Gradient Boosting", 0.38, 0.7774, 0.9200)


def test_c10_counts_are_recomputed_from_validation_predictions(app):
    now, half = core.metrics_at(0.38), core.metrics_at(0.5)
    assert (now["caught"], now["missed"], now["false_alarm"], now["n"] - now["n_churn"] - now["false_alarm"]) == (4751, 413, 2308, 1497)
    assert (half["missed"] - now["missed"], now["false_alarm"] - half["false_alarm"]) == (437, 602)
    assert dict(tiles(app, 10))["기준 0.38 · 검증셋 8,969명"] == "TP 4,751 · FN 413 · FP 2,308 · TN 1,497"
    assert "놓친 이탈자 437명을 줄이고, 잘못 잡은 유지자 602명은 감수했어요." in text(app, 10)
    levels = sc.alert_levels(0.38)
    assert levels == {"light": 5809, "coach": 1250, "prevent": 326, "none": 1584} and levels["light"] + levels["coach"] == 4751 + 2308
    assert dict(tiles(app, 10))["알림 4단계"] == ("기준 0.38 이상 7,059명(78.7%) 중 학습 2일 이하 5,809명은 짧은 복습, 나머지 1,250명은 맞춤 코칭. "
                                              "기준 아래여도 4일 이상 학습하고 24시간 이상 쉰 326명은 예방 알림, 1,584명은 알림 없음")


def test_c11_inference_table_and_counts_come_from_ui(app):
    cases = ui.inference_cases()
    table = next(k for k in kids(app, 11) if k.type == "dataframe").value
    assert table.values.tolist() == [[c["경우"], c["결과"], c["맞음 여부"]] for c in cases]
    assert len(cases) == 17 and all(c["맞음 여부"] == "통과" for c in cases)
    assert dict(tiles(app, 11))["결과"] == "예측 4 · 보류 7 · 입력 오류 6"
    check = core.load_meta()["answer_check"]
    assert (round(check["median_abs_diff"] * 100, 2), check["flips"], check["n"]) == (6.06, 474, 8969)
    assert dict(tiles(app, 11))["6문항 입력 오차"] == "확률 차이 중앙값 6.06%p, 검증셋 8,969명 중 474명 (5.3%) 판정 바뀜"


def test_c12_next_steps_and_auc_range(app):
    facts12 = dict(tiles(app, 12))
    assert facts12["다음 1"] == "6문항 입력으로 검증셋 8,969명 중 474명(5.3%) 판정이 바뀌어, 질문 다듬기"
    assert facts12["다음 2"] == "저녁 알림이 이탈을 줄이는지 A/B 실험으로 확인하기"
    assert facts12["다음 3"] == "부스팅 ROC-AUC가 0.7495~0.7633에 머물러, 정보가 더 많은 피처 찾기"


def test_sources_are_shipped_and_chart_text_is_readable(app, facts):
    """근거는 노트북 셀과 앱 · 팀 레포에 있는 파일만. 그래프 글자는 14px 이상, 축 글자는 4.5:1 넘는 MUTED, 변수 이름은 안 잘림."""
    page = " ".join(text(app, n) for n in range(1, 13))
    assert not re.search(r"data_funnel|eda_train|gain_check|inference_record|PLAN\.md", page)
    curve = sc.threshold_frame()
    chosen, lo, hi = sc.best_band(curve)
    charts = [sc.active_days_chart(facts["eda"]["by_active_days"], facts["eda"]["train_churn_rate"]),
              sc.gain_chart(sc.gain_frame()), sc.threshold_chart(curve, chosen, (lo, hi))]

    def marks(spec):
        return [m for layer in spec.get("layer", []) for m in marks(layer)] or [spec]

    for chart in charts:
        spec = chart.to_dict()
        assert spec["config"]["axis"] == {"labelColor": sc.MUTED, "titleColor": sc.MUTED}
        texts = [m["mark"] for m in marks(spec) if m["mark"]["type"] == "text"]
        assert texts and all(t["fontSize"] >= 14 for t in texts)
    assert marks(charts[1].to_dict())[0]["encoding"]["y"]["axis"]["labelLimit"] >= 400


def test_figures_are_the_three_team_pngs(app):
    images = app.get("image")
    assert len(images) == 3
    names = sorted(p.name for p in (ROOT / "assets" / "showcase").iterdir())
    assert names == ["01_data_preprocessing__c16__1.png", "03_mlp_regularization__c8__1.png",
                     "06_threshold_selection__c15__1.png", "facts.json"]
    for name in names[:3]:
        assert (ROOT / "assets" / "showcase" / name).read_bytes().startswith(bytes.fromhex("89504e470d0a1a0a"))


def test_header_links_reach_every_page_and_pages_render(site_app):
    menu = ["서비스", "판단 근거", "모델", "데이터", "검증"]
    for view in ("service", "why", "model", "data", "results"):
        site_app.switch_page(f"views/{view}.py").run()
        assert not site_app.exception
        assert [link.proto.label for link in site_app.get("page_link")][1:6] == menu
        footer = next(node.proto.body for node in site_app.get("html") if '<footer class="site-footer">' in node.proto.body)
        assert "최종 모델 노트북" in footer and "CC BY-NC 4.0" in footer


def test_service_has_one_phone_and_three_evidence_links(site_app):
    site_app.switch_page("views/service.py").run()
    assert len([n for n in site_app.get("bidi_component") if n.proto.id.endswith("-_showcase_phone")]) == 1
    links = [link.proto.label for link in site_app.get("page_link")]
    assert all(label in links for label in ("검증 자세히 보기 →", "모델 자세히 보기 →", "데이터 자세히 보기 →"))


def test_every_page_is_bright_by_default():
    for js in (ROOT / "components").glob("*.js"):
        assert not re.search(r'dataset\.theme\s*=[^;]*"night"', js.read_text(encoding="utf-8")), js.name
    css = (ROOT / "static" / "style.css").read_text(encoding="utf-8")
    assert css.index(":root {  /* 낮") < css.index('html[data-theme="night"]')  # 낮 토큰이 기본값
    config = (ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    assert 'base = "light"' in config and 'backgroundColor = "#FFFFFF"' in config
    assert 'chartCategoricalColors = ["#1E9E48", "#1F7FD6", "#D2660C", "#8B4FD8", "#C8303F"]' in config


# 문구 규칙: em dash 없음 · AI 도구나 회사 이름 없음 · 임시 표시 없음. 낱말을 []로 쪼개 이 파일은 걸리지 않게 한다
CHANGED = ["app.py", "views/showcase.py", "components/showcase_charts.py", "tests/test_showcase.py", "static/style.css",
           ".streamlit/config.toml", "assets/showcase/facts.json", ".gitignore",
           "views/start.py", "components/start.py", "components/start.js", "components/start_hero.html",
           "components/start_hero.css", "components/start_hero.js", "components/start_flow.css",
           "components/start_flow.js", "components/site.py", "static/site.css", "tests/test_start.py"]
EM_DASH = chr(0x2014)
VENDORS = re.compile(r"cl[a]ude|anthr[o]pic|open[a]i|chat[g]pt|\bg[p]t\b|gem[i]ni|cod[e]x|cop[i]lot", re.I)
MARKERS = re.compile(r"\bTO[D]O\b|FIX[M]E|HA[C]K|generated b[y]|AI generat[e]d|pytest\.mark\.sk[i]p|\.on[l]y\(")


@pytest.mark.parametrize("name", CHANGED)
def test_no_em_dash_vendor_names_or_markers(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    assert EM_DASH not in text and not VENDORS.search(text) and not MARKERS.search(text)


def test_models_are_called_by_name_not_by_part():
    old = re.compile(r"(?<![A-Za-z])([MD]L(?![A-Za-z])|[md]l_)|파[트]")
    names = ["team_model.py", "chart_facts.json", "../models/meta.json", "components/charts.js", "components/stage.py",
             "components/evidence_model.py", "views/model.py", "views/dashboard.py", "views/showcase.py"]
    assert not [name for name in names if old.search((ROOT / name).read_text(encoding="utf-8"))]


def test_update_replaces_old_modules(tmp_path):
    """배포 서버에서 파일만 바뀌고 옛 모듈이 남아 있어도 새 화면이 열려요."""
    shutil.copytree(ROOT, tmp_path / "app", ignore=shutil.ignore_patterns("static", "tests", "__pycache__", ".*"))
    for path in (ROOT / "static", ROOT.parent / "models", ROOT.parent / "data"):
        (tmp_path / path.relative_to(ROOT.parent)).symlink_to(path)
    code = """
import os
from streamlit.testing.v1 import AppTest

def failed():
    return bool(AppTest.from_file("app.py", default_timeout=60).run().exception)

assert not failed()
from components import site
site.SITE_PAGES = (("서비스", "views/service.py"), *site.SITE_PAGES[1:])
assert failed()
os.utime("components/site.py")
assert not failed()
"""
    subprocess.run([sys.executable, "-c", code], cwd=tmp_path / "app", check=True)

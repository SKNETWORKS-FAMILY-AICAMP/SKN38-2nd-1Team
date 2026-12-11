import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import core
from components import evidence_data as data
from components import evidence_model as model
from components import showcase_charts
from components.site import pct


ROOT = Path(__file__).resolve().parents[1]


def page_text(page):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).switch_page(f"views/{page}.py").run()
    assert not app.exception
    text = [node.proto.body for node in app.get("html")]
    text.extend(node.value for node in [*app.markdown, *app.caption])
    return "\n".join(text), app


def test_model_page_shows_threshold_costs_and_the_published_comparison():
    text, app = page_text("model")
    for value in ("0.7774", "92.0%", "413명", "2,308건", "0.7715", "83.5%", "850명", "1,706건",
                  "437명", "602건", "<h2>모델 9개를 같은 규칙으로 비교했어요</h2>", "0.7308", "0.7792",
                  "신경망(MLP) 0.7765 vs 최종 GB 0.7774 · 재현율 89.4% vs 92.0%", model.model_digest()):
        assert value in text
    candidates = model.comparison_models()
    assert candidates["모델"].tolist() == [
        "Dummy (기준선)", "Logistic Regression", "Decision Tree", "KNN", "Random Forest",
        "Gradient Boosting (최종 모델)", "XGBoost", "LightGBM (Optuna)", "MLP (64-32 + EarlyStopping)",
    ]
    assert len(app.get("vega_lite_chart")) == 2
    # 한 목록을 README 표 순서대로 보여 주고 최종 모델 한 줄만 강조해요.
    shown = re.findall(r'<tr class="([^"]*)"><th scope="row">([^<]+)</th>', text)
    assert [name for _, name in shown] == candidates["모델"].tolist()
    assert [name for style, name in shown if style] == ["Gradient Boosting (최종 모델)"]
    assert "이탈 위험 판정 기준 0.38" in text and "이탈 위험 판정 기준 0.50" in text
    assert "저녁 알림은 이 판정에 연습한 날 수와 마지막 연습 후 경과 시간을 함께 반영해 정해요." in text


def test_threshold_marks_include_both_choices_and_preserve_undefined_precision():
    grid = showcase_charts.threshold_frame()
    spec = model.threshold_chart(grid, core.load_meta()["threshold"]).to_dict()
    sweep, labels = sorted(spec["datasets"].values(), key=len, reverse=True)
    assert {row["기준"] for row in labels} == {.38, .50}
    assert {row["표시"] for row in labels} == {"0.38 선택", "0.50 기본값"}
    assert spec["layer"][0]["encoding"]["x"]["title"] == "이탈 위험 판정 기준 (예측 확률)"
    for metric, count in (("F1", 91), ("재현율", 91), ("정밀도", 86)):
        assert sum(row["지표"] == metric for row in sweep) == count
    assert max(row["기준"] for row in sweep if row["지표"] == "정밀도") == .90


def test_data_page_uses_the_team_split_and_all_fitted_inputs():
    text, app = page_text("data")
    summary = data.cohort_summary()
    assert [row["학습자"] for row in summary["split"]] == [41854, 8969, 8969]
    assert summary["days"]["학습자"].sum() == summary["split"][0]["학습자"]
    assert (summary["size"], summary["churn"], summary["missing"]) == (59792, 34426, 14314)
    assert summary["gap_median"] == pytest.approx(core.load_model()["prep"].named_transformers_["gap"].statistics_[0])
    assert summary["gap_median"] == pytest.approx(0.190556)
    inputs = [feature for group in data.FEATURE_GROUPS.values() for feature in group]
    assert len(inputs) == len(set(inputs)) == core.load_model()["model"].n_features_in_
    assert set(inputs) == set(core.features()) | {"gap_missing"}
    for value in ("1,285만 행", "11.5만 명", "59,792명", "55,430명", "2013-03-09 01:14 KST", "96시간",
                  "14,314명", "0.2시간", "41,854명", "8,969명", "57.6%", "73.8%", "2.0%"):
        assert value in text
    assert any("686초" in item.proto.help for item in app.caption)
    assert len(app.get("vega_lite_chart")) == 1
    assert all(pct(row["이탈자"] / row["학습자"]) == "57.6%" for row in summary["split"])

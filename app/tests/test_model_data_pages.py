import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

import core
from components import evidence_model as model
from components import showcase_charts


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
                  "437명", "602건", "<h2>모델 9종 비교</h2>", "0.7308", "0.7792",
                  "신경망(MLP) 0.7765 vs 최종 GB 0.7774 · 재현율 89.4% vs 92.0%", model.model_digest()):
        assert value in text
    candidates = model.comparison_models()
    assert candidates["모델"].tolist() == [
        "Dummy", "Logistic Regression", "Decision Tree", "KNN", "Random Forest",
        "Gradient Boosting", "XGBoost", "LightGBM (Optuna)", "MLP",
    ]
    assert len(app.get("vega_lite_chart")) == 2
    shown = re.findall(r'<tr class="([^"]*)"><th scope="row">([^<]+)</th>', text)
    assert [name for _, name in shown] == candidates["모델"].tolist()
    assert [name for style, name in shown if style] == ["Gradient Boosting"]
    assert "이탈 위험 분류 임계값 0.38" in text and "이탈 위험 분류 임계값 0.50" in text
    assert "저녁 알림은 이탈 위험 판정, 연습한 날 수, 마지막 연습 후 경과 시간을 반영" in text


def test_threshold_marks_include_both_choices_and_preserve_undefined_precision():
    grid = showcase_charts.threshold_frame()
    spec = model.threshold_chart(grid, core.load_meta()["threshold"]).to_dict()
    sweep, labels = sorted(spec["datasets"].values(), key=len, reverse=True)
    assert {row["기준"] for row in labels} == {.38, .50}
    assert {row["표시"] for row in labels} == {"0.38 선택", "0.50 기본값"}
    assert spec["layer"][0]["encoding"]["x"]["title"] == "이탈 위험 분류 임계값 (예측 확률)"
    for metric, count in (("F1", 91), ("재현율", 91), ("정밀도", 86)):
        assert sum(row["지표"] == metric for row in sweep) == count
    assert max(row["기준"] for row in sweep if row["지표"] == "정밀도") == .90

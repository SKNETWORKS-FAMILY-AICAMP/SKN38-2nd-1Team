import json

import pytest
from streamlit.testing.v1 import AppTest

import core
import ui


@pytest.fixture
def dashboard():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.switch_page("views/dashboard.py").run()
    assert not at.exception
    return at


def test_initial_summary(dashboard):
    values = {metric.label: metric.value for metric in dashboard.metric}
    table = core.load_table()
    meta = core.load_meta()
    assert values["전체 학습자"] == f"{len(table):,}명"
    assert values["관측 이탈 비율"] == ui.pct(table["churn"].mean())
    assert values["모델 판별력 (AUC)"] == f"{meta['metrics']['roc_auc']:.4f}"
    assert values["평균 정밀도 (AP)"] == f"{meta['metrics']['ap']:.4f}"
    assert dashboard.slider(key="_threshold").value == meta["threshold"]


@pytest.mark.parametrize("threshold", [0.0, 0.65, 1.0])
def test_threshold_updates_display(dashboard, threshold):
    dashboard.slider(key="_threshold").set_value(threshold).run()
    assert not dashboard.exception
    assert dashboard.session_state["threshold"] == threshold
    expected = core.metrics_at(threshold)
    values = {metric.label: metric.value for metric in dashboard.metric}
    assert values["재현율"] == ui.pct(expected["recall"])
    assert values["정밀도"] == ui.pct(expected["precision"])
    assert values["놓친 이탈자 수"] == f"{expected['missed']:,}명"
    assert values["경고 대상 수"] == f"{expected['flagged']:,}명"


def test_chart_axis_text_is_readable(dashboard):
    charts = list(dashboard.get("vega_lite_chart"))
    dashboard.segmented_control(key="operator_chart").select("학습일별 이탈").run()
    charts += dashboard.get("vega_lite_chart")
    dashboard.session_state["ops_tab"] = "판단 기준과 근거"
    dashboard.run()
    charts += dashboard.get("vega_lite_chart")
    assert len(charts) == 3
    for chart in charts:
        spec = json.loads(chart.proto.spec)
        axis = spec["config"]["axis"]
        assert axis["labelFontSize"] >= 18 and axis["titleFontSize"] >= 18
        assert spec["padding"]["left"] >= 12 and spec["padding"]["top"] >= 4


def test_threshold_survives_page_change(dashboard):
    dashboard.slider(key="_threshold").set_value(0.73).run()
    dashboard.switch_page("views/service.py").run()
    assert not dashboard.exception
    assert dashboard.session_state["threshold"] == 0.73
    dashboard.switch_page("views/dashboard.py").run()
    assert not dashboard.exception
    assert dashboard.slider(key="_threshold").value == 0.73


def test_example_learner_handoff(dashboard):
    val = core.load_val()
    learner = val.loc[val["prob"].idxmax()]
    dashboard.button(key="dashboard_coach").click().run()
    assert not dashboard.exception
    assert dashboard.session_state["diag_user"] == learner["user_id"]
    example = core.answers_from_user(learner["user_id"])
    _, answered, warnings = core.features_from_answers(**example["answers"])
    assert dashboard.session_state["diagnosis"] == {
        "source": "user", "user_id": learner["user_id"], "answers": example["answers"],
        "prob": example["answers_prob"], "record_prob": pytest.approx(learner["prob"]),
        "answered": answered, "warnings": warnings,
    }
    assert all(slider.key != "_threshold" for slider in dashboard.slider)


def test_candidate_ap_labels_follow_the_published_results(dashboard):
    dashboard.session_state["ops_tab"] = "판단 기준과 근거"
    dashboard.run()
    evidence = dashboard.dataframe[0].value.set_index("모델")
    for name in ("Random Forest", "Logistic Regression", "MLP 64-32+ES"):
        assert evidence.at[name, "AP"] == "미집계"
    assert evidence.at["Gradient Boosting", "AP"] == "0.7867"
    assert evidence.at["LightGBM Optuna", "AP"] == "0.7896"
    assert evidence.at["Gradient Boosting", "실험 메모"] == "modeling_b/12 셀 11 · GB-R2-02"
    assert evidence.at["LightGBM Optuna", "실험 메모"] == "modeling_a/06 셀 12"


def test_optional_evidence_and_current_threshold(dashboard, monkeypatch):
    meta = dict(core.load_meta())
    for key in ("threshold_reason", "train_val", "experiments"):
        meta.pop(key, None)
    monkeypatch.setattr(core, "load_meta", lambda: meta)
    dashboard.slider(key="_threshold").set_value(1.0).run()
    dashboard.session_state["ops_tab"] = "판단 기준과 근거"
    dashboard.run()
    assert not dashboard.exception
    assert any("학습·검증 지표" in i.value for i in dashboard.info)
    table = next(e.value for e in dashboard.get("html") if 'aria-label="후보 모델별 검증 점수"' in e.value)
    assert "팀 후보 모델" in table and table.count(">아직 정해지지 않음<") == 2 and "TODO" not in table
    assert any("현재 운영 기준은 100.0%" in item.value for item in dashboard.markdown)
    expected = core.metrics_at(1.0)
    assert any(f"정밀도는 {ui.pct(expected['precision'])}" in cap.value for cap in dashboard.caption)

    metrics = meta["metrics"]
    meta.update({
        "threshold_reason": "테스트용 기준 선정 이유",
        "experiments": [{"model": "후보", "note": "실험 기록", "chosen": True, **metrics}],
        "train_val": {"train": metrics, "val": metrics},
        "temporary": False,
    })
    dashboard.run()
    assert not dashboard.exception and not dashboard.info
    assert dashboard.dataframe[0].value.loc[0, "모델"] == "후보"
    table = next(e.value for e in dashboard.get("html") if 'aria-label="현재 모델의 학습셋과 검증셋 성능"' in e.value)
    assert all(f'>{value}<' in table for value in ["학습", "검증", "차이", "0.0000"])
    assert any("현재 탑재 · 후보" == c.value for c in dashboard.caption)
    assert any(meta["threshold_reason"] == cap.value for cap in dashboard.caption)


def test_live_inference_cases(dashboard, monkeypatch):
    predictions = []
    predict = core.predict

    def count_prediction(X):
        predictions.append(X)
        return predict(X)

    dashboard.slider(key="_threshold").set_value(1.0).run()
    monkeypatch.setattr(core, "predict", count_prediction)
    monkeypatch.setattr(core, "load_meta", lambda m=dict(core.load_meta()): {**m, "next_steps": ["새 기간 검증"]})
    dashboard.session_state["ops_tab"] = "추론 테스트"
    dashboard.run()
    assert not dashboard.exception
    results = dashboard.dataframe[0].value.set_index("경우")
    assert len(results) == 17 and len(predictions) == 4
    assert predictions[-1]["session_gap_hours"].isna().all()
    assert set(results["맞음 여부"]) == {"통과"}
    assert "이탈 위험" in results.loc["오래된 연습 한 번", "결과"]
    assert "드문 횟수" in results.loc["상위 1%선 초과", "결과"]
    assert "보류" in results.loc["관측 최댓값 초과", "결과"]
    assert "보류" in results.loc["연습 횟수 기억 안 남", "결과"]
    for name in ("횟수에 음수 입력", "언어 수에 음수 입력", "횟수에 글자 입력", "횟수에 NaN 입력"):
        assert results.loc[name, "기대 동작"] == "형식 오류" and "입력해 주세요" in results.loc[name, "결과"]
    assert "%" in results.loc["연습 간격이 빈 검증 기록", "결과"]
    visible = next(e.value for e in dashboard.get("html") if 'aria-label="사례별 입력, 기대 동작, 실제 결과와 판정"' in e.value)
    assert visible.count('data-status="통과"') == len(results)
    assert all(case in visible for case in results.index)
    assert "CSV 내려받기" in [button.label for button in dashboard.get("download_button")]
    assert any(item.value == "새 기간 검증" for item in dashboard.markdown)
    assert dashboard.metric[0].value == "17/17"
    dashboard.button(key="operator_inference_run").click().run()
    assert len(predictions) == 8


def test_failed_prediction_counts_as_a_mismatch(dashboard, monkeypatch):
    predict = core.predict
    calls = []

    def invalid_first(X):
        calls.append(X)
        return [float("nan")] if len(calls) == 1 else predict(X)

    monkeypatch.setattr(core, "predict", invalid_first)
    dashboard.session_state["ops_tab"] = "추론 테스트"
    dashboard.run()
    rows = dashboard.dataframe[0].value
    assert not dashboard.exception and len(calls) == 4 and dashboard.metric[0].value == "16/17"
    assert rows.iloc[0]["맞음 여부"] == "불일치" and "모델 추론 오류" in rows.iloc[0]["결과"]
    assert set(rows.iloc[1:]["맞음 여부"]) == {"통과"}
    visible = next(e.value for e in dashboard.get("html") if 'aria-label="사례별 입력, 기대 동작, 실제 결과와 판정"' in e.value)
    assert visible.count('data-status="불일치"') == 1

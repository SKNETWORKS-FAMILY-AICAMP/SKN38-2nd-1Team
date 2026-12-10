from datetime import datetime
from zoneinfo import ZoneInfo

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import core
import ui


def show_chart(chart, description, height=252):
    ink = st.get_option("theme.grayTextColor")
    chart = chart.properties(height=height, background="transparent", padding={"left": 16, "top": 8}).configure_axis(
        labelColor=ink, titleColor=ink, labelFont="SUIT", titleFont="SUIT",
        labelFontSize=18, titleFontSize=18, grid=False, titlePadding=6,
    ).configure_legend(labelColor=ink, titleColor=ink, labelFontSize=18, titleFontSize=18)
    st.altair_chart(chart, alt=description)


def score_distribution(val, threshold):
    bins = np.linspace(0, 1, 21)
    histograms = []
    for churn, group in val.groupby("churn"):
        counts, _ = np.histogram(group["prob"], bins=bins)
        histograms.append(pd.DataFrame({
            "start": bins[:-1], "end": bins[1:], "people": counts,
            "outcome": "이탈" if churn else "유지",
        }))
    bars = alt.Chart(pd.concat(histograms)).mark_bar().encode(
        x=alt.X("start:Q", bin="binned", title="예측 이탈 확률", axis=alt.Axis(format=".0%", tickCount=6)),
        x2="end:Q", y=alt.Y("people:Q", stack="zero", title="학습자 수 (명)", axis=alt.Axis(tickCount=4)),
        color=alt.Color("outcome:N", title=None, legend=alt.Legend(orient="top"),
                        scale=alt.Scale(domain=["유지", "이탈"], range=[
                            st.get_option("theme.greenColor"), st.get_option("theme.redColor")])),
        tooltip=[
            alt.Tooltip("start:Q", title="구간 시작", format=".0%"),
            alt.Tooltip("end:Q", title="구간 끝", format=".0%"),
            alt.Tooltip("outcome:N", title="실제 결과"), alt.Tooltip("people:Q", title="학습자 수", format=",d"),
        ],
    )
    line = alt.Chart(pd.DataFrame({"threshold": [threshold]})).mark_rule(
        strokeDash=[6, 3], strokeWidth=3,
    ).encode(x="threshold:Q")
    show_chart(bars + line, f"확률 구간별 실제 이탈자와 유지자 수예요. 점선은 현재 경고 기준 {ui.pct(threshold)}예요.")


def activity_chart(table):
    activity = table.groupby("n_active_days")["churn"].agg(rate="mean", people="size").reset_index()
    chart = alt.Chart(activity).mark_bar().encode(
        x=alt.X("n_active_days:O", title="학습한 날 수 (일)", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("rate:Q", title="관측 이탈 비율", scale=alt.Scale(domain=[0, 1]),
                axis=alt.Axis(format=".0%", tickCount=4)),
        tooltip=[
            alt.Tooltip("n_active_days:O", title="학습한 날 수"), alt.Tooltip("people:Q", title="학습자 수", format=",d"),
            alt.Tooltip("rate:Q", title="관측 이탈 비율", format=".1%"),
        ],
    )
    show_chart(chart, "전체 학습자를 학습한 날 수로 묶어 각 집단의 관측 이탈 비율을 비교해요.")


def threshold_chart(val, threshold):
    cutoffs = np.unique(np.append(np.round(np.linspace(0, 1, 101), 2), threshold))
    positive = np.sort(val.loc[val["churn"] == 1, "prob"])
    flagged = len(val) - np.searchsorted(np.sort(val["prob"]), cutoffs, side="left")
    caught = len(positive) - np.searchsorted(positive, cutoffs, side="left")
    curve = pd.DataFrame({
        "기준": cutoffs, "재현율": caught / len(positive) if len(positive) else np.nan,
        "정밀도": np.divide(caught, flagged, out=np.full(len(cutoffs), np.nan), where=flagged > 0),
    }).melt("기준", var_name="지표", value_name="비율")
    axis = alt.Axis(format=".0%", tickCount=5)
    base = alt.Chart(curve).encode(
        x=alt.X("기준:Q", title="경고 기준", axis=axis),
        y=alt.Y("비율:Q", title=None, scale=alt.Scale(domain=[0, 1]), axis=axis),
        color=alt.Color("지표:N", legend=alt.Legend(orient="top", title=None)),
        strokeDash=alt.StrokeDash("지표:N", legend=None),
        tooltip=[alt.Tooltip("기준:Q", format=".1%"), "지표:N", alt.Tooltip("비율:Q", format=".1%")],
    )
    marker = alt.Chart(pd.DataFrame({"현재 기준": [threshold]})).mark_rule(
        strokeDash=[5, 3], strokeWidth=3,
    ).encode(x="현재 기준:Q")
    points = base.transform_filter(alt.datum["기준"] == threshold).mark_point(filled=True, size=80)
    show_chart(base.mark_line(strokeWidth=3) + marker + points,
               f"점선으로 표시한 현재 운영 기준 {ui.pct(threshold)}에서 재현율과 정밀도를 비교해요.")


def model_name(meta):
    chosen = next((r.get("model") for r in meta.get("experiments") or [] if r.get("chosen") is True), None)
    if name := meta.get("model_name") or chosen or meta.get("model_id"):
        return str(name)
    model = core.load_model()
    steps = getattr(model, "steps", None)
    estimator = steps[-1][1] if steps else model
    name = type(estimator).__name__
    return "로지스틱 회귀" if name == "LogisticRegression" else name


PENDING = "아직 정해지지 않음"


def score(value, missing=PENDING):
    return f"{value:.4f}" if isinstance(value, (float, int)) and np.isfinite(value) else missing


def split_gap(splits, metric):
    train, val = (splits[key].get(metric) for key in ("train", "val"))
    if score(train) == PENDING or score(val) == PENDING:
        return PENDING
    return score(abs(train - val))


def comparison(meta):
    metrics = meta.get("metrics") or {}
    candidates = meta.get("experiments") or []
    # 현재 모델과 팀 후보는 같은 검증셋에서 얻은 점수를 표시해요.
    rows = [{"모델": model_name(meta), "계열": "ML" if meta.get("temporary") else "미기재",
             "AUC": score(metrics.get("roc_auc")), "AP": score(metrics.get("ap"))}]
    if candidates:
        rows = [
            {"모델": (r.get("model") or "이름 대기") + (" · 채택" if r.get("chosen") is True else ""),
             "계열": r.get("family") or "미기재",
             "AUC": score(r.get("roc_auc"), "미집계"), "AP": score(r.get("ap"), "미집계")}
            for r in sorted(candidates, key=lambda r: r.get("chosen") is not True)
        ]
    pending = [{"모델": f"팀 {family} 후보", "계열": family, "AUC": PENDING, "AP": PENDING}
               for family in ("ML", "DL") if not any(r.get("family") == family for r in candidates)]
    ui.report_table(rows[:3 - len(pending)] + pending, label="후보 모델별 검증 점수")
    if candidates:
        with st.popover("후보별 지표와 실험 메모"):
            scores = pd.DataFrame(candidates).rename(columns={
                "model": "모델", "family": "계열", "roc_auc": "AUC", "ap": "AP", "recall": "재현율",
                "precision": "정밀도", "note": "실험 메모", "chosen": "채택",
            })
            for metric in ("AUC", "AP", "재현율", "정밀도"):
                scores[metric] = scores[metric].map(lambda value: score(value, "미집계")) if metric in scores else "미집계"
            st.dataframe(scores, hide_index=True, alt="모든 후보 모델의 지표, 채택 여부와 실험 메모예요.")


meta = core.load_meta()
ui.title("이탈 예측 대시보드")
ops, evidence, inference = st.tabs(["운영 현황", "판단 기준과 근거", "추론 테스트"], key="ops_tab", on_change="rerun")

if ops.open:
    with ops:
        table, val = core.load_table(), core.load_val()
        left, right = st.columns([1, 1.12], gap="medium")
        with left, st.container(key="kg-ops-decision"):
            st.session_state["_threshold"] = st.session_state["threshold"]
            threshold = st.session_state["threshold"]
            metrics = core.metrics_at(threshold)
            with st.container(key="kg-report-hero"):
                st.metric("경고 대상 수", f"{metrics['flagged']:,}명")
            st.slider("경고 기준", 0.0, 1.0, step=0.01, format="percent", key="_threshold",
                      on_change=core.keep, args=("threshold",))
            st.caption(f"검증 학습자 {metrics['n']:,}명 중 예측 확률이 {ui.pct(threshold)} 이상이면 경고해요.")
            with st.container(horizontal=True, key="kg-decision-stats"):
                st.metric("재현율", ui.pct(metrics["recall"]), help="실제 이탈자 중 경고한 비율이에요.")
                st.metric("정밀도", ui.pct(metrics["precision"]), help="경고한 사람 중 실제 이탈한 비율이에요.")
                st.metric("놓친 이탈자 수", f"{metrics['missed']:,}명")
        with right, st.container(key="kg-ops-chart"):
            chart_name = st.segmented_control("학습 기록 차트", ["예측 확률 분포", "학습일별 이탈"],
                                              default="예측 확률 분포", required=True, key="operator_chart",
                                              label_visibility="collapsed")
            if chart_name == "예측 확률 분포":
                score_distribution(val, threshold)
                st.caption(f"검증셋의 실제 결과예요. 점선은 경고 기준 {ui.pct(threshold)}예요.")
            else:
                activity_chart(table)
                st.caption("전체 학습자 기록에서 같은 일수만큼 연습한 사람끼리 비교했어요.")
        with st.container(horizontal=True, key="kg-population"):
            st.metric("전체 학습자", f"{len(table):,}명")
            st.metric("관측 이탈 비율", ui.pct(table["churn"].mean()))
            performance = meta.get("metrics") or {}
            st.metric("모델 판별력 (AUC)", score(performance.get("roc_auc")))
            st.metric("평균 정밀도 (AP)", score(performance.get("ap")))
        learner = val.loc[val["prob"].idxmax()]
        user_id, prob = learner["user_id"], float(learner["prob"])
        with st.container(horizontal=True, vertical_alignment="center", key="kg-ops-links"):
            st.caption(f"위험도가 가장 높은 예시 학습자 {user_id} · 실제 기록 기준 {ui.pct(prob)}")
            if st.button("이 학습자의 코칭 보기", key="dashboard_coach"):
                example = core.answers_from_user(user_id)
                _, answered, warnings = core.features_from_answers(**example["answers"])
                st.session_state["diag_user"] = user_id
                st.session_state["diagnosis"] = {
                    "source": "user", "user_id": user_id, "answers": example["answers"],
                    "prob": example["answers_prob"], "record_prob": example["record_prob"],
                    "answered": answered, "warnings": warnings,
                }
                st.switch_page("views/coach.py")
            st.page_link("views/diagnose.py", label="이 기준으로 진단하기")

if evidence.open:
    with evidence:
        val = core.load_val()
        threshold = st.session_state["threshold"]
        metrics = core.metrics_at(threshold)
        left, right = st.columns([1, 1.12], gap="medium")
        with left, st.container(key="kg-evidence-threshold"):
            with st.container(key="kg-report-hero"):
                st.metric("모델 기본 경고 기준", ui.pct(meta["threshold"]))
            st.write(f"현재 운영 기준은 {ui.pct(threshold)}예요. 검증 학습자 {len(val):,}명을 기준으로 계산했어요.")
            st.caption(meta.get("threshold_reason") or "기준 선정 이유는 팀 결과를 기다리고 있어요.")
            threshold_chart(val, threshold)
            st.caption(f"현재 기준에서 재현율은 {ui.pct(metrics['recall'])}, 정밀도는 {ui.pct(metrics['precision'])}예요."
                       + (" 경고 대상이 없어 정밀도를 계산할 수 없어요." if metrics["precision"] is None else ""))
        with right, st.container(key="kg-evidence-models"):
            st.subheader("후보 모델 비교", anchor=False)
            st.caption(f"현재 탑재 · {model_name(meta)}")
            comparison(meta)
            st.subheader("학습과 검증 성능 차이", anchor=False)
            splits = meta.get("train_val") or {}
            if splits.get("train") and splits.get("val"):
                values = [{"데이터": label, "AUC": score(splits[key].get("roc_auc")), "AP": score(splits[key].get("ap"))}
                          for key, label in (("train", "학습"), ("val", "검증"))]
                values.append({"데이터": "차이", "AUC": split_gap(splits, "roc_auc"), "AP": split_gap(splits, "ap")})
                ui.report_table(values, label="현재 모델의 학습셋과 검증셋 성능")
            else:
                st.info("학습·검증 지표는 팀 결과를 기다리고 있어요.")
            st.caption("자료 · Duolingo 공개 학습 기록 · CC BY-NC 4.0")

if inference.open:
    with inference:
        rows = ui.inference_cases()
        passed = sum(row["맞음 여부"] == "통과" for row in rows)
        run_at = datetime.now(ZoneInfo("Asia/Seoul"))
        with st.container(horizontal=True, vertical_alignment="center", key="kg-inference-summary"):
            with st.container(key="kg-report-hero", width="content"):
                st.metric("기대와 일치한 사례", f"{passed}/{len(rows)}")
            with st.container(width="stretch"):
                st.subheader("추론 실행 기록", anchor=False)
                st.write(f"{model_name(meta)} · 기본 기준 {ui.pct(meta['threshold'])}")
                st.caption(f"{run_at:%Y.%m.%d %H:%M:%S} 한국 시각 · 현재 모델과 입력 검사를 다시 실행한 결과예요.")
            with st.container(horizontal=True, width="content", gap="small"):
                st.button("다시 실행", key="operator_inference_run")
                with st.popover("실행 기록 내보내기"):
                    frame = pd.DataFrame(rows)
                    export = frame.assign(모델=model_name(meta), 실행시각=run_at.isoformat(timespec="seconds"),
                                          모델기준=meta["threshold"])
                    st.download_button("CSV 내려받기", export.to_csv(index=False).encode("utf-8-sig"),
                                       file_name=f"추론기록-{run_at:%Y%m%d-%H%M%S}.csv", mime="text/csv", on_click="ignore")
                    st.dataframe(frame, hide_index=True, alt="전체 입력과 결과를 선택해 복사할 수 있는 표예요.")
                with st.popover("개선 방향"):
                    steps = meta.get("next_steps") or ["팀 ML·DL 후보의 성능을 같은 검증셋에서 비교할 예정이에요."]
                    for step in ([steps] if isinstance(steps, str) else steps):
                        st.write(step)
        with st.container(key="kg-inference-table"):
            ui.report_table([{"사례": r["경우"], "입력 요약": r["입력 요약"], "기대 동작": r["기대 동작"],
                              "실제 결과": r["결과"], "판정": r["맞음 여부"]} for r in rows],
                            label="사례별 입력, 기대 동작, 실제 결과와 판정")

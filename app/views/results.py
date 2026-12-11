import streamlit as st

import core
from components import evidence_outcomes as evidence
from components.showcase_charts import inference_frame
from components.site import page_heading, pct, section


meta = core.load_meta()
test = meta["confusion"]["test"]
val = meta["confusion"]["val"]
tp, fn = test["tp"], test["fn"]
actual_churn = tp + fn
evidence.load_style()
page_heading("검증", "솔직하게 검증했어요", "시험 데이터로 성능을, 검증 데이터로 오류를 봤어요.")

section("시험 데이터에서 이렇게 나왔어요",
        f"이탈자 10명 중 {round(10 * tp / actual_churn)}명을 미리 찾아요 ({tp:,} / {actual_churn:,})")
evidence.kpi_strip(evidence.outcome_kpis(meta))
st.caption(f"시험 학습자 {test['n']:,}명 · 판정 기준 {meta['threshold']:.2f} · 모델 선택을 마친 뒤 한 번 평가했어요.")

section("맞힌 것과 틀린 것", f"이탈자 {actual_churn:,}명 중 {fn:,}명을 놓쳤어요.")
evidence.confusion_matrix(test)

segments = meta["error_by_active_days"]
early_fp = sum(r["fp"] for r in segments if r["segment"] in {"1일", "2일"})
late_fn = sum(r["fn"] for r in segments if r["segment"] in {"4~5일", "6~8일"})
section("틀리는 곳은 학습일에 따라 달라요",
        f"헛경보의 {pct(early_fp / val['fp'])}는 학습 1~2일, 놓친 이탈자의 "
        f"{pct(late_fn / val['fn'])}는 학습 4일 이상에서 나와요.")
evidence.errors_chart(segments)
st.caption(f"검증 학습자 {val['n']:,}명 기준이에요. 헛경보는 실제로 학습을 이어 간 사람에게 한 이탈 예측이에요.")

cases = inference_frame().rename(columns={"맞음 여부": "판정"})
cases["종류"] = cases["종류"].replace({"입력 오류": "형식 오류"})
passed = (cases["판정"] == "통과").sum()
section(f"입력 {len(cases)}가지로 앱을 시험했어요",
        f"모델과 입력 검사를 다시 실행한 결과예요. 기대한 동작과 일치한 사례는 {len(cases)}건 중 {passed}건이에요.")
for kind in ("예측", "보류", "형식 오류"):
    group = cases.loc[cases["종류"] == kind]
    with st.expander(f"{kind} {len(group)}건", expanded=True):
        st.table(group[["경우", "입력 요약", "기대 동작", "결과", "판정"]], hide_index=True,
                 alt=f"{kind} 사례의 입력, 기대 동작, 실제 결과와 판정")
with st.expander("추론 테스트 다시 실행하기"):
    st.write("앱 폴더에서 아래 명령을 실행하면 입력별 결과를 다시 볼 수 있어요.")
    st.code('python -c "import ui; print(*ui.inference_cases(), sep=chr(10))"', language="bash")

check = meta["answer_check"]
section("아직 남은 일", "알림 뒤 학습에 돌아오는지 확인하려면 알림을 보내는 집단과 보내지 않는 집단을 비교해야 해요.")
left, right = st.columns(2)
with left:
    st.subheader("한계")
    st.markdown(
        "1. 관측 기간과 학습 서비스가 한정돼 있어요.\n"
        f"2. 여섯 답으로 추정한 위험도는 실제 기록과 중앙값 {check['median_abs_diff'] * 100:.1f}%p 차이가 나요. "
        f"{check['n']:,}명 중 {check['flips']:,}명({pct(check['flips'] / check['n'])})은 판정도 달라졌어요.\n"
        "3. 이 데이터만으로 알림이 복귀에 미치는 효과를 확정하기는 어려워요."
    )
with right:
    st.subheader("다음 단계")
    st.markdown("\n".join(f"{i}. {step}" for i, step in enumerate(meta["next_steps"], 1)))
    st.caption("새 학습 기록의 분포와 성능 변화를 살펴 재학습 시점을 정해요.")

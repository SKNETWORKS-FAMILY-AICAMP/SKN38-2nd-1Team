import streamlit as st

import config
import core
from components import evidence_model as evidence
from components import showcase_charts
from components.evidence_data import FEATURE_GROUPS, FINAL_NOTEBOOK, PROJECT, plot, reading_style, window
from components.site import page_heading, pct, section


meta = core.load_meta()
model = meta["model"]
chosen = meta["threshold"]
sweep = showcase_charts.threshold_frame()
rows = evidence.comparison_models()
reading_style()
page_heading("모델", f"왜 이 모델, 왜 {chosen:.2f}일까요",
             f"검증 데이터로 모델 {len(rows)}개와 이탈 위험 판정 기준 {len(sweep)}개를 비교했어요.")

section(f"이탈 위험 판정 기준은 왜 {chosen:.2f}일까요", "놓치는 이탈자를 줄이는 쪽을 골랐어요.")
evidence.threshold_comparison(sweep, chosen)
st.caption(f"검증 {meta['confusion']['val']['n']:,}명의 예측 확률로 계산했어요. "
           f"확률이 {chosen:.2f} 이상이면 이탈 위험으로 판정해요. 헛경보는 실제로 유지한 사람을 이탈 위험으로 판정한 경우예요. "
           "저녁 알림은 이 판정에 연습한 날 수와 마지막 연습 후 경과 시간을 함께 반영해 정해요.")

best = sweep.loc[sweep["F1"].idxmax()]
section(f"이탈 위험 판정 기준 {len(sweep)}개를 모두 비교했어요",
        f"{best['기준']:.2f}에서 F1이 가장 높았고, 그때 재현율은 {pct(best['재현율'])}였어요.")
plot(evidence.threshold_chart(sweep, chosen), 295, "이탈 위험 판정 기준별 F1, 재현율, 정밀도와 선택 기준·기본값의 위치")
no_positive = sweep.loc[sweep["정밀도"].isna(), "기준"]
st.caption(f"검증 예측값을 {sweep['기준'].min():.2f}부터 {sweep['기준'].max():.2f}까지 0.01 간격으로 살폈어요. "
           f"두 점은 선택 기준 {chosen:.2f}와 기본값 0.50이에요. "
           f"기준이 {no_positive.min():.2f} 이상이면 이탈 위험으로 판정된 사람이 0명이어서 정밀도를 계산할 수 없어요.")

selected = rows.loc[rows["모델"].str.startswith(model["name"])].iloc[0]
neural = rows.loc[rows["모델"].str.startswith("MLP")].iloc[0]
highest = rows.loc[rows["F1"].idxmax()]
baseline = meta["baseline"]["val"]["f1"]
section("ML 파트와 DL 파트를 같은 규칙으로 비교했어요",
        f"{highest['모델']}의 검증 F1이 {highest['F1']:.4f}로 가장 높았어요. "
        f"최고점과 0.01 이내인 후보 중 재현율이 높은 {model['name']}을 골랐어요.")
st.markdown(f"**신경망(MLP) {neural['F1']:.4f} vs 최종 GB {selected['F1']:.4f} · "
            f"재현율 {pct(neural['재현율'])} vs {pct(selected['재현율'])}**")
evidence.model_bars(rows, baseline, model["name"])
st.caption(f"막대는 0에서 시작해요. 점선은 모두 이탈로 예측한 기준선 {baseline:.4f}예요. "
           "DL 파트는 부스팅과 신경망을 맡았고, 신경망 후보는 MLP예요.")
st.markdown("Decision Tree와 KNN은 과적합으로 선정 대상에서 제외했어요. "
            "판정 기준 0.50인 모델은 이탈 위험 판정 기준을 따로 탐색하지 않았어요. "
            f"[팀의 모델 비교표]({PROJECT}/README.md#모델-비교) · [모델 선정 규칙]({PROJECT}/docs/modeling_rules.md)")

curve = meta["learning_curve"]
train_loss, val_loss = curve["train_logloss"][-1], curve["val_logloss"][-1]
section(f"나무 {curve['n_trees'][-1]}그루까지 어떻게 배웠을까요",
        f"마지막 학습 손실은 {train_loss:.4f}, 검증 손실은 {val_loss:.4f}였어요. 두 값의 차이는 {val_loss - train_loss:.4f}예요.")
plot(evidence.loss_chart(curve), 255, "최종 Gradient Boosting의 누적 나무 수에 따른 학습 손실과 검증 손실")
tuning = showcase_charts.facts()["notebook"]
st.caption("저장된 최종 모델에서 나무를 한 그루씩 늘려 얻은 학습·검증 로그 손실이에요. "
           "손실은 작을수록 좋고, 차이가 보이도록 세로축을 확대했어요.")
st.markdown(f"MLP는 검증 손실이 가장 낮았던 {tuning['mlp_es_best_epoch']['value']}번째 학습 결과를 남겼어요. "
            f"XGBoost는 트리 깊이를 3으로 줄였을 때 학습·검증 F1 차이가 "
            f"{tuning['xgb_default_gap']['value']:.4f}에서 {tuning['xgb_depth3_gap']['value']:.4f}로 줄었어요. "
            f"LightGBM은 Optuna로 {tuning['optuna_trials']['value']}가지 설정을 비교했어요.")

section("모델 카드", "같은 모델을 확인할 수 있도록 학습 설정과 파일 지문을 남겼어요.")
train_val, params = meta["train_val"], model["params"]
first, reference, end = window()
group_names = " · ".join(f"{name} {len(features)}개" for name, features in FEATURE_GROUPS.items())
card = [
    ("모델 / 이탈 위험 판정 기준", f"{model['name']} / {chosen:.2f}"),
    ("ROC-AUC", f"학습 {train_val['train']['roc_auc']:.4f} / 검증 {train_val['val']['roc_auc']:.4f} / "
                f"시험 {meta['test']['roc_auc']:.4f}"),
    ("학습 설정", f"학습률 {params['learning_rate']} · 트리 최대 깊이 {params['max_depth']} · "
                 f"잎 하나의 최소 학습자 {params['min_samples_leaf']}명"),
    ("나무와 표본", f"나무 {params['n_estimators']}그루 · 표본 추출 비율 {params['subsample']} · 난수 시드 {params['random_state']}"),
    ("관찰 기간", f"{first:%Y-%m-%d %H:%M}부터 {reference:%Y-%m-%d %H:%M} KST까지의 학습 기록"),
    ("이탈 판정", f"예측 시점 이후 {round((end - reference).total_seconds() / 3600)}시간 동안 연습 기록이 없으면 이탈"),
    (f"모델 입력 {len(meta['features']) + 1}가지", group_names),
]
st.table([{"항목": label, "내용": value} for label, value in card], hide_index=True, alt="최종 모델 학습 설정과 데이터 기간")
st.caption(f"모델 파일 [{config.MODEL_FILE.name}]({PROJECT}/models/{config.MODEL_FILE.name}) · "
           f"SHA-256 `{evidence.model_digest()}` · [최종 모델 노트북]({FINAL_NOTEBOOK})")
st.page_link("views/data.py", label="이 모델이 배운 데이터 보기 →")

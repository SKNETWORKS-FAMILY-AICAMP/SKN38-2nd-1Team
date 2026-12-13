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
page_heading("모델", f"모델 선정과 분류 임계값 {chosen:.2f}",
             f"검증 세트 기준 모델 {len(rows)}개 · 이탈 위험 분류 임계값 {len(sweep)}개 비교")

section(f"이탈 위험 분류 임계값 {chosen:.2f}", "놓치는 이탈자 수를 줄이기 위한 기준")
evidence.threshold_comparison(sweep, chosen)
st.caption(f"검증 세트 {meta['confusion']['val']['n']:,}명의 예측 확률 기준. "
           f"{chosen:.2f} 이상은 이탈 위험으로 판정. 헛경보는 실제 유지 학습자를 이탈 위험으로 판정한 경우. "
           "저녁 알림은 이탈 위험 판정, 연습한 날 수, 마지막 연습 후 경과 시간을 반영")

best = sweep.loc[sweep["F1"].idxmax()]
section(f"이탈 위험 분류 임계값 {len(sweep)}개 비교",
        f"F1이 가장 높은 임계값 {best['기준']:.2f} · 해당 기준의 재현율 {pct(best['재현율'])}")
plot(evidence.threshold_chart(sweep, chosen), 295, "이탈 위험 분류 임계값별 F1, 재현율, 정밀도와 선택 기준·기본값의 위치")
no_positive = sweep.loc[sweep["정밀도"].isna(), "기준"]
st.caption(f"검증 세트의 분류 임계값 {sweep['기준'].min():.2f}~{sweep['기준'].max():.2f} · 간격 0.01. "
           f"두 점은 선택 기준 {chosen:.2f} · 기본값 0.50. "
           f"{no_positive.min():.2f} 이상은 이탈 위험 판정 0명으로 정밀도 미정의")

selected = rows.loc[rows["모델"].str.startswith(model["name"])].iloc[0]
neural = rows.loc[rows["모델"].str.startswith("MLP")].iloc[0]
highest = rows.loc[rows["F1"].idxmax()]
baseline = meta["baseline"]["val"]["f1"]
section(f"모델 {len(rows)}종 비교",
        f"검증 세트 F1 최고점은 {highest['모델']} {highest['F1']:.4f}. "
        f"최고점과 차이가 0.01 이내인 후보 중 재현율이 높은 {model['name']} 선정")
st.markdown(f"**신경망(MLP) {neural['F1']:.4f} vs 최종 GB {selected['F1']:.4f} · "
            f"재현율 {pct(neural['재현율'])} vs {pct(selected['재현율'])}**")
evidence.model_bars(rows, baseline, model["name"])
st.caption(f"막대 시작값 0 · 점선은 모두 이탈로 예측한 베이스라인 F1 {baseline:.4f}")
st.markdown("Decision Tree와 KNN은 과적합으로 선정 대상에서 제외. "
            "임계값 0.50인 모델은 별도 임계값 탐색 생략. "
            f"[팀의 모델 비교표]({PROJECT}/README.md#모델-성능-비교) · [모델 선정 규칙]({PROJECT}/docs/modeling_rules.md)")

curve = meta["learning_curve"]
train_loss, val_loss = curve["train_logloss"][-1], curve["val_logloss"][-1]
section(f"학습 곡선 (트리 {curve['n_trees'][-1]}개)",
        f"최종 학습 손실 {train_loss:.4f} · 검증 손실 {val_loss:.4f} · 차이 {val_loss - train_loss:.4f}")
plot(evidence.loss_chart(curve), 255, "최종 Gradient Boosting의 트리 개수에 따른 학습 손실과 검증 손실")
tuning = showcase_charts.facts()["notebook"]
st.caption("최종 모델의 트리를 1개씩 늘리며 측정한 학습·검증 로그 손실. "
           "낮은 손실이 더 좋은 성능을 의미. 학습·검증 차이를 보기 위해 세로축 확대")
st.html(f'<dl class="ev-tuning"><div><dt>MLP</dt><dd>검증 손실이 가장 낮은 '
        f'학습 횟수 {tuning["mlp_es_best_epoch"]["value"]}회의 가중치 채택</dd></div>'
        f'<div><dt>XGBoost</dt><dd>트리 깊이 3으로 축소 · 학습과 검증의 F1 차이 '
        f'{tuning["xgb_default_gap"]["value"]:.4f}에서 {tuning["xgb_depth3_gap"]["value"]:.4f}까지 감소</dd></div>'
        f'<div><dt>LightGBM</dt><dd>{tuning["optuna_trials"]["value"]}가지 하이퍼파라미터 조합 비교</dd></div></dl>')

section("모델 카드", "모델 식별 정보 · 하이퍼파라미터와 파일 해시")
train_val, params = meta["train_val"], model["params"]
first, reference, end = window()
group_names = " · ".join(f"{name} {len(features)}개" for name, features in FEATURE_GROUPS.items())
card = [
    ("모델 / 이탈 위험 분류 임계값", f"{model['name']} / {chosen:.2f}"),
    ("ROC-AUC", f"학습 세트 {train_val['train']['roc_auc']:.4f} / 검증 세트 {train_val['val']['roc_auc']:.4f} / "
                f"테스트 세트 {meta['test']['roc_auc']:.4f}"),
    ("학습 하이퍼파라미터", f"학습률 {params['learning_rate']} · 최대 깊이 {params['max_depth']} · "
                 f"리프 노드 최소 샘플 수 {params['min_samples_leaf']}"),
    ("트리와 샘플링", f"트리 개수 {params['n_estimators']} · 서브샘플 비율 {params['subsample']} · 랜덤 시드 {params['random_state']}"),
    ("관찰 기간", f"{first:%Y-%m-%d %H:%M}부터 {reference:%Y-%m-%d %H:%M} UTC까지의 학습 기록"),
    ("이탈 판정", f"예측 시점 이후 {round((end - reference).total_seconds() / 3600)}시간 동안 연습 기록이 없으면 이탈"),
    (f"입력 피처 {len(meta['features']) + 1}개", group_names),
]
st.table([{"항목": label, "내용": value} for label, value in card], hide_index=True, alt="최종 모델 하이퍼파라미터와 데이터 기간")
st.caption(f"모델 파일 [{config.MODEL_FILE.name}]({PROJECT}/models/{config.MODEL_FILE.name}) · "
           f"SHA-256 `{evidence.model_digest()}` · [최종 모델 노트북]({FINAL_NOTEBOOK})")

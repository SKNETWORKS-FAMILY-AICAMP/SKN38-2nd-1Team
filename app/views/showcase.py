"""한 장 페이지. 왼쪽은 분석 문서(12 섹션, CRISP-DM 순서), 오른쪽은 킵고 앱(스크롤해도 고정).

섹션을 고칠 땐 sections() 의 해당 항목만 바꾸면 돼요. 모든 섹션이 같은 모양이에요.
  phase  CRISP-DM 단계 · title  제목 · take  한 줄 결론(60자 안) · figure  그림 하나(캡션은 "출처:" 또는 "재계산:")
  facts  사실 타일 최대 3개 · basis  근거(노트북 셀 · 스크립트) · note  회색 주의 한 줄 · pending  아직 정해지지 않은 것
숫자는 components/showcase_charts.py 가 읽는 원본(facts.json · chart_facts.json · meta.json · 검증셋 예측)에서만 가져와요.
"""
from html import escape

import pandas as pd
import streamlit as st

import config
import core
from components import showcase_charts as sc
from components.home import phone_column
from components.reminder import LIGHT_MAX_DAYS, PREVENT_MIN_DAYS, PREVENT_MIN_HOURS

FIGURES = sc.ROOT / "assets" / "showcase"
PHASES = ("비즈니스 이해", "데이터 이해", "데이터 준비", "모델링", "평가", "배포")
# 근거에는 노트북 셀과 앱 · 팀 레포에 들어 있는 파일만 적어요. 원본 기록 재계산 값은 facts.json 에 모여 있어요
FACTS_FILE = "assets/showcase/facts.json"
FACTS_SRC = f"{FACTS_FILE} (원본 기록 재계산)"


def n(value):
    return f"{value:,}"


def pct(rate, digits=2):
    return f"{rate * 100:.{digits}f}%"


def sections():
    f, charts, meta = sc.facts(), sc.chart_facts(), core.load_meta()
    fun, eda, nb = f["funnel"], f["eda"], {k: v["value"] for k, v in f["notebook"].items()}
    t, labels, gain = meta["threshold"], core.FEATURE_LABELS, charts["gain"]["rows"]
    days = (pd.Timestamp(fun["last_utc"]) - pd.Timestamp(fun["ref_utc"])).days  # 정답을 보는 기간(예측 시점 뒤)
    hours = config.INPUT_DAYS * 24  # 대상: 예측 시점 직전 이 시간 안에 연습한 학습자
    by_day = eda["by_active_days"]
    rows = {r["model"]: r for r in charts["selection"]["rows"]}
    best = rows[charts["selection"]["chosen"]]
    curve = sc.threshold_frame()
    chosen, lo, hi = sc.best_band(curve)
    now, half = core.metrics_at(t), core.metrics_at(0.5)
    tn = now["n"] - now["n_churn"] - now["false_alarm"]
    cases = sc.inference_frame()
    kinds = cases["종류"].value_counts()
    passed = int((cases["맞음 여부"] == "통과").sum())
    check = meta["answer_check"]
    split = nb["split"]
    ref = pd.Timestamp(fun["ref_utc"]).strftime("%Y-%m-%d %H:%M UTC")
    top_precision = max(rows.values(), key=lambda r: r["val_precision"])
    flagged = now["caught"] + now["false_alarm"]  # 기준 이상 = 짧은 복습 + 맞춤 코칭
    lv = sc.alert_levels(t)
    four = {c: st.column_config.NumberColumn(format="%.4f") for c in ("F1", "재현율", "정밀도", "ROC-AUC")}
    dummy = charts["model_comparison"]["baseline"]["rows"][0]
    definitions = f["features"]["definitions"]
    columns = pd.DataFrame([(k, labels[k], v) for k, v in definitions.items()]
                           + [("gap_missing", f["features"]["gap_missing"]["label"], f["features"]["gap_missing"]["definition"])],
                           columns=["열", "이름", "뜻"])
    return [
        {"phase": "비즈니스 이해", "title": "비즈니스 문제와 CRISP-DM",
         "take": f"다음 {days}일 안에 연습을 멈출 학습자를 미리 찾아, 그날 저녁 짧은 복습을 먼저 권해요.",
         "chips": True,
         "facts": [("왜", "언어 학습 앱은 학습을 이어 가야 유지돼요. 그만두기 전엔 연습이 줄고 연속 기록이 끊기곤 해요"),
                   ("이탈 정의", f"예측 시점({ref}) 뒤 {days}일, 데이터의 마지막 {days}일 동안 기록 없음. "
                                f"앞서 {days}일 쉰 학습자는 {pct(fun['excluded_not_back_share'])}가 이 {days}일에도 안 왔어요"),
                   ("대상", f"직전 {hours}시간 안에 연습한 {n(fun['cohort_learners'])}명")],
         "basis": f"팀 README 프로젝트 소개 · 01_data_preprocessing 셀 4 · {FACTS_SRC} · 데이터 Duolingo 학습 기록 (CC BY-NC 4.0)"},
        {"phase": "데이터 이해", "title": "데이터 이해",
         "take": "정답률은 거의 같고, 얼마나 자주 · 최근에 연습했는지가 달라요.",
         "figure": {"table": pd.DataFrame([(labels[r["feature"]] + (" (시간)" if r["feature"] == "hours_since_last" else ""),
                                             f"{r['retained']:g}", f"{r['churned']:g}") for r in eda["medians"]],
                                           columns=["변수", "유지", "이탈"]),
                    "caption": f"재계산: 학습셋 {n(eda['train_n'])}명 중앙값 · {FACTS_FILE}"},
         "facts": [("표 · 전체", f"{n(fun['table_shape'][0])}명 × {fun['table_shape'][1]}열"),
                   ("타깃 churn · 전체", f"이탈 {n(fun['churn_1'])}명 · 유지 {n(fun['churn_0'])}명, 이탈률 {pct(fun['churn_rate'])}"),
                   ("입력", f"변수 {len(definitions)}개 + 빈 값 표시 1개")],
         "expander": ("변수 18개 뜻", columns, f"REF = 예측 시점, age = REF - 기록 시각(초). 출처: 전처리 계획의 피처 표 ({FACTS_FILE}에 옮겨 둠)"),
         "basis": f"01_data_preprocessing 셀 4, 10 · {FACTS_SRC}"},
        {"phase": "데이터 이해", "title": "EDA",
         "take": f"연습한 날이 하루뿐이면 {pct(by_day[0]['churn_rate'], 1)}가 떠났고, "
                 f"{by_day[-1]['n_active_days']}일 모두 연습하면 {pct(by_day[-1]['churn_rate'], 1)}만 떠났어요.",
         "figure": {"chart": sc.active_days_chart(by_day, eda["train_churn_rate"]), "alt": "연습한 날 수별 이탈률 막대그래프",
                    "caption": f"재계산: 학습셋 {n(eda['train_n'])}명 · 연습한 날 수별 이탈률 · {FACTS_FILE}"},
         "facts": [("빈 값 · 전체", f"session_gap_hours 한 열뿐. 연습이 한 번이라 간격이 없는 {n(fun['single_session_learners'])}명"),
                   ("연습 한 번뿐 · 학습셋", f"{n(eda['single_session']['learners'])}명, 이탈률 {pct(eda['single_session']['churn_rate'])}"),
                   ("치우침 · 학습셋", f"hist_seen_max 왜도 {nb['hist_seen_max_skew']}, 최댓값 {n(nb['hist_seen_max_max'])}")],
         "basis": f"01_data_preprocessing 셀 4, 13 · {FACTS_SRC}"},
        {"phase": "데이터 준비", "title": "결측치·이상치 처리",
         "take": "큰 값은 소수 학습자의 학습량이라 지우지 않고, LR · MLP에만 log1p를 썼어요.",
         "figure": {"image": "01_data_preprocessing__c16__1.png", "caption": "출처: 01_data_preprocessing 셀 16 · 학습셋 · log1p 변환 전후 분포"},
         "facts": [("지운 행", f"완전히 같은 {fun['duplicate_rows_removed']}행 ({n(fun['raw_rows'])} → {n(fun['clean_rows'])}행)"),
                   ("빈 값 처리 · 학습셋", f"중앙값 {nb['gap_fill_hours']}시간으로 채우고 gap_missing 표시. 중앙값만 넣으면 한 번만 연습한 "
                                         f"학습자(이탈률 {pct(eda['single_session']['churn_rate'])})가 연달아 연습한 것처럼 읽혀요"),
                   (f"뺀 학습자 · 전체 {n(fun['raw_learners'])}명 중", f"{n(fun['excluded_learners'])}명: 예측 시점 뒤 기록만 있는 "
                    f"{n(fun['post_only_learners'])}명 + 직전 {hours}시간 연습 없는 {n(fun['excluded_inactive_96h'])}명 "
                    f"(그중 {pct(fun['excluded_not_back_share'])}는 뒤 {days}일에도 안 옴)")],
         "basis": f"01_data_preprocessing 셀 9, 10, 14, 15, 16 · {FACTS_SRC} · team_model.py (서비스 모델은 중앙값 채우기만, log1p 없음)"},
        {"phase": "데이터 준비", "title": "피처 엔지니어링",
         "take": f"기록 행을 학습자 한 명의 변수 {len(meta['features'])}개로 묶었고, {gain[0]['label']}가 가장 크게 쓰였어요.",
         "figure": {"chart": sc.gain_chart(sc.gain_frame()), "alt": "변수 중요도(gain 비율) 위 8개 막대그래프",
                    "caption": f"재계산: {charts['gain']['model']} 나무 {charts['gain']['n_trees']}그루 · 분할 이득(gain) 비율 위 8개 · models/churn_model.joblib"},
         "facts": [("만든 예 · 연습한 날 수", "예측 시점에서 거꾸로 센 24시간 칸 중 기록이 있는 칸 수 (달력 날짜 아님)"),
                   ("1위", f"{gain[0]['label']} {gain[0]['display_percent']}%"),
                   ("변환", f"LR · MLP만 log1p {nb['log1p_columns']}개 + 표준화, 학습셋 기준")],
         "basis": f"{FACTS_FILE} (피처 정의) · models/meta.json · chart_facts.json (gain) · 01_data_preprocessing 셀 16, 19"},
        {"phase": "데이터 준비", "title": "누수 없는 분할",
         "take": "한 학습자는 한 세트에만 있고, 채우기 · 변환 · 표준화 기준은 학습셋에서만 계산했어요.",
         "facts": [("분할 · 학습자", f"학습 {n(split['train'][0])} · 검증 {n(split['val'][0])} · 테스트 {n(split['test'][0])}명, "
                                f"층화로 세 곳 모두 이탈률 {pct(split['test'][1])}, seed {charts['team_split']['seed']}"),
                   ("시간", f"변수는 예측 시점 전 {n(fun['pre_rows'])}행에서만, 정답은 그 뒤 {days}일 {n(fun['post_rows'])}행에서만"),
                   ("테스트셋", "최종 모델이 정해진 뒤 한 번만")],
         "note": "검증셋을 튜닝과 기준 선택에 같이 써서 검증 점수가 조금 높게 나왔을 수 있어요.",
         "basis": f"01_data_preprocessing 셀 7 · {FACTS_SRC} · docs/modeling_rules.md §5 · 06_threshold_selection 셀 14"},
        {"phase": "모델링", "title": "평가 지표 선정",
         "take": f"모두 이탈로 찍어도 F1이 {dummy['val_f1']:.4f}이라, 재현율 · 정밀도 · ROC-AUC를 같이 봤어요.",
         "figure": {"chart": sc.threshold_chart(curve, chosen, (lo, hi)), "alt": "경고 기준에 따른 F1 · 재현율 · 정밀도 선그래프",
                    "caption": f"재계산: 검증셋 {n(now['n'])}명 · 기준 0.05~0.95를 0.01씩 · models/val_predictions.csv"},
         "facts": [("주 지표", "이탈 F1. 재현율도 함께 봐요: 놓친 이탈자는 알림을 못 받지만, 잘못 잡은 유지자는 알림을 한 번 더 받을 뿐이에요"),
                   ("기준선 · 모두 이탈", f"F1 {dummy['val_f1']:.4f} · ROC-AUC {dummy['val_roc_auc']:.4f}. "
                                        f"앱 모델은 {best['val_f1']:.4f} · {best['val_roc_auc']:.4f}"),
                   ("기준 고르기", f"0.05~0.95를 0.01씩, F1 최대 {chosen:g}")],
         "basis": "docs/modeling_rules.md §2, §4 · lgbm_hyperparameter_tuning 셀 11 · 06_threshold_selection 셀 8, 13"},
        {"phase": "모델링", "title": "하이퍼파라미터 튜닝",
         "take": f"검증 손실이 {nb['mlp_es_epochs_run'] - nb['mlp_es_best_epoch']}번 연속 나아지지 않으면 멈추고, "
                 f"마지막으로 나아진 epoch {nb['mlp_es_best_epoch']}로 되돌렸어요.",
         "figure": {"image": "03_mlp_regularization__c8__1.png", "caption": "출처: 03_mlp_regularization 셀 8 · EarlyStopping 동작 (64-32)"},
         "facts": [("조기 종료 · MLP 64-32", f"검증 손실 60 epoch 끝까지 {nb['mlp_60_val_loss']:.4f} → 조기 종료 {nb['mlp_es_val_loss']:.4f}, "
                                          f"{nb['mlp_es_epochs_run']} epoch에서 멈춤"),
                   ("부스팅 · XGBoost", f"학습-검증 F1 차이 {nb['xgb_default_gap']:.4f} → {nb['xgb_depth3_gap']:.4f} (깊이 3)"),
                   (f"Optuna · LightGBM {nb['optuna_trials']}회", f"검증 logloss {nb['leaves7_logloss']:.4f} → {nb['optuna_logloss']:.4f} "
                    f"(trial {nb['optuna_best_trial']}): " + " · ".join(f"{k} {v:g}" for k, v in nb["optuna_best_params"].items())
                    + f", 나무 {nb['optuna_trees']}그루")],
         "basis": "03_mlp_regularization 셀 6, 8 · 04_xgboost_lightgbm 셀 13 · 05_lightgbm_tuning 셀 6, 10"},
        {"phase": "평가", "title": "최종 모델 선정",
         "take": f"세 후보 F1이 0.01 안이라, 재현율이 가장 높은 {best['model']}를 골랐어요.",
         "figure": {"table": pd.DataFrame([{"모델": r["model"], "기준": r["threshold"], "F1": r["val_f1"], "재현율": r["val_recall"],
                                            "정밀도": r["val_precision"], "ROC-AUC": r["val_roc_auc"], "놓친 이탈 FN": r["fn"]}
                                           for r in rows.values()]),
                    "config": {**four, "기준": st.column_config.NumberColumn(format="%.2f")},
                    "caption": "출처: 06_threshold_selection 셀 13 · DL·부스팅 파트 후보 (검증셋)"},
         "facts": [("성능", f"F1 {best['val_f1']:.4f} · 재현율 {best['val_recall']:.4f} · 정밀도 {best['val_precision']:.4f}"
                    + ("" if top_precision is best else f". 정밀도 1위는 {top_precision['model']} ({top_precision['val_precision']:.4f})")),
                   ("해석", "LightGBM 두 후보는 gain으로 변수 중요도를 바로 봐요. MLP는 따로 계산해야 해요"),
                   ("서비스", f"LightGBM은 빈 값 채우기만 하면 되고, MLP는 log1p · 표준화가 더 붙어요. "
                             f"앱 모델은 나무 {charts['gain']['n_trees']}그루, 기준 {t:g}")],
         "basis": "06_threshold_selection 셀 13 · 01_data_preprocessing 셀 16, 19 · team_model.py · 05_lightgbm_tuning 셀 10 · models/meta.json",
         "pending": "ML과 DL 최종 선택 · 테스트 점수 · SVM"},
        {"phase": "배포", "title": "비즈니스 활용",
         "take": f"기준을 0.5에서 {t:g}로 낮춰 놓친 이탈자 {n(half['missed'] - now['missed'])}명을 줄이고, "
                 f"잘못 잡은 유지자 {n(now['false_alarm'] - half['false_alarm'])}명은 감수했어요.",
         "figure": {"image": "06_threshold_selection__c15__1.png",
                    "caption": f"출처: 06_threshold_selection 셀 15 · 기준 0.5와 {t:g}의 혼동행렬 (검증셋)"},
         "facts": [(f"기준 {t:g} · 검증셋 {n(now['n'])}명",
                    f"TP {n(now['caught'])} · FN {n(now['missed'])} · FP {n(now['false_alarm'])} · TN {n(tn)}"),
                   ("알림 4단계", f"기준 {t:g} 이상 {n(flagged)}명({pct(flagged / now['n'], 1)}) 중 학습 {LIGHT_MAX_DAYS}일 이하 "
                                 f"{n(lv.get('light', 0))}명은 짧은 복습, 나머지 {n(lv.get('coach', 0))}명은 맞춤 코칭. "
                                 f"기준 아래여도 {PREVENT_MIN_DAYS}일 이상 학습하고 {PREVENT_MIN_HOURS}시간 넘게 쉰 "
                                 f"{n(lv.get('prevent', 0))}명은 예방 알림, {n(lv.get('none', 0))}명은 알림 없음"),
                   ("효과", "알림이 이탈을 줄이는지는 아직 실험 전")],
         "basis": "models/val_predictions.csv (core.metrics_at) · 06_threshold_selection 셀 15 · components/reminder.py (push_reminder, 알림 4단계)"},
        {"phase": "배포", "title": "모델 추론 테스트",
         "take": (f"앱 추론 테스트 {len(cases)}건이 모두 통과했어요." if passed == len(cases)
                  else f"앱 추론 테스트 {len(cases)}건 중 {passed}건만 통과했어요.") + " 휴대폰에서 직접 답하면 같은 모델이 바로 예측해요.",
         "figure": {"table": cases[["경우", "결과", "맞음 여부"]],
                    "caption": f"재계산: 지금 모델로 다시 실행한 앱 추론 테스트 {len(cases)}건 · ui.inference_cases()"},
         "facts": [("결과", " · ".join(f"{k} {int(kinds.get(k, 0))}" for k in ("예측", "보류", "입력 오류"))),
                   ("6문항 입력 오차", f"확률 차이 중앙값 {check['median_abs_diff'] * 100:.2f}%p, 검증셋 {n(check['n'])}명 중 "
                                     f"{n(check['flips'])}명 ({pct(check['flips'] / check['n'], 1)}) 판정 바뀜"),
                   ("기준", f"이탈 확률 {t:g} 이상이면 위험")],
         "basis": "ui.inference_cases() · models/meta.json (answer_check)"},
        {"phase": "배포", "title": "결과 정리와 개선 방향",
         "take": f"검증 F1 {best['val_f1']}까지 왔고, 테스트셋은 최종 모델이 정해진 뒤 한 번만 봐요.",
         "facts": [("다음 1", f"6문항 입력으로 검증셋 {n(check['n'])}명 중 {n(check['flips'])}명({pct(check['flips'] / check['n'], 1)}) "
                              "판정이 바뀌어, 질문 다듬기"),
                   ("다음 2", "저녁 알림이 이탈을 줄이는지 A/B 실험으로 확인하기"),
                   ("다음 3", f"부스팅 ROC-AUC가 {nb['boosting_auc_min']}~{nb['boosting_auc_max']}에 머물러, 정보가 더 많은 피처 찾기")],
         "basis": "models/meta.json (answer_check) · docs/modeling_rules.md §5 · 04_xgboost_lightgbm 셀 13 · 05_lightgbm_tuning 셀 10, 12",
         "pending": "최종 모델 · 테스트 점수"},
    ]


def chips(items):
    """CRISP-DM 단계 줄. 단계마다 첫 섹션으로 가는 링크라 목차도 돼요."""
    first = {}
    for i, s in enumerate(items, 1):
        first.setdefault(s["phase"], i)
    links = "".join(f'<a href="#sec-{first[p]}">{escape(p)}</a>' for p in PHASES)
    return f'<nav class="sc-chips" aria-label="CRISP-DM 단계">{links}</nav>'


def draw(figure):
    if "image" in figure:
        st.image(str(FIGURES / figure["image"]), caption=figure["caption"], width="stretch")
        return
    if "table" in figure:
        st.dataframe(figure["table"], hide_index=True, width="stretch", height="content", column_config=figure.get("config"))
    else:
        st.altair_chart(figure["chart"], width="stretch", theme="streamlit", alt=figure["alt"])
    st.html(f'<p class="sc-cap">{escape(figure["caption"])}</p>')


def section(i, s, items):
    with st.container(key=f"sc-sec-{i}"):
        st.html(f'<p class="sc-phase">{escape(s["phase"])}</p>')
        st.header(f"{i}. {s['title']}", anchor=f"sec-{i}")
        st.html(f'<p class="sc-take">{escape(s["take"])}</p>')
        if s.get("chips"):
            st.html(chips(items))
        if "figure" in s:
            draw(s["figure"])
        # SUIT 의 → 는 > 처럼 보여서(비교 기호로 읽힘) 화살표만 시스템 글꼴로 그려요
        arrow = lambda v: escape(v).replace("→", '<span class="sc-arrow">→</span>')
        tiles = "".join(f"<li><span>{escape(k)}</span><b>{arrow(v)}</b></li>" for k, v in s["facts"])
        st.html(f'<ul class="sc-facts">{tiles}</ul>')
        if "expander" in s:
            label, table, note = s["expander"]
            with st.expander(label):
                st.dataframe(table, hide_index=True, width="stretch")
                st.html(f'<p class="sc-cap">{escape(note)}</p>')
        lines = [f'<p class="sc-note">{escape(s["note"])}</p>'] if s.get("note") else []
        lines.append(f'<p class="sc-basis">근거 · {escape(s["basis"])}</p>')
        if s.get("pending"):
            lines.append(f'<p class="sc-pending">아직 정해지지 않음: {escape(s["pending"])}</p>')
        st.html("".join(lines))


with st.container(horizontal=True, key="sc-main"):
    with st.container(key="sc-doc"):
        items = sections()
        for i, s in enumerate(items, 1):
            section(i, s, items)
    with st.container(key="sc-phone", width="content"):
        phone_column()

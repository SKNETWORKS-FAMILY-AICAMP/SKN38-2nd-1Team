"""한 장 페이지. 왼쪽은 분석 문서(12 섹션, CRISP-DM 순서), 오른쪽은 킵고 앱(스크롤해도 고정).

섹션을 고칠 땐 sections() 의 해당 항목만 바꾸면 돼요.
  title  제목 · take  한 줄 결론 · figure  그림 하나(없으면 생략) · facts  짧은 사실 최대 3개
  later  아직 비어 있는 부분 이름 · pending  아직 정해지지 않은 것
숫자는 models/meta.json · chart_facts.json · story_facts.json · models/val_predictions.csv 에서만 가져와요.
"""
import json
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import core
from components.home import home_phone, stage_phone_payload
from components.stage import fact_text, stage_data, story_uid

ROOT = Path(__file__).resolve().parent.parent
FIGURES = ROOT / "assets" / "showcase"
FILL_LATER = "팀 노트북 결과로 채울 예정이에요"
PHONE_SCENE = 1  # 휴대폰 장면 번호. 0은 기울어진 첫 화면, 6은 잠금 화면, 7은 새벽 전환이라 보통 화면인 1을 써요
state = st.session_state


@st.cache_data
def _json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def _nb(name, cell, caption):
    """팀 노트북 그림. FIGURES 에 복사해 둔 PNG 를 쓰고 캡션에 노트북 이름과 셀 번호를 적어요."""
    return {"image": FIGURES / name, "caption": f"{caption} · 팀 노트북 {name.split('__')[0]} 셀 {cell}"}


def sections():
    story, charts, meta = _json("story_facts.json"), _json("chart_facts.json"), core.load_meta()
    data, label = story["data"], story["label"]
    split, rows = charts["team_split"], {r["model"]: r for r in charts["selection"]["rows"]}
    best = rows[charts["selection"]["chosen"]]
    gain = charts["gain"]["rows"]
    early, dummy = charts["model_comparison"]["mlp"]["rows"][0], charts["model_comparison"]["baseline"]["rows"][0]
    half, now = charts["selection"]["confusion"]  # 기준 0.5 와 최종 기준의 혼동행렬
    m = core.metrics_at(meta["threshold"])
    tn = m["n"] - m["n_churn"] - m["false_alarm"]
    t = meta["threshold"]
    return [
        {"title": "비즈니스 문제와 CRISP-DM",
         "take": "그만두기 전에 위험한 학습자를 찾아, 그날 저녁 먼저 말을 걸어요.",
         "facts": [("데이터 (CC BY-NC 4.0)", "Duolingo 학습 기록"),
                   ("이탈 기준", f"기준 시점 뒤 {fact_text(label['window_days'])} 동안 연습 없음"),
                   ("경고 기준", f"이탈 확률 {t:g} 이상")]},
        {"title": "데이터 이해",
         "take": "한 행은 한 학습자가 단어 하나를 연습한 기록이고, 학습자마다 이탈 여부를 붙였어요.",
         "figure": {"chart": "split", "rows": [("이탈", label["churn"]["value"]), ("유지", label["retained"]["value"])],
                    "caption": "이탈과 유지 학습자 수"},
         "facts": [("원본 기록", f"{fact_text(data['raw_records'])} · {fact_text(data['learners'])}"),
                   ("분석 학습자", fact_text(data["cohort"])), ("이탈 비율", fact_text(label["churn_share"]))],
         "later": "이탈과 유지 학습자의 변수별 차이"},
        {"title": "EDA",
         "take": "연습 기록은 0 근처에 몰려 있어서 log1p 로 펴서 봤어요.",
         "figure": _nb("01_data_preprocessing__c16__1.png", 16, "log1p 변환 전후 분포 (학습셋)"),
         "facts": [("그림 기준", f"학습셋 {split['train_n']:,}명")]},
        {"title": "결측치·이상치 처리",
         "take": "중복 기록을 지우고, 비어 있는 연습 간격은 gap_missing 표시 변수로 남겼어요.",
         "facts": [("중복 기록 제거", fact_text(data["removed_duplicates"])),
                   ("기준 시점 뒤 기록만 있는 학습자 제외", fact_text(data["after_only"])),
                   (f"{fact_text(data['active_window'])} 안에 연습이 없는 학습자 제외", fact_text(data["inactive_excluded"]))],
         "later": "이상치 처리"},
        {"title": "피처 엔지니어링",
         "take": f"{gain[0]['label']}가 이탈 예측에 가장 크게 쓰였어요.",
         "figure": {"chart": "gain", "rows": [(r["label"], r["gain_percent"]) for r in gain[:8]],
                    "caption": f"{charts['gain']['model']} · 학습셋 · 분할 손실 감소 비율(%) 위 8개"},
         "facts": [(f"{i + 1}위", f"{r['label']} {r['display_percent']}%") for i, r in enumerate(gain[:3])]},
        {"title": "누수 없는 분할",
         "take": f"user_id 단위로 나눠 같은 학습자가 두 쪽에 들어가지 않아요. (층화, seed {split['seed']})",
         "facts": [("학습", f"{split['train_n']:,}명"), ("검증", f"{split['val_n']:,}명"), ("시험", f"{split['test_n']:,}명")]},
        {"title": "평가 지표 선정",
         "take": "F1이 가장 높은 기준을 고르고, 비슷하면 재현율이 높은 모델을 골랐어요.",
         "figure": _nb("06_threshold_selection__c10__1.png", 10, "임계값에 따른 F1 · 재현율 · 정밀도 (검증)"),
         "facts": [("전원 이탈로 찍으면", f"F1 {dummy['val_f1']} · ROC-AUC {dummy['val_roc_auc']}"),
                   ("모델마다", "F1이 가장 높은 기준에서 비교"), ("F1 차이 0.01 안이면", "재현율이 높은 쪽")]},
        {"title": "하이퍼파라미터 튜닝",
         "take": "검증 손실이 가장 낮았던 때의 가중치를 되살리고, 그 뒤 학습은 멈췄어요.",
         "figure": _nb("03_mlp_regularization__c8__1.png", 8, "EarlyStopping 동작 (64-32)"),
         "facts": [("MLP 64-32", f"{early['best_epoch']}번째 복원 · {early['epochs_run']}번째 중단"),
                   ("LightGBM Optuna", f"나무 {charts['gain']['n_trees']}그루 · 잎 {charts['gain']['num_leaves']}개"),
                   ("임계값 탐색", "5%부터 95%까지 1%p 간격")]},
        {"title": "최종 모델 선정",
         "take": f"{best['model']}를 임계값 {t:g}로 골랐어요. 최종 확정은 ML 파트와 비교한 뒤예요.",
         "figure": {"chart": "table", "rows": [{"모델": r["model"], "임계값": r["threshold"], "검증 F1": r["val_f1"],
                                               "재현율": r["val_recall"], "정밀도": r["val_precision"],
                                               "ROC-AUC": r["val_roc_auc"]} for r in rows.values()]},
         "facts": [("성능", f"F1 {best['val_f1']} · 재현율 {best['val_recall']} · 정밀도 {best['val_precision']} · AUC {best['val_roc_auc']}"),
                   ("해석", f"{gain[0]['label']}가 가장 크게 쓰였어요 ({gain[0]['display_percent']}%)"),
                   ("서비스 적용", f"이탈 확률 {t:g} 이상이면 저녁 8시 알림 대상")],
         "pending": "ML과 DL 최종 선택 · 테스트 점수 · SVM"},
        {"title": "비즈니스 활용",
         "take": "학습 패턴과 이탈 위험에 따라 푸시 알림 세기를 다르게 보내는 아이디어예요. 로직은 팀원이 백엔드에서 만들고 있어요.",
         "figure": _nb("06_threshold_selection__c15__1.png", 15, f"기준 {half['threshold']}과 {now['threshold']}의 혼동행렬 (검증)"),
         "facts": [(f"혼동행렬 (검증, 기준 {t:g})", f"TP {m['caught']:,} · FN {m['missed']:,} · FP {m['false_alarm']:,} · TN {tn:,}"),
                   (f"기준 {half['threshold']}에서 {now['threshold']}로 낮추면",
                    f"놓친 이탈 {half['fn']:,}명에서 {now['fn']:,}명으로, 불필요한 경고 {half['fp']:,}명에서 {now['fp']:,}명으로")]},
        {"title": "모델 추론 테스트",
         "take": "오른쪽 휴대폰에서 학습 습관 점검을 눌러 직접 답해 보면 이탈 위험이 바로 나와요.",
         "facts": [("경고 기준", f"이탈 확률 {t:g} 이상")], "link": ("views/diagnose.py", "학습 습관 진단 열기")},
        {"title": "결과 정리와 개선 방향",
         "take": f"검증 F1은 {best['val_f1']}이고, 최종 모델과 테스트 점수는 아직 정해지지 않았어요.",
         "facts": [("검증 F1 최고", f"{best['model']} {best['val_f1']} (기준 {t:g})")] + [("다음 할 일", s) for s in meta["next_steps"]]},
    ]


def draw(figure):
    if "image" in figure:
        st.image(str(figure["image"]), caption=figure["caption"], width="stretch")
    elif figure["chart"] == "table":
        st.dataframe(pd.DataFrame(figure["rows"]), hide_index=True, width="stretch")
    else:  # 가로 막대 하나. 값은 이미 위에서 뽑아 둔 숫자만 써요
        df = pd.DataFrame(figure["rows"], columns=["이름", "값"])
        bars = alt.Chart(df).mark_bar(color="#1E9E48", size=22, cornerRadiusEnd=4).encode(
            y=alt.Y("이름:N", sort=None, title=None), x=alt.X("값:Q", title=None))
        st.altair_chart(bars.properties(height=40 * len(df) + 36), width="stretch")
        st.caption(figure["caption"])


def section(n, s):
    with st.container(key=f"sc-sec-{n}"):
        st.header(f"{n}. {s['title']}", anchor=f"sec-{n}")
        st.html(f'<p class="sc-take">{escape(s["take"])}</p>')
        if "figure" in s:
            draw(s["figure"])
        if s.get("facts"):
            items = "".join(f"<li><span>{escape(k)}</span><b>{escape(v)}</b></li>" for k, v in s["facts"])
            st.html(f'<ul class="sc-facts">{items}</ul>')
        if s.get("pending"):
            st.html(f'<p class="sc-note">아직 정해지지 않음: {escape(s["pending"])}</p>')
        if s.get("later"):
            st.html(f'<p class="sc-note">{escape(s["later"])}: {FILL_LATER}</p>')
        if s.get("link"):
            st.page_link(s["link"][0], label=s["link"][1])


uid = story_uid()
example = stage_data(uid)["example"]
threshold = core.load_meta()["threshold"]


def on_phone_diagnosis():
    """휴대폰이 끝까지 답한 점검만 받아요. 모양이 다르면 버려요."""
    submitted = state["_showcase_phone"].diagnosis
    if not isinstance(submitted, dict) or submitted.get("step") != 6 or not submitted.get("id"):
        return
    answers = submitted.get("answers")
    if not isinstance(answers, dict) or answers.keys() != example["answers"].keys():
        return
    try:
        core.features_from_answers(**answers)
    except (TypeError, ValueError):
        return
    state["showcase_diagnosis"] = submitted


with st.container(horizontal=True, key="sc-main"):
    with st.container(key="sc-doc"):
        for n, s in enumerate(sections(), 1):
            section(n, s)
    with st.container(key="sc-phone", width="content"):
        row = core.load_table().set_index("user_id").loc[uid]
        phone = stage_phone_payload(PHONE_SCENE, row, example, threshold, state.get("showcase_diagnosis"))
        home_phone(key="_showcase_phone", data=phone, on_diagnosis_change=on_phone_diagnosis)

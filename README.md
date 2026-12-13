# <img src="docs/images/keepgo-mascot.png" height="40" align="top" alt="킵고 마스코트" > 킵고 (Keep GO)

**포기하기 전에,  [![Keep GO](https://img.shields.io/badge/Keep_GO-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://keepgo.streamlit.app) 가 한 번 더**

학습을 그만둘 것 같은 사용자를 미리 찾아 학습 습관을 코칭하는 서비스입니다.

## 팀 소개

**공통 업무:** 프로젝트 기획, 데이터 분석 및 기초 모델링

| 이름 | GitHub | Role | 주요 담당 업무 |
|---|---|---|---|
| 최&#8288;재&#8288;헌 | [@andrewitsme](https://github.com/andrewitsme) | Team Leader | 일정 조율, 데이터 전처리, 보고서 작성 |
| 이&#8288;지&#8288;우 | [@jivvoow](https://github.com/jivvoow) | PM · Modeling Lead | 산출물 검수·통합, ML·DL 모델링 및 성능 분석, 발표 |
| 고&#8288;재&#8288;윤 | [@jjygo](https://github.com/jjygo) | Service Lead | Streamlit 구현, 모델 연동, 산출물 검수·통합 |
| 백&#8288;은&#8288;규 | [@baegeungyu](https://github.com/baegeungyu) | ML Engineer | 모델링, 하이퍼파라미터 튜닝, 성능 분석 |
| 정&#8288;흥&#8288;기 | [@wjdgmdrl1997](https://github.com/wjdgmdrl1997) | Data Analyst | 데이터 품질 점검, 모델링 실험 지원 |

## 프로젝트 소개

언어 학습 앱은 사용자가 꾸준히 학습을 이어 가야 유지되는 서비스입니다.<br>
학습을 그만두기 전에는 학습 횟수가 줄거나 연속 기록이 끊기는 변화가 먼저 나타나곤 합니다.

저희는 가상 데이터 대신, 듀오링고가 논문과 함께 공개한 **실제 사용자 학습 기록 약 1,285만 건**을 사용했습니다.<br>
그리고 이 데이터로 이탈을 예측해, 학습자마다 다른 코칭을 보여 주는 킵고를 만들었습니다.

## 기술 스택

| 구분 | 기술 |
|---|---|
| 언어·데이터 처리 | ![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white) ![NumPy](https://img.shields.io/badge/NumPy-2.5.4-013243?style=flat-square&logo=numpy&logoColor=white) ![Pandas](https://img.shields.io/badge/Pandas-3.1.1-150458?style=flat-square&logo=pandas&logoColor=white) |
| 머신러닝 | ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9.1-F7931E?style=flat-square&logo=scikitlearn&logoColor=white) ![XGBoost](https://img.shields.io/badge/XGBoost-3.4.1-189FDD?style=flat-square) ![LightGBM](https://img.shields.io/badge/LightGBM-4.7.0-02569B?style=flat-square) |
| 딥러닝 | ![PyTorch](https://img.shields.io/badge/PyTorch-2.15.0-EE4C2C?style=flat-square&logo=pytorch&logoColor=white) |
| 해석·시각화 | ![SHAP](https://img.shields.io/badge/SHAP-0.54.1-FF0D57?style=flat-square) ![Matplotlib](https://img.shields.io/badge/Matplotlib-3.11.2-11557C?style=flat-square) |
| 서비스 | ![Streamlit](https://img.shields.io/badge/Streamlit-1.67.0-FF4B4B?style=flat-square&logo=streamlit&logoColor=white) |
| 협업 | ![Git](https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=white) ![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white) ![Notion](https://img.shields.io/badge/Notion-000000?style=flat-square&logo=notion&logoColor=white) ![Discord](https://img.shields.io/badge/Discord-5865F2?style=flat-square&logo=discord&logoColor=white) |

## 한눈에 보기

| 항목 | 내용 |
|---|---|
| 데이터 | Duolingo learning traces, 약 1,285만 행 · 11.5만 명 |
| 예측 시점 | 2013-03-08 16:14 (UTC). 이 시각까지의 약 8일 기록으로, 이후 4일간 이탈할지 예측 |
| 이탈 정의 | 예측 시점 이후 96시간(4일) 동안 학습 기록이 없으면 이탈 |
| 대상 | 예측 시점 직전 96시간 안에 학습한 사용자 59,792명 (이탈률 57.6%) |
| 모델 | Gradient Boosting, 임계값 0.38 (Test F1 0.778, Recall 0.917) |
| 서비스 | Streamlit 기반 이탈 위험 예측 및 학습 습관 코칭 |

## 진행 흐름

![진행 흐름: ① 데이터 전처리 → ② 모델 학습 → ③ 모델 활용 → 킵고 서비스](docs/images/keepgo-flow.png)

## 모델링

### 데이터 분할

모든 모델은 같은 분할 코드를 사용합니다.

- `user_id` 정렬 → Train / Val / Test = 70 / 15 / 15
- `churn` 기준 층화 추출, `SEED = 42`

### 평가 지표

| 지표 | 역할 |
|---|---|
| F1-score (churn = 1) | 주 평가 지표 |
| Recall, Precision (churn = 1) | 필수 |
| ROC-AUC | 필수 |
| Confusion Matrix | 오류 유형 확인 |

### 모델 비교

각 모델의 설정 및 임계값에 따른 Validation 성능 비교 결과입니다.

| 모델 | 임계값 | F1 | Recall | Precision | ROC-AUC |
|---|---|---|---|---|---|
| Dummy (기준선) | 0.50 | 0.7308 | 1.0000 | 0.5758 | 0.5000 |
| Logistic Regression | 0.41 | 0.7734 | 0.9129 | 0.6708 | 0.7523 |
| Decision Tree | 0.50 | 0.6629 | 0.6574 | 0.6684 | 0.6074 |
| KNN | 0.50 | 0.7188 | 0.7523 | 0.6881 | 0.6895 |
| Random Forest | 0.41 | 0.7778 | 0.9018 | 0.6837 | 0.7605 |
| **Gradient Boosting (최종 모델)** | **0.38** | 0.7774 | **0.9200** | 0.6730 | 0.7608 |
| XGBoost | 0.50 | 0.7689 | 0.8308 | 0.7156 | 0.7623 |
| LightGBM (Optuna) | 0.42 | **0.7792** | 0.8985 | 0.6879 | **0.7633** |
| MLP (64-32 + EarlyStopping) | 0.41 | 0.7765 | 0.8943 | 0.6861 | 0.7611 | 

Val 기준 성능이며, Decision Tree·KNN은 과적합으로 선정 대상에서 제외했습니다. 임계값 0.50은 별도의 임계값 탐색을 진행하지 않은 경우입니다. 

**최종 모델 선정:** LightGBM(F1 0.7792)과 Gradient Boosting(F1 0.7774)의 Val F1-score 차이가 0.01 이내이므로, 팀의 모델 선정 기준에 따라 Recall이 더 높은 Gradient Boosting을 최종 모델로 선정했습니다. 

| 최종 모델 Test (1회 평가) | F1 | Recall | Precision | ROC-AUC |
|---|---|---|---|---|
| Gradient Boosting (임계값 0.38) | 0.7780 | 0.9171 | 0.6755 | 0.7578 |

- 실제 이탈자 5,164명 중 4,736명(91.7%)을 탐지했으며, Val과 Test의 F1-score 차이는 0.002 이내로 안정적인 성능을 보였습니다.
- 과적합을 제어한 모델들의 ROC-AUC가 0.75~0.76 수준으로 유사하게 나타나, 이탈 여부를 효과적으로 구분할 수 있는 새로운 피처 발굴이 필요하다고 판단했습니다. 

## 프로젝트 구조

```text
SKN38-2nd-1Team/
├── data/              # 데이터 (원본 로그는 저장소에 없음, 아래 데이터 출처 참고)
├── notebooks/
│   ├── preprocessing/ # 전처리 (이탈 기준 비교)
│   ├── modeling_a/    # 모델 실험 A (MLP · XGBoost · LightGBM)
│   ├── modeling_b/    # 모델 실험 B (Logistic Regression · Decision Tree · Random Forest · Gradient Boosting · KNN)
│   └── final/         # 최종 모델 선정 · Test 평가 · 해석
├── models/            # 학습된 모델 (최종 모델만 업로드)
├── outputs/           # 노트북별 그래프 (notebooks/ 폴더 구성과 같음)
│   ├── preprocessing/
│   ├── modeling_a/
│   ├── modeling_b/
│   └── final/
├── app/               # Streamlit 앱
└── docs/              # 전처리 결과서, 학습 결과서
```

## 데이터 출처

- 데이터: Duolingo Spaced Repetition Data ([duolingo/halflife-regression](https://github.com/duolingo/halflife-regression))
- 논문: Settles, B. & Meeder, B. (2016). A Trainable Spaced Repetition Model for Language Learning. ACL 2016.
- 라이선스: CC BY-NC 4.0. 비상업적 교육 목적으로 사용하며 출처를 밝힙니다.

## 앞으로의 계획

- **알림 효과 검증:** 알림 4단계(가벼운 알림 · 적극 코칭 · 예방 알림)가 실제로 이탈을 줄이는지 A/B 테스트로 확인합니다.
- **기간을 바꾼 검증:** 하나의 예측 시점으로만 평가했으므로, 다른 시점에서도 성능이 유지되는지 확인합니다.

---

SK Networks Family AI Camp · SKN38 2nd Project · 1Team · KEEPGO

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

듀오링고가 논문과 함께 공개한 **실제 사용자 학습 기록 약 1,285만 건**을 사용했습니다.<br>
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

## 이탈 기준 선정

이탈 시점이 명확하지 않은 학습 앱이기 때문에, 며칠 동안 학습하지 않으면 이탈로 볼지를 직접 정해야 했습니다.<br>
3일 · 4일 · 7일 기준을 같은 피처 · 분할 · 모델로 비교한 뒤 **4일(96시간)** 을 선택했습니다. ([참고 문헌](#참고-문헌))

| 기준 | 3일 | 4일 | 7일 |
|---|---|---|---|
| 7일 이내 복귀율 | 18.7% | 13.1% | – |
| 판정 후 3일 안 복귀율 | 21.2% | 17.5% | 9.5% |
| 복귀 확인 불가 (중도 절단) | 39.7% | 45.0% | 69.4% |
| 이탈률 | 59.2% | 55.4% | 48.1% |
| Val ROC-AUC (LightGBM) | 0.749 | 0.752 | 0.751 |

- **3일 기준의 한계:** 이탈로 판정된 사용자 중 18.7%가 7일 안에 다시 학습해, 잠깐 쉰 사용자까지 이탈로 분류됩니다.
- **7일 기준의 한계:** 공백 이후 데이터 기간이 끝나 복귀 여부를 확인할 수 없는 경우가 69.4%입니다.
- **4일 선정:** 세 기준의 예측 성능이 비슷하므로, 이탈 판정의 적절성과 조기 개입 가능성을 함께 고려해 4일을 선정했습니다.

<details>
<summary>지표 설명</summary>

- **7일 이내 복귀율:** 3월 5일 기준으로 N일 기준 이탈에 해당한 사용자 중, 이후 7일 안에 다시 학습한 비율입니다. (대상 57,484명, 7일 기준은 정의상 해당 없음)
- **판정 후 3일 안 복귀율:** 전체 기간에서 N일 연속 학습이 없었던 경우 중, 이후 3일 안에 다시 학습한 비율입니다.
- **복귀 확인 불가 (중도 절단):** N일 공백 이후 관측 기간이 끝나 복귀 여부를 알 수 없는 비율입니다.
- 분석 노트북: [`notebooks/preprocessing/01_churn_criterion_comparison.ipynb`](notebooks/preprocessing/01_churn_criterion_comparison.ipynb)

</details>

## 피처 생성 및 누수 방지

단어 단위 학습 기록 **약 1,285만 행**을 `user_id` 기준으로 집계해, 사용자 **59,792명**의 입력 피처 **18개**로 변환했습니다.<br>
피처는 **예측 시점 이전 기록만** 사용해 계산하고, 예측 시점 이후 96시간의 기록은 정답(`churn`)을 만드는 데만 사용했습니다.

| 대표 피처 | 의미 |
|---|---|
| 학습한 날 수 (`n_active_days`) | 얼마나 꾸준히 학습했는가? |
| 마지막 학습 후 경과 시간 (`hours_since_last`) | 얼마나 오랫동안 쉬고 있는가? |
| 최근 48시간 학습 횟수 (`sessions_last48h`) | 최근에도 활발하게 학습했는가? |
| 학습 정답률 (`accuracy`) | 학습 성취도는 어느 정도인가? |

<details>
<summary>전체 피처 18개</summary>

| 구분 | 피처 |
|---|---|
| 학습량 | `n_sessions` 전체 연습 횟수 · `n_rows` 학습 기록 수 · `n_attempts` 문제 시도 수 · `n_lexemes` 연습한 어휘 수 · `n_languages` 학습한 언어 수 |
| 꾸준함 · 기간 | `n_active_days` 연습한 날 수 · `obs_days` 첫 기록 후 일수 · `span_days` 첫 기록부터 마지막 기록까지 일수 · `sessions_per_active_day` 연습한 날 평균 연습 횟수 |
| 최근성 · 간격 | `hours_since_last` 마지막 연습 후 시간 · `session_gap_hours` 연습 사이 간격 중앙값 · `sessions_last48h` 최근 48시간 연습 횟수 · `sessions_prev48h` 그 전 48시간 연습 횟수 |
| 성취도 · 복습 | `accuracy` 정답률 · `hist_accuracy` 누적 정답률 · `hist_seen_max` 한 어휘 최대 노출 횟수 · `delta_median_days` 어휘 복습 간격 중앙값 |
| 결측 표시 | `gap_missing` 연습 간격 결측 여부 |

</details>

<details>
<summary>전처리 및 누수 방지 상세</summary>

- **품질 점검:** 원본 데이터 결측치 0건, 중복 81행 제거
- **분할 후 기준 계산:** Train / Val / Test로 먼저 나눈 뒤, 결측 대체값과 변환 기준은 Train에서만 계산해 Val · Test에 적용했습니다.
- **결측 처리:** 연습 간격(`session_gap_hours`)이 없는 14,314명은 Train 중앙값(0.19시간)으로 채우고, `gap_missing`으로 결측 여부를 표시했습니다.
- **log1p · 표준화:** 왜도가 2를 넘는 피처 11개의 log1p 변환은 MLP · LR 실험에서, 표준화는 MLP · KNN · LR 튜닝에서만 사용했습니다. 최종 Gradient Boosting은 결측 대체와 `gap_missing`만 사용합니다.

</details>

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

## 모델 해석 및 오류 분석

### SHAP 주요 예측 요인

검증 데이터 8,969명에 대해 최종 모델의 SHAP 값을 계산했습니다. (평균 |SHAP| 기준 비중)

| 순위 | 피처 | 비중 | 방향 |
|---|---|---|---|
| 1 | 학습한 날 수 | 19.4% | 많을수록 유지 |
| 2 | 마지막 학습 후 경과 시간 | 17.1% | 길수록 이탈 |
| 3 | 첫 기록부터 마지막 기록까지 일수 | 9.8% | 길수록 유지 |
| 4 | 최근 48시간 학습 횟수 | 9.5% | 많을수록 유지 |

SHAP 값은 **모델의 판단 근거**이며, 실제 이탈의 원인(인과관계)을 뜻하지는 않습니다.

<details>
<summary>SHAP 그래프</summary>

![SHAP 피처 중요도](outputs/final/final_shap_bar.png)

</details>

### 사용자 그룹별 오류 분석

| 학습일 수 | 1일 | 2일 | 3일 | 4~5일 | 6~8일 |
|---|---|---|---|---|---|
| 실제 이탈률 | 73.7% | 60.1% | 48.4% | 29.0% | 13.0% |
| 이탈 예측 비율 | 98.2% | 93.5% | 73.1% | 29.7% | 0.6% |

- **오탐:** 학습일 1~2일 사용자(검증 데이터의 67%)에게 오탐의 73%가 집중됐습니다. 학습 활동이 적으면 이탈 위험을 크게 예측합니다.
- **미탐:** 학습일 4일 이상 사용자(검증 데이터의 19%)에게 미탐의 63%가 집중됐습니다. 꾸준히 학습하던 사용자가 갑자기 멈추는 경우를 잘 잡지 못합니다.
- 이 결과를 바탕으로 아래의 차등 알림 전략을 설계했습니다.

## 개인화 코칭 및 알림 전략

최종 모델의 이탈 예측(임계값 0.38)에 학습 패턴(학습일 수 · 마지막 학습 후 경과 시간)을 함께 보고, 사용자를 네 가지 코칭 유형으로 나눕니다.

| 알림 단계 | 조건 | 검증 인원 | 실제 이탈률 | 코칭 내용 |
|---|---|---|---|---|
| 짧은 복습 추천 | 이탈 위험 · 학습 1~2일 | 5,809명 (64.8%) | 70.8% | 짧은 복습 권유 |
| 맞춤 코칭 | 이탈 위험 · 학습 3일 이상 | 1,250명 (13.9%) | 50.9% | 쉰 시간 · 최근 감소 이유 안내 |
| 학습 패턴 변화 안내 | 위험 낮음 · 학습 4일 이상 · 마지막 학습 후 24시간 이상 | 326명 (3.6%) | 25.5% | 학습 재개 안내 |
| 알림 없이 앱에서 응원 | 위험 낮음 · 위 조건 미충족 | 1,584명 (17.7%) | 20.8% | 앱 안 격려 문구 |

- 네 유형은 확률 순서의 위험 등급이 아니라, 모델 예측과 학습 패턴을 조합한 **코칭 유형**입니다.
- **학습 패턴 변화 안내**는 오류 분석의 미탐을 보완하기 위한 규칙입니다. 위험이 낮고 4일 이상 학습한 검증 사용자 1,379명 중, 마지막 학습 후 24시간 이상 지난 집단의 이탈률은 25.5%(326명 중 83명)로, 24시간 미만 집단(17.0%, 1,053명 중 179명)보다 높았습니다.
- 알림은 앱 화면 안에서 보여 주는 시연이며, 실제 이탈 감소 효과는 검증하지 않았습니다.

## 앱 화면 구성

[keepgo.streamlit.app](https://keepgo.streamlit.app)에서 질문 3개에 답하면 이탈 위험 진단부터 코칭, 알림까지 이어집니다. (예시 학습자 '하늘')

| 이탈 위험 진단 | 다른 학습자와 비교 · 코칭 | 내 알림 단계 | 저녁 복습 알림 |
|:---:|:---:|:---:|:---:|
| <img src="docs/images/screens/02_result.png" width="200" alt="이탈 위험 진단 결과"> | <img src="docs/images/screens/04_coaching.png" width="200" alt="다른 학습자와 비교 및 코칭"> | <img src="docs/images/screens/05_alert_stage.png" width="200" alt="내 알림 단계"> | <img src="docs/images/screens/06_evening_alert.png" width="200" alt="저녁 복습 알림"> |
| 최근 연습 기록으로 다음 4일의<br>학습 중단 위험도를 보여 줍니다. | 학습 습관을 계속한 · 멈춘 학습자와<br>비교하고, 위험도를 가장 많이 낮추는<br>습관 하나를 제안합니다. | 네 가지 알림 단계 중<br>어디에 해당하는지와<br>그 이유를 보여 줍니다. | 사용자가 고른 시각에<br>잠금 화면 알림 예시를<br>보여 줍니다. |

<details>
<summary>화면 더 보기</summary>

| 학습 정보 입력 | 위험도 이유 | 학습 패턴 변화 안내 |
|:---:|:---:|:---:|
| <img src="docs/images/screens/01_question.png" width="200" alt="학습 정보 입력 질문"> | <img src="docs/images/screens/03_reasons.png" width="200" alt="위험도 이유"> | <img src="docs/images/screens/07_pattern_change.png" width="200" alt="학습 패턴 변화 안내"> |
| 가입 없이 질문 3개로<br>학습 정보를 입력합니다. | 어떤 기록이 위험도를<br>높이거나 낮췄는지 보여 줍니다. | 위험도가 기준보다 낮아도<br>학습 공백이 생기면 안내합니다. |

</details>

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

## 참고 문헌

이탈 기준(3일 · 4일 · 7일 비교 후 4일 선정)을 정할 때 참고한 연구입니다.

- Ascarza, E. et al. (2018). In Pursuit of Enhanced Customer Retention Management: Review, Key Issues, and Future Directions. *Customer Needs and Solutions*, 5, 65–81.
  - 비계약형 서비스는 사용자가 이탈을 따로 알리지 않으므로, 이탈 기준을 직접 정의해야 한다는 근거로 참고했습니다.
- Yancey, K. P. & Settles, B. (2020). A Sleeping, Recovering Bandit Algorithm for Optimizing Recurring Notifications. *KDD 2020*.
  - 듀오링고가 알림 효과를 일정 기간 뒤의 재방문율(Recurring Retention)로 측정한 사례로 참고했습니다.

---

SK Networks Family AI Camp · SKN38 2nd Project · 1Team · KEEPGO

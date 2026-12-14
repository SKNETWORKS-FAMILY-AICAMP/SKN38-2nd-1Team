<div align="center">

<img src="docs/images/keepgo-mascot.png" width="100" alt="킵고 마스코트">

# 킵고 (Keep GO)

### 포기하기 전에, 킵고가 한 번 더.

학습을 멈추기 전, 그 신호를 미리 알아차리다.

**학습 행동 기반 이탈 위험 예측 및 개인화 학습 코칭 서비스**

<br>

![Data](https://img.shields.io/badge/Records-12.85M-64748B?style=flat-square)
![Users](https://img.shields.io/badge/Users-59%2C792-64748B?style=flat-square)
![F1](https://img.shields.io/badge/Test_F1-0.778-16A34A?style=flat-square)
![Recall](https://img.shields.io/badge/Test_Recall-91.7%25-16A34A?style=flat-square)

<br>

[![Keep GO](https://img.shields.io/badge/Keep_GO-Live_Demo-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://keepgo.streamlit.app)

<br>
### 🎬 킵고 DEMO VIDEO

https://github.com/user-attachments/assets/604edf85-dfe1-49ef-8646-32eeb26d95cb

<br>

<sub>SK Networks Family AI Camp · SKN38 · 1Team</sub>

</div>



## 팀 소개

**공통 업무:** 프로젝트 기획, 데이터 분석 및 기초 모델링

| 이름 | GitHub | Role | 주요 담당 업무 |
|---|---|---|---|
| <img src="https://github.com/andrewitsme.png" width="24" valign="middle"> &nbsp;최&#8288;재&#8288;헌 | [@andrewitsme](https://github.com/andrewitsme) | Team Leader | 일정 조율, 데이터 전처리, 보고서 작성 |
| <img src="https://github.com/jivvoow.png" width="24" valign="middle"> &nbsp;이&#8288;지&#8288;우 | [@jivvoow](https://github.com/jivvoow) | PM · Modeling Lead | 산출물 검수·통합, ML·DL 모델링 및 성능 분석, 발표 |
| <img src="https://github.com/jjygo.png" width="24" valign="middle"> &nbsp;고&#8288;재&#8288;윤 | [@jjygo](https://github.com/jjygo) | Service Lead | Streamlit 구현, 모델 연동, 산출물 검수·통합 |
| <img src="https://github.com/baegeungyu.png" width="24" valign="middle"> &nbsp;백&#8288;은&#8288;규 | [@baegeungyu](https://github.com/baegeungyu) | ML Engineer | 모델링, 하이퍼파라미터 튜닝, 성능 분석 |
| <img src="https://github.com/wjdgmdrl1997.png" width="24" valign="middle"> &nbsp;정&#8288;흥&#8288;기 | [@wjdgmdrl1997](https://github.com/wjdgmdrl1997) | Data Analyst | 데이터 품질 점검, 모델링 실험 지원 |


## 프로젝트 소개

언어 학습 앱은 사용자가 꾸준히 학습을 이어 가야 유지되는 서비스입니다.<br>
학습을 그만두기 전에는 학습 횟수가 줄거나 연속 기록이 끊기는 변화가 먼저 나타나곤 합니다.

킵고는 듀오링고의 실제 학습 기록을 활용해 사용자의 학습 중단 위험을 예측하고, 학습 패턴에 따른 개인화 코칭을 제공합니다.

| 항목 | 내용 |
|---|---|
| 원본 데이터 | 약 1,285만 건 · 사용자 115,222명 |
| 분석 대상 | 59,792명 |
| 이탈 정의 | 예측 시점 이후 96시간 동안 학습 기록 없음 |
| 이탈률 | 57.6% |
| 입력 피처 | 18개 |
| 최종 모델 | Gradient Boosting |
| 최종 임계값 | 0.38 |
| Test F1-score | **0.778** |
| Test Recall | **91.7%** |

## 기술 스택

| 구분 | 기술 |
|---|---|
| 언어·데이터 처리 | ![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white) ![NumPy](https://img.shields.io/badge/NumPy-2.5.4-013243?style=flat-square&logo=numpy&logoColor=white) ![Pandas](https://img.shields.io/badge/Pandas-3.1.1-150458?style=flat-square&logo=pandas&logoColor=white) |
| 머신러닝 | ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9.1-F7931E?style=flat-square&logo=scikitlearn&logoColor=white) ![XGBoost](https://img.shields.io/badge/XGBoost-3.4.1-189FDD?style=flat-square) ![LightGBM](https://img.shields.io/badge/LightGBM-4.7.0-02569B?style=flat-square) |
| 딥러닝 | ![PyTorch](https://img.shields.io/badge/PyTorch-2.15.0-EE4C2C?style=flat-square&logo=pytorch&logoColor=white) |
| 해석·시각화 | ![SHAP](https://img.shields.io/badge/SHAP-0.54.1-FF0D57?style=flat-square) ![Matplotlib](https://img.shields.io/badge/Matplotlib-3.11.2-11557C?style=flat-square) |
| 서비스 | ![Streamlit](https://img.shields.io/badge/Streamlit-1.67.0-FF4B4B?style=flat-square&logo=streamlit&logoColor=white) |
| 협업 | ![Git](https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=white) ![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white) ![Notion](https://img.shields.io/badge/Notion-000000?style=flat-square&logo=notion&logoColor=white) ![Discord](https://img.shields.io/badge/Discord-5865F2?style=flat-square&logo=discord&logoColor=white) |



## 진행 흐름

![진행 흐름: ① 데이터 전처리 → ② 모델 학습 → ③ 모델 활용 → 킵고 서비스](docs/images/keepgo-flow.png)

## 1. 데이터 전처리

### 이탈 기준 선정

선행 연구를 참고하여 3일·4일·7일 기준을 비교하고,
이탈 판정의 적절성과 조기 개입 가능성을 고려해 <b>4일(96시간)</b>을 선정했습니다.

| 평가 기준 | 3일 | **4일** | 7일 |
|---|---|---|---|
| 7일 이내 복귀율 | 18.7% | **13.1%** | - |
| 판정 후 3일 복귀율 | 21.2% | **17.5%** | 9.5% |
| 복귀 확인 불가율 | 39.7% | **45.0%** | 69.4% |
| 이탈률 | 59.2% | **55.4%** | 48.1% |
| Val ROC-AUC | 0.749 | **0.752** | 0.751 |

- 3일 대비 단기 복귀율 감소
- 7일 대비 조기 개입 가능
- 세 기준 간 뚜렷한 예측 성능 차이 없음

<details>
<summary>실험 조건 및 지표 정의</summary>

- 동일 피처, 데이터 분할, LightGBM 모델 사용
- 7일 이내 복귀율: 3월 5일 기준 이탈로 분류된 사용자 중 기준 시점 이후 7일 이내 복귀한 비율
- 판정 후 3일 복귀율: N일 연속 미학습 이후 3일 이내 복귀한 비율
- 복귀 확인 불가율: 데이터 관측 종료로 복귀 여부를 확인할 수 없는 비율

[이탈 기준 비교 노트북](notebooks/preprocessing/01_churn_criterion_comparison.ipynb)

</details>

### 사용자 단위 피처 생성

단어 단위 학습 기록을 사용자별로 집계하여 59,792명의 입력 피처 18개를 구성했습니다.

| 대표 피처 | 의미 |
|---|---|
| `n_active_days` | 학습한 날 수 |
| `hours_since_last` | 마지막 학습 후 경과 시간 |
| `sessions_last48h` | 최근 48시간 학습 횟수 |
| `accuracy` | 학습 정답률 |

<details>
<summary>전체 피처 18개</summary>

| 구분 | 피처 |
|---|---|
| 학습량 | `n_sessions`, `n_rows`, `n_attempts`, `n_lexemes`, `n_languages` |
| 꾸준함·기간 | `n_active_days`, `obs_days`, `span_days`, `sessions_per_active_day` |
| 최근성·간격 | `hours_since_last`, `session_gap_hours`, `sessions_last48h`, `sessions_prev48h` |
| 성취도·복습 | `accuracy`, `hist_accuracy`, `hist_seen_max`, `delta_median_days` |
| 결측 표시 | `gap_missing` |

</details>



### 전처리 및 데이터 누수 방지

- 예측 시점 이전 약 8일 기록으로 피처 생성
- 예측 시점 이후 96시간 기록으로 라벨 생성
- 원본 중복 데이터 81행 제거
- Train / Val / Test = 70 / 15 / 15 층화 분할 (`seed=42`)
- 세션 간격 결측 여부 표시 및 Train 중앙값 대체
- 모델별 log1p 변환 및 표준화 적용
- 모든 전처리 기준은 Train에서만 산출

## 2. 모델링

### 공통 평가 기준

- 주 평가 지표: F1-score
- 보조 지표: Recall, Precision, ROC-AUC
- 과적합 기준: Train F1 - Val F1 > 0.05
- 최종 모델 선정: Val F1 우선, 차이 0.01 이내일 경우 Recall 우선

### 모델 성능 비교

| 모델 | 임계값 | F1 | Recall | Precision | ROC-AUC |
|---|---|---|---|---|---|
| Dummy | 0.50 | 0.7308 | 1.0000 | 0.5758 | 0.5000 |
| Logistic Regression | 0.41 | 0.7734 | 0.9129 | 0.6708 | 0.7523 |
| Decision Tree | 0.50 | 0.6629 | 0.6574 | 0.6684 | 0.6074 |
| KNN | 0.50 | 0.7188 | 0.7523 | 0.6881 | 0.6895 |
| Random Forest | 0.41 | 0.7778 | 0.9018 | 0.6837 | 0.7605 |
| **Gradient Boosting** | **0.38** | **0.7774** | **0.9200** | 0.6730 | 0.7608 |
| XGBoost | 0.50 | 0.7689 | 0.8308 | 0.7156 | 0.7623 |
| LightGBM (Optuna) | 0.42 | 0.7792 | 0.8985 | 0.6879 | 0.7633 |
| MLP | 0.41 | 0.7765 | 0.8943 | 0.6861 | 0.7611 |

> Validation 기준 성능이며, Decision Tree와 KNN은 과적합으로 최종 선정 대상에서 제외했습니다.

### 최종 모델 선정

**Gradient Boosting · Threshold 0.38**

LightGBM과 F1-score 차이가 0.0018로 작아, 이탈자를 더 많이 탐지하는 Gradient Boosting을 최종 모델로 선정했습니다.


### 최종 Test 성능

| F1-score | Recall | Precision | ROC-AUC |
|:---:|:---:|:---:|:---:|
| **0.7780** | **91.7%** | 0.6755 | 0.7578 |

- 실제 이탈자 5,164명 중 4,736명 탐지
- Val-Test F1-score 차이 0.0006
- 모델과 임계값 확정 후 Test 평가 진행

## 3. 모델 해석 및 오류 분석

### SHAP 주요 예측 요인

| 피처 | 중요도 비중 | 예측 방향 |
|---|---|---|
| 학습한 날 수 | 19.4% | 많을수록 유지 |
| 마지막 학습 후 경과 시간 | 17.1% | 길수록 이탈 |
| 학습 활동 기간 | 9.8% | 길수록 유지 |
| 최근 48시간 학습 횟수 | 9.5% | 많을수록 유지 |

학습 빈도와 최근성이 주요 예측 요인으로 나타났습니다.

<details>
<summary>SHAP 분석 그래프</summary>

![SHAP 피처 중요도](outputs/final/final_shap_bar.png)

</details>

> SHAP은 모델의 예측 근거를 설명하며, 실제 이탈의 인과관계를 의미하지 않습니다.

### 사용자 그룹별 오류 분석

| 오류 유형 | 분석 결과 |
|---|---|
| 오탐(FP) | 전체 오탐의 73%가 학습일 1~2일 사용자에게 집중 |
| 미탐(FN) | 전체 미탐의 63%가 학습일 4일 이상 사용자에게 집중 |

**분석 결과를 사용자별 차등 알림 전략에 반영했습니다.**

## 4. 개인화 코칭 및 알림 전략

모델의 예측 위험도와 사용자의 학습 패턴을 결합하여 네 가지 코칭 유형을 제공합니다.


| 알림 유형 | 적용 조건 | 코칭 내용 |
|---|---|---|
| 🟡 **짧은 복습 추천** | 위험 높음 · 학습 1~2일 | 가벼운 복습 권유 |
| 🟠 **맞춤 코칭** | 위험 높음 · 학습 3일 이상 | 학습 패턴 기반 코칭 |
| 🔵 **학습 패턴 변화 안내** | 위험 낮음 · 학습 4일 이상 · 24시간 이상 공백 | 예방적 학습 재개 안내 |
| 🟢 **알림 없이 앱에서 응원** | 위험 낮음 · 예방 알림 조건 미충족 | 학습 유지 격려 |

<details>
<summary>알림 유형별 검증 결과</summary>

| 알림 유형 | 검증 인원 | 실제 이탈률 |
|---|---|---|
| 🟡 짧은 복습 추천 | 5,809명 (64.8%) | 70.8% |
| 🟠 맞춤 코칭 | 1,250명 (13.9%) | 50.9% |
| 🔵 학습 패턴 변화 안내 | 326명 (3.6%) | 25.5% |
| 🟢 알림 없이 앱에서 응원 | 1,584명 (17.7%) | 20.8% |



위험도가 낮고 4일 이상 학습한 사용자 중,
24시간 이상 학습 공백이 발생한 집단의 이탈률은 25.5%로
24시간 미만 집단의 17.0%보다 높았습니다.

이를 근거로 예방 알림 조건을 설계했습니다.

</details>

> 네 가지 유형은 위험도 순위가 아닌 코칭 유형입니다.
> 알림은 앱 내 시연 기능이며, 실제 이탈 감소 효과는 검증하지 않았습니다.

## 5. 서비스 구현

[**킵고 서비스 체험하기**](https://keepgo.streamlit.app)

가입 없이 질문 3개로 학습 중단 위험도와 맞춤형 코칭을 확인할 수 있습니다.

| 이탈 위험 진단 | 개인화 코칭 | 내 알림 단계 | 복습 알림 |
|:---:|:---:|:---:|:---:|
| <img src="docs/images/screens/02_result.png" width="200"> | <img src="docs/images/screens/04_coaching.png" width="200"> | <img src="docs/images/screens/05_alert_stage.png" width="200"> | <img src="docs/images/screens/06_evening_alert.png" width="200"> |
| 학습 중단 위험 예측 | 학습자 비교 및 행동 제안 | 코칭 유형 및 선정 근거 | 맞춤 알림 시연 |

<details>
<summary>서비스 화면 더 보기</summary>

| 학습 정보 입력 | 예측 근거 | 학습 패턴 변화 안내 |
|:---:|:---:|:---:|
| <img src="docs/images/screens/01_question.png" width="200"> | <img src="docs/images/screens/03_reasons.png" width="200"> | <img src="docs/images/screens/07_pattern_change.png" width="200"> |

</details>

## 6. 한계 및 개선 방향

| 한계 | 개선 방향 |
|---|---|
| 갑작스러운 학습 중단 탐지의 한계 | 학습량 변화 및 학습 규칙성 피처 검토 |
| 짧은 데이터 관측 기간 | 다양한 예측 시점에서 추가 검증 |
| 설문 기반 입력의 한계 | 실제 학습 기록과의 차이 분석 및 입력 방식 개선 |
| 코칭 효과 미검증 | A/B 테스트를 통한 학습 복귀율 비교 |
| 서비스 확장 | 학습 목표 달성에 따른 포인트 보상 시스템 검토 |

## 프로젝트 구조

<details>
<summary>디렉터리 구조 보기</summary>

```text
SKN38-2nd-1Team/
├── data/
├── notebooks/
│   ├── preprocessing/
│   ├── modeling_a/
│   ├── modeling_b/
│   └── final/
├── models/
├── outputs/
├── app/
└── docs/
```

</details>

## 데이터 출처 및 참고 문헌

- 데이터: [Duolingo Spaced Repetition Data](https://github.com/duolingo/halflife-regression)
- 라이선스: CC BY-NC 4.0
- Settles & Meeder (2016). *A Trainable Spaced Repetition Model for Language Learning.*
- Ascarza et al. (2018). *In Pursuit of Enhanced Customer Retention Management: Review, Key Issues, and Future Directions.*
- Yancey & Settles (2020). *A Sleeping, Recovering Bandit Algorithm for Optimizing Recurring Notifications.*

---

SK Networks Family AI Camp · SKN38 2nd Project · 1Team · Keep GO

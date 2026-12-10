# <img src="docs/images/keepgo-mascot.png" height="40" align="top" alt="킵고 마스코트"> 킵고 (Keep GO)

**포기하기 전에, 킵고가 한 번 더**

학습을 그만둘 것 같은 사용자를 미리 찾아 학습 습관을 코칭하는 서비스입니다.

## 팀 소개

| 이름 | GitHub | 맡은 일 |
|---|---|---|
| 최재헌 | [@andrewitsme](https://github.com/andrewitsme) | 팀장, 일정 조율, 데이터 전처리, 보고서 작성 |
| 이지우 | [@jivvoow](https://github.com/jivvoow) | PM, 레포 설계, 산출물 검수·통합, 딥러닝 전처리·모델링, 모델 비교·성능 분석 |
| 백은규 | [@baegeungyu](https://github.com/baegeungyu) | 머신러닝 모델링, 모델 비교·성능 분석 |
| 정흥기 | [@wjdgmdrl1997](https://github.com/wjdgmdrl1997) | 데이터 품질 점검 및 분류 모델 실험 지원 |
| 고재윤 | [@jjygo](https://github.com/jjygo) | Streamlit 서비스 구현, 학습 모델 적재·추론 연동 |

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
| 예측 시점 | |
| 이탈 정의 | |
| 대상 | |
| 모델 | |
| 서비스 | Streamlit 기반 이탈 위험 예측 및 학습 습관 코칭 |

## 진행 흐름

![진행 흐름: ① 데이터 전처리 → ② 모델 학습 → ③ 모델 활용 → 킵고 서비스](docs/images/keepgo-flow.png)

## 모델링

### 데이터 분할

모든 모델은 같은 분할 코드를 사용합니다.

- `user_id` 정렬 → Train / Val / Test = 70 / 15 / 15
- `churn` 기준 층화 추출, `SEED = 42`
- Test는 최종 모델 확정 후 한 번만 평가

### 평가 지표

| 지표 | 역할 |
|---|---|
| F1-score (churn = 1) | 주 평가 지표 |
| Recall, Precision (churn = 1) | 필수 |
| ROC-AUC | 필수 |
| Confusion Matrix | 오류 유형 확인 |

### 모델 비교

| 모델 | F1 | Recall | Precision | ROC-AUC |
|---|---|---|---|---|
| Logistic Regression (베이스라인) | | | | |
| Decision Tree | | | | |
| Random Forest | | | | |
| SVM | | | | |
| XGBoost | | | | |
| LightGBM | | | | |
| MLP | | | | |

## 프로젝트 구조

```text
SKN38-2nd-1Team/
├── data/              # 데이터 (원본 로그는 저장소에 없음, 아래 데이터 출처 참고)
├── notebooks/
│   ├── preprocessing/ # 전처리
│   ├── ml/            # 머신러닝 모델
│   └── dl/            # 부스팅 · 딥러닝 모델
├── src/               # 공통 함수 (분할, 전처리, 평가)
├── models/            # 학습된 모델 (최종 모델만 업로드)
├── outputs/
│   ├── figures/       # 그래프
│   └── tables/        # 결과 표
├── app/               # Streamlit 앱
└── docs/              # 전처리 결과서, 학습 결과서
```

## 실행 방법

```bash
pip install -r requirements.txt
```

## 데이터 출처

- 데이터: Duolingo Spaced Repetition Data ([duolingo/halflife-regression](https://github.com/duolingo/halflife-regression))
- 논문: Settles, B. & Meeder, B. (2016). A Trainable Spaced Repetition Model for Language Learning. ACL 2016.
- 라이선스: CC BY-NC 4.0. 비상업적 교육 목적으로 사용하며 출처를 밝힙니다.

원본 학습 기록(약 380MB)은 GitHub 파일 용량 제한(100MB) 때문에 저장소에 넣지 않았습니다. 위 링크에서 받아 `data/` 폴더에 넣어 주세요.

## 앞으로의 계획

## 회고

**최재헌**
>

**이지우**
>

**백은규**
>

**정흥기**
>

**고재윤**
>

---

SK Networks Family AI Camp · SKN38 2nd Project · 1Team

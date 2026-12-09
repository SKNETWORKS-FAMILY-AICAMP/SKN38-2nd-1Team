# Duolingo Learning Churn Prediction & AI Study Coaching

듀오링고 학습 행동 데이터로 사용자의 단기 학습 이탈(향후 96시간 학습 없음)을 예측하고, 주요 이탈 요인을 바탕으로 개인화 학습 습관 코칭을 제공하는 프로젝트입니다.

## Overview

| 항목 | 내용 |
| --- | --- |
| 데이터 | Duolingo learning traces (Settles & Meeder, ACL 2016), 약 1,285만 행 · 11.5만 명 |
| 예측 시점 | 2013-03-09 01:14:57 (KST) |
| 이탈 정의 | 예측 시점 이후 96시간 동안 학습 기록이 없으면 이탈(churn = 1) |
| 대상 | 예측 시점 직전 96시간 안에 학습한 사용자 59,792명 (이탈률 57.6%) |
| 모델 | Logistic Regression(베이스라인), Decision Tree, Random Forest, SVM, XGBoost, LightGBM, MLP |
| 서비스 | Streamlit 기반 이탈 위험 예측 및 학습 습관 코칭 |

## Project Structure

```
├── data/              # 데이터 (Git 제외, 로컬에만 보관)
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

## Data Split

모든 모델은 같은 분할 코드를 사용합니다.

- `user_id` 정렬 → Train / Val / Test = 70 / 15 / 15
- `churn` 기준 층화 추출, `SEED = 42`
- Test는 최종 모델 확정 후 한 번만 평가

## Evaluation

| 지표 | 역할 |
| --- | --- |
| F1-score (churn = 1) | 주 평가 지표 |
| Recall, Precision (churn = 1) | 필수 |
| ROC-AUC | 필수 |
| Confusion Matrix | 오류 유형 확인 |

## Getting Started

```bash
pip install -r requirements.txt
```

데이터 파일은 저장소에 포함되어 있지 않습니다. 팀 공유 경로에서 받아 `data/` 폴더에 넣어 주세요.

## Team

| 이름 | 역할 |
| --- | --- |
| (TODO) | 데이터 전처리 |
| (TODO) | 머신러닝 |
| JIVVOOW | 부스팅 · 딥러닝 |
| JJY_GO | Hello World |

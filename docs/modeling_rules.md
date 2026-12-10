# 모델링 공통 규칙

ML과 DL 파트의 공정한 성능 비교를 위해 모델링 시작 전 데이터 분할 방식, 평가 지표, 모델 선정 기준 및 Test 데이터 사용 원칙을 사전에 합의하여 규칙으로 만들었습니다. 이를 통해 실험 결과에 따라 평가 기준이 변경되는 것을 방지하고, 동일한 조건에서 모델 성능을 비교하고자 합니다.

- 사전 확정: 2026-12-08
- 이후 변경: 분할 비율 60/20/20 → 70/15/15

## 1. 데이터 분할

ML·DL 모두 아래 분할 코드를 그대로 사용합니다.

```python
from sklearn.model_selection import train_test_split

SEED = 42
df = df.sort_values("user_id").reset_index(drop=True)
train_df, temp_df = train_test_split(df, test_size=0.3, stratify=df["churn"], random_state=SEED)
val_df, test_df = train_test_split(temp_df, test_size=0.5, stratify=temp_df["churn"], random_state=SEED)
```

| | Train | Val | Test |
|---|---|---|---|
| 비율 | 70% | 15% | 15% |
| 인원 | 41,854 | 8,969 | 8,969 |
| 이탈률 | 0.5758 | 0.5758 | 0.5758 |

- `user_id`로 먼저 정렬해, 파일의 행 순서와 관계없이 모두 같은 사람들로 나뉘게 합니다.
- `churn` 기준 층화 추출로 세 세트의 이탈률을 같게 맞춥니다.
- 분할 확인: Train 첫 `user_id` 3개가 `u:itjc, u:iSNN, u:diur`이면 같은 분할입니다.

## 2. 평가 지표

**주 평가 지표: 이탈 클래스(churn = 1)의 F1-score**

| 지표 | 목적 | 계산 |
|---|---|---|
| **F1-score** | Precision과 Recall의 균형 | `f1_score(y, pred, pos_label=1)` |
| Recall | 실제 이탈 위험 사용자 탐지 | `recall_score(y, pred, pos_label=1)` |
| Precision | 불필요한 이탈 위험 분류 방지 | `precision_score(y, pred, pos_label=1)` |
| ROC-AUC | 임계값과 무관한 전반적 분류 능력 | `roc_auc_score(y, proba)` |
| 혼동행렬 | 오류 유형 확인 (놓친 이탈 / 잘못 잡은 이탈) | `confusion_matrix(y, pred, labels=[0, 1])` |

## 3. 공통 통일 사항

| 항목 | 규칙 | 이유 |
|---|---|---|
| 베이스라인 | Logistic Regression | 가장 단순한 기준선. 두 파트가 같은 기준선과 비교 |
| 검증 방식 | 고정 Val 분할 (K-Fold 미적용) | MLP와 트리 모델에 같은 방식 적용. Val 8,969명으로 충분한 표본 |
| 재현성 | `SEED = 42` | 분할과 모델 학습에 같은 시드 적용 |
| 과적합 기준 | Train F1 − Val F1 > 0.05 | 조건을 넘으면 과적합으로 표시하고, 개선 전·후 수치를 함께 기록 |

## 4. 최종 모델 선정 규칙

아래 우선순위로 선정합니다.

1. Val F1-score가 가장 높은 모델 (최종 임계값 적용 기준)
2. F1-score 차이가 0.01 이내라면 Recall이 높은 모델
3. Recall도 비슷하다면 더 단순한 모델

## 5. Test 데이터 사용 원칙

- 최종 모델과 임계값 선정이 끝난 뒤에만 사용합니다.
- 최종 선정 모델과 파트별 최고 모델에 각각 **한 번만** 적용합니다.
- Test 결과를 확인한 뒤에는 모델이나 임계값을 바꾸지 않습니다.

## 6. 학습 결과서 필수 항목

| 항목 | 내용 |
|---|---|
| ① 모델 및 평가 지표 선정 근거 | 모델을 선택한 이유, 주 평가 지표를 정한 이유 |
| ② 과적합 진단 및 개선 | 과적합을 확인한 방법, 변경한 사항, 개선 전·후 성능 비교 |
| ③ 임계값 선정 근거 | 임계값 결정 방법, 그 의미, 놓친 이탈자(FN)와 잘못 분류한 유지자(FP)의 trade-off |
| ④ SHAP 분석 및 서비스 연계 | 주요 이탈 예측 요인, 해석, 코칭 서비스와의 연결 |

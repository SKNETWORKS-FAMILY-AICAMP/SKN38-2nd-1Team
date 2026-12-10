# DL Figures

DL 파트(`notebooks/dl/`) 노트북이 저장한 그림 목록입니다. 노트북 순서대로 정리했습니다.
모든 그림은 **Val 데이터** 기준이며, Test는 사용하지 않았습니다.

## 01. Data Preprocessing
| 파일 | 내용 |
|---|---|
| `log1p_before_after.png` | log1p 변환 전후 피처 분포 비교 (MLP·로지스틱 회귀 입력용) |

## 02. Baseline: Logistic Regression vs MLP
| 파일 | 내용 |
|---|---|
| `baseline_cm_roc_val.png` | 로지스틱 회귀와 MLP 64-32의 혼동행렬, ROC 곡선 |
| `learning_curve_DL-01.png` | MLP 학습 곡선. epoch 16 이후 Val loss가 다시 오르는 과적합 확인 |

## 03. MLP Regularization
| 파일 | 내용 |
|---|---|
| `earlystopping_curve.png` | EarlyStopping 동작. Val loss 최저 epoch로 복원하고 학습 중단 |
| `structure_comparison.png` | 은닉층 구조별(32 / 64-32 / 128-64 / 128-64-32) Val F1·ROC-AUC |
| `regularization_comparison.png` | 규제별(없음 / Dropout / L2) Val F1·ROC-AUC |

## 04. XGBoost & LightGBM
| 파일 | 내용 |
|---|---|
| `boosting_default_curve.png` | 기본값 부스팅의 트리 수별 Train·Val logloss (XGBoost 과적합 확인) |
| `boosting_comparison.png` | 기본값 vs 과적합 제어(depth·leaves + early stopping)의 Val F1·ROC-AUC·Train-Val 차이 |
| `boosting_feature_importance.png` | LightGBM gain 피처 중요도 |

## 05. LightGBM Tuning (Optuna)
| 파일 | 내용 |
|---|---|
| `tuning_history.png` | Optuna 30회 시도별 Val logloss와 최고 기록 변화 |

## 06. Threshold Selection
| 파일 | 내용 |
|---|---|
| `threshold_curves.png` | 후보 3개 모델의 임계값별 F1·Recall·Precision |
| `threshold_confusion_matrix.png` | DL 대표 모델(LightGBM Optuna)의 임계값 0.5 vs 0.42 혼동행렬 |

## 07. Val Error Analysis
| 파일 | 내용 |
|---|---|
| `error_prob_dist.png` | 실제 이탈·유지별 예측 확률 분포 (임계값 0.42 기준 FN·FP 위치) |
| `error_by_active_days.png` | 학습한 날 수 구간별 FN·FP 개수, 실제 이탈률 vs 이탈로 예측한 비율 |

## LightGBM Tuning + SHAP (`lgbm_hyperparameter_tuning.ipynb`)
| 파일 | 내용 |
|---|---|
| `lgbm_shap_beeswarm.png` | 피처별 SHAP 값 분포 (방향과 크기) |
| `lgbm_shap_waterfall_high.png` | 이탈 위험이 가장 높은 사용자의 예측 분해 |
| `lgbm_shap_waterfall_low.png` | 이탈 위험이 가장 낮은 사용자의 예측 분해 |

# 킵고 Streamlit 앱

킵고는 최근 연습 기록이나 여섯 문항의 답으로 다음 나흘 동안 학습을 쉴 위험을 예측해요. 팀 최종 모델은 Gradient Boosting `GB-R2-02`예요. 예측 확률이 검증셋에서 고른 기준 0.38 이상이면 이탈 위험으로 분류해요.

## 실행

저장소 루트의 `data/user_table.csv`에 팀 전처리 결과를 두고 아래 명령을 실행해요.

```bash
python -m pip install -r requirements.txt
python app/team_model.py
streamlit run app/app.py
```

`team_model.py`는 `models/churn_model.joblib`, `models/meta.json`, `models/val_predictions.csv`를 만들어요. 세 파일이 준비되어 있으면 마지막 명령으로 앱을 열 수 있어요. 첫 화면은 쇼케이스예요.

## 예측과 코칭

모델은 원본 특성 17개를 받아요. 연습 간격이 비어 있으면 학습셋 중앙값으로 채우고, 비어 있었다는 표시를 마지막 열에 붙여요. 내보낼 때 노트북 방식으로도 학습해 검증셋의 입력 행렬과 예측 확률이 같은지 확인해요. 학습 습관 진단에서는 TreeSHAP으로 내 예측에 가장 크게 작용한 입력과 이탈·유지 방향을 보여 줘요. 연습 간격 값과 빈 값 표시의 기여도는 합쳐서 보여 줘요.

`meta.json`에는 검증 지표, 기준 선정 근거, 학습 곡선, SHAP 요약이 들어 있어요. 테스트 지표는 팀 최종 선정 노트북 셀 10의 1회 평가 결과예요.

## 테스트

데이터와 모델 파일을 준비한 뒤 저장소 루트에서 실행해요.

```bash
python -m pip install pytest
cd app
python -m pytest -q -p no:cacheprovider
```

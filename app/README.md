# Streamlit 앱

이탈 위험 예측과 학습 습관 코칭 화면을 담는 폴더입니다. 지금은 데이터·모델 계산 부분(코어)만 있고, 화면 코드는 다음 브랜치들에서 채웁니다.

## 폴더 구조

```
app/
├── components/   # 화면 조각 (무대, 휴대폰, 메뉴)
├── views/        # 페이지 (발표 무대, 대시보드, 진단, 코칭)
├── static/
│   ├── fonts/    # 글꼴
│   └── img/      # 그림
├── .streamlit/   # 테마 설정
└── tests/        # 테스트
```

## 코어가 하는 일

- `core.py`: 사용자 표와 모델을 읽어 이탈 확률을 계산합니다.
  - 기준값(threshold)별 재현율·정밀도 (검증셋 기준)
  - 최근 4일 하루별 학습 횟수, 또는 6문항 답을 모델 입력 한 줄로 바꾸기
  - 답을 바꿨을 때 확률 변화, 확률에 크게 작용한 특성 3개
- `config.py`: 데이터·모델 파일 경로와 입력 범위. 경로는 여기서만 고칩니다.
- `dev_temp_model.py`: 개발용 임시 모델(로지스틱 회귀)을 만듭니다.
- `answer_window.json`: 6문항 시간대 계산에 쓰는 관찰 시작·기준 시각입니다.

## 파일 위치

레포 루트에 아래처럼 둡니다. 데이터는 저장소에 올리지 않고, 모델은 팀 최종 모델만 `git add -f` 로 올립니다.

```
data/user_table.csv          # 전처리 결과 사용자 표
models/churn_model.joblib    # predict_proba 가 있는 모델
models/meta.json             # features(입력 열 이름), threshold 등
models/val_predictions.csv   # 검증셋 user_id, churn, prob
```

## 임시 모델 만들기

팀 최종 모델이 `models/` 에 들어오기 전까지 씁니다. `data/user_table.csv` 가 있어야 합니다.

```bash
pip install -r requirements.txt   # 레포 루트의 팀 requirements
cd app
python dev_temp_model.py
```

`models/` 에 위 세 파일이 생깁니다.

## 테스트

데이터와 모델 파일이 모두 있어야 합니다. pytest 는 따로 설치합니다.

```bash
pip install pytest
cd app
python -m pytest -q tests/test_core.py
```

## 실행 방법 (쇼케이스)

1. 레포 맨 위 `data/user_table.csv` 를 준비해요 (팀 전처리 결과, 깃에는 올리지 않음).
2. `python app/team_model.py` 로 팀 대표 모델(LightGBM Optuna, 기준 0.42)을 `models/` 에 만들어요.
3. `streamlit run app/app.py` 로 실행해요. 첫 화면이 쇼케이스예요.

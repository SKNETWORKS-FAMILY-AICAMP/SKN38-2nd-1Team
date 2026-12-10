from pathlib import Path

BASE = Path(__file__).parent

# 데이터·모델 경로는 여기만 고친다
DATA_CSV = BASE.parent / "data" / "user_table.csv"
ANSWER_WINDOW_FILE = BASE / "answer_window.json"
MODEL_DIR = BASE.parent / "models"
MODEL_FILE = MODEL_DIR / "churn_model.joblib"
META_FILE = MODEL_DIR / "meta.json"
VAL_FILE = MODEL_DIR / "val_predictions.csv"

# 직접 입력: 최근 며칠의 하루별 학습 횟수를 받는다 (팀이 모델 학습 때 확정)
# 예측 대상 정의가 '직전 4일 안에 기록'이라 4보다 작게 하지 않는다. 바꾸면 core.features_from_input 도 본다.
INPUT_DAYS = 4
INPUT_MAX = 50

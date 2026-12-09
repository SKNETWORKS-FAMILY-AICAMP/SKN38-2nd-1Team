# 개발용 임시 모델. 팀의 진짜 모델 세 파일이 models/ 에 들어오면 쓰지 않는다.
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import config
import core

table = pd.read_csv(config.DATA_CSV)
features = [c for c in table.select_dtypes("number").columns if c != "churn"]

train, val = train_test_split(table, test_size=0.2, stratify=table["churn"], random_state=42)
model = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=1000))
model.fit(train[features], train["churn"])

prob = model.predict_proba(val[features])[:, 1]
grid = np.round(np.arange(0.05, 0.96, 0.01), 2)
f1 = [f1_score(val["churn"], prob >= t) for t in grid]
threshold = float(grid[int(np.argmax(f1))])
pred = prob >= threshold

def ranking_scores(target, probabilities):
    return {
        "roc_auc": round(roc_auc_score(target, probabilities), 4),
        "ap": round(average_precision_score(target, probabilities), 4),
    }


val_scores = ranking_scores(val["churn"], prob)
window = json.loads(config.ANSWER_WINDOW_FILE.read_text(encoding="utf-8"))
rules = core.build_answer_rules(train, train[features].median().to_dict(), window)
# 앱의 표시 보류 규칙을 적용하기 전, 같은 검증 학습자 전원을 같은 순서로 비교해요.
reconstructed = []
for row in val.itertuples(index=False):
    answers, _ = core._answers_from_row(row)
    made = core._recalled_features(**answers, rules=rules)
    reconstructed.append(core._complete_answer_row(made, rules["medians"]))
answer_prob = model.predict_proba(pd.DataFrame(reconstructed, columns=features))[:, 1]
diff = np.abs(answer_prob - prob)
meta = {
    "features": features,
    "threshold": threshold,
    "metrics": {
        **val_scores,
        "recall": round(recall_score(val["churn"], pred), 4),
        "precision": round(precision_score(val["churn"], pred), 4),
    },
    "temporary": True,
    "answer_window": window,
    "answer_check": {"median_abs_diff": float(np.median(diff)), "p95_abs_diff": float(np.quantile(diff, 0.95)),
                     "flips": int(np.count_nonzero((answer_prob >= threshold) != pred)), "n": len(val)},
    "threshold_reason": (
        f"검증셋에서 {grid[0]:.0%}부터 {grid[-1]:.0%}까지 1%p 간격으로 비교했어요. "
        "재현율과 정밀도의 조화평균인 F1이 가장 높은 기준을 골랐고, 동점이면 낮은 기준을 택했어요."
    ),
    "train_val": {"train": ranking_scores(train["churn"], model.predict_proba(train[features])[:, 1]),
                  "val": val_scores},
}
config.MODEL_DIR.mkdir(exist_ok=True)
joblib.dump(model, config.MODEL_FILE)
pd.DataFrame({"user_id": val["user_id"], "churn": val["churn"], "prob": prob}).to_csv(config.VAL_FILE, index=False)
config.META_FILE.write_text(json.dumps(meta, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
print(json.dumps(meta, ensure_ascii=False, indent=2))

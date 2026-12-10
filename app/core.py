import json
from bisect import bisect_right
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from itertools import combinations
from numbers import Integral, Real

import joblib
import pandas as pd
import streamlit as st
from sklearn.model_selection import train_test_split

import config


@st.cache_data
def load_table():
    return pd.read_csv(config.DATA_CSV)


@st.cache_resource
def load_model():
    return joblib.load(config.MODEL_FILE)


@st.cache_data
def load_meta():
    return json.loads(config.META_FILE.read_text(encoding="utf-8"))


@st.cache_data
def load_val():
    return pd.read_csv(config.VAL_FILE)


def features():
    return load_meta()["features"]


def predict(X):
    return load_model().predict_proba(X[features()])[:, 1]


def metrics_at(threshold):
    val = load_val()
    flagged = val["prob"] >= threshold
    churn = val["churn"] == 1
    caught = int((flagged & churn).sum())
    return {
        "n": len(val),
        "n_churn": int(churn.sum()),
        "flagged": int(flagged.sum()),
        "caught": caught,
        "missed": int((~flagged & churn).sum()),
        "false_alarm": int((flagged & ~churn).sum()),
        "recall": caught / churn.sum(),
        "precision": caught / flagged.sum() if flagged.any() else None,
    }


def user_features(user_id):
    table = load_table().set_index("user_id")
    return table.loc[[user_id], features()]


def team_split(table):
    """팀 공통 순서와 층화 비율로 학습·검증·테스트 행을 나눠요."""
    ordered = table.sort_values("user_id").reset_index(drop=True)
    train, rest = train_test_split(ordered, test_size=0.3, stratify=ordered["churn"], random_state=42)
    val, test = train_test_split(rest, test_size=0.5, stratify=rest["churn"], random_state=42)
    return train, val, test


def _training_rows():
    table = load_table()
    if load_meta().get("temporary"):
        # 임시 모델은 별도 테스트셋 없이 학습·검증으로만 나눠요.
        return table.loc[~table["user_id"].isin(load_val()["user_id"])]
    train, _, _ = team_split(table)
    return train


@st.cache_data
def train_medians():
    train = _training_rows()[features()]
    medians = train.median(numeric_only=True)
    for col in train.columns.difference(medians.index):  # 문자 열은 최빈값
        medians[col] = train[col].mode()[0]
    return medians


# 질문지의 정답률 구간 경계. 구간별 대표값은 학습셋에서 구해요.
ACCURACY_CUTS = (0.70, 0.85, 0.95)
DAY = timedelta(days=1)


@st.cache_data
def answer_rules():
    """화면 선택지와 변환에 함께 쓰는 학습셋 통계 및 관찰창이에요."""
    # 관찰창을 내보내지 않은 기존 HLR 모델은 같은 원본의 수집 시작·기준 시각을 사용해요.
    period = load_meta().get("answer_window", {
        "first_record_utc": "2013-02-28T18:28:01+00:00",
        "reference_utc": "2013-03-08T16:14:57+00:00",
    })
    return build_answer_rules(_training_rows(), train_medians().to_dict(), period)


def build_answer_rules(train, medians, period):
    """모델을 만들 때와 앱에서 동일한 학습셋·관찰창으로 여섯 답을 해석해요."""
    counts = train[["sessions_last48h", "sessions_prev48h"]].copy()
    counts["earlier"] = train.n_sessions - counts.sum(axis=1)
    bands = train.accuracy.map(lambda accuracy: bisect_right(ACCURACY_CUTS, accuracy))
    reference = datetime.fromisoformat(period["reference_utc"])
    window = reference - datetime.fromisoformat(period["first_record_utc"])
    # 집계표의 obs_days는 해당 사용자의 관찰 길이여서 공통 관찰창보다 짧아요.
    edges = list(range(0, int(window.total_seconds()), int(DAY.total_seconds())))
    edges.append(int(window.total_seconds()))
    if "n_rows" not in medians:
        medians = {**medians, "n_rows": train["n_rows"].median()}  # 예시 학습자 선택에도 사용해요.
    return {
        "reference": reference, "edges_seconds": edges,
        "count_p99": counts.quantile(0.99).astype(int).tolist(),
        "count_max": counts.max().astype(int).tolist(),
        "session_max": int(train.n_sessions.max()),
        "language_p99": int(train.n_languages.quantile(0.99)),
        "language_max": int(train.n_languages.max()),
        "accuracy_medians": train.accuracy.groupby(bands).median().to_dict(),
        "medians": medians,
    }


def answer_slots(now):
    """고정된 진단 시각 기준으로 최근 칸부터 (시작 포함, 끝 제외)를 반환해요."""
    edges = answer_rules()["edges_seconds"]
    # 서머타임이 바뀌는 날에도 한 칸이 실제 경과시간 24시간이 되게 해요.
    anchor = now.astimezone(timezone.utc) if now.tzinfo else now
    times = [anchor - timedelta(seconds=edge) for edge in edges]
    if now.tzinfo:
        times = [t.astimezone(now.tzinfo) for t in times]
    return list(zip(times[1:], times[:-1]))


def _slots_per_period(slots):
    return (sum(k < 2 for k in slots), sum(2 <= k < 4 for k in slots), sum(k >= 4 for k in slots))


def _recalled_features(slots, counts, n_languages, accuracy_band, rules):
    """모순 검사와 별도로, 기억한 답만 모델 특성으로 변환해요."""
    n = sum(counts)
    edges = rules["edges_seconds"]
    recent, oldest = min(slots), max(slots)
    last_age = (edges[recent] + edges[recent + 1]) / 2
    first_age = (edges[oldest] + edges[oldest + 1]) / 2
    if recent == oldest and n > 1:
        third = (edges[recent + 1] - edges[recent]) / 3
        last_age, first_age = edges[recent] + third, edges[recent + 1] - third
    made = {
        "n_sessions": n, "n_active_days": len(slots),
        "sessions_per_active_day": n / len(slots),
        "sessions_last48h": counts[0], "sessions_prev48h": counts[1],
        "hours_since_last": last_age / 3600,
        "obs_days": first_age / DAY.total_seconds(),
        "span_days": (first_age - last_age) / DAY.total_seconds(),
    }
    if n_languages is not None:
        made["n_languages"] = n_languages
    if accuracy_band is not None:
        made["accuracy"] = rules["accuracy_medians"][accuracy_band]
    return made


def _integer(value):
    return isinstance(value, Integral) and not isinstance(value, bool)


def _complete_answer_row(made, medians):
    row = {**medians, **made}
    if "session_gap_hours" in medians and made["n_sessions"] == 1:
        row["session_gap_hours"] = float("nan")  # 세션 한 번으로는 간격을 정의할 수 없어요.
    return row


def _answer_list(value, message):
    if isinstance(value, (str, bytes, Mapping)):
        raise ValueError(message)
    try:
        return list(value)
    except TypeError as exc:
        raise ValueError(message) from exc


def features_from_answers(slots, counts=(None, None, None), n_languages=None, accuracy_band=None):
    """6문항 → (모델 입력 1행 또는 None, 답에서 온 열, 경고 코드).

    slots=[]는 연습 없음, None은 기억 안 남이에요. counts는 세 기간의 실제 횟수예요.
    건너뛴 언어·정답률은 None, 정답률 구간 번호는 낮은 쪽부터 0~3이에요.
    """
    rules = answer_rules()
    if slots is None:
        return None, [], ["unknown_slots"]
    slots = _answer_list(slots, "시간대는 칸 번호 목록으로 골라 주세요.")
    if any(not _integer(k) or not 0 <= k < len(rules["edges_seconds"]) - 1 for k in slots):
        raise ValueError("표시된 시간대의 칸 번호를 골라 주세요.")
    if len(set(slots)) != len(slots):
        raise ValueError("같은 시간대는 한 번만 골라 주세요.")
    counts = _answer_list(counts, "세 기간의 횟수를 순서대로 입력해 주세요.")
    if len(counts) != 3 or any(n is not None and (not _integer(n) or n < 0) for n in counts):
        raise ValueError("세 기간의 연습 횟수는 0 이상의 정수로 입력해 주세요.")
    if n_languages is not None and (not _integer(n_languages) or n_languages < 1):
        raise ValueError("연습한 언어 수는 양의 정수로 입력해 주세요.")
    if accuracy_band is not None and (not _integer(accuracy_band) or not 0 <= accuracy_band <= len(ACCURACY_CUTS)):
        raise ValueError("표시된 정답률 구간을 골라 주세요.")

    issues = []
    rare = []
    if not any(k < 4 for k in slots):
        issues.append("no_recent_activity")
    for i, selected in enumerate(_slots_per_period(slots)):
        n = counts[i]
        if not selected and n is None:
            counts[i] = 0
        elif n is None:
            issues.append(f"unknown_count_{i}")
        elif not selected and n:
            issues.append(f"count_without_slot_{i}")
        elif n < selected:
            issues.append(f"too_few_sessions_{i}")
        if n is not None and n > rules["count_p99"][i]:
            rare.append(f"rare_count_{i}")
            if n > rules["count_max"][i]:
                issues.append(f"count_out_of_range_{i}")
    if n_languages is not None and n_languages > rules["language_p99"]:
        rare.append("rare_languages")
        if n_languages > rules["language_max"]:
            issues.append("languages_out_of_range")
    if issues:
        return None, [], issues + rare
    total = sum(counts)
    if n_languages is not None and n_languages > total:
        issues.append("more_languages_than_sessions")
    if total > rules["session_max"]:
        issues.append("sessions_out_of_range")
    columns = features()
    if "n_rows" in columns and total > rules["medians"]["n_rows"]:
        issues.append("sessions_exceed_imputed_rows")
    if ("accuracy" in rules["medians"] and accuracy_band is not None
            and accuracy_band not in rules["accuracy_medians"]):
        issues.append("unobserved_accuracy_band")
    if issues:
        return None, [], issues + rare

    made = _recalled_features(slots, counts, n_languages,
                              accuracy_band if "accuracy" in rules["medians"] else None, rules)
    row = _complete_answer_row(made, rules["medians"])
    return pd.DataFrame([row], columns=columns), [key for key in columns if key in made], rare


def _answers_from_row(row):
    """양 끝 칸·활동일 수·기간별 횟수가 모두 맞는 예시 패턴을 찾아요."""
    counts = (int(row.sessions_last48h), int(row.sessions_prev48h),
              int(row.n_sessions - row.sessions_last48h - row.sessions_prev48h))
    # 원본 시각은 정수 초예요. 정확히 24시간 전인 기록도 최근 칸에 포함해요.
    day_seconds = int(DAY.total_seconds())
    recent = (round(row.hours_since_last * 3600) - 1) // day_seconds
    oldest = (round(row.obs_days * day_seconds) - 1) // day_seconds
    ends = sorted({recent, oldest})
    candidates = []
    for middle in combinations(range(recent + 1, oldest), int(row.n_active_days) - len(ends)):
        slots = sorted([*ends, *middle])
        occupied = _slots_per_period(slots)
        if all(k <= n and bool(k) == bool(n) for k, n in zip(occupied, counts)):
            candidates.append(slots)
            if len(candidates) == 2:
                break
    if not candidates:
        raise ValueError("실제 기록에서 기간별 횟수와 일치하는 시간대를 찾을 수 없어요.")
    answers = {"slots": candidates[0], "counts": counts, "n_languages": int(row.n_languages),
               "accuracy_band": bisect_right(ACCURACY_CUTS, row.accuracy)}
    return answers, len(candidates) > 1


def answers_from_user(user_id):
    """예시 답과 실제 기록·6문항 추정 확률을 구분해 돌려줘요."""
    observed = load_table().set_index("user_id").loc[[user_id]]
    answers, estimated = _answers_from_row(observed.iloc[0])
    X, _, warnings = features_from_answers(**answers)
    return {
        "answers": answers, "slots_estimated": estimated, "warnings": warnings,
        "record_prob": float(predict(observed)[0]),
        "answers_prob": None if X is None else float(predict(X)[0]),
    }


def what_if(answers):
    """같은 관찰창에서 답만 바꿔요. delta는 바꾼 답의 확률에서 원래 답의 확률을 뺀 값이에요."""
    return _what_if(answers, record=None)


def what_if_record(X_record, answers):
    """실제 기록에서 오늘 연습 횟수나 정답률만 바꿔 원래 기록의 확률과 비교해요."""
    if len(X_record) != 1:
        raise ValueError("한 사람의 학습 기록을 넣어 주세요.")
    return _what_if(answers, record=X_record)


def _changed_record(record, key, answers, candidate, recalled):
    row = record.iloc[0]
    changed = record.copy()
    if key == "accuracy_up":
        # 다음 구간의 학습셋 중앙값은 바꾼 답을 변환한 행에 들어 있어요.
        accuracy = recalled["accuracy"].iloc[0]
        if accuracy > row["accuracy"]:
            changed["accuracy"] = accuracy
            return changed
        return None

    extra = candidate["counts"][0] - (answers["counts"][0] or 0)
    changed["n_sessions"] += extra
    changed["sessions_last48h"] += extra
    if 0 not in answers["slots"]:
        changed["n_active_days"] += 1
        hours = min(row["hours_since_last"], recalled["hours_since_last"].iloc[0])
        changed["hours_since_last"] = hours
        changed["span_days"] = row["obs_days"] - hours / 24
    changed["sessions_per_active_day"] = changed["n_sessions"] / changed["n_active_days"]
    return changed


def _what_if(answers, record):
    baseline, _, _ = features_from_answers(**answers)
    if baseline is None:
        return []
    original = float(predict(baseline if record is None else record)[0])
    slots = sorted(answers["slots"])
    counts = list(answers["counts"])
    candidates = []
    for key, label, slot, extra in [
        ("today_plus_one", "오늘 한 번 더 연습했다면", 0, 1),
        ("today_plus_two", "오늘 두 번 더 연습했다면", 0, 2),
    ]:
        changed = counts.copy()
        period = slot // 2
        changed[period] = (changed[period] or 0) + extra
        candidate = {**answers, "slots": sorted(set(slots) | {slot}), "counts": changed}
        candidates.append((key, label, candidate))
    band = answers.get("accuracy_band")
    if "accuracy" in baseline and band is not None and band < len(ACCURACY_CUTS):
        candidates.append(("accuracy_up", "정답률이 한 구간 높았다면",
                           {**answers, "slots": slots.copy(), "counts": counts.copy(), "accuracy_band": band + 1}))

    results = []
    for key, label, candidate in candidates:
        X, _, _ = features_from_answers(**candidate)
        if X is None or X.equals(baseline):
            continue
        if record is not None:
            X = _changed_record(record, key, answers, candidate, X)
            if X is None:
                continue
        probability = float(predict(X)[0])
        results.append({"id": key, "label": label, "answers": candidate,
                        "prob": probability, "delta": probability - original})
    return results


FEATURE_LABELS = {
    "n_sessions": "전체 연습 횟수", "n_rows": "학습 기록 행 수", "n_attempts": "문제 시도 횟수",
    "n_lexemes": "연습한 어휘 수", "n_active_days": "연습한 날 수", "hours_since_last": "마지막 연습 후 시간",
    "session_gap_hours": "연습 사이 간격 중앙값", "gap_missing": "연습 간격 빈 값",
    "obs_days": "첫 기록 후 일수", "span_days": "첫 기록과 마지막 기록 사이 일수",
    "sessions_per_active_day": "연습한 날의 평균 횟수", "sessions_last48h": "최근 48시간 연습 횟수",
    "sessions_prev48h": "그 전 48시간 연습 횟수", "accuracy": "정답률",
    "hist_seen_max": "한 어휘의 최대 누적 노출 횟수", "hist_accuracy": "누적 정답률",
    "delta_median_days": "어휘 복습 간격 중앙값", "n_languages": "학습한 언어 수",
    "learning_language": "학습 언어", "ui_language": "앱 표시 언어",
}


@st.cache_resource
def _tree_explainer():
    import shap

    return shap.TreeExplainer(load_model().named_steps["model"])


def explain(X, top=3):
    """한 학습자의 예측에 크게 작용한 입력을 TreeSHAP 절댓값 순서로 돌려줘요."""
    if len(X) != 1 or not _integer(top) or top < 0:
        raise ValueError("한 사람의 입력과 0 이상의 정수 개수를 넣어 주세요.")
    columns = features()
    raw = X.loc[:, columns]
    matrix = load_model().named_steps["prep"].transform(raw)
    values = _tree_explainer()(matrix).values[0]
    impacts = dict(zip([*columns, "gap_missing"], values, strict=True))
    # 간격 값과 간격의 결측 여부를 한 입력으로 설명해도 기여도의 합은 같아요.
    impacts["session_gap_hours"] += impacts.pop("gap_missing")
    original = raw.iloc[0].to_dict()
    ranked = sorted(impacts, key=lambda col: abs(impacts[col]), reverse=True)
    return [
        {"feature": col, "label": FEATURE_LABELS[col], "value": original[col],
         "shap": float(impacts[col]), "direction": "이탈 쪽" if impacts[col] > 0 else "유지 쪽"}
        for col in ranked[:top]
    ]


def features_from_input(days):
    """최근 하루별 학습 횟수(days[0] = 가장 최근 24시간)를 모델 입력 1행으로 바꾼다.

    입력으로 정확히 만들 수 있는 건 최근 48시간 · 그 전 48시간 세션 수뿐이다.
    마지막 학습 시각은 가장 최근에 학습한 날의 한가운데로 가정한다(RECENCY_NOTE).
    나머지(전체 기간 피처 포함)는 학습셋 중앙값, 문자 열은 최빈값으로 채우고 그 이름을 돌려준다.
    직전 4일에 기록이 없으면 예측 대상이 아니라서 (None, []) 를 돌려준다.
    입력 방식이 바뀌면 이 함수만 고친다.
    """
    message = f"하루 0~{config.INPUT_MAX}회 정수로 {config.INPUT_DAYS}일치를 넣어 주세요."
    days = _answer_list(days, message)
    if len(days) != config.INPUT_DAYS or any(
        isinstance(d, bool) or not isinstance(d, Real)
        or not 0 <= d <= config.INPUT_MAX or int(d) != d for d in days
    ):
        raise ValueError(message)
    days = [int(d) for d in days]
    if sum(days[:4]) == 0:
        return None, []

    made = {
        "sessions_last48h": sum(days[:2]),
        "sessions_prev48h": sum(days[2:4]),
        "hours_since_last": next(i for i, d in enumerate(days) if d > 0) * 24 + 12,
    }
    row = train_medians().copy()
    for name, value in made.items():
        if name in row.index:
            row[name] = value
    filled = [f for f in features() if f not in made]
    return pd.DataFrame([row[features()]]), filled


RECENCY_NOTE = "마지막 학습 시각은 가장 최근에 학습한 날의 한가운데로 가정해요."


def missing_files():
    paths = (config.DATA_CSV, config.MODEL_FILE, config.META_FILE, config.VAL_FILE)
    return [p for p in paths if not p.exists()]


def init_state():
    defaults = {
        "threshold": float(load_meta()["threshold"]),
        "days": [1] * config.INPUT_DAYS,
        "diag_mode": "user",
        "diag_user": None,
        "diagnosis": None,
        "coach": {"lesson_done": False, "push_time": "20:00", "checks": {}},
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def keep(key):
    """위젯(key="_이름")의 on_change 콜백: 값을 공유 키("이름")로 복사한다."""
    st.session_state[key] = st.session_state["_" + key]

from functools import lru_cache

import pandas as pd

import core


HABITS = {
    "n_active_days": ("학습한 날", "일"),
    "accuracy": ("10문제 중 정답", "개"),
    "sessions_per_active_day": ("하루 공부 횟수", "회"),
}


@lru_cache(maxsize=1)
def _group_means():
    try:
        table = core.load_table()
    except FileNotFoundError:
        return 59792, {
            "n_active_days": (3.0238902467870377, 1.7668913030848776),
            "accuracy": (9.021092973271308, 8.931289923604252),
            "sessions_per_active_day": (3.781233079318773, 2.5545719507058617),
        }
    means = table.groupby("churn")[list(HABITS)].mean()
    means["accuracy"] *= 10
    return len(table), {key: (float(means.at[0, key]), float(means.at[1, key])) for key in HABITS}


def _value(row, key):
    return float(row[key]) * (10 if key == "accuracy" else 1)


def _risk(prob, threshold):
    percent = round(100 * float(prob), 1)
    if prob < threshold:
        percent = min(percent, round(round(100 * float(threshold), 1) - 0.1, 1))
    return percent


def _tip(row, prob, threshold, means, slots, per_day, band, answer_row, per_day_options):
    gaps = {
        key: kept - _value(row, key)
        for key, (kept, _) in means.items() if _value(row, key) < kept
    }
    if not gaps:
        return "세 가지 모두 계속한 학습자 평균 이상이에요. 지금처럼 이어 가요."

    steps = {}
    if 0 not in slots:
        steps["n_active_days"] = (sorted([*slots, 0]), per_day, band)
    if band < len(core.ACCURACY_CUTS):
        steps["accuracy"] = (slots, per_day, band + 1)
    next_frequency = next((option for option in per_day_options if option > per_day), None)
    if next_frequency is not None:
        steps["sessions_per_active_day"] = (slots, next_frequency, band)

    candidates = {}
    for key in gaps:
        if key in steps:
            changed, _, _ = answer_row(*steps[key])
            if changed is not None:
                candidates[key] = changed
    if candidates:
        probabilities = core.predict(pd.concat(candidates.values(), ignore_index=True))
        risks = dict(zip(candidates, probabilities, strict=True))
        key = min(risks, key=risks.get)
        improved = float(risks[key])
        before, after = _risk(prob, threshold), _risk(improved, threshold)
        if improved < prob and after < before:
            new_value = _value(candidates[key].iloc[0], key)
            if key == "n_active_days":
                action = f"오늘 연습하면 학습한 날이 {new_value:.0f}일이 되고,"
            elif key == "sessions_per_active_day":
                target = "4회 이상으로" if next_frequency == max(per_day_options) else f"{new_value:.0f}회로"
                action = f"하루 공부 횟수를 {per_day}회에서 {target} 늘리면"
            else:
                action = f"10문제 중 정답을 {_value(row, key):.1f}개에서 {new_value:.1f}개로 늘리면"
            return f"{action} 위험도가 {before:.1f}%에서 {after:.1f}%로 내려가요."

    key = max(gaps, key=gaps.get)
    label, unit = HABITS[key]
    subject = "가" if key == "sessions_per_active_day" else "이"
    ending = "이에요" if unit == "일" else "예요"
    return f"계속한 학습자는 {label}{subject} 평균 {means[key][0]:.1f}{unit}{ending}."


def compare_status(row, prob, threshold, *, slots, per_day, band, answer_row, per_day_options):
    total, means = _group_means()
    habits = []
    for key, (label, unit) in HABITS.items():
        kept, left = means[key]
        habit = {"key": key, "label": label}
        for group, value in (("me", _value(row, key)), ("kept", kept), ("left", left)):
            habit[group] = round(value, 1)
            decimals = 0 if group == "me" and key != "accuracy" else 1
            habit[f"{group}_text"] = f"{value:.{decimals}f}{unit}"
        if key == "sessions_per_active_day" and per_day == max(per_day_options):
            habit["me_text"] = "4회 이상"
        habits.append(habit)
    tip = _tip(row, prob, threshold, means, slots, per_day, band, answer_row, per_day_options)
    return {"habits": habits, "tip": tip, "total": total}

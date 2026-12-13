from bisect import bisect_right
from functools import lru_cache

import core
from components.reminder import LIGHT_MAX_DAYS, PREVENT_MIN_DAYS, PREVENT_MIN_HOURS, push_reminder
from components.service_result import display_risk
from components.showcase_charts import alert_levels


TIERS = {
    "light": ("짧은 복습 추천", f"학습 1~{LIGHT_MAX_DAYS}일", "high"),
    "coach": ("맞춤 코칭", f"학습 {LIGHT_MAX_DAYS + 1}일 이상", "high"),
    "prevent": ("학습 패턴 변화 안내", f"{PREVENT_MIN_DAYS}일 이상 · {PREVENT_MIN_HOURS}시간 이상 쉼", "low"),
    "none": ("알림 없이 앱에서 응원", "그 밖의 경우", "low"),
}


@lru_cache(maxsize=16)
def _counts(threshold):
    return alert_levels(threshold)


@lru_cache(maxsize=1)
def _validation_risks():
    return tuple(sorted(core.load_val()["prob"]))


@lru_cache(maxsize=512)
def _higher(prob):
    risks = _validation_risks()
    return round(100 * (len(risks) - bisect_right(risks, prob)) / len(risks))


def tier_status(row, prob, threshold):
    _, level = push_reminder(row, prob, threshold)
    high = prob >= threshold
    cutoff = round(100 * float(threshold), 1)
    risk = display_risk(prob, threshold, percent=True)

    days = int(row["n_active_days"])
    hours = float(row["hours_since_last"])
    checks = [f"위험도 {risk:.1f}% · 기준 {cutoff:.1f}% {'이상' if high else '미만'}"]
    if level == "light":
        checks.append(f"학습한 날 {days}일 · {LIGHT_MAX_DAYS}일 이하")
    elif level == "coach":
        checks.append(f"학습한 날 {days}일 · {LIGHT_MAX_DAYS + 1}일 이상")
    elif level == "prevent":
        checks.append(f"학습한 날 {days}일 · {PREVENT_MIN_DAYS}일 이상")
        checks.append(f"마지막 연습 후 {hours:.1f}시간 · {PREVENT_MIN_HOURS}시간 이상")
    else:
        if days < PREVENT_MIN_DAYS:
            checks.append(f"학습한 날 {days}일 · {PREVENT_MIN_DAYS - 1}일 이하")
        if hours < PREVENT_MIN_HOURS:
            shown_hours = min(round(hours, 1), PREVENT_MIN_HOURS - 0.1)
            checks.append(f"마지막 연습 후 {shown_hours:.1f}시간 · {PREVENT_MIN_HOURS}시간 미만")

    counts = _counts(threshold)
    total = sum(counts.values())
    tiers = []
    for key, (name, rule, group) in TIERS.items():
        count = counts.get(key, 0)
        tiers.append({"level": key, "name": name, "rule": rule, "share": round(100 * count / total, 1),
                      "count": count, "group": group})
    return {"level": level, "name": TIERS[level][0], "risk": risk, "threshold": cutoff,
            "checks": checks, "tiers": tiers, "total": total, "higher": _higher(prob)}

from datetime import datetime
from itertools import pairwise
from statistics import median

import pandas as pd

import core
from components.home import KST, VOCAB_LESSONS, WEEK
from components.reminder import push_reminder


EXTRA_CHOICES = {
    "habit": "목표", "practice": "정리하다", "give_up": "gives", "review": "기록하다", "keep_going": "went",
}
REMINDER_TITLES = {
    "light": "단어를 한 번 복습해요", "coach": "오늘도 연습을 이어 가요",
    "prevent": "다시 연습할 시간이에요", "none": "",
}


def _items():
    items = []
    for index, (key, lesson) in enumerate(VOCAB_LESSONS.items()):
        choices = [choice for choice in lesson["choices"] if choice != lesson["answer"]]
        choices.append(EXTRA_CHOICES[key])
        answer = index % (len(choices) + 1)
        choices.insert(answer, lesson["answer"])
        items.append({"prompt": lesson["prompt"], "choices": choices, "answer": answer})
    return items


def _project(history, per_day, band, rules, *, offset, correct, planned_days=0):
    window = len(rules["edges_seconds"]) - 1
    observed = [slot + offset for slot in history if slot + offset < window]
    lessons = [offset - day for day in range(1, planned_days + 1)]
    if correct is not None:
        lessons.append(offset)
    slots = sorted(set(observed + lessons))
    if not slots or slots[0] >= 4:
        return None
    old_counts = [per_day * n for n in core._slots_per_period(observed)]
    counts = [n + extra for n, extra in zip(old_counts, core._slots_per_period(lessons), strict=True)]
    made = core._recalled_features(slots, counts, None, band, rules)
    medians = rules["medians"]
    if lessons:
        if observed:
            made["obs_days"] = core._recalled_features(observed, old_counts, None, band, rules)["obs_days"]
        else:
            made["obs_days"] = max(lessons)
            made["n_lexemes"] = len(VOCAB_LESSONS)
        made["hours_since_last"] = min(lessons) * 24
        made["span_days"] = made["obs_days"] - made["hours_since_last"] / 24
        if sum(old_counts) <= 1 and made["n_sessions"] > 1:
            ages = sorted(lessons)
            if observed:
                ages.append(made["obs_days"])
            made["session_gap_hours"] = median((older - newer) * 24 for newer, older in pairwise(ages))
        size = len(VOCAB_LESSONS)
        attempts = medians["n_attempts"] if observed else 0
        made["n_attempts"] = attempts + size * len(lessons)
        made["n_rows"] = (medians["n_rows"] if observed else 0) + size * len(lessons)
        expected_correct = (attempts + size * planned_days) * made["accuracy"]
        made["accuracy"] = (expected_correct + (correct or 0)) / made["n_attempts"]
    return core._complete_answer_row(made, medians)


def _percent(probability):
    return round(float(probability) * 100, 1)


def _idle_forecast(current, probability, slots, per_day, band, rules):
    rows = [current.to_dict()]
    for offset in range(1, WEEK + 2):
        row = _project(slots, per_day, band, rules, offset=offset, correct=None)
        if row is None:
            break
        rows.append(row)
    risks = [float(probability)]
    if len(rows) > 1:
        risks.extend(core.predict(pd.DataFrame(rows[1:])))
    risks.extend([risks[-1]] * (WEEK + 2 - len(risks)))
    return rows, risks


def _notifications(rows, risks, threshold, alarm_day, recorded_days):
    count = WEEK if alarm_day is None else alarm_day + 1
    notifications = []
    for offset in range(count):
        send = offset == alarm_day
        body, level = "", "none"
        if send:
            week_days = sum(age + offset < WEEK for age in recorded_days)
            body, level = push_reminder(rows[offset], risks[offset], threshold, minutes=1, week_days=week_days)
        notifications.append({"risk": _percent(risks[offset]), "send": send, "level": level,
                              "title": REMINDER_TITLES[level], "body": body})
    return notifications


def _streak_through_yesterday(recorded_days):
    count = 0
    while count + 1 in recorded_days:
        count += 1
    return count


def _day_outcomes(slots, week, day_index, per_day, band, rules, goals, threshold, without_practice, expected_score,
                  *, prior_streak):
    practiced_week = week.copy()
    practiced_week[day_index] = True
    scores = range(len(VOCAB_LESSONS) + 1)
    paths = [None, *scores]
    rows = {}
    for correct in paths:
        if correct is not None:
            rows[correct, "practice"] = _project(slots, per_day, band, rules, offset=0, correct=correct)
            rows[correct, "next"] = _project(slots, per_day, band, rules, offset=1, correct=correct)
        done = sum(week if correct is None else practiced_week)
        for goal in goals[:-1]:
            remaining = goal - done
            if 0 < remaining <= 6 - day_index:
                rows[correct, goal] = _project(slots, per_day, band, rules, offset=remaining,
                                               correct=correct, planned_days=remaining)
    predictions = dict(zip(rows, core.predict(pd.DataFrame(rows.values())), strict=True))

    weekly_goals = range(1, WEEK + 1)
    next_by_goal = {str(goal): {} for goal in weekly_goals}
    for correct in paths:
        next_week = week if correct is None else practiced_week
        done = sum(next_week)
        streak = prior_streak + 1 if next_week[day_index] else 0
        with_practice = predictions[expected_score if correct is None else correct, "next"]
        tomorrow = without_practice if correct is None else with_practice
        send = bool(tomorrow >= threshold)
        for goal in weekly_goals:
            suggest = None
            if send:
                for lower in reversed(goals):
                    projected = predictions.get((correct, lower))
                    if lower < goal and projected is not None and _percent(projected) < _percent(tomorrow):
                        suggest = {"goal_days": lower, "risk": _percent(projected)}
                        break
            morning = {
                "risk": _percent(tomorrow), "send": send, "with_practice": _percent(with_practice),
                "without_practice": _percent(without_practice), "streak": streak,
                "week": next_week, "practice_index": day_index,
                "goal_days": goal, "done_days": done, "left_days": max(0, goal - done), "suggest": suggest,
            }
            if day_index == WEEK - 1:
                morning["previous_week"] = {"done_days": done, "goal_days": goal}
            next_by_goal[str(goal)]["skip" if correct is None else str(correct)] = morning
    after = [_percent(predictions[k, "practice"]) for k in scores]
    return after, next_by_goal


def service_result(current, probability, threshold, *, slots, per_day, band, rules, goals, today_index, assumed_today):
    if today_index is None:
        today_index = datetime.now(KST).weekday()
    recorded_days = set(slots) - ({0} if assumed_today else set())
    week = [today_index - day in recorded_days for day in range(WEEK)]
    prior_streak = _streak_through_yesterday(recorded_days)
    idle_rows, idle = _idle_forecast(current, probability, slots, per_day, band, rules)
    alarm_day = next((day for day in range(WEEK + 1) if idle[day] >= threshold), None)
    evening_day = alarm_day or 0
    notifications = _notifications(idle_rows, idle, threshold, alarm_day, recorded_days)
    evening = notifications[evening_day]
    items = _items()
    expected_score = round(len(items) * current["accuracy"])
    after_today, next_today_by_goal = _day_outcomes(slots, week, today_index, per_day, band, rules, goals,
                                                    threshold, idle[1], expected_score, prior_streak=prior_streak)
    if evening_day:
        day_index = (today_index + evening_day) % WEEK
        observed = {slot + evening_day for slot in recorded_days}
        evening_week = [day_index - day in observed for day in range(WEEK)]
        shifted = [slot + evening_day for slot in slots]
        after, next_by_goal = _day_outcomes(shifted, evening_week, day_index, per_day, band, rules, goals,
                                            threshold, idle[evening_day + 1], expected_score,
                                            prior_streak=_streak_through_yesterday(observed))
    else:
        after, next_by_goal = after_today, next_today_by_goal
    default_goal = min(goals, key=lambda days: abs(days - len(recorded_days)))
    service = {
        "threshold": _percent(threshold),
        "today": {"risk": _percent(probability), "if_practice": after_today[expected_score],
                  "week": week, "today_index": today_index, "streak": prior_streak + int(0 in recorded_days)},
        "alarm": {"days": alarm_day, "risk": evening["risk"], "curve": [_percent(risk) for risk in idle[1:WEEK + 1]]},
        "evening": {"time": "20:30", **evening},
        "history": [{"offset": offset, **notice} for offset, notice in enumerate(notifications)],
        "practice": {"items": items, "after": after, "after_today": after_today},
        "next": next_by_goal[str(default_goal)][str(expected_score)],
    }
    result = {"service": service, "next_by_goal": next_by_goal}
    if evening_day:
        result["next_today_by_goal"] = next_today_by_goal
    return result

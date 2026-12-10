"""휴대폰 저녁 알림 문구와 세기. (Streamlit 없이 단독 테스트 가능).

row        그 확률을 낸 학습자 특성 한 줄 (n_active_days, hours_since_last 등 core 피처 이름)
prob       가장 최근 모델 이탈 확률 (점검 답이 있으면 그 답, 없으면 기록)
threshold  경고 기준 (models/meta.json, 0.42)
돌려주는 값 (message, level). level 이 "none" 이면 알림을 보내지 않아요. 다른 값은 휴대폰 배너의 data-level 이 돼요.

알림 단계 (근거: notebooks/dl/07_error_analysis.ipynb, Val 오류 분석)
| level   | 조건                                          | 대응                  | 근거                          |
|---------|-----------------------------------------------|-----------------------|-------------------------------|
| none    | 위 세 경우가 아님 (이탈 위험 낮음 + 활동 유지) | 알림 없음 (격려 문구만) | 불필요한 개입 방지            |
| light   | 이탈 위험 + 학습 1~2일                         | 짧은 복습 추천         | FP의 76%가 몰린 그룹          |
| coach   | 이탈 위험 + 학습 3일 이상                      | 맞춤 코칭              | 꾸준히 하던 사용자의 이탈 예방 |
| prevent | 위험 낮음 + 학습 4일 이상 + 마지막 연습 24시간 이상 | 학습 패턴 변화 안내 | FN의 57%가 몰린 그룹 보완      |

prevent 조건은 Val에서 비교해 골랐어요: 위험 낮음 + 4일 이상 1,468명 중 399명이 해당하고,
이들의 이탈률은 29.1%로 나머지(17.1%)보다 높아요. Val로 고른 기준이라 최종 모델에서 다시 확인해요.
"""

LIGHT_MAX_DAYS = 2      # 학습 1~2일이면 가벼운 알림
PREVENT_MIN_DAYS = 4    # 위험 낮음이어도 4일 이상 학습한 사용자는 예방 알림 대상
PREVENT_MIN_HOURS = 24  # 마지막 연습 후 이 시간 이상 지나면 예방 알림


def _since_last(hours):
    """24시간 이상일 때만 불러요."""
    return f"마지막 연습 후 {round(hours)}시간이 지났어요."


def push_reminder(row, prob, threshold):
    days = int(row["n_active_days"])
    hours = float(row["hours_since_last"])

    if prob >= threshold:  # core.metrics_at 과 같은 규칙: 기준과 같으면 위험
        if days <= LIGHT_MAX_DAYS:
            return "오늘은 가볍게 5분만 복습해 볼까요? 조금씩 학습 습관을 만들어 보세요.", "light"
        # 3일 이상: 오래 쉬었거나 최근 횟수가 줄었으면 그 이유를 먼저 말해요
        if hours >= PREVENT_MIN_HOURS:
            reason = _since_last(hours) + " "
        elif row.get("sessions_last48h", 0) < row.get("sessions_prev48h", 0):
            reason = "최근 연습 횟수가 줄어들었어요. "
        else:
            reason = ""
        return (f"{reason}{days}일 동안 쌓아 온 학습 습관을 이어 갈 수 있도록 하루 한 번 복습을 추천해요.", "coach")

    if days >= PREVENT_MIN_DAYS and hours >= PREVENT_MIN_HOURS:
        return f"{_since_last(hours)} 꾸준히 이어 온 학습을 다시 시작해 볼까요?", "prevent"

    return "요즘 학습 흐름이 좋아요. 오늘도 한 걸음 이어 가요!", "none"

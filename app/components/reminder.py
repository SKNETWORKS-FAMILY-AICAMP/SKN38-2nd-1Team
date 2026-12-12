"""휴대폰 저녁 알림 문구와 세기. (Streamlit 없이 단독 테스트 가능).

row        그 확률을 낸 학습자 특성 한 줄 (n_active_days, hours_since_last 등 core 피처 이름)
prob       가장 최근 모델 이탈 확률 (점검 답이 있으면 그 답, 없으면 기록)
threshold  경고 기준 (models/meta.json의 GB-R2-02 기준 0.38)
돌려주는 값 (message, level). level 이 "none" 이면 알림을 보내지 않아요. 다른 값은 휴대폰 배너의 data-level 이 돼요.

최종 모델의 검증 학습자 8,969명에게 적용한 결과예요 (models/val_predictions.csv).
| 단계    | 조건                                               | 대응               | 인원    |
|---------|----------------------------------------------------|--------------------|---------|
| light   | 이탈 위험 + 학습 1~2일                             | 짧은 복습 추천     | 5,809명 |
| coach   | 이탈 위험 + 학습 3일 이상                          | 맞춤 코칭          | 1,250명 |
| prevent | 위험 낮음 + 학습 4일 이상 + 마지막 연습 후 24시간 이상 | 학습 패턴 변화 안내 |   326명 |
| none    | 위험 낮음 + (학습 3일 이하 또는 마지막 연습 후 24시간 미만) | 알림 없이 격려 문구 | 1,584명 |

잘못 경고한 유지 학습자(FP)의 73%는 1~2일, 놓친 이탈 학습자(FN)의 63%는 4일 이상 연습했어요
(notebooks/final/02_final_model_interpretation.ipynb 셀 9).
위험이 낮고 4일 이상 연습한 1,379명 중 마지막 연습 후 24시간 이상 지난 326명의 이탈률은
25.5%(83명)였어요. 24시간 미만인 1,053명의 이탈률은 17.0%(179명)였어요.
"""

LIGHT_MAX_DAYS = 2      # 학습 1~2일이면 가벼운 알림
PREVENT_MIN_DAYS = 4    # 위험 낮음이어도 4일 이상 학습한 사용자는 예방 알림 대상
PREVENT_MIN_HOURS = 24  # 마지막 연습 후 이 시간 이상 지나면 예방 알림


def _since_last(hours):
    """24시간 이상일 때만 불러요."""
    return f"마지막 연습 후 {hours:.1f}시간이 지났어요."


def push_reminder(row, prob, threshold, *, minutes=5, week_days=None):
    days = int(row["n_active_days"])
    hours = float(row["hours_since_last"])

    if prob >= threshold:  # core.metrics_at 과 같은 규칙: 기준과 같으면 위험
        if days <= LIGHT_MAX_DAYS:
            return f"오늘은 가볍게 {minutes}분만 복습해 볼까요? 조금씩 학습 습관을 만들어 보세요.", "light"
        # 3일 이상: 오래 쉬었거나 최근 횟수가 줄었으면 그 이유를 먼저 말해요
        if hours >= PREVENT_MIN_HOURS:
            reason = _since_last(hours) + " "
        elif row.get("sessions_last48h", 0) < row.get("sessions_prev48h", 0):
            reason = "최근 연습 횟수가 줄어들었어요. "
        else:
            reason = ""
        if week_days is None:
            oldest_outside_week = row.get("obs_days", 0) > 7
            week_days = min(7, days - int(oldest_outside_week))
        return f"{reason}최근 일주일 중 {week_days}일 연습했어요. 하루 한 번 복습을 추천해요.", "coach"

    if days >= PREVENT_MIN_DAYS and hours >= PREVENT_MIN_HOURS:
        return f"{_since_last(hours)} 꾸준히 이어 온 학습을 다시 시작해 볼까요?", "prevent"

    return "요즘 학습 흐름이 좋아요. 오늘도 한 걸음 이어 가요!", "none"

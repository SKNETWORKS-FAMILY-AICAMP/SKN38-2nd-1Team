"""휴대폰 저녁 알림 문구와 세기. 팀 백엔드 로직은 이 함수 본문만 바꿔 끼우면 돼요 (Streamlit 없이 단독 테스트 가능).

row        그 확률을 낸 학습자 특성 한 줄 (n_active_days, hours_since_last 등 core 피처 이름)
prob       가장 최근 모델 이탈 확률 (점검 답이 있으면 그 답, 없으면 기록)
threshold  경고 기준 (models/meta.json, 0.42)
돌려주는 값 (message, level). level 이 "none" 이면 알림을 보내지 않아요. 다른 값은 휴대폰 배너의 data-level 이 돼요.
"""


def push_reminder(row, prob, threshold):
    if prob >= threshold:  # core.metrics_at 과 같은 규칙: 기준과 같으면 위험
        return f"마지막 연습 후 {round(row['hours_since_last'])}시간이 지났어요. 영단어 한 문제 풀어 볼까요?", "remind"
    return "", "none"

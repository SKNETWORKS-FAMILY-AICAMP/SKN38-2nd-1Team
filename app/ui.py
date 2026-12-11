from html import escape
from pathlib import Path

import streamlit as st

import core
from components.frame import FRAME_CSS

STATIC = Path(__file__).parent / "static"


def load_css():
    # FRAME_CSS 도 문서에 넣어 st.html 의 phone() · .dg-pop · .dg-count 가 바로 되게 한다
    css = STATIC / "style.css"
    st.html(f"<style>{css.read_text(encoding='utf-8')}\n{FRAME_CSS}</style>")


def title(text):
    """운영 화면의 공통 제목과 읽기 크기예요."""
    st.html(OPERATOR_STYLE)
    with st.container(horizontal=True, vertical_alignment="center", key="dg-title"):
        st.title(text, anchor=False, width="content")


OPERATOR_STYLE = """
<style>
[data-testid="stMain"]:has(.st-key-dg-title) { background: var(--bg-stage,var(--st-background-color)); }
[data-testid="stMainBlockContainer"]:has(.st-key-dg-title) {
  --report-gap: clamp(8px, 1.2vh, 16px);
  --report-pad: clamp(14px, 1.48vw, 28px);
  padding-inline: var(--pad-x, clamp(26px, 3.8vw, 72px));
  padding-bottom: var(--report-gap);
  color: var(--ink-primary, var(--st-text-color));
  font-family: var(--font-body, "SUIT", sans-serif);
  font-variant-numeric: tabular-nums;
  & [data-testid="stVerticalBlock"] { gap: var(--report-gap); }
  & [data-testid="stHeading"] :is(h1,h2,h3) { padding: 0; margin: 0; color: inherit; line-height: 1.16; }
  & [data-testid="stHeading"] h1 { font: 700 var(--text-title, clamp(30px,2.35vw,46px))/1.16 var(--font-display, "Dunggeunmiso","SUIT",sans-serif); }
  & [data-testid="stHeading"] h3 { font-size: var(--text-sub, clamp(18px,1.3vw,25px)); }
  & [data-testid="stHeading"]:has(h3) { margin: 0; min-height: calc(1.6 * var(--text-sub,22px)); }
  & [data-testid="stMarkdownContainer"] p { font-size: var(--text-body, clamp(17px,1.22vw,24px)); line-height: 1.38; word-break: keep-all; }
  & :is([data-testid="stCaptionContainer"],[data-testid="stWidgetLabel"],[data-testid="stMetricLabel"],[role="tab"],button,[data-testid="stPageLink"]) p {
    font-size: var(--text-label, clamp(15px,1.02vw,20px)); line-height: 1.3;
  }
  & [data-testid="stCaptionContainer"] { color: var(--ink-muted, var(--st-gray-text-color)); }
  & [data-testid="stMetricValue"] { font-size: var(--text-stat, clamp(24px,2vw,38px)); line-height: normal; }
  & [data-testid="stMetricValue"] [data-testid="stMarkdownContainer"] p { font: inherit; color: inherit; }
  & [data-testid="stMetric"] { gap: 2px; }
  & [data-testid="stTabs"] [role="tablist"] { gap: clamp(16px,2.4vw,46px); }
  & [data-testid="stTabs"] [role="tab"] { height: clamp(35px,4.2vh,48px); font-weight: 700; }
  & [data-testid="stTabs"] [role="tabpanel"] { padding-top: var(--report-gap); }
  & :is(.st-key-kg-ops-chart,.st-key-kg-evidence-models,.st-key-kg-inference-table,.st-key-kg-population,
        .st-key-kg-diagnosis,.st-key-kg-diag-evidence,.st-key-coach_now,.st-key-coach_push,.st-key-kg-coach-empty) {
    padding: var(--report-pad); border: 0; border-radius: var(--radius-card,22px);
    background: var(--bg-surface, var(--st-background-color));
  }
  & :is(.st-key-kg-ops-decision,.st-key-kg-evidence-threshold,.st-key-kg-inference-summary) {
    padding: var(--report-gap) var(--report-gap) var(--report-gap) 0;
  }
  & :is(.st-key-kg-report-hero,.st-key-kg-diag-scores) [data-testid="stMetricValue"] {
    font: 800 var(--text-hero, clamp(78px,6.7vw,132px)) var(--font-body,"SUIT",sans-serif);
    letter-spacing: -.055em; color: var(--accent-keep, var(--st-green-text-color));
  }
  & .st-key-kg-diag-scores [data-testid="stColumn"]:has(.dg-gauge-track .risk) [data-testid="stMetricValue"] { color: var(--accent-risk,var(--st-red-text-color)); }
  & .st-key-kg-report-hero [data-testid="stMetricLabel"] p { font-weight: 800; }
  & :is(.st-key-kg-decision-stats,.st-key-kg-population) { display: grid; gap: var(--report-gap); }
  & .st-key-kg-decision-stats { grid-template-columns: repeat(3,minmax(0,1fr)); }
  & .st-key-kg-population { grid-template-columns: repeat(4,minmax(0,1fr)); }
  & .st-key-dg-stage {
    --dg-phone-h: min(820px, calc(100dvh - var(--kg-nav-h,66px) - 4 * var(--report-gap) - 12px));
    gap: var(--gap-stage,clamp(24px,3vw,60px)); flex-wrap: nowrap; align-items: flex-start;
  }
  & .st-key-dg-stage > :has(> .st-key-dg-stage-text) { flex: 1 1 0; min-width: 0; }
  & .st-key-dg-stage > :has(> .st-key-dg-stage-phone) { position: static; flex: 0 0 auto; }
  & .st-key-dg-cards { grid-template-columns: minmax(0, .82fr) minmax(0, 1.18fr); gap: var(--report-gap); }
  & .st-key-dg-scns { grid-template-columns: repeat(3,minmax(0,1fr)); gap: var(--report-gap); }
  & .dg-big { font-size: var(--text-hero,clamp(78px,6.7vw,132px)); line-height: .98; letter-spacing: -.05em; color: var(--accent-keep,var(--st-green-text-color)); }
  & .dg-big.risk { color: var(--accent-risk,var(--st-red-text-color)); }
  & .dg-big small { font-size: var(--text-label,18px); letter-spacing: 0; }
  & .dg-notif { margin: 0; max-width: none; border: 0; background: var(--bg-surface-2,var(--st-secondary-background-color)); }
  & .dg-notif p, & .dg-scn .lbl, & .dg-bars :is(p,span) { font-size: var(--text-label,18px); line-height: 1.35; }
  & :is(.dg-notif .dg-notif-head,.dg-gauge-track b span,.dg-gauge-scale,.dg-coach-pair,[data-testid="stSelectbox"] input) {
    font-size: var(--text-label,18px);
  }
  /* Streamlit은 배지의 글자 크기를 인라인으로 지정해요. */
  & .stMarkdownBadge { font-size: var(--text-label,18px) !important; }
  & .dg-bars { gap: var(--report-gap); }
  & .kg-report-table { width: 100%; border-collapse: collapse; color: var(--ink-primary,var(--st-text-color)); }
  & .kg-report-table :is(th,td) {
    text-align: right; padding: clamp(4px,.72vh,8px) .5em; border: 0;
    font-size: var(--text-label,clamp(15px,1.02vw,20px)); line-height: 1.3; word-break: keep-all;
  }
  & .kg-report-table th:first-child { text-align: left; }
  & .kg-report-table thead th { font-weight: 700; color: var(--ink-muted,var(--st-gray-text-color)); }
  & .kg-report-table tbody tr { border-top: 1px solid var(--divider-strong,var(--st-border-color)); }
  & .kg-report-table tbody th { font-weight: 700; }
  & .kg-report-table td { font-weight: 700; }
  & .st-key-kg-inference-table { padding-block: clamp(6px,.72vh,10px); }
  & .st-key-kg-inference-table .kg-report-table :is(th,td) {
    text-align: left; line-height: 1.2; padding-block: clamp(3px,.5vh,6px);
  }
  & .st-key-kg-inference-table .kg-report-table td { font-weight: 500; }
  & .st-key-kg-inference-table .kg-report-table td:last-child { font-weight: 800; color: var(--accent-keep,var(--st-green-text-color)); }
  & .kg-report-table tr[data-status="불일치"] { background: var(--accent-risk-soft,var(--st-red-background-color)); }
  & .st-key-kg-inference-table .kg-report-table tr[data-status="불일치"] td:last-child { color: var(--accent-risk,var(--st-red-text-color)); }
}
@media (max-height: 760px) {
  [data-testid="stMainBlockContainer"]:has(.st-key-kg-inference-table) {
    & .st-key-kg-inference-summary { padding-block: 0; }
    & .st-key-kg-inference-table .kg-report-table :is(th,td) { padding-block: 3px; }
  }
}
@media (max-width: 820px) {
  [data-testid="stMainBlockContainer"]:has(.st-key-dg-title) {
    & .st-key-dg-stage { flex-wrap: wrap; }
    & .st-key-dg-stage > :has(> .st-key-dg-stage-text) { flex-basis: 100%; }
    & .st-key-kg-population { grid-template-columns: repeat(2,minmax(0,1fr)); }
    & :is(.st-key-dg-cards,.st-key-dg-scns) { grid-template-columns: 1fr; }
  }
}
</style>
"""


def report_table(rows, *, label):
    """열 이름과 행 제목을 화면 읽기 도구로도 확인할 수 있는 작은 비교표예요."""
    columns = list(rows[0])
    heads = "".join(f'<th scope="col">{escape(col)}</th>' for col in columns)
    body = []
    for row in rows:
        name = escape(str(row[columns[0]]))
        values = "".join(f"<td>{escape(str(row[col]))}</td>" for col in columns[1:])
        status = f' data-status="{escape(str(row["판정"]))}"' if "판정" in row else ""
        body.append(f'<tr{status}><th scope="row">{name}</th>{values}</tr>')
    st.html(f'<table class="kg-report-table" aria-label="{escape(label)}"><thead><tr>{heads}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table>')


def stage(text):
    """세 화면 공용 칸: 왼쪽 = 제목 + 설명 · 엔진 · 결과, 오른쪽 = 휴대폰(화면 높이에 맞춰 커지고 붙어 있음).
    → (left, right). 제목 윗선 = 휴대폰 윗선."""
    with st.container(horizontal=True, gap="medium", key="dg-stage"):
        left = st.container(key="dg-stage-text")
        right = st.container(key="dg-stage-phone", width="content")
    with left:
        title(text)
    return left, right


# 표정 이름마다 홈 흐름과 같은 킵고 그림을 써요.
MASCOT_POSE = {"basic": "cheer", "happy": "hello", "worried": "worried", "cheer": "leap", "sleepy": "note-down"}


def _mascot_file(mood):
    return STATIC / "img" / "start" / f"pose-{MASCOT_POSE[mood]}.webp"


def mascot_url(mood="basic"):
    """CCv2 · st.html 안 <img src> 용 주소 (config.toml enableStaticServing)."""
    return "app/static/" + _mascot_file(mood).relative_to(STATIC).as_posix()


def mascot(mood="basic", width=72):
    st.image(str(_mascot_file(mood)), width=width, alt="")


def coach(text, mood="basic"):
    """킵고 말풍선. 반말은 여기와 알림 미리보기에서만 쓴다."""
    with st.container(horizontal=True, vertical_alignment="center"):
        mascot(mood)
        st.markdown(f'<div class="dg-bubble">\n\n{text}\n\n</div>', unsafe_allow_html=True)


def risk_badge(prob, threshold):
    if prob >= threshold:
        st.badge("이탈 위험", icon=":material/warning:", color="red")
    else:
        st.badge("유지 예상", icon=":material/check_circle:", color="green")


def noncausal_note():
    st.caption("모델 예측끼리 비교한 값이에요. 실험으로 잰 효과가 아니에요.")


def pct(x):
    return "계산 불가" if x is None else f"{x * 100:.1f}%"


# 모델 입력 열 → (사람 말 라벨, 단위, 소수 자리). 화면에 원시 소수가 보이지 않게 열마다 반올림한다
FEATURES = {
    "n_sessions": ("전체 연습", "번", 0), "n_rows": ("학습 기록", "줄", 0), "n_attempts": ("문제 시도", "번", 0),
    "n_lexemes": ("연습한 어휘", "개", 0), "n_active_days": ("연습한 날", "일", 0),
    "hours_since_last": ("마지막 연습 후", "시간", 1), "obs_days": ("첫 기록 후", "일", 1),
    "session_gap_hours": ("연습 사이 보통 간격", "시간", 1),
    "span_days": ("첫 기록부터 마지막 기록까지", "일", 1), "sessions_per_active_day": ("연습한 날 평균", "번", 1),
    "sessions_last48h": ("최근 48시간 연습", "번", 0), "sessions_prev48h": ("그 전 48시간 연습", "번", 0),
    "accuracy": ("정답률", "%", 0), "hist_seen_max": ("한 어휘 최대 노출", "번", 0),
    "hist_accuracy": ("누적 정답률", "%", 0), "delta_median_days": ("어휘 복습 간격", "일", 1),
    "n_languages": ("학습한 언어", "개", 0),
}


def feature_value(feature, value):
    """37.333056 → "37.3시간", 0.909091 → "91%", 1.058831 → "1.1일"."""
    if isinstance(value, str):
        return value
    if feature == "session_gap_hours" and value != value:
        return "간격 없음"
    _, unit, digits = FEATURES.get(feature, (feature, "", 1))
    value = float(value) * (100 if unit == "%" else 1)
    number = f"{value:,.{digits}f}"
    return (number if unit == "시간" else number.removesuffix(".0")) + unit


def big_number(prob, label, *, risk=False):
    """현재 답의 예측 확률과 출처예요."""
    st.html(f'<p class="dg-big{" risk" if risk else ""}"><small>{escape(label)}</small>{pct(prob)}</p>',
            width="content")


def gauge(prob, threshold, before=None, compact=False):
    """0~100% 막대 + 경고 기준 눈금. before 가 있으면 바꾸기 전 위치를 옅은 칸으로 남긴다."""
    side = "left" if threshold < 0.2 else "right" if threshold > 0.8 else "mid"
    said = f"{pct(prob)}, 경고 기준 {pct(threshold)}" + (f", 바꾸기 전 {pct(before)}" if before is not None else "")
    ghost = "" if before is None else f'<s style="width: {before:.1%}"></s>'
    scale = "" if compact else '<p class="dg-gauge-scale"><span>0%</span><span>100%</span></p>'
    st.html(f'<div class="dg-gauge{" compact" if compact else ""}" role="img" aria-label="확률 막대: {said}">'
            f'<div class="dg-gauge-track">{ghost}<i class="{"risk" if prob >= threshold else "keep"}" style="width: {prob:.1%}"></i>'
            f'<b class="{side}" style="left: {threshold:.1%}"><span>기준 {pct(threshold)}</span></b></div>{scale}</div>')


def contrib_bars(items):
    """기여도 방향을 글로 쓰고, 가장 크게 작용한 입력을 기준으로 막대 길이를 맞춰요."""
    scale = max((abs(item["shap"]) for item in items), default=0)
    rows = []
    for index, item in enumerate(items):
        way = "up" if item["shap"] > 0 else "down"
        width = abs(item["shap"]) / scale if scale else 0
        value = feature_value(item["feature"], item["value"])
        rows.append(
            f'<li class="dg-rise" style="--d: {index}"><p><b>{escape(item["label"])} {escape(value)}</b>'
            f'<em class="{way}">{escape(item["direction"])}</em></p>'
            f'<span class="dg-bar" aria-hidden="true"><i class="{way}" style="width: {width:.0%}"></i></span></li>')
    st.html(f'<ul class="dg-bars">{"".join(rows)}</ul>')


def _inference_prediction(X, threshold):
    try:
        probability = float(core.predict(X)[0])
        if not 0 <= probability <= 1:
            raise ValueError("예측 확률이 0~100% 범위를 벗어났어요.")
    except (ValueError, TypeError, IndexError, KeyError, RuntimeError) as error:
        return None, None, f"모델 추론 오류 · {error}"
    verdict = "이탈 위험" if probability >= threshold else "유지 예상"
    return probability, verdict, f"{verdict} · {pct(probability)}"


def inference_cases():
    """모델 기본 기준으로 정상·경계·예외 입력을 다시 실행하고 각 결과를 돌려줘요."""
    threshold = core.load_meta()["threshold"]
    rules = core.answer_rules()
    rare = rules["count_p99"][0] + 1
    outside = rules["count_max"][0] + 1
    # 사례명, 시간대, 기간별 횟수, 언어, 정답률 구간, 기대 결과
    cases = [
        ("꾸준한 연습", list(range(6)), [10, 10, 3], 1, 2, "유지 예상"),
        ("오래된 연습 한 번", [3], [0, 1, 0], 1, 1, "이탈 위험"),
        ("상위 1%선 초과", [0], [rare, 0, 0], 1, None, "rare_count_0"),
        ("관측 최댓값 초과", [0], [outside, 0, 0], 1, None, "count_out_of_range_0"),
        ("선택한 칸과 횟수 모순", [0, 1], [1, 0, 0], 1, None, "too_few_sessions_0"),
        ("빈 기간에 횟수 입력", [0], [1, 2, 0], 1, None, "count_without_slot_1"),
        ("시간대 기억 안 남", None, [None, None, None], None, None, "unknown_slots"),
        ("연습 횟수 기억 안 남", [0], [None, 0, 0], 1, None, "unknown_count_0"),
        ("직전 96시간 기록 없음", [4], [0, 0, 1], 1, None, "no_recent_activity"),
        ("언어 0개", [0], [1, 0, 0], 0, None, "형식 오류"),
        ("언어 6개", [0], [6, 0, 0], 6, None, "languages_out_of_range"),
        ("횟수에 소수 입력", [0], [1.5, 0, 0], 1, None, "형식 오류"),
        ("횟수에 음수 입력", [0], [-1, 0, 0], 1, None, "형식 오류"),
        ("언어 수에 음수 입력", [0], [1, 0, 0], -1, None, "형식 오류"),
        ("횟수에 글자 입력", [0], ["두 번", 0, 0], 1, None, "형식 오류"),
        ("횟수에 NaN 입력", [0], [float("nan"), 0, 0], 1, None, "형식 오류"),
    ]
    reasons = {
        "rare_count_0": "드문 횟수 안내 후 예측", "count_out_of_range_0": "기간별 관측 최댓값 초과",
        "too_few_sessions_0": "선택한 칸보다 적은 횟수", "count_without_slot_1": "빈 기간에 횟수 입력",
        "unknown_slots": "시간대 기억 안 남", "unknown_count_0": "횟수 기억 안 남",
        "no_recent_activity": "직전 96시간 기록 없음", "languages_out_of_range": "관측 언어 수 초과",
        "sessions_exceed_imputed_rows": "대체한 기록 행 수보다 많은 세션",
        "unobserved_accuracy_band": "학습 사례가 없는 정답률 구간",
    }
    rows = []
    for name, slots, counts, languages, band, expected in cases:
        try:
            X, _, warnings = core.features_from_answers(slots, counts, languages, band)
        except ValueError as error:
            result = str(error)
            passed = expected == "형식 오류"
        else:
            if X is None:
                result = "보류 · " + reasons.get(warnings[0], warnings[0])
                passed = expected in warnings and expected != "rare_count_0"
            else:
                _, verdict, result = _inference_prediction(X, threshold)
                passed = expected == verdict or (
                    verdict is not None and expected == "rare_count_0" and expected in warnings
                )
                if verdict is not None and warnings:
                    result += " · " + reasons.get(warnings[0], warnings[0])
        slot_text = "모름" if slots is None else ",".join(map(str, slots))
        count_text = "/".join("?" if count is None else str(count) for count in counts)
        band_text = "건너뜀" if band is None else str(band + 1)
        rows.append({
            "경우": name, "입력 요약": f"칸 {slot_text} · {count_text}회 · 언어 {languages if languages is not None else '모름'} · 구간 {band_text}",
            "결과": result, "기대 동작": reasons.get(expected, expected), "맞음 여부": "통과" if passed else "불일치",
        })
    val = core.load_val().merge(core.load_table(), on=["user_id", "churn"], validate="1:1")
    sample = val.loc[(val["n_sessions"] == 1) & val["session_gap_hours"].isna()].head(1)
    if sample.empty:
        result, passed = "검증셋에 해당하는 기록이 없어요.", False
    else:
        probability, _, result = _inference_prediction(sample[core.features()], threshold)
        passed = probability is not None and abs(probability - sample["prob"].iat[0]) <= 1e-12
    rows.append({"경우": "연습 간격이 빈 검증 기록", "입력 요약": "한 번만 연습해 간격을 잴 수 없어요.",
                 "결과": result, "기대 동작": "저장된 검증 확률과 일치", "맞음 여부": "통과" if passed else "불일치"})
    return rows

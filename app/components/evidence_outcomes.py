"""검증 집단의 알림 정책과 시험 성능을 상세 화면에 표시해요."""
from html import escape
from math import ceil
from pathlib import Path

import streamlit as st

import core
from components import reminder
from components.site import pct


def load_style():
    st.html(Path(__file__).resolve().parents[1] / "static" / "outcomes.css")


@st.cache_data(show_spinner=False)
def preventive_groups(threshold):
    columns = ["user_id", "churn", "n_active_days", "hours_since_last"]
    val = core.load_val()[["user_id", "prob"]].merge(
        core.load_table()[columns], on="user_id", validate="one_to_one"
    )
    eligible = val.loc[(val.prob < threshold) & (val.n_active_days >= reminder.PREVENT_MIN_DAYS)]
    long_gap = eligible.hours_since_last >= reminder.PREVENT_MIN_HOURS
    return [(len(rows), int(rows.churn.sum())) for rows in (eligible.loc[long_gap], eligible.loc[~long_gap])]


def share_chart(rows, axis_end, label, steps=4):
    """모든 막대에 같은 원점과 축을 쓰고 값과 방향을 글자로도 보여 줘요."""
    ticks = "".join(f"<span>{pct(axis_end * i / steps)}</span>" for i in range(steps + 1))
    items = []
    for name, share, side, detail in rows:
        items.append(
            f'<li><span class="out-name">{escape(name)}</span>'
            f'<span class="out-track"><i class="out-{side}" style="width:{100 * share / axis_end:.4f}%"></i></span>'
            f'<strong>{pct(share)}</strong><span class="out-side">{escape(detail)}</span></li>'
        )
    st.html(
        f'<figure class="out-shares" aria-label="{escape(label)}">'
        f'<div class="out-axis" aria-hidden="true">{ticks}</div><ul>{"".join(items)}</ul></figure>'
    )


def importance_chart(shap):
    top = sorted(shap["mean_abs"], key=lambda row: row["mean_abs"], reverse=True)[:8]
    shares = []
    for row in top:
        corr = row["direction_corr"]
        if corr is None or corr == 0:
            color, direction = "neutral", "방향이 뚜렷하지 않아요"
        elif corr > 0:
            color, direction = "risk", "값이 클수록 이탈 쪽"
        else:
            color, direction = "keep", "값이 클수록 유지 쪽"
        shares.append((row["label"], row["share"], color, direction))
    axis_end = max(1, ceil(max(row[1] for row in shares) * 20)) / 20
    share_chart(shares, axis_end, "전체 예측 근거 중 영향이 큰 여덟 가지의 비중")


def confusion_matrix(counts):
    st.html(
        '<table class="out-matrix" aria-label="시험 데이터 혼동행렬"><thead><tr>'
        '<th scope="col">실제 결과</th><th scope="col">이탈 위험으로 예측</th>'
        '<th scope="col">위험 낮음으로 예측</th></tr></thead><tbody>'
        f'<tr><th scope="row">실제 이탈</th><td class="out-right"><b>{counts["tp"]:,}</b>미리 찾음</td>'
        f'<td class="out-wrong"><b>{counts["fn"]:,}</b>놓친 이탈자</td></tr>'
        f'<tr><th scope="row">실제 유지</th><td class="out-wrong"><b>{counts["fp"]:,}</b>헛경보</td>'
        f'<td class="out-right"><b>{counts["tn"]:,}</b>유지로 맞힘</td></tr></tbody></table>'
    )


def errors_chart(rows):
    largest = max(max(row["fn"], row["fp"]) for row in rows)
    limit = max(250, ceil(largest / 250) * 250)
    groups = []
    for row in rows:
        bars = []
        for key, css, name in (("fp", "warn", "헛경보"), ("fn", "risk", "놓친 이탈자")):
            count = row[key]
            bars.append(
                f'<div class="out-col out-{css}" style="height:{100 * count / limit:.4f}%" '
                f'aria-label="{name} {count:,}명"><b>{count:,}</b></div>'
            )
        groups.append(
            f'<div class="out-group"><div class="out-pair">{"".join(bars)}</div>'
            f'<strong>학습 {escape(row["segment"])}</strong></div>'
        )
    ticks = "".join(f"<span>{round(limit * i / 4):,}</span>" for i in range(4, -1, -1))
    st.html(
        '<figure class="out-errors" aria-label="검증 데이터의 학습일별 오류 건수">'
        '<figcaption><span><i class="out-key out-warn"></i>헛경보</span>'
        '<span><i class="out-key out-risk"></i>놓친 이탈자</span></figcaption>'
        f'<div class="out-errplot"><div class="out-ticks" aria-hidden="true">{ticks}</div>'
        f'<div class="out-groups">{"".join(groups)}</div></div></figure>'
    )


def outcome_kpis(meta):
    counts = meta["confusion"]["test"]
    tp, fn, fp, tn = (counts[k] for k in ("tp", "fn", "fp", "tn"))
    total = tp + tn + fn + fp
    return [
        ("이탈 F1", f'{meta["test"]["f1"]:.4f}', f'모두 이탈 기준선 {meta["baseline"]["test"]["f1"]:.4f}'),
        ("재현율", pct(tp / (tp + fn)), f"{tp:,} / {tp + fn:,}명"),
        ("정밀도", pct(tp / (tp + fp)), f"{tp:,} / {tp + fp:,}건"),
        ("ROC-AUC", f'{meta["test"]["roc_auc"]:.4f}', f"정확도 {pct((tp + tn) / total)}"),
    ]


def kpi_strip(metrics):
    cards = "".join(
        f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd><dd>{escape(detail)}</dd></div>"
        for label, value, detail in metrics
    )
    st.html(f'<dl class="out-kpis">{cards}</dl>')

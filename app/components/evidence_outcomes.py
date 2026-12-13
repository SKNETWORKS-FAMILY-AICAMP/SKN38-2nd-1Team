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
        f'<div class="out-axis" aria-hidden="true"><div>{ticks}</div></div><ul>{"".join(items)}</ul></figure>'
    )


def importance_chart(shap):
    top = sorted(shap["mean_abs"], key=lambda row: row["mean_abs"], reverse=True)[:8]
    shares = []
    for row in top:
        corr = row["direction_corr"]
        if corr is None or corr == 0:
            color, direction = "neutral", "상관 방향 불분명"
        elif corr > 0:
            color, direction = "risk", "양의 상관 · 이탈 방향"
        else:
            color, direction = "keep", "음의 상관 · 유지 방향"
        shares.append((row["label"], row["share"], color, direction))
    axis_end = max(1, ceil(max(row[1] for row in shares) * 20)) / 20
    share_chart(shares, axis_end, "SHAP 중요도 상위 피처 8개의 기여 비중")

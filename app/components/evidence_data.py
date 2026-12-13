from datetime import datetime, timezone

import streamlit as st

import config
import core
from components import showcase_charts


PROJECT = "https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN38-2nd-1Team/blob/main"
FINAL_NOTEBOOK = f"{PROJECT}/notebooks/final/01_final_model_selection.ipynb"
FEATURE_GROUPS = {
    "활동량": ("n_sessions", "n_rows", "n_attempts", "n_active_days", "sessions_per_active_day"),
    "최근성": ("hours_since_last", "obs_days", "span_days", "sessions_last48h", "sessions_prev48h"),
    "간격": ("session_gap_hours", "gap_missing", "delta_median_days"),
    "정답률": ("accuracy", "hist_accuracy"),
    "어휘·언어": ("n_lexemes", "hist_seen_max", "n_languages"),
}
GREEN = "#0A7534"
GRAY = "#5C5C5C"


def reading_style():
    st.html(config.BASE / "static" / "model_data.css")


def plot(chart, height, description):
    styled = (chart.properties(height=height)
              .configure_axis(labelFontSize=16, titleFontSize=16, labelColor=GRAY, titleColor=GRAY,
                              gridColor="#E6E6E6", labelPadding=7, titlePadding=12)
              .configure_legend(labelFontSize=16, titleFontSize=16, orient="top", symbolStrokeWidth=3)
              .configure_view(stroke=None))
    st.altair_chart(styled, width="stretch", theme=None, alt=description)


def window():
    period = core.load_meta()["answer_window"]
    stamps = (period["first_record_utc"], period["reference_utc"], showcase_charts.facts()["funnel"]["last_utc"])
    return tuple(datetime.fromisoformat(stamp).astimezone(timezone.utc) for stamp in stamps)

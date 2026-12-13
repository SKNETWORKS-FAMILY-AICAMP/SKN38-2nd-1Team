from hashlib import sha256
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

import config
import core
from components.evidence_data import GRAY, GREEN
from components.site import pct


@st.cache_data
def comparison_models():
    readme = (config.BASE.parent / "README.md").read_text(encoding="utf-8")
    tables = (part.strip().splitlines() for part in readme.split("\n\n") if part.strip().startswith("|"))
    table = next(lines for lines in tables if {"모델", "임계값", "F1", "Recall"} <=
                 {cell.strip() for cell in lines[0].split("|")})
    cells = [line.strip().strip("|").replace("**", "").split("|") for line in table]
    headers = [name.strip() for name in cells[0]]
    n_churn = int(core.load_val()["churn"].sum())
    rows = []
    for values in cells[2:]:
        row = dict(zip(headers, (value.strip() for value in values), strict=True))
        name = row["모델"]
        caught = round(float(row["Recall"]) * n_churn)
        rows.append({"모델": name, "기준": float(row["임계값"]), "F1": float(row["F1"]), "재현율": caught / n_churn})
    return pd.DataFrame(rows)


def threshold_comparison(frame, chosen):
    selected = frame.set_index("기준").loc[[chosen, .5]]
    cards = []
    for (threshold, score), tag in zip(selected.iterrows(), ("선택", "기본값"), strict=True):
        values = (("F1", f"{score['F1']:.4f}"), ("재현율", pct(score["재현율"])),
                  ("놓친 이탈자", f"{score['FN']:,.0f}명"),
                  ("유지 학습자에게 보낸 헛경보", f"{score['FP']:,.0f}건"))
        items = "".join(f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in values)
        cards.append(f'<div><h3>이탈 위험 분류 임계값 {threshold:.2f} <small>{tag}</small></h3><dl>{items}</dl></div>')
    st.html('<div class="ev-thresholds">' + "".join(cards) + "</div>")
    picked, usual = selected.iloc[0], selected.iloc[1]
    st.markdown(f"**{chosen:.2f} 선택 시 놓친 이탈자 {usual.FN - picked.FN:,.0f}명 감소 · "
                f"헛경보 {picked.FP - usual.FP:,.0f}건 증가**")


def threshold_chart(frame, chosen):
    metrics = ["F1", "재현율", "정밀도"]
    long = frame.melt(id_vars="기준", value_vars=metrics, var_name="지표", value_name="값").dropna(subset=["값"])
    long["표시"] = [f"{value:.4f}" if name == "F1" else pct(value)
                  for name, value in zip(long["지표"], long["값"], strict=True)]
    scale = alt.Scale(domain=[float(frame["기준"].min()), float(frame["기준"].max())], nice=False, zero=False)
    x = alt.X("기준:Q", title="이탈 위험 분류 임계값 (예측 확률)", scale=scale,
              axis=alt.Axis(values=[.05, .25, chosen, .50, .75, .95], format=".2f"))
    yscale = alt.Scale(domain=[0, 1])
    colors = alt.Scale(domain=metrics, range=[GREEN, "#1B6FBD", "#9A4300"])
    curves = alt.Chart(long).encode(
        x=x, y=alt.Y("값:Q", title="지표 값", scale=yscale, axis=alt.Axis(format=".0%")),
        color=alt.Color("지표:N", scale=colors, legend=alt.Legend(title=None)),
        tooltip=[alt.Tooltip("기준:Q", title="이탈 위험 분류 임계값", format=".2f"), "지표:N", alt.Tooltip("표시:N", title="값")],
    )
    solid = curves.transform_filter(alt.datum["지표"] != "정밀도").mark_line(strokeWidth=3)
    precision = curves.transform_filter(alt.datum["지표"] == "정밀도").mark_line(strokeWidth=3, strokeDash=[7, 4])
    focus = frame.loc[frame["기준"].isin([chosen, .5])].copy()
    focus["표시"] = [f"{value:.2f} {'선택' if value == chosen else '기본값'}" for value in focus["기준"]]
    markers = alt.Chart(focus).encode(x=x)
    rules = markers.mark_rule(color=GRAY, strokeDash=[4, 4], strokeWidth=1.5)
    points = markers.mark_point(size=110, color=GREEN, filled=True, stroke="white").encode(
        y=alt.Y("F1:Q", scale=yscale))
    picked = markers.transform_filter(alt.datum["기준"] == chosen).mark_text(
        align="right", baseline="top", color=GREEN, dx=-6, dy=5, fontSize=16, fontWeight="bold")
    usual = markers.transform_filter(alt.datum["기준"] == .5).mark_text(
        align="left", baseline="top", color=GRAY, dx=6, dy=5, fontSize=16, fontWeight="bold")
    return solid + precision + rules + points + picked.encode(y=alt.value(0), text="표시:N") + usual.encode(y=alt.value(0), text="표시:N")


def model_bars(rows, baseline, chosen):
    parts = []
    for row in rows.to_dict("records"):
        name, f1 = row["모델"], row["F1"]
        selected = name.split(" (")[0] == chosen
        parts.append(
            f'<tr class="{"ev-picked" if selected else ""}"><th scope="row">{escape(name)}</th>'
            f'<td class="ev-visual"><div class="ev-track" aria-hidden="true"><i style="width:{f1 * 100}%"></i></div></td>'
            f'<td>{f1:.4f}</td><td>{row["기준"]:.2f}</td><td>{pct(row["재현율"])}</td></tr>'
        )
    st.html(f"""
        <div class="ev-comparison" style="--baseline:{baseline * 100}%">
        <table aria-label="검증 세트 F1, 이탈 위험 분류 임계값과 재현율로 비교한 아홉 모델"><thead><tr>
        <th>모델</th><th class="ev-visual">검증 세트 F1 · 0부터 1까지</th><th>F1</th><th>이탈 위험 분류 임계값</th><th>재현율</th>
        </tr></thead><tbody>{''.join(parts)}</tbody></table></div>""")


def loss_chart(curve):
    frame = pd.DataFrame({"나무": curve["n_trees"], "학습": curve["train_logloss"], "검증": curve["val_logloss"]})
    long = frame.melt(id_vars="나무", var_name="데이터", value_name="손실")
    long["끝값"] = [f"{name} {loss:.4f}" for name, loss in zip(long["데이터"], long["손실"], strict=True)]
    curves = alt.Chart(long).encode(
        x=alt.X("나무:Q", title="트리 개수", scale=alt.Scale(zero=False),
                axis=alt.Axis(grid=False, values=[1, 100, 200, int(frame["나무"].iloc[-1])])),
        y=alt.Y("손실:Q", title="로그 손실 · 축 확대", scale=alt.Scale(zero=False, padding=18),
                axis=alt.Axis(format=".2f", gridColor="#e9eeea", tickCount=5)),
        color=alt.Color("데이터:N", scale=alt.Scale(domain=["학습", "검증"], range=[GRAY, GREEN]),
                        legend=None),
        tooltip=[alt.Tooltip("나무:Q", title="트리 개수", format="d"), "데이터:N", alt.Tooltip("손실:Q", format=".4f")],
    )
    train = curves.transform_filter(alt.datum["데이터"] == "학습").mark_line(strokeWidth=3, strokeDash=[7, 4])
    validation = curves.transform_filter(alt.datum["데이터"] == "검증").mark_line(strokeWidth=3)
    ends = curves.transform_filter(alt.datum["나무"] == int(frame["나무"].iloc[-1]))
    labels = ends.encode(text="끝값:N")
    train_label = labels.transform_filter(alt.datum["데이터"] == "학습").mark_text(
        align="right", dx=-4, dy=12, fontSize=14, fontWeight="bold")
    validation_label = labels.transform_filter(alt.datum["데이터"] == "검증").mark_text(
        align="right", dx=-4, dy=-12, fontSize=14, fontWeight="bold")
    return train + validation + train_label + validation_label


def model_digest():
    return sha256(config.MODEL_FILE.read_bytes()).hexdigest()

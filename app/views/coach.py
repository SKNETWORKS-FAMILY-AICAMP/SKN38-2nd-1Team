from html import escape

import streamlit as st

import core
import ui
from components.frame import CLOSE_SVG, FRAME_CSS, phone
from components.home import VOCAB_LESSONS

state = st.session_state
diagnosis = state["diagnosis"]

if diagnosis is None:
    ui.title("학습 코칭")
    with st.container(key="kg-coach-empty", horizontal=True, vertical_alignment="center", gap="medium", width=720):
        ui.mascot("sleepy", width=112)
        with st.container():
            st.markdown("**아직 진단한 학습 습관이 없어요**")
            st.write("질문에 답하거나 예시 학습자를 고르면 그 답에 맞춘 코칭을 보여 드려요.")
            if st.button("나도 해 보기", type="primary", key="coach_try"):
                st.switch_page("views/diagnose.py")
    st.stop()

# 휴대폰 속 "가지 마" 창: 버튼은 JS 가 data-state 만 바꾸고, 보이는 칸은 CSS 가 고른다 (Python 으로 안 돌아감)
# 버튼 모양은 공용 .dg-btn (components/frame.css). 유지 예상이면 칭찬 장면(keep)부터 보여 준다
review = VOCAB_LESSONS["review"]
choices = "".join(f"<span>{escape(choice)}</span>" for choice in review["choices"])
solution = (
    '<details><summary>정답과 풀이</summary>'
    f'<p>정답 · <strong>{escape(review["answer"])}</strong></p><p>{escape(review["explanation"])}</p></details>'
)
PANELS = [
    ("ask", "worried", "걱정하는 킵고", "잠깐만, 가지 마!", "이 레슨만 끝내면 오늘 칸에 불꽃이 켜져.",
     [("primary", "stay", "계속 학습하기"), ("text danger", "quit", "그만하기")]),
    ("stay", "happy", "웃는 킵고", "좋아, 끝까지 같이 가자!", review["hint"],
     [("text", "ask", "처음 장면 다시 보기")]),
    ("quit", "worried", "걱정하는 킵고", "알았어… 오늘은 여기까지.", "그래도 내일 꼭 다시 와 줘. 기다리고 있을게.",
     [("primary", "stay", "다시 계속하기"), ("text", "ask", "처음 장면 다시 보기")]),
    ("keep", "happy", "웃는 킵고", "오늘도 수고했어!", "요즘 흐름 좋아. 오늘은 푹 쉬고 내일 또 보자.",
     [("text", "ask", "위험할 때 뜨는 창 보기")]),
]
SHEET = "".join(
    f'<section class="dg-go-panel" data-for="{name}"><img src="{ui.mascot_url(mood)}" alt="{alt}">'
    f'<h3 tabindex="-1">{title}</h3><p>{escape(line)}</p>'
    + (solution if name == "stay" else "")
    + "".join(f'<button type="button" class="dg-btn wide {kind}" data-go="{go}">{label}</button>' for kind, go, label in buttons)
    + "</section>"
    for name, mood, alt, title, line, buttons in PANELS
)
SCREEN = (
    '<div class="dg-go" data-state="ask">'
    '<div class="dg-go-lesson" aria-hidden="true" inert><div class="top">' + CLOSE_SVG + '<i class="track"><b></b></i></div>'
    '<p class="tag">복습할 단어</p><p class="q">이 단어의 뜻은?</p>'
    f'<p class="word-card" lang="en">{escape(review["prompt"])}</p><div class="opts">{choices}</div></div>'
    f'<div class="dg-go-sheet" role="group" aria-label="학습을 멈출 때"><i class="handle" aria-hidden="true"></i>{SHEET}</div></div>'
)
GO_CSS = """
.dg-go-device { display: flex; justify-content: center; }
.dg-go { position: relative; flex: 1; color: var(--ink); background: var(--face); }
.dg-go-lesson { padding: var(--s2) var(--gutter); }
.dg-go-lesson .top { display: flex; align-items: center; gap: var(--s3); color: var(--muted); font-size: calc(26 * var(--ph)); }
.dg-go-lesson .track { flex: 1; height: calc(16 * var(--ph)); border-radius: 999px; background: var(--off); overflow: hidden; }
.dg-go-lesson .track b { display: block; width: 60%; height: 100%; border-radius: inherit; background: var(--brand-mark); }
.dg-go-lesson .tag { margin: var(--s5) 0 var(--s1); color: var(--brand-deep); font: 800 var(--t-foot)/1.3 var(--ui-font); }
.dg-go-lesson .q { margin: 0; font: 700 var(--t-title2)/1.25 var(--display); }
.dg-go-lesson .word-card { margin: var(--s3) 0; padding: var(--s5) var(--s3); border: 2px solid var(--line); border-radius: var(--radius);
  background: var(--card); color: var(--ink); text-align: center; font: 800 var(--t-title1)/1.3 var(--font-body); }
.dg-go-panel summary { min-height: 44px; align-content: center; cursor: pointer; font-size: var(--t-body); }
.dg-go-lesson .opts { display: grid; gap: var(--s3); }
.dg-go-lesson .opts span { min-height: calc(56 * var(--ph)); align-content: center; padding: var(--s2) var(--s4); border: 2px solid var(--line); border-bottom-width: 4px;
  border-radius: var(--radius-s); font-weight: 700; }
.dg-go::after { content: ""; position: absolute; inset: 0; background: #1B2B1F66; }
.dg-go-sheet { position: absolute; inset: auto 0 0; z-index: 1; padding: var(--s3) var(--gutter) var(--safe);
  border-radius: calc(24 * var(--ph)) calc(24 * var(--ph)) 0 0; background: var(--face); text-align: center; animation: dg-sheet .28s ease-out both; }
.dg-go-sheet .handle { display: block; width: calc(40 * var(--ph)); height: calc(5 * var(--ph)); margin: 0 auto; background: var(--edge); border-radius: 4px; }
@keyframes dg-sheet { from { transform: translateY(100%); } }
.dg-go-panel { display: none; flex-direction: column; align-items: center; gap: var(--s2); }
""" + ",\n".join(f'.dg-go[data-state="{p[0]}"] [data-for="{p[0]}"]' for p in PANELS) + """ { display: flex; }
.dg-go-panel img { width: calc(104 * var(--ph)); height: calc(104 * var(--ph)); object-fit: contain; animation: dg-pop .32s ease-out both; }
.dg-go-panel h3 { margin: 0; font: 700 var(--t-title2)/1.3 var(--display); }
.dg-go-panel p { margin: 0 0 var(--s2); color: var(--muted); font-size: var(--t-body); }
.dg-go-panel .dg-btn { width: 100%; }
@media (prefers-reduced-motion: reduce) { .dg-go-sheet,.dg-go-panel img { animation: none; } }
"""
GO_JS = """
export default function ({ parentElement, data }) {
  const scene = parentElement.querySelector(".dg-go");
  parentElement.querySelector(".dg-phone-status span").textContent = data.time;
  if (scene.start !== data.start) {  // 첫 장면(위험 = 가지 마, 유지 = 칭찬)은 판정이 바뀔 때만 다시 정한다
    scene.start = data.start;
    scene.dataset.state = data.start;
  }
  scene.onclick = (event) => {
    const button = event.target.closest("button[data-go]");
    if (!button) return;
    scene.dataset.state = button.dataset.go;
    scene.querySelector(`[data-for="${button.dataset.go}"] h3`).focus();
  };
}
"""
dont_go = st.components.v2.component(
    "dongo_dont_go",
    html='<div class="dg-go-device">' + phone(SCREEN, "킵고 앱 · 레슨을 그만두려 할 때", state["coach"]["push_time"]) + "</div>",
    css=FRAME_CSS + GO_CSS,
    js=GO_JS,
)
PUSH_TIMES = ["19:00", "20:00", "21:00"]
ICONS = {"today_plus_one": "exposure_plus_1", "today_plus_two": "exposure_plus_2", "accuracy_up": "target"}


def set_push():
    state["coach"] = {**state["coach"], "push_time": state["_push_time"]}


threshold = state["threshold"]
prob = diagnosis["prob"]
answers = diagnosis["answers"]
risk = prob is not None and prob >= threshold
scenarios = sorted(core.what_if(answers), key=lambda s: s["delta"])[:3] if prob is not None else []
push = state["coach"]["push_time"]

side, device = ui.stage("학습 코칭")
with device:
    dont_go(key="coach_dont_go", data={"start": "ask" if prob is None or risk else "keep", "time": push})

with side:
    who = f"예시 학습자 {diagnosis['user_id']}의 답" if diagnosis["source"] == "user" else "내가 고른 답"
    record = diagnosis.get("record_prob")
    st.caption(f"{who} 기준 · 경고 기준 {ui.pct(threshold)}"
               + (f" · 실제 기록으로는 {ui.pct(record)}" if record is not None else ""))
    if prob is None:
        st.info("이 답으로는 예측을 계산하지 못해서 코칭을 보여 드릴 수 없어요. 진단에서 답을 다시 확인해 주세요.")
        st.stop()

    # 알림 미리보기(반말): 위험이면 따뜻하게 붙잡고, 유지면 가볍게 칭찬하거나 쉬게 한다
    edges = core.answer_rules()["edges_seconds"]
    recent = min(answers["slots"])
    band = answers["accuracy_band"]
    if risk:
        first = "오늘도 들러 줘서 고마워." if recent == 0 else f"마지막 연습 뒤로 {edges[recent] // 3600}시간이 넘었어. 보고 싶었어!"
        second = ("영단어 한 문제만 같이 풀어 볼래?" if band is None
                  else f"'{review['prompt']}'의 뜻을 같이 복습할래?" if band < 2 else "다음 영단어 문제도 같이 풀어 볼래?")
    else:
        first = f"최근 {edges[1] // 3600}시간 안에도 왔구나, 잘하고 있어!" if recent == 0 else "요즘 흐름 좋아!"
        second = "오늘은 푹 쉬고 내일 또 보자." if recent == 0 else "오늘은 가볍게 영단어 한 문제만 풀어 볼까?"

    cards = st.container(key="dg-cards")
    with cards, st.container(key="coach_now"):
        ui.big_number(prob, "여섯 답으로 본 이탈 확률", risk=risk)
        ui.risk_badge(prob, threshold)
        ui.gauge(prob, threshold)
    with cards, st.container(key="coach_push"):
        st.subheader("저녁 알림", anchor=False)
        st.html(f'<div class="dg-notif{" risk" if risk else ""}"><img src="{ui.mascot_url("worried" if risk else "happy")}" alt="">'
                f'<div><p class="dg-notif-head"><b>킵고</b><span>{escape(push)} · 예시 시각</span></p>'
                f"<p>{escape(first)} {escape(second)}</p></div></div>")
        st.caption("위험 학습자에게 보낼 알림 예시예요." if risk else "유지 예상이라 오늘은 알림을 쉬어요.")
        state["_push_time"] = push
        st.segmented_control("알림 시각", PUSH_TIMES, required=True, key="_push_time", on_change=set_push)

    st.subheader("답을 조금 바꾼 예측", anchor=False)
    if not scenarios:
        st.info("이 답으로는 바꿔 볼 예측을 계산하지 못했어요. 진단에서 답을 다시 확인해 주세요.")
    scns = st.container(key="dg-scns")
    for i, s in enumerate(scenarios):
        down = s["delta"] < 0
        with scns, st.container(border=True, key=f"coach_card_{i}"):
            st.html(f'<div class="dg-scn"><span class="ic" aria-hidden="true">{ICONS.get(s["id"], "tune")}</span><div>'
                    f'<p class="lbl">{escape(s["label"])}</p>'
                    f'<p class="dg-coach-pair"><span class="dg-sr">지금 답 {ui.pct(prob)}, 바꾼 답 {ui.pct(s["prob"])}</span>'
                    f'<span aria-hidden="true">{ui.pct(prob)}<i>arrow_forward</i><b>{ui.pct(s["prob"])}</b></span></p></div></div>')
            ui.gauge(s["prob"], threshold, before=prob, compact=True)
            with st.container(horizontal=True, gap="small"):
                st.badge(f"차이 {s['delta'] * 100:+.1f}%p", color="green" if down else "gray",
                         icon=":material/trending_down:" if down else ":material/trending_up:")
                if i == 0 and down and len(scenarios) > 1:
                    st.badge("가장 큰 차이", icon=":material/star:", color="green")
    if scenarios:
        ui.noncausal_note()

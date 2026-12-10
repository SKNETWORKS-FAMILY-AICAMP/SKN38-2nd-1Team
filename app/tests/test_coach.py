from html import escape
from pathlib import Path
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

import core
from components.home import VOCAB_LESSONS
from components.reminder import push_reminder

NOTE = "모델 예측끼리 비교한 값이에요. 실험으로 잰 효과가 아니에요."


def coach(diagnosis=None):
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.session_state["diagnosis"] = diagnosis
    at.switch_page("views/coach.py").run()
    assert not at.exception
    return at


def texts(at):
    return [e.value for kind in ("title", "subheader", "markdown", "caption", "info", "html") for e in at.get(kind)]


def real_diagnosis():
    for uid in core.load_val().sort_values("prob", ascending=False).user_id:
        try:
            example = core.answers_from_user(uid)
        except ValueError:
            continue
        X, answered, warnings = core.features_from_answers(**example["answers"])
        if X is not None:
            return {"source": "user", "user_id": uid, "answers": example["answers"],
                    "prob": float(core.predict(X)[0]), "record_prob": example["record_prob"],
                    "answered": answered, "warnings": warnings}


def test_empty_state_points_to_diagnosis():
    at = coach()
    assert at.button(key="coach_try").label == "나도 해 보기"
    assert any("아직 진단한 학습 습관이 없어요" in t for t in texts(at))
    at.button(key="coach_try").click().run()
    assert [t.value for t in at.title] == ["나도 해 보기"]


def test_cards_follow_what_if_and_note():
    diagnosis = real_diagnosis()
    at = coach(diagnosis)
    cards = [c for c in at.container if (c.key or "").startswith("coach_card_")]
    expected = sorted(core.what_if(diagnosis["answers"]), key=lambda s: s["delta"])[:3]
    assert len(cards) == len(expected) >= 2
    probability = f"{diagnosis['prob']:.1%}"
    for card, s in zip(cards, expected):
        body = card.get("html")[0].value
        assert f'<p class="lbl">{s["label"]}</p>' in body
        assert f'지금 답 {probability}, 바꾼 답 {s["prob"]:.1%}' in body
    assert NOTE in [c.value for c in at.caption]
    shown = "\n".join(texts(at))
    assert "\u2014" not in shown and "\u2014" not in (Path(__file__).parents[1] / "views" / "coach.py").read_text(encoding="utf-8")


def test_diagnosis_without_prob_shows_notice_and_no_cards():
    diagnosis = {**real_diagnosis(), "prob": None}
    at = coach(diagnosis)
    assert any("예측을 계산하지 못해서" in i.value for i in at.info)
    assert not [c for c in at.container if (c.key or "").startswith("coach_card_")]
    assert [t.value for t in at.title] == ["학습 코칭"]


def test_evening_preview_is_the_phone_alert():
    """코칭 페이지 저녁 알림 = 휴대폰 잠금 화면과 같은 push_reminder 문구와 단계."""
    diagnosis = real_diagnosis()
    X = core.features_from_answers(**diagnosis["answers"])[0].iloc[0]
    at, levels = coach(diagnosis), []
    for threshold in (at.session_state["threshold"], 0.99):
        at.session_state["threshold"] = threshold
        at.run()
        message, level = push_reminder(X, diagnosis["prob"], threshold)
        shown = next(h.value for h in at.get("html") if "dg-notif" in h.value)
        assert f'data-level="{level}"' in shown and escape(message) in shown and ("dg-notif risk" in shown) == (level != "none")
        levels.append(level)
    assert levels[0] in ("light", "coach") and levels[1] in ("prevent", "none")
    at.segmented_control(key="_push_time").set_value("21:00").run()
    assert at.session_state["coach"]["push_time"] == "21:00"


def test_phone_preview_uses_the_shared_vocab_review_and_escapes_its_content(monkeypatch):
    source = VOCAB_LESSONS["review"]
    review = {**source, "prompt": f"<{source['prompt']}>", "choices": [f"<{word}>" for word in source["choices"]],
              "answer": f"<{source['answer']}>", "hint": f"<{source['hint']}>", "explanation": f"<{source['explanation']}>"}
    monkeypatch.setitem(VOCAB_LESSONS, "review", review)
    with patch.object(st.components.v2, "component", wraps=st.components.v2.component) as register:
        coach(real_diagnosis())
    screen = next(c.kwargs["html"] for c in register.call_args_list if c.args == ("dongo_dont_go",))
    assert "복습할 단어" in screen and "이 단어의 뜻은?" in screen
    assert f'<p class="word-card" lang="en">{escape(review["prompt"])}</p>' in screen
    assert "".join(f"<span>{escape(choice)}</span>" for choice in review["choices"]) in screen
    assert escape(review["hint"]) in screen and escape(review["explanation"]) in screen
    assert f'<strong>{escape(review["answer"])}</strong>' in screen

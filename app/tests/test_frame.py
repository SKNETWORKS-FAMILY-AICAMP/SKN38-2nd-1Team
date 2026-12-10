import re

import ui
from components.frame import FRAME_CSS, PHONE_MOTION_JS, phone


def test_phone_wraps_inner_and_escapes_label():
    html = phone("<p>안녕</p>", 'a"b', "9<30")
    assert "<p>안녕</p>" in html and 'aria-label="a&quot;b"' in html
    assert 'class="dg-phone-time">9&lt;30</span>' in html
    assert html.count('class="dg-phone-status"') == html.count('class="dg-phone-home"') == 1


def test_css_has_no_tags_for_dompurify():
    # st.html 의 DOMPurify 는 꺾쇠 태그 모양이 든 <style> 을 통째로 지운다
    assert not re.search(r"<[/\w!]", FRAME_CSS + (ui.STATIC / "style.css").read_text(encoding="utf-8"))


def test_screen_moves_are_short_and_skipped_for_reduced_motion():
    assert "if (phoneStill()) return;" in PHONE_MOTION_JS and "duration: 280" in PHONE_MOTION_JS
    assert "data-scene" not in FRAME_CSS and "straighten" not in FRAME_CSS


def test_primary_button_travel_and_reduced_motion():
    assert "0 4px 0 color-mix" in FRAME_CSS and "transform 100ms" in FRAME_CSS
    assert "translateY(4px)" in FRAME_CSS
    reduced = FRAME_CSS.split("@media (prefers-reduced-motion: reduce)", 1)[1]
    assert ".dg-btn:active:not(:disabled), .dg-btn.text:active:not(:disabled) { transform: none" in reduced


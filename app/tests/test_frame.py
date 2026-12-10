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


def test_only_title_uses_the_tilted_pose_and_reduced_motion_skips_straightening():
    assert '.dg-home-device[data-scene="0"] > .dg-phone { transform: var(--phone-title-pose)' in FRAME_CSS
    assert re.search(r"@media \(prefers-reduced-motion: no-preference\)\s*\{\s*\.straightening", FRAME_CSS)
    assert "ph-straighten 700ms" in FRAME_CSS
    assert 'html.dataset.phonePose !== "upright"' in PHONE_MOTION_JS

def test_primary_button_travel_and_reduced_motion():
    assert "0 4px 0 color-mix" in FRAME_CSS and "transform 100ms" in FRAME_CSS
    assert "translateY(4px)" in FRAME_CSS
    reduced = FRAME_CSS.split("@media (prefers-reduced-motion: reduce)", 1)[1]
    assert ".dg-btn:active:not(:disabled) { transform: none" in reduced
    assert "if (!phoneStill())" in PHONE_MOTION_JS and "duration: 350" in PHONE_MOTION_JS


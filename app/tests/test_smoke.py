from streamlit.testing.v1 import AppTest


def test_app_starts_without_errors():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not at.exception
    assert at.session_state["threshold"] > 0


# r13 design: tokens, chrome, nav and keys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "static" / "style.css").read_text(encoding="utf-8")
NAV_JS = (ROOT / "components" / "nav.js").read_text(encoding="utf-8")


def _block(start):
    i = CSS.index(start)
    return dict(re.findall(r"(--[\w-]+):\s*([^;]+);", CSS[i:CSS.index("\n}", i)]))


def _contrast(a, b):
    def lum(h):
        c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_tokens_cover_both_themes_with_dir3_night():
    day = _block(':root {  /* 낮')
    night = _block('html[data-theme="night"]:not([data-force="day"]) {')
    assert set(day) == set(night) and len(day) > 30
    # r14 D12: 밤 = concept dir-3
    assert (night["--bg-stage"], night["--ink-primary"]) == ("#0E1513", "#F5F7F5")
    assert (night["--accent-keep"], night["--accent-flame"], night["--accent-risk"]) == ("#2EE57D", "#FF8C24", "#FF4D6A")
    assert _contrast(night["--ink-muted"], night["--bg-stage"]) >= 4.5
    assert day["--bg-stage"] == "#DFDCD2"  # 낮은 그대로
    assert _block(":root {\n  /* 글꼴")["--font-display"].startswith('"Dunggeunmiso"')
    assert not re.search(r"<[/\w!]", CSS)  # st.html 의 DOMPurify 가 <style> 을 통째로 지우지 않게


def test_projector_mode_is_gone():
    # r14 D11: 프로젝터 흉내(P) 는 모두 빠짐. T(밝게)만 남는다
    for text in (CSS, NAV_JS, (ROOT / "components" / "nav.css").read_text(encoding="utf-8")):
        assert "kg-projector" not in text and "프로젝터" not in text
    assert '"KeyP"' not in NAV_JS and '"KeyT"' in NAV_JS


def test_nav_owns_presentation_keys_and_dawn():
    for key in ("ArrowRight", "ArrowLeft", "PageUp", "PageDown", '"KeyT"', "^[0-9]$"):
        assert key in NAV_JS
    assert 'h.dataset.dawn = "1";' in NAV_JS and 'new CustomEvent("kg-dawn")' in NAV_JS  # DECISIONS D1 그대로
    # R15: 새벽은 장면 7(마지막). 첫 앞으로 = 새벽, 그대로 머묾
    assert "const DAWN = 7;" in NAV_JS and "m.current === DAWN && kgDawn()" in NAV_JS
    assert 'H.dataset.theme = "day";' in NAV_JS and '"night"' not in NAV_JS  # 밤 테마는 켜지 않는다
    # 점 · 숫자 키 · 장면 표는 장면 목록 길이를 따른다(8장면이면 0~7, n/8)
    assert "n > m.last" in NAV_JS and "${data.labels.length}" in NAV_JS and "data.labels.map(" in NAV_JS
    assert "e.metaKey" in NAV_JS and "\u2014" not in NAV_JS


def test_model_chip_only_on_operator_pages():
    # DECISIONS D4: 임시 모델 칩은 운영 화면(current 없음)의 위 띠 한 곳
    assert re.search(r"ops && data\.temporary \?", NAV_JS)


def test_brand_goes_home_and_reads_from_the_back():
    # R16: 로고 · 킵고 를 누르면 장면 0(0 키와 같은 go 0), 접근 이름이 있고 글꼴 1안 크기(1920 에서 이름 68px)
    assert re.search(r'<button type="button" class="brand" data-go="0" aria-label="[^"]+"', NAV_JS)
    nav_css = (ROOT / "components" / "nav.css").read_text(encoding="utf-8")
    assert "clamp(44px, 3.54vw, 68px)" in nav_css and "clamp(54px, 3.96vw, 76px)" in nav_css
    assert "--kg-nav-h: clamp(76px, 8.6vh, 96px);" in CSS  # 무대 높이 계산이 이 높이를 따름


def test_forward_key_offers_a_beat_to_the_stage_first():
    # D22: 앞으로 키는 취소 가능한 kg-next 를 먼저 보내고, 무대가 막으면 장면을 안 넘김 + 250ms 가드. DAWN 규칙보다 앞
    fwd = NAV_JS[NAV_JS.index("if (d > 0) {"):NAV_JS.index("const to = m.current + d;")]
    assert 'new CustomEvent("kg-next", {cancelable: true, detail: {i: m.current, key: e.key}})' in fwd
    assert fwd.index("window.dispatchEvent(next)") < fwd.index("m.current === DAWN && kgDawn()")
    assert "const HOLD = 250;" in NAV_JS and "m.hold = performance.now() + HOLD" in fwd
    # 단계 점: kg-beat 를 듣고 window.__kgBeat 의 지금 장면 값만 그림
    assert 'window.addEventListener("kg-beat", m.onBeat)' in NAV_JS and 'window.removeEventListener("kg-beat", m.onBeat)' in NAV_JS
    assert "b.i === m.current && b.n > 1" in NAV_JS and '<span class="pips" role="img" hidden>' in NAV_JS


def test_type_tokens_follow_option_1():
    # C1 1안: 둥근미소 + SUIT, 코드는 시스템 고정폭(글꼴 파일 추가 없음), 슬로건 124px · 자간 -0.02em
    t = _block(":root {")
    # 둥근미소에 없는 글자(· ✓)는 SUIT 가 그리게 대체 순서를 고정(lesson.css 등이 이 토큰만 써도 됨)
    assert t["--font-display"] == '"Dunggeunmiso", "SUIT", sans-serif' and t["--font-body"].startswith('"SUIT"')
    assert t["--font-mono"].startswith("ui-monospace,") and t["--font-mono"].endswith("monospace")
    assert t["--text-slogan"] == "clamp(64px, 6.46vw, 124px)" and t["--track-display"] == "-0.02em"
    assert t["--text-head"] == "clamp(24px, 1.98vw, 38px)" and t["--text-menu"] == "clamp(19px, 1.46vw, 28px)"
    fonts = sorted(f.name for f in (ROOT / "static" / "fonts").glob("*.woff2"))
    assert fonts == ["GmarketSansBold.woff2", "GmarketSansMedium.woff2",
                     "HakgyoansimDunggeunmiso-B.woff2", "HakgyoansimDunggeunmiso-R.woff2",
                     "SUIT-Bold.woff2", "SUIT-ExtraBold.woff2", "SUIT-Medium.woff2"]

"""휴대폰 틀 B(실제 기기형, 설계 360 × 700, 높이는 CSS 변수 --dg-phone-h). phone() 은 틀 마크업 문자열, FRAME_CSS 는 그 CSS,
PHONE_MOTION_JS 는 화면 전환 함수(phoneMove)예요.
CCv2: st.components.v2.component("이름", html=phone('<div class="app"></div>', "설명"), css=FRAME_CSS + 내_CSS, js=...)
      처럼 css 앞에 FRAME_CSS 를 붙이고, 안쪽은 JS 가 parentElement 의 .app 에 그린다(shadow DOM 이라 CSS 가 새지 않음).
st.html: st.html(f"<style>{FRAME_CSS}</style>" + phone(inner_html, "설명")). 글꼴은 config.toml 이 문서 전역에 선언, 이름만 쓴다.
"""
from html import escape
from pathlib import Path

FRAME_CSS = (Path(__file__).parent / "frame.css").read_text(encoding="utf-8")

PHONE_MOTION_JS = """
const phoneStill = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

// 화면 전환 0.28초. push = 옆에서 들어옴, back = 반대쪽, up = 아래에서 올라옴(모달 · 시트). 움직임 줄이기 설정이면 바로 바뀌어요
function phoneMove(element, kind = "push") {
  if (!element) return;
  let start;
  if (element.phoneSlide?.playState === "running") {
    const current = getComputedStyle(element);
    start = {transform: current.transform, opacity: current.opacity};
  }
  element.phoneSlide?.cancel();
  if (phoneStill()) return;
  const from = {push: "translateX(24%)", back: "translateX(-24%)", up: "translateY(12%)"}[kind];
  element.phoneSlide = element.animate([start || {transform: from, opacity: .4}, {transform: "none", opacity: 1}],
    {duration: 280, easing: "cubic-bezier(.22,1,.36,1)"});
}
"""

# 아이콘 한 벌 (24 격자, 2px 둥근 선). ic("이름", true) 는 채운 모양. 그림 파일 없이 SVG 를 직접 그려요
FLAME_PATH = ("M12 2.6c.6 3.2 2.6 4.9 4.2 6.9 1.2 1.5 1.8 3 1.8 4.8 0 3.8-2.7 6.8-6 6.8s-6-3-6-6.8"
              "c0-2.2 1-4 2.4-5.4.3 1.4 1 2.4 2 2.9-.4-3.4.3-6.5 1.6-9.2z")
CLOSE_SVG = '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/></svg>'
PHONE_ICONS_JS = """
const ICONS = {
  home: '<path d="M4 10.4 12 4l8 6.4V19a1 1 0 0 1-1 1h-4.6v-5.6H9.6V20H5a1 1 0 0 1-1-1z"/>',
  book: '<path d="M12 6.6C10.3 5.3 8 4.6 4.5 4.6v13.2c3.5 0 5.8.7 7.5 2 1.7-1.3 4-2 7.5-2V4.6c-3.5 0-5.8.7-7.5 2zM12 6.6v13.2"/>',
  chart: '<path d="M5 20v-7M12 20V5M19 20V10"/>',
  bars: '<rect x="3.3" y="12" width="3.4" height="8.5" rx="1.2"/><rect x="10.3" y="3.5" width="3.4" height="17" rx="1.2"/><rect x="17.3" y="8.5" width="3.4" height="12" rx="1.2"/>',
  flame: '<path d="FLAME"/>',
  bolt: '<path d="M13.2 2.8 5.4 13.4h5.8l-1 7.8 7.9-10.8h-5.9z"/>',
  bell: '<path d="M6 16.5v-5.3a6 6 0 0 1 12 0v5.3l1.6 1.8H4.4zM10 20.6a2.1 2.1 0 0 0 4 0"/>',
  close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
  back: '<path d="M14.5 5.5 8 12l6.5 6.5"/>',
  next: '<path d="M9.5 5.5 16 12l-6.5 6.5"/>',
  check: '<path d="M5 12.6l4.4 4.4L19 7.4"/>',
  lock: '<rect x="5" y="10.5" width="14" height="10" rx="2.6"/><path d="M8.2 10.5V8a3.8 3.8 0 0 1 7.6 0v2.5"/>',
  speaker: '<path d="M4.5 9.6h3.3l4.4-3.9v12.6l-4.4-3.9H4.5zM15.6 9.2a4 4 0 0 1 0 5.6M18.2 6.6a7.6 7.6 0 0 1 0 10.8"/>',
  ok: '<circle cx="12" cy="12" r="9.2"/><path d="M8 12.4l2.8 2.8L16.2 9.6"/>',
  no: '<circle cx="12" cy="12" r="9.2"/><path d="M9.2 9.2l5.6 5.6M14.8 9.2l-5.6 5.6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7.2V12l3.2 2"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.6"/><circle cx="12" cy="12" r=".6"/>',
  torch: '<path d="M8.5 3.5h7v3.2l-2 3v10.8h-3V9.7l-2-3z"/>',
  camera: '<rect x="3.5" y="7" width="17" height="12.5" rx="3"/><circle cx="12" cy="13.2" r="3.4"/><path d="M9 7l1.4-2.4h3.2L15 7"/>',
};
const ic = (name, fill = false) => `<svg class="ic${fill ? " fill" : ""}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;
// 앱 아이콘: 초록 둥근 사각형 안에 흰 불꽃. 실행 화면, 알림 배너, 알림 시트가 같이 써요
const APP_ICON = '<svg class="app-icon" viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="5.4" fill="#12883A"/>'
  + '<path fill="#FFFFFF" transform="translate(4.1 4.2) scale(.66)" d="FLAME"/></svg>';
""".replace("FLAME", FLAME_PATH)
_ICONS = '<i class="signal"></i><i class="wifi"></i><i class="battery"></i>'


def phone(inner_html: str, label: str, time: str = "9:30") -> str:
    return (
        f'<div class="dg-phone" role="group" aria-label="{escape(label)}">'
        '<i class="dg-phone-sb l1"></i><i class="dg-phone-sb l2"></i><i class="dg-phone-sb r1"></i>'
        '<div class="dg-phone-bz"><div class="dg-phone-scr">'
        '<div class="dg-phone-island" aria-hidden="true"><i></i></div>'
        f'<div class="dg-phone-status" aria-hidden="true"><span class="dg-phone-time">{escape(time)}</span>'
        f'<span class="dg-phone-icons">{_ICONS}</span></div>'
        f'<div class="dg-phone-screen">{inner_html}</div>'
        '<div class="dg-phone-home" aria-hidden="true"></div>'
        "</div></div></div>"
    )

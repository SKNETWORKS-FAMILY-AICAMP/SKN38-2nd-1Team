"""휴대폰 틀 B(실제 기기형, 설계 360 × 700, 높이는 CSS 변수 --dg-phone-h). phone() 은 틀 마크업 문자열, FRAME_CSS 는 그 CSS.
CCv2: st.components.v2.component("이름", html=phone('<div class="app"></div>', "설명"), css=FRAME_CSS + 내_CSS, js=...)
      처럼 css 앞에 FRAME_CSS 를 붙이고, 안쪽은 JS 가 parentElement 의 .app 에 그린다(shadow DOM 이라 CSS 가 새지 않음).
st.html: st.html(f"<style>{FRAME_CSS}</style>" + phone(inner_html, "설명")). 글꼴은 config.toml 이 문서 전역에 선언, 이름만 쓴다.
"""
from html import escape
from pathlib import Path

FRAME_CSS = (Path(__file__).parent / "frame.css").read_text(encoding="utf-8")

PHONE_MOTION_JS = """
const phoneStill = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

function closePhoneSplash(wrapper) {
  clearTimeout(wrapper.splashTimer);
  const splash = wrapper.querySelector(".phone-splash");
  if (!splash) return;
  wrapper.querySelector(".dg-phone-screen").firstElementChild.inert = false;
  splash.remove();
  delete wrapper.dataset.launch;
}

function setPhoneScene(wrapper, index, logo, launch) {
  if (wrapper.dataset.scene === String(index) && !launch) return;
  const html = document.documentElement;
  // Straighten only after a recorded tilted pose: a fresh load or reload of scenes 1-7 starts upright.
  wrapper.classList.toggle("straightening", index > 0 && "phonePose" in html.dataset && html.dataset.phonePose !== "upright");
  wrapper.dataset.scene = index;
  html.dataset.phonePose = index === 0 ? "tilted" : "upright";
  closePhoneSplash(wrapper);
  if (launch) {
    const screen = wrapper.querySelector(".dg-phone-screen");
    const splash = document.createElement("div");
    splash.className = "phone-splash";
    splash.setAttribute("role", "status");
    splash.innerHTML = '<img alt=""><strong>킵고</strong><span>불러오는 중</span><i aria-hidden="true"></i>';
    splash.querySelector("img").src = logo;
    screen.firstElementChild.inert = true;
    wrapper.dataset.launch = "loading";
    screen.append(splash);
    wrapper.splashTimer = setTimeout(() => closePhoneSplash(wrapper), 1050);
  }
}

function phoneTap(event) {
  const button = event.target.closest("button:not(:disabled)");
  if (!button || event.button !== 0 || phoneStill()) return;
  const screen = button.closest(".dg-phone-screen");
  const face = screen.getBoundingClientRect();
  const box = button.getBoundingClientRect();
  const keyboard = event.type === "click" && event.detail === 0;
  const x = keyboard ? box.left + box.width / 2 : event.clientX;
  const y = keyboard ? box.top + box.height / 2 : event.clientY;
  const ripple = document.createElement("i");
  ripple.className = "phone-ripple";
  ripple.setAttribute("aria-hidden", "true");
  ripple.style.left = (x - face.left) / face.width * 100 + "%";
  ripple.style.top = (y - face.top) / face.height * 100 + "%";
  screen.querySelector(".phone-ripple")?.remove();
  screen.append(ripple);
  const ring = ripple.animate([
    {transform: "translate(-50%, -50%) scale(.45)", opacity: 1},
    {transform: "translate(-50%, -50%) scale(1.6)", opacity: 0}
  ], {duration: 260, easing: "ease-out"});
  ring.onfinish = () => ripple.remove();
}

function phonePush(element, direction = 1) {
  element.phoneSlide?.cancel();
  if (!phoneStill()) element.phoneSlide = element.animate([
    {transform: `translateX(${direction * 24}%)`, opacity: .32}, {transform: "none", opacity: 1}
  ], {duration: 350, easing: "cubic-bezier(.2,.76,.24,1)"});
}
"""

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

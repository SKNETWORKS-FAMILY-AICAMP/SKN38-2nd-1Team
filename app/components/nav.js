// 위 띠(r16): 로고 · 진행 점(장면 수만큼, 지금 8개) · 장면 표 n/8 · 단계 점 · T(밝게). 발표 키는 모두 여기서만 받는다.
// 점 · 로고 · 숫자 키 · ← → · PageUp/PageDown(리모컨) 은 trigger go = 목표 장면 번호. T 는 <html> 만 바꿈(다시 실행 없음).
// 앞으로 키는 먼저 window 에 kg-next(취소 가능)를 보낸다. 무대가 막으면 그 장면 안의 다음 단계, 안 막으면 다음 장면(D22).
// 무대는 kg-beat {i, k, n} 을 보내고 window.__kgBeat 에 남긴다. 여기서 단계 점(n개 중 k+1개 채움)을 그린다.
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const GUARD = "input, textarea, select, [contenteditable], [role=slider], [role=tab], [role=radio], [role=listbox]";
const STEP = {ArrowRight: 1, PageDown: 1, ArrowLeft: -1, PageUp: -1};
const mounts = new WeakMap();
const H = document.documentElement;
const DAWN = 7;  // R15: 새벽 전환은 마지막 장면(7, 한 번 더)
const HOLD = 250;  // 무대가 앞으로 키를 받은 뒤 이 시간 안의 앞으로 키는 버림(리모컨 두 번 눌림)

// DECISIONS D1: 장면 5 새벽 전환(휴대폰 CTA 와 같은 함수, 그대로 복사)
function kgDawn() {
  const h = document.documentElement;
  if (h.dataset.dawn === "1") return false;
  h.dataset.dawn = "1";
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!still) { h.classList.add("is-dawning"); setTimeout(() => h.classList.remove("is-dawning"), 1350); }
  h.dataset.theme = "day";
  window.dispatchEvent(new CustomEvent("kg-dawn"));
  return true;
}

// T = 어디서나 밝게(data-force). 주소 ?t=1 로 처음부터 켤 수 있다(캡처용)
const toggleForce = on => { if (on ?? H.dataset.force !== "day") H.dataset.force = "day"; else delete H.dataset.force; };
if (!window.__kgRailInit) {
  window.__kgRailInit = true;
  if (new URLSearchParams(location.search).get("t") === "1") toggleForce(true);
}

// 모든 화면은 밝은 낮이 기본이다. 밤 테마는 켜지 않는다
function guessTheme() {
  H.dataset.theme = "day";
}

export default function ({parentElement, data, setTriggerValue}) {
  const root = parentElement.querySelector(".kg-nav");
  if (!root || !data) return;
  let m = mounts.get(parentElement);
  if (!m) {
    m = {};
    m.onKey = e => {
      if (e.repeat || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;  // Cmd+P 인쇄 등은 그대로
      const remote = e.key === "PageUp" || e.key === "PageDown";  // 리모컨은 가드 없이 항상
      if (!remote) {
        const t = e.composedPath()[0];
        if (e.defaultPrevented || (t instanceof Element && t.closest(GUARD))) return;
      }
      if (e.key in STEP) {
        if (m.current === null) return;
        const d = STEP[e.key];
        if (d > 0) {
          if (performance.now() < m.hold) { e.preventDefault(); return; }
          const next = new CustomEvent("kg-next", {cancelable: true, detail: {i: m.current, key: e.key}});
          if (!window.dispatchEvent(next)) { m.hold = performance.now() + HOLD; e.preventDefault(); return; }  // 무대가 단계로 받음
          if (m.current === DAWN && kgDawn()) { e.preventDefault(); return; }  // 장면 7 첫 앞으로 = 새벽, 그 뒤 앞으로는 끝이라 그대로
        }
        const to = m.current + d;
        if (to < 0 || to > m.last) return;
        e.preventDefault();
        m.go(to);
      } else if (/^[0-9]$/.test(e.key)) {
        const n = Number(e.key);
        if (n > m.last) return;
        e.preventDefault();
        if (n !== m.current) m.go(n);  // 운영 화면에서 누르면 그 장면으로 무대에 돌아감
      } else if (e.code === "KeyT") {  // code 로 봐서 한글 자판(ㅅ)에서도 됨
        e.preventDefault();
        toggleForce();
        m.sync();
      }
    };
    m.onBeat = () => m.pips();
    window.addEventListener("keydown", m.onKey);
    window.addEventListener("kg-beat", m.onBeat);
    mounts.set(parentElement, m);
  }
  // 리스너는 한 번만 붙이고 매 렌더에서 지금 장면 · 보내는 함수만 바꾼다. 같은 값이 두 번 가도 Python 이 한 칸만 옮긴다
  const current = Number.isInteger(data.current) ? data.current : null;
  Object.assign(m, {current, last: data.labels.length - 1, go: n => setTriggerValue("go", n)});
  guessTheme(current);

  // 틀은 글 · 로고 · 칩이 바뀔 때만 다시 그린다(장면만 바뀌면 속성만 고쳐 키보드 포커스가 남게)
  const ops = current === null;
  const signature = JSON.stringify([data.labels, data.logo, data.temporary, ops]);
  if (root.signature !== signature) {
    root.signature = signature;
    root.innerHTML = `<nav aria-label="킵고 발표 장면"${ops ? ' class="ops"' : ""}>
      <button type="button" class="brand" data-go="0" aria-label="킵고, 첫 장면으로 가기 (0 키)" title="첫 장면으로 (0)"><img src="${esc(data.logo)}" alt="">킵고</button>
      <ol class="dots">${data.labels.map((label, n) => `<li><button type="button" class="dot" data-go="${n}" aria-label="${n + 1}번 장면 ${esc(label)}" title="${n + 1} · ${esc(label)}"></button></li>`).join("")}</ol>
      <div class="right">
        ${ops && data.temporary ? '<span class="chip" title="팀 모델이 들어오면 사라져요">임시 모델</span>' : ""}
        <span class="tag"></span><span class="pips" role="img" hidden></span>
        <button type="button" class="rail" data-act="t" title="어디서나 밝은 테마 (T)">밝게 T</button>
      </div>
    </nav>`;
  }
  root.querySelectorAll("button.dot").forEach(b => {
    const n = Number(b.dataset.go);
    if (n === current) b.setAttribute("aria-current", "step");
    else b.removeAttribute("aria-current");
    b.classList.toggle("done", current !== null && n < current);
  });
  root.querySelector(".tag").textContent = ops ? "운영 화면" : `${current + 1} / ${data.labels.length} · ${data.labels[current]}`;
  m.sync = () => {
    root.querySelector('[data-act="t"]').setAttribute("aria-pressed", String(H.dataset.force === "day"));
  };
  m.sync();
  m.pips = () => {  // 지금 장면의 단계만. 다시 실행이 장면 표를 새로 써도 여기서 또 그림
    const b = window.__kgBeat, el = root.querySelector(".pips");
    const show = !!b && b.i === m.current && b.n > 1;
    el.hidden = !show;
    if (!show) return;
    el.innerHTML = Array.from({length: b.n}, (_, j) => `<i${j <= b.k ? ' class="on"' : ""}></i>`).join("");
    el.setAttribute("aria-label", `${b.n}단계 중 ${b.k + 1}단계`);
  };
  m.pips();
  root.onclick = e => {
    const go = e.target.closest("button[data-go]");
    if (go) return m.go(Number(go.dataset.go));
    const act = e.target.closest("button[data-act]");
    if (!act) return;
    if (act.dataset.act === "t") toggleForce();
    m.sync();
  };
  return () => {
    window.removeEventListener("keydown", m.onKey);
    window.removeEventListener("kg-beat", m.onBeat);
    mounts.delete(parentElement);
  };
}

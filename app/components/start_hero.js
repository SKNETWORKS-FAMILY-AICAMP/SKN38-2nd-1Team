const HERO_COPY = {
  title: "포기하기 전에,\n킵고가 한 번 더",
  description: "이탈 예측 모델이 위험한 날을 찾고,\n킵고가 그날 저녁 먼저 말을 걸어요.",
  poster: "오늘의 연습",
  forecast: "습관 예보",
  outlook: "4일",
  forecastNote: "멈추기 전에\n먼저 봐요",
  mapNote: "지금\n연습할 시간",
  icon: "킵고",
  open: "킵고 앱 열기",
  greeting: "안녕하세요!\n저는 킵고예요.",
  pill: "가입 없이, 질문 3개",
  cohort: count => count.toLocaleString("ko-KR") + "명의 기록으로 만들었어요",
  start: "시작하기"
};

function makeHero(root, data) {
  const hero = root.querySelector(".hero");
  const find = selector => hero.querySelector(selector);
  for (const node of hero.querySelectorAll("[data-copy]")) {
    node.textContent = HERO_COPY[node.dataset.copy];
  }
  const learners = data?.meta?.learners;
  if (Number.isInteger(learners) && learners > 0) {
    find(".pill-copy").textContent += "\n" + HERO_COPY.cohort(learners);
  }
  find(".welcome-pose").src = data?.mascots?.hello || "app/static/img/start/pose-hello.webp";
  const icon = find("[data-open]");
  icon.setAttribute("aria-label", HERO_COPY.open);

  const now = new Date();
  find(".clock").textContent = now.toLocaleTimeString("en-GB", {hour: "2-digit", minute: "2-digit"});
  find(".poster-date").textContent = now.toLocaleDateString("ko-KR", {month: "long", day: "numeric", weekday: "long"});
  function addIcons(selector, names) {
    const group = find(selector);
    for (const name of names) {
      const image = new Image();
      image.src = "app/static/img/start/app-" + name + ".webp";
      image.alt = "";
      image.draggable = false;
      group.append(image);
    }
  }
  addIcons(".grid", ["calendar", "photos", "camera", "clock", "notes", "weather", "maps", "app-store", "reminders", "mail", "health", "settings"]);
  addIcons(".dock", ["phone", "safari", "messages", "music"]);
  // 달력 아이콘은 휴대폰처럼 오늘 날짜를 보여 줘요.
  const today = document.createElement("span");
  today.className = "today";
  today.innerHTML = "<b>" + now.toLocaleDateString("ko-KR", {weekday: "short"}) + "</b>" + now.getDate();
  find(".grid").append(today);

  // 460 × 640 화면을 사진 속 유리의 네 모서리에 맞춰 기울여요.
  function project(selector, corners) {
    const [[x0,y0], [x1,y1], [x2,y2], [x3,y3]] = corners;
    const dx1 = x1-x2, dx2 = x3-x2, dy1 = y1-y2, dy2 = y3-y2;
    const sx = x0-x1+x2-x3, sy = y0-y1+y2-y3;
    const det = dx1*dy2 - dx2*dy1;
    const g = (sx*dy2 - dx2*sy)/det, k = (dx1*sy - sx*dy1)/det;
    const matrix = [
      (x1-x0+g*x1)/460, (y1-y0+g*y1)/460, 0, g/460,
      (x3-x0+k*x3)/640, (y3-y0+k*y3)/640, 0, k/640,
      0, 0, 1, 0, x0, y0, 0, 1
    ];
    const half = find(selector);
    const projection = new DOMMatrix(matrix);
    const center = projection.transformPoint(new DOMPoint(230, 320));
    const x = center.x / center.w, y = center.y / center.w;
    // 화면마다 기준점을 따로 잡아야 원근 계산이 흔들리지 않아요.
    const local = new DOMMatrix().translate(-x, -y).multiply(projection).translate(230, 320);
    half.style.left = (x - 230) + "px";
    half.style.top = (y - 320) + "px";
    half.style.transform = "matrix3d(" + Array.from(local.toFloat64Array(), n => n / local.m44) + ")";
    // 바깥쪽 모서리만 둥글고, 가운데 접히는 쪽은 곧아요.
    const radius = 45;
    const outline = selector === ".left"
      ? `M ${x0+radius} ${y0+3} L ${x1} ${y1} L ${x2} ${y2} L ${x3+radius} ${y3-2}
         A 45 45 0 0 1 ${x3} ${y3-radius} L ${x0} ${y0+radius} A 45 45 0 0 1 ${x0+radius} ${y0+3} Z`
      : `M ${x0} ${y0} L ${x1-radius} ${y1+3} A 45 45 0 0 1 ${x1} ${y1+radius}
         L ${x2} ${y2-radius} A 45 45 0 0 1 ${x2-radius} ${y2-2} L ${x3} ${y3} Z`;
    half.parentElement.style.clipPath = 'path("' + outline.replace(/\s+/g, " ") + '")';
  }
  project(".left", [[503.7,124.4], [1200,169.7], [1200,1096.9], [505.3,1134.3]]);
  // 확대했을 때 틈이 보이지 않게 접히는 선 아래로 2px 겹쳐요.
  project(".right", [[1198,169.7], [1895.2,124.8], [1894.1,1133.8], [1198,1096.9]]);
  const device = find(".device"), rig = find(".rig");
  function fit(width) {
    rig.style.transform = "scale(" + width/2400 + ")";
  }
  fit(device.getBoundingClientRect().width);
  const size = new ResizeObserver(([entry]) => fit(entry.contentRect.width));
  size.observe(device);

  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const controller = new AbortController();
  const options = {signal: controller.signal};
  const picture = find(".picture");
  const showBacking = () => hero.classList.add("photo-missing");
  picture.addEventListener("error", showBacking, options);
  if (picture.complete && !picture.naturalWidth) showBacking();
  const start = find("[data-start]");
  let pendingPoses = Object.values(data?.mascots || {});
  function warmFlow() {
    for (const src of pendingPoses) {
      const pose = new Image();
      pose.fetchPriority = "low";
      pose.src = src;
      pose.decode().catch(() => {});
    }
    pendingPoses = [];
  }
  let opening, handoff;
  function reset() {
    clearTimeout(opening);
    clearTimeout(handoff);
    hero.classList.remove("pressed", "opening");
  }
  function press() {
    if (hero.classList.contains("pressed")) return;
    warmFlow();
    hero.classList.add("hint-used");
    if (still.matches) {
      start.click();
      return;
    }
    hero.classList.add("pressed");
    opening = setTimeout(() => hero.classList.add("opening"), 120);
    // 스크롤, 포커스, 뒤로 가기는 공통 이동 함수가 맡아요.
    handoff = setTimeout(() => start.click(), 820);
  }
  find(".screens").addEventListener("click", press, options);
  start.addEventListener("click", () => {
    warmFlow();
    hero.classList.add("hint-used");
    clearTimeout(handoff);
  }, options);
  for (const event of ["wheel", "touchmove"]) {
    window.addEventListener(event, reset, {passive: true, ...options});
  }
  const navHeight = parseFloat(getComputedStyle(hero).getPropertyValue("--nav")) || 48;
  const eye = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) reset();
  }, {rootMargin: "-" + (navHeight + 2) + "px 0px 0px"});
  eye.observe(hero);
  return {stop() {
    controller.abort();
    size.disconnect();
    eye.disconnect();
    reset();
  }};
}

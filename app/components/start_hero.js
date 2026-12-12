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
  pill: "가입 없이, 질문 3개",
  cohort: count => count.toLocaleString("ko-KR") + "명의 기록으로 만들었어요",
  start: "시작하기",
  resume: "이어 하기"
};

function makeHero(root, data) {
  const hero = root.querySelector(".hero");
  const find = selector => hero.querySelector(selector);
  for (const node of hero.querySelectorAll("[data-copy]")) {
    const copy = HERO_COPY[node.dataset.copy];
    if (!node.closest(".hero-copy")) {
      node.textContent = copy;
      continue;
    }
    const [first, ...parts] = copy.split(HERO_COPY.icon);
    node.textContent = first;
    for (const part of parts) {
      const brand = document.createElement("span");
      brand.className = "brand-accent";
      brand.textContent = HERO_COPY.icon;
      node.append(brand, part);
    }
  }
  const learners = data?.meta?.learners;
  if (Number.isInteger(learners) && learners > 0) {
    find(".pill-copy").textContent += "\n" + HERO_COPY.cohort(learners);
  }
  const icon = find("[data-open]");
  icon.setAttribute("aria-label", HERO_COPY.open);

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
  const weekday = document.createElement("b");
  const dayNumber = document.createTextNode("");
  today.append(weekday, dayNumber);
  find(".grid").append(today);
  const clock = find(".clock"), posterDate = find(".poster-date");
  function updateClock() {
    const now = new Date();
    clock.textContent = now.toLocaleTimeString("en-GB", {hour: "2-digit", minute: "2-digit"});
    posterDate.textContent = now.toLocaleDateString("ko-KR", {month: "long", day: "numeric", weekday: "long"});
    weekday.textContent = now.toLocaleDateString("ko-KR", {weekday: "short"});
    dayNumber.data = String(now.getDate());
  }
  updateClock();
  const clockTimer = setInterval(updateClock, 30_000);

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

  const controller = new AbortController();
  const options = {signal: controller.signal};
  document.addEventListener("pointerdown", () => hero.setAttribute("data-pointer-focus", ""), options);
  document.addEventListener("keydown", () => hero.removeAttribute("data-pointer-focus"), options);
  const picture = find(".picture");
  const showBacking = () => hero.classList.add("photo-missing");
  picture.addEventListener("error", showBacking, options);
  if (picture.complete && !picture.naturalWidth) showBacking();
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
  return {
    updateClock,
    setResumable(resumable) {
      find("[data-start]").textContent = resumable ? HERO_COPY.resume : HERO_COPY.start;
    },
    prepare() {
      warmFlow();
      hero.classList.add("hint-used");
    },
    screenRect() {
      const left = find(".half.left").getBoundingClientRect();
      const right = find(".half.right").getBoundingClientRect();
      const top = Math.min(left.top, right.top);
      return {left: left.left, top, width: right.right - left.left, height: Math.max(left.bottom, right.bottom) - top};
    },
    stop() {
      clearInterval(clockTimer);
      controller.abort();
      size.disconnect();
    }
  };
}

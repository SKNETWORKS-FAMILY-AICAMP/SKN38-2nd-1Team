const SV_PATH = {
  unit: goal => `주 ${goal}일 연습하기`,
  dates: (start, end) => `${FLOW_TEXT.date(start)}~${start.getMonth() === end.getMonth() ? end.getDate() + "일" : FLOW_TEXT.date(end)}`,
  changeGoal: "목표 바꾸기",
  start: "시작",
  today: "오늘의 연습",
  practice: "연습 시작",
  upcoming: "연습 예정이에요",
  available: "오늘 연습할 수 있어요",
  goal: (n, earned) => `주 ${n}일 ${earned ? "달성" : "목표"}`,
  earned: "이번 주 목표를 달성했어요",
  pending: "이번 주 목표를 향해 연습하고 있어요",
  nextWeek: "다음 주"
};

function servicePath(root, ctx) {
  const copy = SV_PATH;
  const {days, todayIndex, done, start} = ctx.week;
  const goal = Number(ctx.day.goal_days);
  const achieved = done >= goal;
  const end = new Date(start);
  end.setDate(end.getDate() + 6);
  const icons = {
    check: '<path d="m5 12 5 5L20 7" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>',
    star: '<path d="m12 2 3 6.1 6.7 1-4.9 4.7 1.2 6.7-6-3.2-6 3.2 1.2-6.7-4.9-4.7 6.7-1Z"/>',
    dash: '<rect x="4" y="10" width="16" height="4" rx="2"/>',
    cup: '<path d="M6 4h12v5c0 4.1-1.9 6.4-4.7 7.1v2.7l3.7 1v1.5H7v-1.5l3.7-1v-2.7C7.9 15.4 6 13.1 6 9Z"/><path d="M6.7 6H3v2c0 3 1.3 4.4 4.8 5M17.3 6H21v2c0 3-1.3 4.4-4.8 5" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>'
  };
  const icon = key => `<svg viewBox="0 0 24 24" aria-hidden="true">${icons[key]}</svg>`;
  const popover = `<div class="sv-path-popover" id="sv-path-practice" role="dialog" aria-label="${copy.today}" hidden>
    <strong>${copy.today}</strong><p>${FLOW_TEXT.wordQuestions(ctx.data.practice.items.length)}</p>
    <button type="button">${copy.practice}</button></div>`;
  const offsets = [0, -45, -70, -45, 0, 45, 70];
  const rows = days.map((practiced, index) => {
    const current = index === todayIndex;
    const action = current && typeof ctx.practice === "function";
    const day = FLOW_TEXT.weekday(FLOW_TEXT.weekdays[(index + 1) % 7]);
    const state = practiced ? FLOW_TEXT.practiced : index < todayIndex ? FLOW_TEXT.missed :
      current ? (action ? copy.available : FLOW_TEXT.noPractice) : copy.upcoming;
    const attributes = `class="sv-path-node" aria-label="${day}, ${state}" ${current ? 'aria-current="date"' : ""}`;
    const symbol = icon(practiced ? "check" : index < todayIndex ? "dash" : "star");
    const hint = action && !practiced;
    return `<li class="sv-path-row" style="--bend:${offsets[index]}px" data-active="${practiced || current}" data-hint="${hint}">
      <div class="sv-path-stop">
        ${hint ? `<span class="sv-path-hint" aria-hidden="true">${copy.start}</span>` : ""}
        ${action ? `<button type="button" ${attributes} aria-haspopup="dialog" aria-controls="sv-path-practice" aria-expanded="false">${symbol}</button>` :
          `<span role="img" ${attributes}>${symbol}</span>`}
        <small aria-hidden="true">${day}</small>
      </div>${action ? popover : ""}
      ${index === 2 ? '<div class="sv-path-mascot" aria-hidden="true"><img src="app/static/img/start/pose-leap.webp" alt=""></div>' : ""}
    </li>`;
  }).join("");
  root.innerHTML = `<div class="sv-path">
    <header class="sv-path-unit"><div><small>${copy.dates(start, end)}</small><h3>${copy.unit(goal)}</h3></div>
      <button class="sv-path-settings" type="button">${copy.changeGoal}</button></header>
    <ol class="sv-path-days">${rows}
      <li class="sv-path-row sv-path-goal" style="--bend:45px" data-earned="${achieved}">
        <div class="sv-path-stop"><span class="sv-path-node" role="img" aria-label="${FLOW_TEXT.goalProgress(done, goal)}, ${achieved ? copy.earned : copy.pending}">${icon("cup")}</span>
        <small>${copy.goal(goal, achieved)}</small></div></li>
    </ol>
    <div class="sv-path-divider">${copy.nextWeek}</div>
    <div class="sv-path-preview" aria-hidden="true"><span class="sv-path-node">${icon("star")}</span><span class="sv-path-node">${icon("star")}</span></div>
  </div>`;

  root.querySelector(".sv-path-settings").onclick = () => {
    const settings = root.parentElement.querySelector("#sv-my-settings");
    if (!settings) return;
    settings.closest("section")?.querySelector("h3[tabindex]")?.focus({preventScroll: true});
    settings.scrollIntoView({block: "start"});
  };
  const node = root.querySelector("button.sv-path-node");
  if (!node) return;
  const panel = root.querySelector(".sv-path-popover");
  const launch = panel.querySelector("button");
  let listeners;
  function close(restoreFocus = true) {
    listeners?.abort();
    panel.hidden = true;
    node.setAttribute("aria-expanded", "false");
    if (restoreFocus) node.focus({preventScroll: true});
  }
  node.onclick = () => {
    if (!panel.hidden) return close();
    panel.hidden = false;
    node.setAttribute("aria-expanded", "true");
    launch.focus();
    const layer = root.closest("dialog") ?? root.getRootNode();
    listeners = new AbortController();
    const options = {signal: listeners.signal, capture: true};
    const inside = target => node.contains(target) || panel.contains(target);
    let outsidePress = false;
    layer.addEventListener("pointerdown", event => { outsidePress = !inside(event.target); }, options);
    layer.addEventListener("pointercancel", () => { outsidePress = false; }, options);
    node.closest("li").addEventListener("focusout", event => {
      if (!outsidePress && !inside(event.relatedTarget)) close(false);
    }, options);
    layer.addEventListener("click", event => {
      if (!inside(event.target)) close();
    }, options);
    layer.addEventListener("keydown", event => {
      outsidePress = false;
      if (event.key !== "Escape") return;
      event.preventDefault();
      event.stopPropagation();
      close();
    }, options);
    layer.addEventListener("close", () => close(false), {once: true, signal: listeners.signal});
  };
  launch.onclick = () => {
    close();
    ctx.practice();
  };
}

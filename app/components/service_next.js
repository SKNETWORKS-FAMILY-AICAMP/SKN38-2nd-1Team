const SV_NEXT = {
  title: "다음 날",
  week: "이번 주 연습",
  weekdays: "월화수목금토일",
  remaining: days => `목표까지 <strong>${days}일</strong> 남았어요`,
  achieved: "이번 주 목표를 달성했어요",
  compare: "오늘 아침 위험도",
  morningNote: "하루가 지나면 위험도는 다시 올라가요. 그래서 오늘도 한 번이 중요해요.",
  firstDay: "이번 주 첫날이에요",
  lastWeek: (done, goal) => `지난주 ${done}일 / 목표 ${goal}일`,
  practiced: "연습했을 때",
  skipped: "쉬었을 때",
  practicedAgain: "한 번 더 했을 때",
  unchanged: "그대로일 때",
  suggest: days => `이번 주 목표를 ${days}일로 낮춰 볼까요?`,
  lower: "낮추기",
  keep: "그대로",
  lowered: days => `이번 주 목표를 ${days}일로 바꿨어요.`,
  restart: "처음부터 다시",
  why: "어떻게 알았어요?"
};

function serviceNext(root, ctx) {
  const text = SV_NEXT;
  const next = ctx.day.next ?? ctx.data.next;
  const {suggest} = next;
  const practiceDay = next.practice_index ?? ctx.data.today.today_index;
  const morningDay = (practiceDay + 1) % 7;
  const onOriginalDay = ctx.day.from !== "notify" || !ctx.data.alarm?.days;
  const alreadyPracticed = onOriginalDay && ctx.data.today.week[ctx.data.today.today_index];
  const week = next.week.map((done, index) => {
    const day = text.weekdays[index];
    const label = day + "요일, " + (done ? FLOW_TEXT.practiced : FLOW_TEXT.noPractice);
    return `<li aria-label="${label}" ${index === morningDay ? 'aria-current="date"' : ""} ${done && index === practiceDay ? "data-yesterday" : ""}><span aria-hidden="true">${day}</span>
      <i aria-hidden="true" data-done="${done}"></i></li>`;
  }).join("");
  root.innerHTML = `<div class="sv-next-screen">
    <header class="sv-next-header">
      <h2 tabindex="-1" data-focus>${text.title}</h2>
      ${Number.isInteger(next.streak) ? `<span class="sv-next-streak">
        <img src="app/static/img/start/pose-cheer.webp" alt="">${FLOW_TEXT.streak(next.streak)}</span>` : ""}
    </header>
    <div class="sv-next-main">
      <div class="sv-next-summary">
        <div class="sv-next-goal" aria-live="polite">
          <h3 class="sv-next-remaining"></h3>
          <span class="sv-next-count"></span>
        </div>
        <img src="app/static/img/start/pose-cheer.webp" alt="">
      </div>
      ${next.previous_week ? `<p class="sv-next-previous">${text.lastWeek(next.previous_week.done_days, next.previous_week.goal_days)}</p>` : ""}
      <ul class="sv-next-week" aria-label="${text.week}">${week}</ul>
      ${suggest ? `<section class="sv-next-suggestion">
        <p class="sv-next-proposal"></p>
        <div class="sv-next-choices">
          <button type="button" class="sv-next-lower">${text.lower}</button>
          <button type="button" class="sv-next-keep">${text.keep}</button>
        </div></section>` : ""}
      ${[next.with_practice, next.without_practice].every(Number.isFinite) ? `<section class="sv-next-review">
        <h3>${text.compare}</h3>
        <dl class="sv-next-compare"><div><dt>${alreadyPracticed ? text.practicedAgain : text.practiced}</dt><dd>${next.with_practice.toFixed(1)}%</dd></div>
        <div><dt>${alreadyPracticed ? text.unchanged : text.skipped}</dt><dd>${next.without_practice.toFixed(1)}%</dd></div></dl>
        <p class="sv-next-note">${text.morningNote}</p></section>` : ""}
      <p class="sv-next-alarm"></p>
    </div>
    <footer class="sv-next-footer">
      <button type="button" class="sv-next-why">${text.why}</button>
      <button type="button" class="sv-next-restart">${text.restart}</button>
    </footer>
  </div>`;
  function update() {
    const lowered = suggest && ctx.day.goalChoice === "lower";
    const goal = lowered ? suggest.goal_days : next.goal_days;
    const left = lowered ? Math.max(0, goal - next.done_days) : next.left_days;
    root.querySelector(".sv-next-remaining").innerHTML = left ? text.remaining(left) : text.achieved;
    root.querySelector(".sv-next-count").textContent = next.previous_week ? text.firstDay : FLOW_TEXT.goalCount(next.done_days, goal);
    root.querySelector(".sv-next-alarm").textContent = FLOW_TEXT.alarmStatus(ctx);
    root.toggleAttribute("data-offer", Boolean(suggest && !ctx.day.goalChoice));
    if (!suggest) return;
    const proposal = root.querySelector(".sv-next-proposal");
    proposal.textContent = lowered ? text.lowered(suggest.goal_days) :
      text.suggest(suggest.goal_days);
    root.querySelector(".sv-next-suggestion").hidden = ctx.day.goalChoice === "keep";
    root.querySelector(".sv-next-choices").hidden = Boolean(ctx.day.goalChoice);
  }
  function choose(value) {
    ctx.day.goalChoice = value;
    if (value === "lower") ctx.day.goal_days = suggest.goal_days;
    root.querySelector(".sv-next-why").focus({preventScroll: true});
    if (value === "keep" && !ctx.reduced) {
      const card = root.querySelector(".sv-next-suggestion");
      card.inert = true;
      card.animate([{opacity: 1}, {opacity: 0}], {duration: 160}).onfinish = update;
    } else update();
  }
  root.querySelector(".sv-next-restart").onclick = ctx.restart;
  root.querySelector(".sv-next-why").onclick = ctx.why;
  if (suggest) {
    root.querySelector(".sv-next-lower").onclick = () => choose("lower");
    root.querySelector(".sv-next-keep").onclick = () => choose("keep");
  }
  update();
  if (!ctx.reduced) {
    [...root.querySelector(".sv-next-main").children].forEach((block, index) =>
      block.animate([{opacity: 0, transform: "translateY(5px)"}, {opacity: 1, transform: "none"}],
        {duration: 250, delay: index * 60, fill: "backwards"}));
    root.querySelector("[data-yesterday] i")?.animate(
      [{transform: "scale(.6)"}, {transform: "scale(1.1)"}, {transform: "scale(1)"}], {duration: 300});
  }
}

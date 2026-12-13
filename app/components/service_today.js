const SV_TODAY = {
  title: "오늘 홈",
  greeting: name => `${name}님, 오늘 1분만 볼까요?`,
  protect: days => `연속 ${days}일 지키기`,
  continueStreak: days => `연속 ${days}일 이어 가기`,
  goal: n => `주 ${n}일 목표`,
  weekdays: "월화수목금토일",
  mission: "오늘의 미션",
  duration: "1분 연습",
  start: "연습 시작하기",
  evening: "저녁으로 넘어가기",
  remind: label => `${label}에 알려 드릴게요`
};

function serviceToday(root, ctx) {
  const text = SV_TODAY;
  const {practice, threshold} = ctx.data;
  const today = ctx.record;
  const words = FLOW_TEXT.wordQuestions(practice.items.length);
  let mission = words;
  if (today.week[today.today_index]) mission = text.continueStreak(today.streak);
  else if (today.send && today.streak >= 1) mission = text.protect(today.streak);
  const week = today.week.map((done, index) => {
    const day = text.weekdays[index];
    const label = day + "요일, " + (done ? FLOW_TEXT.practiced : FLOW_TEXT.noPractice);
    return `<li aria-label="${label}" data-done="${done}" ${index === today.today_index ? 'aria-current="date"' : ""}>
      <span aria-hidden="true">${day}</span></li>`;
  }).join("");
  root.innerHTML = `<div class="sv-today-screen">
    <header class="sv-today-header">
      <h2 tabindex="-1" data-focus>${text.title}</h2>
      ${Number.isInteger(today.streak) ? `<span class="sv-today-streak">
        <img src="app/static/img/start/pose-cheer.webp" alt="">${FLOW_TEXT.streak(today.streak)}</span>` : ""}
    </header>
    <div class="sv-today-overview">
    <section class="sv-today-week">
      <div class="sv-today-week-heading"><h3>${FLOW_TEXT.weekStatus(ctx.week.done)}</h3>
        <span>${text.goal(ctx.day.goal_days)}</span></div>
      <ul class="sv-today-dots">${week}</ul>
    </section>
    <p class="sv-today-insight" data-risk="${today.send}"><b>${FLOW_TEXT.todayInsight}</b>
      <strong class="sv-insight-value">${FLOW_TEXT.riskPercent(today.risk)}</strong>
      <span>${FLOW_TEXT.riskLabel(today, threshold)}</span></p>
    </div>
    <section class="sv-today-mission">
      <div class="sv-today-brief">
        <div><p>${text.mission}</p><h3>${mission}</h3><small>${mission === words ? "" : words + " · "}${text.duration}</small></div>
        <img src="app/static/img/start/pose-hello.webp" alt="">
      </div>
      <button type="button" class="sv-today-start">${text.start}</button>
    </section>
    <div class="sv-today-schedule">
      <p>${FLOW_TEXT.alarmStatus(ctx, text.remind)}</p>
      <button class="sv-today-evening" type="button">${text.evening}</button>
    </div>
  </div>`;
  if (ctx.name) root.querySelector("h2").textContent = text.greeting(ctx.name);
  root.querySelector(".sv-today-start").onclick = () => ctx.next({from: "today"});
  root.querySelector(".sv-today-evening").onclick = () => ctx.next();
}

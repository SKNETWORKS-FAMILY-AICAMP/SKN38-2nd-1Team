const SV_MY = {
  page: "마이",
  title: "나의 킵고",
  profile: name => `${name}님의 킵고`,
  summary: days => days ? `지난 일주일 중 ${days}일 공부했어요.` : "지난 일주일은 쉬었어요.",
  pattern: "내 공부 패턴",
  slots: "공부한 날",
  count: "하루 공부 횟수",
  band: "10문제 중 정답",
  goal: "이번 주 목표",
  weekGoal: value => `주 ${value}일`,
  less: "목표 하루 줄이기",
  more: "목표 하루 늘리기",
  alarm: "알림",
  receive: "저녁 알림",
  time: "받을 시간",
  upcoming: label => `다음 알림: ${label}`,
  history: "킵고가 보낸 알림",
  past: {
    send: "보냈어요", quiet: "보내지 않았어요", ifEnabled: title => `알림을 켰다면 · ${title}`,
    over: (risk, threshold) => `위험도 ${risk}%로 기준 ${threshold}%를 넘었어요`,
    at: (risk, threshold) => `위험도 ${risk}%로 기준 ${threshold}%에 닿았어요`,
    under: risk => `위험도 ${risk}%로 기준보다 낮았어요`
  },
  future: {
    send: "보낼 예정이에요", quiet: "보내지 않을 거예요", ifEnabled: title => `알림을 켜면 받을 내용 · ${title}`,
    over: (risk, threshold) => `위험도 ${risk}%로 기준 ${threshold}%를 넘을 거예요`,
    at: (risk, threshold) => `위험도 ${risk}%로 기준 ${threshold}%에 닿을 거예요`,
    under: risk => `위험도 ${risk}%로 기준보다 낮을 거예요`
  },
  record: "이번 주 기록",
  weekdays: "월화수목금토일",
  restart: "처음부터 다시",
  restartNote: "답과 기록을 지우고 첫 질문으로 가요."
};

function serviceMy(root, ctx) {
  const copy = SV_MY;
  const {data, day, answers, labels} = ctx;
  const {today} = data;
  const name = ctx.name?.trim();
  const week = day.next?.week ?? today.week;
  const plannedDay = data.alarm?.days;
  const practiceOffset = day.from === "notify" ? plannedDay ?? 0 : 0;
  const currentOffset = ctx.reminderOffset ?? (day.next ? practiceOffset + 1 : 0);
  const currentWeekday = (today.today_index + currentOffset) % 7;
  const studiedDays = [];
  for (let age = 0; age < 7; age++) {
    const weekday = (currentWeekday - age + 7) % 7;
    const practiced = age <= currentWeekday ? week[weekday] :
      answers.slots.includes(age - currentOffset) || (day.next && age === 1 && day.correct != null);
    if (practiced) studiedDays.push(FLOW_TEXT.weekday(copy.weekdays[weekday]));
  }
  let goal = day.goal_days ?? answers.goal_days;
  const dot = (done, index) => {
    const weekday = copy.weekdays[index];
    const label = `${weekday}요일, ${done ? FLOW_TEXT.practiced : FLOW_TEXT.noPractice}`;
    return `<li aria-label="${label}" data-done="${done}"><span aria-hidden="true">${weekday}</span><i aria-hidden="true"></i></li>`;
  };

  root.innerHTML = `<div class="sv-my-screen">
    <h2 class="sv-my-title" data-focus tabindex="-1">${copy.page}</h2>
    <header class="sv-my-profile">
      <span class="sv-my-avatar"><img src="app/static/img/start/pose-hello.webp" alt=""></span>
      <div><strong class="sv-my-profile-title"></strong><p>${copy.summary(studiedDays.length)}</p></div>
    </header>
    <section class="sv-my-group">
      <h3>${copy.pattern}</h3>
      <dl class="sv-my-list">
        <div class="sv-my-row"><dt>${copy.slots}</dt><dd class="sv-my-slots"></dd></div>
        <div class="sv-my-row"><dt>${copy.count}</dt><dd class="sv-my-count"></dd></div>
        <div class="sv-my-row"><dt>${copy.band}</dt><dd class="sv-my-band"></dd></div>
      </dl>
    </section>
    <section class="sv-my-group">
      <h3>${copy.goal}</h3>
      <div class="sv-my-list"><div class="sv-my-row">
        <span class="sv-my-week-goal"></span>
        <div class="sv-my-stepper">
          <button type="button" class="sv-my-less" aria-label="${copy.less}">−</button>
          <output class="sv-my-days" aria-live="polite"></output>
          <button type="button" class="sv-my-more" aria-label="${copy.more}">+</button>
        </div>
      </div></div>
    </section>
    <section class="sv-my-group">
      <h3>${copy.alarm}</h3>
      <div class="sv-my-list">
        <label class="sv-my-row sv-my-alarm-row"><span>${copy.receive}
          <span class="sv-my-upcoming" role="status"></span></span>
          <input class="sv-my-switch" type="checkbox" role="switch" aria-label="${copy.receive}">
        </label>
        <fieldset class="sv-my-times" aria-label="${copy.time}" hidden>
          ${SV_ALARM.times.map(([time, label]) =>
            `<label class="sv-my-chip sv-alarm-choice"><input type="radio" name="sv-my-time" value="${time}"><span>${label}</span></label>`).join("")}
        </fieldset>
      </div>
    </section>
    ${data.history?.length ? `<section class="sv-my-group">
      <h3>${copy.history}</h3>
      <ul class="sv-my-list sv-my-history" aria-label="${copy.history}"></ul>
    </section>` : ""}
    <section class="sv-my-group sv-my-record">
      <h3>${copy.record}</h3>
      <div class="sv-my-list">
        <ul class="sv-my-week" aria-label="${copy.record}">${week.map(dot).join("")}</ul>
      </div>
    </section>
    <button class="sv-my-restart" type="button">${copy.restart}</button>
    <p class="sv-my-reset-note">${copy.restartNote}</p>
  </div>`;

  const find = name => root.querySelector(".sv-my-" + name);
  find("profile-title").textContent = name ? copy.profile(name) : copy.title;
  find("slots").textContent = studiedDays.length ? studiedDays.join(" · ") : FLOW_TEXT.none;
  find("count").textContent = labels.per_day;
  find("band").textContent = labels.band;

  function renderGoal() {
    find("week-goal").textContent = copy.weekGoal(goal);
    find("days").textContent = goal;
    find("less").disabled = goal <= 1;
    find("more").disabled = goal >= 7;
  }

  function changeGoal(delta) {
    goal = Math.min(7, Math.max(1, goal + delta));
    day.goal_days = goal;
    renderGoal();
  }

  const toggle = find("switch");
  const times = find("times");
  toggle.checked = Boolean(day.alarm?.on);
  const savedTime = day.alarm?.time;
  const savedChoice = [...times.elements].find(input => input.value === savedTime);
  (savedChoice ?? times.querySelector('[value="20:30"]')).checked = true;
  function renderHistory() {
    const list = find("history");
    if (!list) return;
    const setting = {on: toggle.checked, time: times.querySelector(":checked").value};
    const base = new Date(day.alarmDate ?? Date.now());
    if (day.alarmDate != null) base.setDate(base.getDate() - (plannedDay ?? 0));
    const rows = data.history.map(({offset, risk, send, title}) => {
      const date = new Date(base);
      date.setDate(date.getDate() + offset);
      const past = offset < currentOffset;
      const wording = past ? copy.past : copy.future;
      const alarm = past ? day.pastAlarm ?? setting : setting;
      const timeLabel = SV_ALARM.times.find(([value]) => value === alarm.time)?.[1] ?? alarm.time;
      const row = document.createElement("li");
      row.innerHTML = `<span class="sv-my-history-date"></span><strong></strong><p></p>`;
      row.firstElementChild.textContent = `${FLOW_TEXT.date(date)} ${FLOW_TEXT.weekday(FLOW_TEXT.weekdays[date.getDay()])} · ${timeLabel}`;
      const deliver = send && alarm.on;
      const status = row.querySelector("strong");
      status.textContent = deliver ? wording.send : wording.quiet;
      if (send) {
        const message = name ? `${name}님, ${title}` : title;
        const subject = document.createElement("span");
        subject.textContent = deliver ? message : wording.ifEnabled(message);
        status.after(subject);
      }
      const percent = risk.toFixed(1);
      const threshold = data.threshold.toFixed(1);
      row.querySelector("p").textContent = !send ? wording.under(percent) :
        risk === data.threshold ? wording.at(percent, threshold) : wording.over(percent, threshold);
      return row;
    });
    list.replaceChildren(...rows);
  }

  function renderAlarm() {
    times.hidden = !toggle.checked;
    find("upcoming").textContent = FLOW_TEXT.alarmStatus(ctx, copy.upcoming);
    renderHistory();
  }
  function changeAlarm() {
    if (day.next && !day.pastAlarm) day.pastAlarm = day.alarm;
    if (!day.next) delete day.pastAlarm;
    day.alarm = {on: toggle.checked, time: times.querySelector(":checked").value};
    renderAlarm();
  }

  find("less").onclick = () => changeGoal(-1);
  find("more").onclick = () => changeGoal(1);
  toggle.onchange = changeAlarm;
  times.onchange = changeAlarm;
  find("restart").onclick = () => ctx.restart();
  renderGoal();
  renderAlarm();
}

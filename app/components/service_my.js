const SV_MY = {
  page: "마이",
  title: "나의 킵고",
  rename: "이름 바꾸기",
  save: "저장",
  cancel: "취소",
  since: date => `${date}부터 함께했어요`,
  path: "이번 주 연습 길",
  stats: "통계",
  streak: "연속 연습",
  recent: "최근 일주일 연습",
  complete: "오늘 완료",
  days: value => `${value}일`,
  badges: "배지",
  first: "첫 연습",
  firstHint: "연습을 한 번 하면 받아요",
  three: "3일 연속",
  threeHint: "3일 이어서 연습하면 받아요",
  perfect: "만점",
  perfectHint: count => `${count}문제를 모두 맞히면 받아요`,
  settings: "설정",
  slots: "공부한 날",
  count: "하루 공부 횟수",
  band: "10문제 중 정답",
  goal: "이번 주 목표",
  weekGoal: value => `주 ${value}일 목표`,
  less: "목표 하루 줄이기",
  more: "목표 하루 늘리기",
  receive: "저녁 알림",
  off: "꺼짐",
  alarmOff: "꺼져 있어요",
  unscheduled: "예정 없음",
  time: "받을 시간",
  upcoming: label => `다음 알림: ${label}`,
  history: "킵고의 학습 알림",
  quietTitle: day => `${day}은 알림 없이도 괜찮아요`,
  alarmOffTitle: day => `${day}은 알림을 꺼 두셨어요`,
  scheduledTitle: day => `${day}은 복습을 챙겨드릴게요`,
  deliveredTitle: day => `${day} 복습 알림을 보냈어요`,
  quietBody: "학습 습관을 잘 유지하고 있어요!",
  alarmOffBody: "알림을 켜면 복습을 챙겨드릴게요.",
  reminderBody: (prefix, day) => `${prefix}${day}도 학습 습관을 이어가 볼까요?`,
  quietMeta: (risk, threshold) => `예측 위험도 ${risk}% · 알림 기준 ${threshold}%`,
  reminderMeta: risk => `추가 학습이 없을 경우 예상 위험도 ${risk}%`,
  weekdays: "월화수목금토일",
  restart: "처음부터 다시",
  restartNote: "답과 기록을 지우고 첫 질문으로 가요."
};

const SV_MY_ICONS = {
  pencil: '<path d="m14.5 5.5 4 4M4 20l4.5-1 12-12a2.8 2.8 0 0 0-4-4l-12 12Z"/>',
  flame: '<path d="M13 2c1 6-4 6-3 11-2-1-3-3-3-5-2 2-4 5-3 9a8 8 0 0 0 16-2c0-4-3-8-7-13Z"/><path fill="white" d="M12 14c0 2-2 3-2 5a3 3 0 0 0 6 0c0-2-2-4-4-5Z"/>',
  rolling: '<rect x="2" y="13" width="5" height="8" rx="1.5"/><rect x="9.5" y="8" width="5" height="13" rx="1.5"/><rect x="17" y="3" width="5" height="18" rx="1.5"/>',
  target: '<circle cx="12" cy="12" r="10"/><circle fill="none" stroke="white" stroke-width="1.8" cx="12" cy="12" r="6"/><circle fill="white" cx="12" cy="12" r="2"/>',
  bell: '<path d="M4 18c0-2 2.2-3.4 2.2-7.3 0-3.6 1.8-6 4.3-6.7V3a1.5 1.5 0 0 1 3 0v1c2.5.7 4.3 3.1 4.3 6.7 0 3.9 2.2 5.3 2.2 7.3H4Zm5.4 1.5h5.2a2.7 2.7 0 0 1-5.2 0Z"/>',
  "bell-off": '<path d="M3 3l18 18M10 4.4a6 6 0 0 1 8 5.6v2M6.6 7.4A6 6 0 0 0 6 10c0 4-2 6-2 7h13M10 20a2.3 2.3 0 0 0 4 0"/>',
  check: '<circle cx="12" cy="12" r="9"/><path d="m8 12 2.6 2.7L16 9"/>',
  chevron: '<path d="m9 5 7 7-7 7"/>'
};

function serviceMy(root, ctx) {
  const copy = SV_MY;
  const {data, day, answers, labels} = ctx;
  const {today} = data;
  const questionCount = data.practice.items.length;
  let name = ctx.name?.trim() ?? "";
  const active = day.next ?? today;
  const week = active.week;
  const plannedDay = data.alarm?.days;
  const currentOffset = ctx.reminderOffset;
  const currentWeekday = (today.today_index + currentOffset) % 7;
  const studiedDays = [];
  for (let age = 0; age < 7; age++) {
    const weekday = (currentWeekday - age + 7) % 7;
    const practiced = age <= currentWeekday ? week[weekday] :
      answers.slots.includes(age - currentOffset) || (day.next && age === 1 && day.correct != null);
    if (practiced) studiedDays.push(FLOW_TEXT.weekday(copy.weekdays[weekday]));
  }
  const streak = active.streak ?? 0;
  const done = active.done_days ?? week.filter(Boolean).length;
  let goal = day.goal_days ?? answers.goal_days;
  const icon = key => `<svg class="sv-my-icon sv-my-${key}-icon" viewBox="0 0 24 24" aria-hidden="true">${SV_MY_ICONS[key]}</svg>`;
  const stat = (key, label, value, badge = "") => `<div class="sv-my-card sv-my-stat">
    <dt>${icon(key)}<span>${label}</span>${badge ? `<span class="sv-my-complete">${badge}</span>` : ""}</dt>
    <dd class="sv-my-${key}-value">${value}</dd>
  </div>`;
  const badge = (id, pose, title, hint, max, value = 0) => {
    const progress = ctx.earned?.has(id) ? max : Math.min(value, max);
    const fraction = `${progress} / ${max}`;
    return `<li class="sv-my-badge" data-earned="${progress === max}">
      <span class="sv-my-badge-art"><img src="app/static/img/start/pose-${pose}.webp" alt=""></span>
      <div><strong>${title}</strong><p>${hint}</p>
        <div class="sv-my-bar" role="progressbar" aria-label="${title}" aria-valuenow="${progress}" aria-valuemin="0" aria-valuemax="${max}" aria-valuetext="${fraction}">
          <i style="width:${100 * progress / max}%"></i><span aria-hidden="true">${fraction}</span>
        </div>
      </div>
    </li>`;
  };

  root.innerHTML = `<div class="sv-my-screen">
    <h2 class="sr" data-focus tabindex="-1">${copy.page}</h2>
    <header class="sv-my-profile">
      <div class="sv-my-banner">
        <img src="app/static/img/start/pose-hello.webp" alt="">
        <button type="button" class="sv-my-edit" aria-label="${copy.rename}" aria-expanded="false" aria-controls="sv-my-editor">${icon("pencil")}</button>
      </div>
      <h3 class="sv-my-profile-title"></h3>
      <form id="sv-my-editor" class="sv-my-editor name-question" hidden>
        <input class="sv-my-name" type="text" maxlength="10" autocomplete="off" aria-label="${copy.rename}"
          aria-describedby="sv-my-privacy" placeholder="${FLOW_TEXT.namePlaceholder}">
        <small id="sv-my-privacy">${FLOW_TEXT.namePrivacy}</small>
        <div><button type="submit" class="sv-my-save">${copy.save}</button>
          <button type="button" class="sv-my-cancel">${copy.cancel}</button></div>
      </form>
      <p class="sv-my-since"></p>
      <div class="sv-my-links"><a href="#sv-my-settings" class="sv-my-week-goal"></a>
        <a href="#sv-my-settings" class="sv-my-alarm-link"></a></div>
    </header>
    <section class="sv-my-path" aria-label="${copy.path}"></section>
    <section class="sv-my-group">
      <h3>${copy.stats}</h3>
      <dl class="sv-my-stats">
        ${stat("flame", copy.streak, copy.days(streak), week[currentWeekday] ? copy.complete : "")}
        ${stat("rolling", copy.recent, copy.days(studiedDays.length))}
        ${stat("target", copy.goal, "")}
        ${stat("bell", FLOW_TEXT.nextReminder, "")}
      </dl>
    </section>
    <section class="sv-my-group">
      <h3>${copy.badges}</h3>
      <ul class="sv-my-card sv-my-badges">
        ${badge("first", "note-up", copy.first, copy.firstHint, 1)}
        ${badge("streak3", "leap", copy.three, copy.threeHint, 3, streak)}
        ${badge("perfect", "cheer", copy.perfect, copy.perfectHint(questionCount), questionCount, day.correct ?? 0)}
      </ul>
    </section>
    <section class="sv-my-group">
      <h3 class="sv-my-settings-title" tabindex="-1">${copy.settings}</h3>
      <div id="sv-my-settings" class="sv-my-card sv-my-list">
        <div class="sv-my-row"><span>${copy.goal}</span>
          <div class="sv-my-stepper">
            <button type="button" class="sv-my-less" aria-label="${copy.less}">−</button>
            <output class="sv-my-days" aria-live="polite"></output>
            <button type="button" class="sv-my-more" aria-label="${copy.more}">+</button>
          </div>
        </div>
        <label class="sv-my-row sv-my-alarm-row"><span>${copy.receive}
          <span class="sv-my-upcoming" role="status"></span></span>
          <input class="sv-my-switch" type="checkbox" role="switch" aria-label="${copy.receive}">
        </label>
        <fieldset class="sv-my-times" aria-label="${copy.time}" hidden>
          ${SV_ALARM.times.map(([time, label]) =>
            `<label class="sv-my-chip sv-alarm-choice"><input type="radio" name="sv-my-time" value="${time}"><span>${label}</span></label>`).join("")}
        </fieldset>
        <button class="sv-my-row sv-my-criteria" type="button" aria-haspopup="dialog">${SV_NOTIFY.why}${icon("chevron")}</button>
        <dl class="sv-my-details">
          <div class="sv-my-row"><dt>${copy.slots}</dt><dd class="sv-my-slots"></dd></div>
          <div class="sv-my-row"><dt>${copy.count}</dt><dd class="sv-my-count"></dd></div>
          <div class="sv-my-row"><dt>${copy.band}</dt><dd class="sv-my-band"></dd></div>
        </dl>
      </div>
    </section>
    <section class="sv-my-group">
      <h3>${copy.history}</h3>
      <ul class="sv-my-card sv-my-history" aria-label="${copy.history}"></ul>
    </section>
    <p id="sv-my-reset-note" class="sv-my-reset-note">${copy.restartNote}</p>
    <button class="sv-my-restart" type="button" aria-describedby="sv-my-reset-note">${copy.restart}</button>
    <dialog class="sv-notify-sheet" aria-label="${SV_NOTIFY.why}" aria-describedby="sv-my-reason">
      <p id="sv-my-reason">${SV_NOTIFY.reason}</p>
      <form method="dialog"><button type="submit" autofocus>${SV_NOTIFY.close}</button></form>
    </dialog>
  </div>`;

  const find = key => root.querySelector(".sv-my-" + key);
  const path = find("path");
  const title = find("profile-title");
  const editor = find("editor");
  const field = find("name");
  const edit = find("edit");
  title.textContent = name || copy.title;
  if (ctx.since) find("since").textContent = copy.since(FLOW_TEXT.date(new Date(ctx.since + "T00:00:00")));
  find("slots").textContent = studiedDays.length ? studiedDays.join(" · ") : FLOW_TEXT.none;
  find("count").textContent = labels.per_day;
  find("band").textContent = labels.band;
  find("links").onclick = event => {
    if (!event.target.closest("a")) return;
    event.preventDefault();
    const heading = find("settings-title");
    heading.focus({preventScroll: true});
    heading.scrollIntoView({block: "start"});
  };

  function setEditing(open) {
    editor.hidden = !open;
    title.hidden = open;
    edit.setAttribute("aria-expanded", String(open));
    if (open) {
      field.value = name;
      field.focus();
      field.select();
    } else edit.focus({preventScroll: true});
  }
  edit.onclick = () => setEditing(editor.hidden);
  find("cancel").onclick = () => setEditing(false);
  editor.onkeydown = event => {
    if (event.key === "Escape" && !event.isComposing) {
      event.preventDefault();
      event.stopPropagation();
      setEditing(false);
    }
  };
  editor.onsubmit = event => {
    event.preventDefault();
    name = ctx.rename(field.value);
    title.textContent = name || copy.title;
    setEditing(false);
    renderHistory();
  };

  function renderGoal() {
    servicePath(path, ctx);
    find("week-goal").textContent = copy.weekGoal(goal);
    find("days").textContent = copy.days(goal);
    find("target-value").textContent = FLOW_TEXT.goalProgress(done, goal);
    find("less").setAttribute("aria-disabled", String(goal <= 1));
    find("more").setAttribute("aria-disabled", String(goal >= 7));
  }
  function changeGoal(delta) {
    if (goal + delta < 1 || goal + delta > 7) return;
    goal += delta;
    day.goal_days = goal;
    renderGoal();
  }

  const toggle = find("switch");
  const times = find("times");
  toggle.checked = Boolean(day.alarm?.on);
  const savedChoice = [...times.elements].find(input => input.value === day.alarm?.time);
  (savedChoice ?? times.querySelector('[value="20:30"]')).checked = true;
  function historyOutcome(entry, sentTitle) {
    if (sentTitle != null) return data.evening;
    if (entry.offset === 0 && day.from === "today" && day.correct != null) {
      const risk = (data.practice.after_today ?? data.practice.after)[day.correct];
      return {risk, send: plannedDay === 0 && risk >= data.threshold};
    }
    if (entry.offset === currentOffset && day.next) return {risk: day.next.risk, send: day.next.send ?? entry.send};
    return entry;
  }
  function renderHistory() {
    const list = find("history");
    const setting = {on: toggle.checked, time: times.querySelector(":checked").value};
    const base = new Date(day.alarmDate ?? Date.now());
    if (day.alarmDate != null) base.setDate(base.getDate() - (plannedDay ?? 0));
    const history = [...(data.history ?? [])];
    if (day.next && !history.some(entry => entry.offset === currentOffset)) history.push({offset: currentOffset});
    const rows = [];
    for (const entry of history) {
      const {offset} = entry;
      const date = new Date(base);
      date.setDate(date.getDate() + offset);
      const sentTitle = ctx.sent?.[flowDateKey(date)];
      const {risk, send} = historyOutcome(entry, sentTitle);
      if (risk == null) continue;
      const delivered = sentTitle != null;
      const alarm = delivered || offset < currentOffset ? day.pastAlarm ?? setting : setting;
      const timeLabel = SV_ALARM.times.find(([value]) => value === alarm.time)?.[1] ?? alarm.time;
      const reminder = delivered || send;
      const alarmOff = reminder && !delivered && !alarm.on;
      const rowIcon = alarmOff ? "bell-off" : reminder ? "bell" : "check";
      const dayWord = offset === currentOffset ? "오늘" : offset === currentOffset + 1 ? "내일" : "이날";
      const row = document.createElement("li");
      row.innerHTML = `<span class="sv-my-history-date"></span><strong>${icon(rowIcon)}</strong><p></p><small></small>`;
      row.firstElementChild.textContent = `${FLOW_TEXT.date(date)} ${FLOW_TEXT.weekday(FLOW_TEXT.weekdays[date.getDay()])} · ${timeLabel}`;
      const percent = risk.toFixed(1);
      if (alarmOff) {
        row.querySelector("strong").append(copy.alarmOffTitle(dayWord));
        row.querySelector("p").textContent = copy.alarmOffBody;
      } else if (reminder) {
        const prefix = delivered ? sentTitle.slice(0, -data.evening.title.length) : name ? `${name}님, ` : "";
        row.querySelector("strong").append(delivered ? copy.deliveredTitle(dayWord) : copy.scheduledTitle(dayWord));
        row.querySelector("p").textContent = copy.reminderBody(prefix, dayWord);
      } else {
        row.querySelector("strong").append(copy.quietTitle(dayWord));
        row.querySelector("p").textContent = copy.quietBody;
      }
      row.querySelector("small").textContent = reminder ? copy.reminderMeta(percent) : copy.quietMeta(percent, data.threshold.toFixed(1));
      rows.push(row);
    }
    list.replaceChildren(...rows);
    list.closest("section").hidden = rows.length === 0;
  }

  function renderAlarm() {
    times.hidden = !toggle.checked;
    const time = times.querySelector(":checked + span").textContent;
    find("alarm-link").textContent = `${copy.receive} ${toggle.checked ? time : copy.off}`;
    const status = FLOW_TEXT.alarmStatus(ctx, (when, value) => ({label: copy.upcoming(when), value}), {
      off: {label: copy.alarmOff, value: copy.off},
      none: {label: FLOW_TEXT.noReminder, value: copy.unscheduled}
    });
    find("upcoming").textContent = status.label;
    find("bell-value").textContent = status.value;
    renderHistory();
  }
  function changeAlarm() {
    if (day.next && !day.pastAlarm) day.pastAlarm = day.alarm;
    if (!day.next) delete day.pastAlarm;
    day.alarm = {on: toggle.checked, time: times.querySelector(":checked").value};
    renderAlarm();
  }

  const sheet = root.querySelector(".sv-notify-sheet");
  const criteria = find("criteria");
  criteria.onclick = () => sheet.showModal();
  sheet.onclose = () => criteria.focus({preventScroll: true});
  find("less").onclick = () => changeGoal(-1);
  find("more").onclick = () => changeGoal(1);
  toggle.onchange = changeAlarm;
  times.onchange = changeAlarm;
  find("restart").onclick = () => ctx.restart();
  renderGoal();
  renderAlarm();
}

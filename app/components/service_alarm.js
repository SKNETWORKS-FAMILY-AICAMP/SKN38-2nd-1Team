const SV_ALARM = {
  today: "오늘은 연습을 놓치기 쉬워요",
  later: (days, weekday) => `${days}일 뒤 ${weekday}에 연습을 놓치기 쉬워요`,
  prevent: when => `${when} 저녁에 다시 연습할 시간이에요`,
  clear: "이번 주는 위험한 날이 없어요. 위험해지면 그날 저녁에 알려 드릴게요.",
  pending: "위험해지면 그날 저녁에 알려 드릴게요.",
  time: "알림 받을 시간",
  times: [["19:00", "오후 7:00"], ["20:00", "오후 8:00"], ["20:30", "오후 8:30"]],
  accept: "알림 받기",
  decline: "괜찮아요",
};

function serviceAlarm(root, ctx) {
  const {alarm} = ctx.data;
  const offset = typeof alarm?.days === "string" && alarm.days.trim() ? Number(alarm.days) : alarm?.days;
  const days = Number.isFinite(offset) ? offset : null;
  const date = new Date(ctx.day.alarmDate ?? Date.now());
  if (ctx.day.alarmDate == null) {
    date.setDate(date.getDate() + (days ?? 0));
    ctx.day.alarmDate = date.getTime();
  }
  let title = alarm ? SV_ALARM.clear : SV_ALARM.pending;
  if (days != null) {
    const weekday = date.toLocaleDateString("ko-KR", {weekday: "long"});
    if (alarm.level === "prevent") {
      title = SV_ALARM.prevent(days === 0 ? "오늘" : `${days}일 뒤 ${weekday}`);
    } else {
      title = days === 0 ? SV_ALARM.today : SV_ALARM.later(days, weekday);
    }
  }

  const saved = ctx.day.alarm?.time;
  const time = SV_ALARM.times.some(([value]) => value === saved) ? saved : "20:30";
  const choices = SV_ALARM.times.map(([value, label]) => `<label class="sv-alarm-choice">
    <input type="radio" name="sv-alarm-time" value="${value}" ${value === time ? "checked" : ""}>
    <span>${label}</span>
  </label>`).join("");
  root.innerHTML = `<div class="sv-alarm-screen">
    <section class="sv-alarm-sheet" role="dialog" aria-modal="true" aria-labelledby="sv-alarm-title">
      <img class="sv-alarm-mascot" src="app/static/img/start/pose-explain.webp" alt="">
      <h2 id="sv-alarm-title" data-focus tabindex="-1">${title}</h2>
      <fieldset class="sv-alarm-times">
        <legend>${SV_ALARM.time}</legend>
        <div>${choices}</div>
      </fieldset>
      <button type="button" class="sv-alarm-accept">${SV_ALARM.accept}</button>
      <button type="button" class="sv-alarm-decline">${SV_ALARM.decline}</button>
    </section>
    <div class="sv-alarm-backdrop" inert aria-hidden="true"></div>
  </div>`;
  function finish(on) {
    ctx.day.alarm = {on, time: root.querySelector(".sv-alarm-choice input:checked").value};
    ctx.next();
  }
  root.querySelector(".sv-alarm-times").onchange = event => {
    ctx.day.alarm = {...ctx.day.alarm, time: event.target.value};
  };
  root.querySelector(".sv-alarm-accept").onclick = () => finish(true);
  root.querySelector(".sv-alarm-decline").onclick = () => finish(false);
}

const SV_NOTIFY = {
  screen: "그날 저녁",
  app: "킵고",
  now: "지금",
  quiet: "오늘은 알림을 보내지 않아요",
  off: "알림을 꺼 두셨어요. 마이에서 켤 수 있어요.",
  tomorrow: "다음 날로 넘어가기",
  close: "닫기",
  why: "알림 기준",
  reason: "알림이 한 번 더 가는 것보다 그만두려는 사람을 놓치는 게 더 아까워서 기준을 낮췄어요.",
};

function serviceNotify(root, ctx) {
  const {alarm, evening} = ctx.data;
  const off = ctx.day.alarm?.on === false;
  const send = evening.send && !off;
  const scheduled = new Date(ctx.day.alarmDate ?? Date.now());
  if (ctx.day.alarmDate == null) scheduled.setDate(scheduled.getDate() + (alarm?.days ?? 0));
  const date = scheduled.toLocaleDateString("ko-KR", {month: "long", day: "numeric", weekday: "long"});
  const banner = `<button class="sv-notify-banner" type="button">
    <img class="sv-notify-icon" src="app/static/img/start/app-keepgo.webp" alt="">
    <span class="sv-notify-message">
      <span class="sv-notify-meta"><span>${SV_NOTIFY.app}</span><span>${SV_NOTIFY.now}</span></span>
      <strong class="sv-notify-title"></strong>
      <span class="sv-notify-body"></span>
    </span>
    <span class="sv-notify-arrow" aria-hidden="true">→</span>
  </button>`;

  root.innerHTML = `<div class="sv-notify-screen" data-still="${ctx.reduced}">
    <section class="sv-notify-lock" aria-label="${SV_NOTIFY.screen}">
      <svg class="sv-notify-status" viewBox="0 0 60 14" aria-hidden="true">
        <path fill="currentColor" d="M0 9h3v4H0zm5-3h3v7H5zm5-3h3v10h-3zm5-3h3v13h-3z"/>
        <path d="M22 4q7-6 14 0m-12 3q5-4 10 0m-8 3q3-2 6 0" fill="none" stroke="currentColor" stroke-width="2"/>
        <rect x="40" y="2" width="17" height="10" rx="2" fill="none" stroke="currentColor"/>
        <rect x="42" y="4" width="13" height="6" rx="1" fill="currentColor"/><path d="M59 5v4" stroke="currentColor"/>
      </svg>
      <div class="sv-notify-clock">
        <span class="sv-notify-date">${date}</span>
        <time data-focus tabindex="-1"></time>
      </div>
      <div class="sv-notify-note">
        <button type="button" class="sv-notify-why" aria-haspopup="dialog">${SV_NOTIFY.why}</button>
      </div>
      ${send ? banner : `<div class="sv-notify-quiet"><p>${off ? SV_NOTIFY.off : SV_NOTIFY.quiet}</p>
        <button type="button" class="sv-notify-tomorrow">${SV_NOTIFY.tomorrow}</button></div>`}
      <div class="sv-notify-shortcuts" aria-hidden="true">
        <span><svg viewBox="0 0 24 24"><path d="M7 3h10v4l-3 4v8a2 2 0 0 1-4 0v-8L7 7zm0 3h10m-7 6h4"/></svg></span>
        <span><svg viewBox="0 0 24 24"><path d="M4 7h4l2-3h4l2 3h4v13H4Z"/><circle cx="12" cy="13" r="3.5"/></svg></span>
      </div>
      <dialog class="sv-notify-sheet" aria-label="${SV_NOTIFY.why}" aria-describedby="sv-notify-reason">
        <p id="sv-notify-reason">${SV_NOTIFY.reason}</p>
        <form method="dialog"><button type="submit" autofocus>${SV_NOTIFY.close}</button></form>
      </dialog>
    </section>
  </div>`;
  const time = root.querySelector("time");
  time.dateTime = ctx.day.alarm?.time ?? evening.time;
  const [hour, minute] = time.dateTime.split(":");
  time.textContent = `${Number(hour) % 12 || 12}:${minute}`;
  if (send) {
    const name = ctx.name?.trim();
    const title = ctx.deliveredTitle(scheduled, name ? `${name}님, ${evening.title}` : evening.title);
    root.querySelector(".sv-notify-banner").setAttribute("aria-label", `${title} ${evening.body}`);
    root.querySelector(".sv-notify-title").textContent = title;
    root.querySelector(".sv-notify-body").textContent = evening.body;
  }
  root.querySelector(".sv-notify-banner, .sv-notify-tomorrow").onclick = () => ctx.next();
  const sheet = root.querySelector(".sv-notify-sheet");
  const why = root.querySelector(".sv-notify-why");
  why.onclick = () => sheet.showModal();
  sheet.onclose = () => why.focus({preventScroll: true});
}

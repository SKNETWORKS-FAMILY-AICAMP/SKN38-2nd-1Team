const SV_STREAK = {
  continued: days => `${days}일 연속이에요!`,
  restarted: "다시 시작했어요. 오늘이 1일째예요.",
  recorded: "오늘도 연습을 기록했어요!",
  next: "다음 날 아침으로"
};

function serviceStreak(root, ctx) {
  const days = ctx.day.next?.streak;
  const hasCount = Number.isInteger(days) && days > 0;
  const offset = ctx.day.from === "notify" ? ctx.data.alarm?.days ?? 0 : 0;
  const restarted = days === 1 && ctx.answers.slots.some(slot => slot + offset > 1);
  const heading = restarted ? SV_STREAK.restarted : hasCount ? SV_STREAK.continued(days) : SV_STREAK.recorded;
  root.innerHTML = `<section class="sv-streak-screen">
    <div class="sv-streak-content">
      <div class="sv-streak-art" aria-hidden="true">
        <img src="app/static/img/start/pose-cheer.webp" alt="">
        <span class="sv-streak-burst"><i></i><i></i><i></i><i></i><i></i><i></i></span>
      </div>
      ${hasCount ? `<strong class="sv-streak-number" aria-hidden="true">${days}</strong>` : ""}
      <h2 class="sv-streak-heading" data-focus tabindex="-1">${heading}</h2>
    </div>
    <button type="button" class="sv-streak-next">${SV_STREAK.next}</button>
  </section>`;
  root.querySelector(".sv-streak-next").onclick = () => ctx.next();
  if (ctx.reduced || matchMedia("(prefers-reduced-motion: reduce)").matches || !hasCount) return;

  root.querySelector(".sv-streak-art").dataset.animate = "";
  const number = root.querySelector(".sv-streak-number");
  const start = performance.now();
  number.textContent = "0";
  function count(now) {
    if (!number.isConnected) return;
    const progress = Math.min(1, Math.max(0, (now - start) / 460));
    number.textContent = Math.round(days * (1 - (1 - progress) ** 2));
    if (progress < 1) requestAnimationFrame(count);
  }
  requestAnimationFrame(count);
}

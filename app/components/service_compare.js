function compareCard(c) {
  if (!c) return "";
  const entities = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"};
  const escape = value => String(value).replace(/[&<>"']/g, char => entities[char]);
  const groups = [["me", "나"], ["kept", "계속한 학습자"], ["left", "멈춘 학습자"]];
  const bars = c.habits.map(habit => {
    const maximum = Math.max(0, ...groups.map(([key]) => Number(habit[key])));
    const rows = groups.map(([key, name]) => {
      const fraction = maximum > 0 ? Number(habit[key]) / maximum : 0;
      const width = (100 * Math.max(0, Math.min(1, fraction))).toFixed(2);
      return `<div class="compare-row compare-${escape(key)}">
        <dt>${escape(name)}</dt>
        <dd><span class="compare-track" aria-hidden="true"><i style="width:${escape(width)}%"></i></span>
          <span class="compare-value">${escape(habit[key + "_text"])}</span></dd>
      </div>`;
    }).join("");
    return `<section class="compare-habit"><h3>${escape(habit.label)}</h3><dl>${rows}</dl></section>`;
  }).join("");
  return `<section class="compare-card" aria-label="다른 학습자와 비교">
    <h2>다른 학습자와 비교</h2>${bars}
    <div class="compare-tip"><h3>킵고의 코칭</h3><p>${escape(c.tip)}</p></div>
    <p class="compare-source">학습자 ${escape(Number(c.total).toLocaleString("ko-KR"))}명의 기록이에요. 멈춘 학습자는 4일 안에 돌아오지 않은 학습자예요.</p>
  </section>`;
}

function tierCard(t) {
  const entities = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"};
  const escape = value => String(value).replace(/[&<>"']/g, char => entities[char]);
  const percent = value => Number(value).toFixed(1) + "%";
  const count = value => Number(value).toLocaleString("ko-KR");
  const check = '<svg aria-hidden="true" viewBox="0 0 16 16" fill="none"><path d="m3 8 3 3 7-7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  const rows = t.tiers.map((tier, index) => {
    const current = tier.level === t.level;
    const share = Math.min(100, Math.max(0, Number(tier.share)));
    const startsGroup = index === 0 || tier.group !== t.tiers[index - 1].group;
    const group = startsGroup
      ? `<span class="tier-group">위험도 ${escape(percent(t.threshold))} ${tier.group === "high" ? "이상" : "미만"}</span>`
      : "";
    return `<li class="tier-item"${current ? ' aria-current="true"' : ""}>${group}
      <div class="tier-row">
        <span class="tier-name">${escape(tier.name)}${current ? '<small class="tier-me">나</small>' : ""}</span>
        <span class="tier-rule">${escape(tier.rule)}</span>
        <span class="tier-track" aria-hidden="true"><i style="width:${escape(percent(share))}"></i></span>
        <span class="tier-share">${escape(percent(share))}</span>
      </div></li>`;
  }).join("");
  const checks = t.checks.map(line => `<li class="tier-check">${check}<span>${escape(line)}</span></li>`).join("");
  return `<section class="tier-card" aria-label="내 알림 단계">
    <h2>내 알림 단계</h2><ul class="tier-list">${rows}</ul>
    <h3>이 단계인 이유</h3><ul class="tier-checks">${checks}</ul>
    <p class="tier-rank">검증 학습자 100명 중 <strong>${escape(count(t.higher))}명</strong>이 나보다 위험도가 높아요.</p>
    <p class="tier-source">검증 학습자 ${escape(count(t.total))}명 기준이에요.</p>
  </section>`;
}

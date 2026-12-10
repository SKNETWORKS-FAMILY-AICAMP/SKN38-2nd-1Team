// 학습 리듬, 직접 입력, 저녁 알림. 예측과 비교값은 Python에서 받아요.
const esc = value => String(value ?? "").replace(/[&<>"']/g, c =>
  ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const mascot = (src, cls = "") => `<img class="mascot ${cls}" src="${esc(src)}" alt="" draggable="false">`;
const action = (label, act, style = "primary", extra = "") =>
  `<button type="button" class="dg-btn wide ${style}" data-act="${act}" ${extra}>${label}</button>`;
const newId = () => Array.from(crypto.getRandomValues(new Uint32Array(4)), n => n.toString(16).padStart(8, "0")).join("");
const route = app => app.stack[app.stack.length - 1];
const TABS = [["home", "홈", "home"], ["learn", "학습", "book"], ["record", "기록", "chart"]];
const PRAISE = ["정답이에요!", "잘했어요!", "완벽해요!", "좋아요!", "훌륭해요!"];
const NUDGE = {
  light: {name: "보리", label: "가벼운 복습", tier: "가벼운 복습 추천", mood: "worried", headline: "아직 습관이 자리 잡는 중이에요"},
  coach: {name: "다온", label: "맞춤 코칭", tier: "맞춤 코칭 필요", mood: "worried", headline: "쌓아 온 흐름이 끊길 수 있어요"},
  prevent: {name: "하늘", label: "예방 알림", tier: "예방 알림 대상", mood: "sleepy", headline: "꾸준하던 리듬이 잠시 멈췄어요"},
  none: {name: "소라", label: "알림 쉼", tier: "안정적인 흐름", mood: "happy", headline: "지금 리듬 아주 좋아요!"},
};
const pct = (value, digits = 1) => (value * 100).toFixed(digits) + "%";
const inputBasis = trace => trace.basis === "record" ? "학습 기록" : "직접 입력";
const verdict = trace => trace.prob == null ? "입력 확인" : trace.prob >= trace.threshold ? "이탈 위험" : "유지 예상";
const COUNT_LABELS = ["최근 이틀", "그 전 이틀", "그보다 앞선 날"];
const BRAND_MARK = `<span class="brand-mark">${APP_ICON}<span>킵고</span></span>`;
const CLOCK = new Intl.DateTimeFormat("ko-KR", {hour: "2-digit", minute: "2-digit", hourCycle: "h23"});

function tabBar(active) {
  return `<nav class="tabbar" aria-label="킵고 메뉴">${TABS.map(([key, label, icon]) => {
    const on = key === active;
    return `<button type="button" data-act="tab" data-tab="${key}" ${on ? 'aria-current="page"' : ""}>${ic(on && key === "record" ? "bars" : icon, on)}<span>${label}</span></button>`;
  }).join("")}</nav>`;
}

function lessonCta(d, app) {
  const run = app.lesson;
  if (run && !run.finished) return `이어 하기 · ${run.done}/${run.total}`;
  return app.completions.length ? "다시 연습하기" : `레슨 시작 +${d.initial.lesson_xp} XP`;
}

function weekRow(d, app, pop = false) {
  const last = d.week.length - 1;
  return `<ol class="week">${d.week.map((day, i) => {
    const today = i === last, on = day.on || (today && app.practiced);
    return `<li data-week="${i}" class="${on ? "on" : ""}${today ? " today" : ""}"><span>${today ? "오늘" : esc(day.day)}</span>
      <i class="${pop && today ? "dg-pop" : ""}" role="img" aria-label="${today ? "오늘" : esc(day.day) + "요일"} ${on ? "연습함" : "연습 없음"}">${ic("check")}</i></li>`;
  }).join("")}</ol>`;
}

function profileSwitch(d) {
  if (d.profiles.length < 2) return "";
  return `<button type="button" class="profile-switch" data-act="profiles" aria-haspopup="dialog">
    ${mascot(d.mascots.basic, "avatar")}<b data-text="profile"></b>${ic("next")}</button>`;
}

function modeSwitch(d, editing = false) {
  if (d.profiles.length < 2) return editing ? "" : action("내 기록으로 해 보기", "check");
  return `<div class="mode-switch" role="group" aria-label="예측 기준">
    <button type="button" data-act="sample">샘플 보기</button>
    <button type="button" data-act="check" aria-label="내 기록으로 해 보기">내 기록 입력</button></div>`;
}

function profileBar(d) {
  if (d.profiles.length < 2) return "";
  return `<div class="persona-bar" role="group" aria-label="샘플 학습자">${d.profiles.map(p => {
    const tone = NUDGE[p.level];
    return `<button type="button" class="profile-chip" data-act="profile" data-user="${esc(p.user)}" data-level="${p.level}"
      aria-label="${tone.name}, ${esc(p.label)} 샘플">${mascot(d.mascots[tone.mood], "avatar")}
      <b>${tone.name}</b><small>${esc(p.label)}</small></button>`;
  }).join("")}</div>`;
}

function riskCard(d, compact = false) {
  return `<section class="risk-card${compact ? " compact" : ""}" tabindex="-1" aria-label="이탈 예측">
    <div class="risk-main"><div><p class="risk-kicker">다음 ${d.horizon_days}일 이탈 위험 <span data-text="basis"></span></p>
      <div class="score-line"><p class="risk-score"><strong data-text="score"></strong><small>%</small></p>
      <span class="verdict-pill" data-text="verdict"></span></div>
      <p class="tier-name" data-text="tier"></p></div>
      <img class="mascot risk-mascot" alt="" draggable="false"></div>
    <div class="risk-scale" aria-hidden="true"><i class="risk-fill"></i><i class="threshold-mark"></i></div>
    <p class="threshold-label" data-text="threshold"></p>${compact ? "" : '<p class="risk-headline" data-text="headline"></p>'}
    <span class="busy-label" aria-hidden="true">계산 중…</span>
    <div class="empty-recovery" hidden><strong>최근 나흘 기록이 필요해요</strong>
      <span>달력에서 연습한 날을 골라 주세요.</span><button type="button" data-act="reset">샘플 값 불러오기</button></div>
    <div class="result-retry" hidden>잠시 결과를 불러오지 못했어요. <button type="button" data-act="retry">다시 시도</button></div></section>`;
}

function reasonCard() {
  const rows = Array.from({length: 3}, (_, i) => `<li class="reason-row" hidden>
    <div class="reason-main"><b data-reason="label"></b>${i === 0 ? '<span class="reason-rank">영향 큼</span>' : ""}
      <span class="reason-value" data-reason="value"></span></div>
    <div class="reason-impact"><i class="reason-track" aria-hidden="true"><i></i></i>
      <span class="reason-direction"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path/></svg>
        <span data-reason="direction"></span></span></div></li>`).join("");
  return `<section class="reason-card" aria-label="모델이 이렇게 본 이유" hidden><h3>모델이 이렇게 본 이유</h3>
    <ol class="reason-list">${rows}</ol></section>`;
}

function updateReasons(card, reasons) {
  if (!card || card.shownReasons === reasons) return;
  card.shownReasons = reasons;
  card.hidden = !reasons?.length;
  const rows = card.querySelectorAll(".reason-row");
  rows.forEach((row, i) => {
    const item = reasons?.[i];
    row.hidden = !item;
    if (!item) return;
    const rising = item.direction === "이탈 쪽";
    row.dataset.direction = rising ? "risk" : "keep";
    for (const el of row.querySelectorAll("[data-reason]")) {
      const text = item[el.dataset.reason];
      if (el.textContent !== text) el.textContent = text;
    }
    row.querySelector(".reason-track i").style.transform = `scaleX(${item.strength})`;
    row.querySelector("path").setAttribute("d", rising ? "M12 20V4m-6 6 6-6 6 6" : "M12 4v16m-6-6 6 6 6-6");
  });
}

function comparisonCard() {
  return `<section class="comparison"><h3 class="detail-title">한 번 더 하면?</h3>
    <p class="scenario-name" data-text="scenario"></p><strong class="scenario-change" data-text="delta"></strong>
    <p class="scenario-values"><span data-text="scenario-before"></span>
    <svg class="ic" viewBox="0 0 24 24" aria-label="에서" role="img"><path d="M3 12h17m-7-7 7 7-7 7"/></svg>
    <span data-text="scenario-after"></span></p><p class="scenario-basis" data-text="comparison"></p></section>`;
}

function reminderPreview(d) {
  return `<button type="button" class="reminder-row" data-act="evening">
      <span class="row-icon">${ic("bell")}</span><span class="grow"><b>${esc(d.push_time)} 저녁 알림</b>
      <span data-text="reminder"></span></span>${ic("next")}</button>`;
}

function home(d, app) {
  return `<header class="rh-head"><div class="rh-title">${BRAND_MARK}
    <h1 tabindex="-1">학습 리듬</h1></div><span class="rh-streak">${ic("flame", true)}<b data-text="streak"></b></span></header>
    ${modeSwitch(d)}${profileBar(d)}<div class="scroll rh-home">
    ${riskCard(d)}${reasonCard()}${comparisonCard()}
    <section class="rh-week"><h3>이번 주 연습 <small class="rh-date">${esc(d.date)} 기준</small></h3>${weekRow(d, app)}<p class="slot-note" data-text="slot-note" hidden></p></section>
    ${reminderPreview(d)}
  </div>`;
}

function hint(step) {
  return `<p class="field-hint" id="rh-hint-${step}" aria-live="polite" hidden></p>`;
}

function stepper(step, label, unit, dates = "") {
  const floor = step === 4 ? 1 : 0;
  return `<div class="count-row"><label for="rh-count-${step}">${label}${dates ? `<small>${dates}</small>` : ""}</label>
    <div class="stepper"><button type="button" data-act="adjust" data-step="${step}" data-by="-1" aria-label="${label} 줄이기">-</button>
      <input id="rh-count-${step}" name="rh-count-${step}" data-count="${step}" type="number" inputmode="numeric" autocomplete="off" step="1" min="${floor}" aria-label="${label} (${unit})" aria-describedby="rh-hint-${step}">
      <button type="button" data-act="adjust" data-step="${step}" data-by="1" aria-label="${label} 늘리기">+</button></div></div>${hint(step)}`;
}

function editor(d) {
  const days = d.periods.map((p, k) => `<button type="button" class="choice-day" data-act="day" data-slot="${k}"
    aria-label="${esc(p.day)} ${esc(p.week)} 연습" aria-describedby="rh-hint-0"><span>${esc(p.week)}</span><b>${esc(p.day)}</b></button>`).reverse().join("");
  const counts = COUNT_LABELS.map((label, i) => {
    const first = i === COUNT_LABELS.length - 1 ? d.periods.at(-1) : d.periods[i * 2 + 1];
    return stepper(i + 1, label, "회", `${esc(first.day)} ~ ${esc(d.periods[i * 2].day)}`);
  }).join("");
  const bands = d.bands.map((band, i) => `<button type="button" class="band" data-act="band" data-band="${i}" aria-describedby="rh-hint-5">${esc(band)}</button>`).join("");
  const languages = Array.from({length: d.language_max}, (_, i) => `<button type="button" class="band" data-act="language"
    data-language="${i + 1}" aria-describedby="rh-hint-4">${i + 1}개${i + 1 === d.language_max ? "+" : ""}</button>`).join("");
  return `<header class="editor-head"><button type="button" class="icon-btn" data-act="back" aria-label="이전 화면">${ic("back")}</button>
    <h2 tabindex="-1">내 기록으로 해 보기</h2>${profileSwitch(d)}</header>${modeSwitch(d, true)}${riskCard(d, true)}<div class="scroll edit-scroll">
    <section class="edit-group"><h3>지난 ${d.periods.length}일 중 연습한 날</h3><p class="meta">한 번이라도 연습한 날을 눌러 주세요.</p>
      <div class="day-strip" role="group" aria-label="연습한 날">${days}</div>${hint(0)}
      <p class="slot-note" data-text="slot-note" hidden></p></section>
    <section class="edit-group"><h3>기간별 연습 횟수</h3><p class="meta">하루에 여러 번 했다면 모두 더해 주세요.</p>${counts}</section>
    <section class="edit-group"><h3>연습한 언어 수</h3><p class="meta">등록만 한 언어는 빼고 세어 주세요.</p><div class="language-picks" role="group" aria-label="연습한 언어 수">${languages}</div>
      ${stepper(4, "언어 수 직접 입력", "개")}</section>
    <section class="edit-group"><h3>평균 정답률</h3><p class="meta">대략 맞히는 비율을 골라 주세요.</p><div class="band-options" role="group" aria-label="정답률">${bands}</div>${hint(5)}</section>
    <div class="editor-tail">${reasonCard()}${comparisonCard()}${reminderPreview(d)}</div><button type="button" class="reset-sample" data-act="reset">샘플 값으로 되돌리기</button></div>`;
}

function learn(d, app) {
  const unit = d.path[0];
  const units = d.path.map((node, i) => {
    const open = i === 0, done = app.doneNodes.includes(i);
    const sub = !open ? "잠김" : done ? "완료 · 다시 연습할 수 있어요" : `${node.items.length}문제 · +${d.initial.lesson_xp} XP`;
    return `<li class="unit${open ? " open" : " locked"}${done ? " done" : ""}"><span class="node">${ic(!open ? "lock" : done ? "check" : "book")}</span>
      <div><h3>${esc(node.title)}</h3><p>${sub}</p></div></li>`;
  }).join("");
  const words = unit.items.map(id => {
    const w = d.lessons[id], fill = w.kind === "fill";
    return `<li><span lang="en">${esc(fill ? w.prompt.replace("____", w.answer) : w.prompt)}</span><span>${esc(fill ? w.translation : w.answer)}</span></li>`;
  }).join("");
  return `<header class="large-title">${BRAND_MARK}<h1 tabindex="-1">학습</h1></header><div class="scroll">
    <p class="overline">${esc(d.course)}</p><ol class="units">${units}</ol>
    <section class="card"><h3>1단원 단어 ${unit.items.length}개</h3><ul class="words">${words}</ul></section>
    ${action(esc(lessonCta(d, app)), "open-lesson")}</div>`;
}

function record(d, app) {
  const goal = d.initial.daily_goal, done = Math.min(app.completions.length, goal);
  const right = app.completions.reduce((sum, c) => sum + c.correct, 0);
  const history = app.completions.length
    ? `<ul class="list">${app.completions.map(c => `<li><span class="badge">${ic("check")}</span><span class="grow"><b>${esc(d.path[0].title)}</b>
        <span>정답 ${c.correct}/${c.total} · ${esc(c.time)}</span></span><b class="plus">+${d.initial.lesson_xp} XP</b></li>`).reverse().join("")}</ul>`
    : `<div class="empty"><p>첫 레슨을 마치면 여기에 기록돼요.</p>${action("레슨 시작", "open-lesson", "secondary")}</div>`;
  return `<header class="large-title">${BRAND_MARK}<h1 tabindex="-1">기록</h1></header><div class="scroll">
    <ul class="stats"><li class="s-flame">${ic("flame", true)}<b data-text="record-streak"></b><span>연속 학습</span></li>
      <li class="s-xp">${ic("bolt", true)}<b>${app.xp}</b><span>총 XP</span></li>
      <li class="s-goal">${ic("target")}<b>${done}/${goal}</b><span>오늘 레슨</span></li>
      <li class="s-right">${ic("ok")}<b>${right}개</b><span>맞힌 문제</span></li></ul>
    <button type="button" class="row-card" data-act="check"><span class="row-icon">${ic("bars", true)}</span>
      <span class="grow"><b>내 기록으로 해 보기</b><span data-text="record-result"></span></span>${ic("next")}</button>
    <section class="card"><h3>최근 ${d.week.length}일</h3>${weekRow(d, app)}</section>
    <section><h3 class="section-title">최근 레슨</h3>${history}</section>
    <button type="button" class="row-card" data-act="reminder">${ic("bell")} 레슨 알림 · ${app.reminder ? "켜짐" : "꺼짐"}</button>
  </div>`;
}

function modalTop(act, label, value, max, barLabel, extra = "") {
  return `<header class="modal-top"><button type="button" class="icon-btn" data-act="${act}" aria-label="${label}">${ic("close")}</button>
    <span class="bar" role="progressbar" aria-label="${barLabel}" aria-valuemin="0" aria-valuemax="${max}" aria-valuenow="${value}"><i style="width:${value / max * 100}%"></i></span>${extra}</header>`;
}

function quiz(d, app) {
  const run = app.lesson, id = run.queue[0], item = d.lessons[id];
  const fill = item.kind === "fill", fb = run.feedback, right = fb === "correct", again = run.missed.includes(id);
  const over = again ? "다시 나온 단어" : run.combo >= 2 ? `${run.combo}연속 정답!` : fill ? "빈칸 채우기" : "새 단어";
  const options = item.choices.map((v, i) => {
    const answer = v === item.answer, picked = run.choice === i;
    const state = fb ? (answer ? "right" : picked ? "wrong" : "rest") : "";
    const mark = fb && answer ? ic("check") : fb && picked ? ic("close") : "";
    const note = fb && answer ? '<span class="sr">정답</span>' : fb && picked ? '<span class="sr">고른 답</span>' : "";
    return `<button type="button" class="option ${state}" data-act="answer" data-value="${i}" aria-pressed="${picked}" ${fb ? "disabled" : ""}>
      <span lang="${fill ? "en" : "ko"}">${esc(v)}</span>${note}${mark}</button>`;
  }).join("");
  const speak = fill ? "" : `<button type="button" class="speak" data-act="speak" aria-label="${esc(item.prompt)} 발음 듣기">${ic("speaker")}</button>`;
  const panel = fb
    ? `<section class="feedback ${fb}" aria-label="채점 결과"><div role="status"><p class="fb-head">${ic(right ? "ok" : "no")}<strong>${right ? PRAISE[run.done % PRAISE.length] : "아쉬워요"}</strong></p>
        ${right ? "" : `<p class="fb-answer">정답: <b lang="${fill ? "en" : "ko"}">${esc(item.answer)}</b></p>`}<p>${esc(item.explanation)}</p></div>
        ${action("계속", "continue", right ? "primary" : "danger")}</section>`
    : `<footer class="bottom">${action("확인", "submit", "primary", run.choice == null ? "disabled" : "")}</footer>`;
  return `<div class="modal lesson">${modalTop("ask", "레슨 나가기", run.done, run.total, "레슨 진도")}
    <div class="q-body"><p class="overline${again ? " again" : ""}">${over}</p><h2 tabindex="-1">${fill ? "빈칸에 알맞은 단어는?" : "이 단어의 뜻은?"}</h2>
    <div class="word-card"><p lang="en">${esc(item.prompt)}</p>${speak}${fill ? `<p class="translation">${esc(item.translation)}</p>` : ""}</div>
    <div class="options" role="group" aria-label="답 고르기">${options}</div></div>${panel}</div>`;
}

function complete(d, app) {
  const last = app.completions[app.completions.length - 1], xp = d.initial.lesson_xp;
  return `<div class="celebrate">${mascot(d.mascots.cheer, "cheer dg-pop")}<h2 tabindex="-1">레슨 완료!</h2>
    <p class="meta">${esc(d.path[0].title)} · ${last.total}문제</p>
    <ul class="tiles"><li class="t-xp"><span>얻은 XP</span><b>${ic("bolt", true)}+<i class="dg-count" style="--dg-n: ${xp}" aria-hidden="true"></i><span class="sr">${xp}</span></b></li>
      <li class="t-acc"><span>첫 시도 정답</span><b>${ic("target")}${last.correct}/${last.total}</b></li>
      <li class="t-time"><span>걸린 시간</span><b>${ic("clock")}${esc(last.time)}</b></li></ul></div>
    <footer class="bottom">${action("계속", "after-complete")}</footer>`;
}

function streakScreen(d, app) {
  return `<div class="celebrate streak"><span class="big-flame dg-flicker"><svg class="ic fill" viewBox="0 0 24 24" aria-hidden="true">${ICONS.flame}<path class="core" d="M12 12.2c.35 1.7 1.5 2.6 2.2 3.6.5.7.8 1.4.8 2.2 0 1.8-1.3 3.2-3 3.2s-3-1.4-3-3.2c0-1 .5-1.9 1.1-2.6.2.7.5 1.1 1 1.4-.2-1.6.2-3.2.9-4.6z"/></svg></span>
    <p class="streak-num" aria-hidden="true">${app.streak}</p><h2 tabindex="-1"><span class="sr">${app.streak}</span>일 연속 학습!</h2>
    <div class="card">${weekRow(d, app, true)}</div><p class="speech">내일이면 ${app.streak + 1}일째예요!</p></div>
    <footer class="bottom">${action("계속", "tab", "primary", 'data-tab="home"')}</footer>`;
}

function banner(message, tag = "div", attrs = "") {
  return `<${tag} class="banner" ${attrs}>${APP_ICON}<span class="banner-copy"><span class="banner-from"><b>킵고</b><span>지금</span></span>
    <span class="banner-body">${esc(message)}</span></span></${tag}>`;
}

function sheet(body, labelled = "sheet-title") {
  return `<div class="veil" data-act="sheet-close"></div><section class="sheet" role="dialog" aria-modal="true" aria-labelledby="${labelled}">
    <i class="handle" aria-hidden="true"></i>${body}</section>`;
}

const SHEETS = {
  profiles: d => sheet(`<h2 id="sheet-title" tabindex="-1">샘플 학습자를 골라요</h2>
    <div class="profile-list">${d.profiles.map(p => `<button type="button" class="profile-option" data-act="profile"
      data-user="${esc(p.user)}" aria-pressed="${p.user === d.user}">
      ${mascot(d.mascots[NUDGE[p.level].mood], "avatar")}<span class="grow"><b>${NUDGE[p.level].name}</b>
        <span>${esc(p.label)} · ${NUDGE[p.level].label}</span></span>${p.user === d.user ? ic("check") : ""}</button>`).join("")}</div>
    ${action("닫기", "sheet-close", "text")}`),
  reminder: (d, app) => sheet(`<h2 id="sheet-title" tabindex="-1">${app.reminder ? `매일 ${esc(d.push_time)}에 알려 드려요` : `매일 ${esc(d.push_time)}에 알려 드릴까요?`}</h2>
    <p class="meta">이렇게 알려 드려요</p>${banner("오늘의 영단어를 같이 연습해요.")}<p class="note">언제든 끌 수 있어요</p>
    ${app.reminder ? action("확인", "sheet-close") + action("알림 끄기", "reminder-off", "text danger") : action("알림 받기", "allow") + action("나중에", "sheet-close", "text")}`),
  permission: () => `<div class="veil"></div><section class="alert-box" role="alertdialog" aria-modal="true" aria-labelledby="alert-title" aria-describedby="alert-text">
    <h2 id="alert-title" tabindex="-1">'킵고'에서 알림을 보내려고 해요</h2><p id="alert-text">알림에는 문구, 소리, 배지가 들어갈 수 있어요. 설정에서 언제든 바꿀 수 있어요.</p>
    <div class="alert-actions"><button type="button" data-act="deny">허용 안 함</button><button type="button" data-act="grant">허용</button></div></section>`,
  leave: d => sheet(`${mascot(d.mascots.worried, "sheet-mascot")}<h2 id="sheet-title" tabindex="-1">잠깐만요, 가지 마세요!</h2>
    <p class="meta">지금 나가도 푼 문제는 저장돼요.</p>${action("계속 학습하기", "keep")}${action("나가기", "save-exit", "text danger")}`),
};

function lock(d) {
  return `<div class="lock"><div class="lock-art" aria-hidden="true"><i class="hill far"></i><i class="hill near"></i></div><div class="lock-top">${ic("lock")}<p class="lock-date">${esc(d.date)}</p><p class="lock-time">${esc(d.push_time)}</p></div>
    <div class="lock-stack">${mascot(d.mascots.basic, "lock-mascot")}
      ${banner("", "button", 'type="button" data-act="open-push"')}<p class="lock-quiet"></p></div>
    <div class="lock-bottom"><span aria-hidden="true">${ic("torch")}</span><button type="button" class="lock-open" data-act="unlock">눌러서 열기</button><span aria-hidden="true">${ic("camera")}</span></div></div>`;
}

const RAIL = `<p><b data-text="rail-prob"></b><span data-text="rail-threshold"></span><b data-text="rail-tier"></b></p>
  <p><span data-text="rail-basis"></span><button type="button" data-act="evening"></button></p>`;

function mountPhone(wrapper, data) {
  const root = wrapper.querySelector(".dg-home"), rail = wrapper.querySelector(".phone-rail");
  root.innerHTML = `<div class="app-router"><div class="app-page"></div>${tabBar("home")}</div>
    <div class="app-layer" hidden></div><div class="phone-toast" role="status" aria-live="polite" aria-atomic="true"></div>`;
  rail.innerHTML = RAIL;
  const router = root.firstElementChild, layer = root.querySelector(".app-layer"), page = router.firstElementChild;
  const nav = router.querySelector(".tabbar"), toast = root.querySelector(".phone-toast");
  const clock = wrapper.querySelector(".dg-phone-time");
  const learners = new Map();
  let d, app, draft, latestId, pending, selection, sentId, debounce, timeout, overlayOpener;
  let emit, ready = false, failed = false, customLanguage = false;
  let clockTimer, toastTimer, onArrival = "";

  function tickClock() {
    const now = new Date();
    clock.textContent = app?.lock ? "" : CLOCK.format(now);
    clearTimeout(clockTimer);
    clockTimer = setTimeout(tickClock, 60000 - now.getTime() % 60000);
  }
  function notify(message) {
    clearTimeout(toastTimer);
    toast.textContent = message;
    toast.dataset.open = "true";
    toastTimer = setTimeout(() => { toast.dataset.open = "false"; }, 2200);
  }

  function activate(next) {
    if (d?.user !== next.user) customLanguage = false;
    d = next;
    if (!learners.has(d.user)) {
      learners.set(d.user, {stack: ["home"], sheet: null, lock: false, lesson: null, completions: [], seed: d.answers,
        xp: d.initial.xp, doneNodes: [...d.initial.done_nodes], extended: false, reminder: false});
    }
    app = learners.get(d.user);
    const practicedHere = app.completions.length > 0;
    app.practiced = d.initial.today_practiced || practicedHere;
    app.streak = d.initial.streak + (practicedHere && !d.initial.today_practiced ? 1 : 0);
    draft = structuredClone(d.answers);
  }

  function controls() {
    for (const button of router.querySelectorAll("[data-slot]")) {
      button.setAttribute("aria-pressed", (draft.slots || []).includes(Number(button.dataset.slot)));
    }
    for (const button of router.querySelectorAll("[data-band]")) {
      button.setAttribute("aria-pressed", Number(button.dataset.band) === draft.accuracy_band);
    }
    for (const button of router.querySelectorAll("[data-language]")) {
      button.setAttribute("aria-pressed", Number(button.dataset.language) === Math.min(draft.n_languages, d.language_max));
    }
    for (const input of router.querySelectorAll("[data-count]")) {
      const step = Number(input.dataset.count);
      const value = step === 4 ? draft.n_languages : draft.counts[step - 1];
      const text = value == null ? "" : String(value);
      if (input.value !== text) input.value = text;
      input.previousElementSibling.setAttribute("aria-disabled", value == null || value <= Number(input.min));
      if (step === 4) input.closest(".count-row").hidden = !customLanguage && value < d.language_max;
    }
  }

  function patch() {
    const t = d.trace, valid = t.prob != null, level = d.push?.level;
    const profile = d.profiles.find(p => p.user === d.user);
    const tier = level ? NUDGE[level].label : "입력 확인";
    const threshold = "경고 기준 " + pct(t.threshold, 0);
    const sc = d.scenario, basis = inputBasis(t), state = verdict(t);
    let comparisonNote = "직접 입력 기준의 모델 예측 비교예요.";
    if (t.basis === "record") {
      comparisonNote = sc?.id === "accuracy_up"
        ? "같은 기록의 정답률을 한 구간 높여 다시 예측했어요."
        : "같은 기록에 오늘 연습을 더해 다시 예측했어요.";
    }
    const needsDays = !valid && d.prompts.some(p => p.step === 0);
    const values = {
      profile: profile ? NUDGE[profile.level].name : "", basis, score: valid ? (t.prob * 100).toFixed(1) : "보류",
      verdict: level === "prevent" ? "유지 예상 · 공백 주의" : state, tier: level ? NUDGE[level].tier : "아래 입력을 확인해 주세요.",
      headline: level ? NUDGE[level].headline : "",
      threshold, streak: `연속 ${app.streak}일`, scenario: sc?.label || "이 기록에서 비교할 추가 연습이 없어요.",
      delta: sc ? `${sc.delta > 0 ? "+" : ""}${(sc.delta * 100).toFixed(1)}%p` : "",
      "scenario-before": sc ? pct(sc.base_prob) : "", "scenario-after": sc ? pct(sc.prob) : "",
      comparison: sc ? comparisonNote : "",
      reminder: d.push?.message, "record-result": valid ? `${basis} · 이탈 확률 ${pct(t.prob)}` : state,
      "record-streak": `${app.streak}일`, "slot-note": d.slots_estimated ? "날짜는 학습 기록에 맞춘 예시예요." : "",
      "rail-prob": valid ? `이탈 확률 ${pct(t.prob, 2)}` : "예측 보류",
      "rail-threshold": `· 기준 ${pct(t.threshold, 0)} ·`, "rail-tier": valid ? `${t.prob >= t.threshold ? "위험" : "유지"} (${tier})` : tier,
      "rail-basis": [d.model_label, `${basis} 기준`].filter(Boolean).join(" · "),
    };
    for (const el of wrapper.querySelectorAll("[data-text]")) {
      const text = values[el.dataset.text] ?? "";
      if (el.textContent !== text) el.textContent = text;
      if (el.dataset.text === "slot-note") el.hidden = !text;
    }
    updateReasons(router.querySelector(".reason-card"), d.reasons);
    const card = router.querySelector(".risk-card");
    if (card) {
      const focused = root.getRootNode().activeElement;
      if ((!needsDays && focused?.closest(".empty-recovery")) || (!failed && focused?.closest(".result-retry"))) {
        card.focus({preventScroll: true});
      }
      card.dataset.level = level || "invalid";
      card.setAttribute("aria-busy", !!pending);
      card.dataset.empty = String(needsDays);
      card.querySelector(".empty-recovery").hidden = !needsDays;
      card.querySelector(".result-retry").hidden = !failed;
      card.querySelector(".risk-score small").hidden = !valid;
      card.querySelector(".risk-fill").style.transform = `scaleX(${valid ? t.prob : 0})`;
      card.querySelector(".threshold-mark").style.left = pct(t.threshold, 4);
      const img = card.querySelector(".risk-mascot");
      const src = d.mascots[level ? NUDGE[level].mood : "sleepy"];
      if (img.getAttribute("src") !== src) img.src = src;
    }
    const avatar = router.querySelector(".profile-switch .avatar");
    if (avatar && profile) {
      const src = d.mascots[NUDGE[profile.level].mood];
      if (avatar.getAttribute("src") !== src) avatar.src = src;
    }
    for (const chip of router.querySelectorAll(".profile-chip")) {
      chip.setAttribute("aria-pressed", chip.dataset.user === d.user);
    }
    const editing = route(app) === "check" || t.basis === "answers";
    for (const btn of router.querySelectorAll(".mode-switch button")) {
      btn.setAttribute("aria-pressed", (btn.dataset.act === "check") === editing);
    }
    for (const dot of router.querySelectorAll("[data-week]")) {
      const i = Number(dot.dataset.week), day = d.week[i], today = i === d.week.length - 1;
      const on = day.on || (today && app.practiced);
      dot.classList.toggle("on", on);
      dot.querySelector("svg").style.visibility = on ? "visible" : "hidden";
      dot.querySelector("i").setAttribute("aria-label", (today ? "오늘" : day.day + "요일") + (on ? " 연습함" : " 연습 없음"));
    }
    for (const field of router.querySelectorAll(".field-hint")) {
      const step = Number(field.id.split("-").at(-1));
      const text = d.prompts.filter(p => p.step === step).map(p => p.text).join(" ");
      if (field.textContent !== text) field.textContent = text;
      field.hidden = !text;
    }
    const comparison = router.querySelector(".comparison"), reminder = router.querySelector(".reminder-row");
    if (comparison) {
      comparison.hidden = !valid;
      comparison.querySelector(".scenario-values").hidden = !sc;
      const badge = comparison.querySelector(".scenario-change");
      badge.hidden = !sc;
      if (sc) badge.dataset.direction = sc.delta < 0 ? "down" : sc.delta > 0 ? "up" : "flat";
    }
    if (reminder) reminder.hidden = !d.push;
    const railTier = rail.querySelector('[data-text="rail-tier"]');
    railTier.className = valid ? (t.prob >= t.threshold ? "risk" : "keep") : "";
    const evening = rail.querySelector('[data-act="evening"]');
    const eveningLabel = app.lock ? "지금 화면으로" : d.push_time + " 알림 보기";
    if (evening.textContent !== eveningLabel) evening.textContent = eveningLabel;
    evening.setAttribute("aria-pressed", app.lock);
    evening.disabled = !valid && !app.lock;
    const notification = layer.querySelector(".lock .banner");
    if (notification) {
      const show = !!level && level !== "none";
      notification.hidden = !show;
      notification.dataset.level = level || "";
      notification.querySelector(".banner-body").textContent = d.push?.message || "";
      const quiet = layer.querySelector(".lock-quiet");
      quiet.hidden = show;
      quiet.textContent = level ? "오늘은 알림을 보내지 않아요" : "입력을 확인하면 알림을 볼 수 있어요.";
    }
    controls();
  }

  function overlay() {
    root.dataset.route = app.lock ? "lock" : route(app);
    root.dataset.sheet = app.sheet || "";
    router.inert = app.lock || !!app.sheet;
    router.hidden = app.lock;
    layer.hidden = !app.lock && !app.sheet;
    layer.innerHTML = app.lock ? lock(d) : app.sheet ? SHEETS[app.sheet](d, app) : "";
    wrapper.querySelector(".dg-phone").classList.toggle("locked", app.lock);
    tickClock();
    if (app.sheet) phoneMove(layer.querySelector(".sheet, .alert-box"), "up");
    if (app.lock) phoneMove(layer.querySelector(".lock-stack"), "up");
  }

  function paint(motion = "", focus = "") {
    const screen = route(app);
    root.dataset.flow = screen === "lesson" ? app.lesson.feedback || "question" : screen;
    if (screen === "lesson") root.dataset.question = String(app.lesson.done + 1);
    else delete root.dataset.question;
    page.innerHTML = VIEWS[screen](d, app);
    nav.hidden = !TABS.some(([key]) => key === screen);
    for (const btn of nav.querySelectorAll("button")) {
      const active = btn.dataset.tab === screen;
      if (active) btn.setAttribute("aria-current", "page");
      else btn.removeAttribute("aria-current");
      btn.querySelector(".ic").classList.toggle("fill", active);
    }
    overlay();
    patch();
    if (motion) phoneMove(page, motion);
    if (focus) router.querySelector(focus)?.focus({preventScroll: true});
  }

  function open(screen) {
    app.sheet = null;
    app.stack = [app.stack[0], screen];
    paint(screen === "lesson" ? "up" : "push", "h2");
  }
  function goTab(key, focus = "h1, [aria-current]") {
    const previous = TABS.findIndex(([tab]) => tab === route(app));
    const next = TABS.findIndex(([tab]) => tab === key);
    app.stack = [key];
    app.sheet = null;
    paint(next === previous ? "" : previous < 0 || next < previous ? "back" : "push", focus);
  }
  function close() {
    goTab(app.stack[0], route(app) === "check" ? '[data-act="check"]' : ".tabbar [aria-current]");
  }
  function openSheet(name, opener) {
    overlayOpener = opener;
    app.sheet = name;
    overlay();
    layer.querySelector("h2")?.focus({preventScroll: true});
  }
  function dismiss() {
    app.sheet = null;
    app.lock = false;
    overlay();
    patch();
    overlayOpener?.focus({preventScroll: true});
  }

  function send() {
    const event = selection || (ready ? pending : null);
    if (!event || sentId === event.id) return;
    sentId = event.id;
    if (failed) { failed = false; patch(); }
    clearTimeout(timeout);
    timeout = setTimeout(() => { sentId = null; failed = true; patch(); }, 4000);
    emit("diagnosis", event);
  }
  function request(user, answers, delay = 0, confirmation = "") {
    clearTimeout(debounce);
    latestId = newId();
    onArrival = confirmation;
    pending = {id: latestId, user};
    if (answers) Object.assign(pending, {step: 6, answers: structuredClone(answers)});
    else selection = pending;
    ready = !delay;
    failed = false;
    patch();
    if (delay) debounce = setTimeout(() => { ready = true; send(); }, delay);
    send();
  }
  function edit() {
    request(d.user, draft, 150);
  }
  function selectProfile(user) {
    const profile = d.profiles.find(p => p.user === user);
    if (!profile?.record) return;
    const fromEditor = route(app) === "check";
    app.sheet = null;
    activate({...d, ...profile.record, user});
    app.stack = ["home"];
    app.sheet = null;
    if (fromEditor) paint("back");
    else overlay();
    request(user);
    router.querySelector('.profile-chip[aria-pressed="true"]')?.focus({preventScroll: true});
  }
  function evening(opener) {
    if (app.lock) return dismiss();
    overlayOpener = opener;
    app.lock = true;
    app.sheet = null;
    overlay();
    patch();
    layer.querySelector(".lock-open").focus({preventScroll: true});
  }
  function startLesson() {
    app.lock = false;
    if (!app.lesson || app.lesson.finished) {
      const ids = d.path[0].items;
      app.lesson = {id: newId(), queue: [...ids], total: ids.length, done: 0, missed: [], combo: 0, answers: {},
                    choice: null, feedback: null, finished: false, started: Date.now()};
    }
    open("lesson");
  }
  function nextItem() {
    const run = app.lesson;
    if (!run.feedback) return;
    const id = run.queue.shift();
    if (run.feedback === "correct") run.done++;
    else run.queue.push(id);  // 틀린 단어는 레슨 끝에 "다시 나온 단어"로 한 번 더 나와요
    run.choice = run.feedback = null;
    if (run.queue.length) return paint("push", "h2");
    run.finished = true;
    const secs = Math.max(1, Math.round((Date.now() - run.started) / 1000));
    app.completions.push({id: run.id, answers: d.path[0].items.map(k => run.answers[k]), correct: run.total - run.missed.length,
                          total: run.total, time: `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, "0")}`});
    app.xp += d.initial.lesson_xp;
    app.extended = !app.practiced;
    if (!app.practiced) { app.practiced = true; app.streak++; }
    if (!app.doneNodes.includes(0)) app.doneNodes.push(0);
    app.stack[app.stack.length - 1] = "complete";
    paint("push", "h2");
  }
  function click(event) {
    const b = event.target.closest("[data-act]");
    if (!b || b.disabled || b.getAttribute("aria-disabled") === "true") return;
    const run = app.lesson;
    switch (b.dataset.act) {
      case "tab": return goTab(b.dataset.tab);
      case "open-lesson": return startLesson();
      case "sample": return selectProfile(d.user);
      case "check": {
        if (route(app) === "check") return;
        const fromRecord = d.trace.basis === "record";
        if (fromRecord) {
          const preview = d.profiles.find(p => p.user === d.user)?.direct;
          if (preview) activate({...d, ...preview});
        }
        open("check");
        if (fromRecord) request(d.user, draft);
        return;
      }
      case "profiles": return openSheet("profiles", b);
      case "profile": return selectProfile(b.dataset.user);
      case "back": return close();
      case "day": {
        const slot = Number(b.dataset.slot), slots = new Set(draft.slots);
        if (slots.has(slot)) slots.delete(slot);
        else slots.add(slot);
        draft.slots = [...slots].sort((a, b) => a - b);
        return edit();
      }
      case "adjust": {
        const step = Number(b.dataset.step);
        const input = router.querySelector(`[data-count="${step}"]`);
        const value = Math.max(Number(input.min), Number(input.value) + Number(b.dataset.by));
        if (step === 4) draft.n_languages = value;
        else draft.counts[step - 1] = value;
        return edit();
      }
      case "language":
        draft.n_languages = Number(b.dataset.language);
        customLanguage = draft.n_languages === d.language_max;
        return edit();
      case "band": draft.accuracy_band = Number(b.dataset.band); return edit();
      case "reset": {
        const sample = d.profiles.find(p => p.user === d.user);
        customLanguage = false;
        draft = structuredClone(sample?.record?.answers || app.seed);
        return request(d.user, draft, 0, "샘플 값으로 되돌렸어요.");
      }
      case "retry": return send();
      case "reminder": return openSheet("reminder", b);
      case "allow": return openSheet("permission", overlayOpener);
      case "grant":
      case "reminder-off":
        app.reminder = b.dataset.act === "grant";
        app.sheet = null;
        paint("", '[data-act="reminder"]');
        return notify(app.reminder ? "레슨 알림을 켰어요." : "레슨 알림을 껐어요.");
      case "deny":
      case "keep":
      case "sheet-close": return dismiss();
      case "ask": return openSheet("leave", b);
      case "save-exit": return close();
      case "evening": return evening(b);
      case "unlock": return dismiss();
      case "open-push": return startLesson();
      case "speak": {
        const word = d.lessons[run.queue[0]].prompt;
        if ("speechSynthesis" in window) {
          speechSynthesis.cancel();
          const say = new SpeechSynthesisUtterance(word);
          say.lang = "en-US";
          say.rate = .9;
          speechSynthesis.speak(say);
        }
        return;
      }
      case "answer":
        if (!run.feedback) { run.choice = Number(b.dataset.value); paint("", `[data-value="${run.choice}"]`); }
        return;
      case "submit": {
        if (run.choice == null || run.feedback) return;
        const id = run.queue[0], item = d.lessons[id], right = item.choices[run.choice] === item.answer;
        run.feedback = right ? "correct" : "wrong";
        if (right) { run.combo++; run.answers[id] = item.answer; }
        else { run.combo = 0; if (!run.missed.includes(id)) run.missed.push(id); }
        paint("", ".feedback button");
        phoneMove(router.querySelector(".feedback"), "up");
        return;
      }
      case "continue": return nextItem();
      case "after-complete":
        if (!app.extended) return goTab("home");
        app.extended = false;
        app.stack[app.stack.length - 1] = "streak";
        return paint("push", "h2");
    }
  }
  wrapper.onclick = click;
  wrapper.oninput = event => {
    const input = event.target.closest("[data-count]");
    if (!input) return;
    const step = Number(input.dataset.count);
    const value = input.value === "" ? null : input.valueAsNumber;
    if (!input.validity.valid || (value !== null && !Number.isSafeInteger(value))) {
      input.reportValidity();
      controls();
      return;
    }
    if (step === 4) draft.n_languages = value;
    else draft.counts[step - 1] = value;
    edit();
  };
  wrapper.onkeydown = event => {
    if (event.key === "Escape" && !event.repeat) {
      if (app.sheet || app.lock) { event.preventDefault(); dismiss(); }
      else if (route(app) === "check") { event.preventDefault(); close(); }
    }
    if (event.key !== "Tab" || !app.sheet) return;
    const buttons = layer.querySelectorAll("button:not(:disabled)");
    const first = buttons[0], last = buttons[buttons.length - 1];
    if (event.shiftKey && (event.target === first || event.target.matches("h2"))) {
      event.preventDefault(); last.focus();
    } else if (!event.shiftKey && event.target === last) {
      event.preventDefault(); first.focus();
    }
  };

  document.addEventListener("visibilitychange", tickClock);
  activate(data);
  paint();
  return {
    receive(next, trigger) {
      emit = trigger;
      if (selection?.id === next.event_id) {
        selection = null;
        clearTimeout(timeout);
        if (pending?.id !== next.event_id) { send(); return; }
      }
      // 빠르게 다시 고친 값에는 마지막 요청의 응답만 반영해요.
      if (latestId && next.event_id !== latestId) return;
      clearTimeout(timeout);
      pending = null;
      failed = false;
      activate(next);
      patch();
      if (onArrival) { notify(onArrival); onArrival = ""; }
    },
    destroy() {
      clearTimeout(debounce);
      clearTimeout(timeout);
      clearTimeout(clockTimer);
      clearTimeout(toastTimer);
      document.removeEventListener("visibilitychange", tickClock);
      page.phoneSlide?.cancel();
      wrapper.onclick = wrapper.oninput = wrapper.onkeydown = null;
      if ("speechSynthesis" in window) speechSynthesis.cancel();
    }
  };
}

export default function ({parentElement, data, setTriggerValue}) {
  const wrapper = parentElement.querySelector(".dg-home-device");
  if (!wrapper.phoneApp) wrapper.phoneApp = mountPhone(wrapper, data);
  wrapper.phoneApp.receive(data, setTriggerValue);
  return () => {
    wrapper.phoneApp?.destroy();
    delete wrapper.phoneApp;
  };
}

const VIEWS = {home, learn, record, check: editor, lesson: quiz, complete, streak: streakScreen};

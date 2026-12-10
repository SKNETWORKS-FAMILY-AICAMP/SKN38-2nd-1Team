// 킵고 학습자 앱 (한 장 페이지 오른쪽 휴대폰).
// 탭 3개(홈 · 학습 · 기록), 모달(레슨 · 리듬 점검 · 완료 · 연속 학습), 시트(알림 · 권한 · 나가기), 잠금 화면, 휴대폰 아래 모델 한 줄.
// 확률과 알림 문구는 모두 Python(core, components/reminder.py)이 payload 로 줘요. 이 파일은 그리기와 화면 이동만 해요.
const esc = value => String(value ?? "").replace(/[&<>"']/g, c =>
  ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const mascot = (src, cls = "") => `<img class="mascot ${cls}" src="${esc(src)}" alt="" draggable="false">`;
const action = (label, act, style = "primary", extra = "") =>
  `<button type="button" class="dg-btn wide ${style}" data-act="${act}" ${extra}>${label}</button>`;
const newId = () => Array.from(crypto.getRandomValues(new Uint32Array(4)), n => n.toString(16).padStart(8, "0")).join("");
const route = app => app.stack[app.stack.length - 1];
const blankCheck = () => ({step: 0, answers: {slots: null, counts: [null, null, null], n_languages: null, accuracy_band: null}});
const TABS = [["home", "홈", "home"], ["learn", "학습", "book"], ["record", "기록", "chart"]];
const PRAISE = ["정답이에요!", "잘했어요!", "완벽해요!", "좋아요!", "훌륭해요!"];
const RETRY_MS = 4000;  // 결과가 이 시간 안에 안 오면 "다시 시도"를 보여 줘요

function appState(d) {
  if (!window.__kgPhone || window.__kgPhone.user !== d.user) {
    window.__kgPhone = {
      user: d.user, stack: ["home"], sheet: null, lock: false, lesson: null, completions: [], extended: false,
      xp: d.initial.xp, streak: d.initial.streak, practiced: d.initial.today_practiced, doneNodes: [...d.initial.done_nodes],
      reminder: false, check: {progress: blankCheck(), pending: null, failed: false, result: null}
    };
  }
  return window.__kgPhone;
}

function tabBar(active) {
  return `<nav class="tabbar" aria-label="킵고 메뉴">${TABS.map(([key, label, icon]) => {
    const on = key === active;
    return `<button type="button" data-act="tab" data-tab="${key}" ${on ? 'aria-current="page"' : ""}>${ic(on && key === "record" ? "bars" : icon, on)}<span>${label}</span></button>`;
  }).join("")}</nav>`;
}

function chips(d, app) {
  const on = app.reminder;
  return `<header class="chips">
    <span class="chip streak${app.practiced ? " lit" : ""}" role="img" aria-label="연속 학습 ${app.streak}일">${ic("flame", true)}<b>${app.streak}</b></span>
    <span class="chip xp" role="img" aria-label="경험치 ${app.xp} XP">${ic("bolt", true)}<b>${app.xp}</b></span>
    <button type="button" class="chip bell${on ? " on" : ""}" data-act="reminder" aria-label="연습 알림 ${esc(d.push_time)}, ${on ? "켜짐" : "꺼짐"}">${ic("bell", on)}<b>${esc(d.push_time)}</b></button>
  </header>`;
}

function lessonCta(d, app) {
  const run = app.lesson;
  if (run && !run.finished) return `이어 하기 · ${run.done}/${run.total}`;
  return app.completions.length ? "다시 연습하기" : `레슨 시작 +${d.initial.lesson_xp} XP`;
}

function weekRow(d, app, pop = false) {
  const last = d.week.length - 1;
  return `<ol class="week">${d.week.map((day, i) => {
    const today = i === last, on = day.on || (today && app.practiced), name = today ? "오늘" : esc(day.day);
    return `<li class="${on ? "on" : ""}${today ? " today" : ""}"><span>${name}</span>
      <i class="${pop && today ? "dg-pop" : ""}" role="img" aria-label="${today ? "오늘" : name + "요일"} ${on ? "연습함" : "연습 없음"}">${on ? ic("check") : ""}</i></li>`;
  }).join("")}</ol>`;
}

function home(d, app) {
  const unit = d.path[0], goal = d.initial.daily_goal, done = Math.min(app.completions.length, goal);
  return `${chips(d, app)}<div class="scroll">
    <section class="hero" aria-labelledby="hero-title"><div class="hero-art" aria-hidden="true"><i class="sun"></i><i class="hill far"></i><i class="hill near"></i>${mascot(d.mascots.basic, "hero-mascot")}</div>
      <div class="hero-copy"><p class="overline">${esc(d.course)} · 1단원</p><h2 id="hero-title">${esc(unit.title)}</h2>
      <p class="meta">${unit.items.length}문제 · 약 1분</p>${action(esc(lessonCta(d, app)), "open-lesson")}</div></section>
    <section class="card goal"><div class="row"><h3>오늘 목표</h3><span class="meta">${done >= goal ? "완료!" : `레슨 ${goal}개`}</span></div>
      <div class="meter" role="progressbar" aria-label="오늘 목표" aria-valuemin="0" aria-valuemax="${goal}" aria-valuenow="${done}"><i style="width:${done / goal * 100}%"></i><span>${done} / ${goal}</span></div></section>
    <section class="card"><h3>이번 주</h3>${weekRow(d, app)}</section>
  </div>${tabBar("home")}`;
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
  return `<header class="large-title"><h1>학습</h1></header><div class="scroll">
    <p class="overline">${esc(d.course)}</p><ol class="units">${units}</ol>
    <section class="card"><h3>1단원 단어 ${unit.items.length}개</h3><ul class="words">${words}</ul></section>
    ${action(esc(lessonCta(d, app)), "open-lesson")}</div>${tabBar("learn")}`;
}

function record(d, app) {
  const r = app.check.result, goal = d.initial.daily_goal, done = Math.min(app.completions.length, goal);
  const right = app.completions.reduce((sum, c) => sum + c.correct, 0);
  const last = r?.prob == null ? "답 6개로 이번 주 흐름을 살펴봐요" : r.prob >= r.threshold ? "지난 결과 · 리듬이 끊길 수 있어요" : "지난 결과 · 계속 이어 갈 흐름이에요";
  const history = app.completions.length
    ? `<ul class="list">${app.completions.map(c => `<li><span class="badge">${ic("check")}</span><span class="grow"><b>${esc(d.path[0].title)}</b>
        <span>정답 ${c.correct}/${c.total} · ${esc(c.time)}</span></span><b class="plus">+${d.initial.lesson_xp} XP</b></li>`).reverse().join("")}</ul>`
    : `<div class="empty"><p>첫 레슨을 마치면 여기에 기록돼요.</p>${action("레슨 시작", "open-lesson", "secondary")}</div>`;
  return `<header class="large-title"><h1>기록</h1></header><div class="scroll">
    <ul class="stats"><li class="s-flame">${ic("flame", true)}<b>${app.streak}일</b><span>연속 학습</span></li>
      <li class="s-xp">${ic("bolt", true)}<b>${app.xp}</b><span>총 XP</span></li>
      <li class="s-goal">${ic("target")}<b>${done}/${goal}</b><span>오늘 레슨</span></li>
      <li class="s-right">${ic("ok")}<b>${right}개</b><span>맞힌 문제</span></li></ul>
    <button type="button" class="row-card" data-act="check"><span class="row-icon">${ic("bars", true)}</span>
      <span class="grow"><b>이번 주 리듬 점검 · 1분</b><span>${last}</span></span>${ic("next")}</button>
    <section class="card"><h3>최근 7일</h3>${weekRow(d, app)}</section>
    <section><h3 class="section-title">최근 레슨</h3>${history}</section>
  </div>${tabBar("record")}`;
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
  reminder: (d, app) => sheet(`<h2 id="sheet-title" tabindex="-1">${app.reminder ? `매일 ${esc(d.push_time)}에 알려 드려요` : `매일 ${esc(d.push_time)}에 알려 드릴까요?`}</h2>
    <p class="meta">이렇게 알려 드려요</p>${banner("오늘의 영단어 한 문제, 1분이면 끝나요.")}<p class="note">언제든 끌 수 있어요</p>
    ${app.reminder ? action("확인", "sheet-close") + action("알림 끄기", "reminder-off", "text danger") : action("알림 받기", "allow") + action("나중에", "sheet-close", "text")}`),
  permission: () => `<div class="veil"></div><section class="alert-box" role="alertdialog" aria-modal="true" aria-labelledby="alert-title" aria-describedby="alert-text">
    <h2 id="alert-title" tabindex="-1">'킵고'에서 알림을 보내려고 해요</h2><p id="alert-text">알림에는 문구, 소리, 배지가 들어갈 수 있어요. 설정에서 언제든 바꿀 수 있어요.</p>
    <div class="alert-actions"><button type="button" data-act="deny">허용 안 함</button><button type="button" data-act="grant">허용</button></div></section>`,
  leave: d => sheet(`${mascot(d.mascots.worried, "sheet-mascot")}<h2 id="sheet-title" tabindex="-1">잠깐만요, 가지 마세요!</h2>
    <p class="meta">지금 나가도 푼 문제는 저장돼요.</p>${action("계속 학습하기", "keep")}${action("나가기", "save-exit", "text danger")}`),
};

function lock(d) {
  const push = d.push, has = push.level !== "none";
  return `<div class="lock"><div class="lock-art" aria-hidden="true"><i class="hill far"></i><i class="hill near"></i></div><div class="lock-top">${ic("lock")}<p class="lock-date">${esc(d.date)}</p><p class="lock-time">${esc(d.push_time)}</p></div>
    <div class="lock-stack">${mascot(d.mascots.basic, "lock-mascot")}${has ? banner(push.message, "button", `type="button" data-act="open-push" data-level="${esc(push.level)}" aria-label="킵고 알림, ${esc(push.message)}"`)
      : '<p class="lock-quiet">새 알림이 없어요</p>'}</div>
    <div class="lock-bottom"><span aria-hidden="true">${ic("torch")}</span><button type="button" class="lock-open" data-act="unlock">눌러서 열기</button><span aria-hidden="true">${ic("camera")}</span></div></div>`;
}

function rail(d, app) {
  const t = d.trace, risk = t.prob >= t.threshold;
  return `<p><b>이탈 확률 ${(t.prob * 100).toFixed(2)}%</b><span> · 기준 ${+(t.threshold * 100).toFixed(2)}% · </span><b class="${risk ? "risk" : "keep"}">${risk ? "이탈 위험" : "유지 예상"}</b></p>
    <p><span>모델 예측 · ${t.basis === "answers" ? "점검 답 기준" : "기록 기준"}</span><button type="button" data-act="evening" aria-pressed="${app.lock}">${app.lock ? "지금 화면으로" : "8시 알림 보기"}</button></p>`;
}

export default function ({parentElement, data, setTriggerValue}) {
  const wrapper = parentElement.querySelector(".dg-home-device");
  const root = wrapper.querySelector(".dg-home"), railBox = wrapper.querySelector(".phone-rail");
  let mount = root.phoneApp;
  if (!mount) {
    root.innerHTML = '<div class="app-router"></div><div class="app-layer" hidden></div>';
    mount = root.phoneApp = {app: null, router: root.firstElementChild, layer: root.lastElementChild};
  }
  const d = data, app = appState(d), attached = mount.app !== app;
  const {router, layer} = mount;
  const check = app.check;
  const arrived = check.pending != null && check.pending === d.diagnosis.id;
  if (arrived) {
    check.result = d.diagnosis.outcome;
    check.pending = null;
    check.failed = false;
    clearTimeout(check.timer);
  }
  const pushChanged = mount.push !== JSON.stringify(d.push);
  mount.push = JSON.stringify(d.push);
  mount.app = app;
  mount.emit = setTriggerValue;

  function paint(motion = "", focus = "") {
    const screen = route(app);
    root.dataset.route = app.lock ? "lock" : screen;
    root.dataset.flow = screen === "lesson" ? (app.sheet === "leave" ? "prompt" : app.lesson.feedback || "question") : screen;
    if (screen === "lesson") root.dataset.question = String(app.lesson.done + 1);
    else delete root.dataset.question;
    root.dataset.sheet = app.sheet || "";
    wrapper.querySelector(".dg-phone").classList.toggle("locked", app.lock);
    wrapper.querySelector(".dg-phone-time").textContent = app.lock ? "" : d.time;
    router.hidden = app.lock;
    router.inert = app.lock || !!app.sheet;
    if (!app.lock) {
      if (screen === "check") paintCheck();
      else router.innerHTML = VIEWS[screen](d, app);
    }
    layer.hidden = !app.lock && !app.sheet;
    layer.innerHTML = app.lock ? lock(d) : app.sheet ? SHEETS[app.sheet](d, app) : "";
    if (motion === "sheet") phoneMove(layer.querySelector(".sheet, .alert-box"), "up");
    else if (motion) phoneMove(router.firstElementChild, motion);
    const scope = app.lock || app.sheet ? layer : router;
    if (focus) scope.querySelector(focus)?.focus({preventScroll: true});
    paintRail();
  }
  function paintRail() {
    const html = rail(d, app);
    if (railBox.dataset.html !== html) {
      railBox.dataset.html = html;
      railBox.innerHTML = html;
    }
  }
  function paintCheck() {
    if (!router.querySelector(":scope > .dg-lesson")) router.innerHTML = '<section class="dg-lesson modal" aria-label="이번 주 리듬 점검"></section>';
    const busy = check.pending ? (check.failed ? "failed" : "busy") : "";
    const progress = check.pending ? {step: 5, answers: check.progress.answers} : check.progress;
    const outcome = check.result || {...d.diagnosis.outcome, prob: null, prompts: [], scenarios: []};
    KGDiag.renderDiagnosis(router.firstElementChild, {...d.diagnosis, hosted: true, busy, push: d.push, progress, outcome},
      {progress: updateCheck, action: checkAction});
  }
  mount.paint = paint;

  function open(screen) {
    app.sheet = null;
    app.stack = [app.stack[0], screen];
    paint("up", "h2");
  }
  function close() {
    app.sheet = null;
    app.stack = [app.stack[0]];
    paint("", ".tabbar [aria-current]");
  }
  function goTab(key) {
    app.stack = [key];
    app.sheet = null;
    paint("", "h1, .chips button");
  }
  function openSheet(name) {
    app.sheet = name;
    paint("sheet", "h2");
  }
  function submitCheck() {
    const id = check.pending = newId();
    check.failed = false;
    check.result = null;
    clearTimeout(check.timer);
    check.timer = setTimeout(() => {
      if (check.pending !== id) return;
      check.failed = true;
      if (route(app) === "check" && !app.lock) mount.paint();
    }, RETRY_MS);
    mount.emit("diagnosis", {id, step: 6, answers: structuredClone(check.progress.answers)});
    paint();
  }
  function updateCheck(value) {
    if (check.pending) return;
    check.progress = value;
    if (value.step === 6) return submitCheck();
    paint();
  }
  function checkAction({name, step}) {
    if (name === "back") return close();
    if (name === "coach") return goTab("home");
    if (name === "lesson") return startLesson();
    if (name === "retry") return submitCheck();
    if (name === "example") {
      check.progress = {step: 6, answers: structuredClone(d.diagnosis.example_answers)};
      return submitCheck();
    }
    if (name === "restart") check.progress = blankCheck();
    if (name === "edit") check.progress = {...check.progress, step};
    check.result = null;
    paint();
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
    if (!b || b.disabled) return;
    const run = app.lesson;
    switch (b.dataset.act) {
      case "tab": return goTab(b.dataset.tab);
      case "open-lesson": return startLesson();
      case "check": return open("check");
      case "reminder": return openSheet("reminder");
      case "allow": app.sheet = "permission"; return paint("sheet", "h2");
      case "grant": app.reminder = true; app.sheet = null; return paint("", ".chips .bell");
      case "deny": app.sheet = null; return paint("", ".chips .bell");
      case "reminder-off": app.reminder = false; app.sheet = null; return paint("", ".chips .bell");
      case "sheet-close": {
        const wasLeave = app.sheet === "leave";
        app.sheet = null;
        return paint("", wasLeave ? ".modal-top button" : ".chips .bell");
      }
      case "ask": return openSheet("leave");
      case "keep": app.sheet = null; return paint("", ".modal-top button");
      case "save-exit": return close();
      case "evening":
        app.lock = !app.lock;
        app.sheet = null;
        return paint(app.lock ? "" : "up");
      case "unlock": app.lock = false; return paint("up");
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
  wrapper.onkeydown = event => {
    if (event.key !== "Escape" || event.repeat) return;
    if (app.sheet && app.sheet !== "permission") { event.preventDefault(); click({target: layer.querySelector('[data-act="sheet-close"]')}); }
  };

  if (!window.__kgLaunched) {  // 처음 열 때 한 번만, 글자 없는 실행 화면(앱 아이콘)
    window.__kgLaunched = true;
    const splash = document.createElement("div");
    splash.className = "launch";
    splash.setAttribute("aria-hidden", "true");
    splash.innerHTML = APP_ICON;
    root.append(splash);
    setTimeout(() => {
      if (phoneStill()) return splash.remove();
      splash.animate([{opacity: 1}, {opacity: 0}], {duration: 200}).onfinish = () => splash.remove();
    }, 600);
  }
  if (attached || (arrived && route(app) === "check") || (pushChanged && app.lock)) paint();
  else paintRail();
  return () => {
    router.firstElementChild?.phoneSlide?.cancel();
    if ("speechSynthesis" in window) speechSynthesis.cancel();
  };
}

const VIEWS = {home, learn, record, lesson: quiz, complete, streak: streakScreen};

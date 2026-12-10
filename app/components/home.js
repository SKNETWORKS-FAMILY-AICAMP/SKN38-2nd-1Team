const esc = value => String(value ?? "").replace(/[&<>"']/g, c =>
  ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const glyph = name => `<i class="glyph g-${name}" aria-hidden="true"></i>`;
const mascot = (src, cls = "") => `<img class="mascot ${cls}" src="${esc(src)}" alt="" draggable="false">`;
const action = (label, act, style = "primary") =>
  `<button type="button" class="dg-btn ${style}" data-act="${act}">${label}</button>`;
const footer = body => `<footer class="phone-footer">${body}</footer>`;
const newId = () => Array.from(crypto.getRandomValues(new Uint32Array(4)), n => n.toString(16).padStart(8, "0")).join("");
const route = app => app.stack[app.stack.length - 1];
const tabs = {home: ["홈", "home"], learn: ["학습", "book"], record: ["기록", "chart"]};
const blankCheck = () => ({step: 0, answers: {slots: null, counts: [null, null, null], n_languages: null, accuracy_band: null}});

function kgDawn() {
  const h = document.documentElement;
  if (h.dataset.dawn === "1") return false;
  h.dataset.dawn = "1";
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!still) { h.classList.add("is-dawning"); setTimeout(() => h.classList.remove("is-dawning"), 1350); }
  h.dataset.theme = "day";
  window.dispatchEvent(new CustomEvent("kg-dawn"));
  return true;
}

function appState(d) {
  if (!window.__kgPhone || window.__kgPhone.user !== d.user) {
    window.__kgPhone = {
      user: d.user, scene: null, stack: ["home"], lesson: null, completions: [], xp: d.initial.xp,
      streak: d.initial.streak, practiced: d.initial.today_practiced, doneNodes: [...d.initial.done_nodes],
      reminder: false, leave: false, unlocked: false, away: false,
      diagnosis: {progress: blankCheck(), pending: null, result: null}
    };
  }
  return window.__kgPhone;
}

function brand(label) {
  return `<header class="app-header"><strong><i class="brand-mark" aria-hidden="true"></i>킵고</strong><span>${esc(label)}</span></header>`;
}

function tabBar(active) {
  return `<nav class="app-tabs" aria-label="킵고 메뉴">${Object.entries(tabs).map(([key, [label, icon]]) =>
    `<button type="button" data-act="tab" data-tab="${key}" ${key === active ? 'aria-current="page"' : ""}>${glyph(icon)}${label}</button>`).join("")}</nav>`;
}

function sky(kind) {
  return `<div class="sky ${kind}" aria-hidden="true"><i class="stars"></i><i class="orb"></i>
    <i class="ridge far"></i><i class="ridge mid"></i><i class="ridge near"></i></div>`;
}

function lessonLabel(app) {
  if (app.lesson && !app.lesson.finished) return "레슨 이어 하기";
  return app.completions.length ? "다시 연습하기" : "레슨 시작";
}

function home(d, app) {
  const goal = d.initial.daily_goal;
  return `${brand("학습 홈")}<section class="home-art">${sky("valley")}
    <div class="hero-number"><p>연속 학습</p><strong>${app.streak}<small>일</small></strong></div>
    ${mascot(d.mascots.basic, "home-mascot")}</section>
    <div class="home-body"><div class="habit-line"><span>오늘 목표 <b>${Math.min(app.completions.length, goal)} / ${goal} 레슨</b></span>
    <button type="button" class="time-chip" data-act="reminder" aria-label="${esc(d.push_time)} 연습 알림 설정">${esc(d.push_time)} 알림</button></div>
    <section class="lesson-invite"><p class="eyebrow">${glyph("book")}오늘의 학습 경로</p>
    <h2>${esc(d.course)}<span class="speech"> · ${esc(d.path[0].title)} · ${d.path[0].items.length}문제</span></h2></section>
    ${action(lessonLabel(app), "open-lesson")}
    <button type="button" class="check-link" data-act="diagnosis">학습 습관 점검 ${glyph("arrow")}</button></div>${tabBar("home")}`;
}

function learn(d, app) {
  return `${brand("학습 경로")}<section class="route-body"><h2>${esc(d.course)}</h2>
    <ol class="path-list">${d.path.map((node, i) => `<li class="path-node ${i === 0 ? "available" : ""}">
      <i aria-hidden="true">${app.doneNodes.includes(i) ? glyph("check") : i+1}</i><div><h3>${esc(node.title)}</h3>
      <p>${i === 0 ? (app.doneNodes.includes(i) ? "완료 · 복습 가능" : node.items.length+"문제") : "다음 경로"}</p></div></li>`).join("")}</ol>
    ${action(lessonLabel(app), "open-lesson")}</section>${tabBar("learn")}`;
}

function record(d, app) {
  const days = d.week.map((day, i) => {
    const on = day.on || (i === d.week.length-1 && app.practiced);
    return `<li class="${on ? "lit" : ""}" aria-label="${esc(day.day)}요일 ${on ? "연습함" : "연습 없음"}"><span>${esc(day.day)}</span><i class="week-dot">${on ? glyph("check") : ""}</i></li>`;
  }).join("");
  return `${brand("나의 기록")}<section class="route-body"><p class="eyebrow">학습 기록</p><h2>내가 이어 온 연습</h2>
    <div class="record-totals"><div><strong>${app.streak}</strong>일 연속</div><div><strong>${app.xp}</strong> XP</div></div>
    <section class="week-card"><h3>최근 7일</h3><ol>${days}</ol></section>
    <div class="recent"><h3>오늘 완료한 레슨 · ${app.completions.length}</h3>
    ${app.completions.length ? `<p>${esc(d.path[0].title)} <b>+${d.initial.lesson_xp} XP</b></p>` : "<p>첫 레슨을 마치면 여기에 기록돼요.</p>"}</div>
    <button type="button" class="check-link" data-act="diagnosis">학습 습관 점검 ${glyph("arrow")}</button></section>${tabBar("record")}`;
}

function quiz(d, app) {
  const run = app.lesson;
  const ids = d.path[0].items;
  const item = d.lessons[ids[run.index]];
  const result = run.feedback, right = result === "correct";
  const fill = item.kind === "fill";
  const continueLabel = run.index === ids.length-1 ? "레슨 완료" : "계속";
  const choices = item.choices.map((v, i) => `<button type="button" class="quiz-answer" data-act="answer" data-value="${i}"
    aria-pressed="${run.choice === i}" ${result ? "disabled" : ""}><span lang="${fill ? "en" : "ko"}">${esc(v)}</span>${glyph("check")}</button>`).join("");
  return `<div class="practice" ${app.leave ? "inert" : ""}>
    <div class="practice-body"><header class="practice-top"><button type="button" class="close-lesson" data-act="ask" aria-label="레슨 나가기">×</button>
    <span class="lesson-progress" role="progressbar" aria-label="레슨 진도" aria-valuemin="0" aria-valuemax="${ids.length}" aria-valuenow="${run.index+1}">
    ${ids.map((_,i)=>`<i class="${i <= run.index ? "filled" : ""}"></i>`).join("")}</span><b>${run.index+1} / ${ids.length}</b></header>
    <h2 tabindex="-1">${fill ? "빈칸에 알맞은 단어는?" : "이 단어의 뜻은?"}</h2>
    <div class="word-card"><p lang="en">${esc(item.prompt)}</p>${fill ? `<p class="translation" lang="ko">${esc(item.translation)}</p>` : ""}</div>
    <div class="quiz-answers" role="group" aria-label="답 선택">${choices}</div></div>
    ${result ? `<section class="grade-sheet ${result}" aria-label="채점 결과"><div role="status"><strong>${right ? "정답이에요!" : "다시 생각해 볼까요?"}</strong>
      <p>${esc(right ? item.explanation : item.hint)}</p></div>${action(right ? continueLabel : "다시 풀기", right ? "continue" : "retry", right ? "keep" : "retry")}</section>` :
      footer(`<button type="button" class="dg-btn primary" data-act="submit" ${run.choice == null ? "disabled" : ""}>확인</button>`)}</div>
    ${app.leave ? `<div class="veil"></div><section class="leave-sheet" role="dialog" aria-modal="true" aria-labelledby="leave-title">
    <i class="handle" aria-hidden="true"></i>${mascot(d.mascots.worried)}<h2 id="leave-title" tabindex="-1">잠깐만, 가지 마!</h2>
    <p class="speech">지금 풀던 문제부터 이어 갈 수 있어.</p>${action("계속 학습하기", "keep", "keep")}${action("저장하고 나가기", "save-exit", "text")}</section>` : ""}`;
}

function complete(d, app) {
  return `${brand("학습 기록")}<section class="service-center finish">${mascot(d.mascots.cheer, "service-mascot")}
    <p class="eyebrow">${esc(d.course)}</p><h2 tabindex="-1">레슨 완료</h2><p>${esc(d.path[0].title)} · ${d.path[0].items.length}문제</p>
    <div class="record-totals"><div><strong>+${d.initial.lesson_xp}</strong> XP</div><div><strong>${app.streak}</strong>일 연속</div></div></section>
    ${footer(action("기록 보기", "show-record"))}`;
}

function reminder(d, app) {
  return `${brand("연습 알림")}<section class="service-center"><i class="dial" aria-hidden="true"><i></i></i><h2>${app.reminder ? "연습 알림 설정됨" : "연습 시간을 알려 줄까요?"}</h2>
    <div class="alarm-time"><strong>${esc(d.push_time)}</strong></div>
    <p class="speech">${app.reminder ? "저녁에 킵고가 다시 알려 줄게요." : "하루 한 번, 이 시간에 짧은 영단어 연습을 떠올려요."}</p></section>
    ${footer(app.reminder ? action("돌아가기","back") : action("나중에","back","text") + action("알림 받기","allow-reminder"))}`;
}

function lock(d) {
  const clock = `<div class="lock-clock"><p>${esc(d.date)}</p><h2>${esc(d.push_time)}</h2></div>`;
  if (!d.alert) return clock + `<div class="quiet-lock"><p>오늘 저녁은 알림을 쉬어요.</p>${action("킵고 열기","unlock","secondary")}</div>`;
  const [first, ...rest] = d.alert.split(". ");
  return clock + `<button type="button" class="notification" data-act="unlock"><span class="notif-icon">${mascot(d.mascots.basic)}</span>
    <span class="notif-copy"><span class="notif-from"><b>킵고</b><span>지금</span></span><strong>${esc(first)}.</strong><span>${esc(rest.join(". "))}</span></span></button>`;
}

export default function ({parentElement, data, setTriggerValue}) {
  const wrapper = parentElement.querySelector(".dg-home-device");
  const root = wrapper.querySelector(".dg-home");
  let mount = root.phoneApp;
  if (!mount) {
    root.innerHTML = '<div class="app-router" data-app-router></div><div class="app-overlay" data-app-overlay hidden></div>';
    mount = root.phoneApp = {app: null, d: null, emit: null, router: root.firstElementChild, overlay: root.lastElementChild};
  }
  const d = data, app = appState(d);
  const first = app.scene == null, entered = app.scene !== d.scene, attached = mount.app !== app;
  const stagePath = location.pathname;
  const launchHome = d.scene === 0 && (entered || app.away);
  app.away = false;
  const {router, overlay} = mount;
  mount.app = app;
  mount.d = d;
  mount.emit = setTriggerValue;
  const check = app.diagnosis;
  const arrived = check.pending != null && check.pending === d.diagnosis.id;
  if (arrived) {
    check.result = d.diagnosis.outcome;
    check.pending = null;
  }
  if (entered) {
    app.scene = d.scene;
    app.unlocked = false;
  }
  if (launchHome) {
    app.stack = ["home"];
    app.leave = false;
  }
  setPhoneScene(wrapper, d.scene, d.mascots.basic, first || launchHome);
  root.dataset.view = "app";
  root.dataset.scene = String(d.scene);

  function render(direction = 0, focus = "") {
    const screen = route(app);
    root.dataset.route = screen;
    root.dataset.flow = screen === "lesson" ? (app.leave ? "prompt" : app.lesson.feedback || "question") : screen;
    if (screen === "lesson") root.dataset.question = String(app.lesson.index+1);
    else delete root.dataset.question;
    if (screen === "diagnosis") {
      if (!router.querySelector(".dg-lesson")) router.innerHTML = '<section class="dg-lesson" aria-label="학습 습관 점검"></section>';
      if (check.pending) {
        router.innerHTML = '<section class="service-center" role="status"><h2>답변을 확인하고 있어요</h2></section>';
      } else {
        const props = {...d.diagnosis, hosted: true, progress: check.progress, outcome: check.result || {...d.diagnosis.outcome, prob: null, prompts: [], scenarios: []}};
        KGDiag.renderDiagnosis(router.firstElementChild, props, {progress: updateCheck, action: diagnosisAction});
      }
    } else {
      const views = {home, learn, record, lesson: quiz, complete, reminder};
      router.innerHTML = views[screen](d, app);
    }
    if (direction) phonePush(router, direction);
    if (focus) router.querySelector(focus)?.focus({preventScroll: true});
  }

  function push(screen) {
    if (route(app) !== screen) app.stack.push(screen);
    render(1);
  }
  function back() {
    if (app.stack.length > 1) app.stack.pop();
    render(-1);
  }
  function tab(key) {
    app.stack = [key];
    app.leave = false;
    render();
  }
  function updateCheck(value) {
    if (check.pending) return;
    check.progress = value;
    if (value.step === 6) {
      check.pending = newId();
      check.result = null;
      mount.emit("diagnosis", {id: check.pending, step: 6, answers: structuredClone(value.answers)});
    }
    render();
  }
  function diagnosisAction({name, step}) {
    if (name === "coach") return tab("home");
    if (name === "back") return back();
    if (name === "example") check.progress = {step: 0, answers: structuredClone(d.diagnosis.example_answers)};
    if (name === "restart") check.progress = blankCheck();
    if (name === "edit") check.progress.step = step;
    check.result = null;
    render();
  }
  function startLesson() {
    app.leave = false;
    if (!app.lesson || app.lesson.finished) {
      app.lesson = {id: newId(), index: 0, answers: [], choice: null, feedback: null, finished: false};
    }
    push("lesson");
  }
  function nextItem() {
    const run = app.lesson;
    if (run.finished || run.feedback !== "correct") return;
    const item = d.lessons[d.path[0].items[run.index]];
    run.answers[run.index] = item.choices[run.choice];
    if (run.index + 1 < d.path[0].items.length) {
      run.index++;
      run.choice = run.feedback = null;
      render(1, "h2");
      return;
    }
    run.finished = true;
    app.completions.push({id: run.id, answers: [...run.answers]});
    app.xp += d.initial.lesson_xp;
    if (!app.practiced) { app.practiced = true; app.streak++; }
    if (!app.doneNodes.includes(0)) app.doneNodes.push(0);
    app.stack[app.stack.length-1] = "complete";
    render(1, "h2");
    if (app.scene === 7) kgDawn();
  }
  function overlays() {
    const locked = app.scene === 6 && !app.unlocked;
    wrapper.querySelector(".dg-phone").classList.toggle("locked", locked);
    const dawn = app.scene === 7 && document.documentElement.dataset.dawn === "1";
    wrapper.querySelector(".dg-phone-time").textContent = (app.scene === 6 || (app.scene === 7 && !dawn)) ? d.push_time : d.time;
    router.inert = locked;
    router.hidden = locked;
    if (locked && overlay.hidden) overlay.innerHTML = lock(d);
    if (!locked && !overlay.hidden) overlay.replaceChildren();
    overlay.hidden = !locked;
    root.dataset.overlay = locked ? "lock" : "";
    root.dataset.phase = dawn ? "after" : "before";
  }
  function click(event) {
    const b = event.target.closest("button[data-act]");
    if (!b || b.disabled) return;
    if (event.detail === 0) phoneTap(event);
    const act = b.dataset.act;
    const run = app.lesson;
    switch (act) {
      case "tab": return tab(b.dataset.tab);
      case "diagnosis": return push("diagnosis");
      case "reminder": return push("reminder");
      case "allow-reminder": app.reminder = true; return render();
      case "back": return back();
      case "unlock":
        app.unlocked = true;
        overlays();
        return d.alert ? startLesson() : render();
      case "open-lesson": return startLesson();
      case "ask": app.leave = true; return render(0, "#leave-title");
      case "keep": app.leave = false; return render(0, ".close-lesson");
      case "save-exit": app.leave = false; return back();
      case "answer":
        if (!run.feedback) { run.choice = Number(b.dataset.value); render(0, '[data-value="'+run.choice+'"]'); }
        return;
      case "submit": {
        if (run.choice == null || run.feedback) return;
        const item = d.lessons[d.path[0].items[run.index]];
        run.feedback = item.choices[run.choice] === item.answer ? "correct" : "wrong";
        return render(0, ".grade-sheet button");
      }
      case "retry": run.feedback = null; return render(0, '[data-value="'+run.choice+'"]');
      case "continue": return nextItem();
      case "show-record": return tab("record");
    }
  }
  mount.onDawn ??= () => {
    if (mount.app.scene === 7) {
      root.dataset.phase = "after";
      wrapper.querySelector(".dg-phone-time").textContent = mount.d.time;
    }
  };
  root.onpointerdown = event => {
    const button = event.target.closest("button:not(:disabled)");
    if (button && event.button === 0 && router.phoneSlide?.playState === "running") {
      button.setPointerCapture(event.pointerId);
    }
    phoneTap(event);
  };
  root.onclick = click;
  window.addEventListener("kg-dawn", mount.onDawn);
  if (attached || launchHome || (arrived && route(app) === "diagnosis")) render();
  overlays();
  return () => {
    if (location.pathname !== stagePath) app.away = true;
    window.removeEventListener("kg-dawn", mount.onDawn);
    closePhoneSplash(wrapper);
    router.phoneSlide?.cancel();
    cancelAnimationFrame(router.querySelector(".dg-lesson")?.animation);
  };
}

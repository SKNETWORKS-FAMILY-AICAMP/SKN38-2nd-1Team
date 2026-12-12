const SV_PRACTICE = {
  title: "1분 단어 연습",
  meaning: "알맞은 뜻을 고르세요",
  fill: "빈칸에 맞는 말을 고르세요",
  progress: "확인한 문제",
  streak: count => `연속 ${count}개`,
  back: "돌아가기",
  check: "확인",
  correct: "맞았어요",
  wrong: "아쉬워요",
  answer: "정답",
  next: "계속",
  recorded: "연습을 기록했어요",
  score: "맞힌 문제",
  before: "연습 전",
  now: "지금",
  risk: "연습 전과 지금의 위험도를 확인해요.",
  viewStreak: "연속 기록 보기",
  missing: "연습을 불러오지 못했어요."
};

function servicePractice(root, ctx) {
  const copy = SV_PRACTICE;
  const practice = ctx.data?.practice;
  const items = practice?.items;
  const screen = document.createElement("section");
  screen.className = "sv-practice-screen";
  screen.setAttribute("aria-label", copy.title);
  screen.toggleAttribute("data-reduced", Boolean(ctx.reduced));
  root.replaceChildren(screen);
  const find = name => screen.querySelector(".sv-practice-" + name);
  const button = label => `<button type="button" class="sv-practice-action">${label}</button>`;
  const baseline = ctx.day.fromNotification ? ctx.data?.evening?.risk : ctx.data?.today?.risk;
  if (!Array.isArray(items) || !items.length || !Number.isFinite(baseline) ||
      !Array.isArray(practice.after) || practice.after.length !== items.length + 1 ||
      !practice.after.every(Number.isFinite)) {
    screen.innerHTML = `<p class="sv-practice-empty" role="status">${copy.missing}</p>
      <footer class="sv-practice-footer">${button(copy.back)}</footer>`;
    find("action").onclick = () => ctx.back();
    return;
  }

  const lesson = ctx.day.lesson ??= {index: 0, correct: 0, streak: 0, selected: -1, checked: false};

  function showFinish() {
    const correct = ctx.day.correct ?? lesson.correct;
    screen.onkeydown = null;
    screen.innerHTML = `<div class="sv-practice-summary">
      <div class="sv-practice-card">
        <img class="sv-practice-cheer" src="app/static/img/start/pose-cheer.webp" alt="">
        <h2 class="sv-practice-title" tabindex="-1" data-focus>${copy.recorded}</h2>
        <p>${copy.risk}</p>
        <dl class="sv-practice-risks">
          <div><dt>${copy.score}</dt><dd>${correct}/${items.length}</dd></div>
          <div><dt>${copy.before}</dt><dd>${baseline.toFixed(1)}%</dd></div>
          <div><dt>${copy.now}</dt><dd>${practice.after[correct].toFixed(1)}%</dd></div>
        </dl>
      </div></div>
      <footer class="sv-practice-footer">${button(copy.viewStreak)}</footer>`;
    find("title").focus({preventScroll: true});
    find("action").onclick = () => ctx.next({correct});
  }

  function showQuestion() {
    const {index, streak} = lesson;
    const item = items[index];
    const instruction = item.prompt.includes("__") ? copy.fill : copy.meaning;
    screen.innerHTML = `<header class="sv-practice-header">
      <button class="sv-practice-back" type="button" aria-label="${copy.back}">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 5 14 14M19 5 5 19"/></svg>
      </button>
      <div class="sv-practice-meter">
        <span class="sv-practice-streak"></span>
        <div class="sv-practice-progress" role="progressbar" aria-valuemin="0" aria-valuemax="${items.length}" aria-valuenow="${index}" aria-label="${copy.progress}">
          <i style="width:${index / items.length * 100}%"></i>
        </div>
      </div>
      <span class="sv-practice-count">${index + 1}/${items.length}</span>
    </header>
    <div class="sv-practice-question">
      <div class="sv-practice-content">
        <h2 class="sv-practice-title">${instruction}</h2>
        <div class="sv-practice-prompt-row">
          <img src="app/static/img/start/pose-explain.webp" alt="">
          <strong class="sv-practice-prompt" data-focus tabindex="-1"></strong>
        </div>
        <fieldset class="sv-practice-choices" aria-label="${instruction}"></fieldset>
      </div>
    </div>
    <footer class="sv-practice-footer">${button(copy.check)}</footer>`;
    const prompt = find("prompt");
    prompt.textContent = item.prompt;
    find("streak").textContent = streak >= 2 ? copy.streak(streak) : "";
    const choices = find("choices");
    const footer = find("footer");
    const check = find("action");
    check.disabled = lesson.selected < 0;
    for (const [choiceIndex, text] of item.choices.entries()) {
      const label = document.createElement("label");
      label.className = "sv-practice-option";
      label.innerHTML = `<input type="radio" name="sv-practice-answer"><span class="sv-practice-face">
        <kbd class="sv-practice-key" aria-hidden="true">${choiceIndex + 1}</kbd><span></span></span>`;
      label.lastElementChild.lastElementChild.textContent = text;
      choices.append(label);
      label.firstElementChild.checked = choiceIndex === lesson.selected;
      label.firstElementChild.onchange = () => {
        lesson.selected = choiceIndex;
        check.disabled = false;
      };
    }
    find("back").onclick = () => ctx.back();
    screen.onkeydown = event => {
      if (event.isComposing || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      const digit = /^[1-4]$/.test(event.key) ? Number(event.key) : 0;
      if (digit && !choices.disabled) {
        event.preventDefault();
        const input = choices.children[digit - 1]?.querySelector("input");
        input?.focus({preventScroll: true});
        input?.click();
      } else if (event.key === "Enter" && !event.target.closest("button")) {
        event.preventDefault();
        if (!event.repeat) find("action").click();
      }
    };
    function showFeedback() {
      const {selected, streak} = lesson;
      choices.disabled = true;
      const progress = find("progress");
      progress.setAttribute("aria-valuenow", index + 1);
      progress.firstElementChild.style.width = `${(index + 1) / items.length * 100}%`;
      const right = selected === item.answer;
      find("streak").textContent = streak >= 2 ? copy.streak(streak) : "";
      choices.children[item.answer].dataset.result = "right";
      if (!right) choices.children[selected].dataset.result = "wrong";
      footer.dataset.result = right ? "right" : "wrong";
      footer.innerHTML = `<div class="sv-practice-feedback" role="status" tabindex="-1">
        <img class="sv-practice-reaction" src="app/static/img/start/pose-${right ? "cheer" : "worried"}.webp" alt="">
        <div>
        <strong><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12"/>
          <path d="${right ? "m6.5 12 3.5 3.5 7-7" : "m8 8 8 8m0-8-8 8"}"/></svg>
          ${right ? copy.correct : copy.wrong}</strong>
        ${right ? "" : `<p>${copy.answer}: <b></b></p>`}</div></div>${button(copy.next)}`;
      const feedback = find("feedback");
      if (!right) feedback.querySelector("b").textContent = item.choices[item.answer];
      feedback.focus({preventScroll: true});
      find("action").onclick = () => {
        lesson.index++;
        lesson.checked = false;
        lesson.selected = -1;
        if (lesson.index === items.length) showFinish();
        else showQuestion();
      };
    }
    check.onclick = () => {
      if (lesson.checked || lesson.selected < 0) return;
      lesson.checked = true;
      const right = lesson.selected === item.answer;
      if (right) lesson.correct++;
      lesson.streak = right ? lesson.streak + 1 : 0;
      showFeedback();
    };
    if (lesson.checked) showFeedback();
    else if (index > 0) prompt.focus({preventScroll: true});
  }

  if (ctx.day.correct != null || lesson.index === items.length) showFinish();
  else showQuestion();
}

const KGDiag = (() => {
  const escape = value => String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const pct = value => (value * 100).toFixed(1) + "%";
  const modelSource = '<p class="model-source">예측 모델은 언어 학습 기록으로 학습했어요</p>';

  function renderDiagnosis(root, data, emit) {
    const {hosted, questions} = data;
    const cleanup = () => {
      root.querySelector(".body")?.phoneSlide?.cancel();
    };
    // 같은 data 로 다시 불리면 노드를 그대로 둔다(입력 중 포커스 · 결과 숫자 애니메이션 유지)
    const full = JSON.stringify(data);
    if (root.dataSignature === full && root.firstElementChild) return cleanup;
    root.dataSignature = full;
    const {progress, periods, caps, bands, outcome, mode} = data;
    const step = progress.step;
    const completed = step === questions.length;
    const signature = JSON.stringify([mode, data.user, progress, periods[0].range]);
    const changed = root.lessonSignature !== signature;
    if (changed) {
      root.lessonSignature = signature;
      root.draft = hosted ? progress.answers : structuredClone(progress.answers);
      root.pending = false;
      root.scenario = null;
      root.warningIndex = 0;
      root.reviewPanel = "overview";
    }
    const answer = root.draft;
    const countStep = step >= 1 && step <= 3;
    const count = () => answer.counts[step - 1];
    const chosen = () => answer.slots ?? [];
    function slotCount(period) {
      return chosen().filter(k => Math.min(Math.floor(k / 2), 2) === period).length;
    }

    function button(action, text, attrs="") {
      return `<button type="button" data-action="${action}" ${attrs}>${text}</button>`;
    }
    function option(action, value, label, selected, extra="") {
      return button(action, label, `data-value="${value}" aria-pressed="${selected}" ${extra}`);
    }
    function ask() {
      if (step === 0) {
        const cells = periods.map((p,k) => ({...p,k})).reverse().map(p =>
          option("slot", p.k, `<b>${escape(p.day)}</b><small>${escape(p.week)}</small>`,
            chosen().includes(p.k), `aria-label="${escape(p.week)} · ${escape(p.range)}" title="${escape(p.range)}"`)).join("");
        return `<p class="hint">언어 학습 기록에서 연습을 한 번이라도 마친 칸을 골라 주세요.</p>
          <div class="calendar">${cells}</div><p class="hint" id="range">가장 최근 칸 · ${escape(periods[0].range)}</p>
          ${option("none", "", "기간 내 연습 없음", Array.isArray(answer.slots) && !answer.slots.length)}`;
      }
      if (countStep) {
        const i = step-1, lo = slotCount(i), cap = caps[i], n = count();
        const quick = [...new Set([lo, 3, 5, 10, cap])].filter(v => v >= lo && v <= cap).sort((a,b)=>a-b);
        const older = periods[i === 2 ? periods.length-1 : i*2+1];
        const newer = periods[i*2];
        return `<p class="hint">${escape(older.range.split(" ~ ")[0])} ~ ${escape(newer.range.split(" ~ ")[1])}</p>
          <div class="count">${button("minus","-",'aria-label="한 번 줄이기"')}
          <label><input id="count" type="text" inputmode="numeric" autocomplete="off" aria-label="실제 연습 횟수" value="${n ?? ""}">회</label>
          ${button("plus","+",'aria-label="한 번 늘리기"')}</div>
          <div class="choices">${quick.map(v => option("count", v, `${v}회`, v === n)).join("")}</div>
          <p class="hint">고른 시간대는 ${lo}칸이에요. ${cap}회를 넘어도 실제 횟수를 입력해 주세요.</p>`;
      }
      if (step === 4) {
        return `<p class="hint">실제로 연습한 언어 수를 세요. 등록만 한 강좌와 앱 표시 언어는 제외해요.</p><div class="choices">${[1,2,3,4,5,6].map(n =>
          option("language", n, n===6 ? "6개 이상" : n+"개", answer.n_languages===n)).join("")}</div>`;
      }
      return `<p class="hint">전체 시도 중에서 정답을 맞힌 비율을 골라 주세요.</p><div class="choices vertical">${bands.map((s,i)=>
        option("band",i,escape(s),answer.accuracy_band===i)).join("")}</div>`;
    }

    function warningList() {
      const prompts = outcome.prompts;
      const paged = prompts.length > 1;
      const visible = paged ? [prompts[root.warningIndex]] : prompts;
      return visible.map(p => `<div class="alert"><p>${escape(p.text)}</p><div class="warning-actions">
        ${button("edit",`질문 ${p.step+1} 다시 보기`,`data-value="${p.step}"`)}
        ${paged ? button("warning-next",`다음 안내 · ${root.warningIndex+1}/${prompts.length}`) : ""}</div></div>`).join("");
    }
    function coachPreview() {
      const notify = outcome.prob >= outcome.threshold;
      const band = progress.answers.accuracy_band;
      const suggestion = band == null ? "짧은 레슨 하나만 같이 하자!" :
        band < 2 ? "기초 영단어를 한 문제 더 풀어 볼까?" : "다음 영단어 문제도 같이 풀어 보자!";
      const face = notify ? data.worried : data.happy;
      return `<aside class="coach-preview" aria-label="내 답으로 보는 코칭">${face ? `<img alt="" src="${escape(face)}">` : ""}<div>
        <h3>${notify ? `${escape(outcome.push_time)} 연습 알림` : "오늘은 알림을 쉬어요"}</h3>
        <p>${notify ? suggestion : "유지 예상이에요. 코칭에서 다음 연습 계획을 살펴보세요."}</p></div></aside>`;
    }
    function panelButton(panel, label, attrs = "") {
      return button("review-panel", label, `data-panel="${panel}" ${attrs}`);
    }
    function score(p) {
      const risk = p >= outcome.threshold;
      return `<div class="op-reading"><strong class="number" data-prob="${p}" aria-label="${pct(p)}">${pct(p)}</strong>
        <span class="verdict ${risk ? "risk" : ""}">${risk ? "이탈 위험" : "유지 예상"}</span></div>`;
    }
    function operatorResult() {
      if (root.reviewPanel === "answers") {
        return `<h2 tabindex="-1">입력한 답</h2>${answerList(data)}${modelSource}`;
      }
      if (root.reviewPanel === "warnings") {
        return `<h2 tabindex="-1">입력 안내</h2>${warningList()}`;
      }
      if (root.reviewPanel === "compare") {
        const alt = outcome.scenarios.find(s => s.id === root.scenario);
        const buttons = outcome.scenarios.map((s,i) => option("scenario",i,escape(s.label),s.id===root.scenario)).join("");
        return `<h2 tabindex="-1">${alt ? "가정한 답의 예측" : "답을 바꾸면?"}</h2>${score(alt?.prob ?? outcome.prob)}
          <p class="hint">다음 나흘 이탈 확률 · 경고 기준 ${pct(outcome.threshold)}</p>
          <div class="op-scenarios">${buttons}</div><p class="hint">모델 예측끼리 비교한 값이에요. 실험으로 잰 효과가 아니에요.
          ${alt ? `코칭에는 원래 답의 ${pct(outcome.prob)}를 사용해요.` : ""}</p>`;
      }
      const answers = panelButton("answers", "입력한 답 보기");
      if (outcome.prob == null) {
        return `<h2 tabindex="-1">판정을 보류했어요</h2>${warningList()}
          <p class="hint">검증셋 학습자의 답으로 진단을 살펴볼 수 있어요.</p>${modelSource}<div class="op-links">${answers}</div>`;
      }
      return `<h2 tabindex="-1">다음 나흘 이탈 확률</h2>${score(outcome.prob)}
        <p class="hint">답 6개 기준 · 경고 기준 ${pct(outcome.threshold)}</p>
        ${coachPreview()}${modelSource}
        <div class="op-links">${answers}
        ${outcome.scenarios.length ? panelButton("compare", "다른 답의 예측 보기") : ""}
        ${outcome.prompts.length ? panelButton("warnings", `입력 안내 ${outcome.prompts.length}건`) : ""}</div>`;
    }
    function result() {
      if (!hosted) return `<section class="operator-result">${operatorResult()}</section>`;
      const details = answerSummary(data);
      if (outcome.prob != null) {
        const risk = outcome.prob >= outcome.threshold;
        return `<div class="diagnosis-score"><h2 tabindex="-1">다음 나흘 이탈 확률</h2>
          <div class="score-gauge ${risk ? "risk" : ""}"><svg viewBox="0 0 120 120" aria-hidden="true">
          <circle cx="60" cy="60" r="51"/><circle class="score-fill" cx="60" cy="60" r="51" pathLength="100" stroke-dasharray="${outcome.prob*100} 100"/></svg>
          <strong>${pct(outcome.prob)}</strong></div><b class="verdict ${risk ? "risk" : ""}">${risk ? "이탈 위험" : "유지 예상"}</b>
          <p class="hint">경고 기준 ${pct(outcome.threshold)}</p>${warningList()}</div>${details}`;
      }
      return `<h2 tabindex="-1">판정을 보류했어요</h2>${warningList()}
        <p class="hint">검증셋 학습자의 답으로 진단을 살펴볼 수 있어요.</p>${details}`;
    }

    function canConfirm() {
      if (completed) return true;
      if (step===0) return answer.slots !== null;
      if (countStep) return Number.isSafeInteger(count()) && count() >= 0;
      return (step===4 ? answer.n_languages : answer.accuracy_band) !== null;
    }
    function footerButtons() {
      if (!completed) {
        return button("skip",step<4 ? "기억 안 나요" : "건너뛰기",'class="dg-btn"') +
          button("next",hosted && step===5 ? "결과 보기" : "확인",`class="dg-btn primary" ${canConfirm() ? "" : "disabled"}`);
      }
      if (!hosted && root.reviewPanel !== "overview") {
        return panelButton("overview", "진단 결과로 돌아가기", 'class="dg-btn primary"');
      }
      const next = outcome.prob == null ? button("example","예시 학습자로 보기",'class="dg-btn primary"') :
        button("coach",hosted ? "홈으로" : "계속 학습하기",'class="dg-btn primary"');
      return button("restart","다시 하기",'class="dg-btn"') + next;
    }
    function render(focusAction) {
      const prevScroll = root.querySelector(".body")?.scrollTop ?? 0;
      const current = Math.min(step + 1, questions.length);
      root.dataset.flow = completed ? "review" : "question";
      root.dataset.question = current;
      const heading = completed ? "진단 결과" : `질문 ${current} / ${questions.length}`;
      root.innerHTML = `<header><div class="progress-head">${hosted ? button("back","‹", 'class="diag-back" aria-label="이전 화면"') : ""}<span>학습 습관 점검</span><b>${heading}</b></div>
        <div class="track" role="progressbar" aria-label="질문 진도" aria-valuemin="0" aria-valuemax="${questions.length}" aria-valuenow="${current}">
        ${questions.map((_, i) => `<i class="${i < current ? "filled" : ""}"></i>`).join("")}</div></header>
        <div class="body">${completed ? result() : `<h2 tabindex="-1">${questions[step]}</h2>${ask()}`}</div>
        <footer>${footerButtons()}</footer>`;
      if (focusAction) root.querySelector(focusAction)?.focus({preventScroll:true});
      if (!changed || focusAction?.includes("data-action")) root.querySelector(".body").scrollTop = prevScroll;
    }

    function send(nextStep) {
      if (root.pending) return;
      root.pending = true;
      emit.progress({step:nextStep, answers:structuredClone(answer)});
    }
    function nextQuestion(skip) {
      if (hosted) return step + 1;
      if ((step===0 && !chosen().some(k=>k<4)) || (skip && countStep)) return 6;
      let next = step+1;
      while (next<=3 && !slotCount(next-1)) { answer.counts[next-1]=0; next++; }
      return next;
    }
    function advance(skip) {
      if (skip) {
        if (step===0) answer.slots = null;
        if (countStep) answer.counts[step-1] = null;
        if (step===4) answer.n_languages = null;
        if (step===5) answer.accuracy_band = null;
      }
      const next = nextQuestion(skip);
      if (next<=3 && answer.counts[next-1]==null) answer.counts[next-1]=slotCount(next-1);
      send(next);
    }
    root.onpointerdown = hosted ? null : phoneTap;
    root.onclick = event => {
      const b = event.target.closest("button");
      if (!b || b.disabled || root.pending) return;
      if (!hosted && event.detail === 0) phoneTap(event);
      const a=b.dataset.action, v=Number(b.dataset.value);
      if (a==="review-panel") {
        const from = root.reviewPanel;
        root.reviewPanel = b.dataset.panel;
        return render(root.reviewPanel === "overview" ? `[data-panel="${from}"]` : "h2");
      }
      if (a==="next" || a==="skip") return advance(a==="skip");
      if (a==="back") return emit.action({name:"back",step});
      if (a==="coach" || a==="example" || a==="restart" || (a==="edit" && mode==="user")) {
        emit.action({name:a,step:v || 0}); return;
      }
      if (a==="edit") return send(v);
      if (a==="warning-next") {
        root.warningIndex = (root.warningIndex + 1) % outcome.prompts.length;
        return render('[data-action="warning-next"]');
      }
      if (a==="scenario") {
        const id=outcome.scenarios[v].id;
        root.scenario=root.scenario===id ? null : id;
      }
      if (a==="slot") {
        const slots = new Set(chosen());
        if (slots.has(v)) slots.delete(v); else slots.add(v);
        answer.slots = slots.size ? [...slots].sort((a,b)=>a-b) : null;
      }
      if (a==="none") {
        answer.slots=[];
        answer.counts=[0,0,0];
        return render("h2");
      }
      if (a==="count") answer.counts[step-1]=v;
      if (a==="minus" || a==="plus") answer.counts[step-1]=Math.max(0,(count()??0)+(a==="plus"?1:-1));
      if (a==="language") answer.n_languages=v;
      if (a==="band") answer.accuracy_band=v;
      render(`[data-action="${a}"]${b.hasAttribute("data-value")?`[data-value="${b.dataset.value}"]`:""}`);
    };
    root.onfocusin = event => {
      if (event.target.dataset.action==="slot") root.querySelector("#range").textContent=periods[Number(event.target.dataset.value)].range;
    };
    root.oninput = event => {
      if(event.target.id!=="count") return;
      const txt=event.target.value.trim(), n=Number(txt);
      answer.counts[step-1]=/^\d+$/.test(txt)&&Number.isSafeInteger(n) ? n : null;
      event.target.setAttribute("aria-invalid",String(!canConfirm()));
      root.querySelector('[data-action="next"]').disabled=!canConfirm();
      root.querySelectorAll('[data-action="count"]').forEach(b => b.setAttribute("aria-pressed", String(Number(b.dataset.value)===count())));
    };
    root.onkeydown = event => {
      if (event.repeat || event.ctrlKey || event.metaKey || event.altKey || completed) return;
      if (event.key==="Enter" && !event.target.closest("button") && canConfirm()) {
        event.preventDefault(); advance(false);
      }
    };
    render(changed ? "h2" : null);
    if (hosted && changed) phonePush(root.querySelector(".body"));
    return cleanup;
  }

  function answerList(data) {
    const a = data.progress.answers;
    const values = [a.slots == null ? null : a.slots.length + "칸", ...a.counts.map(n => n == null ? null : n+"회"),
      a.n_languages == null ? null : a.n_languages+"개", data.bands[a.accuracy_band]];
    return `<dl>${data.terms.map((label,i) =>
      `<div><dt>${escape(label)}</dt><dd>${escape(values[i] ?? "모름")}</dd></div>`).join("")}</dl>`;
  }
  function answerSummary(data) {
    return `${modelSource}<details class="answer-summary"><summary>입력한 답 보기</summary>${answerList(data)}</details>`;
  }
  return {renderDiagnosis};
})();

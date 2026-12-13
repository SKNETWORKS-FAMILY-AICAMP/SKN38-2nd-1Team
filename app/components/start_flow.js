let flowMemory;

function flowDateKey(date) {
  return [date.getFullYear(), date.getMonth() + 1, date.getDate()]
    .map(part => String(part).padStart(2, "0")).join("-");
}

function makeFlow(root, ask) {
  const box = root.matches?.(".flow") ? root : root.querySelector(".flow");
  const c = FLOW_TEXT;
  const counts = c.countValues, goals = c.goalValues, days = [0, 1, 2, 3, 4, 5, 6];
  const screens = ["name", "days", "accuracy", "count", "habit", "loading", "leap", "result", "goal",
    "alarm", "today", "notify", "practice", "streak", "my", "next", "evidence-days", "evidence-signals", "evidence-test", "tier"];
  const stepOf = screen => screens.indexOf(screen);
  const storageKey = "keepgo.flow.v1";
  const revision = box.dataset.revision;
  const revisionBeforeSince = "9896c331251f25e281345bdf17f830bca8ba1ba4ffa2e1fea38460e999b78f68";
  const fresh = () => ({revision, name:"", since:null, step:0, base:null, slots:[], none:false, band:null, per_day:null, result:null,
    tomorrow:false, why:false, goal:null, day:{}, servicePath:[], answered:{}, earned:new Set(), sent:{}});
  function save(state = s) {
    if (!state.since) state.since = flowDateKey(new Date());
    const {day, earned} = state;
    const service = state.result?.service;
    if (service?.today?.streak >= 3 || day.next?.streak >= 3) earned.add("streak3");
    const total = service?.practice?.items?.length;
    const lesson = day.lesson;
    if (total && lesson && state.base) {
      const practiceDate = new Date(state.base);
      if (day.from === "notify") practiceDate.setDate(practiceDate.getDate() + (service.alarm?.days ?? 0));
      const key = flowDateKey(practiceDate);
      const confirmed = Math.min(total, lesson.index + (lesson.checked ? 1 : 0));
      if (confirmed > (state.answered[key] ?? 0)) state.answered[key] = confirmed;
    }
    if ((service && state.slots.length > 0) || day.correct != null || (total && lesson?.index === total)) earned.add("first");
    if (total && (day.correct === total || lesson?.correct === total)) earned.add("perfect");
    try { localStorage.setItem(storageKey, JSON.stringify({...state, earned: [...earned]})); } catch {}
  }
  function forget() {
    try { localStorage.removeItem(storageKey); } catch {}
  }
  function restore() {
    try {
      const raw = localStorage.getItem(storageKey);
      if (!raw) return fresh();
      const saved = JSON.parse(raw);
      const base = saved.base && new Date(saved.base);
      const compatible = saved.revision === revision || (saved.revision === revisionBeforeSince && !saved.since);
      if (compatible && typeof saved.name === "string" && [...saved.name].length <= 10 &&
          Number.isInteger(saved.step) && screens[saved.step] && (!saved.step || Number.isFinite(base?.getTime())) &&
          (screens[saved.step] !== "tier" || (Array.isArray(saved.result?.tier?.tiers) &&
            (saved.result.compare == null || Array.isArray(saved.result.compare.habits)))) &&
          (saved.step < 6 || saved.result?.ok) && Array.isArray(saved.slots) && saved.slots.every(k => days.includes(k)) &&
          Array.isArray(saved.servicePath) && saved.day && typeof saved.day === "object") {
        const state = {...saved, base, revision, answered: saved.answered ?? {},
          earned: new Set(saved.earned ?? []), sent: saved.sent ?? {}};
        save(state);
        return state;
      }
    } catch {}
    forget();
    return fresh();
  }
  const s = flowMemory?.revision === revision ? flowMemory : (flowMemory = restore());
  function rename(name) {
    s.name = [...name.trim()].slice(0, 10).join("");
    save();
    return s.name;
  }
  function deliveredTitle(date, title) {
    const key = flowDateKey(date);
    if (!Object.hasOwn(s.sent, key)) {
      s.sent[key] = title;
      save();
    }
    return s.sent[key];
  }
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const subscriptions = new AbortController();
  let data, pending, timers = [], locked = 0, previousProgress = 0;
  const q = sel => box.querySelector(sel);
  const all = sel => Array.from(box.querySelectorAll(sel));
  const later = (fn, ms) => timers.push(setTimeout(fn, ms));
  function cancel() {
    timers.forEach(clearTimeout); timers = []; pending = null;
  }
  const esc = text => String(text).replace(/[&<>"']/g, ch => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[ch]));
  const date = k => new Date(s.base.getFullYear(), s.base.getMonth(), s.base.getDate()-k);
  const weekday = k => c.weekdays[date(k).getDay()];
  const dayName = k => k === 0 ? c.today : k === 1 ? c.yesterday : c.weekday(weekday(k));
  const restartCase = () => s.none || (s.slots.length > 0 && s.slots.every(k => k >= 4));
  const answers = () => ({slots:s.slots, none:s.none, band:s.band, per_day:s.per_day, dayName, restart:restartCase()});
  const poseUrl = name => data.mascots?.[name] || "app/static/img/start/pose-"+name+".webp";
  const pose = (name,cls="") => `<img class="pose ${cls}" src="${esc(poseUrl(name))}" alt="" draggable="false">`;
  const lines = value => Array.isArray(value) ? value.join("<br>") : String(value).replaceAll("\n","<br>");
  const bubble = (value, cls="") => `<div class="bubble ${cls}" tabindex="-1" aria-live="polite" aria-atomic="true"><span>${lines(value)}</span></div>`;
  const button = (key,text,cls="primary",disabled=false) => `<button type="button" class="${cls}" data-${key} ${disabled?"disabled":""}>${text}</button>`;
  const arrow = () => `<button class="back" data-back type="button" aria-label="${c.back}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H4m7-7-7 7 7 7"/></svg></button>`;
  const footer = (right,left="") => `<div class="foot"><div class="foot-inner ${left?"narrow":""}">${left}${right}</div></div>`;
  const check = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="m4 10 4 4 8-9"/></svg>';
  const choice = (key,value,content,checked,multi=false) => `<label class="opt choice"><input type="${multi?"checkbox":"radio"}" name="kg-${key}" data-${key}="${value}" value="${value}" ${checked?"checked":""}><span class="face">${content}</span></label>`;
  function header() {
    const n = s.step, question = n >= 1 && n <= 3;
    const chip = n >= 4 && restartCase() ? `<span class="chip">${c.restartChip}</span>` : "";
    const back = question || n === 4 || n >= 7;
    const track = question ? `<div class="track" role="progressbar" aria-label="${c.progress}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${25*n}"><i style="width:${previousProgress}%"></i></div>` : "";
    return `<div class="head rail">${back?arrow():""}${track}${chip}</div>`;
  }
  function ready() {
    if (s.step === 0) return Boolean(s.name.trim());
    if (s.step === 1) return s.none || s.slots.length > 0;
    if (s.step === 2) return s.band != null;
    if (s.step === 3) return s.per_day != null;
    if (s.step === 8) return s.goal != null;
    return true;
  }
  const answerPose = () => s.step === 1 && restartCase() ? "worried" : "note-up";
  function questionSpeech() {
    if (s.step === 1) return flowSay.days(answers());
    if (s.step === 2) return flowSay.band(s.band);
    return flowSay.count(s.per_day);
  }
  function choices() {
    if (s.step === 1) {
      const cards = days.map(k => choice("slot",k,`<i class="date-icon" style="--tint:var(--day-${k})" aria-hidden="true">${date(k).getDate()}</i><b>${dayName(k)}</b>`,s.slots.includes(k),true));
      cards.push(choice("none","none",`<i class="dots-icon" aria-hidden="true">•••</i><b>${c.none}</b>`,s.none,true));
      return cards.join("");
    }
    if (s.step === 2) return c.bands.map((name,k) => choice("band",k,`<i class="signal" aria-hidden="true">${days.slice(0,4).map(i => `<i class="${i<=k?"on":""}"></i>`).join("")}</i><b>${name}</b>`,s.band===k)).join("");
    return counts.map((n,i) => choice("count",n,`<b>${c.counts[i]}</b><span class="right">${c.pace[i]}</span>`,s.per_day===n)).join("");
  }
  function question() {
    return `${header()}<div class="mid question"><div class="question-head"><div class="speaker"><div class="notes ${ready()?"answered":""}">${pose("explain")}${pose(answerPose())}</div>${bubble(questionSpeech(),"side")}</div></div>
      <div class="option-space"><div class="options opts ${s.step===1?"two":""}" role="${s.step === 1 ? "group" : "radiogroup"}" aria-label="${c.questions[s.step-1]}">${choices()}</div></div></div>${footer(button("next",c.next,"primary",!ready()))}`;
  }
  function alone() {
    if (s.step === 0) {
      return `${header()}<div class="mid name-question">${pose("hello")}
        <label for="kg-learner-name">${c.nameQuestion}</label>
        <input id="kg-learner-name" data-name data-focus type="text" maxlength="10" autocomplete="off" placeholder="${c.namePlaceholder}" aria-describedby="kg-name-privacy" value="${esc(s.name)}">
        <small id="kg-name-privacy">${c.namePrivacy}</small>
        </div>${footer(button("next", c.next, "primary", !ready()), button("skip-name", c.skipName, "secondary"))}`;
    }
    return `${header()}<div class="mid solitude"><div class="alone">${bubble(flowSay.habit(answers()))}${pose("explain")}</div></div>
      ${footer(button("next",c.forecast))}`;
  }
  function loading(error=false) {
    const picture = error ? pose("worried","error-pose") : `<div class="dancer">${pose("dance-1")}${pose("dance-2")}<svg class="music" aria-hidden="true" viewBox="0 0 48 46"><path d="M12 28V9l19-5v19m-19-9 19-5" fill="none" stroke="currentColor" stroke-width="4"/><ellipse cx="8" cy="29" rx="6" ry="4"/><ellipse cx="27" cy="24" rx="6" ry="4"/></svg></div>`;
    return `${header()}<div class="mid loading ${error?"error":""}">${picture}<p class="load-label" data-focus tabindex="-1">${error?c.failed:c.loading}</p>
      <p>${error?c.failedNote:c.mission(data.meta.learners)}</p>${error?"":'<p class="slow" role="status"></p>'}</div>
      ${error?footer(button("retry",c.retry),button("left",c.edit,"secondary")):""}`;
  }
  const week = [...days].reverse();
  function leap() {
    const coins = [...week,-1,-2,-3,-4].map(k => {
      const future = k<0, hypothetical = k===0 && restartCase();
      const lit = still.matches && s.slots.includes(k);
      return `<span data-coin="${k}" class="coin ${future?"future":""} ${hypothetical?"hypothetical":""} ${lit?"lit":""}"><i>${future?"":weekday(k)}</i></span>`;
    }).join("");
    return `${header()}<div class="leap ${still.matches?"still":""}"><p class="caption" data-focus tabindex="-1"></p>
      ${pose("leap")}<div class="coins">${coins}</div><div class="confetti"><i></i><i></i><i></i></div>
      ${still.matches?button("next",c.next,"skip"):""}</div>`;
  }
  function animateWeek() {
    const caption=q(".caption"), coins=all(".coin"), scene=q(".leap"), jumper=q(".leap .pose");
    if (still.matches) {caption.textContent=c.leapEnd; return;}
    function land(i) {
      const k=6-i, lit=s.slots.includes(k);
      caption.textContent=dayName(k);
      coins.forEach((coin,idx) => {coin.dataset.station=String(Math.max(-1,Math.min(5,idx-i)));});
      scene.classList.remove("landed");
      jumper.animate([
        {transform:"translate(-50%,-50%)",easing:"ease-out"},
        {transform:`translate(-50%,${lit?-84:-65}%) rotate(${lit?20:9}deg)`,offset:.44,easing:"ease-in"},
        {transform:"translate(-50%,-49%) scale(1.035,.965)",offset:.88},
        {transform:"translate(-50%,-50%)"}
      ],{duration:260});
      later(()=>{
        coins[i].classList.toggle("lit",lit);
        scene.classList.toggle("landed",lit);
      },228);
      if (i<6) later(()=>land(i+1),270);
      else later(()=>{caption.textContent=c.leapEnd;later(()=>go(7),800);},270);
    }
    coins.forEach((coin,i) => {coin.dataset.station=String(Math.min(i,5));});
    caption.textContent=dayName(6); later(()=>land(0),360);
  }
  function weekCard(copy) {
    const restart = restartCase();
    const circles=[...week,-1].map(k=>{
      const on=s.slots.includes(k), hypothetical=k===0&&restart, unknown=k<0;
      const label=unknown?c.tomorrowDay:weekday(k);
      const meaning=unknown?c.tomorrowDay:hypothetical?c.assumedToday:dayName(k)+" · "+(on?c.practiced:c.missed);
      return `<span class="week-day ${on?"on":""} ${unknown?"future":""} ${hypothetical?"hypothetical":""}" aria-label="${meaning}">
        <b aria-hidden="true">${label}</b><i aria-hidden="true">${on?check:""}</i>
        ${k===0 ? `<small aria-hidden="true">${c.today}</small>` : ""}</span>`;
    }).join("");
    const probability = s.tomorrow && s.result.rest != null ? s.result.rest : s.result.prob;
    return `<div class="week">${circles}</div>
      <div class="week-legend" aria-hidden="true">
        <span><span class="week-dot completed"></span>${c.weekCompleted}</span>
        <span><span class="week-dot"></span>${c.weekSkipped}</span>
        ${restart ? `<span><span class="week-dot hypothetical"></span>${c.weekAssumed}</span>` : ""}
      </div>
      <div class="warning"><p>${lines(copy.card)}</p>
        <div class="week-risk"><span>${copy.riskLabel}</span><strong>${pct1(probability)}</strong></div>
      </div>`;
  }
  function explanationScreen(speech, content, actions) {
    return `${header()}<div class="mid question"><div class="question-head"><div class="speaker">
      <div class="notes">${pose("explain")}</div>${bubble(speech,"side")}</div></div>
      <div class="flow-explanation">${content}</div></div>${actions}`;
  }
  function resultNextLabel(right) {
    return !s.tomorrow && s.result.tier ? c.tierNext : right;
  }
  function tierScreen() {
    const tier = s.result.tier;
    const speech = c.tierSpeech(esc(s.name), esc(tier.name));
    const right = flowSay.result(answers(), s.result, false).right;
    const content = compareCard(s.result.compare) + tierCard(tier);
    return explanationScreen(speech, content, footer(button("next", right)));
  }
  function reasons() {
    const items = s.result.reasons.map(r =>
      `<li><span>${esc(r.text)}</span><b>${r.up ? c.higher : c.lower}</b></li>`).join("");
    const right = flowSay.result(answers(), s.result, s.tomorrow).right;
    return explanationScreen(c.reasonTitle, `<ul>${items}</ul>`, footer(button("next", resultNextLabel(right))));
  }
  function result() {
    const copy = flowSay.result(answers(), s.result, s.tomorrow);
    return explanationScreen(copy.title, weekCard(copy), footer(button("next", resultNextLabel(copy.right)), button("left", c.why, "secondary")));
  }
  function popBubble() {
    if (still.matches) return;
    const speech=q(".bubble");
    speech.getAnimations().forEach(animation=>animation.cancel());
    speech.animate([{transform:"scale(.97)",opacity:.72},{transform:"scale(1)",opacity:1}],{duration:160,easing:"ease-out"});
  }
  function goalSpeech() {
    return s.goal == null ? c.goalQuestion : c.goalSelected(s.goal);
  }
  function calendar() {
    const corners=data.calendar_page?.corners || data.calendar_page;
    const points=Array.isArray(corners)?corners:corners && Object.values(corners);
    if (points?.length===4 && points.every(p=>Array.isArray(p)&&p.length===2)) {
      const centre=axis=>points.reduce((n,p)=>n+p[axis],0)/4/720*100;
      return `<div class="calendar" style="--cx:${centre(0)}%;--cy:${centre(1)}%">${pose("calendar")}<b aria-hidden="true">${s.goal??"?"}</b></div>`;
    }
    return `<div class="calendar fallback">${pose("cheer")}<b aria-hidden="true">${s.goal??"?"}</b></div>`;
  }
  function goalFooter() {
    return footer(button("next",c.goalDone,"primary",!ready()));
  }
  function goal() {
    const options = goals.map((n, i) => choice("goal", n,
      `<b>${c.goalNames[i]}</b><span class="goal-pace">${c.goalPace[i]}</span>`, s.goal === n)).join("");
    return `${header()}<div class="mid goal s8"><div class="goal-stack"><div class="goal-speaker"><div class="goal-speech">${bubble(goalSpeech())}</div>${calendar()}</div><div class="goal-choices">
      <div class="options opts" role="radiogroup" aria-label="${c.goalQuestion}">${options}</div></div></div></div>${goalFooter()}`;
  }
  function nextMorning() {
    const goal = s.day.goal_days, outcome = s.day.correct ?? "skip";
    const byGoal = s.day.from === "today" && s.result.next_today_by_goal
      ? s.result.next_today_by_goal : s.result.next_by_goal;
    const morning = byGoal?.[goal]?.[outcome] ?? byGoal?.[s.goal]?.[outcome] ?? s.result.service.next;
    if (morning.practice_index === 6) {
      const previous = s.day.next?.previous_week ?? morning.previous_week ?? {done_days: morning.done_days, goal_days: morning.goal_days};
      return {...morning, previous_week: previous, week: morning.week.map(() => false),
        goal_days: goal, done_days: 0, left_days: goal, suggest: null};
    }
    if (morning.goal_days === goal) return morning;
    return {...morning, goal_days: goal, left_days: Math.max(0, goal - morning.done_days), suggest: null};
  }
  function serviceTabs(phone, screen, ctx) {
    const nav = document.createElement("nav");
    nav.dataset.serviceTabs = "";
    nav.setAttribute("aria-label", c.serviceNav);
    nav.innerHTML = `<div data-service-brand><img src="app/static/img/start/app-keepgo.webp" alt=""><strong>${c.brand}</strong></div>`;
    const tabs = [
      ["today", c.today, '<path d="m3 10 9-7 9 7v10H15v-7H9v7H3z"/>'],
      ["my", c.my, '<circle cx="12" cy="7" r="3.5"/><path d="M4 21v-2a8 8 0 0 1 16 0v2z"/>']
    ];
    for (const [name, label, icon] of tabs) {
      const tab = document.createElement("button");
      tab.type = "button";
      tab.dataset.serviceTab = name;
      tab.setAttribute("aria-label", label);
      tab.title = label;
      tab.innerHTML = `<svg aria-hidden="true" viewBox="0 0 24 24">${icon}</svg><span>${label}</span>`;
      if (name === (screen === "my" ? "my" : "today")) tab.setAttribute("aria-current", "page");
      else tab.onclick = name === "my" ? ctx.my : ctx.back;
      nav.append(tab);
    }
    const card = document.createElement("section");
    card.className = "sv-rail-card";
    card.innerHTML = `<img src="${esc(poseUrl("explain"))}" alt=""><strong>${c.railWhy}</strong>
      <p>${c.railCohort(data.meta.learners)}</p><button type="button">${c.railMore}</button>`;
    card.querySelector("button").onclick = ctx.why;
    nav.append(card);
    phone.append(nav);
  }
  function serviceWidgets(phone, ctx) {
    const {data, day, record} = ctx;
    const questions = data.practice.items.length;
    const {days, todayIndex, done} = ctx.week;
    const practiced = days[todayIndex];
    const answered = s.answered[flowDateKey(date(-ctx.reminderOffset))] ?? 0;
    const icons = {
      flame: '<path d="M13 2c1 6-4 6-3 11-2-1-3-3-3-5-2 2-4 5-3 9a8 8 0 0 0 16-2c0-4-3-8-7-13Z"/><path class="widget-detail" d="M12 14c0 2-2 3-2 5a3 3 0 0 0 6 0c0-2-2-4-4-5Z"/>',
      calendar: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4" stroke="currentColor" stroke-width="2.5"/><path class="widget-line" d="M5 10h14m-11 5 3 3 5-5"/>',
      target: '<circle cx="12" cy="12" r="10"/><circle class="widget-line" cx="12" cy="12" r="6"/><circle class="widget-detail" cx="12" cy="12" r="2"/>',
      bell: '<path d="M4 18c0-2 2.2-3.4 2.2-7.3 0-3.6 1.8-6 4.3-6.7V3a1.5 1.5 0 0 1 3 0v1c2.5.7 4.3 3.1 4.3 6.7 0 3.9 2.2 5.3 2.2 7.3H4Zm5.4 1.5h5.2a2.7 2.7 0 0 1-5.2 0Z"/>',
      pencil: '<path d="m4 15 11-11a2 2 0 0 1 3 0l2 2a2 2 0 0 1 0 3L9 20l-6 1z"/><path class="widget-line" d="m13 6 5 5M5 15l4 4"/>',
      book: '<path d="M12 6C9 4 5 4 2 5v14c3-1 7-1 10 1 3-2 7-2 10-1V5c-3-1-7-1-10 1Z"/><path class="widget-line" d="M12 7v11M5 9l3 .5m8 0 3-.5"/>'
    };
    const icon = key => `<svg data-widget-icon="${key}" viewBox="0 0 24 24" aria-hidden="true">${icons[key]}</svg>`;
    function counter(key, value, label) {
      return `<span role="img" aria-label="${esc(label)}">${icon(key)}<b>${esc(value)}</b></span>`;
    }
    function quest(key, title, count, target) {
      const value = Math.min(count, target);
      return `${icon(key)}<div><strong>${title}</strong>
        <div class="widget-meter" role="progressbar" aria-label="${title}" aria-valuenow="${value}"
          aria-valuemin="0" aria-valuemax="${target}" aria-valuetext="${count} / ${target}" data-complete="${value === target}">
          <span class="widget-track" style="--filled:${100 * value / target}%"><b>${count} / ${target}</b></span>
          <i aria-hidden="true">${check}</i>
        </div></div>`;
    }
    const aside = document.createElement("aside");
    aside.dataset.serviceWidgets = "";
    aside.innerHTML = `<div class="widget-counters" data-practiced="${practiced}">
        ${counter("flame", record.streak, c.streakStatus(record.streak))}
        ${counter("calendar", `${done}일`, c.weekStatus(done))}
        ${counter("bell", "", "")}
      </div>
      <section><h3>${c.dailyGoals}</h3><ul class="widget-quests">
        <li>${quest("pencil", c.practiceOnce, Number(practiced), 1)}</li>
        <li>${quest("book", c.answerQuestions(questions), answered, questions)}</li>
        <li data-widget-weekly></li>
      </ul></section>
      <section data-widget-risk="${ctx.risky}"><h3>${c.todayInsight}</h3>
        <strong class="sv-insight-value">${c.riskPercent(record.risk)}</strong>
        <p>${c.riskLabel(record, data.threshold)}</p></section>`;
    phone.append(aside);
    const bell = aside.querySelector('[data-widget-icon="bell"]').parentElement;
    const weekly = aside.querySelector("[data-widget-weekly]");
    let previousGoal;
    function refresh() {
      if (!box.contains(phone)) return;
      const goal = day.goal_days;
      if (goal !== previousGoal) {
        weekly.innerHTML = quest("target", c.practiceThisWeek(goal), done, goal);
        previousGoal = goal;
      }
      const alarm = c.alarmStatus(ctx, c.widgetAlarm.scheduled, c.widgetAlarm);
      bell.setAttribute("aria-label", alarm.label);
      bell.lastElementChild.textContent = alarm.value;
    }
    refresh();
    phone.addEventListener("change", refresh);
    phone.addEventListener("click", refresh);
  }
  function serviceScreen(screen) {
    locked = 0;
    const phone = document.createElement("section");
    phone.dataset.servicePhone = screen;
    phone.tabIndex = -1;
    box.replaceChildren(phone);
    const render = {alarm: serviceAlarm, today: serviceToday, notify: serviceNotify,
      practice: servicePractice, streak: serviceStreak, next: serviceNext, my: serviceMy}[screen];
    const service = s.result.service;
    if (!service) {
      phone.innerHTML = `<p role="status" data-focus tabindex="-1">${c.serviceUnavailable}</p>${button("return",c.back,"secondary")}`;
      phone.querySelector("button").onclick = back;
      return;
    }
    function advance(extra, origin = screen) {
      if (!box.contains(phone)) return;
      Object.assign(s.day, extra);
      let target;
      if (origin === "alarm") {
        target = "today";
      } else if (origin === "today") {
        target = extra?.from === "today" ? "practice" : "notify";
      } else if (origin === "notify") {
        target = service.evening.send && s.day.alarm?.on !== false ? "practice" : "next";
      } else if (origin === "practice") {
        target = "streak";
      } else if (origin === "streak") {
        target = "next";
      } else return;
      if (origin === "today" || origin === "notify") {
        s.day.from = origin;
        s.day.fromNotification = origin === "notify" && target === "practice";
        delete s.day.correct;
        delete s.day.lesson;
        delete s.day.goalChoice;
      }
      if (target === "streak" || (target === "next" && origin !== "streak")) {
        s.day.next = nextMorning();
      }
      s.servicePath.push(s.step);
      go(stepOf(target));
    }
    function leave() {
      if (screen === "my" && s.day.goal_days !== s.day.goalBeforeMy) {
        delete s.day.goalChoice;
        if (s.day.next) s.day.next = nextMorning();
      }
      back();
    }
    function openMy() {
      if (screen === "my" || !box.contains(phone)) return;
      s.day.goalBeforeMy = s.day.goal_days;
      s.servicePath.push(s.step);
      go(stepOf("my"));
    }
    const screenData = screen === "practice" && s.day.from === "today" && service.practice.after_today
      ? {...service, practice: {...service.practice, after: service.practice.after_today}} : service;
    const reminderOffset = s.day.next ? 1 + (s.day.from === "notify" ? service.alarm?.days ?? 0 : 0) : 0;
    const todayIndex = (service.today.today_index + reminderOffset) % 7;
    const record = s.day.next ?? {...service.today,
      send: service.today.send ?? service.history?.[0]?.send ?? (service.alarm?.days === 0)};
    const ctx = {
      reminderOffset, record, risky: Number.isFinite(record.risk) && record.risk >= service.threshold,
      week: {days: record.week, todayIndex, done: record.done_days ?? record.week.filter(Boolean).length,
        start: date(todayIndex - reminderOffset)},
      data: screenData, day: s.day, get name() { return s.name; }, rename, since: s.since, reduced: still.matches,
      earned: s.earned, sent: s.sent, deliveredTitle,
      answers: {slots: [...s.slots], none: s.none, band: s.band, per_day: s.per_day, goal_days: s.goal},
      labels: {slots: s.none ? [c.none] : s.slots.map(dayName), per_day: c.counts[counts.indexOf(s.per_day)],
        band: c.bands[s.band], goal_days: c.goalNames[goals.indexOf(s.goal)]},
      goals: s.result.goals, my: openMy,
      practice: screen === "my" && !s.day.next && s.servicePath.at(-1) === stepOf("today")
        ? () => advance({from: "today"}, "today") : undefined,
      next: advance, back: leave, restart, why: () => {
        s.servicePath.push(s.step);
        go(stepOf("evidence-days"));
      }
    };
    const hasAlarm = screen === "alarm";
    if (hasAlarm) serviceAlarm(phone, ctx);
    const frame = hasAlarm ? phone.querySelector(".sv-alarm-backdrop") : phone;
    if (hasAlarm) frame.dataset.servicePhone = "today";
    if (hasAlarm || ["today", "next", "my"].includes(screen)) {
      const content = document.createElement("div");
      content.dataset.serviceContent = "";
      frame.append(content);
      if (hasAlarm) serviceToday(content, ctx);
      else render(content, ctx);
      serviceTabs(frame, screen, ctx);
      serviceWidgets(frame, ctx);
    } else render(phone, ctx);
    for (const type of ["click", "change"]) {
      phone.addEventListener(type, () => {if (box.contains(phone)) save();});
    }
  }
  function evidence() {
    const {days, signals, test} = data.meta.evidence;
    let title, speech, caption = "", rows;
    const screen = screens[s.step];
    if (screen === "evidence-days") {
      speech = c.dayFinding; title = c.dayTitle;
      rows = days.map(d => [d.label, d.rate]);
      caption = c.cohort(days.reduce((sum,d) => sum + d.n, 0));
    } else if (screen === "evidence-signals") {
      speech = c.signalFinding; title = c.signalTitle;
      rows = signals.map(s => [s.label, s.share]);
    } else {
      speech = c.testFinding(Math.round(10 * test.recall)); title = c.testTitle;
      rows = [[c.stopped(test.stopped), test.recall], [c.flagged(test.flagged), test.precision]];
      caption = c.found(test.found);
    }
    const items = rows.map(([label, rate]) => `<li><span>${esc(label)}</span><b>${pct1(rate)}</b></li>`).join("");
    const body = `<h2>${title}</h2><ul>${items}</ul>${caption ? `<p class="hint">${caption}</p>` : ""}`;
    const actions = screen==="evidence-test"
      ? footer(`<a class="primary" data-page="why" href="why">${c.details}</a>`,button("again",c.restart,"secondary"))
      : footer(button("next",c.next));
    return explanationScreen(speech,body,actions);
  }
  function focus() {(q(".bubble") || q("[data-focus]") || q("[data-service-phone]") || box).focus({preventScroll:true});}
  function attributes() {
    box.dataset.step=String(s.step);
    box.dataset.screen=s.step===7 && s.why?"reasons":screens[s.step];
    box.toggleAttribute("data-restart",restartCase());
    box.toggleAttribute("data-picked",s.step===8 && s.goal!=null);
    if (s.step===7) {
      box.dataset.card=s.why ? "why" : s.tomorrow ? "tomorrow" : "week";
      const high = s.tomorrow ? s.result.rest >= s.result.threshold : (s.result.risk ?? s.result.prob >= s.result.threshold);
      box.toggleAttribute("data-risk", high);
    } else {delete box.dataset.card;box.removeAttribute("data-risk");}
  }
  function draw(moveFocus=false, interrupted=false) {
    attributes();
    const n=s.step;
    if (n===0 || n===4) box.innerHTML=alone();
    else if (n<4) box.innerHTML=question();
    else if (n===5) box.innerHTML=loading(interrupted);
    else if (n===6) box.innerHTML=leap();
    else if (n===7) box.innerHTML=s.why?reasons():result();
    else if (n===stepOf("tier")) box.innerHTML=tierScreen();
    else if (n===8) box.innerHTML=goal();
    else if (n<=stepOf("next")) serviceScreen(screens[n]);
    else box.innerHTML=evidence();
    if (n>0 && n<4) {
      const fill=q(".track i");fill.getBoundingClientRect();
      previousProgress=n*25;fill.style.width=`${previousProgress}%`;
    }
    if (n===6 && box.closest("dialog")?.open !== false) animateWeek();
    if (moveFocus) focus();
  }
  function go(step) {
    cancel();
    if (step===1 && !s.base) s.base=new Date();
    const direction=step<s.step?-1:1;
    s.step=step;draw(true);
    if (step || s.name || s.base) save();
    if (!still.matches && ([1,2,3,4,8].includes(step) || step>=stepOf("evidence-days"))) {
      const content=q(".option-space .options,.goal-choices,.evidence-chart");
      content?.animate([{opacity:.35,transform:`translateY(${direction*6}px)`},{opacity:1,transform:"none"}],{duration:190,easing:"ease-out"});
      if (q(".bubble.side")) popBubble();
    }
  }
  function restart() {
    delete document.keepGoStartAsk;
    forget();
    Object.assign(s,fresh());previousProgress=0;go(0);
  }
  function change(event) {
    const input=event.target.closest("input");
    if (!input || input.closest("[data-service-phone]") || s.step===0) return;
    if (s.step===8) {
      s.goal=Number(input.value);
      attributes();
      q(".bubble span").innerHTML=lines(goalSpeech());popBubble();
      const page=q(".calendar b");page.textContent=s.goal;
      if (!still.matches) page.animate([{transform:"translate(-50%,-50%) rotateX(85deg)"},{transform:"translate(-50%,-50%) rotateX(0deg)"}],{duration:240});
      q(".foot").outerHTML=goalFooter();
      save();
      return;
    }
    s.result=null;s.goal=null;s.tomorrow=false;s.why=false;
    if (s.step===1) {
      if (input.hasAttribute("data-none")) {
        s.none=input.checked;
        if (s.none) all("[data-slot]").forEach(el=>el.checked=false);
      } else {s.none=false;q("[data-none]").checked=false;}
      s.slots=all("[data-slot]:checked").map(el=>Number(el.value));
      q(".notes img:nth-of-type(2)").src=poseUrl(answerPose());
    } else if (s.step===2) s.band=Number(input.value);
    else s.per_day=Number(input.value);
    attributes();
    const text=q(".bubble span");text.innerHTML=lines(questionSpeech());
    popBubble();
    q(".notes").classList.toggle("answered",ready());
    q("[data-next]").disabled=!ready();
    save();
  }
  function fail() {
    const waiting=pending;
    cancel();
    pending=waiting;
    locked=0;
    box.innerHTML=loading(true);
    focus();
  }
  function send(id=globalThis.crypto?.randomUUID?.() ?? Date.now().toString(36)+Math.random().toString(36).slice(2)) {
    go(5);
    pending={id,start:performance.now()};
    document.keepGoStartAsk={request:pending,state:s,screen:box};
    later(()=>{q(".slow").textContent=c.slow;},4000);
    later(fail,8000);
    const assumed_today=restartCase();
    const slots=assumed_today?[0,...s.slots]:[...s.slots];
    const today_index=(s.base.getDay()+6)%7;
    try {ask({id,slots,per_day:s.per_day,band:s.band,today_index,assumed_today});} catch {fail();}
  }
  function next() {
    if (s.step===0) {
      s.name=q("[data-name]").value.trim();
      go(1);
    } else if (s.step===3) {
      q(".track").setAttribute("aria-valuenow","100");q(".track i").style.width="100%";
      later(()=>go(4),still.matches?0:260);
    } else if (s.step===4) {
      if (s.result) go(7); else send();
    } else if (s.step===7 && !s.tomorrow && s.result.tier) {
      s.why=false;go(stepOf("tier"));
    } else if ((s.step===7 || s.step===stepOf("tier")) && !s.tomorrow && s.result.rest!=null) {
      s.tomorrow=true;s.why=false;go(7);
    } else if (s.step===7 || s.step===stepOf("tier")) {
      s.why=false;go(8);
    } else if (s.step===8) {
      s.day={goal_days:s.goal, alarmDate:date(-(s.result.service?.alarm?.days ?? 0)).getTime()};
      s.servicePath=[s.step];
      go(stepOf("alarm"));
    } else go(s.step+1);
  }
  function back() {
    if (s.step===7 && s.why) {s.why=false;draw(true);save();q("[data-left]").focus({preventScroll:true});}
    else if (s.step===7 && s.tomorrow) {s.tomorrow=false;go(s.result.tier ? stepOf("tier") : 7);}
    else if (s.step===stepOf("tier")) go(7);
    else if (s.step===8 && !s.tomorrow && s.result.tier) go(stepOf("tier"));
    else if (s.step===7) go(4);
    else if (s.step>=stepOf("alarm") && s.step<=stepOf("next")) {
      const previous = s.servicePath.pop() ?? stepOf("goal");
      if (s.step !== stepOf("my") && ["today", "notify"].includes(screens[previous])) {
        delete s.day.next;
        delete s.day.correct;
        delete s.day.goalChoice;
      }
      go(previous);
    }
    else if (s.step === stepOf("evidence-days")) {
      const previous = screens[s.servicePath.at(-1)];
      go(["today", "my", "next"].includes(previous) ? s.servicePath.pop() : stepOf("next"));
    } else go(s.step-1);
  }
  function click(event) {
    if (event.target.closest("[data-service-phone]") || !box.contains(event.target)) return;
    if (s.step===6) {go(7);return;}
    const b=event.target.closest("button");if (!b || b.disabled) return;
    if (performance.now()<locked) return;
    locked=performance.now()+300;
    if (b.hasAttribute("data-back")) return back();
    if (b.hasAttribute("data-retry")) return send();
    if (b.hasAttribute("data-again")) return restart();
    if (b.hasAttribute("data-skip-name")) {s.name="";return go(1);}
    if (b.hasAttribute("data-left")) {
      if (s.step===5) return go(1);
      s.why=true;draw(true);save();return;
    }
    if (b.hasAttribute("data-next") && ready()) next();
  }
  function key(event) {
    if (event.target.closest("[data-service-phone]")) return;
    if (event.repeat || event.isComposing || event.ctrlKey || event.altKey || event.metaKey) return;
    if (s.step===6) {event.preventDefault();go(7);return;}
    const digit=/^(?:Digit|Numpad)([1-8])$/.exec(event.code);
    if (digit && [1,2,3,8].includes(s.step)) {
      const input=all(".choice input")[Number(digit[1])-1];
      if (input) {event.preventDefault();input.click();}
    }
    if ((event.code==="Enter" || event.code==="NumpadEnter") && !event.target.closest("button,a")) {
      event.preventDefault();(q("[data-next]") || q("[data-retry]") || q("[data-page]"))?.click();
    }
  }
  box.addEventListener("click",click,{signal:subscriptions.signal});
  box.addEventListener("change",change,{signal:subscriptions.signal});
  box.addEventListener("keydown",key,{signal:subscriptions.signal});
  box.addEventListener("input", event => {
    if (s.step === 0 && event.target.matches("[data-name]")) {
      s.name = event.target.value;
      q("[data-next]").disabled = !ready();
      save();
    }
  }, {signal:subscriptions.signal});
  return {
    update(nextData) {
      let result=nextData?.result;
      if (!data) {
        data=nextData;
        const saved=document.keepGoStartAsk;
        if (saved?.state.revision===revision && saved.screen.dataset.screen==="loading") {
          Object.assign(s,saved.state,{step:5});
          pending=saved.request;
          if (result?.id!==pending.id) result=s.result;
          if (result?.id!==pending.id) return send(pending.id);
          saved.state=s;
          saved.screen=box;
        }
        if (s.step === 5 && s.result?.ok && !pending) s.step = stepOf("leap");
        draw(false, s.step === 5 && !pending);
      }
      if (!pending || result?.id!==pending.id) return;
      const elapsed=performance.now()-pending.start;
      cancel();
      if (!result.ok) {fail();return;}
      s.result=result;
      save();
      later(()=>{
        delete document.keepGoStartAsk;
        go(6);
      },Math.max(0,1600-elapsed));
    },
    setOpen(open) {
      if (s.step !== stepOf("leap")) return;
      cancel();
      if (open) animateWeek();
    },
    restart,
    stop() {cancel();subscriptions.abort();}
  };
}

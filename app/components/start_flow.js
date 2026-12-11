let flowMemory;

function makeFlow(root, ask) {
  const box = root.matches?.(".flow") ? root : root.querySelector(".flow");
  const c = FLOW_TEXT;
  const counts = c.countValues, goals = c.goalValues, days = [0, 1, 2, 3, 4, 5, 6];
  const screens = ["greeting", "days", "accuracy", "count", "habit", "loading", "leap", "result", "goal", "evidence-days", "evidence-signals", "evidence-test"];
  const fresh = () => ({step:0, base:null, slots:[], none:false, band:null, per_day:null, result:null,
    tomorrow:false, why:false, goal:null, finished:false});
  const s = flowMemory ??= fresh();
  if (s.step === 5) s.step = 4;
  if (s.step === 6) s.step = 7;
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const subscriptions = new AbortController();
  let data, pending, timers = [], frame = 0, finishCount, locked = 0, previousProgress = 0;
  const q = sel => box.querySelector(sel);
  const all = sel => Array.from(box.querySelectorAll(sel));
  const later = (fn, ms) => timers.push(setTimeout(fn, ms));
  function cancel() {
    timers.forEach(clearTimeout); timers = []; pending = null;
    cancelAnimationFrame(frame); finishCount = null;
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
  const probabilityBar = (p,cls="") => `<span class="tr ${cls}" aria-hidden="true"><i class="${p>=s.result.threshold?"hot":""}" style="width:${100*p}%"></i></span>`;
  const choice = (key,value,content,checked,multi=false) => `<label class="opt choice"><input type="${multi?"checkbox":"radio"}" name="kg-${key}" data-${key}="${value}" value="${value}" ${checked?"checked":""}><span class="face">${content}</span></label>`;
  function header() {
    const n = s.step, question = n >= 1 && n <= 3;
    const chip = n >= 4 && restartCase() ? `<span class="chip">${c.restartChip}</span>` : "";
    const back = question || n === 4 || n >= 7;
    const track = question ? `<div class="track" role="progressbar" aria-label="${c.progress}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${25*n}"><i style="width:${previousProgress}%"></i></div>` : "";
    return `<div class="head rail">${back?arrow():""}${track}${chip}</div>`;
  }
  function ready() {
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
    return `${header()}<div class="mid question"><div class="question-head"><div class="speaker"><div class="notes ${ready()?"answered":""}">${pose("note-down")}${pose(answerPose())}</div>${bubble(questionSpeech(),"side")}</div></div>
      <div class="option-space"><div class="options opts ${s.step===1?"two":""}" role="group" aria-label="${c.questions[s.step-1]}">${choices()}</div></div></div>${footer(button("next",c.next,"primary",!ready()))}`;
  }
  function alone() {
    const welcome = s.step===0;
    return `${header()}<div class="mid solitude"><div class="alone">${bubble(welcome?c.hello:flowSay.habit(answers()))}${pose(welcome?"hello":"explain")}</div></div>
      ${footer(button("next",welcome?c.next:c.forecast))}`;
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
      else later(()=>{caption.textContent=c.leapEnd;later(()=>go(7,{count:true}),800);},270);
    }
    coins.forEach((coin,i) => {coin.dataset.station=String(Math.min(i,5));});
    caption.textContent=dayName(6); later(()=>land(0),360);
  }
  function weekCard(copy) {
    const circles=[...week,-1].map(k=>{
      const on=s.slots.includes(k), hypothetical=k===0&&restartCase(), unknown=k<0;
      const label=unknown?c.tomorrowDay:weekday(k);
      const meaning=unknown?c.tomorrowDay:hypothetical?c.assumedToday:dayName(k)+" · "+(on?c.practiced:c.missed);
      return `<span class="week-day ${on?"on":""} ${unknown?"future":""} ${hypothetical?"hypothetical":""}" aria-label="${meaning}"><b aria-hidden="true">${label}</b><i aria-hidden="true">${on?check:""}</i></span>`;
    }).join("");
    return `<div class="week">${circles}</div><div class="warning">${lines(copy.card)}</div>`;
  }
  function chartRow(label, fraction, value, tone, index) {
    return `<li><span class="evidence-label">${esc(label)}</span><div class="evidence-measure ${tone}" style="--measure:${fraction};--delay:${index*55}ms"><i aria-hidden="true"></i><b>${esc(value)}</b></div></li>`;
  }
  function chartScreen(speech, chart, actions) {
    return `${header()}<div class="mid evidence"><div class="question-head"><div class="speaker">
      <div class="notes">${pose("explain")}</div>${bubble(speech,"side")}</div></div>
      <div class="evidence-body">${chart}</div></div>${actions}`;
  }
  function reasons() {
    const why=flowSay.reasons(answers(),s.result,data.meta);
    const rows=why.rows.map((r,i)=>chartRow(r.text,r.size,r.up?c.higher:c.lower,r.up?"higher":"lower",i));
    const description=why.rows.map(r=>r.text+" "+(r.up?c.higher:c.lower)).join(". ");
    const chart=`<div class="evidence-chart reason-chart"><p class="chart-intro">${why.note}</p>
      <ul data-chart="reasons" role="img" aria-label="${esc(description)}">${rows.join("")}</ul>
      <p class="hint">${why.observed}</p></div>`;
    return chartScreen(why.title,chart,footer(button("next",flowSay.result(answers(),s.result,s.tomorrow).right)));
  }
  function tomorrowCard() {
    if (s.result.rest==null) return "";
    const info=flowSay.tomorrow(answers(),s.result);
    const label=[info.title,...info.bars.map(b=>b.label+" "+pct1(b.prob)),c.boundary(s.result.threshold),info.note].join(". ");
    return `<div data-chart="tomorrow" class="tomorrow-chart" role="img" aria-label="${esc(label)}"><h3>${info.title}</h3>
      ${info.bars.map(b=>`<div class="compare-row"><span>${b.label}</span><b>${pct1(b.prob)}</b>${probabilityBar(b.prob)}</div>`).join("")}
      <div class="threshold-label"><span>${c.boundary(s.result.threshold)}</span></div>${info.note?`<p>${info.note}</p>`:""}</div>`;
  }
  function cardName() {return s.why?"why":s.tomorrow?"tomorrow":"week";}
  function result() {
    const r=s.result, a=answers(), now=flowSay.result(a,r,false), copy=flowSay.result(a,r,s.tomorrow);
    const value=s.tomorrow?r.rest:r.prob;
    const panels={week:weekCard(now),tomorrow:tomorrowCard()};
    const selected=cardName();
    return `${header()}<div class="mid result"><div class="result-stack"><div class="result-summary"><svg class="flame" aria-hidden="true" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><path fill="#EC6035" d="M26 4c11 .4 19 8 18 17-.3 3-1.4 6-1.3 9.1 5-3.6 8-8.4 5.7-14.3 8.3 4.5 10.3 13.3 6.6 21.5-1.4 3.1-1.8 5.7-2.3 8.7C51 55.1 43.9 61 33 61c-13.8 0-22.7-6.8-24.3-17.3-1.1-6.9 1.1-12.2 5.2-17.8 2.9-4.1 3.8-7.8 1-11.3 5.2.4 9.3 3.8 10.8 8.9 1.7-2.9 5.9-5.1 6.4-9.3.5-3.6-2-7.3-6.1-10.2Z"/><path d="M34.1 22.6c2.6 6.9.6 12.1-4.1 18.5 5 .1 8.6-3.2 11.1-7.4 5.9 7.4 6.7 14.7 2.6 20.5-4.8 6.9-17.2 8-23.8 1.1-5.1-5.3-4.6-13.5 1.4-20-.2 3.9.5 6.2 1.9 8.3.9-8.2 9.1-12.9 10.9-21Z" fill="#FFD45B"/></svg>
      <div class="num number" aria-hidden="true">${pct1(value)}</div><h2 class="label" tabindex="-1" data-focus><span class="sr">${pct1(value)} · </span>${copy.label}</h2>
      <p class="verdict">${copy.verdict}</p><p class="def">${c.definition}</p></div><div class="cell">${Object.entries(panels).filter(([,html])=>html).map(([key,html])=>
        `<div class="card panel panel-${key}" ${key===selected?"data-on":'aria-hidden="true" inert'}>${html}</div>`).join("")}</div></div></div>
      ${footer(button("next",copy.right),button("left",c.why,"secondary"))}`;
  }
  function markValue(p) {
    const risk=Math.round(p*1000)>=Math.round(s.result.threshold*1000);
    box.toggleAttribute("data-risk",risk);
    q(".number").textContent=pct1(p);
  }
  function animateNumber(from,to,crossing,entering) {
    if (still.matches) return;
    const start=performance.now(), threshold=s.result.threshold, duration=crossing?1700:900;
    const bar=s.tomorrow ? all(".tomorrow-chart .tr i")[1] : null;
    const verdict=q(".verdict");
    function paint(value) {
      markValue(value);
      if (entering) box.toggleAttribute("data-risk",to>=threshold);
      else {
        if (bar) {bar.style.width=`${100*value}%`;bar.classList.toggle("hot",value>=threshold);}
        verdict.textContent=flowSay.result(answers(),{...s.result,rest:value},true).verdict;
      }
    }
    finishCount=()=>{cancelAnimationFrame(frame);paint(to);finishCount=null;};
    const ease=t=>t*t*(3-2*t);
    function tick(t) {
      const elapsed=Math.max(0,t-start);
      if (elapsed>=duration) {finishCount();return;}
      let value;
      if (!crossing) value=from+(to-from)*ease(elapsed/duration);
      else if (elapsed<700) value=from+(threshold-from)*ease(elapsed/700);
      else if (elapsed<1000) value=threshold;
      else value=threshold+(to-threshold)*ease((elapsed-1000)/700);
      paint(value);frame=requestAnimationFrame(tick);
    }
    tick(start);
  }
  function popBubble() {
    if (still.matches) return;
    const speech=q(".bubble");
    speech.getAnimations().forEach(animation=>animation.cancel());
    speech.animate([{transform:"scale(.97)",opacity:.72},{transform:"scale(1)",opacity:1}],{duration:160,easing:"ease-out"});
  }
  function goalSpeech() {
    return s.finished?flowSay.end(answers(),s.goal):flowSay.goal(answers(),s.result,s.goal);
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
    if (s.finished) return footer(button("next",c.evidence),button("again",c.restart,"secondary"));
    return footer(button("next",c.goalDone,"primary",!ready()));
  }
  function goal() {
    const options=goals.map((n,i)=>{
      const p=s.result.goals.find(g=>g.days===n).prob;
      return choice("goal",n,`<b>${c.goalNames[i]}</b><span class="goal-pace">${c.goalPace[i]}</span><span class="goal-value">${pct1(p)}</span>${probabilityBar(p)}`,s.goal===n);
    }).join("");
    return `${header()}<div class="mid goal s8"><div class="goal-stack"><div class="goal-speaker"><div class="goal-speech">${bubble(goalSpeech())}</div>${calendar()}</div><div class="goal-choices">
      <div class="options opts" role="group" aria-label="${c.goalQuestion}">${options}</div><p class="goal-note ${s.goal==null?"empty":""}">${c.whatIf}</p></div></div></div>${goalFooter()}`;
  }
  function evidence() {
    const {days, signals, test} = data.meta.evidence;
    let title, speech, caption = "", rows;
    if (s.step === 9) {
      speech = c.dayFinding; title = c.dayTitle;
      rows = days.map(d => [d.label, d.rate]);
      caption = c.cohort(days.reduce((sum,d) => sum + d.n, 0));
    } else if (s.step === 10) {
      speech = c.signalFinding; title = c.signalTitle;
      rows = signals.map(s => [s.label, s.share]);
    } else {
      speech = c.testFinding(Math.round(10 * test.recall)); title = c.testTitle;
      rows = [[c.stopped(test.stopped), test.recall], [c.flagged(test.flagged), test.precision]];
      caption = c.found(test.found);
    }
    const scale = s.step === 10 ? Math.max(...rows.map(row => row[1])) : 1;
    const chart = rows.map(([label, rate], index) =>
      chartRow(label, rate/scale, pct1(rate), s.step===9 && index===0 ? "higher" : "", index)).join("");
    const body = `<div class="evidence-chart"><h2>${title}</h2><ul>${chart}</ul>
      ${caption ? `<p class="hint">${caption}</p>` : ""}</div>`;
    const actions = s.step===11
      ? footer(`<a class="primary" data-page="why" href="why">${c.details}</a>`,button("again",c.restart,"secondary"))
      : footer(button("next",c.next));
    return chartScreen(speech,body,actions);
  }
  function focus() {(q(".bubble") || q("[data-focus]") || box).focus({preventScroll:true});}
  function attributes() {
    box.dataset.step=String(s.step);
    box.dataset.screen=s.step===7 && s.why?"reasons":s.step===8 && s.finished?"end":screens[s.step];
    box.toggleAttribute("data-restart",restartCase());
    box.toggleAttribute("data-picked",s.step===8 && s.goal!=null);
    if (s.step===7) {
      box.dataset.card=cardName();
      box.toggleAttribute("data-risk",(s.tomorrow?s.result.rest:s.result.prob)>=s.result.threshold);
    } else {delete box.dataset.card;box.removeAttribute("data-risk");}
    if (s.result) box.style.setProperty("--cut",(100*s.result.threshold)+"%");
  }
  function draw(moveFocus=false) {
    attributes();
    const n=s.step;
    if (n===0 || n===4) box.innerHTML=alone();
    else if (n<4) box.innerHTML=question();
    else if (n===5) box.innerHTML=loading();
    else if (n===6) box.innerHTML=leap();
    else if (n===7) box.innerHTML=s.why?reasons():result();
    else if (n===8) box.innerHTML=goal();
    else box.innerHTML=evidence();
    if (n>0 && n<4) {
      const fill=q(".track i");fill.getBoundingClientRect();
      previousProgress=n*25;fill.style.width=`${previousProgress}%`;
    }
    if (n===6) animateWeek();
    if (moveFocus) focus();
  }
  function go(step, options={}) {
    cancel();
    if (step===1 && !s.base) s.base=new Date();
    const direction=step<s.step?-1:1;
    s.step=step;draw(true);
    if (!still.matches && [1,2,3,4,8,9,10,11].includes(step)) {
      const content=q(".option-space .options,.goal-choices,.evidence-chart");
      content?.animate([{opacity:.35,transform:`translateY(${direction*6}px)`},{opacity:1,transform:"none"}],{duration:190,easing:"ease-out"});
      if (q(".bubble.side")) popBubble();
    }
    if (step===7 && options.count) animateNumber(0,s.result.prob,false,true);
  }
  function restart(step=0) {Object.assign(s,fresh());previousProgress=0;go(step);}
  function change(event) {
    const input=event.target.closest("input");
    if (!input) return;
    if (s.step===8) {
      const first=s.goal==null;
      s.goal=Number(input.value);s.finished=false;
      attributes();
      q(".bubble span").innerHTML=lines(goalSpeech());popBubble();
      const page=q(".calendar b");page.textContent=s.goal;
      if (!still.matches) page.animate([{transform:"translate(-50%,-50%) rotateX(85deg)"},{transform:"translate(-50%,-50%) rotateX(0deg)"}],{duration:240});
      if (first && !still.matches) all(".goal .tr i").forEach((fill,index) => {
        fill.animate([{width:"0%"},{width:fill.style.width}],{duration:360,delay:index*55,fill:"backwards",easing:"cubic-bezier(.2,.8,.2,1)"});
      });
      q(".goal-note").classList.remove("empty");
      q(".foot").outerHTML=goalFooter();
      return;
    }
    s.result=null;s.goal=null;s.finished=false;s.tomorrow=false;s.why=false;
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
  }
  function fail() {cancel();locked=0;box.innerHTML=loading(true);focus();}
  function send() {
    go(5);
    const id=globalThis.crypto?.randomUUID?.() ?? Date.now().toString(36)+Math.random().toString(36).slice(2);
    pending={id,start:performance.now()};
    later(()=>{q(".slow").textContent=c.slow;},4000);
    later(fail,8000);
    const slots=restartCase()?[0,...s.slots]:[...s.slots];
    try {ask({id,slots,per_day:s.per_day,band:s.band});} catch {fail();}
  }
  function next() {
    if (s.step===3) {
      q(".track").setAttribute("aria-valuenow","100");q(".track i").style.width="100%";
      later(()=>go(4),still.matches?0:260);
    } else if (s.step===4) {
      if (s.result) go(7); else send();
    } else if (s.step===7 && !s.tomorrow && s.result.rest!=null) {
      s.tomorrow=true;s.why=false;draw(true);
      animateNumber(s.result.prob,s.result.rest,s.result.prob<s.result.threshold && s.result.rest>=s.result.threshold,false);
    } else if (s.step===7) {
      s.why=false;go(8);
    } else if (s.step===8 && !s.finished) {
      s.finished=true;attributes();q(".bubble span").innerHTML=lines(goalSpeech());
      q(".foot").outerHTML=goalFooter();focus();
    } else go(s.step+1);
  }
  function back() {
    if (s.step===7 && s.why) {s.why=false;draw(true);q("[data-left]").focus({preventScroll:true});}
    else if (s.step===7 && s.tomorrow) {s.tomorrow=false;draw(true);}
    else if (s.step===7) go(4);
    else go(s.step-1);
  }
  function click(event) {
    if (s.step===6) {go(7,{count:true});return;}
    const b=event.target.closest("button");if (!b || b.disabled) return;
    if (finishCount) {const climbing=s.tomorrow;finishCount();if (climbing) return;}
    if (performance.now()<locked) return;
    locked=performance.now()+300;
    if (b.hasAttribute("data-back")) return back();
    if (b.hasAttribute("data-retry")) return send();
    if (b.hasAttribute("data-again")) return restart(1);
    if (b.hasAttribute("data-left")) {
      if (s.step===5) return go(1);
      s.why=true;draw(true);return;
    }
    if (b.hasAttribute("data-next") && ready()) next();
  }
  function key(event) {
    if (event.repeat || event.isComposing || event.ctrlKey || event.altKey || event.metaKey) return;
    if (s.step===6) {event.preventDefault();go(7,{count:true});return;}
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
  return {
    update(nextData) {
      if (!data) {data=nextData;draw();}
      const r=nextData?.result;
      if (!pending || !r || r.id!==pending.id) return;
      const elapsed=performance.now()-pending.start;
      cancel();
      if (!r.ok) {fail();return;}
      s.result=r;
      later(()=>go(6),Math.max(0,1600-elapsed));
    },
    restart() {restart();},
    stop() {cancel();subscriptions.abort();}
  };
}

// 분석 장면은 출처가 있는 발표 자료를, 서비스 장면은 실제 검증 및 진단 결과를 사용한다.
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const finite = Number.isFinite;
const number = value => finite(value) ? value.toLocaleString("ko-KR") : "계산 불가";
const pct = (value, digits = 1) => finite(value) ? `${(value * 100).toFixed(digits)}%` : "계산 불가";
const cut = value => pct(value).replace(".0%", "%");
const pp = value => `${value > 0 ? "+" : ""}${(value * 100).toFixed(1)}%p`;
const width = value => `${Math.max(0, Math.min(1, finite(value) ? value : 0)) * 100}%`;
const factText = fact => fact?.value != null && fact.value!=="TODO" ? String(fact.display ?? fact.value) : "미집계";
const hint = fact => esc([factText(fact),fact?.source].filter(Boolean).join(" · "));

function funnel(s) {
  const d=s.visual;
  const unitGroup=(label,rows)=>{
    const max=rows[0][1]?.value;
    return `<section class="unit-group"><h3>${label}</h3><ol>${rows.map(([name,fact,note])=>
      `<li title="${hint(fact)}"><div class="flow-label"><span>${name}</span><b>${esc(factText(fact))}</b></div>
      <div class="flow-track"><i class="flow-bar" data-value="${fact?.value ?? ""}" data-base="${max ?? ""}" style="width:${width(max ? fact?.value/max : 0)}"></i></div>
      ${note ? `<small>${esc(note)}</small>` : ""}</li>`).join("")}</ol></section>`;
  };
  return `<figure class="funnel-figure" data-chart="funnel" aria-label="학습 기록과 학습자의 선별 과정">
    ${unitGroup("단어 연습 기록",[["원본",d.raw_records,""],["중복 제거 후",d.clean_records,`같은 기록 ${factText(d.removed_duplicates)} 제거`]])}
    ${unitGroup("학습자",[["전체",d.learners,""],["기준 전 기록이 있는 사람",d.pre_learners,`기준 뒤에 처음 나온 ${factText(d.after_only)} 제외`],
      ["분석 대상",d.cohort,`직전 ${factText(d.active_window)} 동안 연습이 없던 ${factText(d.inactive_excluded)} 제외`]])}</figure>`;
}

function timeline(s) {
  const d=s.visual, learners=d.learners || [];
  const start=d.observation_start?.value, ref=d.reference?.value, end=d.window_end?.value;
  const boundary=start<ref && ref<end ? 100*(ref-start)/(end-start) : 60;
  const buttons=learners.map((l,k)=>`<button type="button" data-learner="${k}" aria-pressed="${k===0}">${esc(l.name)}</button>`).join("");
  const groups=learners.map((l,k)=>{
    let last=-Infinity, stack=0;
    const dots=(l.events || []).filter(e=>finite(e.value) && start<end).map(e=>{
      const x=100*(ref+3600*e.value-start)/(end-start);
      if (x<0 || x>100) return "";
      stack=x-last<2 ? stack+1 : 0; last=x;
      const dy=Math.ceil(stack/2)*(stack%2 ? -8 : 8);
      return `<i class="record-event" style="left:${x}%;top:calc(50% + ${dy}px)" title="${hint(e)}"></i>`;
    }).join("");
    return `<span class="learner-events" data-beat="${k}" data-until="${k}">${dots}</span>`;
  }).join("");
  const date=(label,fact)=>`<span title="${hint(fact)}">${label}<b>${esc(factText(fact)).replace(" ","<br>")}</b></span>`;
  const results=learners.map((l,k)=>`<div class="timeline-reading ${l.churn?.value===1 ? "risk" : "keep"}" data-beat="${k}" data-until="${k}">
    <span><i class="event-key"></i>${esc(l.name)} · 기준 전 연습 ${esc(factText(l.before))}</span>
    <strong>판정 구간 연습 ${esc(factText(l.after))} · ${esc(factText(l.churn))}</strong></div>`).join("");
  const total=(d.churn?.value || 0)+(d.retained?.value || 0);
  return `<figure class="timeline-figure" data-chart="timeline" style="--boundary:${boundary}%" aria-label="학습 기록과 이탈 판정 구간">
    <div class="timeline-controls" role="group" aria-label="학습자 선택">${buttons}</div>
    <div class="time-periods"><span>학습 기록 관찰</span><strong>이탈 판정 · ${esc(factText(d.window_days))}</strong></div>
    <div class="time-track"><i class="observed-track"></i><i class="window-track"></i>
      <svg class="time-axis" aria-hidden="true"><line x1="0" x2="${boundary}%" y1="50%" y2="50%"/>
      <line x1="${boundary}%" x2="100%" y1="50%" y2="50%"/></svg>${groups}<span class="reference-pin"></span></div>
    <div class="time-dates">${date("관찰 시작",d.observation_start)}${date("기준 · 한국 시각",d.reference)}${date("판정 종료",d.window_end)}</div>
    ${results}<div class="label-balance" data-beat="1"><div class="balance-track" title="${hint(d.churn)}"><i style="width:${width(total ? d.churn.value/total : 0)}"></i></div>
    <p><b>이탈 ${esc(factText(d.churn))} · ${esc(factText(d.churn_share))}</b><span>유지 ${esc(factText(d.retained))}</span></p></div></figure>`;
}

function verdict() {
  return `<figure class="curve-figure"><div class="curve" data-chart="curve" tabindex="0" role="group"
    aria-label="경고 기준 조절. 가로로 끌거나 대괄호를 누르세요. 두 번 누르거나 R로 초기화합니다."></div>
    <figcaption><div class="curve-rates"><span>재현율 <b data-rate="recall"></b></span><span>정밀도 <b data-rate="precision"></b></span></div>
    <span class="guide">끌어서 기준 조절 · 두 번 눌러 초기화</span></figcaption></figure>`;
}

// 좌우 끝과 기준선 아래에도 백분율의 글자 상자가 들어갈 자리를 둔다.
function curveBounds(host) {
  const w = host.clientWidth, h = host.clientHeight, f = parseFloat(getComputedStyle(host).fontSize);
  return {w,h,f,left:3.7*f,right:w-1.8*f,top:2.55*f,bottom:h-2*f};
}

function drawCurve(host, d, selected) {
  const {w,h,f,left,right,top,bottom} = curveBounds(host);
  if (!w || !h) return;
  const signature=[w,h,f,selected.t].join(",");
  if (host.curveSignature===signature) return;
  host.curveSignature=signature;
  const x = v => left + v*(right-left), y = v => bottom-v*(bottom-top);
  const t = selected.t, prob = d.example.record_prob;
  const tag = (value,label,tone,lower,handle=false) => {
    const bw = [...label].reduce((n,c) => n + (/[가-힣]/.test(c) ? f : f*.64), f*1.5);
    const cx = Math.max(bw/2+3,Math.min(w-bw/2-3,x(value))), ty = lower ? top+2 : 3;
    return `<g class="tag ${tone}${handle ? " cut-handle" : ""}" ${handle ? "data-threshold-handle" : ""}><rect
      x="${cx-bw/2}" y="${ty}" width="${bw}" height="${f*1.65}" rx="6"/><text x="${cx}"
      y="${ty+f*.85}" dominant-baseline="middle">${esc(label)}</text></g>`;
  };
  const grid = [0,.5,1].map(v => `<path class="axis" d="M${left} ${y(v)}H${right}"/>
    <text x="${left-8}" y="${y(v)}" text-anchor="end" dominant-baseline="middle">${pct(v,0)}</text>`).join("");
  const ticks = [0,.2,.4,.6,.8,1].filter(v=>Math.abs(x(v)-x(t))>f*2.8).concat(t);
  const labels = ticks.map(v => `<text class="${v===t ? "cut-label" : ""}" x="${x(v)}" y="${h-.4*f-2}" text-anchor="middle">${cut(v)}</text>`).join("");
  const paths = ["precision","recall"].map(key => {
    let pen = "M";
    const path = d.curve.map(p=>{
      if (!finite(p[key])) { pen="M"; return ""; }
      const part = pen+x(p.t).toFixed(2)+","+y(p[key]).toFixed(2);
      pen="L"; return part;
    }).join(" ");
    return `<path class="series ${key}" d="${path}"/>${finite(selected[key]) ? `<circle class="point ${key}" cx="${x(t)}" cy="${y(selected[key])}" r="5"/>` : ""}`;
  }).join("");
  const level = prob >= t ? "risk" : "keep";
  host.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="선택한 경고 기준 ${cut(t)}, 재현율 ${pct(selected.recall)}, 정밀도 ${pct(selected.precision)}">
    <rect class="risk-zone" x="${x(t)}" y="${top}" width="${right-x(t)}" height="${bottom-top}"/>
    ${grid}${labels}${paths}<path class="cut-line" d="M${x(t)} ${f*1.65+3}V${bottom}"/><circle class="cut-knob" cx="${x(t)}" cy="${bottom}" r="${f*.36}"/>
    <path class="record-line ${level}" d="M${x(prob)} ${top}V${bottom}"/><circle class="record-dot ${level}" cx="${x(prob)}" cy="${bottom}" r="4"/>
    ${tag(t,"↔ 기준 "+cut(t),"flame",false,true)}
    ${tag(prob,"이 학습자 "+pct(prob),level,Math.abs(x(prob)-x(t))<f*9.2)}</svg>`;
}

function bindCurve(m) {
  const host = m.slide.querySelector(".curve"), events = new AbortController();
  let drag = null, lastTap = null;
  const valueAt = clientX => {
    const {left,right} = curveBounds(host);
    return 100*(clientX-host.getBoundingClientRect().left-left)/(right-left);
  };
  const select = e => {
    const value = Math.max(5, Math.min(95, Math.round(valueAt(e.clientX))));
    if (value !== Math.round(m.cut*100)) setThreshold(m,value);
  };
  const reset = () => setThreshold(m,m.data.initial_cut*100);
  host.addEventListener("pointerdown",e=>{
    if (e.button!==0 || drag) return;
    finishBuild(m);
    drag={id:e.pointerId,x:e.clientX,y:e.clientY,moved:false};
    host.setPointerCapture(e.pointerId); host.focus({preventScroll:true}); select(e);
  },{signal:events.signal});
  host.addEventListener("pointermove",e=>{
    if (e.pointerId!==drag?.id) return;
    if (Math.hypot(e.clientX-drag.x,e.clientY-drag.y)>5) drag.moved=true;
    select(e);
  },{signal:events.signal});
  const release = e=>{
    if (e.pointerId!==drag?.id) return;
    const tap=e.type==="pointerup" && !drag.moved;
    drag=null;
    // 끄는 동안 SVG 글자와 선이 교체되어도 같은 자리의 두 번 누름을 인식한다.
    if (tap && lastTap && e.timeStamp-lastTap.time<500 && Math.hypot(e.clientX-lastTap.x,e.clientY-lastTap.y)<6) {
      lastTap=null; reset();
    } else lastTap=tap ? {time:e.timeStamp,x:e.clientX,y:e.clientY} : null;
  };
  for(const name of ["pointerup","lostpointercapture","pointercancel"]) host.addEventListener(name,release,{signal:events.signal});
  host.addEventListener("dblclick",reset,{signal:events.signal});
  const draw = ()=>{ if (host.isConnected && !events.signal.aborted) drawCurve(host,m.data,m.data.curve.find(p=>p.t===m.cut)); };
  const size = new ResizeObserver(draw); size.observe(host); document.fonts.ready.then(draw);
  return ()=>{ events.abort(); size.disconnect(); };
}

const groups = [["caught", "포착"], ["false", "헛알림"], ["missed", "놓침"], ["quiet", "유지"]];

function notification() {
  return `<figure class="forest-figure">
    <div class="forest" data-chart="forest">
      <canvas tabindex="0" aria-label="검증 학습자 숲. 기둥 높이는 예측 이탈 확률입니다." aria-describedby="forest-guide"></canvas>
      <button type="button" class="plane-handle" data-plane aria-keyshortcuts="[ ] R" title="위아래로 끌어 경고 기준 조절">↕ <span></span></button>
      <span class="forest-tip" role="tooltip" hidden></span>
    </div>
    <figcaption><ul class="legend" aria-label="전체 검증셋의 알림 결과">${groups.map(([key,label]) =>
      `<li><i class="swatch ${key}"></i>${label} <b data-count="${key}"></b></li>`).join("")}</ul>
      <p class="guide" id="forest-guide">좌우로 돌리기 · 위아래로 기준 조절</p></figcaption>
  </figure>`;
}

function setThreshold(m, percent) {
  const t = Math.max(5, Math.min(95, Math.round(percent))) / 100;
  const row = m.data.curve.find(p => p.t === t);
  if (!row) return;
  m.cut = t;
  if (m.scene.id === "threshold") {
    m.slide.querySelector(".hero-number").textContent = cut(t);
    const defaultF1 = t === m.data.threshold && (m.data.threshold_reason || "").includes("F1");
    m.slide.querySelector(".caption").textContent = defaultF1 ? "재현율과 정밀도의 균형(F1)이\n가장 높은 경고 기준이에요." :
      `검증셋 ${number(row.n)}명 중\n${number(row.flagged)}명에게 알림을 보내요.`;
    for (const key of ["recall","precision"]) m.slide.querySelector(`[data-rate="${key}"]`).textContent = pct(row[key]);
    const curve=m.slide.querySelector(".curve");
    curve.setAttribute("aria-label",`경고 기준 ${cut(t)}. 가로로 끌거나 대괄호로 조절하고 R로 초기화합니다.`);
    drawCurve(curve,m.data,row);
    return;
  }
  const slide = m.slide;
  slide.querySelector(".hero-digits").textContent = number(row.caught);
  slide.querySelector(".caption").textContent = finite(row.recall) ? `실제 이탈자 중\n${pct(row.recall)}를 미리 찾아요.` : "검증셋에 실제로 이탈한\n학습자가 없어요.";
  const counts = {caught: row.caught, false: row.false_alarm, missed: row.missed, quiet: row.n - row.flagged - row.missed};
  for (const [key] of groups) slide.querySelector(`[data-count="${key}"]`).textContent = number(counts[key]) + "명";
  const handle = slide.querySelector("[data-plane]");
  handle.querySelector("span").textContent = "기준 " + cut(t);
  handle.setAttribute("aria-label", `경고 기준 ${cut(t)}. 알림 ${number(row.flagged)}명, 정밀도 ${pct(row.precision)}. 대괄호로 조절, R로 초기화`);
  m.forestPaint?.();
}

// 이전 사람 숲의 직교 투영과 깊이 순서를 사용한다. 같은 면을 기준 높이에서 잘라 유리판 앞뒤로 나누어 그린다.
function bindForest(m) {
  const host = m.slide.querySelector(".forest"), canvas = host.querySelector("canvas");
  const handle = host.querySelector("[data-plane]"), tip = host.querySelector(".forest-tip");
  const ctx = canvas.getContext("2d"), people = m.data.forest;
  const controller = new AbortController(), signal = controller.signal;
  const homeYaw = -.75, homePitch = .37;
  let yaw = homeYaw, pitch = homePitch, scene, drag, hover, frame = 0;
  let colors;
  const listen = (el, type, fn, options) => el.addEventListener(type, fn, {...options, signal});

  function palette() {
    const style = getComputedStyle(host);
    const token = name => style.getPropertyValue(name).trim();
    colors = {caught: token("--accent-keep"), false: token("--accent-flame"), missed: token("--accent-risk"),
      quiet: token("--ink-muted"), light: token("--ink-primary"), base: token("--bg-stage")};
    invalidate();
  }

  function project(w, h) {
    const cols = Math.max(1, Math.ceil(Math.sqrt(people.length))), rows = Math.max(1, Math.ceil(people.length / cols));
    const c = Math.cos(yaw), s = Math.sin(yaw), tilt = Math.sin(pitch), up = Math.cos(pitch);
    const extent = Math.abs(c) + Math.abs(s), gutter = Math.max(14, w * .045);
    const sx = (w - 2 * gutter) / (2 * extent);
    const sy = (h - 22) / (2 * extent * tilt + up);
    const rise = sy * up, floorY = h - 11 - sy * extent * tilt;
    const point = (x, z) => ({x: w / 2 + (x * c - z * s) * sx,
      y: floorY + (x * s + z * c) * tilt * sy, depth: x * s + z * c});
    const corners = [point(-1,-1), point(1,-1), point(1,1), point(-1,1)];
    const points = people.map((person, i) => ({...person,
      ...point(2 * ((i % cols) + .5) / cols - 1, 2 * (Math.floor(i / cols) + .5) / rows - 1)}))
      .sort((a,b) => a.depth - b.depth);
    return {w, h, corners, points, rise, half: sx * .44 / Math.max(cols,rows), facet: sy * tilt * .42 / Math.max(cols,rows)};
  }

  function polygon(vertices) {
    ctx.beginPath();
    vertices.forEach(([x,y], i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
    ctx.closePath();
  }

  function sheet(elevation, alpha, edge) {
    polygon(scene.corners.map(p => [p.x, p.y - elevation]));
    ctx.save();
    ctx.fillStyle = colors.caught; ctx.globalAlpha = alpha; ctx.fill();
    ctx.globalAlpha = edge ? .90 : .13;
    ctx.lineWidth = edge ? 2.3 : 1;
    ctx.strokeStyle = colors.caught;
    if (edge) { ctx.shadowBlur = 12; ctx.shadowColor = colors.caught; }
    ctx.stroke();
    ctx.restore();
  }

  function pillar(p, top, base, material, opacity, cap) {
    if (base < top) return;
    const x = p.x, r = scene.half, facet = scene.facet;
    const glass = ctx.createLinearGradient(x - r,0,x + r,0);
    glass.addColorStop(0, material); glass.addColorStop(.15, colors.base);
    glass.addColorStop(.48, material); glass.addColorStop(.54, colors.light);
    glass.addColorStop(.64, material); glass.addColorStop(.88, colors.base); glass.addColorStop(1, material);
    polygon([[x-r,top],[x,top-facet],[x+r,top],[x+r,base],[x,base+facet],[x-r,base]]);
    ctx.globalAlpha = opacity; ctx.fillStyle = glass; ctx.fill();
    ctx.lineWidth = .85; ctx.strokeStyle = material; ctx.stroke();
    if (cap) {
      polygon([[x-r,top],[x,top-facet],[x+r,top],[x,top+facet]]);
      ctx.fillStyle = material; ctx.globalAlpha = Math.min(1, opacity + .2); ctx.fill();
      ctx.strokeStyle = colors.light; ctx.globalAlpha = opacity * .85; ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }

  function requestDraw() { if (!frame && !signal.aborted) frame = requestAnimationFrame(draw); }
  function invalidate() { scene = null; hover = null; tip.hidden = true; requestDraw(); }

  function draw() {
    frame = 0;
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(w*dpr) || canvas.height !== Math.round(h*dpr)) {
      canvas.width = Math.round(w*dpr); canvas.height = Math.round(h*dpr); scene = null;
    }
    if (!scene) scene = project(w,h);
    const {points,rise,corners} = scene, displayed = m.planeCut ?? m.cut, height = displayed * rise;
    ctx.setTransform(dpr,0,0,dpr,0,0); ctx.clearRect(0,0,w,h);
    const day = document.documentElement.dataset.force === "day" || document.documentElement.dataset.theme === "day";
    sheet(0,.025,false);
    for (const p of points) {
      p.group = p.p >= m.cut ? (p.churn ? "caught" : "false") : (p.churn ? "missed" : "quiet");
      p.top = p.y - p.p * rise;
      const alpha = p.group === "quiet" ? (day ? .25 : .13) : p.group === "missed" ? .71 : p.churn ? .39 : .28;
      pillar(p,Math.max(p.top,p.y-height),p.y,colors[p.group],alpha,p.p < displayed);
    }
    sheet(height,.115,true);
    // 기준면 안에서만 기둥의 빛이 짧게 비친다.
    ctx.save(); ctx.clip();
    for (const p of points) {
      if (p.p <= displayed) continue;
      const y = p.y - height, length = (p.p - displayed) * rise * .32;
      const reflection = ctx.createLinearGradient(0,y,0,y+length);
      reflection.addColorStop(0,colors[p.group]); reflection.addColorStop(1,"transparent");
      ctx.fillStyle = reflection; ctx.globalAlpha = p.churn ? .22 : .11;
      ctx.fillRect(p.x-scene.half*.55,y,scene.half*1.1,length);
    }
    ctx.restore();
    for (const p of points) {
      if (p.p < displayed) continue;
      const shine = p.p > .82 || p === hover;
      ctx.save();
      if (p.churn || shine) { ctx.shadowColor = colors[p.group]; ctx.shadowBlur = p.churn ? (shine ? 14 : 6) : 4; }
      pillar(p,p.top,p.y-height,colors[p.group],p.churn ? (shine ? .96 : .82) : .58,true);
      ctx.restore();
    }
    if (hover && points.includes(hover)) {
      // 선택한 한 사람의 실루엣을 유리판 앞까지 이어서 표시한다.
      const p = hover, r=scene.half, f=scene.facet;
      ctx.save();
      polygon([[p.x-r,p.top],[p.x,p.top-f],[p.x+r,p.top],[p.x+r,p.y],[p.x,p.y+f],[p.x-r,p.y]]);
      ctx.strokeStyle = colors.light; ctx.lineWidth = 1.7;
      ctx.shadowColor = colors[p.group]; ctx.shadowBlur = 9; ctx.stroke(); ctx.restore();
    }
    const front = corners.reduce((a,b) => a.depth>b.depth ? a:b);
    const right = corners.reduce((a,b) => a.x>b.x ? a:b);
    const hw = handle.offsetWidth/2, hh = handle.offsetHeight/2;
    const hx = Math.max(hw+2,Math.min(w-hw-2, front.x*.42 + right.x*.58));
    const hy = Math.max(hh+2,Math.min(h-hh-2, front.y*.42 + right.y*.58 - height));
    handle.style.left = hx+"px"; handle.style.top = hy+"px";
  }

  function showTip(e) {
    if (!scene || e.pointerType === "touch") return;
    const box = canvas.getBoundingClientRect(), x = e.clientX - box.left, y = e.clientY - box.top;
    // 위쪽 조각이 유리판 다음에 그려진다. 같은 순서를 뒤집어서 가장 앞 사람을 찾는다.
    const contains = (p, above) => {
      const top = above ? p.top : Math.max(p.top, p.y - m.cut * scene.rise);
      const bottom = above ? p.y - m.cut * scene.rise : p.y;
      return (!above || p.p >= m.cut) && Math.abs(x-p.x) <= scene.half + 1 &&
        y >= top - scene.facet && y <= bottom + scene.facet;
    };
    const person = scene.points.findLast(p => contains(p,true)) || scene.points.findLast(p => contains(p,false));
    if (hover !== person) { hover = person; requestDraw(); }
    tip.hidden = !person;
    if (!person) return;
    tip.textContent = `이탈 예측 ${pct(person.p,2)} · 실제 ${person.churn ? "이탈" : "유지"}`;
    const gap=scene.half+14, fitsRight=person.x+gap+tip.offsetWidth<=box.width-2;
    tip.dataset.side=fitsRight ? "right" : "left";
    tip.style.left=Math.max(2,Math.min(box.width-tip.offsetWidth-2,fitsRight ? person.x+gap : person.x-gap-tip.offsetWidth))+"px";
    tip.style.top=Math.max(2,Math.min(box.height-tip.offsetHeight-2,person.top-tip.offsetHeight/2))+"px";
  }
  function hideTip() { if (hover) { hover = null; requestDraw(); } tip.hidden = true; }

  listen(host,"pointerdown",e => {
    if (e.button !== 0 || drag || !scene) return;
    finishBuild(m);
    const onHandle = !!e.target.closest("[data-plane]");
    drag = {id:e.pointerId,x:e.clientX,y:e.clientY,cut:m.cut,yaw,pitch,rise:scene.rise,mode:onHandle ? "cut" : ""};
    hideTip(); host.setPointerCapture(e.pointerId);
  });
  listen(host,"pointermove",e => {
    if (!drag) { if (e.target === canvas) showTip(e); else hideTip(); return; }
    if (e.pointerId !== drag.id) return;
    const dx = e.clientX-drag.x, dy = e.clientY-drag.y;
    if (!drag.mode && Math.max(Math.abs(dx),Math.abs(dy))>3) drag.mode = Math.abs(dy)>Math.abs(dx) ? "cut" : "rotate";
    if (drag.mode === "cut") setThreshold(m,100*(drag.cut - dy/drag.rise));
    if (drag.mode === "rotate") {
      yaw = drag.yaw + dx*.008; pitch = Math.max(.18,Math.min(.85,drag.pitch+dy*.003));
      invalidate();
    }
  });
  const end = e => { if (drag?.id === e.pointerId) drag = null; };
  for (const event of ["pointerup","lostpointercapture","pointercancel"]) listen(host,event,end);
  listen(host,"pointerleave",hideTip);
  listen(host,"wheel",e => {
    if (e.ctrlKey || !e.deltaY) return;
    e.preventDefault(); finishBuild(m); hideTip(); setThreshold(m,m.cut*100-Math.sign(e.deltaY));
  },{passive:false});
  listen(host,"dblclick",() => { yaw=homeYaw; pitch=homePitch; setThreshold(m,m.data.initial_cut*100); invalidate(); });
  const size = new ResizeObserver(invalidate); size.observe(canvas);
  const theme = new MutationObserver(palette);
  theme.observe(document.documentElement,{attributes:true,attributeFilter:["data-theme","data-force"]});
  m.forestPaint = requestDraw; palette();
  return () => { controller.abort(); cancelAnimationFrame(frame); size.disconnect(); theme.disconnect(); m.forestPaint = null; };
}

function practiceRows(d) {
  const variants = d.example.what_if;
  const one = variants.find(row=>row.id==="today_plus_one");
  return [{id:"base",label:"지금 답 그대로",times:"+0",prob:one.prob-one.delta,delta:0},
    {...one,label:"오늘 한 번 더",times:"+1"},
    {...variants.find(row=>row.id==="today_plus_two"),id:"today_plus_two",label:"오늘 두 번 더",times:"+2"}];
}

function scenarios(d) {
  const bars = practiceRows(d).map(row=>{
    const ok = finite(row.prob);
    const tone = row.id==="base" ? (row.prob>=d.threshold ? "risk" : "keep") :
      row.delta<0 ? "keep" : row.delta>0 ? "risk" : "neutral";
    return `<li><button type="button" data-row="${row.id}" class="scenario ${tone}" aria-pressed="false" ${ok ? "" : "disabled"}>
      <span class="scenario-name"><span class="times">${row.times}</span>${row.label}<b>${pct(row.prob)}</b>
      ${row.id!=="base" && ok ? `<small>${pp(row.delta)}</small>` : ""}</span>
      <span class="track"><i class="fill" style="width:${width(row.prob)}"></i><i class="threshold-mark"></i></span></button></li>`;
  }).join("");
  return `<figure class="practice-figure" style="--cut:${width(d.threshold)}"><ul class="scenarios">${bars}</ul>
    <figcaption class="guide"><span data-delta aria-live="polite"></span><span class="guide-cut">경고 기준 ${cut(d.threshold)}</span></figcaption></figure>`;
}

function selectScenario(m,id,duration) {
  const row = practiceRows(m.data).find(r=>r.id===id);
  if (!row || !finite(row.prob)) return;
  const base = row.id==="base", threshold=m.data.threshold;
  const tone = base ? (row.prob>=threshold ? "risk" : "keep") : row.delta<0 ? "keep" : row.delta>0 ? "risk" : "neutral";
  const hero = m.slide.querySelector(".hero-number");
  hero.className="hero-number "+tone;
  const status = `경고 기준 ${cut(threshold)} ${row.prob>=threshold ? "이상이에요" : "아래예요"}.`;
  const baseCaption=m.data.previous_answers ? "최근 답은 연습 횟수 상한에 닿았어요.\n비교 가능한 직전 답을 사용했어요." : m.scene.caption;
  m.slide.querySelector(".caption").textContent = base ? baseCaption :
    row.id==="today_plus_one" ? m.scene.a_after : `두 번 더 연습한 조건의 예측이에요.\n${status}`;
  m.slide.querySelector("[data-delta]").textContent = `${m.data.previous_answers ? "직전 비교 기준" : "현재 답"} 대비 ${pp(row.delta)}`;
  m.slide.querySelectorAll("[data-row]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.row===id)));
  m.slide.querySelector(".hero-value").textContent = pct(row.prob);
  cancelAnimationFrame(m.frame);
  const from = finite(m.prob) ? m.prob : row.prob;
  m.scenario=id;
  if (!duration || from===row.prob || matchMedia("(prefers-reduced-motion: reduce)").matches) {
    m.prob=row.prob; hero.textContent=pct(row.prob); m.slide.classList.remove("dawning"); return;
  }
  const start=performance.now();
  const tick=now=>{
    const t=Math.max(0,Math.min(1,(now-start)/duration));
    m.prob=row.prob+(from-row.prob)*(1-t)**3;
    hero.textContent=pct(m.prob);
    if (t<1) m.frame=requestAnimationFrame(tick);
    else m.slide.classList.remove("dawning");
  };
  m.frame=requestAnimationFrame(tick);
}

function slideHtml(s,d) {
  if (s.slogan) {
    const lines=s.slogan.head.split("\n").map(line=>`<span>${esc(line).replace("킵고","<em>킵고</em>")}</span>`);
    return `<header class="opening" data-beat="0"><h1 class="slogan">${lines.join("\n")}</h1><p class="lead">${esc(s.slogan.sub)}</p></header>`;
  }
  const visual={data:funnel,label:timeline,threshold:verdict,notify:notification,again:()=>scenarios(d)}[s.id];
  const again=s.id==="again", features=s.id==="features";
  const heroText=s.hero.endsWith("명") ? `<span class="hero-digits">${esc(s.hero.slice(0,-1))}</span><small class="hero-unit">명</small>` : esc(s.hero);
  const hero=s.hero ? `<strong class="hero-number ${s.tone}"${again ? ' aria-hidden="true"' : ""}>${heroText}</strong>` : "";
  const source={data:s.visual?.note,label:"Duolingo 학습 기록 · 전처리 관찰·판정 구간",models:s.policy,
    threshold:s.split_note,
    notify:s.source,again:s.source}[s.id];
  return `<div class="stage-copy"><h1 class="question" data-beat="0">${esc(s.q)}</h1>
    <div class="hero"${features ? ' data-beat="0" data-until="0"' : ""}>${hero}
      ${again ? `<span class="sr hero-value">${esc(s.hero)}</span>` : ""}
      <p class="caption">${esc(s.caption)}</p></div>
    ${features ? `<p class="caption" data-beat="1">${esc(s.agree)}</p>` : ""}</div>
    <div class="stage-chart" data-chart-host>${visual ? visual(s) : ""}</div>
    <footer class="chart-source">${features ? `<span data-beat="0" data-until="0">${esc(s.gain_source)}</span><span data-beat="1">${esc(s.shap_source)}</span>` : esc(source || "")}</footer>`;
}

function showDawn(m,animate) {
  if (m.scene?.id!=="again" || !m.slide || m.slide.dataset.dawn==="1") return;
  m.slide.dataset.dawn="1";
  const tween=animate && !matchMedia("(prefers-reduced-motion: reduce)").matches;
  m.slide.classList.toggle("dawning",tween);
  selectScenario(m,"today_plus_one",tween ? 1200 : 0);
}

const mounts = new WeakMap();
// 창을 새로 열면 초기화된다. 같은 장면의 컴포넌트를 다시 마운트해도 발표 동작은 반복하지 않는다.
const progress = window.__kgStageProgress ??= {scene:null, beats:[]};

function playStageBuild(m,k) {
  const slide=m.slide, id=m.scene.id, tempo=typeof KGC==="undefined" ? 1 : KGC.tempo;
  const enter=(selector,from,delay=0,duration=410,stagger=0)=>{
    const elements=[...slide.querySelectorAll(selector)].filter(e=>!e.closest(".kgc-off"));
    elements.forEach((el,index)=>el.animate([from,{}],{
      duration:duration*tempo,delay:(delay+index*stagger)*tempo,easing:"cubic-bezier(.2,.7,.2,1)",fill:"backwards"}));
  };
  const rise={opacity:0,transform:"translateY(13px)"}, grow={transform:"scaleX(0)",opacity:.18};
  if (k===0) {
    if (id==="title") {
      enter(".slogan span",rise,0,630,165); enter(".lead",{opacity:0},740,550); return;
    }
    enter(".question",rise,0,300);
    enter(".caption",{opacity:0},260,390);
    enter(".chart-source",{opacity:0},920,280);
  }
  if (id==="data") {
    enter(".flow-label",rise,180,400,80); enter(".flow-bar",grow,350,490,90);
  } else if (id==="label") {
    if (k===0) {
      enter(".time-axis",grow,170,450); enter(".reference-pin",rise,350,370);
      enter(".window-track",{opacity:0},410,420);
    }
    enter(".record-event",{opacity:0,scale:".45"},380,300,45);
    if (k>0) enter(".balance-track i",grow,460,430);
  } else if (id==="threshold" || id==="notify" || id==="again") {
    if (id==="threshold") {
      enter(".curve .series",grow,230,680); enter(".cut-handle",{opacity:0,transform:"translateY(-14px)"},580,440);
    } else if (id==="notify") {
      const target=m.cut;
      tween("finishPlane",840,p=>{m.planeCut=p<1 ? target*(.26+.74*p) : null; m.forestPaint?.();});
    } else {
      enter(".scenarios li",{opacity:0,transform:"translateX(-17px)"},310,440,100);
    }
    const hero=slide.querySelector(".hero-number"), end=hero.textContent;
    const fields=end.match(/^([\d,]+)(?:\.(\d+))?(%|명)$/);
    if (fields) {
      const value=Number(end.replace(/[,%명]/g,"")), places=fields[2]?.length || 0;
      const format=new Intl.NumberFormat("ko-KR",{minimumFractionDigits:places,maximumFractionDigits:places});
      const target=hero.querySelector(".hero-digits") || hero, final=target.textContent;
      const suffix=target===hero ? fields[3] : "";
      tween("finishCounter",770,p=>{target.textContent=p<1 ? format.format(value*p)+suffix : final;});
    }
  }

  function tween(key,duration,paint) {
    let frame=0;
    const start=performance.now(), finish=()=>{cancelAnimationFrame(frame); m[key]=null; paint(1);};
    m[key]=finish; paint(0);
    const tick=now=>{
      const t=Math.max(0,(now-start)/(duration*tempo));
      if (t>=1) { finish(); return; }
      paint(1-(1-t)**3); frame=requestAnimationFrame(tick);
    };
    frame=requestAnimationFrame(tick);
  }
}

function runningBuild(m) {
  if (m.finishCounter || m.finishPlane || m.kit?.running()) return true;
  return m.slide.getAnimations({subtree:true}).some(a =>
    (a.playState === "running" || a.pending) && finite(a.effect?.getComputedTiming().endTime));
}

function finishBuild(m) {
  if (!m.slide) return;
  m.kit?.finish();
  for (const a of m.slide.getAnimations({subtree:true})) {
    if ((a.playState === "running" || a.pending) && finite(a.effect?.getComputedTiming().endTime)) a.finish();
  }
  m.finishCounter?.();
  m.finishPlane?.();
}

function publishBeat(m) {
  const detail={i:m.i,k:m.k,n:m.n};
  window.__kgBeat=detail;
  window.dispatchEvent(new CustomEvent("kg-beat",{detail}));
}

function displayBeat(m,k,play) {
  m.k=k;
  progress.beats[m.i]=k;
  m.slide.dataset.currentBeat=String(k);
  m.slide.dataset.beats=String(m.n);
  m.slide.querySelectorAll("[data-learner]").forEach(b=>b.setAttribute("aria-pressed",String(Number(b.dataset.learner)===k)));
  if (m.kit) m.kit.play(k,play);
  else for (const g of m.slide.querySelectorAll("[data-beat]")) {
    g.classList.toggle("kgc-off",Number(g.dataset.beat)>k || (g.hasAttribute("data-until") && k>Number(g.dataset.until)));
  }
  if (play && (!m.kit || k>0)) playStageBuild(m,k);
  publishBeat(m);
}

function nextBeat(m,event) {
  if (!m.slide?.isConnected || (Number.isInteger(event.detail?.i) && event.detail.i!==m.i)) return;
  if (m.scene.id==="again") { finishBuild(m); return; }
  if (runningBuild(m)) {
    event.preventDefault(); finishBuild(m); return;
  }
  if (m.k+1<m.n) {
    event.preventDefault();
    displayBeat(m,m.k+1,!matchMedia("(prefers-reduced-motion: reduce)").matches);
  }
}

export default function ({parentElement, data}) {
  const root = parentElement.querySelector(".kg-stage"), i = data?.i, s = data?.scenes?.[i];
  if (!root || !s) return;
  let m = mounts.get(parentElement);
  if (!m) {
    m = {i: null, frame: 0};
    mounts.set(parentElement, m);
    const dawn = () => { if (m.scene?.id === "again") { finishBuild(m); showDawn(m,true); } };
    const next = event => nextBeat(m,event);
    const keys = e => {
      if (!["threshold","notify"].includes(m.scene?.id) || e.metaKey || e.altKey || e.ctrlKey || e.shiftKey) return;
      const target = e.composedPath()[0];
      if (target instanceof Element && target.closest("input,textarea,select,[contenteditable=true]")) return;
      if (e.code!=="KeyR" && e.key!=="[" && e.key!=="]") return;
      finishBuild(m);
      if (e.code === "KeyR") setThreshold(m, m.data.initial_cut * 100);
      else if (e.key === "[" || e.key === "]") setThreshold(m, m.cut * 100 + (e.key === "]" ? 1 : -1));
      else return;
      e.preventDefault();
      e.stopPropagation(); // R이 스트림릿의 앱 재실행 단축키로 이어지지 않게 한다.
    };
    window.addEventListener("keydown", keys, true);
    window.addEventListener("kg-dawn", dawn);
    window.addEventListener("kg-next", next);
    m.cleanup = () => {
      window.removeEventListener("kg-dawn", dawn);
      window.removeEventListener("kg-next", next);
      finishBuild(m);
      window.removeEventListener("keydown", keys, true);
      m.dispose?.();
      cancelAnimationFrame(m.frame);
      root.onclick = null;
      mounts.delete(parentElement);
    };
    root.onclick = event => {
      const button = event.target.closest("button");
      if (!button) return;
      if (button.hasAttribute("data-learner") && Number(button.dataset.learner)!==m.k) {
        finishBuild(m); displayBeat(m,Number(button.dataset.learner),!matchMedia("(prefers-reduced-motion: reduce)").matches);
      }
      if (button.dataset.row) { finishBuild(m); selectScenario(m,button.dataset.row,320); }
    };
  }

  const h = document.documentElement, entered = m.i !== i;
  if (s.id !== "again" || (m.i !== null && entered)) {
    delete h.dataset.dawn;
    h.classList.remove("is-dawning");
  }
  h.dataset.theme = "day";
  const signature = JSON.stringify([i,s,data.d,data.chart_facts]);
  if (signature === m.signature) {
    finishBuild(m);
    publishBeat(m);
    if (h.dataset.dawn === "1") showDawn(m, false);
    return m.cleanup;
  }

  finishBuild(m);
  m.dispose?.(); m.dispose = null; m.kit=null;
  cancelAnimationFrame(m.frame);
  const previous = progress.scene, n=data.beats[i];
  const k=previous===i ? (progress.beats[i] ?? 0) : previous!==null && previous>i ? n-1 : 0;
  const play=(previous===null || previous<i) && !matchMedia("(prefers-reduced-motion: reduce)").matches;
  progress.scene=i;
  Object.assign(m, {i, scene:s, data:data.d, signature,n});
  root.dataset.scene = String(i);
  const slide = document.createElement("article");
  slide.className = "k-slide";
  slide.dataset.id = s.id;
  slide.innerHTML = slideHtml(s, data.d);
  root.replaceChildren(slide);
  m.slide = slide;
  if (typeof KGC!=="undefined") {
    slide.querySelector(".opening,.question").kgcEnter=()=>playStageBuild(m,0);
    const host=slide.querySelector("[data-chart-host]");
    if (s.id==="models" || s.id==="features") KGC[s.id](host,data.chart_facts || {});
    m.kit=KGC.scene(slide,{beats:n});
  }
  if (s.id === "threshold" || s.id === "notify") {
    setThreshold(m, (entered || !finite(m.cut) ? data.d.initial_cut : m.cut)*100);
    m.dispose = s.id === "threshold" ? bindCurve(m) : bindForest(m);
  }
  if (s.id === "again") {
    if (entered) { m.prob=undefined; m.scenario="base"; }
    if (h.dataset.dawn==="1") showDawn(m,false);
    else selectScenario(m,m.scenario || "base",0);
  }
  displayBeat(m,k,play);
  return m.cleanup;
}

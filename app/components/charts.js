/* KGC: left-column chart kit for the stage (R16 D20-D22, D37).
   Concatenated before stage.js; one top-level const, no export.
   Beats: every group is rendered at its end state with data-beat="k"
   (and optional data-until="k"); play(k) hides the rest and animates beat k only. */
const KGC = (() => {
  const K = { tempo: 1 };
  const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const val = (x) => (x && typeof x === "object" && "value" in x ? x.value : x);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const int = (n) => Number(val(n)).toLocaleString("ko-KR");
  const EASE = "cubic-bezier(.2,.7,.2,1)";
  const from = (el, frame, o = {}) => el && el.animate([{ ...frame, offset: 0 }],
    { duration: (o.d ?? 420) * K.tempo, delay: (o.delay ?? 0) * K.tempo, easing: o.easing ?? EASE, fill: "backwards" });
  const enter = (g) => from(g, { opacity: 0, transform: "translateY(14px)" }, { d: 460 });

  const fins = new Set(); // finishers for rAF work (count-ups), keyed by element
  const register = (el, fn) => fins.add({ el, fn });
  const runFinishers = (root) => {
    for (const f of [...fins]) {
      if (!f.el.isConnected) fins.delete(f);
      else if (root.contains(f.el)) { f.fn(); fins.delete(f); }
    }
  };

  K.scene = (slide, spec = {}) => {
    const groups = () => [...slide.querySelectorAll("[data-beat]")];
    const beats = spec.beats ?? Math.max(0, ...groups().map((g) => +g.dataset.beat || 0)) + 1;
    let cur = 0;
    const finish = () => {
      slide.getAnimations({ subtree: true }).forEach((a) => { try { a.finish(); } catch (_) { /* infinite or idle */ } });
      runFinishers(slide);
    };
    const running = () => slide.getAnimations({ subtree: true }).some((a) => a.playState === "running");
    const play = (k, animate = true) => {
      cur = Math.max(0, Math.min(beats - 1, k | 0));
      for (const g of groups()) {
        const b = +g.dataset.beat || 0, until = g.dataset.until;
        g.classList.toggle("kgc-off", b > cur || (until != null && cur > +until));
      }
      if (!animate || reduced()) return finish();
      for (const g of groups()) if ((+g.dataset.beat || 0) === cur && !g.classList.contains("kgc-off")) (g.kgcEnter || enter)(g);
    };
    return { beats, play, finish, running, get beat() { return cur; } };
  };

  K.countUp = (el, to, o = {}) => {
    const dec = o.decimals ?? 1, suf = o.suffix ?? "", fmt = (v) => `${v.toFixed(dec)}${suf}`, final = fmt(to);
    el.textContent = final;
    if (reduced()) return;
    let done = false;
    const stop = () => { done = true; el.textContent = final; };
    register(el, stop);
    const d = (o.d ?? 900) * K.tempo, t0 = performance.now() + (o.delay ?? 0) * K.tempo;
    const tick = (t) => {
      if (done) return;
      const p = Math.min(1, Math.max(0, (t - t0) / d));
      el.textContent = fmt(to * (1 - (1 - p) ** 3));
      if (p < 1) requestAnimationFrame(tick); else stop();
    };
    requestAnimationFrame(tick);
  };

  const group = (host, k, cls, until) => {
    const g = document.createElement("div");
    g.className = `kgc-g ${cls}`;
    g.dataset.beat = k;
    if (until != null) g.dataset.until = until;
    host.append(g);
    return g;
  };

  // Evidence lane's chart_facts.json (model_comparison / gain / shap) -> renderer shape; adapted input passes through.
  const clean = (s) => String(s ?? "").replace(/\s*\(DL-\d+\)\s*$/, "").replace(/leaves (\d+)/, "잎 $1개").replace(/^LogisticRegression$/, "로지스틱 회귀");
  const adapt = (cf) => {
    if (!cf || cf.__kgc || cf.models) return cf;
    const mc = cf.model_comparison || {}, rows = (k) => mc[k]?.rows || [];
    const mlp = rows("mlp"), boost = rows("boosting"), base = rows("baseline");
    // B0 ranks the team's candidates at each model's own F1-max threshold (modeling_rules §4, 06#cell=13);
    // 'best' is the team's chosen model, also in the 0.5 exploration rows.
    const picked = cf.selection?.rows || [], chosen = clean(cf.selection?.chosen);
    const best = boost.find((r) => clean(r.model) === chosen) || boost.reduce((a, r) => (!a || val(r.val_f1) > val(a.val_f1) ? r : a), null);
    const dummy = base.find((r) => r.id === "dummy"), others = picked.length ? [] : base.filter((r) => r !== dummy);
    const f1s = [...others, ...mlp, ...boost, ...picked].map((r) => val(r.val_f1)).filter(Number.isFinite);
    const out = { __kgc: true };
    if (best && f1s.length) out.models = {
      axis: [Math.floor((Math.min(...f1s) - 0.002) * 1000) / 1000, Math.ceil((Math.max(...f1s) + 0.001) * 1000) / 1000],
      baseline: dummy && { label: `${clean(dummy.model)} 예측`, f1: dummy.val_f1 },
      picked: picked.length > 0, explore: cf.team_split?.threshold,
      main: (picked.length ? picked : [best, ...others]).map((r) => ({ id: r.model === "LogisticRegression" ? "lr" : r.id,
        label: clean(r.model), threshold: r.threshold, f1: r.val_f1, auc: r.val_roc_auc,
        best: picked.length ? clean(r.model) === chosen : r === best })),
      lead: mc.winner_minus_lr,
      variants: [...mlp.map((r) => ["mlp", r]), ...boost.map((r) => ["boosting", r])].map(([family, r]) => ({ family, label: clean(r.model), f1: r.val_f1, best: r === best })),
      overfit: mc.gap_cutoff != null && { line: mc.gap_cutoff, title: mc.overfit?.title, rows: boost.filter((r) => r.gap != null).map((r) => ({ label: clean(r.model), gap: r.gap })) },
    };
    const g = cf.gain;
    if (g?.rows) out.gain = { model: g.model || `LightGBM 잎 ${g.num_leaves}개`, trees: g.n_trees,
      rows: g.rows.map((r) => ({ feature: r.feature, label: r.label || r.feature, pct: r.gain_percent, display: r.display_percent && `${r.display_percent}%` })) };
    const s = cf.shap;
    if (s?.points) {
      const idx = new Map((s.means || []).map((m, i) => [m.feature, i]));
      out.shap = { model: s.model || `LightGBM 잎 ${s.num_leaves}개 튜닝 모델`, n_total: s.shape?.[0], n_sample: s.sample_size, seed: s.seed,
        features: (s.means || []).map((m) => ({ feature: m.feature, label: m.label || m.feature, mean_abs: m.mean_abs_all })),
        points: s.points.map((p) => [p.row_id, idx.get(p.feature), p.value, p.shap]).filter((p) => p[1] != null) };
    }
    return out;
  };
  K.adapt = adapt;

  // Horizontal bars in HTML (D21: only the beeswarm uses canvas). rows: {label, code, value, display, cls, title}
  K.hbar = (host, rows, o = {}) => {
    const lo = o.lo ?? 0, hi = o.hi ?? Math.max(...rows.map((r) => r.value));
    const x = (v) => `${(Math.max(0, Math.min(1, (v - lo) / (hi - lo || 1))) * 100).toFixed(2)}%`;
    const box = document.createElement("div");
    box.className = `kgc-hbar ${o.cls || ""}`;
    box.innerHTML = rows.map((r, i) => `<div class="kgc-row ${r.cls || ""}" style="grid-row:${i + 1}" title="${esc(r.title || `${r.label} ${r.display}`)}"${o.focus ? ' tabindex="0"' : ""}>
<span class="kgc-lab">${esc(r.label)}${r.code ? `<code>${esc(r.code)}</code>` : ""}</span>
<span class="kgc-track"><i class="kgc-bar" style="--w:${x(r.value)}"></i></span><b class="kgc-val">${esc(r.display)}</b></div>`).join("")
      + (o.line != null ? `<i class="kgc-line" style="--x:${x(o.line)};grid-row:1 / span ${rows.length}"><span>${esc(o.lineLabel || "")}</span></i>` : "");
    host.append(box);
    const enterBars = () => {
      const step = o.stagger ?? 50;
      box.querySelectorAll(".kgc-row").forEach((row, i) => {
        from(row.querySelector(".kgc-lab"), { opacity: 0, transform: "translateX(-8px)" }, { d: 300, delay: i * step });
        from(row.querySelector(".kgc-bar"), { transform: "scaleX(0)" }, { d: 560, delay: i * step });
        from(row.querySelector(".kgc-val"), { opacity: 0 }, { d: 220, delay: i * step + 360 });
      });
      from(box.querySelector(".kgc-line"), { opacity: 0 }, { d: 300, delay: rows.length * step + 200 });
    };
    return { el: box, enter: enterBars };
  };

  // Scene 3: model comparison on a zoomed F1 axis (B0), all candidates per family (B1), overfit gaps (B2).
  K.models = (host, f) => {
    host.replaceChildren();
    host.classList.add("kgc-host", "kgc-models-host");
    const m = adapt(f)?.models;
    if (!m?.main?.length) return;
    const [lo, hi] = (m.axis || []).map(val);
    const main = m.main.map((r) => ({ ...r, f1: val(r.f1), auc: val(r.auc) })).sort((a, b) => b.f1 - a.f1);
    const top = main.find((r) => r.best) || main[0], lr = main.find((r) => r.id === "lr");
    const g0 = group(host, 0, "kgc-models");
    g0.insertAdjacentHTML("beforeend", `<p class="kgc-axis">검증 F1${m.picked ? " · 모델별 F1 최대 기준" : ""} · ${lo}~${hi} 확대</p>`);
    const bars = K.hbar(g0, main.map((r) => ({
      label: r.label, value: r.f1, display: r.f1.toFixed(4), cls: r === top ? "is-top" : "",
      title: `${r.label} 검증 F1 ${r.f1.toFixed(4)}${Number.isFinite(r.auc) ? ` · ROC-AUC ${r.auc.toFixed(4)}` : ""}`,
    })), { lo, hi, stagger: 120 });
    const base = m.baseline && val(m.baseline.f1);
    g0.insertAdjacentHTML("beforeend", `<p class="kgc-note">${Number.isFinite(base) ? `<span class="kgc-quiet">기준선 ${esc(m.baseline.label)} ${base.toFixed(4)} (확대한 축 밖)</span>` : ""}${top && lr && top !== lr ? `<span>1위와 ${esc(lr.label)} 차이 ${(Number.isFinite(val(m.lead)) ? val(m.lead) : top.f1 - lr.f1).toFixed(4)}</span>` : ""}</p>`);
    if (m.picked) g0.insertAdjacentHTML("beforeend", `<p class="kgc-note"><span class="kgc-quiet">모델별 기준(위부터) ${main.map((r) => r.threshold).join(" · ")}</span></p>`);
    g0.kgcEnter = () => { enter(g0); bars.enter(); };

    const fams = [["mlp", "MLP 구조·규제"], ["boosting", "부스팅 설정"]];
    if (m.variants?.length) {
      const g1 = group(host, 1, "kgc-strip");
      const x = (v) => `${(Math.max(0, Math.min(1, (v - lo) / (hi - lo))) * 100).toFixed(2)}%`;
      g1.innerHTML = (m.picked && m.explore != null ? `<p class="kgc-axis">탐색 단계 · 기준 ${m.explore} 검증 F1</p>` : "") + fams.map(([k, name]) => {
        const vs = m.variants.filter((v) => v.family === k);
        return vs.length ? `<div class="kgc-srow"><span class="kgc-lab">${name} ${vs.length}개</span><span class="kgc-strack">${vs.map((v) =>
          `<i class="kgc-dot${v.best ? " is-top" : ""}" style="--x:${x(val(v.f1))}" title="${esc(v.label)} ${val(v.f1).toFixed(4)}"></i>`).join("")}</span><span></span></div>` : "";
      }).join("");
      g1.kgcEnter = () => {
        enter(g1);
        g1.querySelectorAll(".kgc-dot").forEach((d, i) => from(d, { opacity: 0, transform: "translateY(-18px) scale(.6)" },
          { d: 380, delay: 140 + i * 45, easing: "cubic-bezier(.3,1.4,.5,1)" }));
      };
    }
    if (m.overfit?.rows?.length) {
      const g2 = group(host, 2, "kgc-overfit");
      const line = val(m.overfit.line);
      const rows = m.overfit.rows.map((r) => ({ label: r.label, value: val(r.gap), display: val(r.gap).toFixed(4), cls: val(r.gap) > line ? "is-risk" : "" }));
      g2.insertAdjacentHTML("beforeend", `<p class="kgc-axis">${esc(m.overfit.title || "")} · 팀 기준 ${line}</p>`);
      const ob = K.hbar(g2, rows, { lo: 0, hi: Math.max(line * 1.6, ...rows.map((r) => r.value)), line, lineLabel: `기준 ${line}`, stagger: 60 });
      g2.kgcEnter = () => { enter(g2); ob.enter(); };
    }
  };

  // Sequential ramp for feature value (low dim, high bright) on the dark stage. Ends checked against #0E1513.
  const LOW = [85, 112, 124], HIGH = [166, 245, 216]; // slate #55707C (3.6:1) to mint #A6F5D8 (14.7:1)
  const ramp = (t) => `rgb(${LOW.map((c, i) => Math.round(c + (HIGH[i] - c) * t)).join(",")})`;

  const drawRow = (cv, pts, ext) => {
    const w = cv.clientWidth, h = cv.clientHeight, dpr = devicePixelRatio || 1;
    if (!w || !h) return;
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
    const c = cv.getContext("2d");
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    const mid = w / 2, half = w / 2 - 4, r = 2.1, lim = h / 2 - r, step = r * 1.15;
    c.strokeStyle = "rgba(255,255,255,.14)"; c.beginPath(); c.moveTo(mid, 0); c.lineTo(mid, h); c.stroke();
    // ponytail: greedy dodge in x order, O(n * window); fine for 600 points per row.
    const win = [], dots = [];
    for (const p of pts.map((p) => ({ x: mid + (p[1] / ext) * half, t: p[2] })).sort((a, b) => a.x - b.x)) {
      let dy = 0;
      for (let k = 0; k < 40; k++) {
        dy = k === 0 ? 0 : (k % 2 ? 1 : -1) * Math.ceil(k / 2) * step;
        if (Math.abs(dy) > lim) { dy = Math.max(-lim, Math.min(lim, dy)); break; }
        if (!win.some((q) => p.x - q.x < 2 * r && Math.abs(q.y - dy) < 2 * r)) break;
      }
      win.push({ x: p.x, y: dy });
      while (win.length && p.x - win[0].x > 2 * r) win.shift();
      dots.push({ x: p.x, y: dy, t: p.t });
    }
    for (const d of dots.sort((a, b) => a.t - b.t)) { // high values drawn last so they stay visible
      c.fillStyle = ramp(d.t);
      c.beginPath(); c.arc(d.x, h / 2 + d.y, r, 0, 7); c.fill();
    }
  };

  // Scene 4: 18 gain bars of the selected model (B0), then the tuned model's SHAP beeswarm (B1, D37 switch).
  K.features = (host, f) => {
    host.replaceChildren();
    host.classList.add("kgc-host", "kgc-stack");
    f = adapt(f);
    const g = f?.gain;
    if (!g?.rows?.length) return;
    const rows = g.rows.map((r) => ({ ...r, pct: val(r.pct) }));
    const s = f.shap, hasShap = !!s?.points?.length;
    const g0 = group(host, 0, "kgc-gain", hasShap ? 0 : undefined);
    g0.insertAdjacentHTML("beforeend", `<div class="kgc-hero"><b class="kgc-hero-n">${rows[0].pct.toFixed(1)}%</b><span>${esc(rows[0].label)}<small>${esc(g.model)}${g.trees ? ` · 트리 ${int(g.trees)}개` : ""} · gain 비율</small></span></div>`);
    const bars = K.hbar(g0, rows.map((r, i) => ({ label: r.label, code: r.feature, value: r.pct, // every bar keeps its value; the hero is emphasis
      display: r.display || `${r.pct.toFixed(1)}%`, cls: i === 0 ? "is-top" : "" })),
      { lo: 0, hi: rows[0].pct, stagger: 50, focus: true, cls: "kgc-dense" });
    g0.kgcEnter = () => { enter(g0); bars.enter(); K.countUp(g0.querySelector(".kgc-hero-n"), rows[0].pct, { decimals: 1, suffix: "%", d: 900 }); };
    if (!hasShap) return;

    const feats = s.features.map((x, i) => ({ ...x, i, mean_abs: val(x.mean_abs) })).sort((a, b) => b.mean_abs - a.mean_abs);
    const byF = s.features.map(() => []);
    for (const [, fi, v, sh] of s.points) byF[fi]?.push([v, sh]);
    byF.forEach((ps) => { // feature value -> percentile rank within the feature
      const sorted = ps.map((p) => p[0]).sort((a, b) => a - b), n = sorted.length - 1 || 1;
      ps.forEach((p) => { let lo = 0, hi = sorted.length; while (lo < hi) { const m = (lo + hi) >> 1; if (sorted[m] < p[0]) lo = m + 1; else hi = m; } p.push(lo / n); });
    });
    const ext = Math.max(...s.points.map((p) => Math.abs(p[3]))) || 1;
    const g1 = group(host, 1, "kgc-shap");
    g1.innerHTML = `<p class="kgc-model">${esc(s.model)}<small>검증 ${int(s.n_total)}명 중 ${int(s.n_sample)}명 표본 · 시드 ${esc(val(s.seed))}</small></p>
<div class="kgc-swarm">${feats.map((x) => `<div class="kgc-srow"><span class="kgc-lab" title="${esc(x.feature)}">${esc(x.label)}</span><canvas class="kgc-sc" data-f="${x.i}" aria-hidden="true"></canvas></div>`).join("")}
<div class="kgc-srow kgc-axisrow"><span></span><span class="kgc-ax"><span>남는 쪽</span><span>SHAP 0 · 로그 오즈</span><span>이탈 쪽</span></span></div></div>
<div class="kgc-legend"><span>피처 값 낮음</span><i style="background:linear-gradient(90deg,${ramp(0)},${ramp(1)})"></i><span>높음</span></div>`;
    const draw = () => g1.querySelectorAll(".kgc-sc").forEach((cv) => drawRow(cv, byF[+cv.dataset.f] || [], ext));
    new ResizeObserver(draw).observe(g1.querySelector(".kgc-swarm"));
    g1.kgcEnter = () => {
      draw();
      from(g1.querySelector(".kgc-model"), { opacity: 0 }, { d: 360 });
      g1.querySelectorAll(".kgc-swarm .kgc-srow").forEach((row, i) => from(row, { opacity: 0, transform: "translateX(-10px)" }, { d: 320, delay: 160 + i * 60 }));
      from(g1.querySelector(".kgc-legend"), { opacity: 0 }, { d: 300, delay: 160 + feats.length * 60 });
    };
  };

  return K;
})();

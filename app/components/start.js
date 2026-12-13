export default function ({parentElement: root, data, setTriggerValue}) {
  const box = root.querySelector(".flow");
  if (!box || box.dataset.revision !== data?.revision) return;
  const mounted = root.keepGoStart;
  if (mounted && mounted.box === box) {
    mounted.ask = value => setTriggerValue("ask", value);
    mounted.flow.update(data);
    return mounted.stop;
  }
  if (mounted) {
    mounted.stop();
    flowMemory = mounted.state;
  }

  const app = {box, ask: value => setTriggerValue("ask", value)};
  const hero = root.querySelector(".hero");
  const screens = hero.querySelector(".screens");
  const layer = root.querySelector(".start-layer");
  const home = layer.querySelector(".start-home");
  layer.append(box);
  const heroView = makeHero(root, data);
  app.flow = makeFlow(root, value => app.ask(value));
  app.state = flowMemory;
  app.flow.update(data);
  function updateHeroPill() {
    heroView.setResumable(Boolean(app.state.step || app.state.base || app.state.name.trim()));
  }
  updateHeroPill();

  const listeners = new AbortController();
  const events = {signal: listeners.signal};
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const homePath = location.pathname;
  let expanded = false;
  let returningHome = false;
  let motion;
  let entryFocus = hero.querySelector("[data-open]");
  let lastFocus;

  function release() {
    layer.close();
    if (document.keepGoServiceLayer === layer) {
      delete document.keepGoServiceLayer;
      document.documentElement.removeAttribute("data-keepgo-open");
    }
  }

  function setOpen(open, animate = true) {
    if (expanded === open) return;
    expanded = open;
    const phone = heroView.screenRect();
    if (open) {
      heroView.prepare();
      if (!layer.open) layer.showModal();
      document.keepGoServiceLayer = layer;
      document.documentElement.setAttribute("data-keepgo-open", "");
      const focus = box.querySelector("[data-name]") ||
        (box.contains(lastFocus) ? lastFocus : box.querySelector("[data-focus], .bubble[tabindex]"));
      (focus || box).focus({preventScroll: true});
    }
    app.flow.setOpen(open);

    function finish() {
      motion = null;
      if (!open) {
        heroView.updateClock();
        updateHeroPill();
        release();
        entryFocus.focus({preventScroll: true});
      }
    }
    if (!animate || reduced.matches || !phone.width || !phone.height) {
      motion?.cancel();
      finish();
      return;
    }
    if (motion) {
      motion.onfinish = finish;
      motion.reverse();
      return;
    }
    const scale = Math.max(phone.width / layer.clientWidth, phone.height / layer.clientHeight);
    const cropX = Math.max(0, (layer.clientWidth - phone.width / scale) / 2);
    const cropY = Math.max(0, (layer.clientHeight - phone.height / scale) / 2);
    const x = phone.left - cropX * scale;
    const y = phone.top - cropY * scale;
    const small = {
      transform: `translate(${x}px, ${y}px) scale(${scale})`,
      clipPath: `inset(${cropY}px ${cropX}px round 32px)`
    };
    const full = {transform: "none", clipPath: "inset(0px 0px round 0px)"};
    motion = layer.animate([small, full], {
      duration: 500,
      direction: open ? "normal" : "reverse",
      easing: "cubic-bezier(.2,.8,.2,1)"
    });
    motion.onfinish = finish;
  }

  function requestClose() {
    if (!expanded || returningHome) return;
    if (location.hash === "#start" && history.state?.keepGoEntry) {
      returningHome = true;
      history.back();
      return;
    }
    const url = new URL(location.href);
    url.hash = "";
    history.replaceState(history.state, "", url);
    setOpen(false);
  }

  function followURL() {
    returningHome = false;
    if (location.pathname === homePath) setOpen(location.hash === "#start");
  }

  function click(event) {
    if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const path = event.composedPath();
    if (path.some(node => node.getAttribute?.("data-page") === "why")) {
      const link = document.querySelector('.st-key-site-menu a:is([href="why"], [href$="/why"])');
      if (link) {
        event.preventDefault();
        setOpen(false, false);
        link.click();
      }
      return;
    }
    const entry = path.find(node => node.hasAttribute?.("data-start") ||
      node === screens || node.getAttribute?.("href") === "#start");
    if (!entry || expanded) return;
    event.preventDefault();
    entryFocus = entry.matches("button, a") ? entry : hero.querySelector("[data-open]");
    if (location.hash !== "#start") history.pushState({...history.state, keepGoEntry: true}, "", "#start");
    setOpen(true);
  }

  home.addEventListener("click", requestClose, events);
  layer.addEventListener("cancel", event => {
    if (event.target !== layer) return;
    event.preventDefault();
    requestClose();
  }, events);
  box.addEventListener("focusin", event => { lastFocus = event.target; }, events);
  document.addEventListener("click", click, events);
  window.addEventListener("popstate", followURL, events);
  window.addEventListener("hashchange", followURL, events);

  const url = new URL(location.href);
  if (!document.keepGoStartVisited && performance.getEntriesByType("navigation")[0]?.type === "reload" &&
      url.hash === "#start") {
    url.hash = "";
    history.replaceState({...history.state, keepGoEntry: false}, "", url);
  } else if (url.searchParams.get("view") === "demo") {
    url.searchParams.delete("view");
    url.hash = "start";
    history.replaceState(history.state, "", url);
  }
  document.keepGoStartVisited = true;
  if (url.hash === "#start") setOpen(true, false);

  app.stop = () => {
    if (root.keepGoStart !== app) return;
    delete root.keepGoStart;
    listeners.abort();
    if (motion) {
      motion.onfinish = null;
      motion.cancel();
    }
    if (document.keepGoServiceLayer === layer) release();
    app.flow.stop();
    heroView.stop();
  };
  root.keepGoStart = app;
  return app.stop;
}

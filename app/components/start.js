const startMounts = new WeakMap();
let startVisited = false;

export default function ({parentElement: root, data, setTriggerValue}) {
  const mounted = startMounts.get(root);
  if (mounted) {
    mounted.ask = value => setTriggerValue("ask", value);
    mounted.flow.update(data);
    return mounted.stop;
  }

  const app = {ask: value => setTriggerValue("ask", value)};
  const hero = root.querySelector(".hero");
  const box = root.querySelector(".flow");
  const main = document.querySelector('[data-testid="stMain"]');
  const listeners = new AbortController();
  const events = {signal: listeners.signal};
  let entryFocus = hero.querySelector("[data-open], [data-start]");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const heroView = makeHero(root, data);
  app.flow = makeFlow(root, value => app.ask(value));
  app.flow.update(data);

  const flowTop = () => box.getBoundingClientRect().top - main.getBoundingClientRect().top;
  const offset = section => section === hero ? main.scrollTop : flowTop();
  const viewport = () => [main.clientWidth, main.clientHeight, window.devicePixelRatio].join("/");
  let lastViewport = viewport();
  let reading = hero, navigating = false, resizing = false, idle;
  function settle({type}) {
    if (type === "resize") resizing = true;
    if (type === "scrollend") navigating = false;
    clearTimeout(idle);
    idle = setTimeout(() => {
      if (navigating && "onscrollend" in main) return;
      const size = viewport();
      if (resizing || size !== lastViewport) {
        if (!navigating && main.scrollTop <= 1) reading = hero;
        if (reading && Math.abs(offset(reading)) > .5) reading.scrollIntoView({block: "start", behavior: "instant"});
      } else {
        const top = flowTop();
        reading = top < -1 ? null : top < main.clientHeight / 2 ? box : hero;
      }
      lastViewport = size;
      resizing = navigating = false;
    }, 80);
  }
  // 확대 중에 생긴 스크롤은 창과 확대 비율이 자리 잡은 뒤에 구분해요.
  main.addEventListener("scroll", settle, events);
  main.addEventListener("scrollend", settle, events);
  window.addEventListener("resize", settle, events);
  window.visualViewport?.addEventListener("resize", settle, events);
  function scrollSection(section, smooth) {
    reading = section;
    navigating = smooth && !reduce.matches && Math.abs(offset(section)) > 1;
    section.scrollIntoView({block: "start", behavior: navigating ? "smooth" : "instant"});
  }
  function showFlow(smooth) {
    scrollSection(box, smooth);
    (box.querySelector(".bubble[tabindex], [data-focus]") || box).focus({preventScroll: true});
  }
  function click(event) {
    if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const path = event.composedPath();
    if (path.some(node => node.getAttribute?.("data-page") === "why")) {
      const link = document.querySelector('.st-key-site-menu a:is([href="why"], [href$="/why"])');
      if (link) {
        event.preventDefault();
        link.click();
      }
      return;
    }
    const entry = path.find(node =>
      node.hasAttribute?.("data-start") || node.getAttribute?.("href") === "#start");
    if (!entry) return;
    event.preventDefault();
    const active = hero.getRootNode().activeElement;
    if (hero.contains(active) && active.tabIndex >= 0) entryFocus = active;
    if (entry.hasAttribute("data-start")) app.flow.restart();
    if (location.hash !== "#start") history.pushState(history.state, "", "#start");
    showFlow(true);
  }
  const homePath = location.pathname;
  function pop() {
    if (location.pathname !== homePath) return;
    if (location.hash === "#start") showFlow(true);
    else {
      scrollSection(hero, true);
      entryFocus?.focus({preventScroll: true});
    }
  }
  document.addEventListener("click", click, events);
  window.addEventListener("popstate", pop, events);

  const url = new URL(location.href);
  let frame;
  const reload = !startVisited && performance.getEntriesByType("navigation")[0]?.type === "reload";
  startVisited = true;
  if (url.searchParams.get("view") === "demo") {
    url.searchParams.delete("view");
    url.hash = "start";
    history.replaceState(history.state, "", url);
    frame = requestAnimationFrame(() => showFlow(false));
  } else if (url.hash === "#start") {
    if (reload) {
      url.hash = "";
      history.replaceState(history.state, "", url);
      frame = requestAnimationFrame(() => scrollSection(hero, false));
    } else frame = requestAnimationFrame(() => showFlow(false));
  }

  app.stop = () => {
    cancelAnimationFrame(frame);
    clearTimeout(idle);
    listeners.abort();
    app.flow.stop();
    heroView.stop();
    startMounts.delete(root);
  };
  startMounts.set(root, app);
  return app.stop;
}

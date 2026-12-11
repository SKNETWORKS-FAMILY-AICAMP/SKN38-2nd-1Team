const FLOW_TEXT = {
  hello: "안녕하세요! 저는 킵고예요.",
  questions: ["지난 일주일, 언제 연습했어요?", "10문제를 풀면 몇 개쯤 맞혀요?", "연습하는 날엔 하루에 몇 번 해요?"],
  weekdays: "일월화수목금토",
  today: "오늘",
  yesterday: "어제",
  weekday: letter => letter + "요일",
  date: day => `${day.getMonth() + 1}월 ${day.getDate()}일`,
  ago: days => `${days}일 전`,
  none: "모두 쉬었어요",
  bands: ["6개 이하예요", "7개에서 8개쯤이에요", "9개쯤이에요", "거의 다 맞혀요"],
  countValues: [1, 2, 3, 5],
  counts: ["하루 1번", "하루 2번", "하루 3번", "하루 4번 이상"],
  pace: ["가볍게", "꾸준히", "열심히", "푹 빠져서"],
  goalValues: [1, 3, 5, 7],
  goalNames: ["내일 하루", "3일 연속", "5일 연속", "7일 연속"],
  goalPace: ["가볍게", "좋아요", "대단해요", "최고예요"],

  next: "계속하기",
  back: "이전으로",
  forecast: "앞으로 4일 보기",
  edit: "답 고치기",
  retry: "다시 계산하기",
  restart: "처음부터 다시 하기",
  restartChip: "오늘 다시 시작한다면",
  why: "이유 보기",
  weekButton: "일주일 보기",
  compareButton: "비교 보기",
  goal: "목표 정하기",
  goalDone: "해 볼게요",
  evidence: "어떻게 알았어요?",
  details: "판단 근거 자세히 보기",

  progress: "질문 진행률",
  week: "지난 일주일의 연습 기록",
  practiced: "연습했어요",
  missed: "쉬었어요",
  assumedToday: "오늘 다시 시작한다고 가정해요",
  tomorrowDay: "내일",
  leapEnd: "앞으로 4일은 어떨까요?",
  loading: "계산하고 있어요",
  mission: n => `학습자 ${n.toLocaleString("ko-KR")}명의 기록으로 만든 모델이 앞으로 4일을 보고 있어요.`,
  slow: "조금 더 걸려요.",
  failed: "계산하지 못했어요.",
  failedNote: "답은 그대로 있어요.",
  definition: "4일 동안 연습 기록이 없으면 멈춘 걸로 봐요.",
  higher: "▲ 높였어요",
  lower: "▼ 낮췄어요",
  todayHint: "오늘 연습하면 다시 계산해 보세요.",
  whatIf: "모델이 다시 계산한 값이에요. 효과를 약속하지는 않아요.",
  goalQuestion: "며칠 이어 가 볼까요?",
  unknown: "?",
  boundary: threshold => "위험 기준 " + pct1(threshold).replace(/\.0%$/, "%"),

  dayFinding: "연습한 날이 많을수록 덜 멈췄어요.",
  dayTitle: "연습한 날 수에 따라 실제로 멈춘 비율이에요.",
  cohort: n => `학습자 ${n.toLocaleString("ko-KR")}명 기준`,
  signalFinding: "저는 이 신호들을 가장 크게 봐요.",
  signalTitle: "막대가 길수록 예측에 크게 작용했어요.",
  testFinding: n => `멈춘 학습자 10명 중 ${n}명을 찾았어요.`,
  testTitle: "시험 학습자의 전체 기록으로 예측한 결과예요.",
  stopped: n => `실제로 멈춘 ${n.toLocaleString("ko-KR")}명 중 찾은 비율`,
  flagged: n => `위험하다고 본 ${n.toLocaleString("ko-KR")}명 중 실제로 멈춘 비율`,
  found: n => `두 막대에서 찾은 학습자는 같은 ${n.toLocaleString("ko-KR")}명이에요.`
};

const pct1 = (() => {
  const format = new Intl.NumberFormat("ko-KR", {
    style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1
  });
  return probability => format.format(probability);
})();

const flowSay = (() => {
  const c = FLOW_TEXT;
  const bandReplies = [
    "괜찮아요. 틀리면서 느는 거예요.", "좋아요. 절반을 훌쩍 넘네요!",
    "오, 꽤 정확하네요!", "와, 거의 만점이네요!"
  ];
  const countReplies = [
    "하루 한 번, 부담 없어서 좋아요.", "하루 두 번, 좋은 리듬이에요.",
    "하루 세 번, 열심이네요!", "네 번이 넘어요? 정말 푹 빠졌네요!"
  ];
  const accuracyLines = [
    "10문제 중 6개 이하로 맞혔어요.", "10문제 중 7개에서 8개쯤 맞혔어요.",
    "10문제 중 9개쯤 맞혔어요.", "문제는 거의 다 맞혔어요."
  ];
  const observedGroups = ["하루", "2일", "3일", "4~5일", "6일 이상"];
  const noRest = ["내일도 쉬면 4일 연속 쉬게 돼요.", "그러면 멈춘 걸로 봐요."];

  function restarting(s) {
    return s.restart === true || s.none === true || (s.slots.length > 0 && s.slots.every(k => k >= 4));
  }

  function restsAgain(s) {
    return !restarting(s) && !s.slots.includes(0);
  }

  function tenths(probability) {
    return Math.round(Number.parseFloat(pct1(probability)) * 10);
  }

  function verdict(probability, threshold) {
    const mark = c.boundary(threshold);
    const distance = tenths(probability) - tenths(threshold);
    if (distance === 0) return mark + "에 닿았어요";
    return mark + (distance > 0 ? "보다 높아요" : "보다 낮아요");
  }

  function days(s) {
    if (restarting(s)) return "괜찮아요. 오늘 다시 시작하면\n어떨지 같이 봐요.";
    const n = s.slots.length;
    if (n === 0) return c.questions[0] + "\n모두 골라 주세요.";
    if (n === 7) return "일주일 내내요?\n정말 꾸준하네요!";
    if (n > 1) return `일주일에 ${n}일이군요.\n잘 적어 둘게요.`;
    const k = s.slots[0];
    let day = k === 0 ? c.today : c.yesterday;
    if (k > 1) {
      const name = s.dayName(k);
      day = (/^[일월화수목금토]요일$/.test(name) ? name : c.ago(k)) + "에";
    }
    return day + " 했군요!\n다른 날도 있어요?";
  }

  function habit(s) {
    if (restarting(s)) {
      return ["<b>최근 4일은 쉬었네요.</b>", "저는 4일 안에 연습한 기록으로 계산해요.", "그래서 오늘 다시 시작한다면 어떨지 볼게요."];
    }
    const n = s.slots.length;
    let run = 0;
    while (s.slots.includes(run)) run++;
    const newest = Math.min(...s.slots);
    let first;
    if (n === 7) first = "하루도 쉬지 않았네요.";
    else if (run >= 2) first = `${run}일째 이어 가고 있네요.`;
    else if (run === 1) first = n === 1 ? "오늘 연습했네요." : "오늘 다시 연습했네요.";
    else first = newest === 1 ? "어제까지 연습했네요." : `${newest}일째 쉬고 있네요.`;

    const times = s.per_day === 5 ? "4번 이상" : `${s.per_day}번`;
    let summary;
    if (n === 1) summary = `일주일 중 하루, ${times} 연습했고`;
    else {
      const week = n === 7 ? "일주일 내내" : `일주일 중 ${n}일`;
      summary = `${week}, 하루 ${times}${s.per_day === 5 ? "" : "씩"} 연습했고`;
    }
    return [`<b>${first}</b>`, summary, accuracyLines[s.band]];
  }

  function result(s, r, showTomorrow = false) {
    const comparing = showTomorrow && r.rest != null;
    const tomorrow = restsAgain(s) ? "내일도 쉬면" : "내일 쉬면";
    let label = restarting(s) ? "오늘 다시 시작하면, 4일 안에 멈출 확률" : "오늘 밤부터 4일 안에 멈출 확률";
    let card = ["내일 하루 쉬면 어떻게 될까요?", ""];
    if (r.rest == null) card = [...noRest];
    else if (restsAgain(s)) card = ["오늘은 쉰 날로 계산했어요.", "내일도 쉬면 어떻게 될까요?"];
    if (comparing) {
      label = tomorrow + ", 4일 안에 멈출 확률";
      const comparison = tomorrowCard(s, r);
      card = [comparison.title, comparison.note];
    }
    return {
      label, verdict: verdict(comparing ? r.rest : r.prob, r.threshold), card, left: c.why,
      right: comparing || r.rest == null ? c.goal : tomorrow + "?"
    };
  }

  function reasons(s, r, meta) {
    const strongest = [...r.reasons].sort((a, b) => Math.abs(b.shap) - Math.abs(a.shap)).slice(0, 3);
    const max = Math.abs(strongest[0]?.shap ?? 0);
    const rows = strongest.map(({text, up, shap}) => ({text, up, size: max ? Math.abs(shap) / max : 0}));
    const restart = restarting(s);
    const note = `모델은 ${pct1(meta.base_prob)}에서 시작해요. 막대가 길수록 확률을 더 많이 바꿨어요.`;
    const modeledDays = s.slots.length + (restart && !s.slots.includes(0) ? 1 : 0);
    const group = modeledDays <= 3 ? modeledDays - 1 : modeledDays <= 5 ? 3 : 4;
    const observed = `실제로 ${observedGroups[group]} 연습한 학습자는 ${pct1(meta.active_rates[group])}가 멈췄어요.`;
    return {title: `${restart ? "" : "지금 "}${pct1(r.prob)}가 나온 이유예요.`, note, rows, observed};
  }

  function tomorrowCard(s, r) {
    if (r.rest == null) return {title: noRest[0], bars: [], note: noRest[1]};
    const again = restsAgain(s);
    const subject = again ? "내일도 쉬면" : "내일 쉬면";
    const now = tenths(r.prob), later = tenths(r.rest), threshold = tenths(r.threshold);
    const change = later - now;
    let title;
    if (now < threshold && later >= threshold) {
      title = (again ? subject : "내일 하루 쉬면") + (later === threshold ? " 위험 기준에 닿아요" : " 위험 기준을 넘어요");
    } else if (change === 0) {
      title = subject + " 지금과 확률이 같아요";
    } else {
      title = `${subject} ${(Math.abs(change) / 10).toFixed(1)}%포인트 ${change > 0 ? "올라가요" : "내려가요"}`;
    }
    const bars = [{label: restarting(s) ? "오늘 시작하면" : "지금", prob: r.prob}, {label: subject, prob: r.rest}];
    return {title, bars, note: again ? c.todayHint : ""};
  }

  function goal(s, r, days) {
    if (days == null) return [c.goalQuestion, "목표를 하나 골라 봐요."];
    const prediction = r.goals.find(row => row.days === days)?.prob;
    if (prediction == null) return ["이 목표는 계산할 수 없어요.", "다른 목표를 골라 주세요."];
    const now = pct1(r.prob);
    if (tenths(r.prob) - tenths(prediction) < 10) return [`지금도 <b>${now}</b>예요.`, "이대로만 이어 가요."];
    const restart = restarting(s);
    let first;
    if (restart) first = days === 1 ? "오늘 시작해 내일도 연습하면" : `오늘 시작해 내일부터 ${days}일 이어 가면`;
    else first = days === 1 ? "내일 하루만 연습해도" : `내일부터 ${days}일 이어 가면`;
    return [first, `<b>${restart ? "" : "지금 "}${now}에서 ${pct1(prediction)}로</b> 내려가요.`];
  }

  function end(s, days) {
    if (restarting(s)) return ["좋아요! 오늘부터 시작해요.", "첫 연습은 오늘이에요."];
    return [days === 1 ? "좋아요! 내일 하루예요." : `좋아요! 내일부터 ${days}일이에요.`, "첫 연습은 내일이에요."];
  }

  return {
    days, band: i => bandReplies[i] ?? c.questions[1],
    count: n => countReplies[c.countValues.indexOf(n)] ?? c.questions[2],
    habit, result, reasons, tomorrow: tomorrowCard, goal, end
  };
})();

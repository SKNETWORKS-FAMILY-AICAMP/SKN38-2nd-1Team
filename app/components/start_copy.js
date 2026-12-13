const FLOW_TEXT = {
  tierNext: "내 알림 단계 보기",
  tierSpeech: (name, tier) => `${name ? name + "님은 지금" : "지금은"} '${tier}' 단계예요.`,
  nameQuestion: "뭐라고 불러 드릴까요?",
  namePlaceholder: "이름이나 별명 (10자까지)",
  namePrivacy: "이름은 이 브라우저에만 저장돼요",
  skipName: "건너뛰기",
  questions: ["지난 일주일, 언제 연습했어요?", "10문제를 풀면 몇 개쯤 맞혀요?", "연습하는 날엔 하루에 몇 번 해요?"],
  weekdays: "일월화수목금토",
  today: "오늘",
  my: "마이",
  serviceNav: "서비스 메뉴",
  brand: "킵고",
  railWhy: "킵고는 어떻게 알았을까요?",
  railCohort: n => `${n.toLocaleString("ko-KR")}명의 기록으로 위험한 날을 찾아요`,
  railMore: "알아보기",
  nextReminder: "다음 알림",
  dailyGoals: "오늘의 목표",
  practiceOnce: "오늘 한 번 연습하기",
  answerQuestions: n => `${n}문제 풀기`,
  wordQuestions: n => `단어 ${n}문제`,
  practiceThisWeek: goal => `이번 주 ${goal}일 연습하기`,
  streakStatus: days => days ? `${days}일 연속으로 연습했어요.` : "아직 연속 연습이 없어요.",
  weekStatus: days => days ? `이번 주에 ${days}일 연습했어요.` : "이번 주에는 아직 연습하지 않았어요.",
  widgetAlarm: {
    off: {value: "꺼짐", label: "저녁 알림이 꺼져 있어요."},
    none: {value: "없음", label: "예정된 알림이 없어요."},
    scheduled: (when, time) => ({value: time, label: `${when}에 알려 드릴게요.`})
  },
  noReminder: "예정된 알림이 없어요",
  todayInsight: "오늘의 학습 상태",
  streak: days => `연속 ${days}일`,
  noEstimate: "예측 범위 밖이에요",
  riskPercent: risk => Number.isFinite(risk) ? `${risk.toFixed(1)}%` : FLOW_TEXT.noEstimate,
  riskLabel: ({risk, send}, threshold) => !Number.isFinite(risk) ? FLOW_TEXT.noEstimate : `학습 중단 위험도 · 기준 ${FLOW_TEXT.riskPercent(threshold)}` +
    (send === false && risk === threshold ? " · 기준에 조금 못 미쳐요" : ""),
  goalProgress: (done, goal) => `${done}/${goal}일`,
  goalCount: (done, goal) => `목표 ${goal}일 · 연습 ${done}일`,
  alarmStatus: ({day: {alarm, next}, data, reminderOffset = 0}, scheduled = label => label,
                {off = "알림 꺼짐", none = FLOW_TEXT.noReminder} = {}) => {
    if (!alarm?.on) return off;
    const due = next?.send ? reminderOffset : data.alarm?.days;
    if (due == null || due < reminderOffset || (due === reminderOffset && next?.send === false)) return none;
    const time = SV_ALARM.times.find(([value]) => value === alarm.time)?.[1] ?? alarm.time;
    const remaining = due - reminderOffset;
    const weekday = FLOW_TEXT.weekdays[(data.today.today_index + due + 1) % 7] + "요일";
    const day = remaining === 0 ? "오늘" : remaining === 1 ? "내일" : weekday;
    const when = `${day} ${time}`;
    return scheduled(when, remaining === 0 ? time : when);
  },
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
  goalNames: ["주 1일", "주 3일", "주 5일", "주 7일"],
  goalPace: ["가볍게", "좋아요", "대단해요", "최고예요"],

  next: "계속하기",
  back: "이전으로",
  forecast: "앞으로 4일 보기",
  edit: "답 고치기",
  retry: "다시 계산하기",
  restart: "처음부터 다시 하기",
  restartChip: "오늘 다시 시작한다면",
  why: "위험도 이유 보기",
  weekButton: "일주일 보기",
  compareButton: "비교 보기",
  goal: "목표 정하기",
  goalDone: "해 볼게요",
  serviceUnavailable: "오늘의 연습 정보를 불러오지 못했어요.",
  details: "판단 근거 자세히 보기",

  progress: "질문 진행률",
  week: "지난 일주일의 연습 기록",
  weekCompleted: "학습 완료",
  weekSkipped: "학습하지 않음",
  weekAssumed: "학습 가정",
  practiced: "연습했어요",
  missed: "쉬었어요",
  noPractice: "연습 기록이 없어요",
  assumedToday: "오늘 다시 시작한다고 가정해요",
  tomorrowDay: "내일",
  leapEnd: "앞으로 4일은 어떨까요?",
  loading: "계산하고 있어요",
  mission: n => `학습자 ${n.toLocaleString("ko-KR")}명의 기록으로 만든 모델이 앞으로 4일을 보고 있어요.`,
  slow: "조금 더 걸려요.",
  failed: "계산하지 못했어요.",
  failedNote: "답은 그대로 있어요.",
  definition: "4일 동안 연습 기록이 없으면 멈춘 걸로 봐요.",
  reasonTitle: "최근 연습 기록에서 이런 점을 살펴봤어요.",
  goalSelected: days => `이번 주에는 ${days}일 연습해요.`,
  higher: "위험도를 높였어요",
  lower: "위험도를 낮췄어요",
  goalQuestion: "이번 주에는 며칠 연습할까요?",
  unknown: "?",

  dayFinding: "연습한 날이 많을수록 덜 멈췄어요.",
  dayTitle: "연습한 날 수에 따라 실제로 멈춘 비율이에요.",
  cohort: n => `학습자 ${n.toLocaleString("ko-KR")}명 기준`,
  signalFinding: "저는 이 신호들을 가장 크게 봐요.",
  signalTitle: "각 항목이 판단에 기여한 비중이에요.",
  testFinding: n => `멈춘 학습자 10명 중 ${n}명을 찾았어요.`,
  testTitle: "시험 학습자의 전체 기록으로 예측한 결과예요.",
  stopped: n => `실제로 멈춘 ${n.toLocaleString("ko-KR")}명 중 찾은 비율`,
  flagged: n => `위험하다고 본 ${n.toLocaleString("ko-KR")}명 중 실제로 멈춘 비율`,
  found: n => `두 항목에서 찾은 학습자는 같은 ${n.toLocaleString("ko-KR")}명이에요.`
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
  const noRest = ["내일도 쉬면 4일 연속 쉬게 돼요.", "그러면 멈춘 걸로 봐요."];

  function restarting(s) {
    return s.restart === true || s.none === true || (s.slots.length > 0 && s.slots.every(k => k >= 4));
  }

  function restsAgain(s) {
    return !restarting(s) && !s.slots.includes(0);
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
    const high = comparing ? r.rest >= r.threshold : (r.risk ?? r.prob >= r.threshold);
    const title = high ? "짧게라도 한 번 연습해 볼까요?" : "지금처럼 연습을 이어 가요.";
    let card;
    if (comparing) {
      const change = r.rest > r.prob ? "높아져요." : r.rest < r.prob ? "낮아져요." : "같아요.";
      card = `${tomorrow} 멈출 위험도가 ${change}`;
    } else if (r.rest == null) card = noRest;
    else card = restarting(s) ? "오늘 다시 학습한다면?" : "지난 일주일의 연습 기록이에요.";
    const riskLabel = comparing || restarting(s) ? "예상 학습 중단 위험도" : "학습 중단 위험도";
    return {title, card, riskLabel, right: comparing || r.rest == null ? c.goal : tomorrow + "?"};
  }

  return {
    days, band: i => bandReplies[i] ?? c.questions[1],
    count: n => countReplies[c.countValues.indexOf(n)] ?? c.questions[2],
    habit, result
  };
})();

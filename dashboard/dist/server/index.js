const EXPECTED_SECRETS = [
  "ANTHROPIC_API_KEY",
  "GEMINI_API_KEY",
  "IG_ACCESS_TOKEN",
  "IG_USER_ID",
  "TELEGRAM_BOT_TOKEN",
  "TELEGRAM_CHAT_ID",
  "GH_PAT",
];

const DEFAULT_CONFIG = {
  series: {
    name: "랩찌의 연구실 생존기",
    handle: "@entopy_ai",
    audience: "한국 대학생·대학원생·주니어 개발자",
    tone: "친한 선배가 알려주듯 가볍고 위트 있게. 정보는 정확하고 바로 써먹을 수 있게. 과장·낚시성 표현 금지. 대사는 짧고 구어체로.",
  },
  models: {
    writer: "claude-opus-5-5",
    writer_effort: "high",
    checker_effort: "medium",
    image: "gemini-3.1-flash-image",
  },
  characters: [
    {
      name: "랩찌",
      role: "주인공. 컴공 석사 2년차 대학원생 햄스터. 귀찮아하지만 결국 다 알려줌.",
      look: "a round, chubby white hamster with big round black-rimmed glasses, small pink cheeks and short stubby arms, wearing an oversized navy blue hoodie",
    },
    {
      name: "토토",
      role: "학부 3학년 후배 토끼. 질문이 많고 에너지가 넘침.",
      look: "a small energetic light-brown rabbit with long upright ears, wearing a mint green t-shirt and a little yellow backpack",
    },
    {
      name: "교수님",
      role: "지도교수 부엉이. 무심한 듯 따뜻함. 가끔만 등장.",
      look: "a tall grey owl with half-moon reading glasses and a small red bowtie, wearing a brown knit vest",
    },
  ],
  style: "Korean Instagram webtoon (instatoon) illustration. Clean thick black outlines, flat pastel colors, soft cel shading, cute chibi proportions, simple uncluttered background, warm friendly mood, consistent character design. Absolutely NO text, letters, numbers, speech bubbles, captions, signatures or logos anywhere in the image. Screens, papers and books show only abstract lines, shapes, icons or charts, never readable text.",
  categories: {
    mon: { kind: "info", name: "대학원 생존기", guide: "연구실 생활, 논문 읽기/쓰기, 교수님 미팅, 학회, 연구 노트 등 대학원생이 바로 써먹을 팁" },
    tue: { kind: "info", name: "개발 꿀팁", guide: "git, 터미널, VS Code, 파이썬, 디버깅 등 과제·실무에 바로 쓰는 팁. 명령어는 정확하게" },
    wed: { kind: "daily", name: "연구실 일상", guide: "랩찌·토토·교수님의 연구실 에피소드. 실험 망함, 랩미팅 전날, 야식, 서버 터짐, 논문 리젝 같은 대학원 현실 공감" },
    thu: [
      { kind: "info", name: "취업·인턴", guide: "인턴/채용 시즌 정보, 코딩테스트, 포트폴리오, 면접 준비. 날짜·마감은 공식 출처로 확인된 것만" },
      { kind: "info", name: "IT 뉴스 해설", guide: "최근 1~2주 안의 IT/AI 업계 소식 하나를 대학생 눈높이로 해설. 반드시 웹 검색으로 사실과 날짜 확인" },
    ],
    fri: { kind: "info", name: "AI·생산성 툴", guide: "공부·연구·개발에 쓸 수 있는 AI/생산성 도구 활용법. 무료/유료 여부를 정확히" },
    sat: { kind: "info", name: "CS 개념 한 입", guide: "HTTP, 인덱스, 캐시, 트랜스포머 같은 CS/AI 개념 하나를 일상 비유로 쉽게 설명" },
    sun: { kind: "daily", name: "캠퍼스 일상", guide: "시험기간, 과제 마감, 수강신청, 학식, 조별과제, 방학 계획 등 지금 시기 대학생 일상 공감" },
  },
  rules: [
    "실존 인물(교수, 연예인, 정치인 등)을 캐릭터로 등장시키거나 실명으로 묘사하지 않는다",
    "정치·종교·혐오·사건사고·의료 조언 소재는 다루지 않는다",
    "확인되지 않은 날짜·숫자·마감일·가격은 쓰지 않는다",
    "특정 회사·제품·학교를 비하하지 않는다",
    "최근 다룬 소재와 겹치지 않게 한다",
  ],
  layout: {
    panels: 4,
    background: "#FFF8EE",
    accent: "#2B3A67",
    highlight: "#FFC94D",
    text: "#222222",
    fonts: { bold: "", regular: "" },
  },
  caption: {
    footer: "매일 저녁, 랩찌가 대학원·IT 꿀정보 들고 와요 🐹\n저장해두고 필요할 때 꺼내보세요!\n※ 이 툰은 AI 도구로 그림과 글을 만들었어요",
    base_hashtags: ["인스타툰", "정보툰", "대학원생", "대학생", "개발자", "IT정보", "공부자극"],
  },
  quality: { check_images: true, max_image_attempts: 3 },
  telegram: { approval: true, timeout_minutes: 180, on_timeout: "skip" },
  instagram: { api_version: "v25.0", raw_base_url: "" },
};

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
    },
  });
}

function isGithubReady(env) {
  return Boolean(env.GITHUB_OWNER && env.GITHUB_REPO && env.GITHUB_TOKEN);
}

function githubHeaders(env) {
  return {
    accept: "application/vnd.github+json",
    authorization: "Bearer " + env.GITHUB_TOKEN,
    "x-github-api-version": "2022-11-28",
    "user-agent": "instatoon-studio",
  };
}

async function github(env, path, init = {}) {
  const response = await fetch("https://api.github.com" + path, {
    ...init,
    headers: { ...githubHeaders(env), ...(init.headers || {}) },
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error("GitHub API " + response.status + ": " + body.slice(0, 280));
  }
  if (response.status === 204) return null;
  return response.json();
}

function decodeBase64(value) {
  const binary = atob(value.replace(/\s/g, ""));
  const bytes = Uint8Array.from(binary, (char) => char.charCodeAt(0));
  return new TextDecoder().decode(bytes);
}

function encodeBase64(value) {
  const bytes = new TextEncoder().encode(value);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  }
  return btoa(binary);
}

async function getConfig(env) {
  if (!isGithubReady(env)) {
    return json({ mode: "demo", config: DEFAULT_CONFIG, sha: null });
  }
  const branch = env.GITHUB_BRANCH || "main";
  const item = await github(
    env,
    "/repos/" + encodeURIComponent(env.GITHUB_OWNER) + "/" + encodeURIComponent(env.GITHUB_REPO) +
      "/contents/config.yaml?ref=" + encodeURIComponent(branch),
  );
  return json({ mode: "github", yaml: decodeBase64(item.content), sha: item.sha, branch });
}

async function putConfig(request, env) {
  const body = await request.json();
  if (!isGithubReady(env)) return json({ mode: "demo", saved: true });
  if (typeof body.yaml !== "string" || body.yaml.length < 80 || body.yaml.length > 80000) {
    return json({ error: "설정 파일 크기가 올바르지 않습니다." }, 400);
  }
  if (!body.yaml.includes("series:") || !body.yaml.includes("categories:")) {
    return json({ error: "필수 설정(series, categories)이 없습니다." }, 400);
  }
  const branch = env.GITHUB_BRANCH || "main";
  const result = await github(
    env,
    "/repos/" + encodeURIComponent(env.GITHUB_OWNER) + "/" + encodeURIComponent(env.GITHUB_REPO) + "/contents/config.yaml",
    {
      method: "PUT",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        message: "config: update from instatoon studio",
        content: encodeBase64(body.yaml),
        sha: body.sha,
        branch,
      }),
    },
  );
  return json({ mode: "github", saved: true, sha: result.content.sha });
}

async function getStatus(env) {
  if (!isGithubReady(env)) {
    return json({
      mode: "demo",
      repository: null,
      secrets: EXPECTED_SECRETS.map((name) => ({ name, connected: false })),
      runs: [],
    });
  }
  const base = "/repos/" + encodeURIComponent(env.GITHUB_OWNER) + "/" + encodeURIComponent(env.GITHUB_REPO);
  let secretNames = [];
  try {
    const secretResult = await github(env, base + "/actions/secrets?per_page=100");
    secretNames = (secretResult.secrets || []).map((item) => item.name);
  } catch (_) {
    secretNames = [];
  }
  let runs = [];
  try {
    const runResult = await github(env, base + "/actions/workflows/daily.yml/runs?per_page=8");
    runs = (runResult.workflow_runs || []).map((run) => ({
      id: run.id,
      status: run.status,
      conclusion: run.conclusion,
      event: run.event,
      created_at: run.created_at,
      updated_at: run.updated_at,
      html_url: run.html_url,
      display_title: run.display_title,
    }));
  } catch (_) {
    runs = [];
  }
  return json({
    mode: "github",
    repository: env.GITHUB_OWNER + "/" + env.GITHUB_REPO,
    secrets: EXPECTED_SECRETS.map((name) => ({ name, connected: secretNames.includes(name) })),
    runs,
  });
}

async function dispatchGenerate(request, env) {
  if (!isGithubReady(env)) return json({ error: "GitHub 저장소를 먼저 연결해 주세요." }, 409);
  const body = await request.json().catch(() => ({}));
  const branch = env.GITHUB_BRANCH || "main";
  await github(
    env,
    "/repos/" + encodeURIComponent(env.GITHUB_OWNER) + "/" + encodeURIComponent(env.GITHUB_REPO) +
      "/actions/workflows/daily.yml/dispatches",
    {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ ref: branch, inputs: { date: body.date || "" } }),
    },
  );
  return json({ started: true });
}

function page() {
  return `<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#202b52">
  <title>인스타툰 스튜디오</title>
  <script src="https://cdn.jsdelivr.net/npm/js-yaml@4.1.0/dist/js-yaml.min.js"></script>
  <style>
    :root{--navy:#202b52;--navy2:#2d3a68;--cream:#fff9f0;--paper:#fffdf9;--yellow:#ffc94d;--mint:#a9dfcf;--pink:#f4b7c8;--ink:#202230;--muted:#73778b;--line:#e7e3dc;--ok:#2f8f6f;--bad:#c65555;--shadow:0 18px 50px rgba(32,43,82,.09)}
    *{box-sizing:border-box}html{font-size:16px}body{margin:0;background:var(--cream);color:var(--ink);font-family:ui-rounded,"Apple SD Gothic Neo","Noto Sans KR",system-ui,sans-serif;line-height:1.55}
    button,input,textarea,select{font:inherit}button{cursor:pointer}a{color:inherit}.shell{min-height:100vh;display:grid;grid-template-columns:244px minmax(0,1fr)}
    .sidebar{background:var(--navy);color:white;padding:28px 20px;position:sticky;top:0;height:100vh;display:flex;flex-direction:column;z-index:20}.brand{display:flex;gap:12px;align-items:center;padding:2px 8px 28px}.brand-mark{width:46px;height:46px;border-radius:16px;background:var(--yellow);display:grid;place-items:center;color:var(--navy);font-size:26px;box-shadow:inset 0 -4px 0 rgba(0,0,0,.08)}.brand strong{display:block;font-size:17px}.brand small{display:block;color:#cbd1e6;margin-top:2px}
    nav{display:grid;gap:6px}.nav-btn{border:0;background:transparent;color:#dce0ef;text-align:left;padding:12px 14px;border-radius:13px;font-weight:700;display:flex;gap:11px;align-items:center}.nav-btn:hover,.nav-btn.active{background:rgba(255,255,255,.12);color:white}.nav-btn span:first-child{width:22px;text-align:center}.side-foot{margin-top:auto;padding:16px 10px 4px;color:#cbd1e6;font-size:13px}.side-foot .tiny{opacity:.75;margin-top:8px}
    main{min-width:0;padding:28px 34px 64px}.topbar{display:flex;align-items:center;gap:16px;margin-bottom:28px}.topbar h1{margin:0;font-size:27px;letter-spacing:-.04em}.topbar p{margin:4px 0 0;color:var(--muted)}.top-actions{margin-left:auto;display:flex;gap:10px;align-items:center}.pill{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line);background:white;padding:8px 12px;border-radius:999px;font-size:13px;font-weight:700}.dot{width:8px;height:8px;border-radius:50%;background:var(--ok)}.dot.demo{background:#d49b2f}
    .btn{border:0;border-radius:12px;padding:11px 16px;font-weight:800;background:var(--navy);color:white;box-shadow:0 5px 0 #111a38;transition:.15s transform,.15s box-shadow}.btn:hover{transform:translateY(-1px)}.btn:active{transform:translateY(3px);box-shadow:0 2px 0 #111a38}.btn.secondary{background:white;color:var(--navy);border:1px solid var(--line);box-shadow:none}.btn.danger{background:#fff0f0;color:#a84343;border:1px solid #f0cece;box-shadow:none}.btn.small{padding:8px 11px;font-size:13px;box-shadow:none}
    .page{display:none}.page.active{display:block}.grid{display:grid;gap:18px}.grid.stats{grid-template-columns:repeat(4,minmax(0,1fr))}.card{background:var(--paper);border:1px solid var(--line);border-radius:20px;padding:22px;box-shadow:var(--shadow)}.stat{min-height:142px;position:relative;overflow:hidden}.stat .eyebrow{color:var(--muted);font-size:13px;font-weight:800}.stat .big{font-size:28px;font-weight:900;margin-top:8px;letter-spacing:-.04em}.stat .sub{color:var(--muted);font-size:13px;margin-top:8px}.stat::after{content:"";position:absolute;width:72px;height:72px;border-radius:50%;right:-22px;bottom:-20px;background:var(--mint);opacity:.45}.stat.yellow::after{background:var(--yellow)}.stat.pink::after{background:var(--pink)}
    .split{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(280px,.65fr);gap:18px;margin-top:18px}.card-head{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:18px}.card-head h2,.card-head h3{margin:0;letter-spacing:-.035em}.card-head h2{font-size:20px}.muted{color:var(--muted)}
    .schedule{display:flex;gap:16px;align-items:center;background:#f1f5ff;border:1px solid #dce4f7;padding:18px;border-radius:16px}.clock{width:58px;height:58px;border-radius:18px;background:var(--navy);color:white;display:grid;place-items:center;font-size:23px}.schedule strong{display:block;font-size:18px}.schedule p{margin:3px 0 0;color:var(--muted);font-size:14px}.quick{display:grid;gap:12px;margin-top:16px}.quick-row{display:flex;align-items:center;justify-content:space-between;padding:14px 2px;border-bottom:1px solid var(--line)}.quick-row:last-child{border:0}.quick-row strong{display:block}.quick-row small{color:var(--muted)}
    label{display:block;font-weight:800;font-size:14px;margin-bottom:7px}.field{margin-bottom:18px}.field:last-child{margin-bottom:0}.field-row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.field-row.three{grid-template-columns:repeat(3,minmax(0,1fr))}input[type=text],input[type=date],input[type=number],input[type=password],textarea,select{width:100%;border:1px solid #d9d6cf;background:white;color:var(--ink);border-radius:12px;padding:11px 13px;outline:none;min-height:46px}textarea{min-height:112px;resize:vertical}input:focus,textarea:focus,select:focus{border-color:#7583b8;box-shadow:0 0 0 3px rgba(80,99,158,.12)}.help{font-size:13px;color:var(--muted);margin-top:6px}.section-title{margin:28px 0 14px;font-size:16px}.section-title:first-child{margin-top:0}
    .character-list,.category-list{display:grid;gap:14px}.editor-card{border:1px solid var(--line);border-radius:16px;padding:17px;background:white}.editor-top{display:flex;align-items:center;gap:10px;margin-bottom:14px}.avatar{width:40px;height:40px;border-radius:14px;background:#edf0fa;display:grid;place-items:center;font-size:21px}.editor-top strong{font-size:16px}.editor-top button{margin-left:auto}.category-card{display:grid;grid-template-columns:82px 1fr;gap:16px}.day{font-weight:900;color:var(--navy);padding-top:3px}.day small{display:block;color:var(--muted);font-size:12px}.category-options{display:grid;gap:12px}.category-option{background:#faf9f6;border:1px solid var(--line);border-radius:14px;padding:14px}.category-option .field-row{grid-template-columns:150px 1fr}.inline-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:10px}
    .connection-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px}.connection{border:1px solid var(--line);background:white;border-radius:16px;padding:16px;display:flex;align-items:center;gap:13px}.connection .icon{width:42px;height:42px;border-radius:14px;background:#eef1f9;display:grid;place-items:center;font-weight:900}.connection strong{display:block}.connection small{color:var(--muted)}.connection .state{margin-left:auto;font-size:12px;font-weight:900;color:var(--bad)}.connection .state.ok{color:var(--ok)}
    .setup-box{margin-top:18px;border:1px dashed #c9b166;background:#fff9dc;border-radius:16px;padding:18px}.setup-box h3{margin:0 0 6px}.setup-box code{background:rgba(255,255,255,.7);padding:3px 6px;border-radius:6px}.setup-box ol{margin:12px 0 0;padding-left:22px}.setup-box li{margin:6px 0}
    .run-list{display:grid;gap:10px}.run{display:grid;grid-template-columns:1fr 120px 140px;gap:12px;align-items:center;padding:14px 16px;border:1px solid var(--line);border-radius:14px;background:white}.run strong{display:block}.run small{color:var(--muted)}.status{font-size:12px;font-weight:900;padding:5px 9px;border-radius:999px;background:#eef1f9;width:max-content}.status.success{background:#e2f4ed;color:#26765a}.status.failure{background:#fae7e7;color:#9e4242}.empty{padding:34px;text-align:center;color:var(--muted);border:1px dashed var(--line);border-radius:16px}
    .preview{aspect-ratio:4/5;border-radius:18px;background:linear-gradient(145deg,#fff0dc,#e7f4ef);position:relative;overflow:hidden;border:1px solid #eadfce;padding:20px}.preview .handle{font-size:11px;font-weight:800;color:var(--navy)}.preview h3{font-size:23px;line-height:1.18;margin:18px 0 5px;max-width:85%;letter-spacing:-.05em}.preview p{font-size:12px;margin:0;color:#666}.hamster{position:absolute;width:142px;height:142px;border-radius:48% 48% 43% 43%;background:white;border:5px solid #232323;right:-8px;bottom:44px}.hamster::before,.hamster::after{content:"";position:absolute;width:46px;height:46px;border:5px solid #232323;border-radius:50%;top:45px;background:transparent}.hamster::before{left:18px}.hamster::after{right:18px}.hoodie{position:absolute;right:-20px;bottom:-16px;width:190px;height:105px;border-radius:80px 80px 0 0;background:var(--navy);border:5px solid #232323}.toast{position:fixed;right:24px;bottom:24px;background:var(--navy);color:white;padding:14px 18px;border-radius:14px;box-shadow:0 12px 35px rgba(0,0,0,.2);font-weight:800;transform:translateY(120px);opacity:0;transition:.25s;z-index:50}.toast.show{transform:none;opacity:1}.loading{opacity:.55;pointer-events:none}
    .mobile-head{display:none}.switch{display:flex;align-items:center;gap:10px}.switch input{width:19px;height:19px}.color-input{display:grid;grid-template-columns:44px 1fr;gap:8px}.color-input input[type=color]{width:44px;height:46px;padding:3px;border:1px solid var(--line);border-radius:11px;background:white}
    @media(max-width:1050px){.grid.stats{grid-template-columns:repeat(2,1fr)}.split{grid-template-columns:1fr}.field-row.three{grid-template-columns:1fr 1fr}.connection-grid{grid-template-columns:1fr}}
    @media(max-width:760px){.shell{display:block}.sidebar{position:fixed;left:0;right:0;bottom:0;top:auto;height:auto;padding:8px 6px calc(8px + env(safe-area-inset-bottom));display:block}.brand,.side-foot{display:none}nav{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:2px}.nav-btn{min-width:0;padding:8px 2px;display:grid;place-items:center;gap:1px;text-align:center;font-size:10px;line-height:1.2}.nav-btn span:first-child{width:auto;font-size:17px}.mobile-head{display:block;background:var(--navy);color:white;padding:16px 18px}.mobile-head strong{font-size:18px}main{padding:20px 16px 110px}.topbar{align-items:flex-start;flex-wrap:wrap}.topbar h1{font-size:24px}.top-actions{width:100%;margin-left:0}.top-actions .btn{margin-left:auto}.grid.stats{grid-template-columns:1fr 1fr;gap:10px}.card{padding:17px;border-radius:17px}.stat{min-height:126px}.stat .big{font-size:23px}.field-row,.field-row.three{grid-template-columns:1fr}.category-card{grid-template-columns:1fr}.day{display:flex;gap:8px;align-items:baseline}.day small{display:inline}.category-option .field-row{grid-template-columns:1fr}.run{grid-template-columns:1fr}.connection-grid{grid-template-columns:1fr}.pill{padding:7px 10px}.topbar p{font-size:14px}}
  </style>
</head>
<body>
  <div class="mobile-head"><strong>🐹 인스타툰 스튜디오</strong></div>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand"><div class="brand-mark">🐹</div><div><strong>인스타툰 스튜디오</strong><small>랩찌 운영실</small></div></div>
      <nav>
        <button class="nav-btn active" data-page="dashboard"><span>⌂</span><span>대시보드</span></button>
        <button class="nav-btn" data-page="strategy"><span>✦</span><span>콘텐츠 방향</span></button>
        <button class="nav-btn" data-page="categories"><span>▦</span><span>요일별 코너</span></button>
        <button class="nav-btn" data-page="characters"><span>●</span><span>캐릭터</span></button>
        <button class="nav-btn" data-page="automation"><span>⚙</span><span>생성 설정</span></button>
        <button class="nav-btn" data-page="connections"><span>◉</span><span>연결 상태</span></button>
      </nav>
      <div class="side-foot"><strong>매일 18:00 KST</strong><div class="tiny">설정은 저장할 때 GitHub에 기록됩니다.</div></div>
    </aside>
    <main>
      <header class="topbar">
        <div><h1 id="page-title">오늘의 운영 현황</h1><p id="page-subtitle">생성부터 승인, 게시까지 한눈에 확인하세요.</p></div>
        <div class="top-actions"><span class="pill"><span class="dot demo" id="mode-dot"></span><span id="mode-label">연결 확인 중</span></span><button class="btn" id="save-button">변경사항 저장</button></div>
      </header>

      <section class="page active" id="page-dashboard">
        <div class="grid stats">
          <article class="card stat yellow"><div class="eyebrow">오늘 코너</div><div class="big" id="today-category">—</div><div class="sub" id="today-kind">설정을 불러오는 중</div></article>
          <article class="card stat"><div class="eyebrow">다음 자동 생성</div><div class="big">18:00</div><div class="sub">매일 · Asia/Seoul</div></article>
          <article class="card stat pink"><div class="eyebrow">승인 방식</div><div class="big" id="approval-stat">—</div><div class="sub" id="approval-detail">Telegram 설정 확인 중</div></article>
          <article class="card stat"><div class="eyebrow">최근 실행</div><div class="big" id="last-run">없음</div><div class="sub" id="last-run-detail">실행 이력을 불러오는 중</div></article>
        </div>
        <div class="split">
          <article class="card">
            <div class="card-head"><h2>오늘 바로 만들기</h2><span class="muted">GitHub Actions</span></div>
            <div class="schedule"><div class="clock">☀</div><div><strong>예약을 기다리지 않고 생성</strong><p>날짜를 비우면 한국 시간 기준 오늘 콘텐츠를 만듭니다.</p></div></div>
            <div class="field-row" style="margin-top:16px"><div class="field"><label for="generate-date">생성 날짜</label><input type="date" id="generate-date"></div><div class="field" style="display:flex;align-items:end"><button class="btn" id="generate-button" style="width:100%">지금 생성 시작</button></div></div>
            <h3 class="section-title">최근 실행</h3><div class="run-list" id="run-list"><div class="empty">아직 실행 기록이 없습니다.</div></div>
          </article>
          <aside class="card">
            <div class="card-head"><h2>표지 미리보기</h2></div>
            <div class="preview"><div class="handle" id="preview-handle">@entopy_ai</div><h3 id="preview-title">랩찌의<br>연구실 생존기</h3><p id="preview-audience">대학생·대학원생을 위한 한 입 정보</p><div class="hoodie"></div><div class="hamster"></div></div>
            <div class="quick">
              <div class="quick-row"><div><strong>본문 컷</strong><small>표지·정리 장 별도</small></div><b id="panel-count">4컷</b></div>
              <div class="quick-row"><div><strong>이미지 검수</strong><small>불합격 컷 자동 재생성</small></div><b id="quality-state">켜짐</b></div>
            </div>
          </aside>
        </div>
      </section>

      <section class="page" id="page-strategy">
        <article class="card">
          <div class="card-head"><div><h2>시리즈 방향</h2><div class="muted">누구에게 어떤 목소리로 이야기할지 정합니다.</div></div></div>
          <div class="field-row"><div class="field"><label for="series-name">시리즈 이름</label><input id="series-name" type="text"></div><div class="field"><label for="series-handle">Instagram 계정명</label><input id="series-handle" type="text" placeholder="@username"></div></div>
          <div class="field"><label for="series-audience">주요 독자</label><input id="series-audience" type="text"></div>
          <div class="field"><label for="series-tone">말투와 편집 방향</label><textarea id="series-tone"></textarea><div class="help">구체적으로 쓸수록 매일 생성되는 대본의 결이 일정해집니다.</div></div>
          <h3 class="section-title">그림체</h3><div class="field"><label for="style-prompt">공통 이미지 프롬프트</label><textarea id="style-prompt" style="min-height:170px"></textarea><div class="help">그림 안에 글자를 넣지 말라는 문구는 유지하는 것이 좋습니다.</div></div>
          <h3 class="section-title">안전 규칙</h3><div class="field"><label for="rules-text">한 줄에 규칙 하나</label><textarea id="rules-text" style="min-height:160px"></textarea></div>
        </article>
      </section>

      <section class="page" id="page-categories">
        <article class="card"><div class="card-head"><div><h2>요일별 코너</h2><div class="muted">같은 요일에 코너를 여러 개 두면 주마다 번갈아 사용합니다.</div></div></div><div class="category-list" id="category-list"></div></article>
      </section>

      <section class="page" id="page-characters">
        <article class="card"><div class="card-head"><div><h2>등장인물</h2><div class="muted">역할은 대본에, 영어 외형 묘사는 이미지 모델에 들어갑니다.</div></div><button class="btn secondary small" id="add-character">캐릭터 추가</button></div><div class="character-list" id="character-list"></div></article>
      </section>

      <section class="page" id="page-automation">
        <div class="split" style="margin-top:0">
          <article class="card">
            <div class="card-head"><h2>생성 품질</h2></div>
            <div class="field-row"><div class="field"><label for="writer-model">글·검수 모델</label><input id="writer-model" type="text"></div><div class="field"><label for="image-model">이미지 모델</label><input id="image-model" type="text"></div></div>
            <div class="field-row three"><div class="field"><label for="writer-effort">글 작성 강도</label><select id="writer-effort"><option>low</option><option>medium</option><option>high</option><option>xhigh</option><option>max</option></select></div><div class="field"><label for="checker-effort">검수 강도</label><select id="checker-effort"><option>low</option><option>medium</option><option>high</option><option>xhigh</option><option>max</option></select></div><div class="field"><label for="image-attempts">최대 재생성</label><input id="image-attempts" type="number" min="1" max="8"></div></div>
            <div class="field switch"><input id="check-images" type="checkbox"><label for="check-images" style="margin:0">Claude가 모든 그림을 검수</label></div>
            <h3 class="section-title">슬라이드</h3>
            <div class="field-row three"><div class="field"><label for="panels">본문 컷 수</label><input id="panels" type="number" min="2" max="8"></div><div class="field"><label>배경색</label><div class="color-input"><input id="background-color-picker" type="color"><input id="background-color" type="text"></div></div><div class="field"><label>강조색</label><div class="color-input"><input id="highlight-color-picker" type="color"><input id="highlight-color" type="text"></div></div></div>
          </article>
          <aside class="card">
            <div class="card-head"><h2>승인과 게시</h2></div>
            <div class="field switch"><input id="telegram-approval" type="checkbox"><label for="telegram-approval" style="margin:0">Telegram 승인 후 게시</label></div>
            <div class="field"><label for="timeout-minutes">승인 대기 시간</label><input id="timeout-minutes" type="number" min="5" max="1440"><div class="help">분 단위. 현재 기본값은 180분입니다.</div></div>
            <div class="field"><label for="on-timeout">시간 초과 시</label><select id="on-timeout"><option value="skip">게시하지 않음</option><option value="publish">자동 게시</option></select></div>
            <div class="setup-box"><strong>자동 생성 시간</strong><p style="margin:5px 0 0">매일 18:00 KST · GitHub Actions에서 관리</p></div>
          </aside>
        </div>
      </section>

      <section class="page" id="page-connections">
        <article class="card">
          <div class="card-head"><div><h2>서비스 연결 상태</h2><div class="muted">비밀 값은 표시하지 않고 GitHub Secret 존재 여부만 확인합니다.</div></div><button class="btn secondary small" id="refresh-status">새로고침</button></div>
          <div class="connection-grid" id="connection-grid"></div>
          <div class="setup-box" id="setup-box"><h3>GitHub 저장소 연결이 필요합니다</h3><p>대시보드 런타임에 아래 환경변수를 넣으면 실사용 모드로 전환됩니다.</p><ol><li><code>GITHUB_OWNER</code>와 <code>GITHUB_REPO</code></li><li><code>GITHUB_BRANCH</code> — 보통 <code>main</code></li><li><code>GITHUB_TOKEN</code> — 선택한 저장소의 Contents/Actions 권한</li></ol></div>
        </article>
      </section>
    </main>
  </div>
  <div class="toast" id="toast"></div>
  <script>
    const DAYS = {mon:["월요일","월"],tue:["화요일","화"],wed:["수요일","수"],thu:["목요일","목"],fri:["금요일","금"],sat:["토요일","토"],sun:["일요일","일"]};
    const PAGE_META = {
      dashboard:["오늘의 운영 현황","생성부터 승인, 게시까지 한눈에 확인하세요."],strategy:["콘텐츠 방향","시리즈의 독자, 말투와 그림체를 다듬습니다."],categories:["요일별 코너","매일 다른 이유로 다시 찾아오게 만드는 편성표입니다."],characters:["캐릭터 설정","등장인물의 역할과 일관된 외형을 관리합니다."],automation:["생성 설정","모델, 품질, 승인 흐름을 조정합니다."],connections:["연결 상태","자동화에 필요한 계정과 Secret을 점검합니다."]
    };
    const SECRET_LABELS = {ANTHROPIC_API_KEY:["Claude","글·조사"],GEMINI_API_KEY:["Gemini","이미지 생성"],IG_ACCESS_TOKEN:["Instagram","게시 토큰"],IG_USER_ID:["Instagram ID","게시 계정"],TELEGRAM_BOT_TOKEN:["Telegram","승인 봇"],TELEGRAM_CHAT_ID:["Telegram Chat","승인 채팅방"],GH_PAT:["GitHub PAT","토큰 자동 연장"]};
    const state = {config:null,sha:null,mode:"demo",status:null,dirty:false};
    const $ = (id) => document.getElementById(id);
    const clone = (value) => JSON.parse(JSON.stringify(value));
    function escapeHtml(value){return String(value == null ? "" : value).replace(/[&<>'"]/g,(char)=>({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[char]));}
    function toast(message){const el=$("toast");el.textContent=message;el.classList.add("show");clearTimeout(window.__toast);window.__toast=setTimeout(()=>el.classList.remove("show"),2600);}
    function setBusy(busy){document.body.classList.toggle("loading",busy);}
    async function api(path,options){const response=await fetch(path,{headers:{"content-type":"application/json"},...(options||{})});const data=await response.json().catch(()=>({}));if(!response.ok)throw new Error(data.error||"요청을 처리하지 못했습니다.");return data;}
    function markDirty(){state.dirty=true;$("save-button").textContent="변경사항 저장 ·";}
    document.addEventListener("input",(event)=>{if(event.target.closest("main")&&!event.target.closest("#page-dashboard"))markDirty();});
    document.querySelectorAll(".nav-btn").forEach((button)=>button.addEventListener("click",()=>showPage(button.dataset.page)));
    function showPage(name){document.querySelectorAll(".nav-btn").forEach((button)=>button.classList.toggle("active",button.dataset.page===name));document.querySelectorAll(".page").forEach((page)=>page.classList.toggle("active",page.id==="page-"+name));$("page-title").textContent=PAGE_META[name][0];$("page-subtitle").textContent=PAGE_META[name][1];window.scrollTo({top:0,behavior:"smooth"});}
    function normalizeCategories(){Object.keys(DAYS).forEach((day)=>{if(!state.config.categories[day])state.config.categories[day]={kind:"info",name:"새 코너",guide:""};});}
    function hydrate(){const c=state.config;normalizeCategories();$("series-name").value=c.series.name||"";$("series-handle").value=c.series.handle||"";$("series-audience").value=c.series.audience||"";$("series-tone").value=c.series.tone||"";$("style-prompt").value=c.style||"";$("rules-text").value=(c.rules||[]).join("\\n");
      $("writer-model").value=c.models.writer||"";$("image-model").value=c.models.image||"";$("writer-effort").value=c.models.writer_effort||"high";$("checker-effort").value=c.models.checker_effort||"medium";$("image-attempts").value=c.quality.max_image_attempts||3;$("check-images").checked=Boolean(c.quality.check_images);$("panels").value=c.layout.panels||4;$("background-color").value=c.layout.background||"#FFF8EE";$("background-color-picker").value=c.layout.background||"#FFF8EE";$("highlight-color").value=c.layout.highlight||"#FFC94D";$("highlight-color-picker").value=c.layout.highlight||"#FFC94D";$("telegram-approval").checked=Boolean(c.telegram.approval);$("timeout-minutes").value=c.telegram.timeout_minutes||180;$("on-timeout").value=c.telegram.on_timeout||"skip";
      renderCharacters();renderCategories();renderSummary();state.dirty=false;$("save-button").textContent="변경사항 저장";
    }
    function renderSummary(){const c=state.config;const now=new Date();const weekday=["sun","mon","tue","wed","thu","fri","sat"][now.getDay()];const raw=c.categories[weekday];const week=Math.floor((Date.UTC(now.getFullYear(),now.getMonth(),now.getDate())-Date.UTC(now.getFullYear(),0,1))/604800000);const item=Array.isArray(raw)?raw[week%raw.length]||raw[0]:raw;$("today-category").textContent=item?item.name:"미설정";$("today-kind").textContent=item?(item.kind==="daily"?"일상 공감툰":"정보툰"):"코너를 설정해 주세요";$("approval-stat").textContent=c.telegram.approval?"승인 후":"자동 게시";$("approval-detail").textContent=c.telegram.approval?(c.telegram.timeout_minutes+"분 동안 응답 대기"):"미리보기 승인 없이 바로 게시";$("preview-handle").textContent=c.series.handle||"@handle";$("preview-title").innerHTML=escapeHtml(c.series.name||"인스타툰").replace(" ","<br>");$("preview-audience").textContent=c.series.audience||"오늘의 이야기를 시작해요";$("panel-count").textContent=(c.layout.panels||4)+"컷";$("quality-state").textContent=c.quality.check_images?"켜짐":"꺼짐";}
    function renderCharacters(){const root=$("character-list");root.innerHTML="";(state.config.characters||[]).forEach((character,index)=>{const card=document.createElement("div");card.className="editor-card";card.innerHTML='<div class="editor-top"><div class="avatar">'+["🐹","🐰","🦉","🐻","🐱"][index%5]+'</div><strong>등장인물 '+(index+1)+'</strong><button class="btn danger small" data-remove-character="'+index+'">삭제</button></div><div class="field-row"><div class="field"><label>이름</label><input type="text" data-character="name" data-index="'+index+'" value="'+escapeHtml(character.name)+'"></div><div class="field"><label>역할과 성격</label><input type="text" data-character="role" data-index="'+index+'" value="'+escapeHtml(character.role)+'"></div></div><div class="field"><label>영어 외형 묘사</label><textarea data-character="look" data-index="'+index+'">'+escapeHtml(character.look)+'</textarea></div>';root.appendChild(card);});root.querySelectorAll("[data-remove-character]").forEach((button)=>button.addEventListener("click",()=>{collect();state.config.characters.splice(Number(button.dataset.removeCharacter),1);renderCharacters();markDirty();}));}
    function renderCategories(){const root=$("category-list");root.innerHTML="";Object.keys(DAYS).forEach((day)=>{const values=Array.isArray(state.config.categories[day])?state.config.categories[day]:[state.config.categories[day]];const card=document.createElement("div");card.className="editor-card category-card";let options="";values.forEach((item,index)=>{options+='<div class="category-option"><div class="field-row"><div class="field"><label>유형</label><select data-category="kind" data-day="'+day+'" data-index="'+index+'"><option value="info" '+(item.kind==="info"?"selected":"")+'>정보툰</option><option value="daily" '+(item.kind==="daily"?"selected":"")+'>일상 공감툰</option></select></div><div class="field"><label>코너 이름</label><input type="text" data-category="name" data-day="'+day+'" data-index="'+index+'" value="'+escapeHtml(item.name)+'"></div></div><div class="field"><label>소재 가이드</label><textarea data-category="guide" data-day="'+day+'" data-index="'+index+'">'+escapeHtml(item.guide)+'</textarea></div>'+(values.length>1?'<div class="inline-actions"><button class="btn danger small" data-remove-category="'+day+':'+index+'">이 코너 삭제</button></div>':"")+'</div>';});card.innerHTML='<div class="day">'+DAYS[day][0]+'<small>'+DAYS[day][1]+'</small></div><div class="category-options">'+options+'<div class="inline-actions"><button class="btn secondary small" data-add-category="'+day+'">격주 코너 추가</button></div></div>';root.appendChild(card);});root.querySelectorAll("[data-add-category]").forEach((button)=>button.addEventListener("click",()=>{collect();const day=button.dataset.addCategory;const current=state.config.categories[day];state.config.categories[day]=Array.isArray(current)?current:[current];state.config.categories[day].push({kind:"info",name:"새 코너",guide:""});renderCategories();markDirty();}));root.querySelectorAll("[data-remove-category]").forEach((button)=>button.addEventListener("click",()=>{collect();const parts=button.dataset.removeCategory.split(":");const day=parts[0],index=Number(parts[1]);const list=Array.isArray(state.config.categories[day])?state.config.categories[day]:[state.config.categories[day]];list.splice(index,1);state.config.categories[day]=list.length===1?list[0]:list;renderCategories();markDirty();}));}
    function collect(){const c=state.config;c.series.name=$("series-name").value.trim();c.series.handle=$("series-handle").value.trim();c.series.audience=$("series-audience").value.trim();c.series.tone=$("series-tone").value.trim();c.style=$("style-prompt").value.trim();c.rules=$("rules-text").value.split("\\n").map((v)=>v.trim()).filter(Boolean);c.models.writer=$("writer-model").value.trim();c.models.image=$("image-model").value.trim();c.models.writer_effort=$("writer-effort").value;c.models.checker_effort=$("checker-effort").value;c.quality.max_image_attempts=Number($("image-attempts").value)||3;c.quality.check_images=$("check-images").checked;c.layout.panels=Number($("panels").value)||4;c.layout.background=$("background-color").value.trim();c.layout.highlight=$("highlight-color").value.trim();c.telegram.approval=$("telegram-approval").checked;c.telegram.timeout_minutes=Number($("timeout-minutes").value)||180;c.telegram.on_timeout=$("on-timeout").value;
      document.querySelectorAll("[data-character]").forEach((input)=>{const index=Number(input.dataset.index);if(c.characters[index])c.characters[index][input.dataset.character]=input.value.trim();});const mapped={};Object.keys(DAYS).forEach((day)=>{mapped[day]=[];});document.querySelectorAll("[data-category]").forEach((input)=>{const day=input.dataset.day,index=Number(input.dataset.index);mapped[day][index]=mapped[day][index]||{};mapped[day][index][input.dataset.category]=input.value.trim();});Object.keys(DAYS).forEach((day)=>{const list=mapped[day].filter(Boolean);if(list.length)c.categories[day]=list.length===1?list[0]:list;});renderSummary();return c;}
    function bindColor(textId,pickerId){$(textId).addEventListener("input",()=>{if(/^#[0-9a-f]{6}$/i.test($(textId).value))$(pickerId).value=$(textId).value;});$(pickerId).addEventListener("input",()=>{$(textId).value=$(pickerId).value;markDirty();});}
    bindColor("background-color","background-color-picker");bindColor("highlight-color","highlight-color-picker");
    $("add-character").addEventListener("click",()=>{collect();state.config.characters.push({name:"새 캐릭터",role:"역할과 성격을 적어주세요.",look:"Describe the character appearance in English."});renderCharacters();markDirty();});
    $("save-button").addEventListener("click",async()=>{collect();setBusy(true);try{if(state.mode==="demo"){localStorage.setItem("instatoon-studio-config",JSON.stringify(state.config));await api("/api/config",{method:"PUT",body:JSON.stringify({demo:true})});toast("이 브라우저에 임시 저장했습니다.");}else{const yaml=jsyaml.dump(state.config,{lineWidth:-1,noRefs:true,sortKeys:false,quotingType:'"'});const result=await api("/api/config",{method:"PUT",body:JSON.stringify({yaml,sha:state.sha})});state.sha=result.sha;toast("GitHub 설정을 저장했습니다.");}state.dirty=false;$("save-button").textContent="변경사항 저장";}catch(error){toast(error.message);}finally{setBusy(false);}});
    $("generate-button").addEventListener("click",async()=>{setBusy(true);try{await api("/api/generate",{method:"POST",body:JSON.stringify({date:$("generate-date").value})});toast("생성을 시작했습니다. 잠시 후 실행 목록에 나타납니다.");setTimeout(loadStatus,2500);}catch(error){toast(error.message);}finally{setBusy(false);}});
    $("refresh-status").addEventListener("click",loadStatus);
    function renderStatus(){const s=state.status;$("mode-label").textContent=s.mode==="github"?s.repository:"데모 모드";$("mode-dot").classList.toggle("demo",s.mode!=="github");$("setup-box").style.display=s.mode==="github"?"none":"block";const grid=$("connection-grid");grid.innerHTML="";s.secrets.forEach((secret)=>{const labels=SECRET_LABELS[secret.name]||[secret.name,""];const item=document.createElement("div");item.className="connection";item.innerHTML='<div class="icon">'+labels[0].slice(0,1)+'</div><div><strong>'+escapeHtml(labels[0])+'</strong><small>'+escapeHtml(labels[1])+'</small></div><span class="state '+(secret.connected?"ok":"")+'">'+(secret.connected?"연결됨":"미연결")+'</span>';grid.appendChild(item);});renderRuns(s.runs||[]);}
    function renderRuns(runs){const root=$("run-list");if(!runs.length){root.innerHTML='<div class="empty">'+(state.mode==="demo"?"GitHub를 연결하면 실행 기록이 표시됩니다.":"아직 실행 기록이 없습니다.")+'</div>';$("last-run").textContent="없음";$("last-run-detail").textContent="첫 실행을 기다리고 있어요";return;}root.innerHTML="";runs.forEach((run)=>{const conclusion=run.conclusion||run.status;const row=document.createElement("a");row.className="run";row.href=run.html_url;row.target="_blank";row.rel="noreferrer";row.style.textDecoration="none";row.innerHTML='<div><strong>'+escapeHtml(run.display_title||"daily-toon")+'</strong><small>'+new Date(run.created_at).toLocaleString("ko-KR")+'</small></div><span class="status '+(conclusion==="success"?"success":conclusion==="failure"?"failure":"")+'">'+escapeHtml(conclusion)+'</span><small>'+escapeHtml(run.event)+'</small>';root.appendChild(row);});const latest=runs[0];$("last-run").textContent=latest.conclusion==="success"?"성공":latest.status==="in_progress"?"진행 중":latest.conclusion||latest.status;$("last-run-detail").textContent=new Date(latest.updated_at||latest.created_at).toLocaleString("ko-KR");}
    async function loadStatus(){try{state.status=await api("/api/status");renderStatus();}catch(error){toast(error.message);}}
    async function init(){setBusy(true);try{const data=await api("/api/config");state.mode=data.mode;state.sha=data.sha||null;if(data.mode==="github"){state.config=jsyaml.load(data.yaml);}else{const saved=localStorage.getItem("instatoon-studio-config");state.config=saved?JSON.parse(saved):clone(data.config);}hydrate();await loadStatus();}catch(error){toast(error.message);}finally{setBusy(false);}}
    window.addEventListener("beforeunload",(event)=>{if(state.dirty){event.preventDefault();event.returnValue="";}});init();
  </script>
</body>
</html>`;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    try {
      if (url.pathname === "/api/config" && request.method === "GET") return getConfig(env);
      if (url.pathname === "/api/config" && request.method === "PUT") return putConfig(request, env);
      if (url.pathname === "/api/status" && request.method === "GET") return getStatus(env);
      if (url.pathname === "/api/generate" && request.method === "POST") return dispatchGenerate(request, env);
      if (url.pathname === "/health") return json({ ok: true });
      if (url.pathname.startsWith("/api/")) return json({ error: "지원하지 않는 요청입니다." }, 404);
      return new Response(page(), {
        headers: {
          "content-type": "text/html; charset=utf-8",
          "cache-control": "no-store",
          "content-security-policy": "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; base-uri 'none'",
          "referrer-policy": "no-referrer",
          "x-content-type-options": "nosniff",
        },
      });
    } catch (error) {
      return json({ error: error instanceof Error ? error.message : "알 수 없는 오류가 발생했습니다." }, 500);
    }
  },
};

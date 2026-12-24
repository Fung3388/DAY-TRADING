import pandas as pd
import json

df = pd.read_excel('股票代號.xlsx', sheet_name='股票代號', dtype=str)
df['代號'] = df['代號'].str.strip()
df['名稱'] = df['名稱'].str.strip()

# Fix leading zeros lost in Excel numeric conversion (e.g., 6201 -> 006201, 50 -> 0050)
def fix_code(row):
    code = row['代號']
    name = row['名稱']
    if pd.isna(code) or code == 'nan':
        return ''
    if code.isdigit():
        if len(code) == 2:
            return code.zfill(4)
        elif len(code) == 3:
            return code.zfill(4)
        elif len(code) == 4 and code.startswith('62') and ('元大' in name or '永豐' in name or '富邦' in name or 'FH' in name or '國泰' in name or '台新' in name or '群益' in name or '中信' in name):
            return '00' + code
    return code

df['代號'] = df.apply(fix_code, axis=1)
df = df.dropna(subset=['代號', '名稱'])
df = df[df['代號'] != '']
df = df.drop_duplicates(subset=['代號'])

stock_list = [[row['代號'], row['名稱']] for _, row in df.iterrows()]
stock_json = json.dumps(stock_list, ensure_ascii=False)
print(f"Total stocks: {len(stock_list)}")
print("Sample first 10:", stock_list[:10])

html_template = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>台股當沖即時訓練模擬器</title>
  <style>
    :root {
      --bg: #0f172a;
      --panel: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --up: #ef4444;     /* 台股紅漲 */
      --down: #22c55e;   /* 台股綠跌 */
      --accent: #38bdf8;
      --warn: #f59e0b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Microsoft JhengHei", "Noto Sans TC", system-ui, sans-serif;
      background: var(--bg);
      color: var(--text);
      font-size: 14px;
    }
    header {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 10px 16px;
      background: #0b1120;
      border-bottom: 1px solid var(--border);
    }
    .brand { font-weight: 700; font-size: 16px; color: var(--accent); }
    .toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
    select, input, button {
      background: var(--panel);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 6px 10px;
      font-size: 13px;
    }
    button { cursor: pointer; font-weight: 600; transition: opacity .15s; }
    button:hover { opacity: 0.9; }
    .btn-primary { background: #0284c7; border-color: #0284c7; }
    .btn-long { background: var(--up); border-color: var(--up); color: #fff; }
    .btn-short { background: var(--down); border-color: var(--down); color: #052e16; }
    .btn-close { background: var(--warn); border-color: var(--warn); color: #111827; }
    .badge {
      padding: 4px 8px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      background: #334155;
    }
    .badge.ok { background: #14532d; color: #86efac; }
    .badge.err { background: #7f1d1d; color: #fca5a5; }
    .badge.sim { background: #1e3a8a; color: #93c5fd; }

    /* Search Dropdown */
    .search-wrap { position: relative; }
    .search-dropdown {
      display: none;
      position: absolute;
      top: 100%;
      left: 0;
      width: 240px;
      max-height: 280px;
      overflow-y: auto;
      background: var(--panel);
      border: 1px solid var(--accent);
      border-radius: 6px;
      z-index: 100;
      box-shadow: 0 10px 25px rgba(0,0,0,0.5);
    }
    .search-item {
      padding: 7px 10px;
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      border-bottom: 1px solid var(--border);
      font-size: 13px;
    }
    .search-item:hover { background: #334155; }
    .search-item .s-code { color: var(--accent); font-weight: 700; }

    #banner {
      display: none;
      margin: 10px 16px 0;
      padding: 8px 12px;
      border-radius: 8px;
      background: #422006;
      border: 1px solid #a16207;
      color: #fde68a;
      font-size: 13px;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }

    main {
      display: grid;
      grid-template-columns: 1fr 330px;
      gap: 12px;
      padding: 12px 16px;
    }
    @media (max-width: 960px) {
      main { grid-template-columns: 1fr; }
    }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
    }
    .chart-head {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;
      font-size: 13px;
    }
    .price-big { font-size: 20px; font-weight: 700; margin-right: 8px; }
    canvas {
      width: 100%;
      height: 390px;
      display: block;
      background: #0b1120;
      border-radius: 8px;
      border: 1px solid var(--border);
    }
    .controls-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      margin-top: 8px;
    }
    .field { display: flex; flex-direction: column; gap: 4px; margin-bottom: 8px; }
    .field label { font-size: 12px; color: var(--muted); }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .preview-box {
      background: #0f172a;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 10px;
      font-size: 12px;
      line-height: 1.6;
      margin: 8px 0;
    }
    .metrics {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
      gap: 8px;
      margin-top: 12px;
    }
    .metric {
      background: #0f172a;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 10px;
    }
    .metric .label { font-size: 11px; color: var(--muted); }
    .metric .val { font-size: 15px; font-weight: 700; margin-top: 2px; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; margin-top: 8px; }
    th, td {
      border-bottom: 1px solid var(--border);
      padding: 6px 4px;
      text-align: right;
    }
    th:first-child, td:first-child,
    th:nth-child(2), td:nth-child(2) { text-align: left; }
    .modal-bg {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(0,0,0,0.65);
      align-items: center;
      justify-content: center;
      z-index: 50;
    }
    .modal {
      width: min(440px, 92vw);
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
    }
  </style>
</head>
<body>

<header>
  <div class="brand">台股當沖即時訓練模擬器</div>
  <div class="toolbar">
    <select id="tickerSelect"></select>
    <div class="search-wrap">
      <input id="customTicker" type="text" placeholder="搜尋代號或股名 (如 2330 / 台積)" style="width:200px" autocomplete="off" />
      <div id="searchDropdown" class="search-dropdown"></div>
    </div>
    <button id="btnCustomTicker">切換</button>

    <select id="dataMode">
      <option value="live">即時行情 (Worker)</option>
      <option value="sim">模擬練習模式</option>
    </select>
    <select id="dataSource">
      <option value="fugle">富果 Fugle</option>
      <option value="twse">證交所 TWSE</option>
    </select>
    <span id="statusBadge" class="badge sim">準備中</span>
    <button id="btnOpenSettings">⚙ Worker 設定</button>
    <button id="btnReset">重置帳戶</button>
  </div>
</header>

<div id="banner">
  <span id="bannerText"></span>
  <button id="btnFallbackSim">切回模擬模式</button>
</div>

<main>
  <section class="card">
    <div class="chart-head">
      <div>
        <span id="curSymbol" class="price-big">2330</span>
        <span id="curPrice" class="price-big">--</span>
        <span id="ohlcText" style="color:var(--muted)">O -- H -- L -- C --</span>
      </div>
      <div>
        <label><input type="checkbox" id="showMA5" checked /> 5MA</label>
        <label style="margin-left:8px;"><input type="checkbox" id="showMA20" checked /> 20MA</label>
      </div>
    </div>

    <canvas id="chart"></canvas>

    <div class="controls-row" id="simControls">
      <span style="color:var(--muted);font-size:12px;">模擬速度：</span>
      <button data-speed="0">暫停</button>
      <button data-speed="1">1x</button>
      <button data-speed="3">3x</button>
      <button data-speed="5">5x</button>
      <button id="btnNextBar">下一根 K</button>
    </div>

    <div class="metrics">
      <div class="metric"><div class="label">帳戶權益</div><div class="val" id="mEquity">1,000,000</div></div>
      <div class="metric"><div class="label">未實現損益</div><div class="val" id="mUnrealized">0</div></div>
      <div class="metric"><div class="label">已實現損益</div><div class="val" id="mRealized">0</div></div>
      <div class="metric"><div class="label">勝率</div><div class="val" id="mWinRate">0%</div></div>
      <div class="metric"><div class="label">交易次數</div><div class="val" id="mTrades">0</div></div>
    </div>

    <div style="margin-top:12px; overflow-x:auto;">
      <div style="font-weight:700;font-size:13px;">交易紀錄</div>
      <table>
        <thead>
          <tr>
            <th>標的</th><th>方向</th><th>股數</th><th>進場</th><th>出場</th>
            <th>止損/止盈</th><th>淨損益(扣稅費)</th>
          </tr>
        </thead>
        <tbody id="historyBody"></tbody>
      </table>
    </div>
  </section>

  <aside class="card">
    <div style="font-weight:700;margin-bottom:10px;">風報比下單面板</div>

    <div class="grid-2">
      <div class="field">
        <label>倉位方式</label>
        <select id="sizeMode">
          <option value="risk">依最大風險金額</option>
          <option value="shares">固定股數</option>
        </select>
      </div>
      <div class="field">
        <label id="sizeLabel">風險金額 (元)</label>
        <input id="sizeValue" type="number" value="5000" min="100" step="100" />
      </div>
    </div>

    <div class="grid-2">
      <div class="field">
        <label>止損幅度 (%)</label>
        <input id="slPct" type="number" value="1.2" min="0.1" step="0.1" />
      </div>
      <div class="field">
        <label>風報比 (1 : X)</label>
        <select id="rrRatio">
          <option value="1">1 : 1</option>
          <option value="1.5">1 : 1.5</option>
          <option value="2">1 : 2</option>
          <option value="3" selected>1 : 3</option>
          <option value="4">1 : 4</option>
        </select>
      </div>
    </div>

    <div class="grid-2">
      <div class="field">
        <label>手續費折數 (如 2.8)</label>
        <input id="feeDiscount" type="number" value="2.8" min="0.5" max="10" step="0.1" />
      </div>
      <div class="field">
        <label>當沖證交稅 (%)</label>
        <input id="taxPct" type="number" value="0.15" min="0" step="0.01" />
      </div>
    </div>

    <div class="preview-box" id="orderPreview">等待報價載入...</div>

    <div class="grid-2" style="margin-top:8px;">
      <button class="btn-long" id="btnLong">做多進場</button>
      <button class="btn-short" id="btnShort">做空進場</button>
    </div>
    <button class="btn-close" id="btnClosePos" style="width:100%;margin-top:8px;" disabled>市價平倉</button>

    <div class="preview-box" id="posBox" style="margin-top:12px;">目前無持倉</div>
  </aside>
</main>

<!-- Worker 設定視窗 -->
<div class="modal-bg" id="settingsModal">
  <div class="modal">
    <div style="font-weight:700;margin-bottom:10px;">Cloudflare Worker 設定</div>
    <div class="field">
      <label>Worker 網址（勿加結尾斜線）</label>
      <input id="cfgUrl" type="text" placeholder="https://taiwan-stock-operate2.fung3388.workers.dev" />
    </div>
    <div class="field">
      <label>ACCESS_TOKEN（選填，沒設可留空）</label>
      <input id="cfgToken" type="password" placeholder="留空表示不送出驗證" />
    </div>
    <div class="field">
      <label>輪詢間隔 (秒)</label>
      <input id="cfgInterval" type="number" value="5" min="2" max="60" />
    </div>
    <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:12px;">
      <button id="btnCloseSettings">取消</button>
      <button class="btn-primary" id="btnSaveSettings">儲存並重連</button>
    </div>
  </div>
</div>

<script>
const DEFAULT_WORKER = "https://taiwan-stock-operate2.fung3388.workers.dev";
const PRESET_TICKERS = [
  { code: "2330", name: "台積電", base: 1080 },
  { code: "2317", name: "鴻海", base: 205 },
  { code: "2454", name: "聯發科", base: 1380 },
  { code: "2468", name: "華經", base: 45 },
  { code: "0050", name: "元大台灣50", base: 195 },
  { code: "2603", name: "長榮", base: 215 },
  { code: "00930", name: "永豐ESG低碳高息", base: 19.5 }
];

// 內建完整台股清單（共 __COUNT__ 檔，來源：股票代號.xlsx）
const ALL_STOCKS = __STOCK_JSON__;
const STOCK_MAP = Object.fromEntries(ALL_STOCKS);

let workerCfg = JSON.parse(localStorage.getItem("tw_dt_worker_cfg") || "null") || {
  url: DEFAULT_WORKER,
  token: "",
  intervalSec: 5
};

let state = {
  symbol: "2330",
  symbolName: "台積電",
  mode: "live",       // live | sim
  source: "fugle",    // fugle | twse
  speed: 1,
  bars: [],
  curPrice: 1080,
  equity: 1000000,
  realized: 0,
  position: null,
  history: [],
  simTimer: null,
  liveTimer: null
};

const $ = (id) => document.getElementById(id);

function setStatus(text, type) {
  const b = $("statusBadge");
  b.textContent = text;
  b.className = "badge " + (type || "");
}

function showBanner(msg) {
  $("bannerText").textContent = msg;
  $("banner").style.display = "flex";
}
function hideBanner() {
  $("banner").style.display = "none";
}

function initTickers() {
  const sel = $("tickerSelect");
  sel.innerHTML = "";
  PRESET_TICKERS.forEach(t => {
    const opt = document.createElement("option");
    opt.value = t.code;
    opt.textContent = `${t.code} ${t.name}`;
    sel.appendChild(opt);
  });
  sel.value = state.symbol;
}

function seedBars(basePrice) {
  state.bars = [];
  let p = basePrice;
  for (let i = 0; i < 45; i++) {
    const open = p;
    const chg = (Math.random() - 0.495) * p * 0.004;
    const close = +(open + chg).toFixed(2);
    const high = +(Math.max(open, close) + Math.random() * p * 0.002).toFixed(2);
    const low = +(Math.min(open, close) - Math.random() * p * 0.002).toFixed(2);
    const vol = Math.floor(50 + Math.random() * 250);
    state.bars.push({ open, high, low, close, vol });
    p = close;
  }
  state.curPrice = state.bars[state.bars.length - 1].close;
}

function selectSymbol(input) {
  let code = String(input || "").trim().toUpperCase();
  if (!code) return;
  // 若使用者輸入的是中文股名，反查代號
  if (!STOCK_MAP[code]) {
    const hit = ALL_STOCKS.find(([c, n]) => n === code || n.includes(code));
    if (hit) code = hit[0];
  }
  const preset = PRESET_TICKERS.find(t => t.code === code);
  state.symbol = code;
  state.symbolName = STOCK_MAP[code] || (preset ? preset.name : "自訂");
  if ($("tickerSelect").querySelector(`option[value="${code}"]`)) {
    $("tickerSelect").value = code;
  }
  $("customTicker").value = "";
  $("searchDropdown").style.display = "none";
  seedBars(preset ? preset.base : 100);
  if (state.mode === "live") {
    fetchLiveQuote();
  }
  renderAll();
}

function renderSearchDropdown(query) {
  const dd = $("searchDropdown");
  const q = String(query || "").trim().toUpperCase();
  if (!q) {
    dd.style.display = "none";
    return;
  }
  const matches = ALL_STOCKS.filter(([c, n]) => c.includes(q) || n.toUpperCase().includes(q)).slice(0, 20);
  if (!matches.length) {
    dd.style.display = "none";
    return;
  }
  dd.innerHTML = matches.map(([c, n]) =>
    `<div class="search-item" data-code="${c}"><span class="s-code">${c}</span><span>${n}</span></div>`
  ).join("");
  dd.style.display = "block";
  dd.querySelectorAll(".search-item").forEach(el => {
    el.addEventListener("click", () => selectSymbol(el.dataset.code));
  });
}

function parseQuotePrice(json) {
  const candidates = [
    json?.price,
    json?.lastPrice,
    json?.closePrice,
    json?.tradePrice,
    json?.lastTrade?.price,
    json?.data?.price,
    json?.data?.lastPrice,
    json?.data?.lastTrade?.price,
    json?.msgArray?.[0]?.z
  ];
  for (const c of candidates) {
    const n = Number(c);
    if (Number.isFinite(n) && n > 0) return n;
  }
  return null;
}

async function fetchLiveQuote() {
  if (state.mode !== "live") return;
  const baseUrl = (workerCfg.url || DEFAULT_WORKER).replace(/\/+$/, "");
  const endpoint = state.source === "twse"
    ? `${baseUrl}/quote?symbol=${encodeURIComponent(state.symbol)}&src=twse`
    : `${baseUrl}/quote?symbol=${encodeURIComponent(state.symbol)}`;

  setStatus("連線中...", "");
  try {
    const headers = {};
    if (workerCfg.token) headers["Authorization"] = `Bearer ${workerCfg.token}`;
    const res = await fetch(endpoint, { headers });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const price = parseQuotePrice(data);
    if (!price) {
      throw new Error("無法解析報價欄位（非盤中或欄位不同）");
    }
    hideBanner();
    setStatus(`已連線 (${state.source.toUpperCase()})`, "ok");

    const last = state.bars[state.bars.length - 1];
    state.curPrice = price;
    if (last && Math.abs(last.close - price) / price < 0.15) {
      last.close = price;
      last.high = Math.max(last.high, price);
      last.low = Math.min(last.low, price);
      last.vol += 1;
    } else {
      seedBars(price);
    }
    checkAutoSLTP(price, price);
    renderAll();
  } catch (err) {
    setStatus("連線錯誤", "err");
    showBanner(`無法取得即時報價：${err.message}（若在預覽視窗出現 Failed to fetch，請上傳至 GitHub Pages 再開啟）`);
  }
}

function stepSimBar() {
  const last = state.bars[state.bars.length - 1];
  const open = last ? last.close : state.curPrice;
  const chg = (Math.random() - 0.495) * open * 0.0055;
  const close = Math.max(1, +(open + chg).toFixed(2));
  const high = +(Math.max(open, close) + Math.random() * open * 0.003).toFixed(2);
  const low = Math.max(1, +(Math.min(open, close) - Math.random() * open * 0.003).toFixed(2));
  const vol = Math.floor(80 + Math.random() * 320);
  state.bars.push({ open, high, low, close, vol });
  if (state.bars.length > 90) state.bars.shift();
  state.curPrice = close;
  checkAutoSLTP(high, low);
  renderAll();
}

function calcCosts(entry, exit, shares) {
  const discount = (Number($("feeDiscount").value) || 2.8) / 10;
  const taxRate = (Number($("taxPct").value) || 0.15) / 100;
  const buyFee = Math.max(20, Math.round(entry * shares * 0.001425 * discount));
  const sellFee = Math.max(20, Math.round(exit * shares * 0.001425 * discount));
  const tax = Math.round(exit * shares * taxRate);
  return buyFee + sellFee + tax;
}

function getOrderPlan() {
  const p = state.curPrice || 0;
  const slPct = (Number($("slPct").value) || 1.2) / 100;
  const rr = Number($("rrRatio").value) || 3;
  const sizeMode = $("sizeMode").value;
  const sizeVal = Number($("sizeValue").value) || 0;

  let shares = 1000;
  if (p > 0) {
    if (sizeMode === "risk") {
      const riskPerShare = Math.max(0.01, p * slPct);
      shares = Math.max(1000, Math.floor(sizeVal / riskPerShare / 1000) * 1000);
    } else {
      shares = Math.max(1000, Math.floor(sizeVal / 1000) * 1000);
    }
  }
  return { p, slPct, rr, shares };
}

function enterPosition(side) {
  if (state.position) return alert("已有持倉，請先平倉。");
  const { p, slPct, rr, shares } = getOrderPlan();
  if (!p) return;
  const sl = side === "long" ? +(p * (1 - slPct)).toFixed(2) : +(p * (1 + slPct)).toFixed(2);
  const tp = side === "long" ? +(p * (1 + slPct * rr)).toFixed(2) : +(p * (1 - slPct * rr)).toFixed(2);
  state.position = {
    symbol: state.symbol,
    side,
    shares,
    entry: p,
    sl,
    tp,
    rr
  };
  renderAll();
}

function closePosition(exitPrice, reason = "市價平倉") {
  const pos = state.position;
  if (!pos) return;
  const gross = pos.side === "long"
    ? (exitPrice - pos.entry) * pos.shares
    : (pos.entry - exitPrice) * pos.shares;
  const cost = calcCosts(pos.entry, exitPrice, pos.shares);
  const net = Math.round(gross - cost);
  state.realized += net;
  state.equity += net;
  state.history.unshift({
    symbol: pos.symbol,
    side: pos.side === "long" ? "做多" : "做空",
    shares: pos.shares,
    entry: pos.entry,
    exit: exitPrice,
    sl: pos.sl,
    tp: pos.tp,
    net,
    reason
  });
  state.position = null;
  renderAll();
}

function checkAutoSLTP(high, low) {
  const pos = state.position;
  if (!pos) return;
  if (pos.side === "long") {
    if (low <= pos.sl) closePosition(pos.sl, "觸及止損");
    else if (high >= pos.tp) closePosition(pos.tp, "觸及止盈");
  } else {
    if (high >= pos.sl) closePosition(pos.sl, "觸及止損");
    else if (low <= pos.tp) closePosition(pos.tp, "觸及止盈");
  }
}

function resetAccount() {
  state.equity = 1000000;
  state.realized = 0;
  state.position = null;
  state.history = [];
  renderAll();
}

function restartTimers() {
  clearInterval(state.simTimer);
  clearInterval(state.liveTimer);
  $("simControls").style.display = state.mode === "sim" ? "flex" : "none";
  $("dataSource").disabled = state.mode !== "live";

  if (state.mode === "sim") {
    hideBanner();
    setStatus("模擬練習中", "sim");
    if (state.speed > 0) {
      state.simTimer = setInterval(stepSimBar, Math.round(1500 / state.speed));
    }
  } else {
    fetchLiveQuote();
    const ms = Math.max(2000, (Number(workerCfg.intervalSec) || 5) * 1000);
    state.liveTimer = setInterval(fetchLiveQuote, ms);
  }
}

function drawChart() {
  const canvas = $("chart");
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);

  const w = rect.width, h = rect.height;
  ctx.clearRect(0, 0, w, h);

  const bars = state.bars;
  if (!bars.length) return;
  const padR = 64, padT = 16, padB = 22;
  const chartW = w - padR;
  const chartH = h - padT - padB;

  let minP = Math.min(...bars.map(b => b.low));
  let maxP = Math.max(...bars.map(b => b.high));
  if (state.position) {
    minP = Math.min(minP, state.position.sl, state.position.tp);
    maxP = Math.max(maxP, state.position.sl, state.position.tp);
  }
  const range = Math.max(0.01, maxP - minP);
  const yOf = (p) => padT + ((maxP - p) / range) * chartH;
  const stepX = chartW / bars.length;

  bars.forEach((b, i) => {
    const x = i * stepX + stepX / 2;
    const isUp = b.close >= b.open;
    const color = isUp ? "#ef4444" : "#22c55e";
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(x, yOf(b.high));
    ctx.lineTo(x, yOf(b.low));
    ctx.stroke();

    const yO = yOf(b.open), yC = yOf(b.close);
    const bodyH = Math.max(2, Math.abs(yC - yO));
    ctx.fillRect(x - stepX * 0.32, Math.min(yO, yC), Math.max(2, stepX * 0.64), bodyH);
  });

  function drawMA(period, color) {
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    let started = false;
    for (let i = period - 1; i < bars.length; i++) {
      let sum = 0;
      for (let j = i - period + 1; j <= i; j++) sum += bars[j].close;
      const x = i * stepX + stepX / 2;
      const y = yOf(sum / period);
      if (!started) { ctx.moveTo(x, y); started = true; }
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
    ctx.lineWidth = 1;
  }
  if ($("showMA5").checked) drawMA(5, "#facc15");
  if ($("showMA20").checked) drawMA(20, "#38bdf8");

  function drawHLine(price, color, label) {
    const y = yOf(price);
    ctx.save();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = color;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(chartW, y);
    ctx.stroke();
    ctx.fillStyle = color;
    ctx.font = "11px sans-serif";
    ctx.fillText(`${label} ${price}`, chartW + 4, y + 4);
    ctx.restore();
  }
  drawHLine(state.curPrice, "#94a3b8", "現");
  if (state.position) {
    drawHLine(state.position.entry, "#38bdf8", "進");
    drawHLine(state.position.sl, "#ef4444", "SL");
    drawHLine(state.position.tp, "#22c55e", "TP");
  }
}

function renderAll() {
  $("curSymbol").textContent = `${state.symbol} ${state.symbolName}`;
  $("curPrice").textContent = state.curPrice.toFixed(2);
  const last = state.bars[state.bars.length - 1];
  if (last) {
    $("ohlcText").textContent = `O ${last.open}  H ${last.high}  L ${last.low}  C ${last.close}`;
  }

  const { p, slPct, rr, shares } = getOrderPlan();
  const longSL = (p * (1 - slPct)).toFixed(2);
  const longTP = (p * (1 + slPct * rr)).toFixed(2);
  $("orderPreview").innerHTML = `
    預計下單：<b>${shares.toLocaleString()} 股</b><br/>
    做多參考 → 止損 <b style="color:var(--down)">${longSL}</b> / 止盈 <b style="color:var(--up)">${longTP}</b><br/>
    風報比：<b>1 : ${rr}</b>（止損 ${ (slPct*100).toFixed(1) }%）
  `;

  let unrealized = 0;
  if (state.position) {
    const pos = state.position;
    const gross = pos.side === "long"
      ? (state.curPrice - pos.entry) * pos.shares
      : (pos.entry - state.curPrice) * pos.shares;
    unrealized = Math.round(gross - calcCosts(pos.entry, state.curPrice, pos.shares));
    $("posBox").innerHTML = `
      <b>${pos.symbol} ${pos.side === "long" ? "做多" : "做空"}</b> ${pos.shares.toLocaleString()} 股<br/>
      進場：${pos.entry}｜SL：${pos.sl}｜TP：${pos.tp}<br/>
      預估淨損益：<b style="color:${unrealized>=0?'var(--up)':'var(--down)'}">${unrealized.toLocaleString()} 元</b>
    `;
    $("btnClosePos").disabled = false;
  } else {
    $("posBox").textContent = "目前無持倉";
    $("btnClosePos").disabled = true;
  }

  $("mEquity").textContent = (state.equity + unrealized).toLocaleString();
  $("mUnrealized").textContent = unrealized.toLocaleString();
  $("mRealized").textContent = state.realized.toLocaleString();
  const wins = state.history.filter(h => h.net > 0).length;
  $("mTrades").textContent = state.history.length;
  $("mWinRate").textContent = state.history.length
    ? `${Math.round((wins / state.history.length) * 100)}%`
    : "0%";

  $("historyBody").innerHTML = state.history.slice(0, 15).map(h => `
    <tr>
      <td>${h.symbol}</td>
      <td>${h.side}</td>
      <td>${h.shares.toLocaleString()}</td>
      <td>${h.entry}</td>
      <td>${h.exit}</td>
      <td>${h.sl} / ${h.tp}</td>
      <td style="color:${h.net>=0?'var(--up)':'var(--down)'}">${h.net.toLocaleString()} (${h.reason})</td>
    </tr>
  `).join("");

  drawChart();
}

function bindEvents() {
  $("tickerSelect").addEventListener("change", (e) => selectSymbol(e.target.value));
  $("btnCustomTicker").addEventListener("click", () => selectSymbol($("customTicker").value));
  $("customTicker").addEventListener("input", (e) => renderSearchDropdown(e.target.value));
  $("customTicker").addEventListener("keydown", (e) => {
    if (e.key === "Enter") selectSymbol($("customTicker").value);
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-wrap")) {
      $("searchDropdown").style.display = "none";
    }
  });

  $("dataMode").addEventListener("change", (e) => {
    state.mode = e.target.value;
    restartTimers();
  });
  $("dataSource").addEventListener("change", (e) => {
    state.source = e.target.value;
    if (state.mode === "live") fetchLiveQuote();
  });

  $("btnFallbackSim").addEventListener("click", () => {
    state.mode = "sim";
    $("dataMode").value = "sim";
    restartTimers();
  });

  $("sizeMode").addEventListener("change", (e) => {
    $("sizeLabel").textContent = e.target.value === "risk" ? "風險金額 (元)" : "股數 (千股倍數)";
    $("sizeValue").value = e.target.value === "risk" ? 5000 : 1000;
    renderAll();
  });
  ["sizeValue", "slPct", "rrRatio", "feeDiscount", "taxPct", "showMA5", "showMA20"].forEach(id => {
    $(id).addEventListener("input", renderAll);
    $(id).addEventListener("change", renderAll);
  });

  $("btnLong").addEventListener("click", () => enterPosition("long"));
  $("btnShort").addEventListener("click", () => enterPosition("short"));
  $("btnClosePos").addEventListener("click", () => closePosition(state.curPrice, "手動平倉"));
  $("btnReset").addEventListener("click", resetAccount);
  $("btnNextBar").addEventListener("click", stepSimBar);

  document.querySelectorAll("#simControls button[data-speed]").forEach(btn => {
    btn.addEventListener("click", () => {
      state.speed = Number(btn.dataset.speed);
      restartTimers();
    });
  });

  $("btnOpenSettings").addEventListener("click", () => {
    $("cfgUrl").value = workerCfg.url || DEFAULT_WORKER;
    $("cfgToken").value = workerCfg.token || "";
    $("cfgInterval").value = workerCfg.intervalSec || 5;
    $("settingsModal").style.display = "flex";
  });
  $("btnCloseSettings").addEventListener("click", () => {
    $("settingsModal").style.display = "none";
  });
  $("btnSaveSettings").addEventListener("click", () => {
    workerCfg = {
      url: ($("cfgUrl").value || DEFAULT_WORKER).trim().replace(/\/+$/, ""),
      token: $("cfgToken").value.trim(),
      intervalSec: Math.max(2, Number($("cfgInterval").value) || 5)
    };
    localStorage.setItem("tw_dt_worker_cfg", JSON.stringify(workerCfg));
    $("settingsModal").style.display = "none";
    if (state.mode === "live") restartTimers();
  });

  window.addEventListener("resize", drawChart);
}

initTickers();
seedBars(PRESET_TICKERS[0].base);
bindEvents();
restartTimers();
renderAll();
</script>
</body>
</html>
"""

final_html = html_template.replace("__COUNT__", str(len(stock_list))).replace("__STOCK_JSON__", stock_json)

out_path = "taiwan-day-trade-simulator.html"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(final_html)

print("Saved:", out_path, "Size:", len(final_html), "bytes")
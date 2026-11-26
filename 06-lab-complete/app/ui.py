"""Interactive Demo Web UI served at GET / for Production AI Agent."""

DEMO_UI_HTML = """<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Production AI Agent — Day 14 Demo</title>
  <style>
    :root {
      --bg: #0b1020;
      --panel: #131a2e;
      --border: #253052;
      --text: #e6ecf8;
      --muted: #93a3c6;
      --accent: #4f8cff;
      --ok: #22c55e;
      --warn: #f59e0b;
      --err: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: radial-gradient(circle at top right, #182347, var(--bg) 55%);
      color: var(--text);
      min-height: 100vh;
      padding: 28px 16px;
    }
    .wrap { max-width: 880px; margin: 0 auto; display: grid; gap: 16px; }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px 20px;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.25);
    }
    .header { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }
    h1 { margin: 0; font-size: 20px; letter-spacing: -0.01em; }
    .sub { color: var(--muted); font-size: 13px; margin-top: 4px; }
    .badges { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .badge {
      font-size: 12px;
      font-weight: 600;
      padding: 5px 10px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: #0f1629;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--muted); }
    .dot.ok { background: var(--ok); box-shadow: 0 0 8px var(--ok); }
    .dot.err { background: var(--err); box-shadow: 0 0 8px var(--err); }
    label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 6px; font-weight: 600; }
    .row { display: flex; gap: 8px; align-items: center; }
    input, textarea {
      width: 100%;
      background: #0b1122;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 14px;
      outline: none;
    }
    input:focus, textarea:focus { border-color: var(--accent); }
    textarea { min-height: 76px; resize: vertical; font-family: inherit; }
    .actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
    button {
      border: 1px solid var(--border);
      background: #1b2645;
      color: var(--text);
      padding: 9px 14px;
      border-radius: 10px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
    }
    button:hover { filter: brightness(1.12); }
    button.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
    button.warn { background: #3b2811; border-color: #7c4a15; color: #fcd34d; }
    button.danger { background: #3b141a; border-color: #7f1d1d; color: #fca5a5; }
    .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
    .chip {
      font-size: 12px;
      padding: 4px 10px;
      border-radius: 999px;
      background: #0f1629;
      border: 1px solid var(--border);
      color: var(--muted);
      cursor: pointer;
    }
    .chip:hover { color: var(--text); border-color: var(--accent); }
    .log-list { display: grid; gap: 10px; max-height: 380px; overflow-y: auto; }
    .log-item {
      background: #0a0f1f;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 13px;
    }
    .log-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; font-size: 12px; color: var(--muted); }
    .status { font-weight: 700; padding: 2px 8px; border-radius: 6px; font-size: 11px; }
    .s-200 { background: rgba(34,197,94,.16); color: #4ade80; }
    .s-401, .s-402 { background: rgba(239,68,68,.16); color: #f87171; }
    .s-429 { background: rgba(245,158,11,.18); color: #fbbf24; }
    pre { margin: 0; white-space: pre-wrap; word-break: break-word; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: #cbd5e1; }
    a { color: #7db1ff; text-decoration: none; }
    a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card header">
      <div>
        <h1>Production AI Agent — Day 14 Live Demo</h1>
        <div class="sub">12-Factor · X-API-Key Auth · Redis Sliding-Window Rate Limit · Cost Guard · <a href="/docs" target="_blank">Swagger /docs</a></div>
      </div>
      <div class="badges">
        <span class="badge"><span id="dot-health" class="dot"></span><span id="txt-health">/health: checking...</span></span>
        <span class="badge"><span id="dot-ready" class="dot"></span><span id="txt-ready">/ready: checking...</span></span>
        <button type="button" onclick="refreshProbes()">Refresh</button>
      </div>
    </div>

    <div class="card">
      <label for="api-key">X-API-Key (nhập key đã cấu hình trên Render / local)</label>
      <div class="row" style="margin-bottom: 12px;">
        <input id="api-key" type="password" placeholder="Nhập X-API-Key của bạn..." autocomplete="off" />
        <button type="button" onclick="toggleKey()" style="white-space: nowrap;">Hiện/Ẩn</button>
      </div>

      <label for="question">Câu hỏi gửi tới POST /ask</label>
      <textarea id="question" placeholder="Ví dụ: What is deployment?">What is deployment?</textarea>
      <div class="chips">
        <span class="chip" onclick="setQ('What is deployment?')">What is deployment?</span>
        <span class="chip" onclick="setQ('What is Docker?')">What is Docker?</span>
        <span class="chip" onclick="setQ('How is health check used?')">Health check?</span>
      </div>

      <div class="actions">
        <button type="button" class="primary" onclick="sendAsk(true)">Ask Agent (200)</button>
        <button type="button" class="danger" onclick="sendAsk(false)">Test 401 (No Key)</button>
        <button type="button" class="warn" onclick="burstTest()">Test 429 (Burst 12x)</button>
        <button type="button" onclick="clearLogs()">Clear Log</button>
      </div>
    </div>

    <div class="card">
      <label>Kết quả gọi API trực tiếp</label>
      <div id="logs" class="log-list">
        <div class="log-item"><pre>Sẵn sàng — nhập X-API-Key rồi bấm Ask Agent hoặc Test 401 / Test 429.</pre></div>
      </div>
    </div>
  </div>

  <script>
    const logsEl = document.getElementById("logs");
    let firstLog = true;

    function toggleKey() {
      const el = document.getElementById("api-key");
      el.type = el.type === "password" ? "text" : "password";
    }
    function setQ(q) { document.getElementById("question").value = q; }
    function clearLogs() {
      logsEl.innerHTML = '<div class="log-item"><pre>Đã xoá log.</pre></div>';
      firstLog = true;
    }

    function addLog(label, status, bodyObj) {
      if (firstLog) { logsEl.innerHTML = ""; firstLog = false; }
      const item = document.createElement("div");
      item.className = "log-item";
      const cls = status === 200 ? "s-200" : status === 429 ? "s-429" : "s-401";
      const bodyStr = typeof bodyObj === "string" ? bodyObj : JSON.stringify(bodyObj, null, 2);
      item.innerHTML = `<div class="log-top"><span>${label} · ${new Date().toLocaleTimeString()}</span><span class="status ${cls}">HTTP ${status}</span></div><pre></pre>`;
      item.querySelector("pre").textContent = bodyStr;
      logsEl.prepend(item);
    }

    async function refreshProbes() {
      for (const [ep, dotId, txtId] of [["/health", "dot-health", "txt-health"], ["/ready", "dot-ready", "txt-ready"]]) {
        const dot = document.getElementById(dotId);
        const txt = document.getElementById(txtId);
        try {
          const r = await fetch(ep);
          const data = await r.json();
          dot.className = "dot " + (r.ok ? "ok" : "err");
          txt.textContent = `${ep}: ${r.status} (${r.ok ? (data.redis || data.status || "ok") : (data.detail || "error")})`;
        } catch (e) {
          dot.className = "dot err";
          txt.textContent = `${ep}: offline`;
        }
      }
    }

    async function callAsk(withKey, labelPrefix = "POST /ask") {
      const q = document.getElementById("question").value.trim() || "Hello";
      const headers = { "Content-Type": "application/json" };
      if (withKey) {
        const key = document.getElementById("api-key").value;
        if (key) headers["X-API-Key"] = key;
      }
      const r = await fetch("/ask", { method: "POST", headers, body: JSON.stringify({ question: q, user_id: "web-demo" }) });
      let payload;
      try { payload = await r.json(); } catch { payload = await r.text(); }
      addLog(withKey ? `${labelPrefix} (with key)` : `${labelPrefix} (no key)`, r.status, payload);
      return r.status;
    }

    async function sendAsk(withKey) {
      await callAsk(withKey);
    }

    async function burstTest() {
      for (let i = 1; i <= 12; i++) {
        const code = await callAsk(true, `Burst #${i}/12`);
        if (code === 429) break;
      }
    }

    refreshProbes();
  </script>
</body>
</html>
"""

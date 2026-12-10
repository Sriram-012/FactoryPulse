const SENSORS = [
  { key: "temperature", unit: "C", warn: 80, crit: 95 },
  { key: "vibration", unit: "mm/s", warn: 5, crit: 8 },
  { key: "pressure", unit: "bar", warn: 7, crit: 9 },
];
let selectedId = null;
let machinesCache = [];

async function api(path, options) {
  const res = await fetch(path, options);
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail || detail; } catch (e) {}
    throw new Error(detail);
  }
  return res.status === 204 ? null : res.json();
}

function toast(msg) {
  let el = document.getElementById("toast");
  if (!el) { el = document.createElement("div"); el.id = "toast"; document.body.appendChild(el); }
  el.textContent = msg;
  el.style.display = "block";
  setTimeout(() => { el.style.display = "none"; }, 3500);
}

function text(tag, cls, content) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  el.textContent = content;
  return el;
}

function renderMachines(machines) {
  const box = document.getElementById("machines");
  box.replaceChildren();
  machines.forEach((m) => {
    const card = document.createElement("div");
    card.className = "card " + m.status + (m.id === selectedId ? " selected" : "");
    card.onclick = () => { selectedId = m.id; refresh(); };
    const title = text("h4", "", m.name);
    card.append(title, text("div", "code", m.code + " - " + m.location));
    const st = text("span", "status " + m.status, m.status);
    const wrap = document.createElement("div");
    wrap.append(st, text("span", "tag", "SIMULATED"));
    card.append(wrap);
    SENSORS.forEach((s) => {
      const row = document.createElement("div");
      row.className = "reading";
      const v = m.latest_reading ? m.latest_reading[s.key].toFixed(1) + " " + s.unit : "no data";
      row.append(text("span", "", s.key), text("strong", "", v));
      card.append(row);
    });
    const actions = document.createElement("div");
    actions.className = "actions";
    const hot = text("button", "", "Simulate overheating");
    hot.onclick = (e) => { e.stopPropagation(); demo(m.id, "overheat", hot); };
    const cool = text("button", "secondary", "Cool down");
    cool.onclick = (e) => { e.stopPropagation(); demo(m.id, "cooldown", cool); };
    actions.append(hot, cool);
    card.append(actions);
    box.append(card);
  });
}

async function demo(id, action, btn) {
  btn.disabled = true;
  try {
    await api("/api/demo/machines/" + id + "/" + action, { method: "POST" });
    toast(action === "overheat" ? "Overheat command sent to simulator via MQTT" : "Cool down command sent");
  } catch (e) {
    toast("Failed: " + e.message);
  } finally {
    setTimeout(() => { btn.disabled = false; }, 1500);
  }
}

function drawChart(canvasId, points, sensor) {
  const c = document.getElementById(canvasId);
  const ctx = c.getContext("2d");
  const W = c.width, H = c.height, pad = 28;
  ctx.clearRect(0, 0, W, H);
  if (!points.length) return;
  const max = Math.max(sensor.crit * 1.1, ...points);
  const min = Math.min(0, ...points);
  const x = (i) => pad + (i * (W - pad - 6)) / Math.max(points.length - 1, 1);
  const y = (v) => H - 18 - ((v - min) / (max - min)) * (H - 30);
  ctx.font = "10px sans-serif";
  ctx.lineWidth = 1;
  [[sensor.warn, "#b7791f"], [sensor.crit, "#c53030"]].forEach(([v, color]) => {
    ctx.strokeStyle = color; ctx.setLineDash([4, 3]);
    ctx.beginPath(); ctx.moveTo(pad, y(v)); ctx.lineTo(W - 6, y(v)); ctx.stroke();
    ctx.fillStyle = color; ctx.fillText(String(v), 2, y(v) + 3);
  });
  ctx.setLineDash([]);
  ctx.strokeStyle = "#1f4e79"; ctx.lineWidth = 2;
  ctx.beginPath();
  points.forEach((v, i) => (i ? ctx.lineTo(x(i), y(v)) : ctx.moveTo(x(i), y(v))));
  ctx.stroke();
  ctx.fillStyle = "#64707d";
  ctx.fillText("0", 12, H - 15);
}

async function renderCharts() {
  const m = machinesCache.find((x) => x.id === selectedId);
  if (!m) return;
  document.getElementById("chartTitle").textContent = "Sensor history - " + m.name + " (" + m.code + ", simulated)";
  document.getElementById("chartHint").textContent = "Last 60 readings. Dashed lines: warning (amber) and critical (red) thresholds.";
  const rows = await api("/api/machines/" + m.id + "/readings?limit=60");
  SENSORS.forEach((s) => drawChart("c-" + s.key, rows.map((r) => r[s.key]), s));
}

async function renderAlerts() {
  const alerts = await api("/api/alerts?limit=15");
  const body = document.getElementById("alerts");
  body.replaceChildren();
  if (!alerts.length) {
    const tr = document.createElement("tr");
    const td = text("td", "muted", "No alerts.");
    td.colSpan = 6; tr.append(td); body.append(tr); return;
  }
  alerts.forEach((a) => {
    const m = machinesCache.find((x) => x.id === a.machine_id);
    const tr = document.createElement("tr");
    tr.append(
      text("td", "", new Date(a.created_at).toLocaleTimeString()),
      text("td", "", m ? m.code : String(a.machine_id)),
      text("td", "", a.sensor),
      text("td", "sev-" + a.severity, a.severity),
      text("td", "", a.resolved ? "resolved" : "active"),
      text("td", "", a.message)
    );
    body.append(tr);
  });
}

async function renderHealth() {
  const el = document.getElementById("health");
  try {
    const h = await api("/health");
    el.textContent = "API: " + h.status + " | Database: " + h.database + " | MQTT: " + h.mqtt;
  } catch (e) {
    el.textContent = "API unreachable";
  }
}

async function refresh() {
  try {
    machinesCache = await api("/api/machines");
    if (selectedId === null && machinesCache.length) selectedId = machinesCache[0].id;
    renderMachines(machinesCache);
    await Promise.all([renderCharts(), renderAlerts(), renderHealth()]);
  } catch (e) {
    document.getElementById("health").textContent = "API unreachable";
  }
}

refresh();
setInterval(refresh, 3000);

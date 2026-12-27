const $ = (id) => document.getElementById(id);
const COLORS = ["#2a78d6", "#1baf7a", "#eda100", "#4a3aa7", "#e34948", "#eb6834", "#888f9e"];
const charts = {};
let meta, latestData, requestNo = 0;

const money = (v) => "₹" + Math.round(v).toLocaleString("en-IN");
const shortMoney = (v) => {
  const a = Math.abs(v);
  if (a >= 1e7) return "₹" + (v / 1e7).toFixed(2) + " Cr";
  if (a >= 1e5) return "₹" + (v / 1e5).toFixed(2) + " L";
  return money(v);
};

function params() {
  const p = new URLSearchParams();
  ["start", "end", "category", "region"].forEach((k) => { if ($(k).value) p.set(k, $(k).value); });
  return p.toString();
}

async function refresh() {
  const mine = ++requestNo;            // purana slow response naye data ko overwrite na kare
  const query = params();
  $("export").href = "/api/export?" + query;
  document.body.classList.add("loading");
  try {
    const res = await fetch("/api/dashboard?" + query);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);
    if (mine !== requestNo) return;
    latestData = data;
    render(data);
  } catch (err) {
    if (mine !== requestNo) return;
    $("message").textContent = err.message;
    $("message").hidden = false;
  } finally {
    if (mine === requestNo) document.body.classList.remove("loading");
  }
}

function render(data) {
  $("message").hidden = data.kpis.orders > 0;
  $("message").textContent = "In filters ke liye koi delivered order nahi mila.";
  renderKpis(data.kpis, data.previous);
  renderCharts(data);
  renderTable(data.categories);
}

function renderKpis(k, prev) {
  const cards = [
    ["Revenue", "revenue", shortMoney], ["Profit", "profit", shortMoney],
    ["Orders", "orders", (v) => v.toLocaleString("en-IN")], ["Avg order value", "avg_order_value", money],
    ["Profit margin", "profit_margin", (v) => v.toFixed(1) + "%"], ["Return rate", "return_rate", (v) => v.toFixed(1) + "%"],
  ];
  $("kpis").innerHTML = cards.map(([label, key, format]) => {
    let note = "&nbsp;", cls = "";
    if (prev && prev[key]) {
      const isRate = key === "profit_margin" || key === "return_rate";
      const diff = isRate ? k[key] - prev[key] : (k[key] - prev[key]) / Math.abs(prev[key]) * 100;
      const good = key === "return_rate" ? diff <= 0 : diff >= 0;
      cls = good ? "up" : "down";
      note = `${diff >= 0 ? "▲" : "▼"} ${Math.abs(diff).toFixed(1)}${isRate ? " pts" : "%"} vs previous`;
    }
    return `<div class="card kpi"><span>${label}</span><strong>${format(k[key])}</strong><em class="${cls}">${note}</em></div>`;
  }).join("");
}

// Chart pehli baar banta hai, baad mein sirf data update hota hai (smooth animation)
function draw(id, type, labels, datasets, options = {}) {
  if (charts[id]) {
    charts[id].data.labels = labels;
    datasets.forEach((d, i) => Object.assign(charts[id].data.datasets[i], d));
    charts[id].update();
    return;
  }
  charts[id] = new Chart($(id), { type, data: { labels, datasets }, options: { responsive: true, maintainAspectRatio: false, ...options } });
}

const moneyTooltip = { callbacks: { label: (c) => `${c.dataset.label || c.label}: ${money(c.raw)}` } };
const moneyAxis = { ticks: { callback: (v) => shortMoney(v) } };

function clickToFilter(selectId) {
  return (event, hits, chart) => {
    if (!hits.length) return;
    const value = chart.data.labels[hits[0].index];
    $(selectId).value = $(selectId).value === value ? "" : value;
    refresh();
  };
}

function renderCharts(d) {
  const col = (rows, key) => rows.map((r) => r[key]);
  // har category/region ka rang filter ke baad bhi same rahe
  const colorFor = (list, name) => COLORS[list.indexOf(name) % COLORS.length];

  draw("monthly", "line", col(d.monthly, "month"), [
    { label: "Revenue", data: col(d.monthly, "revenue"), borderColor: COLORS[0], backgroundColor: COLORS[0] + "22", fill: true, tension: .3 },
    { label: "Profit", data: col(d.monthly, "profit"), borderColor: COLORS[1], backgroundColor: COLORS[1], tension: .3 },
  ], { interaction: { mode: "index", intersect: false }, plugins: { tooltip: moneyTooltip }, scales: { y: { ...moneyAxis, beginAtZero: true } } });

  draw("categories", "doughnut", col(d.categories, "category"), [
    { label: "", data: col(d.categories, "revenue"), backgroundColor: col(d.categories, "category").map((n) => colorFor(meta.categories, n)), borderWidth: 1 },
  ], { onClick: clickToFilter("category"), plugins: { legend: { position: "right" }, tooltip: moneyTooltip } });

  draw("products", "bar", col(d.top_products, "product"), [
    { label: "Revenue", data: col(d.top_products, "revenue"), backgroundColor: COLORS[0], borderRadius: 4 },
  ], { indexAxis: "y", plugins: { legend: { display: false }, tooltip: moneyTooltip }, scales: { x: moneyAxis } });

  draw("regions", "bar", col(d.regions, "region"), [
    { label: "Revenue", data: col(d.regions, "revenue"), backgroundColor: COLORS[3], borderRadius: 4 },
  ], { onClick: clickToFilter("region"), plugins: { legend: { display: false }, tooltip: moneyTooltip }, scales: { y: { ...moneyAxis, beginAtZero: true } } });

  draw("payments", "bar", col(d.payments, "payment_method"), [
    { label: "Orders", data: col(d.payments, "orders"), backgroundColor: COLORS[1], borderRadius: 4 },
  ], { plugins: { legend: { display: false } } });

  const statusColor = { Delivered: COLORS[1], Returned: COLORS[2], Cancelled: COLORS[4] };
  draw("status", "pie", col(d.status, "status"), [
    { data: col(d.status, "orders"), backgroundColor: col(d.status, "status").map((s) => statusColor[s]), borderWidth: 1 },
  ], { plugins: { legend: { position: "right" } } });
}

function renderTable(rows) {
  $("table").innerHTML = rows.map((r) => `<tr><td>${r.category}</td><td>${r.orders.toLocaleString("en-IN")}</td>
    <td>${r.units.toLocaleString("en-IN")}</td><td>${money(r.revenue)}</td><td>${money(r.profit)}</td>
    <td>${(r.profit / r.revenue * 100).toFixed(1)}%</td></tr>`).join("") || '<tr><td colspan="6">No data</td></tr>';
}

function setPreset(preset) {
  const iso = (d) => d.toISOString().slice(0, 10);
  if (preset === "all") { $("start").value = ""; $("end").value = ""; }
  else if (preset.length === 4) { $("start").value = `${preset}-01-01`; $("end").value = `${preset}-12-31`; }
  else {
    const from = new Date(meta.max_date + "T00:00:00Z");
    from.setUTCDate(from.getUTCDate() - (Number(preset) - 1));
    $("start").value = iso(from); $("end").value = meta.max_date;
  }
  markPreset(preset);
}

const markPreset = (name) => document.querySelectorAll("[data-preset]").forEach((b) => b.classList.toggle("active", b.dataset.preset === name));

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $("theme").textContent = theme === "dark" ? "Light mode" : "Dark mode";
  const css = getComputedStyle(document.documentElement);
  Chart.defaults.color = css.getPropertyValue("--muted").trim();
  Chart.defaults.borderColor = css.getPropertyValue("--border").trim();
  Object.keys(charts).forEach((id) => { charts[id].destroy(); delete charts[id]; });
  if (latestData) renderCharts(latestData);
}

async function init() {
  setTheme(localStorage.getItem("theme") || "light");
  meta = await (await fetch("/api/filters")).json();
  meta.categories.forEach((c) => $("category").add(new Option(c, c)));
  meta.regions.forEach((r) => $("region").add(new Option(r, r)));
  ["start", "end"].forEach((id) => { $(id).min = meta.min_date; $(id).max = meta.max_date; });

  $("subtitle").textContent = `Sample data · ${meta.min_date} to ${meta.max_date}`;
  const c = meta.cleaning;
  $("footer").textContent = `Data cleaning (Pandas): ${c.raw_rows} raw rows → ${c.clean_rows} clean rows · ${c.duplicates_removed} duplicates removed · ${c.invalid_quantity_removed} invalid quantities removed · ${c.missing_region_filled} missing regions filled · ${c.category_names_fixed} category names fixed. Revenue & profit include delivered orders only.`;

  $("filters").addEventListener("change", (e) => {
    if (e.target.id === "start" || e.target.id === "end") markPreset("");
    refresh();
  });
  document.querySelectorAll("[data-preset]").forEach((b) => b.addEventListener("click", () => { setPreset(b.dataset.preset); refresh(); }));
  $("reset").addEventListener("click", () => { $("filters").reset(); markPreset("all"); refresh(); });
  $("theme").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("theme", next);
    setTheme(next);
  });
  refresh();
}

init();

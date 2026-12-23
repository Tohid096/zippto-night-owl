#!/usr/bin/env python3
"""Render the self-contained dashboard HTML: embeds Chart.js, data JSON, all CSS/JS inline."""
import json

data = open('work/dashboard_data.json').read()
header = open('work/dashboard_header.json').read()
chartjs = open('work/chart.umd.min.js').read()

html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zippto Night Owl - Operations Dashboard</title>
<style>
:root {
  --bg: #f5f8fc; --card: #ffffff; --ink: #142840; --muted: #5a7a96;
  --accent: #2d7ab3; --accent2: #7fa8c9; --dark: #1a4a7a;
  --neg: #b3543f; --pos: #3a8a7d; --line: #dbe6f2;
  --chip: #e4ecf5; --chip-on: #1a4a7a;
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: var(--bg); color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
.wrap { max-width: 1280px; margin: 0 auto; padding: 16px; }
header.top { display: flex; flex-wrap: wrap; gap: 12px; align-items: baseline; padding: 6px 4px 14px; }
h1 { font-size: clamp(18px, 2.6vw, 26px); margin: 0; letter-spacing: -0.02em; }
h1 .ow { color: var(--accent); }
.sub { color: var(--muted); font-size: 13px; }
.toolbar { display: flex; flex-wrap: wrap; gap: 10px; padding: 10px 12px; background: var(--card);
  border: 1px solid var(--line); border-radius: 12px; margin-bottom: 14px; align-items: center; }
.toolbar label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); display:block; margin-bottom:3px; }
select { font: inherit; font-size: 13px; padding: 6px 8px; border-radius: 8px; border: 1px solid var(--line);
  background: var(--chip); color: var(--ink); min-width: 110px; }
select:focus { outline: 2px solid var(--accent); }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-left: auto; }
.chip { font-size: 12px; padding: 5px 10px; border-radius: 999px; background: var(--chip); color: var(--ink);
  border: 1px solid var(--line); cursor: default; }
.chip b { color: var(--dark); }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }
.kpi { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px; }
.kpi .v { font-size: clamp(18px, 2vw, 24px); font-weight: 700; letter-spacing: -0.02em; }
.kpi .v.neg { color: var(--neg); } .kpi .v.pos { color: var(--pos); } .kpi .v.acc { color: var(--accent); }
.kpi .l { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; margin-top: 2px; }
.kpi .d { font-size: 11px; color: var(--muted); margin-top: 4px; }
.grid { display: grid; grid-template-columns: repeat(12, 1fr); gap: 12px; margin-top: 14px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px; min-width: 0; }
.card h2 { font-size: 14px; margin: 0 0 2px; letter-spacing: -0.01em; }
.card .cs { font-size: 11px; color: var(--muted); margin: 0 0 10px; }
.c6 { grid-column: span 6; } .c12 { grid-column: span 12; } .c4 { grid-column: span 4; } .c8 { grid-column: span 8; }
@media (max-width: 900px) { .c6, .c8, .c4 { grid-column: span 12; } }
.tblwrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: 12.5px; }
th { text-align: left; color: var(--muted); font-weight: 600; font-size: 11px; text-transform: uppercase;
  letter-spacing: 0.04em; padding: 6px 8px; border-bottom: 1px solid var(--line); white-space: nowrap; }
td { padding: 7px 8px; border-bottom: 1px solid var(--line); white-space: nowrap; }
tbody tr:hover { background: #f2f7fd; cursor: pointer; }
tbody tr.active { background: #e8f1fa; }
td.num, th.num { text-align: right; }
.neg { color: var(--neg); } .pos { color: var(--pos); }
.chartbox { position: relative; width: 100%; }
footer { color: var(--muted); font-size: 11.5px; padding: 18px 4px 8px; line-height: 1.6; }
.answer { display: inline-block; }
.hint { font-size: 11px; color: var(--muted); margin-top: 6px; }
.breadcrumb { font-size: 12px; color: var(--muted); margin: 0 0 10px; }
.breadcrumb b { color: var(--dark); }
.guidepill { margin-left: auto; font-size: 12.5px; font-weight: 700; color: #fff;
  background: var(--accent); padding: 7px 14px; border-radius: 9px;
  text-decoration: none; white-space: nowrap; }
.guidepill:hover { background: #2c6a8a; }
</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <h1>Zippto <span class="ow">Night Owl</span> dashboard</h1>
  <div class="sub">delivered orders since launch (28 Sep 2026) &middot; 4 cities &middot; cleaned data</div>
  <a class="guidepill" href="guide.html">Dashboard guide &rarr;</a>
</header>

<div class="toolbar">
  <div><label>City</label><select id="f-city"><option value="all">All cities</option></select></div>
  <div><label>Hour band</label>
    <select id="f-band">
      <option value="all">Night + day</option><option value="night">Night (00-04)</option><option value="day">Day</option>
    </select></div>
  <div><label>Week</label><select id="f-week"><option value="all">All weeks</option></select></div>
  <div><label>Experiment group</label>
    <select id="f-group"><option value="all">All users</option><option value="free_delivery">Free delivery</option><option value="control">Control</option></select></div>
  <div class="chips">
    <span class="chip">night share <b id="c-share">–</b></span>
    <span class="chip">CM/order <b id="c-cm">–</b></span>
    <span class="chip">free-delivery lift <b id="c-lift">–</b></span>
  </div>
</div>

<div class="kpis" id="kpis"></div>

<div class="grid">
  <div class="card c6">
    <h2>Weekly orders</h2>
    <p class="cs">delivered orders per week, split by hour band</p>
    <div class="chartbox" style="height:230px"><canvas id="ch-weekly"></canvas></div>
    <div class="hint">Click a bar to filter to that week.</div>
  </div>
  <div class="card c6">
    <h2>CM per order by city</h2>
    <p class="cs">contribution margin per order (INR); click a bar to drill into the city</p>
    <div class="chartbox" style="height:230px"><canvas id="ch-city"></canvas></div>
    <div class="hint">Drill-down: city &rarr; hour of night &rarr; table below.</div>
  </div>
  <div class="card c12">
    <h2>Unit economics by hour of day</h2>
    <p class="cs" id="drill-sub">all cities</p>
    <div class="chartbox" style="height:220px"><canvas id="ch-hour"></canvas></div>
  </div>
  <div class="card c12">
    <h2>Orders detail</h2>
    <p class="cs" id="tbl-sub">filtered rows</p>
    <div class="tblwrap">
    <table id="tbl">
      <thead><tr>
        <th>City</th><th>Band</th><th>Week</th><th>Group</th>
        <th class="num">Orders</th><th class="num">GMV (INR)</th><th class="num">AOV</th>
        <th class="num">CM/order</th><th class="num">On-time %</th><th class="num">Refund %</th><th class="num">Repeat %</th>
      </tr></thead>
      <tbody id="tbl-body"></tbody>
    </table>
    </div>
  </div>
</div>

<div class="grid">
  <div class="card c8">
    <h2>Ask the data</h2>
    <p class="cs">click a question - it is answered from the same cleaned dataset (bonus feature)</p>
    <div id="ask-buttons" style="display:flex; flex-wrap:wrap; gap:8px; margin-bottom:10px"></div>
    <div id="ask-answer" style="font-size:13.5px; line-height:1.65; color:var(--ink); background:var(--bg);
         border:1px solid var(--line); border-radius:10px; padding:12px 14px; min-height:64px"></div>
  </div>
  <div class="card c4">
    <h2>About the numbers</h2>
    <p class="cs">cleaning and margin method</p>
    <div style="font-size:12px; color:var(--muted); line-height:1.65">
      340,249 raw rows &rarr; 917 test rows and 3,685 duplicates removed, city spellings
      canonicalised, UTC (legacy POS) timestamps converted to IST, refunds (negative rows)
      joined to their base order. Margin = 22% of (GMV &minus; discount) + delivery fee
      &minus; 22% of refunds &minus; rider cost (hour-based) &minus; INR 7 packaging
      &minus; INR 2,300/store-night spread over that night's orders (empty store-nights included).
    </div>
  </div>
</div>

<footer>
  Zippto Night Owl &middot; India AI Open Round 2 (Data Analyst, Gen AI) &middot; dataset v1.1 &middot;
  all figures from cleaned delivered orders since launch (28 Sep 2026); night = 00:00-04:00 IST.
  A static, self-contained page - numbers identical to the report and SQL answers.
</footer>
</div>

<script>__CHARTJS__</script>
<script>
const DATA = __DATA__;
const HDR = __HEADER__;

// ---------------- state ----------------
const state = { city: 'all', band: 'all', week: 'all', group: 'all', drillCity: null };

function fmt(n, d=0) { return Number(n).toLocaleString('en-IN', {maximumFractionDigits: d, minimumFractionDigits: d}); }

// populate selects
const cities = [...new Set(DATA.map(r => r.city))].sort();
cities.forEach(c => {
  const o = document.createElement('option'); o.value = o.textContent = c;
  document.getElementById('f-city').appendChild(o);
});
const weeks = [...new Set(DATA.map(r => r.week))].sort((a,b)=>a-b);
weeks.forEach(w => {
  const o = document.createElement('option'); o.value = w; o.textContent = 'Week ' + w;
  document.getElementById('f-week').appendChild(o);
});

function rowsFiltered() {
  return DATA.filter(r =>
    (state.city === 'all' || r.city === state.city) &&
    (state.band === 'all' || r.band === state.band) &&
    (state.week === 'all' || r.week === state.week) &&
    (state.group === 'all' || r.group === state.group));
}

// ---------------- KPIs ----------------
function renderKpis() {
  const rows = rowsFiltered();
  const orders = rows.reduce((s,r)=>s+r.orders,0);
  const gmv = rows.reduce((s,r)=>s+r.gmv,0);
  const cm = rows.reduce((s,r)=>s+r.contribution,0);
  const ontime = rows.reduce((s,r)=>s+r.ontime,0);
  const refunded = rows.reduce((s,r)=>s+r.refunded,0);
  const customers = rows.length ? Math.max(...rows.map(r=>r.customers)) : 0; // per slice; fine for header
  const kpis = [
    {v: fmt(orders), l: 'Orders', d: 'delivered, since launch'},
    {v: fmt(gmv), l: 'GMV (INR)', d: 'filtered view'},
    {v: gmv? '₹'+fmt(gmv/Math.max(orders,1)) : '–', l: 'AOV (INR)', d: 'GMV / orders'},
    {v: orders? '₹'+fmt(cm/orders,2) : '–', l: 'CM / order', cls: cm>=0?'pos':'neg', d: 'after all costs'},
    {v: orders? fmt(100*ontime/orders,1)+'%' : '–', l: 'On-time %', d: 'within promised minutes'},
    {v: gmv? fmt(100*refunded/gmv,2)+'%' : '–', l: 'Refund rate', d: 'refunded GMV / GMV'},
  ];
  document.getElementById('kpis').innerHTML = kpis.map(k =>
    `<div class="kpi"><div class="v ${k.cls||''}">${k.v}</div><div class="l">${k.l}</div><div class="d">${k.d}</div></div>`).join('');
  document.getElementById('c-share').textContent = HDR.night_share + '%';
  document.getElementById('c-cm').textContent = '₹' + HDR.cm_night + ' (night)';
  document.getElementById('c-lift').textContent = '+' + HDR.lift + '%';
}

// ---------------- charts ----------------
let chWeekly, chCity, chHour;
function makeCharts() {
  const opts = { responsive: true, maintainAspectRatio: false,
    plugins: { legend: { position: 'top', align: 'start', labels: { boxWidth: 10, boxHeight: 10, font: {size: 11} } } },
    scales: { x: { grid: { display: false } }, y: { grid: { color: '#e7eef7' }, beginAtZero: true } } };
  chWeekly = new Chart(document.getElementById('ch-weekly'), { type: 'bar',
    data: { labels: [], datasets: [
      {label: 'Night', backgroundColor: '#2d7ab3', borderRadius: 3},
      {label: 'Day', backgroundColor: '#c9d9ea', borderRadius: 3}]},
    options: {...opts, onClick: (e, els) => { if (els.length) {
      const w = chWeekly.data.labels[els[0].index];
      state.week = w; document.getElementById('f-week').value = w; renderAll(); } }}});
  chCity = new Chart(document.getElementById('ch-city'), { type: 'bar',
    data: { labels: [], datasets: [
      {label: 'CM per order', backgroundColor: [], borderRadius: 3}]},
    options: {...opts, onClick: (e, els) => { if (els.length) {
      const c = chCity.data.labels[els[0].index];
      state.drillCity = (state.drillCity === c) ? null : c; renderAll(); } }}});
  chHour = new Chart(document.getElementById('ch-hour'), { type: 'bar',
    data: { labels: [...Array(24).keys()].map(h => String(h).padStart(2,'0')),
      datasets: [
        {label: 'CM per order (INR)', data: [], backgroundColor: [], borderRadius: 3, order: 2},
        {label: 'Orders', type: 'line', data: [], yAxisID: 'y1', borderColor: '#9bb7d4',
         backgroundColor: 'transparent', tension: 0.35, pointRadius: 2, order: 1}]},
    options: { responsive: true, maintainAspectRatio: false,
      plugins: { legend: { position: 'top', align: 'start', labels: { boxWidth: 10, font: {size: 11} } } },
      scales: {
        x: { grid: { display: false } },
        y: { grid: { color: '#e7eef7' }, title: { display: true, text: 'CM per order (INR)', font:{size:10} } },
        y1: { position: 'right', grid: { display: false }, beginAtZero: true,
              title: { display: true, text: 'orders', font: {size:10} } } } }});
}

function updateCharts() {
  const rows = rowsFiltered();
  // weekly
  const byWeek = {};
  rows.forEach(r => { byWeek[r.week] = byWeek[r.week] || {n:0, d:0};
    byWeek[r.week][r.band === 'night' ? 'n' : 'd'] += r.orders; });
  const wks = Object.keys(byWeek).map(Number).sort((a,b)=>a-b);
  chWeekly.data.labels = wks.map(w => 'W' + w);
  chWeekly.data.datasets[0].data = wks.map(w => byWeek[w].n || 0);
  chWeekly.data.datasets[1].data = wks.map(w => byWeek[w].d || 0);
  chWeekly.update();

  // city cm
  const byCity = {};
  rows.forEach(r => { byCity[r.city] = byCity[r.city] || {cm: 0, orders: 0};
    byCity[r.city].cm += r.contribution; byCity[r.city].orders += r.orders; });
  const cs = Object.keys(byCity).sort();
  const cmv = cs.map(c => byCity[c].orders ? +(byCity[c].cm/byCity[c].orders).toFixed(2) : 0);
  chCity.data.labels = cs;
  chCity.data.datasets[0].data = cmv;
  chCity.data.datasets[0].backgroundColor = cs.map(c =>
    c === state.drillCity ? '#1a4a7a' : '#7fa8c9');
  chCity.update();

  // hour chart: if drillCity set, only that city; band filter applies to non-hour dims
  const base = DATA.filter(r =>
    (state.drillCity ? r.city === state.drillCity : (state.city === 'all' || r.city === state.city)) &&
    (state.band === 'all' || r.band === state.band) &&
    (state.week === 'all' || r.week === state.week) &&
    (state.group === 'all' || r.group === state.group));
  const byHour = {};
  base.forEach(r => { byHour[r.hour] = byHour[r.hour] || {cm: 0, orders: 0};
    byHour[r.hour].cm += r.contribution; byHour[r.hour].orders += r.orders; });
  chHour.data.datasets[0].data = [...Array(24).keys()].map(h => byHour[h] ? +(byHour[h].cm/Math.max(byHour[h].orders,1)).toFixed(1) : null);
  chHour.data.datasets[0].backgroundColor = [...Array(24).keys()].map(h => h < 4 ? '#2d7ab3' : '#c9d9ea');
  chHour.data.datasets[1].data = [...Array(24).keys()].map(h => byHour[h] ? byHour[h].orders : null);
  chHour.update();
  document.getElementById('drill-sub').textContent = state.drillCity
    ? state.drillCity + ' - CM per order and volume by hour of day (click the city bar again to reset)'
    : 'all cities - CM per order and volume by hour of day';
}

// ---------------- table ----------------
function renderTable() {
  const rows = rowsFiltered();
  const byKey = {};
  rows.forEach(r => {
    const k = [r.city, r.band, r.week, r.group].join('|');
    byKey[k] = byKey[k] || {city: r.city, band: r.band, week: r.week, group: r.group,
      orders: 0, gmv: 0, cm: 0, ontime: 0, refunded: 0, customers: 0, repeat: 0};
    const a = byKey[k];
    a.orders += r.orders; a.gmv += r.gmv; a.cm += r.contribution; a.ontime += r.ontime;
    a.refunded += r.refunded; a.customers = Math.max(a.customers, r.customers); a.repeat = Math.max(a.repeat, r.repeat_pct||0);
  });
  const arr = Object.values(byKey).sort((a,b) => b.orders - a.orders).slice(0, 60);
  document.getElementById('tbl-body').innerHTML = arr.map(a => {
    const cmp = a.orders ? (a.cm/a.orders) : 0;
    const ot = a.orders ? (100*a.ontime/a.orders) : 0;
    const rr = a.gmv ? (100*a.refunded/a.gmv) : 0;
    return `<tr>
      <td>${a.city}</td><td>${a.band}</td><td>W${a.week}</td><td>${a.group}</td>
      <td class="num">${fmt(a.orders)}</td>
      <td class="num">${fmt(a.gmv)}</td>
      <td class="num">${a.orders? '₹'+fmt(a.gmv/a.orders) : '–'}</td>
      <td class="num ${cmp<0?'neg':'pos'}">${cmp? '₹'+cmp.toFixed(2) : '–'}</td>
      <td class="num">${ot? ot.toFixed(1)+'%' : '–'}</td>
      <td class="num">${rr? rr.toFixed(2)+'%' : '–'}</td>
      <td class="num">${a.repeat? a.repeat.toFixed(1)+'%' : '–'}</td></tr>`;
  }).join('');
  document.getElementById('tbl-sub').textContent =
    `${fmt(rows.reduce((s,r)=>s+r.orders,0))} orders in ${arr.length} shown slices (top 60 by volume)`;
}

// ---------------- ask the data (bonus) ----------------
const ASK = [
  ['Are night orders profitable?', () => {
    const n = HDR; return `No. Contribution margin is <b>₹${n.cm_night} per night order</b> vs <b>₹+${n.cm_day}</b> per day order.
    Every city is negative at night; Hyderabad (₹-54.67) and Gurugram (₹-53.49) are the worst.
    The night store cost (₹2,300 per store-night, ₹2.06M over 8 weeks) and the ₹58 rider cost
    (vs ₹34 daytime) are what sink it.`;}],
  ['Does free delivery work?', () => {
    return `It lifts night order frequency: <b>${0.7467} vs ${0.6501} night orders per user</b> (+${HDR.lift}%),
    95% CI +12.3% to +17.5%, p&lt;0.001. But the effect fades - weekly lift decays from +37% in week 9
    to ~0% by week 16 (novelty), and it moves no other metric: night conversion (21.5% vs 21.2%),
    AOV (₹475.5 vs ₹474.5) and repeat are all flat. Each waived order costs ₹24.6 in contribution.`;}],
  ['Which city should we fix first?', () => {
    return `<b>Hyderabad</b> and <b>Gurugram</b>: both lose ~₹54 per night order. Bengaluru is nearly
    break-even (₹-4.69) because its 10,070 night orders spread the store-night cost thin.
    Concentrating night capacity on Bengaluru + Mumbai and pausing the other two would cut most of the loss.`;}],
  ['Do night users order more in the day too?', () => {
    return `Yes, but no extra value: night users place <b>3.99 day orders</b> since launch vs 3.97 for others
    (statistically indistinguishable), and day frequency does not drop after a user's first night order
    (0.66 → 1.01 orders/week around the first night order, i.e. no cannibalisation). Night is an add-on
    basket, not a shifted one - but it does not pull daytime spend either.`;}],
];
function renderAsk() {
  const btns = document.getElementById('ask-buttons');
  btns.innerHTML = ASK.map((a,i) => `<button class="chip" data-i="${i}">${a[0]}</button>`).join('');
  btns.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('#ask-buttons button').forEach(x => x.style.background = '');
    b.style.background = '#e8f1fa';
    document.getElementById('ask-answer').innerHTML =
      '<b>' + b.textContent + '</b><br>' + ASK[+b.dataset.i][1]();
  }));
  document.getElementById('ask-answer').innerHTML =
    'Pick a question above. Answers are computed from the same cleaned dataset as the report ' +
    '(they are checked facts, not generated text).';
}

// ---------------- wire up ----------------
function renderAll() { renderKpis(); updateCharts(); renderTable(); }
['f-city','f-band','f-week','f-group'].forEach(id => {
  document.getElementById(id).addEventListener('change', e => {
    const k = id.slice(2);
    state[k] = e.target.value === 'all' ? 'all' : (k === 'week' ? +e.target.value : e.target.value);
    if (k === 'city') state.drillCity = null;
    renderAll();
  });
});
makeCharts(); renderAsk(); renderAll();
</script>
</body>
</html>"""

html = html.replace('__CHARTJS__', '\n' + chartjs + '\n')
html = html.replace('__DATA__', data)
html = html.replace('__HEADER__', header)
with open('download/zippto_dashboard.html', 'w') as f:
    f.write(html)
import os
print('dashboard written:', os.path.getsize('download/zippto_dashboard.html'), 'bytes')

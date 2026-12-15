const state = { data: null, current: null };

const fmt = n => (n === null || n === undefined) ? '—' : n.toLocaleString('en-IN');
const pct = p => (p > 0 ? '+' : '') + p.toFixed(1) + '%';

async function load() {
  const res = await fetch('data/summary.json', { cache: 'no-store' });
  state.data = await res.json();
  renderOverview();
}

function sparkline(values) {
  if (!values || values.length < 2) return '';
  const w = 72, h = 24, min = Math.min(...values), max = Math.max(...values);
  const span = max - min || 1;
  const pts = values.map((v, i) => `${(i / (values.length - 1)) * w},${h - ((v - min) / span) * (h - 2) - 1}`).join(' ');
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="#4cc2ff" stroke-width="1.5"/></svg>`;
}

function renderOverview() {
  const d = state.data;
  document.getElementById('totals').innerHTML = `
    <div class="stat"><b>${fmt(d.totals.views_latest_day)}</b><span>views, latest day</span></div>
    <div class="stat"><b>${d.totals.topics}</b><span>topics followed</span></div>
    <div class="stat"><b>${d.totals.history_days}</b><span>days of history</span></div>`;

  document.getElementById('movers').innerHTML = (d.movers || []).map(m => `
    <div class="mover">
      <div><b>${m.label}</b><small>${fmt(m.week.this_week)} this week vs ${fmt(m.week.last_week)} last week</small></div>
      <div class="delta ${m.week.pct >= 0 ? 'up' : 'down'}">${pct(m.week.pct)}</div>
    </div>`).join('') || '<p class="muted">Not enough history yet for a week-over-week comparison.</p>';

  document.getElementById('anomalies').innerHTML = (d.anomalies || []).map(a => `
    <div class="flag"><b>${a.label}</b> — ${fmt(a.views)} views on ${a.day}, ${a.z > 0 ? 'above' : 'below'} the usual ${fmt(Math.round(a.expected))} for a ${weekdayName(a.day)} (z ${a.z > 0 ? '+' : ''}${a.z}).</div>`
  ).join('') || '<p class="muted">No topic is more than two standard deviations from its normal day.</p>';

  document.getElementById('table').innerHTML = d.rows.map(r => `
    <div class="row" data-key="${r.key}">
      <div class="name">${r.label}<small>${r.group} · ${r.trend ? r.trend.label : 'no trend yet'}</small></div>
      <div class="num">${fmt(r.views)}<br><small class="${r.week && r.week.pct >= 0 ? 'up' : 'down'}">${r.week ? pct(r.week.pct) : '—'}</small></div>
      ${sparkline(r.spark)}
    </div>`).join('');
  document.querySelectorAll('.row').forEach(row => row.addEventListener('click', () => showTopic(row.dataset.key)));
}

function weekdayName(iso) {
  return ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][new Date(iso + 'T00:00:00').getDay()];
}

function showTopic(key) {
  const r = state.data.rows.find(x => x.key === key);
  if (!r) return;
  state.current = r;
  document.getElementById('topic-name').textContent = r.label;
  document.getElementById('topic-stats').innerHTML = `
    <div class="stat"><b>${fmt(r.views)}</b><span>views on ${r.day}</span></div>
    <div class="stat"><b>${fmt(Math.round(r.expected || 0))}</b><span>usual for a ${weekdayName(r.day)}</span></div>
    <div class="stat"><b>${r.z === null ? '—' : (r.z > 0 ? '+' : '') + r.z}</b><span>standard deviations</span></div>`;
  document.getElementById('chart').innerHTML = chart(r);
  document.getElementById('chart-note').textContent =
    `Thirty days to ${r.day}. The dashed line is what a day of that weekday usually gets. Week-over-week ${r.week ? pct(r.week.pct) : 'not available yet'}, trend ${r.trend ? r.trend.label : 'not available yet'}.`;
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('active', b.dataset.view === 'topic'));
  setView('topic');
}

function chart(r) {
  const v = r.spark || [];
  if (v.length < 2) return '<p class="muted">No chart yet.</p>';
  const w = 640, h = 220, pad = 28;
  const min = Math.min(...v, r.expected || Infinity), max = Math.max(...v);
  const span = (max - min) || 1;
  const x = i => pad + (i / (v.length - 1)) * (w - pad * 2);
  const y = val => h - pad - ((val - min) / span) * (h - pad * 2);
  const line = v.map((val, i) => `${x(i)},${y(val)}`).join(' ');
  const area = `${pad},${h - pad} ${line} ${w - pad},${h - pad}`;
  const expected = r.expected ? `<line x1="${pad}" x2="${w - pad}" y1="${y(r.expected)}" y2="${y(r.expected)}" stroke="#93a1b1" stroke-dasharray="4 4" stroke-width="1"/>` : '';
  const last = `<circle cx="${x(v.length - 1)}" cy="${y(v[v.length - 1])}" r="3.5" fill="#4cc2ff"/>`;
  return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Daily views for ${r.label}">
    <polygon points="${area}" fill="rgba(76,194,255,.12)"/>
    ${expected}
    <polyline points="${line}" fill="none" stroke="#4cc2ff" stroke-width="2"/>
    ${last}
    <text x="${pad}" y="${h - 6}" fill="#93a1b1" font-size="11">${v.length} days</text>
    <text x="${w - pad}" y="${h - 6}" fill="#93a1b1" font-size="11" text-anchor="end">${r.day}</text>
    <text x="${pad}" y="${pad - 10}" fill="#93a1b1" font-size="11">${fmt(max)} peak</text>
  </svg>`;
}

function setView(view) {
  ['overview', 'topic', 'method'].forEach(v => {
    document.getElementById('view-' + v).hidden = v !== view;
  });
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('active', b.dataset.view === view));
}

document.getElementById('tabs').addEventListener('click', e => {
  const btn = e.target.closest('button[data-view]');
  if (!btn) return;
  if (btn.dataset.view === 'topic' && !state.current) {
    const first = state.data && state.data.rows[0];
    if (first) return showTopic(first.key);
  }
  setView(btn.dataset.view);
});
document.getElementById('back').addEventListener('click', () => setView('overview'));
load();

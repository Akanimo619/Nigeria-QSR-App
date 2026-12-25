const navBenchmark = document.getElementById('navBenchmark');
const navInspector = document.getElementById('navInspector');
const benchmarkView = document.getElementById('benchmarkView');
const inspectorView = document.getElementById('inspectorView');

navBenchmark.onclick = () => {
  navBenchmark.classList.add('active');
  navInspector.classList.remove('active');
  benchmarkView.classList.remove('hidden');
  inspectorView.classList.add('hidden');
};

navInspector.onclick = () => {
  navInspector.classList.add('active');
  navBenchmark.classList.remove('active');
  inspectorView.classList.remove('hidden');
  benchmarkView.classList.add('hidden');
};

document.getElementById('sampleCsvBtn').onclick = () => {
  const rows = [
    'chain_name,review',
    '"Chicken Republic","The jollof rice and chicken were super fresh and hot, though the rider arrived 50 minutes late."',
    '"Dominos Pizza Nigeria","Pizza arrived hot in 25 minutes and my order was completely accurate!"',
    '"Kilimanjaro","The app debited me twice during checkout and my drink was missing from the pack."'
  ].join('\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([rows], { type: 'text/csv' }));
  a.download = 'nigerian_qsr_sample.csv';
  a.click();
};

let scoredRows = [];
const batchAlert = document.getElementById('batchAlert');

function showBatchError(msg) {
  batchAlert.textContent = msg;
  batchAlert.classList.remove('hidden');
}

function formatTag(s) {
  return '<span class="tag tag-' + s.replace(/\s+/g, '') + '">' + s + '</span>';
}

function renderDashboard(data) {
  const w = document.getElementById('welcomeOverview');
  if (w) w.classList.add('hidden');
  document.getElementById('benchmarkResults').classList.remove('hidden');
  document.getElementById('mTotal').textContent = data.total_analyzed;
  document.getElementById('mBrands').textContent = data.brand_comparison.length;
  document.getElementById('mUrgent').textContent = data.urgent_count;

  document.getElementById('brandCardsContainer').innerHTML = data.brand_comparison.map(b =>
    '<div class="brand-row-card"><div><strong>' + b.chain_name + '</strong><div class="subtext">' + b.total_reviews + ' reviews analyzed</div></div>' +
    '<div class="brand-pills"><span class="tag tag-Positive">+' + b.positive_mentions + ' Pos</span><span class="tag tag-Negative">-' + b.negative_mentions + ' Neg</span></div></div>'
  ).join('');

  document.getElementById('aspectBarsContainer').innerHTML = Object.entries(data.aspect_summary).map(([asp, c]) => {
    const m = c.Positive + c.Neutral + c.Negative;
    const p = m ? Math.round((c.Positive / m) * 100) : 0;
    const n = m ? Math.round((c.Negative / m) * 100) : 0;
    const u = m ? Math.max(0, 100 - p - n) : 0;
    return '<div class="asp-bar-item"><div class="asp-meta"><span>' + asp + ' (' + m + ')</span><span>' + p + '% Pos / ' + n + '% Neg</span></div>' +
      '<div class="multi-track"><div class="seg-pos" style="width:' + p + '%"></div><div class="seg-neu" style="width:' + u + '%"></div><div class="seg-neg" style="width:' + n + '%"></div></div></div>';
  }).join('');

  renderTable('ALL');
}

function renderTable(filter) {
  const rows = filter === 'ALL' ? scoredRows : scoredRows.filter(r => r.priority === filter);
  document.getElementById('triageTableBody').innerHTML = rows.map(r =>
    '<tr><td><strong>' + r.chain_name + '</strong></td><td>' + r.timestamp + '</td><td>' + r.text + '</td>' +
    '<td>' + formatTag(r.food_quality) + '</td><td>' + formatTag(r.delivery_logistics) + '</td>' +
    '<td>' + formatTag(r.order_accuracy) + '</td><td>' + formatTag(r.app_payment) + '</td><td><strong>' + r.routed_desk + '</strong></td></tr>'
  ).join('');
}

document.getElementById('priorityFilter').onchange = e => renderTable(e.target.value);

document.getElementById('fetchChainsBtn').onclick = async () => {
  batchAlert.classList.add('hidden');
  const ids = Array.from(document.querySelectorAll('#chainSelector input:checked')).map(el => el.value);
  if (!ids.length) return showBatchError('Select at least one QSR chain.');
  const btn = document.getElementById('fetchChainsBtn');
  btn.disabled = true;
  btn.textContent = 'Analyzing ' + ids.length + ' Chains...';
  try {
    const res = await fetch('/fetch-chains?app_ids=' + encodeURIComponent(ids.join(',')) + '&count_per_app=15');
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Fetch failed');
    scoredRows = data.results;
    renderDashboard(data);
  } catch (e) {
    showBatchError('Error: ' + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Run Live Chain Benchmark';
  }
};

document.getElementById('uploadCsvBtn').onclick = async () => {
  batchAlert.classList.add('hidden');
  const file = document.getElementById('csvInput').files[0];
  if (!file) return showBatchError('Select a CSV file first.');
  const btn = document.getElementById('uploadCsvBtn');
  btn.disabled = true;
  btn.textContent = 'Analyzing CSV...';
  const fd = new FormData();
  fd.append('file', file);
  try {
    const res = await fetch('/analyze-csv', { method: 'POST', body: fd });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'CSV failed');
    scoredRows = data.results;
    renderDashboard(data);
  } catch (e) {
    showBatchError('Error: ' + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Analyze CSV';
  }
};

document.getElementById('exportCsvBtn').onclick = () => {
  if (!scoredRows.length) return;
  const cols = ['chain_name','timestamp','text','food_quality','delivery_logistics','order_accuracy','app_payment','priority','routed_desk'];
  const csv = [cols.join(','), ...scoredRows.map(r => cols.map(c => '"' + String(r[c] || '').replace(/"/g, '""') + '"').join(','))].join('\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
  a.download = 'nigerian_qsr_cx_benchmark.csv';
  a.click();
};

async function runSingleInspection() {
  const text = document.getElementById('singleInput').value.trim();
  const alertEl = document.getElementById('singleAlert');
  alertEl.classList.add('hidden');
  if (!text) {
    alertEl.textContent = 'Enter a customer review first.';
    alertEl.classList.remove('hidden');
    return;
  }
  const btn = document.getElementById('inspectBtn');
  btn.disabled = true;
  btn.textContent = 'Analyzing Pillars...';
  try {
    const res = await fetch('/analyze-single', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Failed');
    document.getElementById('singleEmpty').classList.add('hidden');
    document.getElementById('singleOutput').classList.remove('hidden');
    document.getElementById('aspectCardsGrid').innerHTML = Object.entries(data.aspects).map(([asp, info]) =>
      '<div class="aspect-box"><span>' + asp + '</span>' + formatTag(info.sentiment) +
      (info.confidence > 0 ? ' <small>' + (info.confidence * 100).toFixed(1) + '%</small>' : '') + '</div>'
    ).join('');
    document.getElementById('outPriority').textContent = data.routing.priority;
    document.getElementById('outDesk').textContent = data.routing.desk;
    document.getElementById('outAction').textContent = data.routing.action;
  } catch (e) {
    alertEl.textContent = 'Error: ' + e.message;
    alertEl.classList.remove('hidden');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Analyze Service Pillars';
  }
}

document.getElementById('inspectBtn').onclick = runSingleInspection;
document.querySelectorAll('.preset-chip').forEach(b => {
  b.onclick = () => {
    document.getElementById('singleInput').value = b.dataset.review;
    runSingleInspection();
  };
});

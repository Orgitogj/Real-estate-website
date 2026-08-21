const PALETTE = {
  gold: '#D4A72C',
  goldLight: '#E5C45A',
  ink: '#0A0A0A',
  slate: '#6B7280',
  info: '#175CD3',
  success: '#16794C',
  danger: '#B42318',
  border: '#E5E5E5',
};

const SERIES_COLORS = [PALETTE.gold, PALETTE.ink, PALETTE.info, PALETTE.success, PALETTE.danger];
const DONUT_COLORS = [PALETTE.gold, PALETTE.ink, PALETTE.info, PALETTE.success, PALETTE.slate, PALETTE.danger];

const charts = new Map();

function money(value) {
  return '€' + Math.round(value).toLocaleString('de-DE');
}

function compact(value) {
  if (Math.abs(value) >= 1000000) return (value / 1000000).toFixed(1).replace('.0', '') + 'M';
  if (Math.abs(value) >= 1000) return (value / 1000).toFixed(1).replace('.0', '') + 'K';
  return String(value);
}

function isEmpty(datasets) {
  return !datasets.some((set) => set.some((value) => Number(value) > 0));
}

function setState(box, state) {
  if (!box) return;
  box.classList.toggle('is-loading', state === 'loading');
  box.classList.toggle('is-empty', state === 'empty');
}

function baseOptions({ moneyAxis = false, legend = true } = {}) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: {
        display: legend,
        position: 'bottom',
        align: 'start',
        labels: {
          boxWidth: 8,
          boxHeight: 8,
          usePointStyle: true,
          pointStyle: 'circle',
          padding: 16,
          color: PALETTE.slate,
          font: { family: "'DM Sans', sans-serif", size: 12 },
        },
      },
      tooltip: {
        backgroundColor: PALETTE.ink,
        titleColor: '#fff',
        bodyColor: 'rgba(255,255,255,.85)',
        borderColor: 'rgba(212,167,44,.4)',
        borderWidth: 1,
        padding: 12,
        cornerRadius: 8,
        displayColors: true,
        boxWidth: 8,
        boxHeight: 8,
        usePointStyle: true,
        callbacks: {
          label(ctx) {
            const raw = ctx.parsed.y ?? ctx.parsed;
            return ` ${ctx.dataset.label}: ${moneyAxis ? money(raw) : raw}`;
          },
        },
      },
    },
    scales: {
      x: {
        grid: { display: false },
        border: { color: PALETTE.border },
        ticks: {
          color: PALETTE.slate,
          font: { family: "'DM Sans', sans-serif", size: 11 },
          maxRotation: 0,
          autoSkipPadding: 16,
        },
      },
      y: {
        beginAtZero: true,
        grid: { color: 'rgba(0,0,0,.05)' },
        border: { display: false },
        ticks: {
          color: PALETTE.slate,
          font: { family: "'DM Sans', sans-serif", size: 11 },
          padding: 8,
          callback: (value) => (moneyAxis ? '€' + compact(value) : compact(value)),
        },
      },
    },
  };
}

function destroy(id) {
  if (charts.has(id)) {
    charts.get(id).destroy();
    charts.delete(id);
  }
}

function render(id, config, datasets) {
  const canvas = document.getElementById(id);
  if (!canvas) return;
  const box = canvas.closest('.chart-box');

  destroy(id);

  if (isEmpty(datasets)) {
    setState(box, 'empty');
    return;
  }

  setState(box, 'ready');
  charts.set(id, new window.Chart(canvas.getContext('2d'), config));
}

function lineConfig(payload, { moneyAxis = false, fill = false } = {}) {
  return {
    type: 'line',
    data: {
      labels: payload.labels,
      datasets: payload.series.map((series, index) => ({
        label: series.label,
        data: series.data,
        borderColor: SERIES_COLORS[index % SERIES_COLORS.length],
        backgroundColor: fill ? 'rgba(212,167,44,.10)' : 'transparent',
        fill: fill && index === 0,
        tension: 0.35,
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 5,
        pointHoverBackgroundColor: SERIES_COLORS[index % SERIES_COLORS.length],
        pointHoverBorderColor: '#fff',
        pointHoverBorderWidth: 2,
      })),
    },
    options: baseOptions({ moneyAxis, legend: payload.series.length > 1 }),
  };
}

function barConfig(payload, { moneyAxis = false } = {}) {
  return {
    type: 'bar',
    data: {
      labels: payload.labels,
      datasets: [{
        label: payload.series ? payload.series[0].label : '',
        data: payload.series ? payload.series[0].data : payload.data,
        backgroundColor: PALETTE.gold,
        hoverBackgroundColor: PALETTE.goldLight,
        borderRadius: 6,
        maxBarThickness: 34,
      }],
    },
    options: baseOptions({ moneyAxis, legend: false }),
  };
}

function horizontalBarConfig(payload, { moneyAxis = false } = {}) {
  const options = baseOptions({ moneyAxis, legend: false });
  options.indexAxis = 'y';
  options.interaction = { mode: 'nearest', intersect: true };
  options.scales.x.grid = { color: 'rgba(0,0,0,.05)' };
  options.scales.x.ticks.callback = (value) => (moneyAxis ? '€' + compact(value) : compact(value));
  options.scales.y.grid = { display: false };
  options.plugins.tooltip.callbacks.label = (ctx) => {
    const raw = ctx.parsed.x;
    return ` ${moneyAxis ? money(raw) : raw}`;
  };
  return {
    type: 'bar',
    data: {
      labels: payload.labels,
      datasets: [{
        data: payload.data,
        backgroundColor: PALETTE.gold,
        hoverBackgroundColor: PALETTE.goldLight,
        borderRadius: 6,
        maxBarThickness: 22,
      }],
    },
    options,
  };
}

function donutConfig(payload) {
  return {
    type: 'doughnut',
    data: {
      labels: payload.labels,
      datasets: [{
        data: payload.data,
        backgroundColor: DONUT_COLORS,
        borderColor: '#fff',
        borderWidth: 3,
        hoverOffset: 6,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '68%',
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: PALETTE.ink,
          padding: 12,
          cornerRadius: 8,
          callbacks: {
            label(ctx) {
              const total = ctx.dataset.data.reduce((sum, value) => sum + value, 0);
              const pct = total ? Math.round((ctx.parsed / total) * 100) : 0;
              return ` ${ctx.label}: ${ctx.parsed} (${pct}%)`;
            },
          },
        },
      },
    },
  };
}

function renderDonutLegend(payload, selector = '[data-donut-legend]') {
  const host = document.querySelector(selector);
  if (!host) return;
  const total = payload.data.reduce((sum, value) => sum + value, 0);
  host.innerHTML = payload.labels.map((label, index) => {
    const value = payload.data[index];
    const pct = total ? Math.round((value / total) * 100) : 0;
    return `<div class="donut-legend__row">
      <span class="donut-legend__dot" style="background:${DONUT_COLORS[index % DONUT_COLORS.length]}"></span>
      <span class="donut-legend__label">${label}</span>
      <span class="donut-legend__value">${value}</span>
      <span class="donut-legend__pct">${pct}%</span>
    </div>`;
  }).join('');
}

function renderRankList(payload, selector, moneyValues) {
  const host = document.querySelector(selector);
  if (!host) return;
  const max = Math.max(...payload.data, 1);
  host.innerHTML = payload.labels.map((label, index) => {
    const value = payload.data[index];
    const width = Math.round((value / max) * 100);
    return `<div class="rank-list__row">
      <div class="rank-list__head">
        <span class="rank-list__name">${label}</span>
        <span class="rank-list__value">${moneyValues ? money(value) : value}</span>
      </div>
      <div class="progress"><div class="progress__bar" style="width:${width}%"></div></div>
    </div>`;
  }).join('');
}

function markAllLoading() {
  document.querySelectorAll('.chart-box').forEach((box) => setState(box, 'loading'));
}

const LINE_CHARTS = {
  'chart-activity': 'property_activity',
  'chart-users': 'user_growth',
  'chart-leads': 'leads_over_time',
  'chart-saved': 'saved_activity',
};

const BAR_CHARTS = {
  'chart-types': 'property_types',
  'chart-agencies': 'agency_performance',
  'chart-agents': 'agent_performance',
  'chart-viewed': 'top_viewed',
  'chart-funnel': 'lead_funnel',
  'chart-saved-types': 'saved_types',
};

const DONUT_CHARTS = {
  'chart-status': 'property_status',
  'chart-split': 'transaction_split',
  'chart-saved-split': 'saved_transaction',
};

function paint(data) {
  Object.entries(LINE_CHARTS).forEach(([id, key]) => {
    const block = data[key];
    if (!block) return;
    render(id, lineConfig(block), block.series.map((series) => series.data));
  });

  Object.entries(BAR_CHARTS).forEach(([id, key]) => {
    const block = data[key];
    if (!block) return;
    render(id, horizontalBarConfig(block, { moneyAxis: Boolean(block.money) }), [block.data]);
  });

  Object.entries(DONUT_CHARTS).forEach(([id, key]) => {
    const block = data[key];
    if (!block) return;
    render(id, donutConfig(block), [block.data]);
    if (block.data.some((value) => value > 0)) {
      renderDonutLegend(block, `[data-donut-legend="${id}"]`);
    }
  });

  if (data.revenue) {
    render(
      'chart-revenue',
      data.revenue.metric === 'volume'
        ? lineConfig(data.revenue, { moneyAxis: true, fill: true })
        : barConfig(data.revenue),
      data.revenue.series.map((series) => series.data),
    );
  }

  document.querySelectorAll('[data-rank-list]').forEach((box) => {
    const block = data[box.dataset.rankList];
    if (!block) return;
    const empty = !block.data.some((value) => value > 0);
    box.classList.remove('is-loading');
    box.classList.toggle('is-empty', empty);
    if (!empty) {
      renderRankList(block, `[data-rank-target="${box.dataset.rankList}"]`, Boolean(block.money));
    }
  });
}

function currentQuery(overrides = {}) {
  const params = new URLSearchParams(window.location.search);
  Object.entries(overrides).forEach(([key, value]) => params.set(key, value));
  return params;
}

async function load(overrides = {}) {
  const root = document.querySelector('[data-dashboard]');
  if (!root) return;

  markAllLoading();
  const params = currentQuery(overrides);

  try {
    const response = await fetch(`${root.dataset.dashboard}?${params.toString()}`, {
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
      credentials: 'same-origin',
    });
    if (!response.ok) throw new Error(String(response.status));
    paint(await response.json());
  } catch (error) {
    console.error('[dashboard]', error);
    document.querySelectorAll('.chart-box').forEach((box) => setState(box, 'empty'));
  }
}

function initSwitches() {
  document.querySelectorAll('[data-chart-switch]').forEach((group) => {
    const param = group.dataset.chartSwitch;
    group.querySelectorAll('[data-metric]').forEach((button) => {
      button.addEventListener('click', (event) => {
        event.preventDefault();
        group.querySelectorAll('[data-metric]').forEach((other) => {
          other.classList.toggle('is-active', other === button);
        });
        const params = currentQuery({ [param]: button.dataset.metric });
        window.history.replaceState({}, '', `${window.location.pathname}?${params.toString()}`);
        load({ [param]: button.dataset.metric });
      });
    });
  });
}

export function initAnalyticsDashboard() {
  if (!document.querySelector('[data-dashboard]')) return;
  if (typeof window.Chart === 'undefined') {
    document.querySelectorAll('.chart-box').forEach((box) => setState(box, 'empty'));
    return;
  }

  window.Chart.defaults.font.family = "'DM Sans', sans-serif";
  window.Chart.defaults.color = PALETTE.slate;

  initSparklines();
  initSwitches();
  load();
}

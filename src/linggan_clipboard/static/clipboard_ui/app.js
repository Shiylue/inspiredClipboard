const statsGrid = document.getElementById("statsGrid");
const categoryList = document.getElementById("categoryList");
const keywordCloud = document.getElementById("keywordCloud");
const timeline = document.getElementById("timeline");
const historyList = document.getElementById("historyList");
const daysSelect = document.getElementById("daysSelect");
const refreshButton = document.getElementById("refreshButton");
const searchParams = new URLSearchParams(window.location.search);
const initialDays = searchParams.get("days");

if (initialDays && [...daysSelect.options].some((option) => option.value === initialDays)) {
  daysSelect.value = initialDays;
}

function formatNumber(value) {
  return new Intl.NumberFormat("zh-CN").format(value || 0);
}

function formatDate(value) {
  if (!value) return "暂无";
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderStats(summary) {
  const cards = [
    { label: "记录总数", value: formatNumber(summary.total_items), note: `最近 ${summary.window_days} 天` },
    { label: "总字符数", value: formatNumber(summary.total_length), note: "累计文本长度" },
    { label: "平均长度", value: formatNumber(summary.average_length), note: "每条历史平均字符数" },
    { label: "分类数量", value: formatNumber(summary.category_count), note: `最近记录 ${formatDate(summary.last_captured_at)}` },
  ];

  statsGrid.innerHTML = cards.map((card) => `
    <article class="card stat-card">
      <div>
        <p>${card.label}</p>
        <strong>${card.value}</strong>
      </div>
      <p>${card.note}</p>
    </article>
  `).join("");
}

function renderCategories(categories) {
  if (!categories.length) {
    categoryList.innerHTML = '<div class="empty">这个时间窗口里还没有分类数据。</div>';
    return;
  }

  categoryList.innerHTML = categories.map((item) => `
    <article class="category-chip">
      <b>${escapeHtml(item.category)}</b>
      <span>${formatNumber(item.count)} 条 · ${formatNumber(item.total_length)} 字符</span>
    </article>
  `).join("");
}

function renderKeywords(keywords) {
  if (!keywords.length) {
    keywordCloud.innerHTML = '<div class="empty">还没有足够内容来提取关键词。</div>';
    return;
  }

  keywordCloud.innerHTML = keywords.map((item) => `
    <article class="keyword-pill">
      <b>${escapeHtml(item.keyword)}</b>
      <span>${formatNumber(item.count)}</span>
    </article>
  `).join("");
}

function renderTimeline(series) {
  if (!series.length) {
    timeline.innerHTML = '<div class="empty">暂无趋势数据。</div>';
    return;
  }

  const max = Math.max(...series.map((item) => item.count), 1);
  timeline.innerHTML = series.map((item) => {
    const height = Math.max((item.count / max) * 100, item.count > 0 ? 12 : 4);
    return `
      <div class="bar">
        <div class="bar-track">
          <div class="bar-fill" style="height:${height}%"></div>
        </div>
        <strong>${formatNumber(item.count)}</strong>
        <small>${item.date.slice(5)}</small>
      </div>
    `;
  }).join("");
}

function renderHistory(items) {
  if (!items.length) {
    historyList.innerHTML = '<div class="empty">这个时间窗口里还没有剪贴板记录。</div>';
    return;
  }

  historyList.innerHTML = items.map((item) => `
    <article class="history-item">
      <div class="history-head">
        <div>
          <span class="history-badge">${escapeHtml(item.category)}</span>
        </div>
        <div class="history-meta">${formatDate(item.captured_at)} · ${formatNumber(item.length)} 字符</div>
      </div>
      <div>${escapeHtml(item.preview)}</div>
      <pre>${escapeHtml(item.content)}</pre>
    </article>
  `).join("");
}

async function loadDashboard() {
  const days = daysSelect.value;
  refreshButton.disabled = true;
  refreshButton.textContent = "刷新中...";
  try {
    const response = await fetch(`/api/dashboard?days=${days}&limit=40&keywords=16`);
    const payload = await response.json();
    renderStats(payload.summary);
    renderCategories(payload.summary.categories || []);
    renderKeywords(payload.summary.top_keywords || []);
    renderTimeline(payload.summary.daily_series || []);
    renderHistory(payload.items || []);
  } finally {
    refreshButton.disabled = false;
    refreshButton.textContent = "刷新面板";
  }
}

daysSelect.addEventListener("change", loadDashboard);
refreshButton.addEventListener("click", loadDashboard);
loadDashboard();

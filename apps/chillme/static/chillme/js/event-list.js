(function () {
  const app = document.getElementById("event-list-app");
  if (!app) return;
  const endpoint = app.dataset.endpoint;
  const form = document.getElementById("event-search-form");
  const input = document.getElementById("event-search-input");
  const regionInput = document.getElementById("event-region-input");
  const tagInput = document.getElementById("event-tag-input");
  const sortInput = document.getElementById("event-sort-input");
  const pastInput = document.getElementById("event-past-input");
  const status = document.getElementById("event-list-status");
  const error = document.getElementById("event-list-error");
  const results = document.getElementById("event-list-results");
  const pagination = document.getElementById("event-list-pagination");
  let controller; let lastRequest = 0; let hasResults = false; let retry;

  function paramsFromUrl() { const params = new URLSearchParams(window.location.search); return { query: params.get("q") || "", page: params.get("page") || "1", region: params.get("region") || "", tag: params.get("tag") || "", sort: params.get("sort") || "newest" }; }
  function updateUrl(query, page, replace) { const url = new URL(window.location.href); query ? url.searchParams.set("q", query) : url.searchParams.delete("q"); regionInput.value ? url.searchParams.set("region", regionInput.value) : url.searchParams.delete("region"); tagInput.value ? url.searchParams.set("tag", tagInput.value) : url.searchParams.delete("tag"); sortInput.value !== "newest" ? url.searchParams.set("sort", sortInput.value) : url.searchParams.delete("sort"); page > 1 ? url.searchParams.set("page", page) : url.searchParams.delete("page"); window.history[replace ? "replaceState" : "pushState"]({}, "", url); }
  function setLoading(loading) {
    pagination.querySelectorAll("button").forEach((button) => { button.disabled = loading; });
    if (loading && !hasResults) results.innerHTML = '<li class="animate-pulse py-4"><div class="h-4 w-2/3 rounded bg-slate-200"></div><div class="mt-2 h-3 w-1/3 rounded bg-slate-100"></div></li><li class="animate-pulse py-4"><div class="h-4 w-1/2 rounded bg-slate-200"></div><div class="mt-2 h-3 w-1/4 rounded bg-slate-100"></div></li><li class="animate-pulse py-4"><div class="h-4 w-3/4 rounded bg-slate-200"></div><div class="mt-2 h-3 w-1/3 rounded bg-slate-100"></div></li>';
  }
  function showError(message) { error.replaceChildren(document.createTextNode(`${message} `)); const button = document.createElement("button"); button.type = "button"; button.className = "font-bold underline"; button.textContent = "重新載入"; button.addEventListener("click", () => retry && retry()); error.append(button); error.classList.remove("hidden"); }
  function renderItems(items) {
    results.replaceChildren();
    if (!items.length) { const item = document.createElement("li"); item.className = "py-4 text-slate-500"; item.textContent = "目前沒有符合條件的揪團活動。"; results.append(item); return; }
    items.forEach((event) => { const item = document.createElement("li"); item.className = "rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-1 hover:shadow-md"; const link = document.createElement("a"); link.href = event.detail_url; link.className = "text-lg font-black text-[var(--site-ink)] hover:text-[var(--site-primary)]"; link.textContent = event.name; const region = document.createElement("p"); region.className = "mt-3 text-sm font-bold text-[var(--site-primary)]"; region.textContent = `⌖ ${event.region}`; const details = document.createElement("p"); details.className = "mt-2 text-sm leading-6 text-slate-500"; const date = event.event_at ? new Intl.DateTimeFormat("zh-TW", { dateStyle: "medium", timeStyle: "short" }).format(new Date(event.event_at)) : "時間待定"; details.textContent = `${date}${event.location ? ` · ${event.location}` : ""}`; const attendance = document.createElement("p"); attendance.className = "mt-4 border-t border-slate-100 pt-3 text-sm font-bold text-slate-600"; attendance.textContent = `目前 ${event.registration_count} 人報名${event.capacity ? ` / ${event.capacity} 人` : ""}`; item.append(link, region, details, attendance); results.append(item); });
  }
  function renderPagination(data, query) {
    pagination.replaceChildren(); const summary = document.createElement("span"); summary.className = "text-sm text-slate-500"; summary.textContent = `第 ${data.page} / ${data.total_pages} 頁，共 ${data.total_count} 筆`; const controls = document.createElement("div"); controls.className = "flex gap-2";
    [["上一頁", data.page - 1, data.has_previous], ["下一頁", data.page + 1, data.has_next]].forEach(([label, page, enabled]) => { const button = document.createElement("button"); button.type = "button"; button.textContent = label; button.disabled = !enabled; button.className = "rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium disabled:cursor-not-allowed disabled:opacity-50"; button.addEventListener("click", () => load(query, page)); controls.append(button); }); pagination.append(summary, controls);
  }
  async function load(query, page, options = {}) {
    const requestId = ++lastRequest; if (controller) controller.abort(); controller = new AbortController(); retry = () => load(query, page, { replace: true }); error.classList.add("hidden"); status.textContent = "正在載入活動…"; setLoading(true); const params = new URLSearchParams({ page: String(page), sort: sortInput.value }); if (query) params.set("q", query); if (regionInput.value) params.set("region", regionInput.value); if (tagInput.value) params.set("tag", tagInput.value); if (new URLSearchParams(window.location.search).get("past") === "1") params.set("past", "1");
    try { const response = await fetch(`${endpoint}?${params}`, { signal: controller.signal, headers: { Accept: "application/json" } }); if (!response.ok) throw new Error("Request failed"); const data = await response.json(); if (requestId !== lastRequest || !Array.isArray(data.items) || !data.pagination) throw new Error("Invalid response"); input.value = data.query; renderItems(data.items); renderPagination(data.pagination, data.query); hasResults = true; status.textContent = data.items.length ? "活動已載入。" : "沒有符合條件的活動。"; if (!options.fromHistory) updateUrl(data.query, data.pagination.page, options.replace); }
    catch (exception) { if (exception.name === "AbortError" || requestId !== lastRequest) return; status.textContent = "活動載入失敗。"; showError("無法載入活動，請確認網路連線後再試一次。"); }
    finally { if (requestId === lastRequest) setLoading(false); }
  }
  form.addEventListener("submit", (event) => { event.preventDefault(); load(input.value.trim(), 1); });
  [regionInput, tagInput, sortInput].forEach((control) => control.addEventListener("change", () => load(input.value.trim(), 1)));
  window.addEventListener("popstate", () => { const { query, page, region, tag, sort } = paramsFromUrl(); regionInput.value = region; tagInput.value = tag; sortInput.value = sort; load(query, page, { fromHistory: true }); });
  const { query, page, region, tag, sort } = paramsFromUrl(); regionInput.value = region; tagInput.value = tag; sortInput.value = sort; load(query, page, { replace: true });
}());

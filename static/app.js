// 빌드한 공고 목록에서 조건을 만족하는 항목만 표시한다.
(function () {
  var list = document.querySelector("[data-list]");
  var q = document.getElementById("f-q");
  var sort = document.getElementById("f-sort");
  if (!list || !q || !sort) return;
  var rows = Array.from(list.querySelectorAll("[data-notice-row]"));
  var cat = document.getElementById("f-cat");
  var region = document.getElementById("f-region");
  var closing = document.getElementById("f-closing");
  var status = document.getElementById("f-status");
  var newest = rows.slice().sort(function (a, b) {
    return b.dataset.registered.localeCompare(a.dataset.registered);
  });
  var count = document.querySelector("[data-count]");
  var empty = document.querySelector("[data-empty]");
  var ad = list.querySelector("[data-table-ad]");
  var reset = document.querySelector("[data-filter-reset]");
  var filters = { q: q, cat: cat, region: region, status: status };
  var accepting = ["closing", "open", "always"];

  function reorder() {
    var order = sort.value === "newest" ? newest : rows;
    var fragment = document.createDocumentFragment();
    order.forEach(function (row) { fragment.appendChild(row); });
    list.appendChild(fragment);
    if (ad) order[5].after(ad);
  }

  function apply() {
    var terms = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    var category = cat ? cat.value : "";
    var area = region ? region.value : "";
    var wantedStatus = status ? status.value : "";
    var closingOnly = Boolean(closing && closing.checked);
    var shown = 0;
    rows.forEach(function (c) {
      var regions = c.dataset.regions.split(/\s+/);
      var rowStatus = c.dataset.status;
      var statusMatches = !wantedStatus || rowStatus === wantedStatus ||
        (wantedStatus === "accepting" && accepting.indexOf(rowStatus) !== -1);
      var ok =
        terms.every(function (t) { return c.dataset.q.indexOf(t) !== -1; }) &&
        (!category || c.dataset.cat === category) &&
        (!area || regions.indexOf(area) !== -1 || regions.indexOf("nationwide") !== -1) &&
        (!closingOnly || rowStatus === "closing") && statusMatches;
      c.hidden = !ok;
      if (ok) shown++;
    });
    if (ad) ad.hidden = Boolean(terms.length || category || area || closingOnly);
    count.textContent = shown.toLocaleString("ko-KR");
    empty.hidden = shown !== 0;

    var params = new URLSearchParams(location.search);
    Object.entries(filters).forEach(function ([key, field]) {
      if (!field) return;
      var value = field.value.trim();
      if (value) params.set(key, value);
      else params.delete(key);
    });
    if (closingOnly) params.set("closing", "1");
    else params.delete("closing");
    if (sort.value === "newest") params.set("sort", "newest");
    else params.delete("sort");
    var query = params.toString();
    var search = query ? "?" + query : "";
    if (search !== location.search) {
      history.replaceState(history.state, "", location.pathname + search + location.hash);
    }
  }

  var init = new URLSearchParams(location.search);
  Object.entries(filters).forEach(function ([key, field]) {
    if (!field) return;
    field.value = init.get(key) || "";
    if (!field.value) field.value = "";
    field.addEventListener(key === "q" ? "input" : "change", apply);
  });
  if (closing) {
    closing.checked = init.get("closing") === "1";
    closing.addEventListener("change", apply);
  }
  if (reset) {
    reset.addEventListener("click", function () {
      Object.values(filters).forEach(function (field) { if (field) field.value = ""; });
      apply();
    });
  }
  sort.value = init.get("sort") === "newest" ? "newest" : "closing";
  sort.addEventListener("change", function () { reorder(); apply(); });
  if (sort.value === "newest") reorder();
  apply();
  var categoryFilters = document.querySelector(".category-filters");
  if (categoryFilters) {
    var hasFilters = Object.values(filters).some(function (field) {
      return field && field.value;
    });
    categoryFilters.open = hasFilters || !window.matchMedia("(max-width: 720px)").matches;
  }
  document.querySelectorAll("[data-enhanced-filter]").forEach(function (element) { element.hidden = false; });
})();

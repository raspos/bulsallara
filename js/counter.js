/* 방문 카운터: databrew 공통 방식(countapi). 세션마다 한 번만 올리고, 운영 도메인이 아니면 읽기만 한다. */
(function () {
  if (typeof fetch !== "function") return;
  var API = "https://countapi.mileshilliard.com/api/v1/", key = "bulsallara_visits", flag = "pv_" + key;
  var hit = location.hostname === "ku.databrew.co.kr";
  try { if (sessionStorage.getItem(flag)) hit = false; } catch (e) {}
  fetch(API + (hit ? "hit/" : "get/") + key, { cache: "no-store" })
    .then(function (r) { return r.json(); })
    .then(function (j) {
      if (typeof j.value !== "number") return;
      try { if (hit) sessionStorage.setItem(flag, "1"); } catch (e) {}
      var show = function () { document.querySelectorAll("[data-pv]").forEach(function (el) { el.textContent = j.value.toLocaleString("ko-KR"); var h = el.closest("[hidden]"); if (h) h.hidden = false; }); };
      show(); document.addEventListener("site:ready", show);
    })
    .catch(function () {});
})();

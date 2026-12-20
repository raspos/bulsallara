/* 압제를 불살라라 — 공통 틀(머리말·메뉴·푸터)과 데이터·영상·카드 도우미 */
(function () {
  "use strict";
  const NAV = [
    ["assembly", "학생총회", "assembly.html"],
    ["voices", "102개의 목소리", "voices.html"],
    ["history", "고대의 역사", "history.html"],
    ["koyonjeon", "고연전", "koyonjeon.html"],
    ["admission", "우리 아이 고대 보내기", "admission.html"],
    ["today", "고려대 TODAY", "today.html"],
    ["board", "안암광장", "board.html"],
    ["support", "모교 응원하기", "support.html", "cheer"],
  ];
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (n) => Number(n).toLocaleString("ko-KR");
  const D = {};
  const page = document.body.dataset.page || "home";
  const ROOT = document.body.dataset.root || "";

  function shell() {
    const nav = NAV.map(([k, l, h, c]) => `<a href="${ROOT}${h}" class="${c || ""}" ${k === page || (k === "voices" && page === "voice-detail") ? 'aria-current="page"' : ""}>${l}</a>`).join("");
    document.body.insertAdjacentHTML("afterbegin", `
      <header class="mast"><div class="mast-in">
        <a class="logo" href="${ROOT}index.html"><b>압제를 불살라라</b><small>한 졸업생이 고려대학교에 바치는 헌사</small></a>
        <nav class="nav" aria-label="주 메뉴">${nav}</nav>
        <button class="menu-btn" id="menuBtn" aria-expanded="false" aria-controls="drawer">메뉴</button>
      </div></header>
      <nav class="drawer" id="drawer" aria-label="전체 메뉴">
        <div class="top"><a class="logo" href="${ROOT}index.html"><b>압제를 불살라라</b></a><button class="menu-btn" id="menuClose">닫기</button></div>
        ${NAV.map(([k, l, h, c]) => `<a class="item ${c || ""}" href="${ROOT}${h}">${l}</a>`).join("")}
        <a class="item" href="${ROOT}about.html" style="font-size:18px;font-weight:700">이 사이트에 대하여</a>
      </nav>`);
    document.body.insertAdjacentHTML("beforeend", `
      <footer><div class="wrap">
        <div class="name">압제를 불살라라</div>
        <p>한 졸업생이 고려대학교에 바치는 헌사. 고려대학교와 교우회의 공식 사이트가 아닌 개인의 비영리 기록이다. 광고를 싣지 않는다.</p>
        <ul>
          <li>영상은 각 원 게시처의 유튜브 플레이어로만 보여 준다. KUTV 영상: 출처 고려대학교 교육TV방송국 KUTV.</li>
          <li>「102개의 목소리」 발언 장면 사진과 「광장의 9시간」 사진은 KUTV 생중계 영상 갈무리다. 영상·사진 출처 | 고려대학교 교육TV방송국 KUTV · 원본 영상 | <a href="https://www.youtube.com/watch?v=y66tYxay3q0" target="_blank" rel="noopener">2026 고려대학교 학생총회</a></li>
          <li>발언자는 학과·학번으로 적는다. 실명은 공개 기록과 본인 동의 범위에서만 쓴다. 정정·삭제 요청은 안암광장 신고 기능으로 받는다.</li>
          <li>모교와 후배를 응원합니다 — <a href="https://www.kuaa.or.kr/member/service/payment1.do" target="_blank" rel="noopener">교우회비 납부</a> · <a href="https://give.korea.ac.kr/sites/give/index.do" target="_blank" rel="noopener">고려대학교 발전기금</a> (이 사이트는 돈을 받지 않는다)</li>
        </ul>
        <p><a href="${ROOT}about.html">이 사이트에 대하여</a> · 데이터 기준 2026년 12월 19일</p>
        <p class="made">만든 곳 <a href="https://databrew.co.kr" target="_blank" rel="noopener">databrew</a><span class="pv" hidden> · 방문 <b data-pv></b>회</span></p>
      </div></footer>
      <div class="detail" id="detail" role="dialog" aria-modal="true"><div class="bar"><span id="detailKind"></span><div><button id="detailShare">링크 복사</button> <button id="detailClose">닫기</button></div></div><div class="body" id="detailBody"></div></div>
      <div class="toast" id="toast" role="status"></div>`);
    const dr = $("#drawer"), menu = $("#menuBtn");
    function setMenu(open) {
      dr.classList.toggle("open", open);
      menu.setAttribute("aria-expanded", open);
      document.body.style.overflow = open || $("#detail").classList.contains("open") ? "hidden" : "";
      (open ? $("#menuClose") : menu).focus({ preventScroll: true });
    }
    menu.onclick = () => setMenu(true);
    $("#menuClose").onclick = () => setMenu(false);
    window.matchMedia("(min-width:1080px)").addEventListener?.("change", (e) => {
      if (e.matches && dr.classList.contains("open")) setMenu(false);
    });
    $("#detailClose").onclick = closeDetail;
    $("#detailShare").onclick = () => { const u = location.href; (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => toast("링크를 복사했다"), () => prompt("링크", u)); };
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      if (dr.classList.contains("open")) setMenu(false);
      else closeDetail();
    });
  }

  function toast(m) { const t = $("#toast"); t.textContent = m; t.style.display = "block"; clearTimeout(toast.t); toast.t = setTimeout(() => (t.style.display = "none"), 2200); }
  let returnFocus;
  function openDetail(kind, html) {
    const detail = $("#detail");
    if (!detail.classList.contains("open")) returnFocus = document.activeElement;
    $("#detailKind").textContent = kind;
    $("#detailBody").innerHTML = html;
    detail.classList.add("open");
    detail.scrollTop = 0;
    document.body.style.overflow = "hidden";
    $("#detailClose").focus({ preventScroll: true });
  }
  function closeDetail() {
    const detail = $("#detail");
    if (!detail.classList.contains("open")) return;
    detail.classList.remove("open");
    $("#detailBody").replaceChildren();
    document.body.style.overflow = $("#drawer").classList.contains("open") ? "hidden" : "";
    if (/^#(?:\/(?:post|paper)|dept|year|match)\//.test(location.hash)) {
      history.replaceState(history.state, "", location.pathname + location.search);
    }
    returnFocus?.focus({ preventScroll: true });
    returnFocus = null;
  }

  async function load(names) {
    await Promise.all(names.filter((n) => !D[n]).map((n) => fetch(`${ROOT}data/${n}.json`).then((r) => { if (!r.ok) throw new Error(n); return r.json(); }).then((j) => (D[n] = j))));
    return D;
  }

  // 출처: 기본 접힘
  function srcFold(ids, label = "출처 보기", extra = "") {
    const S = (D.sources && D.sources.sources) || {};
    const items = (ids || []).map((id) => S[id] ? `<li><a href="${esc(S[id].url)}" target="_blank" rel="noopener">${esc(S[id].outlet)} — ${esc(S[id].title)}</a> <span class="muted">${esc(S[id].date)}</span></li>` : "").join("");
    if (!items && !extra) return "";
    return `<details class="fold"><summary>${label}</summary><div class="fold-body">${extra}${items ? `<ul class="srcs">${items}</ul>` : ""}</div></details>`;
  }

  // 유튜브: 누르면 불러오는 가벼운 플레이어
  function frame(v) {
    if (v.thumb === "none") {
      const k = v.coverKind ? `<span class="vdc-kind">${esc(v.coverKind)}</span>` : "";
      const q = v.coverQuote ? `<span class="vdc-quote">${esc(v.coverQuote)}</span>` : (v.coverText ? `<span class="vdc-quote">${esc(v.coverText)}</span>` : "");
      const w = v.coverWho ? `<span class="vdc-who">${esc(v.coverWho)}</span>` : `<span class="vdc-who">${esc(v.outlet || "")}</span>`;
      const meta = v.coverSub ? `<span class="vdc-meta">${esc(v.coverSub)}</span>` : "";
      return `<div class="frame" data-yt="${esc(v.id)}" data-start="${v.start || 0}" data-end="${v.end || ""}"><button type="button" class="lite plain v-doc-cover" aria-label="영상 재생"><span class="vdc-in">${k}${q}${w}${meta}</span><span class="vdc-play">▶ 재생</span></button></div>`;
    }
    const bg = `background-image:url(https://i.ytimg.com/vi/${esc(v.thumbFrom || v.id)}/hqdefault.jpg)`;
    const cap = v.cap ? `<span class="cap">${esc(v.cap)}${v.capSub ? `<small>${esc(v.capSub)}</small>` : ""}</span>` : "";
    return `<div class="frame" data-yt="${esc(v.id)}" data-start="${v.start || 0}" data-end="${v.end || ""}"><button type="button" class="lite" style="${bg}" aria-label="영상 재생"><span class="pl"></span>${cap}</button></div>`;
  }
  // 스레드: 누르면 공식 임베드를 불러온다(자동으로 불러오지 않음)
  function threadsFrame(t) {
    return `<div class="frame"><a class="lite plain" href="${esc(t.url)}" target="_blank" rel="noopener" aria-label="스레드에서 영상 보기(새 창)"><span class="cover">Threads · ${esc(t.handle)}<br><b>${esc(t.coverText || "")}</b><br><small>스레드에서 보기 ↗</small></span></a></div>`;
  }
  // 한 번에 하나만 재생: 새 영상을 열면 다른 플레이어는 표지로 되돌린다
  document.addEventListener("site:stop-playback", () => {
    document.querySelectorAll(".frame.on").forEach((f) => {
      if (f._cover) f.innerHTML = f._cover;
      f.classList.remove("on");
    });
  });
  document.addEventListener("click", (e) => {
    const b = e.target.closest(".frame button.lite"); if (!b) return;
    const f = b.parentElement;
    document.dispatchEvent(new Event("site:stop-playback"));
    f._cover = f.innerHTML;
    f.classList.add("on");
    const s = +f.dataset.start;
    f.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(f.dataset.yt)}?autoplay=1&rel=0&playsinline=1${s ? "&start=" + s : ""}${f.dataset.end ? "&end=" + f.dataset.end : ""}" title="영상" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>`;
  });
  function credit(v) {
    const kutv = v.kutv || /KUTV/.test(v.origin || "") || v.outlet === "KUTV";
    const link = `https://www.youtube.com/watch?v=${esc(v.id)}${v.start ? "&t=" + v.start + "s" : ""}`;
    return `<div class="credit"><span><b>${esc(v.outlet)}</b>${v.date ? " · " + esc(v.date) : ""}${v.duration ? " · " + esc(v.duration) : ""}</span><span>${kutv ? "출처: 고려대학교 교육TV방송국 KUTV · " : ""}<a href="${link}" target="_blank" rel="noopener">원본 ↗</a></span></div>`;
  }

  const stanceCls = (s) => (s === "찬성" ? "pro" : s === "반대" ? "con" : "etc");
  const stanceTxt = (s) => (s === "찬성" ? "규탄 결의 찬성" : s === "반대" ? "규탄 결의 반대" : s);
  function clipCard(c, opt = {}) {
    const head = c.quote ? `<blockquote>${esc(c.quote)}</blockquote>` : `<p class="hl">${esc(c.headline)}</p>`;
    const tr = c.transcript && c.transcript.length ? `<details class="fold"><summary>발언 전문 보기</summary><div class="fold-body transcript">${c.transcript.map((t) => `<p>${esc(t.text)}<small>${esc(t.src)}</small></p>`).join("")}${c.note ? `<p class="small muted" style="font-family:var(--f-sans)">${esc(c.note)}</p>` : ""}</div></details>` : (c.note ? `<p class="small muted">${esc(c.note)}</p>` : "");
    const alts = c.alts && c.alts.length ? `<li class="muted">같은 발언 다른 영상: ${c.alts.map((a) => `<a href="https://www.youtube.com/watch?v=${esc(a.id)}" target="_blank" rel="noopener">${esc(a.outlet)}</a>`).join(" · ")}</li>` : "";
    const S = (D.sources && D.sources.sources) || {};
    const srcs = (c.sources || []).map((id) => S[id] ? `<li><a href="${esc(S[id].url)}" target="_blank" rel="noopener">${esc(S[id].outlet)}</a> — ${esc(S[id].title)}</li>` : "").join("");
    return `<article class="clip" id="${esc(c.id)}">
      ${frame(c.video)}${credit(c.video)}
      ${head}
      <div class="who">${esc(c.speaker)}<span>${esc(c.context)}</span><span class="stance ${stanceCls(c.stance)}">${esc(stanceTxt(c.stance))}</span></div>
      ${opt.short ? "" : tr}
      ${opt.short ? "" : `<details class="fold"><summary>출처 보기</summary><div class="fold-body"><ul class="srcs"><li>영상: ${esc(c.video.outlet)} — ${esc(c.video.title)}${c.video.origin ? " (" + esc(c.video.origin) + ")" : ""}</li>${alts}${srcs}</ul></div></details>`}
    </article>`;
  }

  function copyLink(u) {
    (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => toast("링크를 복사했다"), () => prompt("링크", u));
  }
  window.SITE = { D, $, esc, fmt, load, srcFold, frame, threadsFrame, credit, clipCard, toast, openDetail, closeDetail, copyLink, page, ROOT };
  shell();
})();

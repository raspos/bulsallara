/* 안암광장 — 교우 게시판 클라이언트. 서버는 worker/ (Cloudflare Worker + D1). */
(function () {
  "use strict";
  const CATS = ["후배들에게", "나의 고대", "학생총회에 대한 생각", "교우 소식", "입시·진로 이야기", "자유게시판"];
  const API = ((window.SITE_CONFIG || {}).apiBase || "").replace(/\/$/, "");
  const $ = (s, r = document) => r.querySelector(s);
  let A; // window.SITE
  const st = { cat: "", sort: "latest", year: "", q: "", cursor: null, items: [] };
  let listRequest = 0, postRequest = 0;

  const dt = (s) => { const d = new Date(s); return isNaN(d) ? "" : d.toLocaleString("ko-KR", { year: "2-digit", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }); };
  const who = (p) => `${A.esc(p.nick)}${p.year ? " · " + A.esc(p.year) + "학번" : ""}${p.dept ? " · " + A.esc(p.dept) : ""}`;

  async function api(path, opt = {}) {
    const r = await fetch(API + path, { method: opt.method || "GET", headers: opt.body ? { "Content-Type": "application/json" } : {}, body: opt.body ? JSON.stringify(opt.body) : undefined });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || "요청을 처리하지 못했다");
    return j;
  }

  function shell() {
    const yearOpts = ['<option value="">전체 학번</option>'].concat(Array.from({ length: 2026 - 1950 + 1 }, (_, i) => 2026 - i).map((y) => `<option value="${String(y).slice(2)}">${String(y).slice(2)}학번 (${y})</option>`)).join("");
    $("#boardApp").innerHTML = `
      <p class="notice">회원가입·로그인 없이 닉네임으로 쓴다. 실명·이메일·전화번호는 받지 않는다. 학번과 학과는 선택이다. 글을 고치거나 지우려면 쓸 때 정한 비밀번호가 필요하다. <b>교우 인증을 하지 않는 열린 게시판</b>이다. 다른 사람의 개인정보를 쓰거나 남을 사칭하는 글은 지운다.</p>
      <div id="bHighlights"></div>
      <div class="chips" id="bCats" role="toolbar" aria-label="게시판 분류"></div>
      <div class="tools">
        <select id="bSort" aria-label="정렬"><option value="latest">최신순</option><option value="likes">공감순</option></select>
        <select id="bYear" aria-label="학번 필터">${yearOpts}</select>
        <input id="bQ" type="search" placeholder="게시글 검색" aria-label="게시글 검색">
        <button class="btn" id="bWrite">글쓰기</button>
      </div>
      <div id="bForm"></div>
      <ul class="posts" id="bList"></ul>
      <div id="bMore"></div>`;
    $("#bCats").innerHTML = [""].concat(CATS).map((c) => `<button class="chip" data-c="${c}" aria-pressed="${c === st.cat}">${c || "전체"}</button>`).join("");
    $("#bCats").onclick = (e) => { const b = e.target.closest(".chip"); if (!b) return; st.cat = b.dataset.c; $("#bCats").querySelectorAll(".chip").forEach((x) => x.setAttribute("aria-pressed", x === b)); load(true); };
    $("#bSort").onchange = (e) => { st.sort = e.target.value; load(true); };
    $("#bYear").onchange = (e) => { st.year = e.target.value; load(true); };
    let t; $("#bQ").oninput = (e) => { clearTimeout(t); t = setTimeout(() => { st.q = e.target.value.trim(); load(true); }, 300); };
    $("#bWrite").onclick = () => form();
  }

  function offline() {
    $("#boardApp").innerHTML = `
      <p class="notice">로그인 없이 닉네임으로 쓰는 열린 게시판이다. 실명·이메일·전화번호는 받지 않고, 고치거나 지울 때는 글쓴이가 정한 비밀번호를 쓴다. 교우 인증은 하지 않는다.</p>
      <div class="chips">${CATS.map((c) => `<span class="chip">${c}</span>`).join("")}</div>
      <div class="offline"><b>게시판 서버 연결 전</b><br>모든 방문자가 같은 글을 보도록 서버 데이터베이스에 저장하는 게시판이다. 서버를 공개하면 이곳에서 바로 글을 쓸 수 있다.<br><span class="small">미리 만든 글이나 가상의 교우 글은 싣지 않는다.</span></div>`;
  }

  async function highlights() {
    try {
      const h = await api("/api/highlights");
      const li = (p) => `<li class="post" data-id="${p.id}"><div class="pt">${A.esc(p.title)}</div><div class="pm">${A.esc(p.cat)} · ${who(p)} · 공감 ${p.likes}</div></li>`;
      if (!h.latest.length) { $("#bHighlights").innerHTML = `<p class="muted">아직 글이 없다. 첫 글을 남겨 주세요.</p>`; return; }
      $("#bHighlights").innerHTML = `<div class="clips">
        <div><h3 class="h3">최신 글</h3><ul class="posts">${h.latest.map(li).join("")}</ul></div>
        <div><h3 class="h3">공감이 많은 글</h3><ul class="posts">${h.top.map(li).join("") || '<p class="muted">아직 공감한 글이 없다.</p>'}</ul></div></div>`;
      $("#bHighlights").onclick = (e) => { const p = e.target.closest(".post"); if (p) location.hash = "#/post/" + p.dataset.id; };
    } catch (e) { $("#bHighlights").innerHTML = ""; }
  }

  async function load(reset) {
    const request = ++listRequest;
    if (reset) { st.cursor = null; st.items = []; $("#bMore").innerHTML = ""; }
    const qs = new URLSearchParams({ sort: st.sort }); if (st.cat) qs.set("cat", st.cat); if (st.year) qs.set("year", st.year); if (st.q) qs.set("q", st.q); if (st.cursor) qs.set("cursor", st.cursor);
    try {
      const r = await api("/api/posts?" + qs);
      if (request !== listRequest) return;
      st.items = st.items.concat(r.posts); st.cursor = r.next;
      $("#bList").innerHTML = st.items.length ? st.items.map((p) => `<li class="post" data-id="${p.id}"><div class="pt">${A.esc(p.title)}</div><div class="pm">${A.esc(p.cat)} · ${who(p)} · ${dt(p.created_at)} · 공감 ${p.likes} · 댓글 ${p.comments}</div><div class="muted" style="font-size:14px">${A.esc(p.excerpt)}</div></li>`).join("") : `<p class="muted">조건에 맞는 글이 없다.</p>`;
      $("#bMore").innerHTML = st.cursor ? `<button class="btn ghost" id="bMoreBtn">더 보기</button>` : "";
      if (st.cursor) $("#bMoreBtn").onclick = () => load(false);
    } catch (e) {
      if (request === listRequest) $("#bList").innerHTML = `<p class="muted">게시판을 불러오지 못했다. (${A.esc(e.message)})</p>`;
    }
  }
  document.addEventListener("click", (e) => { const p = e.target.closest("#bList .post"); if (p) location.hash = "#/post/" + p.dataset.id; });

  function form(edit) {
    const f = $("#bForm");
    f.innerHTML = `<form class="pform" id="pf" autocomplete="off">
      <select name="cat" required ${edit ? "disabled" : ""}>${CATS.map((c) => `<option ${edit && edit.cat === c ? "selected" : ""}>${c}</option>`).join("")}</select>
      ${edit ? "" : `<div class="row"><input name="nick" required maxlength="20" placeholder="닉네임 (필수)"><input name="password" type="password" required minlength="4" maxlength="64" placeholder="수정·삭제용 비밀번호"></div>
      <div class="row"><input name="year" inputmode="numeric" pattern="[0-9]{2}" maxlength="2" placeholder="학번 두 자리 (선택)"><input name="dept" maxlength="30" placeholder="학과 (선택)"></div>`}
      <input name="title" required maxlength="80" placeholder="제목" value="${edit ? A.esc(edit.title) : ""}">
      <textarea name="body" required maxlength="5000" placeholder="내용 — 다른 사람의 실명·연락처 등 개인정보는 쓰지 말아 주세요.">${edit ? A.esc(edit.body) : ""}</textarea>
      ${edit ? `<input name="password" type="password" required placeholder="글 비밀번호">` : ""}
      <input name="website" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" aria-hidden="true">
      <p class="small">실명·이메일·전화번호를 받지 않는다. 연락처·주민번호로 보이는 내용이 있으면 올라가지 않는다. '운영자', '총학생회', '교우회' 등 공식 기구를 사칭하는 닉네임은 쓸 수 없다.</p>
      <div><button class="btn">${edit ? "고치기" : "올리기"}</button> <button type="button" class="btn ghost" id="pfCancel">취소</button></div>
    </form>`;
    $("#pfCancel").onclick = () => (f.innerHTML = "");
    $("#pf").onsubmit = async (e) => {
      e.preventDefault();
      const d = Object.fromEntries(new FormData(e.target));
      const request = postRequest;
      try {
        const result = edit
          ? await api("/api/posts/" + edit.id, { method: "PUT", body: d })
          : await api("/api/posts", { method: "POST", body: d });
        A.toast(edit ? "고쳤다" : "올렸다");
        load(true); highlights();
        if ($("#pf") !== e.target) return;
        f.innerHTML = "";
        if (request !== postRequest || location.hash.startsWith("#/post/")) return;
        if (edit) openPost(edit.id);
        else location.hash = "#/post/" + result.id;
      } catch (err) { A.toast(err.message); }
    };
    f.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function openPost(id) {
    const request = ++postRequest;
    const hash = "#/post/" + id;
    const current = () => request === postRequest && location.hash === hash;
    if (!API) { A.openDetail("게시글", `<p>게시판 서버 연결 전이다.</p>`); return; }
    // 수정 후 다시 열 때는 같은 방문 기록에 상세 주소를 복원한다.
    if (location.hash !== hash) history.replaceState(history.state, "", hash);
    try {
      const p = await api("/api/posts/" + encodeURIComponent(id));
      if (!current()) return;
      A.openDetail("안암광장 · " + p.cat, `
        <h2 id="detailTitle">${A.esc(p.title)}</h2>
        <p class="pm src">${who(p)} · ${dt(p.created_at)}${p.updated_at ? " (수정됨)" : ""}</p>
        <div style="white-space:pre-wrap;font-size:17px;line-height:1.85">${A.esc(p.body)}</div>
        <p style="margin-top:20px"><button class="btn" id="dLike">공감 ${p.likes}</button>
          <button class="btn ghost" id="dEdit">수정</button> <button class="btn ghost" id="dDel">삭제</button> <button class="btn ghost" id="dReport">신고</button></p>
        <h3 class="sub-h">댓글 ${p.comments.length}</h3>
        <div>${p.comments.map((c) => `<div class="comment"><b>${A.esc(c.nick)}</b> <span class="small">${dt(c.created_at)}</span> <button class="small" data-cdel="${c.id}" style="background:none;border:0;text-decoration:underline">삭제</button> <button class="small" data-crep="${c.id}" style="background:none;border:0;text-decoration:underline">신고</button><div style="white-space:pre-wrap">${A.esc(c.body)}</div></div>`).join("") || '<p class="muted">첫 댓글을 남겨 주세요.</p>'}</div>
        <form class="pform" id="cf"><div class="row"><input name="nick" required maxlength="20" placeholder="닉네임"><input name="password" type="password" required minlength="4" placeholder="삭제용 비밀번호"></div>
          <textarea name="body" required maxlength="1000" placeholder="댓글" style="min-height:80px"></textarea><input name="website" tabindex="-1" style="position:absolute;left:-9999px" aria-hidden="true"><div><button class="btn">댓글 달기</button></div></form>
        <div class="support-mini"><span>모교와 후배를 응원합니다</span><a href="https://www.kuaa.or.kr/member/service/payment1.do" target="_blank" rel="noopener">교우회비 ↗</a><a href="https://give.korea.ac.kr/sites/give/index.do" target="_blank" rel="noopener">발전기금 ↗</a></div>`);
      $("#dLike").onclick = async () => { try { const r = await api(`/api/posts/${p.id}/like`, { method: "POST" }); if (current()) $("#dLike").textContent = "공감 " + r.likes; } catch (e) { A.toast(e.message); } };
      $("#dEdit").onclick = () => { A.closeDetail(); form(p); };
      $("#dDel").onclick = async () => { const pw = prompt("글 비밀번호"); if (!pw) return; try { await api("/api/posts/" + p.id, { method: "DELETE", body: { password: pw } }); A.toast("지웠다"); if (current()) A.closeDetail(); load(true); highlights(); } catch (e) { A.toast(e.message); } };
      const report = async (type, rid) => { const reason = prompt("신고 사유 (개인정보 노출, 사칭, 욕설·혐오, 도배 등)"); if (!reason) return; try { await api("/api/report", { method: "POST", body: { type, id: rid, reason } }); A.toast("신고를 접수했다"); } catch (e) { A.toast(e.message); } };
      $("#dReport").onclick = () => report("post", p.id);
      $("#detailBody").onclick = async (e) => {
        const d = e.target.closest("[data-cdel]"), r = e.target.closest("[data-crep]");
        if (d) { const pw = prompt("댓글 비밀번호"); if (!pw) return; try { await api("/api/comments/" + d.dataset.cdel, { method: "DELETE", body: { password: pw } }); if (current()) openPost(p.id); } catch (er) { A.toast(er.message); } }
        if (r) report("comment", r.dataset.crep);
      };
      $("#cf").onsubmit = async (e) => { e.preventDefault(); try { await api(`/api/posts/${p.id}/comments`, { method: "POST", body: Object.fromEntries(new FormData(e.target)) }); if (current()) openPost(p.id); } catch (er) { A.toast(er.message); } };
    } catch (e) { if (current()) A.openDetail("게시글", `<p>${A.esc(e.message)}</p>`); }
  }

  async function homeMini() {
    const el = $("#homeBoard");
    if (!API) { el.innerHTML = `<div class="offline"><b>게시판 서버 연결 전</b><br>공개 승인 뒤 교우들이 쓴 글이 이곳에 뜬다. 미리 만든 글이나 가상의 교우 글은 싣지 않는다.</div>`; return; }
    try {
      const h = await api("/api/highlights");
      el.innerHTML = h.latest.length ? `<ul class="posts">${h.latest.slice(0, 5).map((p) => `<li class="post" onclick="location.href='board.html#/post/${p.id}'"><div class="pt">${A.esc(p.title)}</div><div class="pm">${A.esc(p.cat)} · ${who(p)}</div></li>`).join("")}</ul>` : `<p class="muted">아직 글이 없다. 첫 글을 남겨 주세요.</p>`;
    } catch (e) { el.innerHTML = `<p class="muted">게시판을 불러오지 못했다.</p>`; }
  }

  document.addEventListener("site:ready", () => {
    A = window.SITE; A.board = { openPost };
    if ($("#homeBoard")) homeMini();
    if (!$("#boardApp")) return;
    if (!API) { offline(); return; }
    shell(); highlights(); load(true);
    const go = () => {
      if (location.hash.startsWith("#/post/")) openPost(location.hash.slice(7));
      else { ++postRequest; A.closeDetail(); }
    };
    addEventListener("hashchange", go); go();
  });
})();

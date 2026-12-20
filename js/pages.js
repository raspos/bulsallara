/* 페이지별 화면. data/*.json 을 고치면 목록이 함께 바뀐다. */
(function () {
  "use strict";
  const { D, $, esc, fmt, load, srcFold, frame, threadsFrame, credit, clipCard, toast, page } = window.SITE;
  const pick = (arr, ids) => ids.map((i) => arr.find((x) => x.id === i)).filter(Boolean);

  /* ---------- 공통 조각 ---------- */
  function numsHTML(light) {
    const K = D.assembly.keyNumbers, show = ["present", "yes1", "rate1", "wait"];
    const short = { present: "18일 01:04 개의 선언 때 출석. 정족수 2,000명", yes1: "표결 참여 2,201명 중 규탄 결의 찬성. 반대 9 · 기권 26", rate1: "찬성 2,166 ÷ 표결 참여 2,201. 표결에 나온 학생 기준", wait: "17일 18:30 소집 → 18일 01:04 개의" };
    return `<div class="nums ${light ? "light" : ""}">${pick(K, show).map((k) => `<div class="num ${k.id === "present" || k.id === "rate1" ? "hl" : ""}"><div class="v">${esc(k.display)}${k.unit ? `<small>${esc(k.unit)}</small>` : ""}</div><div class="l">${esc(k.label)}</div><div class="d">${esc(short[k.id])}</div></div>`).join("")}</div>`;
  }
  function sceneHTML(s) {
    return `<div class="scene">${frame(s.video)}${credit(s.video)}<div class="t">${esc(s.title)}</div><p class="c">${esc(s.caption)}</p></div>`;
  }
  function newsRows(items) {
    return `<ul class="rows">${items.map((n) => `<li><span class="date">${esc(n.date.replace(/-/g, "."))}</span><span class="tag">${esc(n.tag)}</span><a class="t" href="${esc(n.url)}" target="_blank" rel="noopener">${esc(n.title)}</a><p>${esc(n.summary)} <span class="muted small">— ${esc(n.outlet)}</span></p></li>`).join("")}</ul>`;
  }

  /* ---------- 메인 ---------- */
  async function home() {
    await load(["sources", "assembly", "voices102", "scenes", "news", "rankings", "koyonjeon"]);
    $("#homeNums").innerHTML = numsHTML(false) + `<a class="more" href="assembly.html">그날의 숫자와 시간 전체 보기</a>`;
    if (window.FRONTPAGES && $("#homeFrontpages")) await window.FRONTPAGES.render("#homeFrontpages");
    const homeCard = window.VOICES_ARCHIVE ? (v) => window.VOICES_ARCHIVE.voiceCard(v, { short: true }) : (v) => voiceCard(v, { short: true });
    $("#homeClips").innerHTML = `<div class="vk-grid home-grid">${pick(D.voices102.voices, D.voices102.home).map(homeCard).join("")}</div><a class="more" href="voices.html">102개의 목소리 전체 보기</a>`;
    $("#homeScenes").innerHTML = `<div class="scenes">${pick(D.scenes.scenes, ["s-cold", "s-count", "s-pass"]).map(sceneHTML).join("")}</div><a class="more" href="assembly.html#scenes">장면 더 보기</a>`;
    $("#homeNews").innerHTML = newsRows(D.news.items.slice(0, 5)) + `<a class="more" href="today.html">고려대 TODAY</a>`;
    const r = D.rankings.headline;
    const kjStats = window.KOYONJEON_DB ? window.KOYONJEON_DB.computeStats(D.koyonjeon.regular) : null;
    const kjLine = kjStats ? `정기전(1965–2026) 원자료 기준 ${kjStats.overall.ku}승 ${kjStats.overall.draw}무 ${kjStats.overall.yu}패` : "1965–2026 연도별·종목별 기록";
    if ($("#homeHub")) {
      $("#homeHub").innerHTML = `<div class="cats">
        <a class="cat" href="admission.html"><span class="k">우리 아이 고대 보내기</span><div class="t">최근 5개년 서울·세종 입시 데이터</div><p id="homeAdmission">2028 시행계획 변경사항.</p></a>
        <a class="cat" href="koyonjeon.html"><span class="k">고연전</span><div class="t">${esc(kjLine)}</div><p>야구·농구·아이스하키·럭비·축구 연도×종목 승패 히트맵과 SPORTS KU 영상.</p></a>
        <a class="cat" href="voices.html"><span class="k">102개의 목소리</span><div class="t">그날 밤 단상에 선 학생들의 기록</div><p>실제 총회 발언과 인터뷰를 구분해 집계하고 원 영상으로 연결.</p></a>
      </div>`;
      // 입시 통계가 늦어져도 나머지 홈 섹션과 게시판은 바로 표시한다.
      load(["admissions_explorer"]).then(({ admissions_explorer: ae }) => {
        const count = (campus) => ae.departments.filter((d) => d.campus === campus).length;
        $("#homeAdmission").textContent = `서울 ${count("seoul")}개 · 세종 ${count("sejong")}개 모집단위, ${fmt(ae.records.length)}건 기록, 2028 시행계획 변경사항.`;
      }).catch((err) => console.warn("입시 통계", err));
    }
    $("#homeCats").innerHTML = `<div class="cats">
      <a class="cat" href="history.html"><span class="k">고대의 역사</span><div class="t">1960년 4월 18일, 3천여 명이 거리로</div><p>보성전문에서 2026년 학생총회까지. 학생들이 함께 결정한 순간들.</p></a>
      <a class="cat" href="today.html"><span class="k">고려대 TODAY</span><div class="t">중앙일보 대학평가 공동 1위</div><p>${r.score}점 / ${r.maxScore}점 · 학생성과 부문 1위</p></a>
      <a class="cat" href="admission.html#roadmap"><span class="k">우리 아이 고대 보내기</span><div class="t">초등학생부터 고3까지</div><p>입시 경쟁보다 관심사와 읽기, 진로 탐색부터.</p></a>
    </div>`;
  }

  /* ---------- 학생총회 ---------- */
  async function assembly() {
    await load(["sources", "assembly", "scenes", "videos"]);
    const A = D.assembly;
    $("#aNums").innerHTML = `<div class="nums light">${A.keyNumbers.map((k) => `<div class="num ${["present", "rate1"].includes(k.id) ? "hl" : ""}"><div class="v">${esc(k.display)}${k.unit ? `<small>${esc(k.unit)}</small>` : ""}</div><div class="l">${esc(k.label)} <span class="muted small">${esc(k.at)}</span></div><div class="d">${esc(k.definition)}</div></div>`).join("")}</div>
      ${srcFold([...new Set(A.keyNumbers.flatMap((k) => k.sources))])}`;
    const vb = (v) => `<div class="vote"><div class="h3">${esc(v.label)} — ${esc(v.result)}</div><div class="muted small">${esc(v.time)} · ${esc(v.method)} · 표결 참여 ${fmt(v.voters)}명</div>
      <div class="vbar" role="img" aria-label="찬성 ${v.yes}, 반대 ${v.no}, 기권 ${v.abstain}"><span class="y" style="flex:${v.yes}"></span><span class="n" style="flex:${v.no}"></span><span class="a" style="flex:${v.abstain}"></span></div>
      <div class="vlegend"><span><i style="background:var(--crimson)"></i>찬성<b>${fmt(v.yes)}</b>${((v.yes / v.voters) * 100).toFixed(1)}%</span><span><i style="background:var(--ochre)"></i>반대<b>${fmt(v.no)}</b></span><span><i style="background:#8d7f78"></i>기권<b>${fmt(v.abstain)}</b></span></div></div>`;
    const P = A.proceduralVote;
    $("#aVotes").innerHTML = A.votes.map(vb).join("") + `
      <div class="vote"><div class="h3">정족수와 개의 출석</div><div class="qtrack" role="img" aria-label="정족수 2,000 대비 출석 2,151"><div class="qfill" style="width:${(2151 / 2400) * 100}%"></div><div class="qline" style="left:${(2000 / 2400) * 100}%"></div></div><div class="muted small">검은 막대 2,151명 · 붉은 선 정족수 2,000명</div></div>
      <details class="fold"><summary>더 알아보기 — 안건 원제, 무기명 투표 표결, 읽을 때 주의할 점</summary><div class="fold-body">
        ${A.event.agendas.map((a) => `<p><b>제${a.no}호</b> ${esc(a.title)}</p>`).join("")}
        <p>${esc(A.event.context)}</p>
        <p><b>${esc(P.label)}</b> 찬성 ${P.yes} · 반대 ${fmt(P.no)} · 기권 ${P.abstain}, ${esc(P.result)}. ${esc(P.note)}</p>
        ${A.caveats.map((c) => `<p>${esc(c.text)}</p>`).join("")}
      </div></details>${srcFold([...new Set(A.votes.flatMap((v) => v.sources).concat(P.sources, A.caveats.flatMap((c) => c.sources)))])}`;
    timeline();
    $("#aScenes").innerHTML = `<div class="scenes">${D.scenes.scenes.map(sceneHTML).join("")}</div>`;
    if (window.FRONTPAGES && $("#aFrontpages")) await window.FRONTPAGES.render("#aFrontpages");
    $("#aReports").innerHTML = `<div class="scenes">${D.scenes.reports.map((r) => `<div class="scene">${frame(r)}${credit(r)}<div class="t">${esc(r.title)}</div></div>`).join("")}</div>`;
    const V = D.videos.videos.filter((v) => !v.start);
    $("#aArchive").innerHTML = `<ul class="rows">${V.map((v) => `<li><span class="date">${esc(v.date.replace(/-/g, "."))} · ${esc(v.duration)}</span><a class="t" href="https://www.youtube.com/watch?v=${esc(v.id)}" target="_blank" rel="noopener">${esc(v.title)}</a><p>${esc(v.summary)}</p></li>`).join("")}</ul>
      <details class="fold"><summary>영상 이용 조건</summary><div class="fold-body">${esc(D.videos.license)}</div></details>`;
    $("#aLive").innerHTML = frame({ id: "y66tYxay3q0" }) + credit({ id: "y66tYxay3q0", outlet: "KUTV", date: "2026-12-17 18:23 ~ 18일 03:42", duration: "9:07:40", kutv: true });
  }

  function timeline() {
    const A = D.assembly, el = $("#aChart");
    const hms = (s) => `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
    const draw = () => {
      const narrow = el.clientWidth < 600, W = narrow ? 420 : 760, H = narrow ? 300 : 330, L = 46, R = 12, T = 44, B = 40, ymax = 2400;
      const t0 = Date.parse("2026-12-17T18:00:00+09:00"), t1 = Date.parse("2026-12-18T04:00:00+09:00");
      const X = (t) => L + ((Date.parse(t + ":00+09:00") - t0) / (t1 - t0)) * (W - L - R), Y = (v) => T + (1 - v / ymax) * (H - T - B);
      let g = "";
      [0, 500, 1000, 1500, 2000].forEach((v) => (g += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="rgba(22,6,7,.1)"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="#6b5a55">${fmt(v)}</text>`));
      ["18:00", "20:00", "22:00", "00:00", "02:00", "04:00"].forEach((l, i) => { const x = L + (i / 5) * (W - L - R); g += `<text x="${x}" y="${H - B + 18}" text-anchor="middle" font-size="11" fill="#6b5a55">${l}</text>`; });
      g += `<line x1="${L}" x2="${W - R}" y1="${H - B}" y2="${H - B}" stroke="#160607" stroke-width="1.5"/><line x1="${L}" x2="${W - R}" y1="${Y(2000)}" y2="${Y(2000)}" stroke="#9b1b2a" stroke-width="2" stroke-dasharray="6 4"/><text x="${W - R}" y="${Y(2000) - 8}" text-anchor="end" font-size="12" font-weight="800" fill="#9b1b2a">정족수 2,000</text>`;
      [["2026-12-17T18:30", "소집"], ["2026-12-18T01:04", "개의"], ["2026-12-18T02:58", "1안 가결"], ["2026-12-18T03:37", "산회"]].forEach(([t, l], i) => { const x = X(t); g += `<line x1="${x}" x2="${x}" y1="${T}" y2="${H - B}" stroke="rgba(22,6,7,.3)" stroke-dasharray="2 3"/><text x="${x + 4}" y="${T - 30 + (i % 3) * 12}" font-size="11" font-weight="800" fill="#160607">${l}</text>`; });
      const marks = [];
      A.timeline.filter((p) => p.t.includes("T")).forEach((p) => {
        if (p.count != null && p.clock !== "18일 01:04") marks.push({ x: X(p.t), y: Y(p.count), v: p.count, c: p.clock, solid: true });
        (p.conflict || []).forEach((c) => marks.push({ x: X(p.t), y: Y(c.count), v: c.count, c: p.clock + " · 매체마다 다름", solid: false }));
      });
      marks.forEach((m, i) => { g += `<line x1="${m.x}" x2="${m.x}" y1="${H - B}" y2="${m.y}" stroke="${m.solid ? "rgba(155,27,42,.25)" : "rgba(185,138,58,.4)"}" stroke-width="2"/><circle cx="${m.x}" cy="${m.y}" r="6" fill="${m.solid ? "#9b1b2a" : "#f4efe6"}" stroke="${m.solid ? "#f4efe6" : "#b98a3a"}" stroke-width="2.5"/><circle class="hit" data-i="${i}" cx="${m.x}" cy="${m.y}" r="16" fill="transparent"/>`; });
      [["2026-12-17T20:30", 773], ["2026-12-18T00:00", 1532], ["2026-12-18T01:00", 2151]].forEach(([t, v]) => (g += `<text x="${X(t) - 8}" y="${Y(v) - 12}" text-anchor="end" font-size="13" font-weight="900" fill="#160607">${fmt(v)}</text>`));
      el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="참석 인원 집계: 19:00 552명, 20:30 773명, 22:30 1,011명, 23:00 1,019명 또는 932명, 00:00 1,532명, 00:30 1,718명, 01:00 2,151명">${g}</svg><div class="tip" id="tip"></div>`;
      const tip = $("#tip");
      el.querySelectorAll(".hit").forEach((h) => { const show = () => { const m = marks[h.dataset.i], k = el.clientWidth / W; tip.innerHTML = `<b>${esc(m.c)}</b><br>${fmt(m.v)}명`; tip.style.left = Math.min(m.x * k + 10, el.clientWidth - 180) + "px"; tip.style.top = m.y * k - 10 + "px"; tip.style.opacity = 1; }; h.onmouseenter = show; h.onclick = show; h.onmouseleave = () => (tip.style.opacity = 0); });
    };
    draw(); let w = innerWidth; addEventListener("resize", () => { if ((innerWidth < 600) !== (w < 600)) { w = innerWidth; draw(); } });
    $("#aLegend").innerHTML = `<span class="small muted">● 보도된 집계 시각 · ○ 23:00는 매체마다 수치가 다르다(1,019 / 932) · 집계가 없는 시간은 잇지 않았다</span>`;
    $("#aLog").innerHTML = A.timeline.map((t) => `<li class="${t.key ? "key" : ""}"><span class="clock">${esc(t.clock)}</span><span class="ttl">${esc(t.title)}</span><p>${esc(t.text)}</p>
      ${t.video ? `<button class="jump" data-v="${esc(t.video.id)}" data-s="${t.video.start}">▶ 생중계 ${hms(t.video.start)}</button>` : ""}
      ${t.note ? `<details class="fold"><summary>더 알아보기</summary><div class="fold-body">${esc(t.note)}</div></details>` : ""}</li>`).join("") + "";
    $("#aLog").insertAdjacentHTML("afterend", srcFold([...new Set(A.timeline.flatMap((t) => t.sources))]));
    $("#aLog").onclick = (e) => { const b = e.target.closest(".jump"); if (!b) return; const f = $("#aLive .frame"); f.dataset.start = b.dataset.s; f.querySelector(".lite") ? f.querySelector(".lite").click() : (f.innerHTML = `<button class="lite"></button>`, f.querySelector(".lite").click()); f.scrollIntoView({ behavior: "smooth", block: "center" }); };
  }

  /* ---------- 학생들의 목소리 ---------- */
  /* ---------- 102개의 목소리 ---------- */
  const KINDS = [["free", "자유발언"], ["pro", "찬성 토론"], ["con", "반대 토론"], ["chair", "학생총회 의장"], ["scene", "현장 장면"], ["interview", "총회 이후 인터뷰"], ["agenda", "안건 설명"], ["etc", "총회 발언"]];
  const kindLabel = (k) => (KINDS.find((x) => x[0] === k) || [k, k])[1];
  const hms = (s) => { s = +s || 0; const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60; return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0"); };
  function voiceCard(v, opt = {}) {
    const SR = D.sources.sources;
    const who = [v.dept, v.year ? v.year + "학번" : ""].filter(Boolean).join(" ") || v.who || "";
    const main = v.kutv ? { id: v.kutv.id, start: v.kutv.start, end: v.kutv.end, outlet: "KUTV 생중계", kutv: true, duration: v.kutv.end ? hms(v.kutv.end - v.kutv.start) : "", thumbFrom: v.kutv.thumbFrom, cap: v.kutv.thumbFrom ? "" : who, capSub: v.kutv.thumbFrom ? "" : "KUTV 생중계 " + hms(v.kutv.start) + "부터" } : v.video || null;
    const player = main ? frame(main) + credit(main) + (v.kutv ? `<div class="tc">생중계 ${hms(v.kutv.start)}부터${v.kutv.end ? " " + hms(v.kutv.end) + "까지" : ""}</div>` : "") : v.threads ? threadsFrame(v.threads) : "";
    const lines = (v.lines || []).map((l) => `<li><p>“${esc(l.text)}”</p><span>${esc((SR[l.src] || {}).outlet || l.src)}${l.at ? " · " + esc(l.at) : ""}</span></li>`).join("");
    const rel = (v.related || []).map((r) => `<li><a href="${esc(r.url || "https://www.youtube.com/watch?v=" + r.id + (r.start ? "&t=" + r.start + "s" : ""))}" target="_blank" rel="noopener">${esc(r.outlet)}${r.note ? " — " + esc(r.note) : ""} ↗</a>${r.edited ? '<span class="tag">편집본</span>' : ""}</li>`).join("");
    const title = v.quote ? `“${esc(v.quote)}”` : esc(v.headline || who + "의 발언");
    if (opt.short) return `<article class="vcard short" id="${esc(v.id)}"><div class="vk ${esc(v.kind)}">${esc(kindLabel(v.kind))}</div>${player}<h3 class="vq">${title}</h3><div class="vw">${esc(who)}</div></article>`;
    return `<article class="vcard" id="${esc(v.id)}">
      <div class="vk ${esc(v.kind)}">${esc(kindLabel(v.kind))}${v.order ? `<span>발언 순서 ${v.order}</span>` : ""}</div>
      ${player}
      <h3 class="vq">${title}</h3>
      <div class="vw">${esc(who)}${v.role ? `<span>${esc(v.role)}</span>` : ""}</div>
      ${lines ? `<details class="fold"><summary>기사에 실린 발언 보기</summary><div class="fold-body"><ul class="vlines">${lines}</ul><p class="muted small">전체 발언은 위 영상에서 들을 수 있다.</p></div></details>` : ""}
      ${rel ? `<details class="fold"><summary>관련 영상</summary><div class="fold-body"><ul class="srcs">${rel}</ul></div></details>` : ""}
      ${srcFold(v.sources || [], "출처 보기", v.verification ? `<p class="small muted">검증: ${esc(v.verification.quoteBasis || "")}${v.verification.timecodeNote ? " · " + esc(v.verification.timecodeNote) : ""} · 원본 음성 직접 대조: ${v.verification.audioVerified ? "완료" : "대기"}</p>` : "")}
      <button class="share" data-share="${esc(v.id)}">이 발언 공유</button>
    </article>`;
  }
  document.addEventListener("click", async (e) => {
    const b = e.target.closest("[data-share]"); if (!b) return;
    const url = location.origin + location.pathname.replace(/[^/]*$/, "") + "voices.html#" + b.dataset.share;
    try { if (navigator.share) await navigator.share({ title: "102개의 목소리", url }); else { await navigator.clipboard.writeText(url); toast("링크를 복사했다"); } } catch (_) {}
  });
  async function voices() {
    if (window.VOICES_ARCHIVE) {
      await window.VOICES_ARCHIVE.initArchive();
      return;
    }
    await load(["sources", "voices102"]);
    const V = D.voices102;
    let kind = "all", q = "";
    const norm = (s) => String(s || "").toLowerCase();
    const recs = V.voices.filter((v) => v.counted !== false);
    const floorRecs = recs.filter((v) => (v.group || (v.kind === "interview" ? "interview" : v.kind === "scene" ? "scene" : "floor")) === "floor");
    const floorVids = floorRecs.filter((v) => v.kutv || v.video || v.threads);
    const otherRecs = recs.filter((v) => v.group === "interview" || v.group === "scene" || v.kind === "interview" || v.kind === "scene");
    $("#vCount").innerHTML = `<div class="num"><b>${fmt(V.total)}</b><span>마이크를 잡은 학생<small>${esc(V.totalSrc)}</small></span></div><div class="num"><b>${floorRecs.length}</b><span>확보한 총회 발언<small>인터뷰·현장 장면 제외</small></span></div><div class="num"><b>${floorVids.length}</b><span>영상 확보 총회 발언<small>KUTV·언론·SNS 원문</small></span></div><div class="num"><b>${otherRecs.length}</b><span>인터뷰 · 현장 장면<small>총회 발언과 별도 집계</small></span></div>`;
    const draw = () => {
      const list = V.voices.filter((v) => (kind === "all" || v.kind === kind) && (!q || norm([v.quote, v.headline, v.dept, v.year, v.role, (v.lines || []).map((l) => l.text).join(" ")].join(" ")).includes(norm(q))));
      $("#vList").innerHTML = list.length ? `<div class="vgrid">${list.map((v) => voiceCard(v)).join("")}</div>` : `<p class="muted">찾는 발언이 없다.</p>`;
    };
    $("#vKinds").innerHTML = [["all", "전체"]].concat(KINDS).map(([k, l]) => `<button class="chip" data-k="${k}" aria-pressed="${k === "all"}">${esc(l)}<small>${k === "all" ? V.voices.length : V.voices.filter((v) => v.kind === k).length}</small></button>`).join("");
    $("#vKinds").onclick = (e) => { const b = e.target.closest(".chip"); if (!b) return; kind = b.dataset.k; $("#vKinds").querySelectorAll(".chip").forEach((x) => x.setAttribute("aria-pressed", x === b)); draw(); };
    $("#vq").oninput = (e) => { q = e.target.value.trim(); draw(); };
    $("#vPolicy").innerHTML = `<details class="fold"><summary>수록 원칙</summary><div class="fold-body">${V.policy.map((p) => `<p>${esc(p)}</p>`).join("")}</div></details>`;
    if ($("#vOthers")) $("#vOthers").innerHTML = (V.others || []).map((o) => `<li><a href="${esc(o.url)}" target="_blank" rel="noopener">${esc(o.label)} ↗</a><span>${esc(o.note)}</span></li>`).join("");
    draw();
    if (location.hash) { const t = document.getElementById(location.hash.slice(1)); if (t) setTimeout(() => t.scrollIntoView(), 80); }
  }

  /* ---------- 역사 ---------- */
  async function historyPage() {
    await load(["history", "chronicle"]);
    const C = D.chronicle, H = D.history, ev = C.events;
    const cats = [...new Set(ev.map((e) => e.category))];
    let cat = "";
    const srcs = (e) => `<details class="fold"><summary>출처 보기</summary><div class="fold-body"><ul class="srcs">${e.sources.map((x) => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.name)} ↗</a></li>`).join("")}</ul></div></details>`;
    const fig = (e) => e.image ? `<figure class="ev-fig"><a href="${esc(e.image.page)}" target="_blank" rel="noopener"><img src="${esc(e.image.src)}" alt="${esc(e.image.caption)}" loading="lazy" decoding="async"></a><figcaption>${esc(e.image.caption)}<span>${esc(e.image.credit)} · <a href="${esc(e.image.licenseUrl)}" target="_blank" rel="noopener">${esc(e.image.license)}</a></span></figcaption></figure>` : "";
    const item = (e) => `<li class="ev ${e.featured ? "big" : ""} ${e.image ? "has-img" : ""}" id="${esc(e.id)}" data-c="${esc(e.category)}"><div class="ev-date">${esc(e.date_label)}</div><div class="ev-body"><span class="ev-cat">${esc(e.category)}</span><h3>${esc(e.title)}</h3><p>${esc(e.body)}</p>${fig(e)}${e.video ? frame(e.video) + credit(e.video) : ""}${srcs(e)}</div></li>`;
    const ERAS = [[1900, 1949, "1905 — 1940년대"], [1950, 1969, "1950 — 1960년대"], [1970, 1979, "1970년대"], [1980, 1989, "1980년대"], [1990, 2009, "1990 — 2000년대"], [2010, 2100, "2010 — 2026"]];
    const yr = (e) => parseInt(e.date, 10);
    const draw = () => {
      const list = ev.filter((e) => !cat || e.category === cat);
      $("#hChron").innerHTML = ERAS.map(([a, b, l], i) => { const xs = list.filter((e) => yr(e) >= a && yr(e) <= b); return xs.length ? `<li class="era-head" id="era${i}"><span>${esc(l)}</span><small>${xs.length}개의 기록</small></li>` + xs.map(item).join("") : ""; }).join("");
      $("#hEras").innerHTML = ERAS.map(([a, b, l], i) => list.some((e) => yr(e) >= a && yr(e) <= b) ? `<a href="#era${i}">${esc(l)}</a>` : "").join("");
    };
    $("#hCats").innerHTML = [""].concat(cats).map((c) => `<button class="chip" data-c="${esc(c)}" aria-pressed="${c === cat}">${esc(c || "전체")}</button>`).join("");
    $("#hCats").onclick = (e) => { const b = e.target.closest(".chip"); if (!b) return; cat = b.dataset.c; $("#hCats").querySelectorAll(".chip").forEach((x) => x.setAttribute("aria-pressed", x === b)); draw(); };
    $("#hNote").innerHTML = `<details class="fold"><summary>이 연대기에 대하여</summary><div class="fold-body"><p>${esc(C.editorial_note.split("출처 페이지의")[0].trim())}</p><p>${esc(C.mediaPolicy)}</p><p>기준일 ${esc(C.as_of)} · ${ev.length}개 사건</p></div></details>`;
    draw();
    $("#hAssemblies").innerHTML = `<thead><tr><th>연도</th><th>일시</th><th>결과</th><th>안건</th><th>인원</th><th>영상</th></tr></thead><tbody>${H.assemblies.map((a) => `<tr class="${a.year === "2026" ? "now" : ""}"><td><b>${esc(a.year)}</b></td><td>${esc(a.date)}</td><td>${esc(a.status)}</td><td>${esc(a.agenda)}</td><td>${esc(a.turnout || "확인 중")}</td><td>${a.video ? `<a href="https://www.youtube.com/watch?v=${esc(a.video)}" target="_blank" rel="noopener">보기</a>` : ""}</td></tr>`).join("")}</tbody>`;
    await load(["sources"]);
    $("#hAssemblies").insertAdjacentHTML("afterend", `<details class="fold"><summary>더 알아보기</summary><div class="fold-body">${H.assemblies.map((a) => `<p><b>${esc(a.date)}</b> ${esc(a.note)}</p>`).join("")}<p>${esc(H.assembliesNote)}</p></div></details>` + srcFold([...new Set(H.assemblies.flatMap((a) => a.sources))]));
  }

  /* ---------- 고려대 TODAY ---------- */
  async function today() {
    await load(["sources", "rankings", "news"]);
    const R = D.rankings, h = R.headline;
    $("#tRank").innerHTML = `<div class="big1">1<small>위 (공동)</small></div>
      <p class="lead" style="margin-top:14px"><b>${esc(h.title)}</b><br>${esc(h.subject)} · ${h.score}점 / ${h.maxScore}점 · 전년 ${esc(h.prevRank)}</p>
      <div class="meter"><i style="width:${(h.score / h.maxScore) * 100}%"></i></div>
      <ul class="metrics">${R.metrics.map((m) => `<li><div class="l">${esc(m.label)}</div><div class="v">${esc(m.value)}</div><div class="d">${esc(m.detail)}</div></li>`).join("")}</ul>
      <ul class="rows" style="margin-top:26px">${R.top.map((t) => `<li style="display:flex;justify-content:space-between;${t.us ? "color:var(--crimson);font-weight:900" : ""}"><span>${esc(t.rank)}위 · ${esc(t.name)}</span><span>${t.score ? t.score + "점" : "—"}</span></li>`).join("")}</ul>
      ${R.world.map((w) => `<p style="margin-top:22px"><b>${esc(w.label)}</b> <span style="font-weight:900;font-size:24px;color:var(--crimson)">${esc(w.value)}</span><br><span class="muted small">${esc(w.detail)}</span></p>`).join("")}
      <details class="fold"><summary>평가 대상과 방법</summary><div class="fold-body"><p>${esc(h.method)}</p><p>${esc(h.note)}</p><p>${esc(R.topNote)}</p><p>${esc(R.caution)}</p></div></details>
      ${srcFold([...new Set(h.sources.concat(R.world.flatMap((w) => w.sources)))])}`;
    $("#tNews").innerHTML = newsRows(D.news.items);
  }

  /* ---------- 입시 ---------- */
  async function admission() {
    await load(["admissions"]);
    if (window.ADMISSION_EXPLORER) await window.ADMISSION_EXPLORER.init();
    const A = D.admissions; let st = 0;
    const draw = () => {
      const s = A.roadmap[st];
      $("#adRoad").innerHTML = `<div class="tabs" role="tablist">${A.roadmap.map((r, i) => `<button role="tab" aria-selected="${i === st}" data-i="${i}">${esc(r.stage)}</button>`).join("")}</div>
        <div style="padding:20px 0"><div class="h3" style="font-size:26px">${esc(s.focus)}</div><ul>${s.items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul><p class="muted small">피하고 싶은 것: ${esc(s.avoid)}</p></div>`;
      $("#adRoad .tabs").onclick = (e) => { const b = e.target.closest("button"); if (b) { st = +b.dataset.i; draw(); } };
    };
    draw();
    $("#adTracks").innerHTML = `<ul class="rows">${A.tracks.map((t) => `<li><b>${esc(t.name)}</b><p style="opacity:1">${esc(t.text)}</p></li>`).join("")}</ul><details class="fold"><summary>더 알아보기</summary><div class="fold-body">${esc(A.tracksNote)}</div></details>`;
    $("#adFields").innerHTML = `<div class="fieldgrid">${A.fields.map((f) => `<div class="field"><b>${esc(f.label)}</b>${(f.links || []).length ? `<ul>${f.links.map((l) => `<li><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.name)} ↗</a></li>`).join("")}</ul>` : `<ul><li><a href="${esc(A.official.url)}" target="_blank" rel="noopener">입학처 학과 안내 ↗</a></li></ul>`}</div>`).join("")}</div><p class="muted small">${esc(A.fieldsNote)} <a href="${esc(A.official.url)}" target="_blank" rel="noopener">${esc(A.official.label)} ↗</a></p>`;
    $("#adPrinciple").innerHTML = `<details class="fold"><summary>이 페이지의 원칙</summary><div class="fold-body">${esc(A.principle)}</div></details>`;
  }

  /* ---------- 응원 ---------- */
  async function support() {
    await load(["sources", "support"]);
    const S = D.support, f = S.fee, g = S.fund;
    $("#spBody").innerHTML = `
      <div class="btn-row"><a class="btn" href="${esc(f.payUrl)}" target="_blank" rel="noopener">교우회비 납부 ↗</a><a class="btn ghost" href="${esc(g.homeUrl)}" target="_blank" rel="noopener">발전기금 안내 ↗</a><a class="btn ghost" href="${esc(g.giveUrl)}" target="_blank" rel="noopener">발전기금 온라인 기부 ↗</a></div>
      <p class="muted">${esc(S.principle)}</p>
      <div class="h3" style="margin-top:34px">교우회비</div><p>연회비 <b>${esc(f.annual)}</b> · 평생회비 <b>${esc(f.lifetime)}</b>. ${f.uses.map(esc).join(", ")}에 쓰인다.</p>
      <details class="fold"><summary>회원 혜택</summary><div class="fold-body">${esc(f.benefits)} ${esc(f.contact)}.</div></details>
      <div class="h3" style="margin-top:28px">발전기금</div><p>${esc(g.text)}</p>
      <div class="h3" style="margin-top:28px">무엇이 다른가</div>
      <div class="tbl-wrap"><table class="tbl" style="min-width:520px"><thead><tr><th style="color:var(--crimson)"></th><th style="color:var(--crimson)">교우회비</th><th style="color:var(--crimson)">발전기금</th></tr></thead><tbody>${S.difference.map((d) => `<tr><td><b>${esc(d.q)}</b></td><td style="white-space:normal">${esc(d.fee)}</td><td>${esc(d.fund)}</td></tr>`).join("")}</tbody></table></div>
      <p class="muted small">${esc(S.differenceNote)}</p>${srcFold(f.sources.concat(g.sources || []))}`;
  }

  /* ---------- 소개 ---------- */
  async function about() {
    await load(["tasks"]);
    $("#abTasks").innerHTML = `<details class="fold"><summary>아직 확인하지 못한 것 (${D.tasks.tasks.length}건)</summary><div class="fold-body"><ul>${D.tasks.tasks.map((t) => `<li><b>${esc(t.area)}</b> ${esc(t.item)} <span class="muted">— ${esc(t.why)}</span></li>`).join("")}</ul></div></details>`;
  }

  async function voiceDetail() {
    if (window.VOICES_ARCHIVE) await window.VOICES_ARCHIVE.initDetail();
  }

  /* ---------- 고연전 DB ---------- */
  async function koyonjeon() {
    if (window.KOYONJEON_DB) await window.KOYONJEON_DB.init();
  }

  // 표와 차트가 채워진 뒤에야 바로가기의 실제 위치가 정해진다.
  document.addEventListener("site:ready", () => {
    if (!["#roadmap", "#scenes", "#frontpages"].includes(location.hash)) return;
    const section = $(location.hash);
    if (!section) return;
    section.style.scrollMarginTop = $(".mast").offsetHeight + "px";
    section.scrollIntoView();
  }, { once: true });
  const R = { home, assembly, voices, "voice-detail": voiceDetail, history: historyPage, today, admission, koyonjeon, support, about };
  (R[page] || (async () => {}))().catch((e) => { console.error(e); const m = document.querySelector("main"); m && m.insertAdjacentHTML("afterbegin", `<p class="notice wrap">데이터를 불러오지 못했다. 웹 서버로 열어야 한다.</p>`); }).finally(() => document.dispatchEvent(new Event("site:ready")));
})();

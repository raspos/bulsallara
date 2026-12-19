/* 「102개의 목소리」 영상 중심 다큐멘터리 아카이브 & 개별 발언 상세 렌더러 */
(function () {
  "use strict";

  const { D, $, esc, fmt, load, frame, threadsFrame, credit, toast, ROOT } = window.SITE;

  const KINDS = [
    ["free", "자유발언"],
    ["pro", "찬성 토론"],
    ["con", "반대 토론"],
    ["chair", "학생총회 의장"],
    ["agenda", "안건 설명"],
    ["etc", "총회 발언"],
    ["interview", "현장 인터뷰"],
    ["scene", "현장 장면"],
  ];
  const kindLabel = (k) => (KINDS.find((x) => x[0] === k) || [k, k])[1];
  const hms = (s) => {
    s = +s || 0;
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const x = s % 60;
    return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0");
  };
  const speakerLabel = (v) =>
    [v.dept, v.year ? v.year + "학번" : ""].filter(Boolean).join(" ") || v.who || "재학생";
  const hasMedia = (v) => Boolean(v.kutv || v.video || v.threads);
  const titleText = (v) =>
    v.quote ? `“${v.quote}”` : v.headline || `${speakerLabel(v)}의 발언`;
  const detailHref = (v) => `${ROOT}voices/${encodeURIComponent(v.id)}.html`;
  const canonicalUrl = (v) => `https://ku.databrew.co.kr/voices/${encodeURIComponent(v.id)}.html`;

  function buildPlayer(v, opt = {}) {
    const who = speakerLabel(v);
    const kLabel = kindLabel(v.kind);
    const displayT = titleText(v);

    if (v.kutv) {
      const matched = Boolean(v.kutv.thumbFrom && v.kutv.thumbMatched);
      const spec = {
        id: v.kutv.id,
        start: v.kutv.start,
        end: v.kutv.end,
        outlet: "KUTV 생중계",
        kutv: true,
        duration: v.kutv.end ? hms(v.kutv.end - v.kutv.start) : "",
        thumb: matched ? undefined : "none",
        thumbFrom: matched ? v.kutv.thumbFrom : undefined,
        cap: matched && opt.showCap ? who : "",
        capSub: matched && opt.showCap ? "KUTV 생중계 " + hms(v.kutv.start) + "부터" : "",
        coverKind: kLabel,
        coverWho: who,
        coverQuote: displayT,
        coverSub: "KUTV 생중계 " + hms(v.kutv.start) + (v.kutv.end ? " ~ " + hms(v.kutv.end) : ""),
      };
      return {
        html: frame(spec) + credit(spec),
        tc: `생중계 ${hms(v.kutv.start)}${v.kutv.end ? " ~ " + hms(v.kutv.end) : ""}`,
        matched,
      };
    }

    if (v.video) {
      const matched = Boolean(v.video.thumbMatched && v.video.thumb !== "none");
      const spec = {
        ...v.video,
        thumb: matched ? undefined : "none",
        coverKind: kLabel,
        coverWho: who,
        coverQuote: displayT,
        coverSub: v.video.coverText || `${v.video.outlet}${v.video.duration ? " · " + v.video.duration : ""}`,
      };
      return {
        html: frame(spec) + credit(spec),
        tc: v.video.duration ? `개별 영상 · ${v.video.duration}` : "개별 영상",
        matched,
      };
    }

    if (v.threads) {
      const html = `<div class="v-text-cover">
        <div class="vdc-in">
          <span class="vdc-kind">${esc(kLabel)} · 외부 SNS 영상</span>
          <span class="vdc-quote">${esc(displayT)}</span>
          <span class="vdc-who">${esc(who)}</span>
          <span class="vdc-meta">Threads · ${esc(v.threads.handle)} (${esc(v.threads.coverText || "원문 게시물")})</span>
        </div>
        <a class="vdc-play" href="${esc(v.threads.url)}" target="_blank" rel="noopener" style="text-decoration:none">스레드에서 보기 ↗</a>
      </div>`;
      return { html, tc: `외부 SNS · ${v.threads.handle}`, matched: false };
    }

    const html = `<div class="v-text-cover">
      <div class="vdc-in">
        <span class="vdc-kind">${esc(kLabel)} · 영상 위치 확인 중</span>
        <span class="vdc-quote">${esc(displayT)}</span>
        <span class="vdc-who">${esc(who)}</span>
        <span class="vdc-meta">${esc(v.verification?.timecodeNote || "기사 원문 기록")}</span>
      </div>
      <span class="vdc-play">텍스트 기록</span>
    </div>`;
    return { html, tc: "영상 위치 확인 중", matched: false };
  }

  function linesHTML(v) {
    const SR = (D.sources && D.sources.sources) || {};
    const rows = (v.lines || []).map((l) => {
      const isSum = l.type === "summary";
      const srcName = (SR[l.src] || {}).outlet || l.src;
      return `<li><p><span class="v-line-tag ${isSum ? "summary" : ""}">${isSum ? "기사 요약" : "직접 인용"}</span>${isSum ? esc(l.text) : `“${esc(l.text)}”`}</p><span>${esc(srcName)}${l.at ? " · " + esc(l.at) : ""}</span></li>`;
    }).join("");
    return rows ? `<ul class="vlines">${rows}</ul>` : "";
  }

  function relatedHTML(v) {
    const items = (v.related || []).map((r) => {
      const href = r.url || `https://www.youtube.com/watch?v=${r.id}${r.start ? "&t=" + r.start + "s" : ""}`;
      return `<li><a href="${esc(href)}" target="_blank" rel="noopener">${esc(r.outlet)}${r.note ? " — " + esc(r.note) : ""} ↗</a>${r.edited ? '<span class="tag">편집본</span>' : ""}</li>`;
    }).join("");
    return items ? `<ul class="srcs">${items}</ul>` : "";
  }

  function verifyNoteHTML(v) {
    const ver = v.verification || {};
    const bits = [];
    if (ver.quoteBasis) bits.push(`표기 기준: ${ver.quoteBasis}`);
    if (ver.timecodeNote) bits.push(`시각: ${ver.timecodeNote}`);
    bits.push(`원본 음성 직접 대조: ${ver.audioVerified ? "완료" : "대기"}`);
    if (ver.thumbNote) bits.push(`썸네일: ${ver.thumbNote}`);
    return `<p class="small muted" style="margin:0 0 8px">${esc(bits.join(" · "))}</p>`;
  }

  function sourceLinksHTML(ids) {
    const SR = (D.sources && D.sources.sources) || {};
    const items = (ids || [])
      .map((id) => SR[id] ? `<li><a href="${esc(SR[id].url)}" target="_blank" rel="noopener">${esc(SR[id].outlet)} — ${esc(SR[id].title)}</a> <span class="muted">${esc(SR[id].date)}</span></li>` : "")
      .join("");
    return items ? `<ul class="srcs">${items}</ul>` : "";
  }

  function voiceCard(v, opt = {}) {
    const who = speakerLabel(v);
    const kLabel = kindLabel(v.kind);
    const media = buildPlayer(v, { showCap: false });
    const title = titleText(v);
    const seq = v.order ? `발언 순서 ${v.order}` : (v.kutv ? hms(v.kutv.start) : "");
    const basisTag = v.quote
      ? `<span class="v-badge basis-quote">직접 인용</span>`
      : `<span class="v-badge basis-summary">기사 요약</span>`;
    const matchTag = media.matched ? `<span class="v-badge matched">개별 썸네일</span>` : "";

    if (opt.short) {
      return `<article class="v-doc-card" data-kind="${esc(v.kind)}" id="${esc(v.id)}">
        <div class="v-doc-head"><span class="v-badge ${esc(v.kind)}">${esc(kLabel)}</span>${seq ? `<span class="v-seq">${esc(seq)}</span>` : ""}</div>
        ${media.html}
        <div class="v-doc-body">
          <h3 class="v-doc-quote"><a href="${detailHref(v)}">${esc(title)}</a></h3>
          <div class="v-doc-who">${esc(who)}</div>
        </div>
        <div class="v-doc-foot"><a class="v-detail-link" href="${detailHref(v)}">상세 보기 ↗</a></div>
      </article>`;
    }

    const tr = linesHTML(v);
    const rel = relatedHTML(v);
    const srcBody = verifyNoteHTML(v) + sourceLinksHTML(v.sources || []);

    return `<article class="v-doc-card" data-kind="${esc(v.kind)}" id="${esc(v.id)}">
      <div class="v-doc-head">
        <span class="v-badge ${esc(v.kind)}">${esc(kLabel)}</span>
        <span class="v-seq">${esc(seq || (v.group === "interview" ? "인터뷰" : v.group === "scene" ? "현장 장면" : "개별 클립"))}</span>
      </div>
      ${media.html}
      <div class="v-doc-body">
        <div class="v-doc-basis">${basisTag}${matchTag}</div>
        <h3 class="v-doc-quote"><a href="${detailHref(v)}">${esc(title)}</a></h3>
        <div class="v-doc-who">${esc(who)}${v.role ? `<span>${esc(v.role)}</span>` : ""}</div>
        <div class="v-doc-tc">${esc(media.tc)}</div>
      </div>
      ${tr ? `<details class="fold"><summary>발언 전문 · 요약 보기</summary><div class="fold-body">${tr}<p class="muted small">전체 발언은 위 영상에서 들을 수 있다.</p></div></details>` : ""}
      ${rel ? `<details class="fold"><summary>다른 매체·관련 영상 (${(v.related || []).length})</summary><div class="fold-body">${rel}</div></details>` : ""}
      <details class="fold"><summary>출처 및 검증 보기</summary><div class="fold-body">${srcBody}</div></details>
      <div class="v-doc-foot">
        <a class="v-detail-link" href="${detailHref(v)}">상세 페이지 ↗</a>
        <button type="button" class="v-share-btn" data-vshare="${esc(v.id)}">공유</button>
      </div>
    </article>`;
  }

  function heroHTML(featured, activeIdx) {
    const v = featured[activeIdx] || featured[0];
    if (!v) return "";
    const who = speakerLabel(v);
    const media = buildPlayer(v, { showCap: false });
    const basisBadge = v.quote
      ? `<span class="v-badge basis-quote">직접 인용</span>`
      : `<span class="v-badge basis-summary">기사 요약</span>`;
    const tabs = featured.map((fv, i) =>
      `<button type="button" role="tab" class="v-hero-tab" data-vhero="${i}" aria-selected="${i === activeIdx}">${esc(speakerLabel(fv))}<small>${esc(kindLabel(fv.kind))}</small></button>`
    ).join("");
    return `<div class="v-hero-wrap">
      <div class="v-hero-kicker"><span>대표 발언 아카이브</span><small>단상 위 핵심 발언 ${featured.length}선 · 누르면 바로 재생</small></div>
      <div class="v-hero">
        <div class="v-hero-media">${media.html}</div>
        <div class="v-hero-body">
          <div class="v-hero-badges">
            <span class="v-badge ${esc(v.kind)}">${esc(kindLabel(v.kind))}${v.order ? ` · 순서 ${v.order}` : ""}</span>
            ${basisBadge}
            ${media.matched ? `<span class="v-badge matched">발언자 썸네일 일치</span>` : ""}
          </div>
          <blockquote class="v-hero-quote">${esc(titleText(v))}</blockquote>
          <div class="v-hero-who">${esc(who)}<span>${esc(v.role || "")}${media.tc ? ` · ${esc(media.tc)}` : ""}</span></div>
          <div class="v-hero-actions">
            <a class="btn" href="${detailHref(v)}">개별 상세 · 전문 보기 ↗</a>
            <button type="button" class="btn ghost" data-vshare="${esc(v.id)}">공유 링크 복사</button>
          </div>
        </div>
      </div>
      <div class="v-hero-tabs" role="tablist" aria-label="대표 발언 선택">${tabs}</div>
    </div>`;
  }

  let shareBound = false;
  function bindShareOnce() {
    if (shareBound) return;
    shareBound = true;
    document.addEventListener("click", async (e) => {
      const b = e.target.closest("[data-vshare]");
      if (!b) return;
      const id = b.dataset.vshare;
      const url = `https://ku.databrew.co.kr/voices/${encodeURIComponent(id)}.html`;
      try {
        if (navigator.share) {
          await navigator.share({ title: "102개의 목소리 — 압제를 불살라라", url });
        } else if (navigator.clipboard) {
          await navigator.clipboard.writeText(url);
          toast("개별 발언 공유 링크를 복사했다");
        } else {
          prompt("공유 링크", url);
        }
      } catch (_) {}
    });
  }

  async function initArchive() {
    await load(["sources", "voices102", "voices_unverified"]);
    bindShareOnce();
    const V = D.voices102;
    const UV = D.voices_unverified;
    const all = V.voices;
    const floorAll = all.filter((v) => v.group === "floor");
    const floorVid = floorAll.filter(hasMedia);
    const floorMatched = floorAll.filter((v) => v.verification && v.verification.thumbMatched);
    const otherAll = all.filter((v) => v.group !== "floor");

    // Auto-calculated transparent counts
    $("#vCount").innerHTML = `
      <div class="v-stat"><b>${fmt(V.total)}</b><span>보도된 발언 학생</span><small>${esc(V.totalSrc)}</small></div>
      <div class="v-stat hl"><b>${floorAll.length}</b><span>확보한 고유 총회 발언자</span><small>인터뷰·현장 장면 제외</small></div>
      <div class="v-stat gold"><b>${floorVid.length}</b><span>영상 확보 총회 발언</span><small>개별 썸네일 일치 ${floorMatched.length}건</small></div>
      <div class="v-stat"><b>${otherAll.length}</b><span>인터뷰 · 현장 장면</span><small>총회 발언과 별도 분류</small></div>
    `;

    // Featured hero switcher
    const featured = (V.featured || []).map((id) => all.find((x) => x.id === id)).filter(Boolean);
    let heroIdx = 0;
    const drawHero = () => {
      $("#vFeatured").innerHTML = heroHTML(featured, heroIdx);
    };
    drawHero();
    $("#vFeatured").onclick = (e) => {
      const t = e.target.closest("[data-vhero]");
      if (!t) return;
      heroIdx = Number(t.dataset.vhero);
      drawHero();
    };

    // Controls state
    let kind = "all";
    let dept = "";
    let q = "";
    let onlyVideo = false;
    let sortMode = "featured"; // "featured" | "chrono"

    const depts = [...new Set(all.map((v) => v.dept).filter(Boolean))].sort((a, b) => a.localeCompare(b, "ko"));
    const chipKinds = [["all", "전체"], ["free", "자유발언"], ["pro", "찬성 토론"], ["con", "반대 토론"], ["chair", "의장"], ["agenda", "안건 설명"], ["etc", "기타 발언"], ["interview", "현장 인터뷰"], ["scene", "현장 장면"]];

    $("#vControls").innerHTML = `
      <div class="v-dock">
        <div class="v-dock-row">
          <label class="v-search-box"><span class="sr">발언 키워드·학과 검색</span><input id="vq" type="search" placeholder="발언 키워드·학과·학번 검색"></label>
          <select id="vDept" class="v-select" aria-label="학과 선택">
            <option value="">전체 학과</option>
            ${depts.map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join("")}
          </select>
          <button type="button" id="vOnlyVid" class="v-toggle" aria-pressed="false">영상 있는 발언만</button>
          <select id="vSort" class="v-select" aria-label="정렬 순서">
            <option value="featured">대표·핵심순</option>
            <option value="chrono">실제 발언 순서 (KUTV 시각 기준)</option>
          </select>
        </div>
        <div class="chips" id="vKinds" role="toolbar" aria-label="발언 종류" style="padding:2px 0 0">
          ${chipKinds.map(([k, l]) => {
            const cnt = k === "all" ? all.length : all.filter((v) => v.kind === k).length;
            return `<button type="button" class="chip" data-k="${k}" aria-pressed="${k === "all"}">${esc(l)}<small>${cnt}</small></button>`;
          }).join("")}
        </div>
      </div>
    `;

    const norm = (s) => String(s || "").toLowerCase();
    const chronoKey = (v) => {
      if (v.kutv && typeof v.kutv.start === "number") return [0, v.kutv.start];
      if (typeof v.floorSeq === "number") return [0, v.floorSeq];
      if (typeof v.order === "number") return [1, v.order];
      return [2, all.indexOf(v)];
    };

    const drawList = () => {
      const match = (v) => {
        if (kind !== "all" && v.kind !== kind) return false;
        if (dept && v.dept !== dept) return false;
        if (onlyVideo && !hasMedia(v)) return false;
        if (q) {
          const hay = [v.quote, v.headline, v.dept, v.year, v.who, v.role, (v.lines || []).map((l) => l.text).join(" ")].join(" ");
          if (!norm(hay).includes(norm(q))) return false;
        }
        return true;
      };

      const floorList = floorAll.filter(match);
      if (sortMode === "chrono") {
        floorList.sort((a, b) => {
          const ka = chronoKey(a);
          const kb = chronoKey(b);
          return ka[0] - kb[0] || ka[1] - kb[1];
        });
      }
      const sepList = otherAll.filter(match);

      $("#vList").innerHTML = `
        <div class="v-result-bar">
          <span>총회 단상 발언 <b>${floorList.length}건</b>${sortMode === "chrono" ? " · KUTV 생중계 시각순(미확인 클립은 후순위)" : ""}</span>
          <span>${onlyVideo ? "영상 보유만 표시 중" : "전체 기록 표시 중"}</span>
        </div>
        ${floorList.length ? `<div class="v-doc-grid">${floorList.map((v) => voiceCard(v)).join("")}</div>` : `<p class="muted">조건에 맞는 총회 발언이 없다.</p>`}
      `;

      const showSep = kind === "all" || kind === "interview" || kind === "scene" || sepList.length > 0;
      $("#vSeparate").innerHTML = showSep && sepList.length ? `
        <div class="v-separate-head">
          <h2 class="h2">현장 인터뷰와 현장 장면</h2>
          <p>총회 단상 발언 집계(${floorAll.length}명)와는 별도로 분류한다. 현재 ${sepList.length}건 표시.</p>
        </div>
        <div class="v-doc-grid">${sepList.map((v) => voiceCard(v)).join("")}</div>
      ` : "";
    };

    $("#vKinds").onclick = (e) => {
      const b = e.target.closest(".chip");
      if (!b) return;
      kind = b.dataset.k;
      $("#vKinds").querySelectorAll(".chip").forEach((x) => x.setAttribute("aria-pressed", x === b));
      drawList();
    };
    $("#vq").oninput = (e) => { q = e.target.value.trim(); drawList(); };
    $("#vDept").onchange = (e) => { dept = e.target.value; drawList(); };
    $("#vOnlyVid").onclick = (e) => {
      onlyVideo = !onlyVideo;
      e.currentTarget.setAttribute("aria-pressed", String(onlyVideo));
      drawList();
    };
    $("#vSort").onchange = (e) => { sortMode = e.target.value; drawList(); };

    drawList();

    // Folded unverified backlog
    if ($("#vUnverified") && UV) {
      $("#vUnverified").innerHTML = `<details class="fold" style="margin-top:26px">
        <summary>미확인 자료 및 중복 점검 목록 (남은 발언자 약 ${UV.summary.remainingSpeakersEstimate}명 · 음성 대조 대기)</summary>
        <div class="fold-body">
          <p><b>중복 점검 완료</b></p>
          <ul class="v-unver-list">${UV.dedupAudit.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
          <p><b>개별 발언자 썸네일 미확보 → 텍스트 표지 적용 (${UV.missingThumbnails.length}건)</b></p>
          <ul class="v-unver-list">${UV.missingThumbnails.map((x) => `<li><b>${esc(x.label)}</b> — ${esc(x.status)}</li>`).join("")}</ul>
          <p><b>학과·학번 및 음성 전문 대조 대기 (${UV.pendingDeptAndTranscript.length}건)</b></p>
          <ul class="v-unver-list">${UV.pendingDeptAndTranscript.map((x) => `<li><a href="voices/${esc(x.id)}.html">${esc(x.headline)}</a> <span class="muted">(${esc(x.videoId)})</span></li>`).join("")}</ul>
          <p><b>영상 위치 확인 중 (${UV.pendingVideo.length}건)</b></p>
          <ul class="v-unver-list">${UV.pendingVideo.map((x) => `<li><b>${esc(x.dept)}</b> — ${esc(x.needs)}</li>`).join("")}</ul>
          <p><b>SNS 추가 탐색 과제</b></p>
          <ul class="v-unver-list">${UV.pendingSocialSearch.map((x) => `<li><b>${esc(x.platform)}</b> — ${esc(x.status)}</li>`).join("")}</ul>
        </div>
      </details>`;
    }

    $("#vPolicy").innerHTML = `<details class="fold"><summary>수록 원칙과 집계 기준</summary><div class="fold-body">${V.policy.map((p) => `<p>${esc(p)}</p>`).join("")}</div></details>`;
    $("#vOthers").innerHTML = (V.others || []).map((o) => `<li><a href="${esc(o.url)}" target="_blank" rel="noopener">${esc(o.label)} ↗</a><span>${esc(o.note)}</span></li>`).join("");

    if (location.hash) {
      const t = document.getElementById(location.hash.slice(1));
      if (t) setTimeout(() => t.scrollIntoView({ block: "center" }), 100);
    }
  }

  async function initDetail() {
    await load(["sources", "voices102"]);
    bindShareOnce();
    const id = document.body.dataset.voiceId;
    const all = D.voices102.voices;
    const idx = all.findIndex((v) => v.id === id);
    const v = all[idx];
    const host = $("#voiceDetail");
    if (!v || !host) return;

    const who = speakerLabel(v);
    const kLabel = kindLabel(v.kind);
    const media = buildPlayer(v, { showCap: false });
    const prev = idx > 0 ? all[idx - 1] : null;
    const next = idx >= 0 && idx < all.length - 1 ? all[idx + 1] : null;
    const basisBadge = v.quote
      ? `<span class="v-badge basis-quote">직접 인용</span>`
      : `<span class="v-badge basis-summary">기사 요약</span>`;
    const matchBadge = media.matched ? `<span class="v-badge matched">발언자 썸네일 일치</span>` : "";
    const tr = linesHTML(v);
    const rel = relatedHTML(v);

    host.innerHTML = `
      <div class="v-detail-layout">
        <div class="v-detail-player">
          ${media.html}
          <p class="v-doc-tc" style="margin:8px 0 0">${esc(media.tc)}</p>
        </div>
        <div>
          <div class="v-hero-badges">
            <span class="v-badge ${esc(v.kind)}">${esc(kLabel)}${v.order ? ` · 발언 순서 ${v.order}` : ""}</span>
            ${basisBadge}
            ${matchBadge}
          </div>
          <h1 class="v-detail-title">${esc(titleText(v))}</h1>
          <p class="v-detail-who">${esc(who)}${v.role ? `<span>${esc(v.role)}</span>` : ""}</p>
          <div class="v-detail-actions">
            <button type="button" class="btn" data-vshare="${esc(v.id)}">공유 링크 복사</button>
            <a class="btn ghost" href="${ROOT}voices.html#${esc(v.id)}">목록에서 보기</a>
          </div>
          ${tr ? `<details class="fold"><summary>발언 전문 · 기사 요약</summary><div class="fold-body">${tr}<p class="muted small">전체 발언은 왼쪽 영상에서 들을 수 있다.</p></div></details>` : ""}
          ${rel ? `<details class="fold"><summary>다른 매체·관련 영상 (${(v.related || []).length})</summary><div class="fold-body">${rel}</div></details>` : ""}
          <details class="fold"><summary>출처 및 검증 내역</summary><div class="fold-body">${verifyNoteHTML(v)}${sourceLinksHTML(v.sources || [])}</div></details>
          <p class="small muted" style="margin-top:16px">공유 주소: <a href="${esc(canonicalUrl(v))}" style="color:inherit">${esc(canonicalUrl(v))}</a></p>
        </div>
      </div>
      <nav class="v-detail-nav" aria-label="이전·다음 발언">
        ${prev ? `<a href="${encodeURIComponent(prev.id)}.html">← 이전: ${esc(speakerLabel(prev))}</a>` : `<span></span>`}
        ${next ? `<a href="${encodeURIComponent(next.id)}.html">다음: ${esc(speakerLabel(next))} →</a>` : `<span></span>`}
      </nav>
    `;
  }

  window.VOICES_ARCHIVE = { initArchive, initDetail, voiceCard, buildPlayer };
})();

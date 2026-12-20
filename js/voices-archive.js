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
    v.quote ? `“${v.quote}”` : v.headline || `${speakerLabel(v)}의\u00a0발언`;
  const firstSpeech = (v) => v.firstStartSec ?? v.kutv?.start ?? Infinity;
  const bySpeech = (a, b) => firstSpeech(a) - firstSpeech(b) || (a.speechSeq ?? Infinity) - (b.speechSeq ?? Infinity);
  const summaryLabel = (v) => (v.lines || []).some((l) => l.src === "kutv_asr_audit" && l.text === v.headline)
    ? "자동자막 요약" : "기사 요약";
  function basisBadge(v) {
    if (v.quote) return '<span class="v-badge basis-quote">직접 인용</span>';
    return v.headline ? `<span class="v-badge basis-summary">${summaryLabel(v)}</span>` : "";
  }
  const detailHref = (v) => `${ROOT}voices/${encodeURIComponent(v.id)}.html`;

  /* ── KUTV 생중계 영상 갈무리 사진 + YouTube IFrame Player API(지연 로드·단일 플레이어) ── */
  const KUTV_ID = "y66tYxay3q0";
  const KUTV_CREDIT = "영상·사진 출처 | 고려대학교 교육TV방송국 KUTV";
  const pad3 = (n) => String(n).padStart(3, "0");
  const ytWatch = (id, s) => `https://www.youtube.com/watch?v=${encodeURIComponent(id)}${s ? "&t=" + Math.floor(s) + "s" : ""}`;
  const durText = (v) => (v.kutv && v.kutv.end ? hms(v.kutv.end - v.kutv.start) : (v.video && v.video.duration) || "");

  let ytApi = null;
  function loadYT() {
    if (ytApi) return ytApi;
    ytApi = new Promise((resolve, reject) => {
      if (window.YT && window.YT.Player) return resolve(window.YT);
      const prev = window.onYouTubeIframeAPIReady;
      const timer = setTimeout(() => reject(new Error("yt timeout")), 12000);
      window.onYouTubeIframeAPIReady = () => {
        clearTimeout(timer);
        if (prev) try { prev(); } catch (_) {}
        resolve(window.YT);
      };
      const s = document.createElement("script");
      s.src = "https://www.youtube.com/iframe_api";
      s.async = true;
      s.onerror = () => { clearTimeout(timer); reject(new Error("yt api")); };
      document.head.appendChild(s);
    }).catch((err) => {
      ytApi = null;
      throw err;
    });
    return ytApi;
  }
  let active = null; // { fig, cover, player }
  function resetActive() {
    if (!active) return;
    try { active.player && active.player.destroy(); } catch (_) {}
    active.fig.innerHTML = active.cover;
    active.fig.classList.remove("on");
    active = null;
  }
  document.addEventListener("site:stop-playback", resetActive);
  function fallbackHTML(id, s) {
    return `<div class="vk-fallback"><span>이 화면에서는 영상을 불러오지 못했다.</span><a href="${esc(ytWatch(id, s))}" target="_blank" rel="noopener">유튜브에서 해당 시점부터 보기 ↗</a></div>`;
  }
  async function playFigure(fig) {
    const id = fig.dataset.yt;
    const s = +fig.dataset.start || 0;
    const e = +fig.dataset.end || 0;
    const segment = { videoId: id, startSeconds: s, endSeconds: e || undefined };
    if (active?.fig === fig && active.player && fig.querySelector("iframe")) {
      try { active.player.loadVideoById(segment); return; } catch (_) {}
    }
    document.dispatchEvent(new Event("site:stop-playback"));
    active = { fig, cover: fig.innerHTML, player: null };
    fig.classList.add("on");
    const holder = document.createElement("div");
    holder.className = "vk-player";
    fig.innerHTML = "";
    fig.appendChild(holder);
    const mine = active;
    try {
      const YT = await loadYT();
      if (active !== mine) return;
      mine.player = new YT.Player(holder, {
        host: "https://www.youtube-nocookie.com",
        videoId: id,
        playerVars: { autoplay: 1, rel: 0, playsinline: 1, start: s, end: e || undefined },
        events: {
          onReady: (ev) => { if (active === mine) try { ev.target.loadVideoById(segment); } catch (_) {} },
          onError: () => { if (active === mine) fig.innerHTML = fallbackHTML(id, s); },
        },
      });
    } catch (_) {
      if (active === mine) fig.innerHTML = fallbackHTML(id, s);
    }
  }
  document.addEventListener("click", (ev) => {
    const b = ev.target.closest(".vk-photo > button[data-play]");
    if (!b) return;
    ev.preventDefault();
    playFigure(b.parentElement);
  });

  function photoImg(v, opt = {}) {
    const k = v.kthumb;
    const alt = `${speakerLabel(v)} ${kindLabel(v.kind)} 장면 (KUTV 생중계 ${k.hms} 갈무리)`;
    return `<img src="${ROOT}${esc(k.s)}" srcset="${ROOT}${esc(k.s)} 480w, ${ROOT}${esc(k.lg)} ${k.w}w" sizes="${opt.sizes || "(min-width:1280px) 260px, (min-width:768px) 33vw, (min-width:380px) 50vw, 100vw"}" width="${k.w}" height="${k.h}" alt="${esc(alt)}" ${opt.eager ? 'fetchpriority="high"' : 'loading="lazy"'} decoding="async">`;
  }
  // 사진(또는 대체 표지) + 순번·재생시간 HTML 배지 + 재생 버튼
  function photoFigure(v, opt = {}) {
    const seq = v.speechSeq ? `#${pad3(v.speechSeq)}` : "";
    const dur = durText(v);
    const inner = v.kthumb
      ? photoImg(v, opt)
      : `<span class="vk-cover"><b>${esc(v.quote ? "“" + v.quote + "”" : v.headline || speakerLabel(v))}</b><small>실제 발언 장면 이미지 미확보 · 텍스트 표지</small></span>`;
    const badges = `${seq ? `<span class="vk-seq">${seq}</span>` : ""}${dur ? `<span class="vk-dur">${esc(dur)}</span>` : ""}<span class="vk-pl" aria-hidden="true"></span>`;
    if (v.kutv) {
      return `<figure class="vk-photo" data-yt="${esc(v.kutv.id)}" data-start="${v.kutv.start || 0}" data-end="${v.kutv.end || ""}"><button type="button" data-play aria-label="${esc(speakerLabel(v))} 발언 재생 (KUTV 생중계 ${esc(hms(v.kutv.start))}부터)">${inner}${badges}</button></figure>`;
    }
    if (v.video && v.video.id) {
      const pressImg = v.video.thumbMatched && v.video.thumb !== "none"
        ? `<img src="https://i.ytimg.com/vi/${esc(v.video.id)}/hqdefault.jpg" width="480" height="360" alt="${esc(speakerLabel(v))} — ${esc(v.video.outlet || "")} 영상 대표 이미지" loading="lazy" decoding="async">`
        : inner;
      return `<figure class="vk-photo" data-yt="${esc(v.video.id)}" data-start="${v.video.start || 0}" data-end="${v.video.end || ""}"><button type="button" data-play aria-label="${esc(speakerLabel(v))} 영상 재생 (${esc(v.video.outlet || "")})">${pressImg}${badges}</button></figure>`;
    }
    return `<figure class="vk-photo"><a href="${detailHref(v)}" aria-label="${esc(speakerLabel(v))} 상세 보기">${inner}${badges}</a></figure>`;
  }
  function photoCredit(v) {
    if (!v.kutv) {
      if (v.video && v.video.id) return `<div class="vk-credit"><span>영상 | ${esc(v.video.outlet || "")}</span><a href="${esc(ytWatch(v.video.id, v.video.start))}" target="_blank" rel="noopener">원본 ↗</a></div>`;
      return "";
    }
    const at = v.kthumb ? v.kthumb.hms : v.kutv.startHMS || hms(v.kutv.start);
    return `<div class="vk-credit"><span>사진 | KUTV 생중계 영상 갈무리 · ${esc(at)}</span><a href="${esc(ytWatch(v.kutv.id, v.kutv.start))}" target="_blank" rel="noopener">KUTV 원본 ↗</a></div>`;
  }
  // 카드 본문: 소속 · 한 문장(검증된 직접 인용만 따옴표) · 분류
  function photoCard(v, opt = {}) {
    const line = `<p class="vk-line${v.quote ? "" : " sum"}"><a href="${detailHref(v)}">${esc(titleText(v))}</a></p>`;
    return `<article class="vk-card" data-kind="${esc(v.kind)}" id="${esc(v.id)}">
      ${photoFigure(v, opt)}
      ${photoCredit(v)}
      <div class="vk-body">
        <div class="vk-who">${esc(speakerLabel(v))}</div>
        ${line}
        <div class="vk-meta"><span class="v-badge ${esc(v.kind)}">${esc(kindLabel(v.kind))}</span>${!v.quote && v.headline ? `<span>${summaryLabel(v)}</span>` : ""}${opt.short ? "" : `<button type="button" class="v-share-btn" data-vshare="${esc(v.id)}">공유</button>`}</div>
      </div>
    </article>`;
  }

  function buildPlayer(v, opt = {}) {
    const who = speakerLabel(v);
    const kLabel = kindLabel(v.kind);
    const displayT = titleText(v);

    if (v.kutv && v.kthumb) {
      return {
        html: photoFigure(v, { eager: opt.eager, sizes: opt.sizes || "(min-width:920px) 600px, 100vw" }) + (opt.detail ? "" : photoCredit(v)),
        tc: `KUTV 생중계 ${hms(v.kutv.start)}${v.kutv.end ? " ~ " + hms(v.kutv.end) : ""} · ${durText(v)}`,
        matched: true,
      };
    }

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
      const label = l.src === "kutv_asr_audit" ? "자동자막 요약" : "기사 요약";
      return `<li><p><span class="v-line-tag ${isSum ? "summary" : ""}">${isSum ? label : "직접 인용"}</span>${isSum ? esc(l.text) : `“${esc(l.text)}”`}</p><span>${esc(srcName)}${l.at ? " · " + esc(l.at) : ""}</span></li>`;
    }).join("");
    return rows ? `<ul class="vlines">${rows}</ul>` : "";
  }

  function relatedHTML(v) {
    const cited = new Set((v.sources || []).map((id) => D.sources?.sources?.[id]?.url).filter(Boolean));
    const items = (v.related || []).map((r) => {
      const href = r.url || `https://www.youtube.com/watch?v=${r.id}${r.start ? "&t=" + r.start + "s" : ""}`;
      if (!r.edited && !r.note && !r.start && cited.has(href)) return "";
      return `<li><a href="${esc(href)}" target="_blank" rel="noopener">${esc(r.outlet)}${r.note ? " — " + esc(r.note) : ""} ↗</a>${r.edited ? '<span class="tag">편집본</span>' : ""}</li>`;
    }).filter(Boolean);
    return items.length ? `<details class="fold"><summary>다른 매체·관련 영상 (${items.length})</summary><div class="fold-body"><ul class="srcs">${items.join("")}</ul></div></details>` : "";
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

  function sourceLinksHTML(ids, playerUrl) {
    const SR = (D.sources && D.sources.sources) || {};
    // 동일 생중계와 자막 대조 기록은 상세한 출처명으로 한 번만 표기한다.
    const sources = new Map();
    for (const id of ids || []) {
      const source = SR[id];
      if (!source) continue;
      const key = source.url && source.date ? `${source.url}\n${source.date}` : id;
      const prior = sources.get(key);
      if (!prior || source.title.length > prior.title.length) sources.set(key, source);
    }
    const items = Array.from(sources.values(), (source) => {
      const label = `${esc(source.outlet)} — ${esc(source.title)}`;
      const citation = source.url === playerUrl ? label : `<a href="${esc(source.url)}" target="_blank" rel="noopener">${label}</a>`;
      return `<li>${citation} <span class="muted">${esc(source.date)}</span></li>`;
    }).join("");
    return items ? `<ul class="srcs">${items}</ul>` : "";
  }

  function voiceCard(v, opt = {}) {
    const who = speakerLabel(v);
    const kLabel = kindLabel(v.kind);
    const media = buildPlayer(v, { showCap: false });
    const title = titleText(v);
    const seq = v.order ? `발언 순서 ${v.order}` : (v.kutv ? hms(v.kutv.start) : "");
    const matchTag = media.matched ? `<span class="v-badge matched">개별 썸네일</span>` : "";

    if (opt.short) {
      return photoCard(v, { short: true, sizes: "(min-width:1020px) 260px, 50vw" });
    }
    if (opt.short === "legacy") {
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
        <div class="v-doc-basis">${basisBadge(v)}${matchTag}</div>
        <h3 class="v-doc-quote"><a href="${detailHref(v)}">${esc(title)}</a></h3>
        <div class="v-doc-who">${esc(who)}${v.role ? `<span>${esc(v.role)}</span>` : ""}</div>
        <div class="v-doc-tc">${esc(media.tc)}</div>
      </div>
      ${tr ? `<details class="fold"><summary>발언 전문 · 요약 보기</summary><div class="fold-body">${tr}<p class="muted small">전체 발언은 위 영상에서 들을 수 있다.</p></div></details>` : ""}
      ${rel}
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
            ${basisBadge(v)}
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
        if (navigator.share && b.classList.contains("v-share-btn")) {
          await navigator.share({ title: "102개의 목소리 — 압제를 불살라라", url });
        } else if (navigator.clipboard) {
          await navigator.clipboard.writeText(url);
          toast("개별 발언 공유 링크를 복사했다");
        } else {
          prompt("공유 링크", url);
        }
      } catch (err) {
        if (err.name !== "AbortError") prompt("공유 링크", url);
      }
    });
  }

  async function initArchive() {
    await load(["sources", "voices102", "voices_unverified", "voices_timeline"]);
    bindShareOnce();
    const V = D.voices102;
    const UV = D.voices_unverified;
    const all = V.voices;
    const floorAll = all.filter((v) => v.group === "floor");
    const floorVid = floorAll.filter(hasMedia);
    const floorMatched = floorAll.filter((v) => v.verification && v.verification.thumbMatched);
    const floorPhoto = floorAll.filter((v) => v.kthumb);
    const otherAll = all.filter((v) => v.group !== "floor");

    // 「102개의 목소리」 사진 모자이크 (단일 스프라이트 이미지 · 시간순 · 사진 복제 없음)
    if ($("#vMosaic")) {
      const seqd = floorAll.slice().sort(bySpeech);
      const sp = V.mosaicSprite || {};
      const cols = sp.cols || 14, rows = sp.rows || 7;
      const tiles = seqd.map((v) => {
        const lab = `#${pad3(v.speechSeq)} ${speakerLabel(v)}`;
        const tip = `<span class="vk-tip"><b>#${pad3(v.speechSeq)}</b>${esc(v.quote ? "“" + v.quote + "”" : speakerLabel(v))}</span>`;
        if (v.kthumb && typeof v.kthumb.sprite === "number" && sp.src) {
          const c = v.kthumb.sprite % cols, r = Math.floor(v.kthumb.sprite / cols);
          const st = `background-image:url(${ROOT}${sp.src});background-size:${cols * 100}% ${rows * 100}%;background-position:${cols > 1 ? (c / (cols - 1)) * 100 : 0}% ${rows > 1 ? (r / (rows - 1)) * 100 : 0}%`;
          return `<a class="vk-tile" href="${detailHref(v)}" style="${st}" aria-label="${esc(lab)}" title="${esc(lab)}">${tip}</a>`;
        }
        return `<a class="vk-tile blank" href="${detailHref(v)}" aria-label="${esc(lab)} (사진 미확보)" title="${esc(lab)}">${pad3(v.speechSeq)}${tip}</a>`;
      }).join("");
      $("#vMosaic").innerHTML = `<div class="vk-mosaic-wrap">
        <div class="vk-mosaic-head"><h2>마이크를 잡은 순서대로</h2><p>사진을 누르면 개별 발언으로 이동</p></div>
        <div class="vk-mosaic">${tiles}</div>
        <div class="vk-mosaic-foot"><span>사진 | KUTV 생중계 영상 갈무리 · ${esc(KUTV_CREDIT)}</span><a href="${ROOT}assets/images/voices/mosaic-og.jpg" target="_blank" rel="noopener">공유용 모자이크 이미지 ↗</a></div>
      </div>`;
    }

    // 「광장의 9시간」 사진 타임라인
    const TL = D.voices_timeline;
    if ($("#vTimeline") && TL && TL.scenes) {
      const P = TL.phases || {};
      $("#vTimeline").innerHTML = `
        <span class="kick" style="color:#e8a096">KUTV 생중계 기록</span>
        <h2 class="h2" style="color:var(--ivory)">광장의 9시간</h2>
        <p class="lead" style="color:rgba(241,235,223,.82)">${esc(TL.intro || "")}</p>
        <div class="vk-tl-sum">
          <div><b>${esc(P.stream ? P.stream.text : "")}</b><span>생중계 러닝타임</span><small>${esc(P.stream ? P.stream.note : "")}</small></div>
          <div><b>${esc(P.wait ? P.wait.text : "")}</b><span>성원 대기·오픈마이크</span><small>${esc(P.wait ? P.wait.note : "")}</small></div>
          <div><b>${esc(P.session ? P.session.text : "")}</b><span>공식 개의 이후 회의</span><small>${esc(P.session ? P.session.note : "")}</small></div>
        </div>
        <ol class="vk-tl">${TL.scenes.map((s) => `<li>
          <div class="vk-tl-clock"><span>${esc(s.eventClock)}</span><a href="${esc(ytWatch(KUTV_ID, s.extractSec))}" target="_blank" rel="noopener">영상 ${esc(s.extractHMS)} ↗</a></div>
          <figure class="vk-photo"><a href="${esc(ytWatch(KUTV_ID, s.extractSec))}" target="_blank" rel="noopener" aria-label="${esc(s.title)} 장면을 유튜브에서 보기"><img src="${ROOT}${esc(s.paths.s)}" srcset="${ROOT}${esc(s.paths.s)} 480w, ${ROOT}${esc(s.paths.lg)} 640w" sizes="(min-width:1000px) 340px, (min-width:640px) 50vw, 100vw" width="640" height="360" alt="${esc(s.title)} (KUTV 생중계 ${esc(s.extractHMS)} 갈무리)" loading="lazy" decoding="async"><span class="vk-pl" aria-hidden="true"></span></a></figure>
          <h3>${esc(s.title)}</h3><p>${esc(s.desc)}</p></li>`).join("")}</ol>
        <p class="small" style="margin-top:14px;color:rgba(241,235,223,.6)">사진 | KUTV 생중계 영상 갈무리 · ${esc(KUTV_CREDIT)} · 행사 시각은 방송 중 성원 보고·사회자 안내 기준이며 일부는 ‘경’으로 표기한다.</p>`;
    }

    // Auto-calculated transparent counts
    $("#vCount").innerHTML = `
      <div class="v-stat"><b>${fmt(V.total)}</b><span>보도된 발언 학생</span><small>${esc(V.totalSrc)}</small></div>
      <div class="v-stat hl"><b>${floorAll.length}</b><span>확보한 고유 총회 발언자</span><small>인터뷰·현장 장면 제외</small></div>
      <div class="v-stat gold"><b>${floorPhoto.length}</b><span>KUTV 실제 발언 장면 사진</span><small>원본 생중계 시각 연결 ${floorAll.filter((v) => v.kutv).length}건 · 언론사 개별 영상 ${floorAll.filter((v) => (v.related || []).length || v.video).length}건</small></div>
      <div class="v-stat"><b>${otherAll.length}</b><span>인터뷰 · 현장 장면</span><small>총회 발언과 별도 분류</small></div>
    `;

    // Featured hero switcher
    const featured = (V.featured || []).map((id) => all.find((x) => x.id === id)).filter(Boolean);
    const featuredRank = new Map(featured.map((v, i) => [v.id, i]));
    let heroIdx = 0;
    const drawHero = () => {
      $("#vFeatured").innerHTML = heroHTML(featured, heroIdx);
    };
    drawHero();
    $("#vFeatured").onclick = (e) => {
      const t = e.target.closest("[data-vhero]");
      if (!t) return;
      const index = Number(t.dataset.vhero);
      if (index !== heroIdx) {
        if (active && $("#vFeatured").contains(active.fig)) resetActive();
        const tabOffset = t.parentElement.scrollLeft;
        heroIdx = index;
        drawHero();
        const selected = $(`[data-vhero="${heroIdx}"]`);
        selected.parentElement.scrollLeft = tabOffset;
        selected.focus({ preventScroll: true });
        selected.scrollIntoView({ block: "nearest", inline: "nearest" });
      }
      const photo = $("#vFeatured .vk-photo[data-yt]");
      if (photo) playFigure(photo);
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

    const drawList = () => {
      const match = (v) => {
        if (kind !== "all" && v.kind !== kind) return false;
        if (dept && v.dept !== dept) return false;
        if (onlyVideo && !hasMedia(v)) return false;
        if (q) {
          const hay = [v.quote, v.headline, speakerLabel(v), v.who, v.role, (v.lines || []).map((l) => l.text).join(" ")].join(" ");
          if (!norm(hay).includes(norm(q))) return false;
        }
        return true;
      };

      const floorList = floorAll.filter(match);
      if (sortMode === "chrono") {
        floorList.sort(bySpeech);
      } else {
        floorList.sort((a, b) => (featuredRank.get(a.id) ?? featured.length) - (featuredRank.get(b.id) ?? featured.length));
      }
      const sepList = otherAll.filter(match);
      if (active && !$("#vFeatured").contains(active.fig)) resetActive();

      $("#vList").innerHTML = `
        <div class="v-result-bar">
          <span>총회 단상 발언 <b>${floorList.length}건</b>${sortMode === "chrono" ? " · KUTV 생중계 시각순(미확인 클립은 후순위)" : ""}</span>
          <span>${onlyVideo ? "영상 보유만 표시 중" : q || dept || kind !== "all" ? "조건에 맞는 기록 표시 중" : "전체 기록 표시 중"}</span>
        </div>
        ${floorList.length ? `<div class="vk-grid">${floorList.map((v) => photoCard(v)).join("")}</div>` : `<p class="muted">조건에 맞는 총회 발언이 없다.</p>`}
      `;

      const showSep = kind === "all" || kind === "interview" || kind === "scene" || sepList.length > 0;
      $("#vSeparate").innerHTML = showSep && sepList.length ? `
        <div class="v-separate-head">
          <h2 class="h2">현장 인터뷰와 현장 장면</h2>
          <p>총회 단상 발언 집계(${floorAll.length}명)와는 별도로 분류한다. 현재 ${sepList.length}건 표시. 언론사 영상 대표 이미지를 사용한다.</p>
        </div>
        <div class="vk-grid">${sepList.map((v) => photoCard(v)).join("")}</div>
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
        <summary>미확인 자료 및 중복 점검 목록 (보도 인원과의 차이 ${fmt(V.total - floorAll.length)}명 · 음성 대조 대기)</summary>
        <div class="fold-body">
          <p><b>중복 점검 완료</b></p>
          <ul class="v-unver-list">${(UV.dedupAudit || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
          <p><b>개별 발언자 썸네일 미확보 → 텍스트 표지 적용 (${(UV.missingThumbnails || []).length}건)</b></p>
          <ul class="v-unver-list">${(UV.missingThumbnails || []).map((x) => `<li><b>${esc(x.label)}</b> — ${esc(x.status)}</li>`).join("")}</ul>
          <p><b>학과·학번 대조 대기 (${(UV.pendingDeptYear || []).length}건)</b></p>
          <ul class="v-unver-list">${(UV.pendingDeptYear || []).map((x) => `<li><a href="${detailHref(x)}">${esc([x.dept, x.year].filter(Boolean).join(" ") || "확인 중")}</a> <span class="muted">(${esc(x.startHMS)})</span></li>`).join("")}</ul>
          <p><b>SNS 추가 탐색 과제</b></p>
          <ul class="v-unver-list">${(UV.pendingSocialSearch || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
        </div>
      </details>`;
    }

    $("#vPolicy").innerHTML = `<details class="fold"><summary>수록 원칙과 집계 기준</summary><div class="fold-body">${V.policy.map((p) => `<p>${esc(p)}</p>`).join("")}</div></details>`;
    if ($("#vOthers")) $("#vOthers").innerHTML = (V.others || []).map((o) => `<li><a href="${esc(o.url)}" target="_blank" rel="noopener">${esc(o.label)} ↗</a><span>${esc(o.note)}</span></li>`).join("");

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
    const media = buildPlayer(v, { showCap: false, eager: true, detail: true });
    const playerUrl = v.kutv ? ytWatch(v.kutv.id, 0) : v.video ? ytWatch(v.video.id, v.video.start) : "";
    // 이전·다음: 총회 발언은 실제 발언 순서(KUTV 시각), 그 외는 기존 배열 순서
    const ordered = all.filter((x) => x.group === "floor").sort((a, b) => (a.speechSeq || 999) - (b.speechSeq || 999)).concat(all.filter((x) => x.group !== "floor"));
    const oi = ordered.indexOf(v);
    const prev = oi > 0 ? ordered[oi - 1] : null;
    const next = oi >= 0 && oi < ordered.length - 1 ? ordered[oi + 1] : null;
    const navLab = (x) => `${x.speechSeq ? "#" + pad3(x.speechSeq) + " " : ""}${speakerLabel(x)}`;
    const tools = v.kutv ? `<div class="vk-tools">
        <button type="button" data-vk-segment>▶ 이 발언 구간 재생 (${esc(hms(v.kutv.start))}${v.kutv.end ? "–" + esc(hms(v.kutv.end)) : ""})</button>
        <a href="${esc(ytWatch(v.kutv.id, v.kutv.start))}" target="_blank" rel="noopener">유튜브 해당 시점 ↗</a>
        <a href="${esc(playerUrl)}" target="_blank" rel="noopener">전체 생중계 원본 ↗</a>
        <button type="button" data-vk-copy="${esc(ytWatch(v.kutv.id, v.kutv.start))}">원본 시점 링크 복사</button>
      </div>` : "";
    const attrib = v.kutv ? `<div class="vk-attrib">${esc(KUTV_CREDIT)}<br>${v.kthumb ? `사진 | KUTV 생중계 영상 갈무리 (${esc(v.kthumb.hms)} 시점)` : "사진 | 실제 발언 장면 이미지 미확보 — 텍스트 표지"}</div>` : "";
    const matchBadge = media.matched ? `<span class="v-badge matched">발언자 썸네일 일치</span>` : "";
    const tr = linesHTML(v);
    const rel = relatedHTML(v);

    host.innerHTML = `
      <div class="v-detail-layout">
        <div class="v-detail-player">
          ${media.html}
          ${v.kutv && v.kthumb ? "" : `<p class="v-doc-tc" style="margin:8px 0 0">${esc(media.tc)}</p>`}
          ${tools}
          ${attrib}
        </div>
        <div>
          <div class="v-hero-badges">
            <span class="v-badge ${esc(v.kind)}">${esc(kLabel)}${v.order ? ` · 발언 순서 ${v.order}` : ""}</span>
            ${basisBadge(v)}
            ${matchBadge}
          </div>
          <h1 class="v-detail-title">${esc(titleText(v))}</h1>
          <p class="v-detail-who">${esc(who)}${v.role ? `<span>${esc(v.role)}</span>` : ""}</p>
          <div class="v-detail-actions">
            <button type="button" class="btn" data-vshare="${esc(v.id)}">공유 링크 복사</button>
            <a class="btn ghost" href="${ROOT}voices.html#${esc(v.id)}">목록에서 보기</a>
          </div>
          ${tr ? `<details class="fold"><summary>발언 인용 · 요약</summary><div class="fold-body">${tr}${v.kutv ? '<p class="muted small">전체 발언은 영상에서 들을 수 있다.</p>' : ""}</div></details>` : ""}
          ${rel}
          <details class="fold"><summary>출처 및 검증 내역</summary><div class="fold-body">${verifyNoteHTML(v)}${sourceLinksHTML(v.sources, playerUrl)}</div></details>
        </div>
      </div>
      <nav class="v-detail-nav" aria-label="이전·다음 발언">
        ${prev ? `<a href="${encodeURIComponent(prev.id)}.html">← 이전: ${esc(navLab(prev))}</a>` : `<span></span>`}
        ${next ? `<a href="${encodeURIComponent(next.id)}.html">다음: ${esc(navLab(next))} →</a>` : `<span></span>`}
      </nav>
    `;
    const seg = host.querySelector("[data-vk-segment]");
    if (seg) seg.onclick = () => { const f = host.querySelector(".vk-photo[data-yt]"); if (f) { playFigure(f); f.scrollIntoView({ block: "nearest" }); } };
    const cp = host.querySelector("[data-vk-copy]");
    if (cp) cp.onclick = async () => {
      const u = cp.dataset.vkCopy;
      try { await navigator.clipboard.writeText(u); toast("원본 영상 시점 링크를 복사했다"); } catch (_) { prompt("원본 시점 링크", u); }
    };
  }

  window.VOICES_ARCHIVE = { initArchive, initDetail, voiceCard, buildPlayer, photoCard, playFigure };
})();

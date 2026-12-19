/* 2026-12-19 5개 신문 1면 가판대 아카이브 렌더러 */
(function () {
  "use strict";

  const { D, esc, load, openDetail } = window.SITE;
  let boundDoc = false;
  let currentData = null;

  function isLocalPreview() {
    const q = new URLSearchParams(location.search);
    if (q.get("publicPreview") === "1") return false;
    return (
      location.hostname === "localhost" ||
      location.hostname === "127.0.0.1" ||
      location.protocol === "file:"
    );
  }

  function canShowImage(paper) {
    return Boolean(paper.permissionCleared) || isLocalPreview();
  }

  function cardHTML(paper, index, local) {
    const showImg = canShowImage(paper);
    const visual = showImg
      ? `<div class="fp-frame"><img class="fp-img" src="${esc(paper.image)}" width="${esc(paper.width)}" height="${esc(paper.height)}" alt="${esc(paper.outlet)} ${esc(paper.dateLabel)} 1면 — ${esc(paper.printHeadline)}" loading="lazy" decoding="async"></div>`
      : `<div class="fp-placeholder" aria-label="${esc(paper.outlet)} 1면 안내 (재게시 허락 확인 대기)">
          <div class="fp-ph-mast">${esc(paper.outlet)}</div>
          <div class="fp-ph-head">“${esc(paper.printHeadline)}”</div>
          <div class="fp-ph-note">${esc(paper.permissionStatus)}</div>
        </div>`;
    const cue = showImg
      ? (paper.permissionCleared ? "지면 확대 보기" : (local ? "확대 보기 (로컬 미리보기)" : "지면 확대 보기"))
      : "안내·원문 보기";
    return `<article class="fp-card" role="listitem" data-fp-id="${esc(paper.id)}">
      <button type="button" class="fp-open" data-fp-open="${index}" aria-label="${esc(paper.outlet)} ${esc(paper.dateLabel)} 1면 크게 보기">
        ${visual}
        <div class="fp-foot">
          <div class="fp-outlet-row">
            <span class="fp-outlet">${esc(paper.outlet)}</span>
            <span class="fp-date">${esc(paper.date.replace(/-/g, "."))}</span>
          </div>
          <div class="fp-headline">${esc(paper.printHeadline)}</div>
          <span class="fp-cue">${cue}</span>
        </div>
      </button>
      <a class="fp-card-link" href="${esc(paper.articleUrl)}" target="_blank" rel="noopener">기사 원문 ↗</a>
    </article>`;
  }

  function sourceListHTML(ids) {
    const SR = (D.sources && D.sources.sources) || {};
    const items = (ids || [])
      .map((id) => SR[id] ? `<li><a href="${esc(SR[id].url)}" target="_blank" rel="noopener">${esc(SR[id].outlet)} — ${esc(SR[id].title)}</a> <span class="muted">${esc(SR[id].date)}</span></li>` : "")
      .join("");
    return items ? `<ul class="srcs">${items}</ul>` : "";
  }

  function modalHTML(data, index) {
    const papers = data.papers;
    const p = papers[index];
    const showImg = canShowImage(p);
    const local = isLocalPreview();
    const prevIdx = (index - 1 + papers.length) % papers.length;
    const nextIdx = (index + 1) % papers.length;
    const webDiff = p.webTitle && p.webTitle.trim() !== p.printHeadline.trim();

    const viewer = showImg
      ? `<div class="fp-zoom-box">
          <img class="fp-zoom-img" id="fpZoomImg" src="${esc(p.image)}" width="${esc(p.width)}" height="${esc(p.height)}" alt="${esc(p.outlet)} ${esc(p.dateLabel)} 1면 확대 보기">
        </div>
        <p class="fp-zoom-tip">원본 비율 보존(${esc(p.width)}×${esc(p.height)}px · AI 복원 없음). 지면을 누르거나 배율 버튼을 눌러 확대할 수 있다.</p>`
      : `<div class="fp-placeholder" style="aspect-ratio:auto;min-height:220px;border:1px solid var(--line)">
          <div class="fp-ph-mast">${esc(p.outlet)} · ${esc(p.dateLabel)}</div>
          <div class="fp-ph-head" style="font-size:18px;margin:18px 0">“${esc(p.printHeadline)}”</div>
          <div class="fp-ph-note">${esc(p.permissionStatus)} — 공개 화면에서는 재게시 허락 확인 후 지면 이미지를 표시한다.</div>
        </div>`;

    const related = p.relatedArticle
      ? `<a class="btn ghost" href="${esc(p.relatedArticle.url)}" target="_blank" rel="noopener">고대 학생총회 기사 ↗</a>`
      : "";

    const localBanner = local && !p.permissionCleared
      ? `<p class="fp-local-note">로컬 미리보기 중 — <b>${esc(p.outlet)}</b> 지면은 <b>${esc(p.permissionStatus)}</b> 상태다. 공개 도메인에서는 허락 확인 전까지 이미지를 표시하지 않는다.</p>`
      : "";

    return `<div class="fp-modal">
      <div class="fp-modal-head">
        <div class="fp-modal-sub">${esc(p.outlet)} · ${esc(p.edition)} · ${esc(p.dateLabel)}</div>
        <h3 class="fp-modal-title">${esc(p.printHeadline)}</h3>
        ${webDiff ? `<p class="fp-modal-web">온라인 기사 제목: ${esc(p.webTitle)}</p>` : ""}
        ${localBanner}
        <div class="fp-modal-bar">
          <div class="fp-modal-actions">
            <a class="btn" href="${esc(p.articleUrl)}" target="_blank" rel="noopener">기사 원문 보기 ↗</a>
            ${related}
          </div>
          <div class="fp-nav-btns">
            <button type="button" data-fp-nav="${prevIdx}" aria-label="이전 신문">← ${esc(papers[prevIdx].outlet)}</button>
            <button type="button" data-fp-nav="${nextIdx}" aria-label="다음 신문">${esc(papers[nextIdx].outlet)} →</button>
          </div>
        </div>
        ${showImg ? `<div class="fp-zoom-controls" role="group" aria-label="지면 확대 배율">
          <button type="button" class="fp-zbtn" data-fp-zoom="1" aria-pressed="true">맞춤 (1×)</button>
          <button type="button" class="fp-zbtn" data-fp-zoom="1.6" aria-pressed="false">1.6× 확대</button>
          <button type="button" class="fp-zbtn" data-fp-zoom="2.2" aria-pressed="false">2.2× 확대</button>
        </div>` : ""}
      </div>
      ${viewer}
      <details class="fold" style="margin-top:16px">
        <summary>원본 보존 · 저작권 · 출처</summary>
        <div class="fold-body">
          <p>${esc(data.integrityNote)}</p>
          <p>${esc(data.permissionPolicy)} 현재 상태: <b>${esc(p.permissionCleared ? "재게시 허락 확인 완료" : p.permissionStatus)}</b>.</p>
          ${sourceListHTML(p.sourceIds)}
        </div>
      </details>
    </div>`;
  }

  function applyZoom(scale) {
    const img = document.getElementById("fpZoomImg");
    if (!img) return;
    const s = Number(scale) || 1;
    if (s <= 1) {
      img.style.width = "100%";
      img.classList.remove("is-zoomed");
    } else {
      img.style.width = `${Math.round(s * 100)}%`;
      img.classList.add("is-zoomed");
    }
    document.querySelectorAll("[data-fp-zoom]").forEach((btn) => {
      btn.setAttribute("aria-pressed", Number(btn.dataset.fpZoom) === s ? "true" : "false");
    });
  }

  function openPaper(index) {
    if (!currentData) return;
    const p = currentData.papers[index];
    if (!p) return;
    openDetail(`${p.outlet} · ${p.dateLabel}`, modalHTML(currentData, index));
    history.replaceState(null, "", `#/paper/${p.id}`);
  }

  function bindEventsOnce() {
    if (boundDoc) return;
    boundDoc = true;
    document.addEventListener("click", (e) => {
      const openBtn = e.target.closest("[data-fp-open]");
      if (openBtn) {
        openPaper(Number(openBtn.dataset.fpOpen));
        return;
      }
      const navBtn = e.target.closest("[data-fp-nav]");
      if (navBtn) {
        openPaper(Number(navBtn.dataset.fpNav));
        return;
      }
      const zoomBtn = e.target.closest("[data-fp-zoom]");
      if (zoomBtn) {
        applyZoom(zoomBtn.dataset.fpZoom);
        return;
      }
      if (e.target && e.target.id === "fpZoomImg") {
        applyZoom(e.target.classList.contains("is-zoomed") ? 1 : 1.6);
      }
    });
  }

  async function render(selector) {
    const host = document.querySelector(selector);
    if (!host) return;
    await load(["sources", "frontpages"]);
    const data = D.frontpages;
    if (!data || !Array.isArray(data.papers)) return;
    currentData = data;
    bindEventsOnce();

    const local = isLocalPreview();
    const allCleared = data.papers.every((p) => Boolean(p.permissionCleared));
    const localNote = local && !allCleared
      ? `<p class="fp-local-note">로컬 미리보기 중 — 아래 5개 신문 지면은 재게시 허락 확인 대기 상태다. 공개 도메인에서는 허락 확인이 끝난 지면부터 이미지를 표시한다.</p>`
      : "";

    const statusRows = data.papers
      .map((p) => `<li><b>${esc(p.outlet)}</b> <span class="fp-badge ${p.permissionCleared ? "ok" : ""}">${esc(p.permissionCleared ? "확인 완료" : p.permissionStatus)}</span> <a href="${esc(p.articleUrl)}" target="_blank" rel="noopener">원문 ↗</a></li>`)
      .join("");

    host.innerHTML = `
      <div class="fp-meta">
        <span>${esc(data.lead)}</span>
        <span class="fp-order">${esc(data.orderNote)}</span>
      </div>
      <p class="fp-hint">좌우로 넘겨 5개 신문 보기 · 지면을 누르면 확대</p>
      <div class="fp-stand" role="list" aria-label="2026년 12월 19일 5개 신문 1면">
        ${data.papers.map((p, i) => cardHTML(p, i, local)).join("")}
      </div>
      <details class="fold">
        <summary>지면 원본 보존 · 재게시 허락 안내 및 출처</summary>
        <div class="fold-body">
          ${localNote}
          <p>${esc(data.integrityNote)}</p>
          <p>${esc(data.permissionPolicy)}</p>
          <ul class="fp-status-list">${statusRows}</ul>
          ${sourceListHTML(data.sources)}
        </div>
      </details>`;

    if (location.hash.startsWith("#/paper/")) {
      const pid = location.hash.slice("#/paper/".length);
      const idx = data.papers.findIndex((p) => p.id === pid);
      if (idx >= 0) openPaper(idx);
    }
  }

  window.FRONTPAGES = { render };
})();

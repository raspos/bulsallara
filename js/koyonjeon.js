/* 고연전 데이터베이스 — 원자료(regular[])에서 통산 전적·연승/연패·시대별 추이 자동 계산 */
(function () {
  "use strict";
  const { D, $, esc, fmt, load, frame, openDetail } = window.SITE;

  const SPORTS = [
    { id: "baseball", name: "야구" },
    { id: "basketball", name: "농구" },
    { id: "icehockey", name: "아이스하키" },
    { id: "rugby", name: "럭비" },
    { id: "soccer", name: "축구" },
  ];

  function computeStats(regular) {
    const sorted = regular.slice().sort((a, b) => a.year - b.year);
    const overall = { ku: 0, draw: 0, yu: 0, cancelledYears: 0, voidYears: 0, heldYears: 0 };
    const bySport = {};
    SPORTS.forEach((s) => (bySport[s.id] = { ku: 0, draw: 0, yu: 0, cancelled: 0, unverified: 0, maxWin: { n: 0, from: null, to: null, count: 0 }, maxLoss: { n: 0, from: null, to: null, count: 0 }, _cw: 0, _cwf: null, _cl: 0, _clf: null }));
    const overallStreak = { maxWin: { n: 0, from: null, to: null, count: 0 }, maxLoss: { n: 0, from: null, to: null, count: 0 }, _cw: 0, _cwf: null, _cl: 0, _clf: null };
    const decades = {};
    const yearSummary = {};

    const bump = (rec, key, n, from, to) => {
      if (n > rec[key].n) rec[key] = { n, from, to, count: 1 };
      else if (n === rec[key].n && n > 0) rec[key] = { n, from, to, count: rec[key].count + 1 };
    };

    sorted.forEach((y) => {
      const dec = Math.floor(y.year / 10) * 10;
      decades[dec] = decades[dec] || { decade: dec, ku: 0, draw: 0, yu: 0, cancelled: 0, voidYears: 0 };
      if (y.status !== "held") {
        overall.cancelledYears++;
        decades[dec].cancelled++;
        SPORTS.forEach((s) => bySport[s.id].cancelled++);
        yearSummary[y.year] = { result: "X", ku: 0, draw: 0, yu: 0, label: y.cancelReason ? "미개최" : "취소" };
        // 미개최 연도는 연승/연패 카운트를 끊지 않고 건너뛴다(실제 치러진 경기 기준).
        return;
      }
      overall.heldYears++;
      let kw = 0, dw = 0, yw = 0;
      SPORTS.forEach((s) => {
        const m = y.matches[s.id];
        const st = bySport[s.id];
        if (!m || m.result === "U") { st.unverified++; return; }
        if (m.result === "X") { st.cancelled++; return; }
        if (m.result === "KU") {
          kw++; st.ku++;
          st._cw++; st._cwf = st._cwf || y.year;
          bump(st, "maxWin", st._cw, st._cwf, y.year);
          st._cl = 0; st._clf = null;
        } else if (m.result === "YU") {
          yw++; st.yu++;
          st._cl++; st._clf = st._clf || y.year;
          bump(st, "maxLoss", st._cl, st._clf, y.year);
          st._cw = 0; st._cwf = null;
        } else if (m.result === "D") {
          dw++; st.draw++;
          st._cw = 0; st._cwf = null;
          st._cl = 0; st._clf = null;
        }
      });

      if (y.overallStatus === "void") {
        overall.voidYears++;
        decades[dec].voidYears++;
        yearSummary[y.year] = { result: "X", ku: kw, draw: dw, yu: yw, label: `무효 (${kw}-${yw})` };
        // 종합 무효 해는 연승/연패 카운트를 끊지 않고 건너뛴다(공식 종합 판정 기준).
        return;
      }

      if (kw > yw) {
        overall.ku++; decades[dec].ku++;
        yearSummary[y.year] = { result: "KU", ku: kw, draw: dw, yu: yw, label: `고려 승 ${kw}-${yw}${dw ? `-${dw}` : ""}` };
        overallStreak._cw++; overallStreak._cwf = overallStreak._cwf || y.year;
        bump(overallStreak, "maxWin", overallStreak._cw, overallStreak._cwf, y.year);
        overallStreak._cl = 0; overallStreak._clf = null;
      } else if (yw > kw) {
        overall.yu++; decades[dec].yu++;
        yearSummary[y.year] = { result: "YU", ku: kw, draw: dw, yu: yw, label: `연세 승 ${kw}-${yw}${dw ? `-${dw}` : ""}` };
        overallStreak._cl++; overallStreak._clf = overallStreak._clf || y.year;
        bump(overallStreak, "maxLoss", overallStreak._cl, overallStreak._clf, y.year);
        overallStreak._cw = 0; overallStreak._cwf = null;
      } else {
        overall.draw++; decades[dec].draw++;
        yearSummary[y.year] = { result: "D", ku: kw, draw: dw, yu: yw, label: `무승부 ${kw}-${yw}${dw ? `-${dw}` : ""}` };
        overallStreak._cw = 0; overallStreak._cwf = null;
        overallStreak._cl = 0; overallStreak._clf = null;
      }
    });

    // Recent 5 decided (non-void) held years
    const recent5 = sorted.filter((y) => y.status === "held" && y.overallStatus !== "void").slice(-5);
    const r5 = { ku: 0, draw: 0, yu: 0, years: recent5.map((y) => y.year) };
    recent5.forEach((y) => {
      const s = yearSummary[y.year].result;
      if (s === "KU") r5.ku++; else if (s === "YU") r5.yu++; else r5.draw++;
    });

    return { overall, bySport, overallStreak, decades: Object.values(decades).sort((a, b) => a.decade - b.decade), yearSummary, recent5: r5 };
  }

  function renderDecadeChart(decades) {
    const W = 720, H = 220, L = 40, R = 16, T = 22, B = 38;
    const maxV = Math.max(...decades.map((d) => Math.max(d.ku, d.yu, d.draw)), 3);
    const step = (W - L - R) / Math.max(decades.length, 1);
    const bw = Math.min(20, step * 0.24);
    const Y = (v) => T + (1 - v / (maxV + 0.6)) * (H - T - B);
    let g = "";
    for (let v = 0; v <= Math.ceil(maxV); v += 2) {
      g += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="rgba(22,6,7,.1)"/><text x="${L - 6}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="#6b5a55">${v}</text>`;
    }
    decades.forEach((d, i) => {
      const cx = L + (i + 0.5) * step;
      const bars = [
        [d.ku, "#9b1b2a", -bw - 2],
        [d.draw, "#76726e", 0],
        [d.yu, "#1d4e89", bw + 2],
      ];
      bars.forEach(([val, col, dx]) => {
        const yTop = Y(val);
        g += `<rect x="${cx + dx - bw / 2}" y="${yTop}" width="${bw}" height="${Math.max(0, Y(0) - yTop)}" fill="${col}"/>`;
        if (val > 0) g += `<text x="${cx + dx}" y="${yTop - 4}" text-anchor="middle" font-size="10" font-weight="800" fill="${col}">${val}</text>`;
      });
      g += `<text x="${cx}" y="${H - B + 16}" text-anchor="middle" font-size="12" font-weight="800" fill="#160607">${d.decade}s</text>`;
      const note = [d.cancelled && `미개최 ${d.cancelled}`, d.voidYears && `무효 ${d.voidYears}`].filter(Boolean).join(" · ");
      if (note) g += `<text x="${cx}" y="${H - B + 30}" text-anchor="middle" font-size="10" fill="#6b5a55">${note}</text>`;
    });
    return `<div class="dh-chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="시대별 정기 고연전 종합 성적">${g}</svg>
      <div class="dh-chart-legend"><span><i style="background:#9b1b2a"></i>고려대 종합 승</span><span><i style="background:#76726e"></i>무승부</span><span><i style="background:#1d4e89"></i>연세대 종합 승</span></div></div>`;
  }

  function cellText(m) {
    if (!m || m.result === "U") return { cls: "u", tag: "미확인", score: "?" };
    if (m.result === "X") return { cls: "x", tag: m.status === "not_held" ? "미개최" : "취소", score: "—" };
    const lbl = m.result === "KU" ? "고 승" : m.result === "YU" ? "연 승" : "무";
    const sc = (m.ku != null && m.yu != null) ? `${m.ku}:${m.yu}` : "";
    return { cls: m.result.toLowerCase(), tag: lbl, score: sc };
  }

  function openYearDetail(KJ, year, focusSport, yearSum) {
    const y = KJ.regular.find((r) => r.year === year);
    if (!y) return;
    const S = KJ.sources;
    const hashTarget = focusSport ? `#match/${year}-${focusSport}` : `#year/${year}`;
    history.replaceState(null, "", location.pathname + location.search + hashTarget);

    const mediaItems = (y.yearMedia || []).map((md) => {
      if (md.type === "youtube") {
        return `<div style="margin:12px 0">${frame({ id: md.id, outlet: md.outlet, title: md.title })}<div class="credit"><span><b>${esc(md.outlet)}</b> · ${esc(md.title)}</span><a href="https://www.youtube.com/watch?v=${esc(md.id)}" target="_blank" rel="noopener">원본 ↗</a></div></div>`;
      }
      return `<li><a href="${esc(md.url)}" target="_blank" rel="noopener">${esc(md.outlet)} — ${esc(md.title)} ↗</a></li>`;
    });
    const ytBlocks = mediaItems.filter((x) => x.startsWith("<div")).join("");
    const linkBlocks = mediaItems.filter((x) => x.startsWith("<li")).join("");

    const scoreRows = SPORTS.map((sp) => {
      const m = y.matches[sp.id];
      const info = cellText(m);
      const cls = m.result === "KU" ? "ku" : m.result === "YU" ? "yu" : m.result === "X" ? "x" : "";
      const mMedia = (m.media || []).map((md) => {
        if (md.type === "youtube") {
          return `<div style="margin-top:8px">${frame({ id: md.id, outlet: md.outlet, title: md.title })}<div class="credit"><span><b>${esc(md.outlet)}</b> · ${esc(md.title)}</span><a href="https://www.youtube.com/watch?v=${esc(md.id)}" target="_blank" rel="noopener">원본 ↗</a></div></div>`;
        }
        return `<p class="small" style="margin:4px 0"><a href="${esc(md.url)}" target="_blank" rel="noopener">${esc(md.outlet)} — ${esc(md.title)} ↗</a></p>`;
      }).join("");
      const hi = focusSport === sp.id ? ' style="outline:2px solid var(--ochre)"' : "";
      return `<div class="dh-sc-row ${cls}"${hi}>
        <div class="dh-sc-head"><b>${esc(sp.name)} · ${esc(info.tag)}</b><span class="dh-sc-score">${m.ku != null && m.yu != null ? `고려 ${m.ku} : ${m.yu} 연세` : esc(info.tag)}</span></div>
        ${m.date || m.venue ? `<p class="small muted">${esc([m.date, m.venue].filter(Boolean).join(" · "))}</p>` : ""}
        ${m.note ? `<p class="small">${esc(m.note)}</p>` : ""}
        ${mMedia}
      </div>`;
    }).join("");

    const srcIds = [...new Set((y.sourceIds || []).concat(SPORTS.flatMap((sp) => (y.matches[sp.id].sourceIds || []))))];
    const srcHtml = srcIds.filter((id) => S[id]).map((id) => `<li><a href="${esc(S[id].url)}" target="_blank" rel="noopener">${esc(S[id].outlet)} — ${esc(S[id].title)}</a> <span class="muted">${esc(S[id].date || "")}</span></li>`).join("");

    openDetail(`${y.year}년 정기 고연전`, `
      <span class="kick">${esc(y.edition || `${y.year}년 정기전`)} · ${esc(yearSum.label)}</span>
      <h2 class="h2" style="margin-bottom:8px">${y.year}년 ${y.status === "held" ? "정기 고연전 결과" : "미개최 / 취소"}</h2>
      <dl class="dh-kv">
        <dt>개최일</dt><dd>${esc(y.dates || "미확인 (수집 과제)")}</dd>
        <dt>주최</dt><dd>${esc(y.host ? `${y.host} 주최 (관례 기준)` : "미개최")}</dd>
        <dt>경기장</dt><dd>${esc(y.venues || "미확인 (수집 과제)")}</dd>
      </dl>
      ${y.cancelReason ? `<div class="dh-note-box">미개최·취소 사유: ${esc(y.cancelReason)}</div>` : ""}
      ${y.overallOverrideNote ? `<div class="dh-note-box">${esc(y.overallOverrideNote)}</div>` : ""}
      <div class="dh-scorecard">${scoreRows}</div>
      ${ytBlocks ? `<h3 class="h3" style="margin-top:20px">영상 기록 (SPORTS KU 등)</h3>${ytBlocks}` : ""}
      ${linkBlocks ? `<h3 class="h3" style="margin-top:20px">사진 · 기사 원문 링크</h3><ul class="srcs">${linkBlocks}</ul><p class="small muted">사진은 이용 허락 확인 전까지 원문 링크로만 연결한다.</p>` : ""}
      <details class="fold" style="margin-top:16px"><summary>출처 보기</summary><div class="fold-body"><ul class="srcs">${srcHtml}</ul></div></details>
    `);
  }

  async function init() {
    const root = $("#kjApp");
    if (!root) return;
    await load(["koyonjeon"]);
    const KJ = D.koyonjeon;
    const S = KJ.sources;
    const stats = computeStats(KJ.regular);

    let sortDir = "desc";
    let decade = "all";
    let sportFocus = "all";

    const renderStats = () => {
      const ov = stats.overall;
      const r5 = stats.recent5;
      const fmtStreak = (s) => s.count > 1 ? `${s.from}–${s.to} 등 ${s.count}회` : `${s.from}–${s.to}`;
      $("#kjSummary").innerHTML = `
        <div class="dh-kpis">
          <div class="dh-kpi"><b class="c-ku">${ov.ku}승 ${ov.draw}무 ${ov.yu}패</b><span>정기전 통산 전적 (원자료 자동 계산)</span><small>1965–2026 · 개최 ${ov.heldYears}회(무효 ${ov.voidYears}) / 미개최 ${ov.cancelledYears}회</small></div>
          <div class="dh-kpi"><b>${r5.ku}승 ${r5.draw}무 ${r5.yu}패</b><span>최근 5회 정기전</span><small>${r5.years[0]}–${r5.years[r5.years.length - 1]}</small></div>
          <div class="dh-kpi"><b class="c-ku">${stats.overallStreak.maxWin.n}연승</b><span>고려대 최다 종합 연승</span><small>${fmtStreak(stats.overallStreak.maxWin)}</small></div>
          <div class="dh-kpi"><b class="c-yu">${stats.overallStreak.maxLoss.n}연패</b><span>고려대 최다 종합 연패</span><small>${fmtStreak(stats.overallStreak.maxLoss)}</small></div>
        </div>
        <div class="dh-grid five">
          ${SPORTS.map((sp) => {
            const st = stats.bySport[sp.id];
            const tot = Math.max(1, st.ku + st.draw + st.yu);
            return `<div class="dh-card">
              <h3>${esc(sp.name)}</h3>
              <p style="font-weight:900;font-variant-numeric:tabular-nums"><span style="color:#9b1b2a">${st.ku}승</span> · ${st.draw}무 · <span style="color:#1d4e89">${st.yu}패</span></p>
              <div class="dh-bar" role="img" aria-label="${sp.name} 고려대 ${st.ku}승 무승부 ${st.draw} 연세대 ${st.yu}승">
                <i class="ku" style="flex:${st.ku / tot}"></i><i class="dr" style="flex:${st.draw / tot}"></i><i class="yu" style="flex:${st.yu / tot}"></i>
              </div>
              <p class="small muted">최다 연승 ${st.maxWin.n} (${fmtStreak(st.maxWin)})<br>최다 연패 ${st.maxLoss.n} (${fmtStreak(st.maxLoss)})<br>취소·미개최 ${st.cancelled}경기</p>
            </div>`;
          }).join("")}
        </div>
        <p class="small muted" style="margin-top:12px">※ 위 모든 수치는 원자료(1965~2026)에서 실시간 자동 계산한 결과이며, 2019년은 2종목 취소로 종합 무효 처리(종목별 3경기는 반영)해 양교 공식 통산(22승 11무 20패)과 일치한다.</p>`;
    };

    const renderHeatmap = () => {
      const list = KJ.regular
        .filter((y) => decade === "all" || Math.floor(y.year / 10) * 10 === Number(decade))
        .slice()
        .sort((a, b) => (sortDir === "desc" ? b.year - a.year : a.year - b.year));

      const decOpts = [...new Set(KJ.regular.map((y) => Math.floor(y.year / 10) * 10))].sort();
      $("#kjHm").innerHTML = `
        <div class="tools">
          <select id="hmDecade" aria-label="시대 필터"><option value="all" ${decade === "all" ? "selected" : ""}>전체 시대 (1965–2026)</option>${decOpts.map((d) => `<option value="${d}" ${String(d) === String(decade) ? "selected" : ""}>${d}년대</option>`).join("")}</select>
          <select id="hmSport" aria-label="종목 강조"><option value="all" ${sportFocus === "all" ? "selected" : ""}>전 종목 보기</option>${SPORTS.map((s) => `<option value="${s.id}" ${sportFocus === s.id ? "selected" : ""}>${esc(s.name)} 강조</option>`).join("")}</select>
          <button class="btn ghost" id="hmSort" style="padding:7px 12px;font-size:13px">${sortDir === "desc" ? "최신순 ↓ (과거순으로)" : "과거순 ↑ (최신순으로)"}</button>
        </div>
        <div class="hm-legend" aria-label="히트맵 범례">
          <span><i class="hm-sw ku">고</i>고려대 승리</span>
          <span><i class="hm-sw yu">연</i>연세대 승리</span>
          <span><i class="hm-sw d">무</i>무승부</span>
          <span><i class="hm-sw x">×</i>미개최 · 취소</span>
          <span><i class="hm-sw u">?</i>미확인</span>
        </div>
        <div class="hm-wrap"><table class="hm">
          <thead><tr><th class="yr-col">연도</th>${SPORTS.map((s) => `<th>${esc(s.name)}</th>`).join("")}<th class="sum-col">종합</th></tr></thead>
          <tbody>${list.map((y) => {
            const ys = stats.yearSummary[y.year];
            const hostTxt = y.status === "held" && y.host ? `${y.host} 주최` : (y.cancelReason || "미개최");
            return `<tr>
              <td class="yr"><button type="button" data-yr="${y.year}">${y.year}</button><small>${esc(hostTxt.slice(0, 10))}</small></td>
              ${SPORTS.map((s) => {
                const ct = cellText(y.matches[s.id]);
                const dim = sportFocus !== "all" && sportFocus !== s.id ? " dim" : "";
                return `<td class="cell${dim}"><button type="button" class="hm-btn ${ct.cls}" data-yr="${y.year}" data-sp="${s.id}" aria-label="${y.year}년 ${s.name} ${ct.tag} ${ct.score}"><b>${esc(ct.tag)}</b><span>${esc(ct.score)}</span></button></td>`;
              }).join("")}
              <td class="sum ${ys.result.toLowerCase()}">${esc(ys.label)}</td>
            </tr>`;
          }).join("")}</tbody>
        </table></div>`;

      $("#hmDecade").onchange = (e) => { decade = e.target.value; renderHeatmap(); };
      $("#hmSport").onchange = (e) => { sportFocus = e.target.value; renderHeatmap(); };
      $("#hmSort").onclick = () => { sortDir = sortDir === "desc" ? "asc" : "desc"; renderHeatmap(); };
      $("#kjHm").onclick = (e) => {
        const b = e.target.closest("[data-yr]");
        if (!b) return;
        openYearDetail(KJ, Number(b.dataset.yr), b.dataset.sp || null, stats.yearSummary[Number(b.dataset.yr)]);
      };
    };

    renderStats();
    renderHeatmap();
    $("#kjDecades").innerHTML = renderDecadeChart(stats.decades);

    // Classics
    $("#kjClassics").innerHTML = `<div class="dh-grid two">${KJ.classics.map((c) => `
      <div class="dh-card">
        <span class="kick">${c.year} · ${esc(c.sport)} · ${esc(c.score)}</span>
        <h3>${esc(c.title)}</h3>
        <p>${esc(c.text)}</p>
        ${c.videoId ? `<div style="margin-top:10px">${frame({ id: c.videoId, outlet: c.outlet, title: c.title })}<div class="credit"><span><b>${esc(c.outlet)}</b></span><a href="https://www.youtube.com/watch?v=${esc(c.videoId)}" target="_blank" rel="noopener">원본 ↗</a></div></div>` : c.url ? `<p class="small"><a href="${esc(c.url)}" target="_blank" rel="noopener">${esc(c.outlet)} 원문 보기 ↗</a></p>` : ""}
      </div>`).join("")}</div>`;

    // Media Hub (SPORTS KU first)
    $("#kjMedia").innerHTML = `<div class="dh-grid two">${KJ.mediaHub.map((m) => `
      <div class="dh-card">
        <span class="kick">${esc(m.priority)}</span>
        <h3><a href="${esc(m.url)}" target="_blank" rel="noopener" style="text-decoration:none">${esc(m.name)} ↗</a></h3>
        <p class="small muted">${esc(m.desc)}</p>
      </div>`).join("")}</div>`;

    // History timeline (reuse rows style)
    $("#kjHistory").innerHTML = `<ul class="rows">${KJ.history.map((h) => `<li><span class="date">${esc(h.year)}</span><b style="display:block;font-size:18px;margin:2px 0">${esc(h.title)}</b><p>${esc(h.text)}</p></li>`).join("")}</ul>`;

    // Irregular (1946~1964) strictly separated inside fold
    const irrRows = KJ.irregular.map((r) => {
      if (r.status === "cancelled") {
        return `<tr><td><b>${esc(r.label)}</b></td><td colspan="4" class="muted">${esc(r.note || "미개최")}</td></tr>`;
      }
      return `<tr><td><b>${esc(r.label)}</b></td>${["baseball", "basketball", "rugby", "soccer"].map((sp) => {
        const m = r.matches[sp];
        if (!m || m.status === "not_held") return `<td class="muted small">미실시</td>`;
        if (m.ku == null) return `<td class="muted small">—</td>`;
        return `<td class="num-c">${m.ku}:${m.yu}</td>`;
      }).join("")}</tr>`;
    }).join("");
    $("#kjIrregular").innerHTML = `<details class="fold"><summary>정기전 이전 비정기전 기록 보기 (1946–1964 · 통산 전적 미포함)</summary><div class="fold-body">
      <p class="small muted">비정기전은 1965년 정기전 체제 확립 이전의 교류 기록으로, 본 DB의 정기전 통산 전적에 합산하지 않는다.</p>
      <div class="dh-tbl-wrap"><table class="dh-tbl"><thead><tr><th>연도</th><th class="num-c">야구</th><th class="num-c">농구</th><th class="num-c">럭비</th><th class="num-c">축구</th></tr></thead><tbody>${irrRows}</tbody></table></div>
    </div></details>`;

    // Methodology / Conflicts / Sources / Missing folded
    $("#kjNotes").innerHTML = `
      <details class="fold"><summary>집계 기준 · 상충 기록 · 미확인 수집 목록</summary><div class="fold-body">
        <p class="small">${esc(KJ.meta.tallyRuleNote)}</p>
        <p class="small">${esc(KJ.meta.mediaPolicy)}</p>
        <h4 style="margin:14px 0 6px;font-size:14px">상충 및 집계 차이 안내</h4>
        <ul>${KJ.conflicts.map((c) => `<li><b>${esc(c.year)} · ${esc(c.topic)}</b>: ${esc(c.detail)}</li>`).join("")}</ul>
        <h4 style="margin:14px 0 6px;font-size:14px">미확인 · 후속 수집 대상</h4>
        <ul>${KJ.missingData.map((m) => `<li><b>${esc(m.area)}</b>: ${esc(m.reason)} <span class="muted">(다음 작업: ${esc(m.nextAction)})</span></li>`).join("")}</ul>
      </div></details>
      <details class="fold"><summary>전체 출처 보기</summary><div class="fold-body">
        <ul class="srcs">${Object.values(S).map((s) => `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.outlet)} — ${esc(s.title)}</a> <span class="muted">${esc(s.date || "")}</span></li>`).join("")}</ul>
      </div></details>`;

    const handleHash = () => {
      if (location.hash.startsWith("#year/")) {
        const yr = Number(location.hash.slice(6));
        if (stats.yearSummary[yr]) openYearDetail(KJ, yr, null, stats.yearSummary[yr]);
      } else if (location.hash.startsWith("#match/")) {
        const [yrStr, sp] = location.hash.slice(7).split("-");
        const yr = Number(yrStr);
        if (stats.yearSummary[yr]) openYearDetail(KJ, yr, sp, stats.yearSummary[yr]);
      }
    };
    addEventListener("hashchange", handleHash);
    handleHash();
  }

  window.KOYONJEON_DB = { init, computeStats };
})();

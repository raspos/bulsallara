/* 고려대학교 입시 탐색기 (서울·세종 분리, 합격 확률 미산출, 지표 혼용 금지) */
(function () {
  "use strict";
  const { D, $, esc, fmt, load, openDetail, copyLink } = window.SITE;

  const METRIC_LABELS = {
    grade50: "교과 50%컷",
    grade70: "교과 70%컷",
    gradeMean: "교과 평균",
    gradeMin: "교과 최저",
    csatPct50: "수능 백분위 50%컷",
    csatPct70: "수능 백분위 70%컷",
    csatPctMean: "수능 백분위 평균",
    converted70: "환산점수 70%컷",
    waitlistRank: "충원 예비순위",
  };

  function getStateFromUrl() {
    const sp = new URLSearchParams(location.search);
    return {
      campus: sp.get("campus") === "sejong" ? "sejong" : "seoul",
      year: sp.get("year") ? (sp.get("year") === "all" ? "all" : Number(sp.get("year"))) : 2026,
      stage: sp.get("stage") || "all",
      track: sp.get("track") || "all",
      college: sp.get("college") || "all",
      q: sp.get("q") || "",
      sort: sp.get("sort") || "dept_asc",
      page: 1,
      compare: [],
    };
  }

  function syncUrl(st) {
    const sp = new URLSearchParams();
    if (st.campus !== "seoul") sp.set("campus", st.campus);
    if (st.year !== 2026) sp.set("year", String(st.year));
    if (st.stage !== "all") sp.set("stage", st.stage);
    if (st.track !== "all") sp.set("track", st.track);
    if (st.college !== "all") sp.set("college", st.college);
    if (st.q) sp.set("q", st.q);
    if (st.sort !== "dept_asc") sp.set("sort", st.sort);
    const qs = sp.toString();
    const next = location.pathname + (qs ? "?" + qs : "") + location.hash;
    history.replaceState(null, "", next);
  }

  function srcLink(S, sid) {
    const s = S[sid];
    if (!s) return "";
    return `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.outlet)} — ${esc(s.title)}</a> <span class="muted">${esc(s.date || "")}</span></li>`;
  }

  function srcFold(S, sids, label = "출처 보기", extra = "") {
    const uniq = [...new Set((sids || []).filter((id) => S[id]))];
    const items = uniq.map((id) => srcLink(S, id)).join("");
    if (!items && !extra) return "";
    return `<details class="fold"><summary>${esc(label)}</summary><div class="fold-body">${extra}${items ? `<ul class="srcs">${items}</ul>` : ""}</div></details>`;
  }

  function renderMacroSvg(trends) {
    if (!trends.length) return `<p class="muted small">표시할 추이 데이터가 없다.</p>`;
    const years = [...new Set(trends.map((t) => t.year))].sort();
    const byYear = years.map((y) => {
      const su = trends.find((t) => t.year === y && t.stage === "수시");
      const ju = trends.find((t) => t.year === y && t.stage === "정시");
      return { y, su, ju, total: (su ? su.quota : 0) + (ju ? ju.quota : 0) };
    });
    const maxQ = Math.max(...byYear.map((x) => x.total), 100);
    const W = 720, H = 220, L = 52, R = 16, T = 24, B = 38;
    const step = (W - L - R) / Math.max(byYear.length, 1);
    const bw = Math.min(54, step * 0.56);
    const Y = (v) => T + (1 - v / (maxQ * 1.12)) * (H - T - B);
    let g = "";
    [0, 0.5, 1].forEach((p) => {
      const val = Math.round(maxQ * 1.12 * p);
      g += `<line x1="${L}" x2="${W - R}" y1="${Y(val)}" y2="${Y(val)}" stroke="rgba(22,6,7,.1)"/><text x="${L - 6}" y="${Y(val) + 4}" text-anchor="end" font-size="11" fill="#6b5a55">${fmt(val)}</text>`;
    });
    byYear.forEach((b, i) => {
      const cx = L + (i + 0.5) * step;
      const suQ = b.su ? b.su.quota : 0;
      const juQ = b.ju ? b.ju.quota : 0;
      const ySuTop = Y(suQ);
      const yBase = Y(0);
      const yJuTop = Y(suQ + juQ);
      g += `<rect x="${cx - bw / 2}" y="${ySuTop}" width="${bw}" height="${Math.max(0, yBase - ySuTop)}" fill="#9b1b2a"/>`;
      g += `<rect x="${cx - bw / 2}" y="${yJuTop}" width="${bw}" height="${Math.max(0, ySuTop - yJuTop)}" fill="#b98a3a"/>`;
      if (suQ + juQ > 0) {
        const pct = Math.round((suQ / (suQ + juQ)) * 100);
        g += `<text x="${cx}" y="${yJuTop - 6}" text-anchor="middle" font-size="11" font-weight="800" fill="#160607">${fmt(suQ + juQ)}명</text>`;
        if (juQ > 0) g += `<text x="${cx}" y="${H - B + 30}" text-anchor="middle" font-size="10" fill="#6b5a55">수시 ${pct}%</text>`;
        else g += `<text x="${cx}" y="${H - B + 30}" text-anchor="middle" font-size="10" fill="#6b5a55">정시 전</text>`;
      }
      g += `<text x="${cx}" y="${H - B + 16}" text-anchor="middle" font-size="12" font-weight="800" fill="#160607">${b.y}</text>`;
    });
    return `<div class="dh-chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="학년도별 수시·정시 모집인원 추이">${g}</svg>
      <div class="dh-chart-legend"><span><i style="background:#9b1b2a"></i>수시 모집인원</span><span><i style="background:#b98a3a"></i>정시 모집인원</span></div></div>`;
  }

  function renderRateLineSvg(seriesList, title) {
    // seriesList: [{ label, color, points: [{year, value}] }]
    const allPts = seriesList.flatMap((s) => s.points.filter((p) => p.value != null));
    if (!allPts.length) return `<p class="muted small">표시할 경쟁률 추이가 없다.</p>`;
    const years = [...new Set(allPts.map((p) => p.year))].sort();
    const minY = Math.min(...years), maxY = Math.max(...years);
    const maxV = Math.max(...allPts.map((p) => p.value), 5) * 1.15;
    const W = 720, H = 220, L = 46, R = 20, T = 22, B = 32;
    const X = (yr) => years.length === 1 ? (L + W - R) / 2 : L + ((yr - minY) / (maxY - minY)) * (W - L - R);
    const Y = (v) => T + (1 - v / maxV) * (H - T - B);
    let g = "";
    [0, 0.5, 1].forEach((p) => {
      const val = (maxV * p);
      g += `<line x1="${L}" x2="${W - R}" y1="${Y(val)}" y2="${Y(val)}" stroke="rgba(22,6,7,.1)"/><text x="${L - 6}" y="${Y(val) + 4}" text-anchor="end" font-size="11" fill="#6b5a55">${val.toFixed(1)}</text>`;
    });
    years.forEach((yr) => {
      g += `<text x="${X(yr)}" y="${H - B + 18}" text-anchor="middle" font-size="11" font-weight="700" fill="#160607">${yr}</text>`;
    });
    seriesList.forEach((s) => {
      const pts = s.points.filter((p) => p.value != null).sort((a, b) => a.year - b.year);
      if (!pts.length) return;
      if (pts.length > 1) {
        const d = pts.map((p, i) => `${i === 0 ? "M" : "L"}${X(p.year).toFixed(1)},${Y(p.value).toFixed(1)}`).join(" ");
        g += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2.5"/>`;
      }
      pts.forEach((p) => {
        g += `<circle cx="${X(p.year).toFixed(1)}" cy="${Y(p.value).toFixed(1)}" r="4.5" fill="${s.color}" stroke="#fffdf8" stroke-width="1.5"/>`;
        g += `<text x="${X(p.year).toFixed(1)}" y="${(Y(p.value) - 9).toFixed(1)}" text-anchor="middle" font-size="10" font-weight="800" fill="${s.color}">${p.value.toFixed(2)}</text>`;
      });
    });
    const legend = seriesList.map((s) => `<span><i style="background:${s.color}"></i>${esc(s.label)}</span>`).join("");
    return `<div class="dh-chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(title)}">${g}</svg><div class="dh-chart-legend">${legend}</div></div>`;
  }

  function formatMetricCell(rec) {
    const m = rec.metrics || {};
    const found = Object.keys(METRIC_LABELS).filter((k) => m[k] != null);
    if (!found.length) return `<span class="muted">미공개</span>`;
    return found.map((k) => `<div><small class="muted">${esc(METRIC_LABELS[k])}:</small> <b>${esc(m[k])}</b></div>`).join("");
  }

  function buildDeptDetailHTML(AE, dept) {
    const S = AE.sources;
    const recs = AE.records.filter((r) => r.deptId === dept.id).sort((a, b) => b.year - a.year || a.stage.localeCompare(b.stage) || a.trackName.localeCompare(b.trackName));
    const campusLabel = dept.campus === "seoul" ? "서울캠퍼스 (본교)" : "세종캠퍼스 (분교)";
    const tracksForCampus = AE.tracks.filter((t) => t.campus === dept.campus);

    // Build 5-year competition trend lines by major stage (weighted avg per year)
    const series = ["수시", "정시"].map((stage, idx) => {
      const yrs = [...new Set(recs.filter((r) => r.stage === stage).map((r) => r.year))].sort();
      const pts = yrs.map((yr) => {
        const sub = recs.filter((r) => r.stage === stage && r.year === yr);
        const q = sub.reduce((s, x) => s + (x.quota || 0), 0);
        const a = sub.reduce((s, x) => s + (x.applicants || 0), 0);
        return { year: yr, value: q ? +(a / q).toFixed(2) : null };
      });
      return { label: `${stage} 평균 경쟁률`, color: idx === 0 ? "#9b1b2a" : "#b98a3a", points: pts };
    }).filter((s) => s.points.length);

    const extLinks = [];
    if (dept.officialUrl) extLinks.push(`<a class="btn ghost" href="${esc(dept.officialUrl)}" target="_blank" rel="noopener">학과 공식 홈페이지 ↗</a>`);
    if (dept.guidePdfUrl) extLinks.push(`<a class="btn ghost" href="${esc(dept.guidePdfUrl)}" target="_blank" rel="noopener">전공안내 PDF ↗</a>`);
    extLinks.push(`<a class="btn ghost" href="${esc(AE.campuses.find((c) => c.id === dept.campus).officialUrl)}" target="_blank" rel="noopener">캠퍼스 입학처 ↗</a>`);

    const srcIds = [...new Set(recs.map((r) => r.sourceId).concat(dept.sourceIds || []))];

    return `
      <span class="kick">${esc(campusLabel)} · ${esc(dept.college)}</span>
      <h2 class="h2" style="margin-bottom:8px">${esc(dept.name)}</h2>
      <p class="muted small">계열: ${esc(dept.field)} · 확인된 모집 학년도: ${esc(dept.yearsSeen.join(", "))}</p>
      ${dept.historyNote ? `<div class="dh-note-box">${esc(dept.historyNote)}</div>` : ""}
      <div class="btn-row">${extLinks.join("")}</div>

      <dl class="dh-kv">
        <dt>교육과정·진로</dt>
        <dd>${dept.curriculum ? esc(dept.curriculum) : "개별 학과 교육과정·진로 요약은 공식 전공안내 PDF 및 학과 홈페이지에서 확인한다(후속 정제 예정)."}</dd>
        <dt>합격자 성적</dt>
        <dd>대학 공식 1차 원문에서 직접 파싱되지 않은 수치는 결측 처리했다. <a href="https://www.adiga.kr/" target="_blank" rel="noopener">대입정보포털 어디가 ↗</a> · <a href="${esc(dept.campus === "seoul" ? S.seoul_2026_results_video.url : S.sejong_2026_susi_results.url)}" target="_blank" rel="noopener">입학처 전형결과 안내 ↗</a></dd>
      </dl>

      <h3 class="h3" style="margin-top:22px">학년도별 수시·정시 평균 경쟁률 추이</h3>
      ${renderRateLineSvg(series, `${dept.name} 경쟁률 추이`)}

      <h3 class="h3" style="margin-top:22px">전형별 모집인원 · 지원인원 · 경쟁률 기록</h3>
      <div class="dh-tbl-wrap"><table class="dh-tbl">
        <thead><tr><th>학년도</th><th>시기</th><th>전형명</th><th class="num-c">모집</th><th class="num-c">지원</th><th class="num-c">경쟁률</th><th>공개 성적 지표</th><th>확인일</th></tr></thead>
        <tbody>${recs.map((r) => `<tr>
          <td><b>${r.year}</b></td>
          <td>${esc(r.stage)}</td>
          <td>${esc(r.trackName)}</td>
          <td class="num-c">${fmt(r.quota)}</td>
          <td class="num-c">${fmt(r.applicants)}</td>
          <td class="num-c">${r.competitionRate != null ? r.competitionRate.toFixed(2) + " : 1" : "—"}</td>
          <td>${formatMetricCell(r)}</td>
          <td class="small muted">${esc(r.verifiedAt)}</td>
        </tr>`).join("")}</tbody>
      </table></div>

      <details class="fold" style="margin-top:18px"><summary>적용 전형 · 수능 최저학력기준 비교 (2027 vs 2028 시행계획)</summary><div class="fold-body">
        <div class="dh-tbl-wrap"><table class="dh-tbl">
          <thead><tr><th>전형</th><th>2027 수능 최저</th><th>2028 수능 최저(시행계획)</th></tr></thead>
          <tbody>${tracksForCampus.filter((t) => t.stage === "수시").map((t) => `<tr><td><b>${esc(t.name)}</b></td><td>${esc(t.csatMin2027)}</td><td>${esc(t.csatMin2028)}</td></tr>`).join("")}</tbody>
        </table></div>
      </div></details>

      ${srcFold(S, srcIds, "출처 및 확인 기준 보기", `<p class="small muted">모든 모집인원·지원인원·경쟁률은 고려대 입학처가 연동한 유웨이 어플라이 공식 최종경쟁률 원문에서 파싱했다.</p>`)}`;
  }

  async function init() {
    const root = $("#adExplorer");
    if (!root) return;
    await load(["admissions_explorer"]);
    const AE = D.admissions_explorer;
    const S = AE.sources;
    const st = getStateFromUrl();
    const PER_PAGE = 25;
    let searchTimer;

    function openDept(deptId, updateHash = true) {
      const dept = AE.departments.find((d) => d.id === deptId);
      if (!dept) return;
      if (updateHash) history.replaceState(null, "", location.pathname + location.search + "#dept/" + encodeURIComponent(deptId));
      openDetail("학과 상세 · " + (dept.campus === "seoul" ? "서울캠퍼스" : "세종캠퍼스"), buildDeptDetailHTML(AE, dept));
    }

    function render() {
      clearTimeout(searchTimer);
      syncUrl(st);
      const campusObj = AE.campuses.find((c) => c.id === st.campus);
      const campusDepts = AE.departments.filter((d) => d.campus === st.campus);
      const campusRecs = AE.records.filter((r) => r.campus === st.campus);
      const campusTrends = AE.macroTrends.filter((t) => t.campus === st.campus);
      const campusTracks = AE.tracks.filter((t) => t.campus === st.campus);
      const change2028 = AE.changes2028[st.campus];
      const life = AE.campusLife[st.campus];
      const guides = AE.officialGuides.filter((g) => g.campus === st.campus);

      const colleges = [...new Set(campusRecs.map((r) => r.college).filter(Boolean))].sort();
      const tracksForFilter = [...new Set(campusRecs.filter((r) => (st.year === "all" || r.year === st.year) && (st.stage === "all" || r.stage === st.stage)).map((r) => r.trackName))].sort();

      const filtered = campusRecs.filter((r) => {
        if (st.year !== "all" && r.year !== st.year) return false;
        if (st.stage !== "all" && r.stage !== st.stage) return false;
        if (st.track !== "all" && r.trackName !== st.track) return false;
        if (st.college !== "all" && r.college !== st.college) return false;
        if (st.q) {
          const hay = (r.deptName + " " + r.college + " " + r.trackName).toLowerCase();
          if (!hay.includes(st.q.toLowerCase())) return false;
        }
        return true;
      });

      const sorters = {
        dept_asc: (a, b) => a.deptName.localeCompare(b.deptName) || b.year - a.year,
        rate_desc: (a, b) => (b.competitionRate || 0) - (a.competitionRate || 0),
        quota_desc: (a, b) => (b.quota || 0) - (a.quota || 0),
        year_desc: (a, b) => b.year - a.year || a.deptName.localeCompare(b.deptName),
      };
      filtered.sort(sorters[st.sort] || sorters.dept_asc);

      const totalPages = Math.max(1, Math.ceil(filtered.length / PER_PAGE));
      if (st.page > totalPages) st.page = totalPages;
      const slice = filtered.slice((st.page - 1) * PER_PAGE, st.page * PER_PAGE);

      // Filtered trend summary (by year & stage)
      const yearsAvail = [...new Set(campusRecs.map((r) => r.year))].sort();
      const latestRecs2026 = campusRecs.filter((r) => r.year === 2026);
      const q26 = latestRecs2026.reduce((s, r) => s + r.quota, 0);
      const a26 = latestRecs2026.reduce((s, r) => s + r.applicants, 0);

      // Compare panel HTML
      const cmpDepts = st.compare.map((id) => AE.departments.find((d) => d.id === id)).filter(Boolean);
      let cmpHTML = "";
      if (cmpDepts.length) {
        const cmpSeries = cmpDepts.map((d, idx) => {
          const colors = ["#9b1b2a", "#1d4e89", "#b98a3a", "#3d6b4d"];
          const sub = AE.records.filter((r) => r.deptId === d.id && (st.stage === "all" || r.stage === st.stage));
          const yrs = [...new Set(sub.map((r) => r.year))].sort();
          const pts = yrs.map((yr) => {
            const xs = sub.filter((x) => x.year === yr);
            const q = xs.reduce((s, x) => s + x.quota, 0);
            const a = xs.reduce((s, x) => s + x.applicants, 0);
            return { year: yr, value: q ? +(a / q).toFixed(2) : null };
          });
          return { label: d.name, color: colors[idx % colors.length], points: pts };
        });
        cmpHTML = `<div class="dh-compare">
          <div class="dh-compare-head">
            <b>학과 비교 (${cmpDepts.length} / 4)</b>
            <button class="btn ghost" id="cmpClear" style="padding:5px 10px;font-size:12px">비교 비우기</button>
          </div>
          <div class="dh-cmp-tags">${cmpDepts.map((d) => `<span class="dh-cmp-tag">${esc(d.name)} <button type="button" data-rm="${esc(d.id)}" aria-label="${esc(d.name)} 제거">×</button></span>`).join("")}</div>
          <div class="dh-tbl-wrap" style="margin-top:12px"><table class="dh-tbl">
            <thead><tr><th>학과명</th><th>단과대학</th><th class="num-c">2026 모집</th><th class="num-c">2026 지원</th><th class="num-c">2026 경쟁률</th><th>성적 지표</th></tr></thead>
            <tbody>${cmpDepts.map((d) => {
              const r26 = AE.records.filter((r) => r.deptId === d.id && r.year === 2026 && (st.stage === "all" || r.stage === st.stage));
              const q = r26.reduce((s, x) => s + x.quota, 0);
              const a = r26.reduce((s, x) => s + x.applicants, 0);
              return `<tr><td><button class="link" data-dept="${esc(d.id)}">${esc(d.name)}</button></td><td>${esc(d.college)}</td><td class="num-c">${q ? fmt(q) : "—"}</td><td class="num-c">${a ? fmt(a) : "—"}</td><td class="num-c">${q ? (a / q).toFixed(2) + " : 1" : "—"}</td><td><span class="muted small">미공개(null)</span></td></tr>`;
            }).join("")}</tbody>
          </table></div>
          ${renderRateLineSvg(cmpSeries, "선택 학과 경쟁률 비교")}
        </div>`;
      }

      root.innerHTML = `
        <div class="dh-switch" role="tablist" aria-label="캠퍼스 선택">
          ${AE.campuses.map((c) => `<button role="tab" aria-selected="${c.id === st.campus}" class="btn ${c.id === st.campus ? "" : "ghost"}" data-campus="${c.id}">${esc(c.name)} <small style="font-weight:500;opacity:.85">${esc(c.eng)}</small></button>`).join("")}
          <a class="more" style="margin:0 0 0 auto;font-size:13px" href="${esc(campusObj.officialUrl)}" target="_blank" rel="noopener">${esc(campusObj.name)} 입학처 ↗</a>
        </div>

        <p class="small muted">서울캠퍼스(본교)와 세종캠퍼스(분교)의 수치는 섞지 않는다. 합격 확률은 계산하지 않는다. 확인 기준일 ${esc(AE.meta.asOf)}.</p>

        <div class="dh-kpis">
          <div class="dh-kpi"><b class="c-ku">${campusDepts.length}</b><span>확인 모집단위</span><small>${esc(campusObj.name)} · 2022~2027</small></div>
          <div class="dh-kpi"><b>${fmt(campusRecs.length)}</b><span>전형·학과 레코드</span><small>공식 최종경쟁률 원문</small></div>
          <div class="dh-kpi"><b>${fmt(q26)}</b><span>2026 파싱 모집인원</span><small>지원 ${fmt(a26)}명</small></div>
          <div class="dh-kpi"><b>${yearsAvail[0]}–${yearsAvail[yearsAvail.length - 1]}</b><span>수록 학년도</span><small>2027 정시는 마감 전</small></div>
        </div>

        <h3 class="h3">최근 5개년 수시 · 정시 모집인원 추이 (${esc(campusObj.name)})</h3>
        ${renderMacroSvg(campusTrends)}
        ${srcFold(S, [...new Set(campusTrends.map((t) => t.sourceId))], "추이 출처 보기")}

        <h3 class="h3" style="margin-top:34px">학과 · 전형별 경쟁률 탐색</h3>
        <div class="tools">
          <select id="adYear" aria-label="학년도"><option value="all" ${st.year === "all" ? "selected" : ""}>전체 학년도</option>${yearsAvail.slice().reverse().map((y) => `<option value="${y}" ${st.year === y ? "selected" : ""}>${y}학년도${y === 2027 ? " (수시)" : ""}</option>`).join("")}</select>
          <select id="adStage" aria-label="모집시기"><option value="all" ${st.stage === "all" ? "selected" : ""}>수시·정시 전체</option><option value="수시" ${st.stage === "수시" ? "selected" : ""}>수시</option><option value="정시" ${st.stage === "정시" ? "selected" : ""}>정시</option></select>
          <select id="adCollege" aria-label="단과대학"><option value="all" ${st.college === "all" ? "selected" : ""}>전체 단과대학</option>${colleges.map((c) => `<option value="${esc(c)}" ${st.college === c ? "selected" : ""}>${esc(c)}</option>`).join("")}</select>
          <label class="dh-track">
            <span aria-hidden="true">${tracksForFilter.includes(st.track) ? esc(st.track).replaceAll("(", "<wbr>(") : "전체 전형"}</span>
            <select id="adTrack" aria-label="전형"><option value="all" ${st.track === "all" ? "selected" : ""}>전체 전형</option>${tracksForFilter.map((t) => `<option value="${esc(t)}" ${st.track === t ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>
          </label>
          <select id="adSort" aria-label="정렬">
            <option value="dept_asc" ${st.sort === "dept_asc" ? "selected" : ""}>학과명순</option>
            <option value="rate_desc" ${st.sort === "rate_desc" ? "selected" : ""}>경쟁률 높은순</option>
            <option value="quota_desc" ${st.sort === "quota_desc" ? "selected" : ""}>모집인원 많은순</option>
            <option value="year_desc" ${st.sort === "year_desc" ? "selected" : ""}>최신 학년도순</option>
          </select>
        </div>
        <label class="search"><span class="sr">학과 검색</span><input id="adSearch" type="search" value="${esc(st.q)}" placeholder="학과명 · 단과대학 · 전형명 검색${root.clientWidth < 520 ? "" : " (예: 경제학과, 반도체, 약학과)"}"></label>
        <p class="small muted">검색 결과 <b>${fmt(filtered.length)}건</b> · 학과명을 누르면 상세 페이지로 이동하며, 체크박스로 최대 4개 학과를 비교할 수 있다. 공개된 등록자 성적 지표(70%컷·평균·백분위)는 아직 공식 원문 미파싱 상태여서 혼용 없이 결측(‘미공개’)으로 둔다.</p>

        ${cmpHTML}

        <div class="dh-tbl-wrap"><table class="dh-tbl">
          <thead><tr><th>비교</th><th>학년도</th><th>시기</th><th>전형</th><th>단과대학</th><th>모집단위</th><th class="num-c">모집</th><th class="num-c">지원</th><th class="num-c">경쟁률</th><th>성적 지표</th></tr></thead>
          <tbody>${slice.length ? slice.map((r) => {
            const checked = st.compare.includes(r.deptId);
            return `<tr>
              <td><input type="checkbox" data-cmp="${esc(r.deptId)}" ${checked ? "checked" : ""} aria-label="${esc(r.deptName)} 비교 담기"></td>
              <td><b>${r.year}</b></td>
              <td>${esc(r.stage)}</td>
              <td class="small">${esc(r.trackName)}</td>
              <td class="small muted">${esc(r.college)}</td>
              <td><button class="link" data-dept="${esc(r.deptId)}">${esc(r.deptName)}</button></td>
              <td class="num-c">${fmt(r.quota)}</td>
              <td class="num-c">${fmt(r.applicants)}</td>
              <td class="num-c">${r.competitionRate != null ? r.competitionRate.toFixed(2) + " : 1" : "—"}</td>
              <td class="small">${formatMetricCell(r)}</td>
            </tr>`;
          }).join("") : `<tr><td colspan="10" class="dh-empty">조건에 맞는 기록이 없다.</td></tr>`}</tbody>
        </table></div>
        <div class="dh-pager">
          <span>${filtered.length ? `${(st.page - 1) * PER_PAGE + 1}–${Math.min(st.page * PER_PAGE, filtered.length)} / ${fmt(filtered.length)}건` : "0건"}</span>
          <div><button class="btn ghost" id="adPrev" ${st.page <= 1 ? "disabled" : ""} style="padding:6px 12px;font-size:13px">이전</button> <span style="margin:0 8px">${st.page} / ${totalPages}</span> <button class="btn ghost" id="adNext" ${st.page >= totalPages ? "disabled" : ""} style="padding:6px 12px;font-size:13px">다음</button></div>
        </div>

        <h3 class="h3" style="margin-top:44px">전형별 평가 방식 · 수능 최저학력기준 비교 (${esc(campusObj.name)})</h3>
        <div class="dh-tbl-wrap"><table class="dh-tbl">
          <thead><tr><th>시기</th><th>전형명</th><th>2027 평가 방식</th><th>2028 평가 방식(시행계획)</th><th>2027 수능 최저</th><th>2028 수능 최저(시행계획)</th></tr></thead>
          <tbody>${campusTracks.map((t) => `<tr>
            <td>${esc(t.stage)}</td>
            <td><b>${esc(t.name)}</b><div class="small muted">${esc(t.category)}</div></td>
            <td class="small">${esc(t.evalMethod2027)}</td>
            <td class="small">${esc(t.evalMethod2028)}</td>
            <td class="small">${esc(t.csatMin2027)}</td>
            <td class="small">${esc(t.csatMin2028)}</td>
          </tr>`).join("")}</tbody>
        </table></div>
        ${srcFold(S, [...new Set(campusTracks.flatMap((t) => t.sourceIds))], "전형·수능 최저 출처 보기")}

        <h3 class="h3" style="margin-top:40px">2028학년도 입학전형 주요 변경 사항 (${esc(campusObj.name)})</h3>
        ${st.campus === "seoul"
          ? `<p class="small muted">2028 시행계획 기준: 수시 <b>${fmt(change2028.ratioSummary.susiQuota)}명(${change2028.ratioSummary.susiPct}%)</b> · 정시 <b>${fmt(change2028.ratioSummary.jungsiQuota)}명(${change2028.ratioSummary.jungsiPct}%)</b> · 재외국민(3년) <b>${fmt(change2028.ratioSummary.overseasQuota)}명(${change2028.ratioSummary.overseasPct}%)</b>. 최종 모집요강 발표 시 일부 조정될 수 있다.</p>`
          : `<p class="small muted">2028 시행계획 기준: 정원내 <b>${fmt(change2028.ratioSummary.totalInQuota)}명</b> · 정원외 <b>${fmt(change2028.ratioSummary.totalOutQuota)}명</b>. 최종 모집요강 발표 시 일부 조정될 수 있다.</p>`}
        <div class="dh-grid two">
          ${change2028.items.map((it) => `<div class="dh-card"><h3>${esc(it.title)}</h3><p class="small muted"><b>변경 전:</b> ${esc(it.before)}</p><p class="small"><b>2028안:</b> ${esc(it.after)}</p></div>`).join("")}
        </div>
        ${srcFold(S, [change2028.ratioSummary.sourceId], "2028 시행계획 원문 출처 보기")}

        <h3 class="h3" style="margin-top:40px">등록금 · 장학금 · 기숙사 (${esc(campusObj.name)})</h3>
        <div class="dh-grid three">
          <div class="dh-card"><h3>등록금</h3><p class="small">${esc(life.tuition.summary)}</p><p class="small"><a href="${esc(S.academyinfo.url)}" target="_blank" rel="noopener">대학알리미 원문 ↗</a></p></div>
          <div class="dh-card"><h3>장학금</h3><p class="small">${esc(life.scholarship.summary)}</p><p class="small"><a href="${esc(S.academyinfo.url)}" target="_blank" rel="noopener">대학알리미 원문 ↗</a></p></div>
          <div class="dh-card"><h3>기숙사 (${esc(life.dormitory.name)})</h3><p class="small">${esc(life.dormitory.summary)}</p><p class="small"><a href="${esc(life.dormitory.officialUrl)}" target="_blank" rel="noopener">${esc(life.dormitory.name)} 공식 홈페이지 ↗</a></p></div>
        </div>

        <details class="fold" style="margin-top:26px"><summary>공식 모집요강 · 시행계획 · 입시결과 원문 링크 (${guides.length}건)</summary><div class="fold-body">
          <ul class="srcs">${guides.map((g) => `<li><b>${g.year}학년도 · ${esc(g.type)}</b> — <a href="${esc(g.url)}" target="_blank" rel="noopener">${esc(g.title)} ↗</a> <span class="muted">${esc(g.date)}</span></li>`).join("")}
          <li><a href="https://www.adiga.kr/" target="_blank" rel="noopener">대입정보포털 어디가 (공식 전형결과 조회) ↗</a></li></ul>
        </div></details>

        <details class="fold"><summary>지표 정의 · 데이터 원칙 · 미확인 수집 목록</summary><div class="fold-body">
          <ul>${AE.meta.principles.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>
          <p class="small muted"><b>지표 용어</b></p>
          <ul>${Object.entries(AE.meta.metricGlossary).map(([k, v]) => `<li><b>${esc(METRIC_LABELS[k] || k)}</b>: ${esc(v)}</li>`).join("")}</ul>
          <p class="small muted"><b>아직 확인·파싱하지 못한 항목</b></p>
          <ul>${AE.missingData.map((m) => `<li><b>${esc(m.area)}</b>: ${esc(m.reason)} <span class="muted">(다음 작업: ${esc(m.nextAction)})</span></li>`).join("")}</ul>
        </div></details>
      `;

      // Wire events
      root.querySelectorAll("[data-campus]").forEach((b) => (b.onclick = () => {
        if (st.campus === b.dataset.campus) return;
        st.campus = b.dataset.campus;
        st.college = "all"; st.track = "all"; st.page = 1; st.compare = [];
        render();
      }));
      $("#adYear").onchange = (e) => { st.year = e.target.value === "all" ? "all" : Number(e.target.value); st.track = "all"; st.page = 1; render(); };
      $("#adStage").onchange = (e) => { st.stage = e.target.value; st.track = "all"; st.page = 1; render(); };
      $("#adCollege").onchange = (e) => { st.college = e.target.value; st.page = 1; render(); };
      $("#adTrack").onchange = (e) => { st.track = e.target.value; st.page = 1; render(); };
      $("#adSort").onchange = (e) => { st.sort = e.target.value; st.page = 1; render(); };
      const search = $("#adSearch");
      const queueSearch = () => {
        clearTimeout(searchTimer);
        st.q = search.value.trim();
        st.page = 1;
        searchTimer = setTimeout(() => {
          const focused = document.activeElement === search;
          const { value, selectionStart, selectionEnd } = search;
          render();
          if (focused) {
            const next = $("#adSearch");
            next.value = value;
            next.focus({ preventScroll: true });
            next.setSelectionRange(selectionStart, selectionEnd);
          }
        }, 250);
      };
      // 한글 조합 중에는 입력창을 교체하지 않는다.
      search.oncompositionstart = () => clearTimeout(searchTimer);
      search.oncompositionend = queueSearch;
      search.oninput = (e) => { if (!e.isComposing) queueSearch(); };
      $("#adPrev").onclick = () => { if (st.page > 1) { st.page--; render(); root.scrollIntoView({ behavior: "smooth", block: "start" }); } };
      $("#adNext").onclick = () => { if (st.page < totalPages) { st.page++; render(); root.scrollIntoView({ behavior: "smooth", block: "start" }); } };

      root.querySelectorAll("[data-dept]").forEach((b) => (b.onclick = () => openDept(b.dataset.dept)));
      root.querySelectorAll("[data-cmp]").forEach((cb) => (cb.onchange = () => {
        const id = cb.dataset.cmp;
        if (cb.checked) {
          if (!st.compare.includes(id)) {
            if (st.compare.length >= 4) { cb.checked = false; window.SITE.toast("최대 4개 학과까지 비교할 수 있다"); return; }
            st.compare.push(id);
          }
        } else {
          st.compare = st.compare.filter((x) => x !== id);
        }
        render();
      }));
      const clr = $("#cmpClear");
      if (clr) clr.onclick = () => { st.compare = []; render(); };
      root.querySelectorAll("[data-rm]").forEach((b) => (b.onclick = () => { st.compare = st.compare.filter((x) => x !== b.dataset.rm); render(); }));
    }

    render();

    const handleHash = () => {
      if (location.hash.startsWith("#dept/")) {
        openDept(decodeURIComponent(location.hash.slice(6)), false);
      }
    };
    addEventListener("hashchange", handleHash);
    handleHash();
  }

  window.ADMISSION_EXPLORER = { init };
})();

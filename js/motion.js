/* 절제된 모션: CSS 애니메이션 + IntersectionObserver. 외부 라이브러리 없음.
   모션 줄이기 설정이면 움직임은 끄고, 집결 시각화는 완성된 정지 화면으로 보여 준다. */
(function () {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const still = reduce || !("IntersectionObserver" in window);
  if (!still) document.documentElement.classList.add("m");

  // 화면에 들어오면 한 번 나타난다
  const io = !still && new IntersectionObserver((es) => es.forEach((e) => {
    if (!e.isIntersecting) return;
    e.target.classList.add("in");
    io.unobserve(e.target);
  }), { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
  const reveal = (sel, step) => document.querySelectorAll(sel).forEach((el, i) => {
    if (el.classList.contains("rv")) return;
    el.classList.add("rv");
    el.style.setProperty("--d", ((i % 4) * step) + "ms");
    io.observe(el);
  });

  // 역사 연대기: 스크롤에 따라 세로선이 자란다
  function chronLine() {
    const c = document.querySelector(".chron"); if (!c) return;
    c.classList.add("grow");
    let tick = false;
    const upd = () => {
      tick = false;
      const r = c.getBoundingClientRect(), vh = window.innerHeight;
      const p = Math.min(1, Math.max(0, (vh * 0.75 - r.top) / r.height));
      c.style.setProperty("--p", p.toFixed(4));
    };
    addEventListener("scroll", () => { if (!tick) { tick = true; requestAnimationFrame(upd); } }, { passive: true });
    addEventListener("resize", upd, { passive: true });
    upd();
  }

  // 학생총회 숫자: 실제 출석 인원(2,151명)을 점으로. 정족수 2,000명까지는 크림슨, 넘은 151명은 금색.
  function gather() {
    const host = document.getElementById("homeNums"); if (!host || host.querySelector(".gather")) return;
    const A = window.SITE && SITE.D.assembly; if (!A) return;
    const get = (id) => (A.keyNumbers.find((k) => k.id === id) || {}).value;
    const N = get("present"), Q = get("quorum");
    if (!N || !Q) return;
    const box = document.createElement("figure");
    box.className = "gather";
    box.innerHTML = `<canvas aria-hidden="true"></canvas><figcaption><span class="g-q"><i></i>정족수 <b>${Q.toLocaleString("ko-KR")}</b>명</span><span class="g-n"><i></i>개의 출석 <b>${N.toLocaleString("ko-KR")}</b>명 <small>18일 01:04</small></span></figcaption>`;
    box.setAttribute("role", "img");
    box.setAttribute("aria-label", `점 하나가 학생 한 명. 개의 선언 때 출석 ${N}명, 정족수 ${Q}명.`);
    host.prepend(box);
    let done = false;
    const cv = box.querySelector("canvas"), ctx = cv.getContext("2d");
    let W, H, cols, cell, pts, dpr;
    const layout = () => {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      W = box.clientWidth;
      cols = W < 520 ? 54 : W < 900 ? 86 : 120;
      cell = W / cols;
      const rows = Math.ceil(N / cols);
      H = Math.ceil(rows * cell);
      cv.width = W * dpr; cv.height = H * dpr; cv.style.height = H + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
      pts = Array.from({ length: N }, (_, i) => {
        const tx = (i % cols + 0.5) * cell, ty = (Math.floor(i / cols) + 0.5) * cell;
        return { tx, ty, sx: rnd() * W, sy: H + rnd() * H * 0.6 - H * 0.3 + (rnd() - 0.5) * H, delay: rnd() * 0.55 + (i / N) * 0.25 };
      });
    };
    const draw = (t) => {
      ctx.clearRect(0, 0, W, H);
      const r = Math.max(1.1, cell * 0.32);
      for (let i = 0; i < N; i++) {
        const p = pts[i];
        let k = Math.min(1, Math.max(0, (t - p.delay) / 0.45));
        k = 1 - Math.pow(1 - k, 3);
        const x = p.sx + (p.tx - p.sx) * k, y = p.sy + (p.ty - p.sy) * k;
        ctx.globalAlpha = 0.25 + 0.75 * k;
        ctx.fillStyle = i < Q ? "#e0485a" : "#e3b35c";
        ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill();
      }
      ctx.globalAlpha = 1;
    };
    layout(); draw(still ? 2 : 0);
    if (still) { done = true; box.classList.add("done"); }
    const run = () => {
      const t0 = performance.now(), dur = 2600;
      const f = (now) => { const t = Math.min(1.25, (now - t0) / dur * 1.25); draw(t); if (t < 1.25) requestAnimationFrame(f); else { done = true; box.classList.add("done"); } };
      requestAnimationFrame(f);
    };
    if (!still) { const o = new IntersectionObserver((es) => { if (es[0].isIntersecting) { o.disconnect(); run(); } }, { threshold: 0.3 }); o.observe(box); }
    let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { layout(); draw(done ? 2 : 0); }, 150); }, { passive: true });
  }

  // 숫자 카운트업: 화면에 들어오면 0에서 올라가 원래 표기(쉼표·소수점 그대로)에서 멈춘다
  function countUp() {
    const els = [...document.querySelectorAll(".nums .num .v")].map((v) => {
      const n = [...v.childNodes].find((x) => x.nodeType === 3 && x.textContent.trim());
      if (!n || !/^[\d,]+(\.\d+)?$/.test(n.textContent.trim())) return null;
      const orig = n.textContent, s = orig.trim(), dec = (s.split(".")[1] || "").length, target = parseFloat(s.replace(/,/g, ""));
      const fmt = (x) => x.toLocaleString("ko-KR", { minimumFractionDigits: dec, maximumFractionDigits: dec });
      n.textContent = fmt(0);
      return { v, n, orig, target, fmt };
    }).filter(Boolean);
    const o = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting) return; o.unobserve(e.target);
      const it = els.find((x) => x.v === e.target), t0 = performance.now(), dur = 1600;
      const f = (now) => { const k = Math.min(1, (now - t0) / dur), ease = 1 - Math.pow(1 - k, 3);
        if (k < 1) { it.n.textContent = it.fmt(it.target * ease); requestAnimationFrame(f); } else it.n.textContent = it.orig; };
      requestAnimationFrame(f);
    }), { threshold: 0.4 });
    els.forEach((x) => o.observe(x.v));
  }

  document.addEventListener("site:ready", () => {
    gather();
    if (still) return;
    countUp();
    reveal(".nums .num", 110);
    reveal(".vgrid .vcard", 120);
    reveal(".clips .clip, .scenes > *, .cats .cat", 100);
    reveal(".chron .ev, .chron .era-head", 60);
    chronLine();
  });
})();

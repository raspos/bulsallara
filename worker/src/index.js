// 안암광장 게시판 API — Cloudflare Worker + D1
// 환경 변수: DB(D1 바인딩), ADMIN_TOKEN(운영자 토큰, secret), IP_SALT(secret), ALLOWED_ORIGIN(예: https://ku.databrew.co.kr)
const CATS = ["후배들에게", "나의 고대", "학생총회에 대한 생각", "교우 소식", "입시·진로 이야기", "자유게시판"];
const RESERVED = /(운영자|관리자|admin|moderator|총학생회|총학|중앙비대위|비대위|교우회|고려대학교|고려대\s*공식|KUTV|교육TV|입학처|총장)/i;
const PII = [
  { re: /01[016789][-\s.]?\d{3,4}[-\s.]?\d{4}/, msg: "전화번호로 보이는 내용이 있다" },
  { re: /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/, msg: "이메일 주소로 보이는 내용이 있다" },
  { re: /\d{6}[-\s]?[1-4]\d{6}/, msg: "주민등록번호로 보이는 내용이 있다" },
  { re: /\d{2,6}-\d{2,6}-\d{4,8}/, msg: "계좌번호로 보이는 내용이 있다" },
];
const LIMITS = { post: [3, 600, 20, 86400], comment: [6, 300, 100, 86400], like: [60, 3600], report: [10, 3600] };

const json = (d, s = 200, h = {}) => new Response(JSON.stringify(d), { status: s, headers: { "Content-Type": "application/json; charset=utf-8", ...h } });
const now = () => new Date().toISOString();
const rid = () => crypto.randomUUID().replace(/-/g, "").slice(0, 12);
const clean = (s, max) => String(s ?? "").replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u200B-\u200F\u202A-\u202E]/g, "").trim().slice(0, max);
class E extends Error { constructor(m, s = 400) { super(m); this.status = s; } }

async function sha(s) { const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)); return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join(""); }
async function pbkdf2(pw, salt) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(pw), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: new TextEncoder().encode(salt), iterations: 100000 }, key, 256);
  return [...new Uint8Array(bits)].map((x) => x.toString(16).padStart(2, "0")).join("");
}
async function hashPw(pw) { const salt = rid() + rid(); return salt + "$" + (await pbkdf2(pw, salt)); }
async function checkPw(pw, stored) {
  const [salt, h] = String(stored).split("$"); const x = await pbkdf2(String(pw || ""), salt);
  let d = x.length ^ h.length; for (let i = 0; i < Math.min(x.length, h.length); i++) d |= x.charCodeAt(i) ^ h.charCodeAt(i); return d === 0;
}
async function ipHash(req, env) { const ip = req.headers.get("CF-Connecting-IP") || "0"; return sha(ip + "|" + (env.IP_SALT || "salt") + "|" + new Date().toISOString().slice(0, 10)); }

async function rate(env, ip, action) {
  const rules = LIMITS[action]; const t = Math.floor(Date.now() / 1000);
  for (let i = 0; i < rules.length; i += 2) {
    const [n, win] = [rules[i], rules[i + 1]];
    const r = await env.DB.prepare("SELECT COUNT(*) c FROM rate WHERE ip_hash=? AND action=? AND ts>?").bind(ip, action, t - win).first();
    if (r.c >= n) throw new E("잠시 뒤에 다시 시도해 주세요(도배 방지)", 429);
  }
  await env.DB.prepare("INSERT INTO rate(ip_hash,action,ts) VALUES(?,?,?)").bind(ip, action, t).run();
  if (Math.random() < 0.02) await env.DB.prepare("DELETE FROM rate WHERE ts<?").bind(t - 86400 * 2).run();
}
function checkText(...xs) { for (const x of xs) for (const p of PII) if (p.re.test(x)) throw new E(p.msg + ". 개인정보는 올릴 수 없다."); }
function checkNick(n) {
  if (!n) throw new E("닉네임을 입력해 주세요");
  if (RESERVED.test(n.replace(/\s/g, ""))) throw new E("공식 기구나 운영자로 오해될 수 있는 닉네임은 쓸 수 없다");
}
const pub = (p) => ({ id: p.id, cat: p.cat, title: p.title, nick: p.nick, year: p.year, dept: p.dept, likes: p.likes, comments: p.comments, created_at: p.created_at, updated_at: p.updated_at });

async function body(req) { try { return await req.json(); } catch { throw new E("잘못된 요청"); } }

async function handle(req, env) {
  const url = new URL(req.url), path = url.pathname, m = req.method;
  let g;

  if (path === "/api/highlights" && m === "GET") {
    const latest = await env.DB.prepare("SELECT * FROM posts WHERE hidden=0 ORDER BY created_at DESC LIMIT 5").all();
    const top = await env.DB.prepare("SELECT * FROM posts WHERE hidden=0 AND likes>0 ORDER BY likes DESC, created_at DESC LIMIT 5").all();
    return json({ latest: latest.results.map(pub), top: top.results.map(pub) }, 200, { "Cache-Control": "public, max-age=30" });
  }

  if (path === "/api/posts" && m === "GET") {
    const where = ["hidden=0"], args = [];
    const cat = url.searchParams.get("cat"); if (cat) { where.push("cat=?"); args.push(cat); }
    const year = url.searchParams.get("year"); if (year) { where.push("year=?"); args.push(year); }
    const q = clean(url.searchParams.get("q"), 40); if (q) { where.push("(title LIKE ? OR body LIKE ? OR nick LIKE ?)"); args.push(`%${q}%`, `%${q}%`, `%${q}%`); }
    const sort = url.searchParams.get("sort") === "likes" ? "likes DESC, created_at DESC" : "created_at DESC";
    const off = Math.max(0, parseInt(url.searchParams.get("cursor") || "0", 10) || 0);
    const r = await env.DB.prepare(`SELECT * FROM posts WHERE ${where.join(" AND ")} ORDER BY ${sort} LIMIT 21 OFFSET ?`).bind(...args, off).all();
    const rows = r.results;
    return json({ posts: rows.slice(0, 20).map((p) => ({ ...pub(p), excerpt: p.body.slice(0, 90) })), next: rows.length > 20 ? String(off + 20) : null });
  }

  if (path === "/api/posts" && m === "POST") {
    const d = await body(req); if (d.website) throw new E("잘못된 요청");
    const ip = await ipHash(req, env); await rate(env, ip, "post");
    const cat = clean(d.cat, 20), title = clean(d.title, 80), text = clean(d.body, 5000), nick = clean(d.nick, 20), year = clean(d.year, 10), dept = clean(d.dept, 30), pw = String(d.password || "");
    if (!CATS.includes(cat)) throw new E("분류를 골라 주세요");
    if (!title || !text) throw new E("제목과 내용을 입력해 주세요");
    if (pw.length < 4) throw new E("비밀번호는 4자 이상");
    if (year && !/^\d{2}$/.test(year)) throw new E("학번은 두 자리 숫자");
    checkNick(nick); checkText(title, text, nick, dept);
    const id = rid();
    await env.DB.prepare("INSERT INTO posts(id,cat,title,body,nick,year,dept,pw_hash,ip_hash,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)")
      .bind(id, cat, title, text, nick, year || null, dept || null, await hashPw(pw), ip, now()).run();
    return json({ id }, 201);
  }

  if ((g = path.match(/^\/api\/posts\/([a-z0-9]{6,20})$/))) {
    const id = g[1];
    const p = await env.DB.prepare("SELECT * FROM posts WHERE id=?").bind(id).first();
    if (!p || p.hidden) throw new E("글을 찾을 수 없다", 404);
    if (m === "GET") {
      const c = await env.DB.prepare("SELECT id,nick,body,created_at FROM comments WHERE post_id=? AND hidden=0 ORDER BY created_at").bind(id).all();
      return json({ ...pub(p), body: p.body, comments: c.results });
    }
    const d = await body(req);
    if (!(await checkPw(d.password, p.pw_hash))) throw new E("비밀번호가 맞지 않다", 403);
    if (m === "PUT") {
      const title = clean(d.title, 80), text = clean(d.body, 5000);
      if (!title || !text) throw new E("제목과 내용을 입력해 주세요");
      checkText(title, text);
      await env.DB.prepare("UPDATE posts SET title=?, body=?, updated_at=? WHERE id=?").bind(title, text, now(), id).run();
      return json({ ok: true });
    }
    if (m === "DELETE") {
      await env.DB.batch([env.DB.prepare("DELETE FROM comments WHERE post_id=?").bind(id), env.DB.prepare("DELETE FROM likes WHERE post_id=?").bind(id), env.DB.prepare("DELETE FROM posts WHERE id=?").bind(id)]);
      return json({ ok: true });
    }
  }

  if ((g = path.match(/^\/api\/posts\/([a-z0-9]{6,20})\/like$/)) && m === "POST") {
    const ip = await ipHash(req, env); await rate(env, ip, "like");
    const r = await env.DB.prepare("INSERT OR IGNORE INTO likes(post_id,ip_hash) VALUES(?,?)").bind(g[1], ip).run();
    if (r.meta.changes) await env.DB.prepare("UPDATE posts SET likes=likes+1 WHERE id=?").bind(g[1]).run();
    const p = await env.DB.prepare("SELECT likes FROM posts WHERE id=?").bind(g[1]).first();
    if (!p) throw new E("글을 찾을 수 없다", 404);
    return json({ likes: p.likes, already: !r.meta.changes });
  }

  if ((g = path.match(/^\/api\/posts\/([a-z0-9]{6,20})\/comments$/)) && m === "POST") {
    const d = await body(req); if (d.website) throw new E("잘못된 요청");
    const ip = await ipHash(req, env); await rate(env, ip, "comment");
    const p = await env.DB.prepare("SELECT id FROM posts WHERE id=? AND hidden=0").bind(g[1]).first(); if (!p) throw new E("글을 찾을 수 없다", 404);
    const nick = clean(d.nick, 20), text = clean(d.body, 1000), pw = String(d.password || "");
    if (!text) throw new E("댓글을 입력해 주세요"); if (pw.length < 4) throw new E("비밀번호는 4자 이상");
    checkNick(nick); checkText(nick, text);
    const id = rid();
    await env.DB.batch([
      env.DB.prepare("INSERT INTO comments(id,post_id,nick,body,pw_hash,ip_hash,created_at) VALUES(?,?,?,?,?,?,?)").bind(id, g[1], nick, text, await hashPw(pw), ip, now()),
      env.DB.prepare("UPDATE posts SET comments=comments+1 WHERE id=?").bind(g[1]),
    ]);
    return json({ id }, 201);
  }

  if ((g = path.match(/^\/api\/comments\/([a-z0-9]{6,20})$/)) && m === "DELETE") {
    const d = await body(req);
    const c = await env.DB.prepare("SELECT * FROM comments WHERE id=?").bind(g[1]).first(); if (!c) throw new E("댓글을 찾을 수 없다", 404);
    if (!(await checkPw(d.password, c.pw_hash))) throw new E("비밀번호가 맞지 않다", 403);
    await env.DB.batch([env.DB.prepare("DELETE FROM comments WHERE id=?").bind(g[1]), env.DB.prepare("UPDATE posts SET comments=MAX(comments-1,0) WHERE id=?").bind(c.post_id)]);
    return json({ ok: true });
  }

  if (path === "/api/report" && m === "POST") {
    const d = await body(req); const ip = await ipHash(req, env); await rate(env, ip, "report");
    const type = d.type === "comment" ? "comment" : "post", id = clean(d.id, 20), reason = clean(d.reason, 300);
    if (!id || !reason) throw new E("신고 사유를 입력해 주세요");
    const table = type === "post" ? "posts" : "comments";
    const target = await env.DB.prepare(`SELECT id FROM ${table} WHERE id=?`).bind(id).first();
    if (!target) throw new E("대상을 찾을 수 없다", 404);
    const dup = await env.DB.prepare("SELECT 1 FROM reports WHERE type=? AND target_id=? AND ip_hash=?").bind(type, id, ip).first();
    if (dup) return json({ ok: true, already: true });
    await env.DB.batch([
      env.DB.prepare("INSERT INTO reports(type,target_id,reason,ip_hash,created_at) VALUES(?,?,?,?,?)").bind(type, id, reason, ip, now()),
      env.DB.prepare(`UPDATE ${table} SET reports=reports+1, hidden=CASE WHEN reports+1>=5 THEN 1 ELSE hidden END WHERE id=?`).bind(id),
    ]);
    return json({ ok: true });
  }

  // ---- 운영자 ----
  if (path.startsWith("/api/admin/")) {
    const tok = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/, "");
    if (!env.ADMIN_TOKEN || tok.length < 16 || (await sha(tok)) !== (await sha(env.ADMIN_TOKEN))) throw new E("권한 없음", 401);
    if (path === "/api/admin/reports" && m === "GET") {
      const r = await env.DB.prepare(`SELECT r.*, COALESCE(p.title, c.body) AS content, COALESCE(p.nick, c.nick) AS nick, COALESCE(p.hidden, c.hidden) AS hidden
        FROM reports r LEFT JOIN posts p ON r.type='post' AND p.id=r.target_id LEFT JOIN comments c ON r.type='comment' AND c.id=r.target_id
        WHERE r.resolved=0 ORDER BY r.created_at DESC LIMIT 200`).all();
      return json({ reports: r.results });
    }
    if (path === "/api/admin/recent" && m === "GET") {
      const r = await env.DB.prepare("SELECT id,cat,title,nick,year,dept,likes,comments,reports,hidden,created_at FROM posts ORDER BY created_at DESC LIMIT 100").all();
      return json({ posts: r.results });
    }
    if (path === "/api/admin/moderate" && m === "POST") {
      const d = await body(req); const table = d.type === "comment" ? "comments" : "posts";
      if (d.action === "hide" || d.action === "show") await env.DB.prepare(`UPDATE ${table} SET hidden=? WHERE id=?`).bind(d.action === "hide" ? 1 : 0, d.id).run();
      else if (d.action === "delete") {
        if (table === "posts") await env.DB.batch([env.DB.prepare("DELETE FROM comments WHERE post_id=?").bind(d.id), env.DB.prepare("DELETE FROM likes WHERE post_id=?").bind(d.id), env.DB.prepare("DELETE FROM posts WHERE id=?").bind(d.id)]);
        else {
          const c = await env.DB.prepare("SELECT post_id FROM comments WHERE id=?").bind(d.id).first();
          await env.DB.prepare("DELETE FROM comments WHERE id=?").bind(d.id).run();
          if (c) await env.DB.prepare("UPDATE posts SET comments=MAX(comments-1,0) WHERE id=?").bind(c.post_id).run();
        }
      } else throw new E("알 수 없는 작업");
      if (d.resolve) await env.DB.prepare("UPDATE reports SET resolved=1 WHERE type=? AND target_id=?").bind(d.type === "comment" ? "comment" : "post", d.id).run();
      return json({ ok: true });
    }
  }
  throw new E("없는 주소", 404);
}

export default {
  async fetch(req, env) {
    const origin = req.headers.get("Origin") || "";
    const allowed = (env.ALLOWED_ORIGIN || "").split(",").map((s) => s.trim()).filter(Boolean);
    const cors = { "Access-Control-Allow-Origin": allowed.includes(origin) ? origin : allowed[0] || "*", "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS", "Access-Control-Allow-Headers": "Content-Type,Authorization", Vary: "Origin" };
    if (req.method === "OPTIONS") return new Response(null, { headers: cors });
    try {
      const r = await handle(req, env);
      Object.entries(cors).forEach(([k, v]) => r.headers.set(k, v));
      return r;
    } catch (e) {
      return json({ error: e instanceof E ? e.message : "서버 오류" }, e.status || 500, cors);
    }
  },
};

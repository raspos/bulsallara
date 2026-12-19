-- 안암광장 게시판 D1 스키마
CREATE TABLE IF NOT EXISTS posts (
  id TEXT PRIMARY KEY,
  cat TEXT NOT NULL,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  nick TEXT NOT NULL,
  year TEXT,                -- 학번 두 자리(선택)
  dept TEXT,                -- 학과(선택)
  pw_hash TEXT NOT NULL,    -- PBKDF2-SHA256, 'salt$hash'
  ip_hash TEXT NOT NULL,    -- 날마다 바뀌는 솔트로 해시한 접속 주소(도배 방지용, 원본 IP 저장 안 함)
  likes INTEGER NOT NULL DEFAULT 0,
  comments INTEGER NOT NULL DEFAULT 0,
  reports INTEGER NOT NULL DEFAULT 0,
  hidden INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT
);
CREATE INDEX IF NOT EXISTS posts_latest ON posts(hidden, created_at DESC);
CREATE INDEX IF NOT EXISTS posts_likes ON posts(hidden, likes DESC, created_at DESC);
CREATE INDEX IF NOT EXISTS posts_cat ON posts(cat, hidden, created_at DESC);

CREATE TABLE IF NOT EXISTS comments (
  id TEXT PRIMARY KEY,
  post_id TEXT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  nick TEXT NOT NULL,
  body TEXT NOT NULL,
  pw_hash TEXT NOT NULL,
  ip_hash TEXT NOT NULL,
  reports INTEGER NOT NULL DEFAULT 0,
  hidden INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS comments_post ON comments(post_id, created_at);

CREATE TABLE IF NOT EXISTS likes (
  post_id TEXT NOT NULL,
  ip_hash TEXT NOT NULL,
  PRIMARY KEY (post_id, ip_hash)
);

CREATE TABLE IF NOT EXISTS reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  type TEXT NOT NULL,       -- post | comment
  target_id TEXT NOT NULL,
  reason TEXT NOT NULL,
  ip_hash TEXT NOT NULL,
  resolved INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rate (
  ip_hash TEXT NOT NULL,
  action TEXT NOT NULL,
  ts INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS rate_idx ON rate(ip_hash, action, ts);

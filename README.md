# 압제를 불살라라 — 한 졸업생이 고려대학교에 바치는 헌사

고려대학교 졸업생의 비공식·비영리 헌정 사이트입니다. 2026년 12월 17~18일 학생총회를 중심으로 만들었습니다.
1차 제작일은 2026-12-19이고, 아직 로컬에만 있습니다(배포 전).

## 구조
- `index.html`(메인)과 `assembly` `voices` `history` `today` `admission` `board` `support` `about` 페이지. 공통 틀은 `js/site.js`, 페이지별 화면은 `js/pages.js`, 디자인은 `css/style.css`. 발언 카드는 `data/clips.json`, 장면은 `data/scenes.json`, 최신 소식은 `data/news.json`.
- `data/`: 콘텐츠와 출처를 분리해 관리합니다.
  - `assembly.json`: 핵심 숫자·표결·시간대 기록
  - `videos.json`: KUTV 영상
  - `voices.json`: 발언
  - `history.json`: 연혁·과거 학생총회
  - `rankings.json`: 대학평가
  - `admissions.json`: 입시
  - `support.json`: 교우회비·발전기금
  - `tasks.json`: 수집 과제
  - `sources.json`: 출처 목록
- 콘텐츠를 추가할 때는 JSON에 항목을 넣으면 목록과 상세(`#/video/ID`, `#/voice/ID`, `#/post/ID`)가 함께 갱신됩니다.
- `js/board.js`와 `worker/`: 안암광장 게시판입니다(Cloudflare Worker + D1). `js/config.js`의 `apiBase`가 비어 있으면 '서버 연결 전' 화면이 나옵니다.
- `admin.html`: 게시판 운영자 페이지입니다. 신고 처리, 숨기기·삭제를 합니다.
- `research/`: 수집 원자료입니다. 유튜브 메타데이터와 중앙일보 원문 HTML이 들어 있습니다.

## 로컬 실행
```
python -m http.server 8765 --bind 127.0.0.1
```
파일로 직접 열면 JSON을 읽지 못해 화면이 나오지 않습니다.

## 게시판 배포(승인 뒤)
```
cd worker
wrangler d1 create bulsallara-board         # 결과의 database_id 를 wrangler.toml 에 넣기
wrangler d1 execute bulsallara-board --remote --file=schema.sql
wrangler secret put ADMIN_TOKEN
wrangler secret put IP_SALT
wrangler deploy
```
배포한 Worker 주소는 `js/config.js`의 `apiBase`에 넣습니다.

## 원칙
- 확인하지 못한 수치는 넣지 않고 `data/tasks.json`에 남깁니다.
- KUTV 영상은 유튜브 플레이어로만 재생하고, 출처를 화면에 표기합니다.
- 발언자는 학과·학번까지만 적습니다.

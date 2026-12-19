# 「압제를 불살라라」 1차 공개 절차

아래 단계는 **사용자 승인 후** 실행한다. 여기 적힌 명령은 아직 하나도 실행하지 않았다.

## 1. 사이트 (GitHub Pages)
1. 새 저장소 `raspos/bulsallara` 를 만든다. `research/`, `worker/node_modules`, `.wrangler/`, `.dev.vars` 는 `.gitignore` 로 제외돼 있다.
2. main 브랜치 루트를 Pages 원본으로 지정한다. 루트의 `CNAME` 에 `ku.databrew.co.kr` 가 들어 있다.
3. DNS: Cloudflare 에 `ku` CNAME → `raspos.github.io` (프록시 끔, DNS only). 기존 레코드는 지우지 않는다.
   도메인 관리 스크립트를 쓰려면 `databrew-control/registry/domains.json` 에 항목을 추가한 뒤 `domains.py apply` 를 실행한다(이 프로젝트 밖 파일이라 이번에는 손대지 않았다).
4. 인증서가 나온 뒤 Pages 에서 HTTPS 강제를 켠다.

## 2. 게시판 (Cloudflare Worker + D1)
`worker/` 폴더에서 실행한다.
```
npx wrangler d1 create bulsallara-board        # 출력된 database_id 를 wrangler.toml 에 넣는다
npx wrangler d1 execute bulsallara-board --remote --file schema.sql
npx wrangler secret put ADMIN_TOKEN            # 32자 이상 무작위 문자열. 파일·채팅에 남기지 않는다
npx wrangler secret put IP_SALT                # 무작위 문자열
npx wrangler deploy
```
- 운영 CORS 는 `https://ku.databrew.co.kr` 하나만 허용한다(`wrangler.toml`). 로컬 시험용 주소는 `.dev.vars` 에만 있다.
- 배포된 Worker 주소를 `js/config.js` 의 `apiBase` 에 넣는다. 비워 두면 게시판은 "준비 중"으로 표시된다.
- 운영자 페이지 `admin.html` 은 검색 제외(noindex·robots)이고, 토큰은 입력창에만 쓰며 저장하지 않는다.

## 3. 공개 직후 확인
- 메인·102개의 목소리·역사·안암광장 화면이 열리는지
- 안암광장에 글 1건을 쓰고 운영자 화면에서 삭제
- 카카오톡·X 에 주소를 붙여 공유 이미지(assets/og.jpg)가 뜨는지

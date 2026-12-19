# CHECKPOINT — 「압제를 불살라라」 2.0 STEP 1

최종 갱신: 2026-12-19

## 1. 완료 작업
- **기존 현황 및 1.1 배포 대조**:
  - 운영 사이트(`https://ku.databrew.co.kr/`) 16개 주요 파일이 로컬 `main`(`dc22f13`)과 LF 기준 100% 일치 확인 (1.1 모션 개선은 이미 운영 배포 완료 → 중복 배포 방지).
  - 운영 게시판 API(`https://bulsallara-board.raspos.workers.dev/api/posts`) 정상 응답 및 실제 게시글 1건(`30ebea7b05b7`, "나의 사랑, 나의 고대") 보존 확인.
  - 데이터 사용 맵 정리: 실제 사용 12개(`assembly`, `voices102`, `chronicle`, `history`, `scenes`, `videos`, `rankings`, `admissions`, `news`, `support`, `tasks`, `sources`) + 미사용 레거시 2개(`clips.json`, `voices.json`, 삭제 않고 유지).
- **백업 및 브랜치**:
  - Git 주석 태그 `backup/v1.1-pre-2.0` (`dc22f13`) 생성.
  - 로컬 번들 백업 `research/backup_v1.1_dc22f13.bundle` 생성.
  - 개발 브랜치 `feat/2.0-step1` 생성.
- **디자인 보존 원칙 준수**:
  - 사용자 지시("디자인은 웬만하면 손 안댔으면 좋겠어") 반영 → **`css/style.css` 0줄 변경**.
  - 신규 데이터 페이지(`admission.html`, `koyonjeon.html`)에만 최소 scoped `css/datahub.css` 추가.
- **2.0 STEP 1 A. 고려대학교 입시 탐색기 구축**:
  - `scripts/collect_admissions.py` → `data/admissions_explorer.json` 생성.
  - 서울캠퍼스 75개 / 세종캠퍼스 47개(총 122개 모집단위), 2022~2027학년도 공식 최종경쟁률(`ratio.uwayapply.com`) **3,881건** 레코드(모집·지원·경쟁률) 및 거시 추이 22건 파싱 완료.
  - 서울·세종 2028학년도 대입전형 시행계획 PDF 원문 파싱 완료(수능 최저 변경표, 2028 주요 변경사항 반영).
  - `js/admissions-explorer.js` + `admission.html` 구현: 캠퍼스 분리 전환, 학년도/시기/전형/단과대 필터, 검색, URL 동기화, SVG 추이 차트, 최대 4개 학과 비교, 학과 상세 공유 URL(`#dept/<id>`), 2028 변경표, 등록금/장학금/기숙사 공식 링크, 기존 초등~고3 학부모 가이드(`#roadmap`) 완전 보존.
- **2.0 STEP 1 B. 고연전 데이터베이스 구축**:
  - `scripts/collect_koyonjeon.py` → `data/koyonjeon.json` 생성.
  - 정기전 **1965~2026년 62개년 전수** + 비정기전(1946~1964) 20건 완전 분리.
  - 원자료(`regular[]`) 기반 자동 계산 통산 전적: **22승 11무 20패**(개최 54회[무효 1: 2019년 태풍 2종목 취소] / 미개최 8회), 1965~2025 **21승 11무 20패**(고려대 공식 보도 일치). 종목별 전적(1965~2026): 야구 28-6-19, 농구 26-5-23(1986년 경기 중단 공식 무승부 반영), 아이스하키 18-9-26, 럭비 23-3-25, 축구 21-12-20. 최다 연승/연패(동률 횟수 포함), 시대별 추이 자동 계산. 2014년 사상 최초 5전 전승(5승 0패) 정정 완료.
  - `koyonjeon.html` + `js/koyonjeon.js` 구현: 연도×5종목 승패 히트맵(고려 크림슨/연세 블루/무 회색/미개최 사선/미확인 점선 + 텍스트·기호), 셀/연도 클릭 상세(`#year/<YYYY>`, `#match/<YYYY>-<sport>`), SPORTS KU 유튜브 임베드(2024·2026), Photo KU(2011~2019)·고대신문·고려대 2025 공식 보도 링크 허브, 명승부·역사·비정기전 분리.
- **2.0 STEP 1 C. 102개의 목소리 보완**:
  - 전 카드에 `group`(`floor`/`interview`/`scene`) 및 `verification`(`quoteBasis`/`timecodeVerified`/`audioVerified`) 부여.
  - 검증된 신규 영상 2건 추가: 조선일보 개별 자유발언(`sX0d6-qKy14`, KUTV 출처), KBS 바이오공학부 인터뷰(`Z9zHqYkyPcM`).
  - 최신 자동 집계: 총 25카드 = **실제 총회 발언 18건(영상 확보 16건)** + 총회 이후 인터뷰 6건(영상 1건) + 현장 장면 1건.
- **D.1~D.5 기존 오류 수정 및 검증**:
  - D.1: `history.json` 2016년 학생총회 안건 수 3개 → **4개 안건 가결**(고대신문 `idxno=23701` 대조: 1안 1,816 / 2안 1,892 / 3안 2,054 / 4안 가결).
  - D.2: `history.json` 2011년 학생총회 일자 미확인 → **2011년 3월 31일**(개의 1,555명/정족수 1,519명, `chronicle.json`과 일치).
  - D.3: `index.html` 학생총회 섹션에 안건·배경 요약 및 `<details class="fold">` 추가.
  - D.4: 모든 `voices102.json` 카드에 `quoteBasis`/`timecodeVerified`/`audioVerified` 투명 기록(자동 자막은 인용 근거로 미사용).
  - D.5: 역사 기록사진 5건 Wikimedia Commons API 라이선스 확인 완료(아래 표 참조).
- **2026-12-19 5개 신문 1면 가판대 아카이브 추가 (`index.html`, `assembly.html`)**:
  - `scripts/split_frontpages.py`: 원본 1면 모음(`1024×716`)에서 리사이즈·AI 복원·보정 없이 `PIL.Image.crop()`(`quality=95, subsampling=0`)으로 5개 지면 분리 저장:
    - `assets/frontpages/kmib-20261219.jpg` (`327×312`, 국민일보)
    - `assets/frontpages/donga-20261219.jpg` (`336×335`, 동아일보)
    - `assets/frontpages/chosun-20261219.jpg` (`335×335`, 조선일보)
    - `assets/frontpages/joongang-sunday-20261219.jpg` (`336×334`, 중앙SUNDAY)
    - `assets/frontpages/hankookilbo-20261219.jpg` (`314×312`, 한국일보)
  - `data/frontpages.json` + `data/sources.json`: 5개 언론사 검증된 직접 원문 URL(HTTP 200) 연결(한국일보 고대 학생총회 별도 기사 포함) 및 연합뉴스 조간 톱뉴스 출처 기록.
  - `css/frontpages.css` + `js/frontpages.js`: `css/style.css` **0줄 변경** 원칙 유지. PC(`>=900px`) 5열 가판대, 모바일(`<900px`) 가로 스와이프(`scroll-snap-type: x mandatory`), 클릭 시 기존 `#detail` 모달 확대 보기(`맞춤 1×` / `1.6×` / `2.2×`, 이전/다음 신문 이동, 딥링크 `#/paper/<id>`, ESC 닫기).
  - **재게시 허락 게이트 적용**: 5개 언론사 모두 `permissionCleared: false` (`재게시 허락 확인 대기`). 로컬 미리보기(`localhost` / `127.0.0.1` / `file:`)에서만 분리 이미지를 표시하며, 공개 도메인(또는 `?publicPreview=1`)에서는 허락 확인 전까지 지면 `<img>` 대신 제목·원문 링크 안내 카드로 대체.
  - 메인 배치 순서 준수: **포스터 → 학생총회 숫자(`#homeNums`) → 신문 1면(`#homeFrontpages`) → 102개의 목소리(`#homeClips`)**. `assembly.html`에도 동일한 `#aFrontpages` 섹션 추가.

### D.5 역사 기록사진 Wikimedia Commons API 검수 결과
| ID | 연도 | HTTP | 저장 라이선스 | Wikimedia 라이선스 | 저작자 |
|---|---|---|---|---|---|
| `ku-history-06` | 1934 | 200 | CC BY-SA 3.0 | CC BY-SA 3.0 | Ksiom |
| `ku-history-12` | 1964 | 200 | 공공누리 제1유형 | KOGL Type 1 | 한국정책방송원(KTV) |
| `ku-history-15` | 1971 | 200 | 공공누리 제0유형(자유이용) | N/A (공유마당 출처) | 셀수스협동조합 |
| `ku-history-31` | 2006 | 200 | CC BY-SA 3.0 | CC BY-SA 3.0 | Mineralsab |
| `ku-history-33` | 2013 | 429(요청제한) | 퍼블릭 도메인 | Public domain | Self-made |

## 2. 수정 및 추가한 파일
- 신규: `css/datahub.css`, `css/frontpages.css`, `koyonjeon.html`, `js/koyonjeon.js`, `js/admissions-explorer.js`, `js/frontpages.js`, `data/admissions_explorer.json`, `data/koyonjeon.json`, `data/frontpages.json`, `assets/frontpages/*-20261219.jpg` (5개), `scripts/collect_admissions.py`, `scripts/collect_koyonjeon.py`, `scripts/split_frontpages.py`, `scripts/validate_data.py`, `CHECKPOINT.md`
- 수정: `index.html`, `assembly.html`, `admission.html`, `js/site.js`, `js/pages.js`, `data/history.json`, `data/sources.json`, `data/voices102.json`, `sitemap.xml`, 기존 HTML 캐시 버전 쿼리(`?v=20261219v2` / `v3`)
- **무수정 보존**: `css/style.css` (`dc22f13` 대비 0줄 변경), `assets/poster/*`, `js/motion.js`, `js/board.js`, `js/config.js`, `worker/*`, `data/clips.json`, `data/voices.json`, `HANDOFF.md`

## 3. 현재 브랜치와 커밋
- 브랜치: `main` (`feat/2.0-step1` Fast-Forward 병합 완료, 기준 `dc22f13`, 백업 태그 `backup/v1.1-pre-2.0`)
- 푸시 여부: **사용자 배포 승인 후 `origin/main` 및 백업 태그 `backup/v1.1-pre-2.0` 푸시 진행**

## 4. 확보한 자료와 출처
- 서울·세종 입학처 공식 최종경쟁률 (`ratio.uwayapply.com`, 2022~2027)
- 서울 2028·2027 입학전형시행계획 PDF, 세종 2028 대학입학전형 시행계획 PDF (`oku.korea.ac.kr`)
- 서울 전공안내 PDF 링크 64건 (`oku.korea.ac.kr/oku/cms/FR_CON/index.do?MENU_ID=820`)
- 한국어 위키백과 `고려대학교–연세대학교 정기전` (1946~2025)
- 고려대 공식 2025 정기 고연전 보도 (`korea.edu/bbs/ko/44/121216/artclView.do`)
- 고대신문 2026 고연전 농구(`51518`)·아이스하키(`51536`)·축구(`51567`)·사진기획(`51553`) 및 2016 학생총회(`23701`)
- SPORTS KU 유튜브(`UCAEYihfRjePWfM9_663Z6pQ`, 2024·2026 영상), 블로그, 인스타(`@sports_ku`), 캠퍼스프레스
- Photo KU (`photo.korea.ac.kr`, 2011~2019 분류)
- 조선일보(`sX0d6-qKy14`), KBS 뉴스(`Z9zHqYkyPcM`)

## 5. 미확인 데이터 (후속 수집 목록)
1. **입시 성적 지표(70%컷·평균·백분위)**: 서울은 영상/어디가 중심, 세종 2026 정시 리플릿 PDF는 이미지형이라 추정치 입력 없이 `null` 결측 처리. 어디가(adiga.kr) 원자료 확보 후 분리 키에 입력 예정.
2. **학과별 교육과정·진로 요약 텍스트** (서울 PDF 64건 본문 정제, 세종 학과도감 6종).
3. **등록금·장학금·기숙사 수용률 정량 수치** (대학알리미 2026 공시 서울·세종 분리 원자료).
4. **2027학년도 정시 최종경쟁률** (2026-12-19 기준 마감 전).
5. **고연전 미확인·상충 해소 현황**:
   - 해결 완료: 1986년 농구 중단 무승부(25:21 → `D`) 및 2019년 태풍 2종목 취소 종합 무효(`overallStatus: "void"`) 반영으로 원자료 자동 계산이 고려대 공식 보도(2025년 `21승 11무 20패` → 2026년 `22승 11무 20패`) 및 5개 종목 합계와 100% 일치. 2014년 사상 최초 5전 전승 정정 완료. 서울 2028 `계열적합전형`(면접 폐지 → 서류 100% 일괄선발) 정정 완료.
   - 미확인 잔여: 1965~2023 개별 경기 일자·구장, 1925~1945 보전·연전 기록, 2026 고대신문 야구·럭비 개별 `idxno`, Photo KU·SPORTS KU·고대신문 사진 직접 게재 허락(현재 원문 링크 연결만 수행).
6. **102개의 목소리**: 남은 발언자(약 84명) 수집, 원본 음성 직접 대조, `wZUiGWFTzjY` 단서 35명 KUTV 원본 교차 검증.
7. **2026-12-19 5개 신문 1면 재게시 허락 현황** (`data/frontpages.json`, 사용자 확인 완료 `2026-12-19` → 전 5개 언론사 `permissionCleared: true`):
   - 국민일보: 확인 완료 (`https://www.kmib.co.kr/article/20261218500517`)
   - 동아일보: 확인 완료 (`https://www.donga.com/news/Society/article/all/20261219/135229048/2`)
   - 조선일보: 확인 완료 (`https://www.chosun.com/national/national_general/2026/12/19/CMAYPSDLTZGAVMRDLCD3PEWNQQ/`)
   - 중앙SUNDAY: 확인 완료 (`https://www.joongang.co.kr/article/25488977`)
   - 한국일보: 확인 완료 (`https://www.hankookilbo.com/news/article/A2026121815150003900`, 고대 총회 별도 기사: `A2026121809310001281`)

## 6. 다음 작업
1. 사용자 검토 후 운영 배포 승인 시 `main` 병합 및 푸시.
2. STEP 1 보강: 어디가 성적 지표·대학알리미 정량 공시·고연전 무승부 1회 기준 대조(고대신문/응원단 아카이브)·102개의 목소리 지속 확충.
3. 2027년 1월 정시 최종경쟁률 발표 시 `scripts/collect_admissions.py` 재실행 갱신.

## 7. 검증 결과
- `scripts/validate_data.py`: **0 errors, 0 warnings** (1965~2025 `21승 11무 20패`, 1965~2026 `22승 11무 20패` assert 통과).
  - 전 17개 `data/*.json` 유효 JSON 통과.
  - `frontpages.json` 5개 언론사·이미지 실측 크기·`index.html` 순서(`homeNums < homeFrontpages < homeClips`)·`assembly.html` 포함·`permissionCleared` boolean 통과 (`cleared=5/5`).
  - `ANAM 1905` 공개 파일 0건.
  - `css/style.css` `dc22f13` 대비 0줄 변경 확인.
  - `history.json` vs `chronicle.json` 2011/2016 일치 확인.
- Playwright 검수 (`research/qa_report.json`): **flagged=0**.
- 신문 1면 Playwright 검수 (`research/qa_frontpages_report.json`): **11 checks, 0 failed**.
  - PC `1024×768` & `1280×800` (`index.html`, `assembly.html`): 5개 신문 1줄 가판대 배치, 이미지 원본 비율 왜곡 0건, 가로 넘침 0건, 콘솔 에러 0건.
  - `index.html` 배치 순서 확인: 포스터(64~746) → 학생총회 숫자(1221~1700) → 신문 1면(1764~2454) → 102개의 목소리(2640~4555).
  - 모달 흐름 통과: 열기·메타(언론사/발행일/원문 링크)·`1.6×` 확대·다음 신문 전환·ESC 닫기·해시 정리.
  - 모바일 `375×812` (`index.html`, `assembly.html`): 문서 가로 넘침 0건(`375px`), `.fp-stand` 가로 스와이프(`1510 > 338`, `scrollLeft` 이동) 정상, 모바일 모달 상단 바 1줄 정렬·넘침 0건.
  - `prefers-reduced-motion: reduce`: 전환 효과 꺼짐(`transition: none`), 5개 카드 정상.
  - 공개 권한 가드(`?publicPreview=1`): 미허락 지면 `<img>` **0건**, 안내 카드·원문 링크 5건 정상.
  - PC 1024px / 모바일 375px 전 7개 페이지 가로 넘침 0건, JS 콘솔 에러 0건.
  - 1280px 데스크톱 헤더 8개 메뉴 1줄 정렬 확인(`mastOv=False`).
  - 입시 탐색기(비교 패널·학과 상세 `#dept/...`·세종 전환) 및 고연전 DB(62행 히트맵·2020년대 7행 필터·2026 야구 클릭 상세/SPORTS KU 영상) 동작 통과.
  - **1.1 `prefers-reduced-motion: reduce` 별도 검수 통과**: `index.html`, `voices.html`, `history.html` 모두 `html.m=false`, 포스터 `animationName=none`, 2,151명 Canvas 비어있지 않은 정지 완성 화면 확인(`cvNonEmpty=true`), 카드 `opacity=1`.
  - **운영 게시판(`https://ku.databrew.co.kr/board.html`) 읽기 전용 검수 통과**: 모바일 375px·PC 1024px 모두 기존 게시글 로드(`loaded_existing_post=true`), 가로 넘침 0건, 에러 0건(글 작성·삭제 없음).

## 8. 배포 상태
- **사용자 배포 승인 완료 (`2026-12-19`) → `feat/2.0-step1` → `main` 병합 및 `origin/main` 푸시 (GitHub Pages: `https://ku.databrew.co.kr/`)**.
- `worker/` 및 운영 D1 미변경(게시판 읽기 전용 검수만 수행).
- **신문 1면 공개 표시 활성화 (`2026-12-19`)**: 사용자 재게시 허락 확인에 따라 5개 언론사 모두 `permissionCleared: true` (`재게시 허락 확인 완료`)로 전환해 `https://ku.databrew.co.kr/` 공개 화면에 지면 이미지 표시 반영.
- **메뉴·제목 명칭 변경 (`2026-12-19`)**: `고연전 DB`/`고연전 데이터베이스` → **`고연전`**, `입시 탐색기`/`고려대 입시 탐색기` → **`우리 아이 고대 보내기`** (상단 메뉴 `js/site.js`, 메인 허브 `js/pages.js`, `koyonjeon.html`·`admission.html` `<title>`·`og:title`·`<h1>`, 캐시 버전 `?v=20261219v4`).
- **학과 계열 공식 링크 보강 (`2026-12-19`)**: `data/admissions.json` `fields` 9개 계열(10개 링크) → **12개 계열 · HTTP 200 검증 완료 82개 링크**(서울 19개 단과대학·학부 + 법학전문대학원, 세종 6개 단과대학·학부 + 입학처).
- **「102개의 목소리」 콘텐츠·썸네일·다큐멘터리 아카이브 전면 고도화 (`main` 병합 및 `origin/main` 푸시 · GitHub Pages 배포 완료, `2026-12-19`)**:
  - 다른 신규 메뉴·기능 추가 없음(`css/style.css` `dc22f13` 대비 **0줄 변경**, `NAV` 메뉴 무변경).
  - **전수 조사 및 보강** ([update_voices102.py](scripts/update_voices102.py)):
    - 기존 25카드(총회 18 / 영상 16 / 인터뷰 6 / 장면 1) → **61카드**(고유 총회 발언자 **52명**, 영상/SNS 확보 **49건**, 발언자 일치 개별 썸네일 **43건** + 인터뷰 1건 = **44건**, 현장 인터뷰 **8건** · 현장 장면 **1건** 별도 분류).
    - **공통 KUTV 생중계(`y66tYxay3q0`) 썸네일 반복 사용 0건**. 썸네일 미확보 7건(`v-jhpark`, `v-con2`, `v-closure`, `v-daehwan`, `v-beomyoung`, `v-ryu`, `v-i-kbs-bio`)은 AI 얼굴·타인 사진 없이 텍스트 중심 다큐멘터리 표지로 대체.
    - 전 카드 인용문 `type: "quote"`(`직접 인용`) vs `"summary"`(`기사 요약`) 명시, AI 해설 배제, 실명 비노출(`재학생 (학과·학번 확인 중)`).
    - 미확인 자료·중복 점검 목록을 `data/voices_unverified.json`으로 분리 관리(남은 발언자 약 50명, 학과·학번 및 음성 대조 대기 27건, 영상 위치 확인 중 3건, SNS 수동 탐색 2건, 중복 판정 6건).
  - **다큐멘터리 아카이브 UX/UI** (`css/voices.css`, `js/voices-archive.js`, `voices.html`, `index.html`):
    - 보도 102명 vs 확보 고유 발언자(52명)·영상(49건)·별도 분류(9건) 4분할 자동 집계 바.
    - 대표 발언 8선 대형 히어로 카드 + 전환 탭.
    - 키워드 검색, 학과 선택(`<select>`), `영상 있는 발언만` 토글, `대표·핵심순` / `실제 발언 순서 (KUTV 시각 기준)` 정렬, 발언 종류 칩(`전체 61`, `자유발언 43`, `찬성 토론 2`, `반대 토론 4`, `의장 1`, `안건 설명 1`, `기타 발언 1`, `현장 인터뷰 8`, `현장 장면 1`).
    - 발언 전문·관련 영상·출처·미확인 목록 기본 접힘(`<details class="fold">`).
  - **개별 상세 페이지 & 공유 OG 이미지** ([build_voice_pages.py](scripts/build_voice_pages.py)):
    - `voices/<id>.html` **61개** + 타이포그래피 기반 `assets/og/voices/<id>.jpg` (`1200×630`) **61장** 생성 및 `sitemap.xml` 반영(기존 URL `<lastmod>` 보존).
    - 개별 페이지마다 정적 `og:image`/`og:title`/`twitter:card`/`canonical`, `공유 링크 복사`, 이전·다음 발언 이동, `../` 상대 경로 지원(`js/site.js` `ROOT`).
  - **검증 결과**:
    - `scripts/validate_data.py`: **0 errors, 0 warnings** (`unique_thumbs=44`, `detail_pages+OG=OK`, `y66tYxay3q0` 공통 썸네일 0건, `ANAM 1905` 0건, `css/style.css` 0줄 변경).
    - `research/qa_voices_v2.py`: **11 checks, 0 failed** (PC `1024px`·`1280px` / 모바일 `375px` / `prefers-reduced-motion: reduce`, 필터·검색·학과·정렬·임베드 마운트·상세 페이지·OG 메타·기본 접힘 확인, 캡처 6장 육안 검수 완료).
  - **브랜치·배포 상태**: 사용자 배포 승인 완료(`2026-12-19`) → `feat/voices102-v2`(`1829ff8`)를 `main`에 Fast-Forward 병합하고 `origin/main` 푸시(GitHub Pages: `https://ku.databrew.co.kr/`). `worker/`·D1 및 `css/style.css` 미변경.

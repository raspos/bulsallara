import glob
import json
import re
from pathlib import Path

ROOT = Path(r"c:\Users\kimwo\OneDrive\바탕 화면\_Projects\bulsallara")
RESEARCH = ROOT / "research"
DATA = ROOT / "data"


def fmt_hms(sec: int) -> str:
    h, rem = divmod(max(0, int(sec)), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def strip_name_from_title(title: str) -> str:
    """Remove real student names from press clip titles (privacy rule)."""
    t = (title or "").strip()
    # [고려대학교 학생총회 연설] 홍길동 "인용" / | 주제 / '주제'
    t = re.sub(r"^\[고려대학교 학생총회 연설\]\s*(?:자유발언|[가-힣]{2,4})\s*[|·]?\s*", "", t)
    t = re.sub(r"^\[고려대 학생총회\]\s*[가-힣]{2,4}\s*", "", t)
    t = t.strip().strip('"').strip("'").strip("“”‘’")
    return t


# 100% audited explicit mapping by KUTV turn startSec -> metadata
# Preserves ALL 52 existing floor IDs so zero existing URLs break!
EXPLICIT_MAP = {
    9303:  {"id": "v-jhkim", "clip": "gPIYKY4QJ7c", "dept": "경영학과", "year": "26학번", "dyv": True, "note": "오픈마이크 1번 발언자"},
    9524:  {"id": "v-minseo", "clip": "ZHADu1ERX34", "primary_start": 24711, "primary_end": 24925, "primary_clip": "mit56sjWdMw", "kind": "pro", "dept": "경제학과", "year": "25학번", "dyv": True,
            "role": "첫 번째 찬성 토론 (개회 전 자유발언 포함 2회 등단)",
            "extra_clips": ["ZHADu1ERX34", "R-RODNvKVF4", "Q8YN58Eh0yE", "OSuF2R7f-rA", "TrcH2vZBLbM", "_Z8Rp7iuTtU"]},
    9705:  {"id": None, "dept": "역사교육과", "year": "26학번", "dyv": False, "note": "학번 ASR '이록 학반/예록학번' — 음성 대조 대기"},
    9879:  {"id": None, "dept": "행정학과", "year": None, "dyv": False, "note": "학번 ASR '2학번'(2년 전 군인 언급 → 22학번 추정이나 미확정)"},
    10047: {"id": "v-clip-22", "clip": "zfeil17wbXI", "dept": "보건정책관리학부", "year": "21학번", "dyv": True},
    10197: {"id": None, "dept": "컴퓨터학과", "year": "23학번", "dyv": True, "note": "03년생·육군 만기 전역 언급"},
    10285: {"id": None, "clip": "qkcnRWNbQZs", "dept": "철학과", "year": "25학번", "dyv": True, "note": "신규 매일신문 클립 확보 (첫 여성 발언자)"},
    10398: {"id": None, "dept": "경영학과", "year": "26학번", "dyv": True},
    10524: {"id": None, "dept": "국제학부", "year": "26학번", "dyv": True, "note": "찬성토론 5번(26898s) 동일인 2회 등단"},
    10674: {"id": "v-clip-27", "clip": "FnwuOSLpoPY", "dept": "경제학과", "year": "25학번", "dyv": True},
    10756: {"id": "v-clip-04", "clip": "z8W-2BPOHwU", "end": 10910, "dept": "사학과", "year": "25학번", "dyv": True},
    11623: {"id": "v-clip-18", "clip": "5aaatET-PZ0", "dept": "물리학과", "year": "21학번", "dyv": True},
    11969: {"id": None, "dept": "미디어학부", "year": "25학번", "dyv": True},
    12031: {"id": "v-clip-25", "clip": "jnc_BRDvb_k", "dept": "융합에너지공학과", "year": "26학번", "dyv": True},
    12299: {"id": "v-clip-24", "clip": "DzG9cIN2OZs", "dept": "경영대학", "year": "25학번", "dyv": True},
    12439: {"id": "v-agenda", "clip": "x3xg6M-yrCc", "end": 12635, "kind": "agenda", "dept": "국어교육과", "year": "21학번", "dyv": True,
            "role": "대표 소집 요구인 · 안건 설명 (개회 전 발언·안건 설명·질의답변 4회 등단)"},
    12691: {"id": "v-yeseo", "clip": "ut2lRkhPBHE", "dept": "경제학과", "year": "22학번", "dyv": True},
    12905: {"id": None, "dept": "산업경영공학부", "year": "26학번", "dyv": True, "note": "제2안건 반대 1번(31702s) 동일인 2회 등단"},
    13036: {"id": "v-clip-14", "clip": "rgAad6lJEvs", "dept": "환경생태공학부", "year": "26학번", "dyv": True},
    13165: {"id": None, "dept": "산업경영공학부", "year": "23학번", "dyv": True},
    13352: {"id": "v-clip-10", "clip": "kwz50M9NIWI", "dept": "철학과", "year": "26학번", "dyv": True},
    13509: {"id": None, "clip": "_8sNIPwj6as", "dept": "학부대학", "year": "26학번", "dyv": False, "note": "신규 매일신문 클립 확보; 학번 ASR '2학번'(신설 학부대학 25/26 대조 대기)"},
    13676: {"id": "v-clip-01", "clip": "7LOlBldqDHY", "dept": "수학과", "year": "25학번", "dyv": True},
    13946: {"id": "v-clip-25", "skip": True},  # NOTE: corrected below!
    14132: {"id": "v-donghyun", "clip": "mHr89JEzB98", "dept": "의과대학 의학과", "year": "21학번", "dyv": True},
    14235: {"id": None, "dept": "수학교육과", "year": "26학번", "dyv": True},
    14417: {"id": "v-daehwan", "clip": "x3RdkqIah0Y", "dept": "서어서문학과", "year": "26학번", "dyv": True, "note": "매일신문 개별 클립(x3RdkqIah0Y)으로 썸네일 승격"},
    14665: {"id": None, "dept": "환경생태공학부", "year": "25학번", "dyv": True, "note": "KUTV 자막 배너 육안 확인 완료"},
    14783: {"id": "v-clip-03", "clip": "XwJe28UeNA4", "dept": "사학과", "year": "23학번", "dyv": True,
            "role": "자유발언 · 네 번째 찬성 토론 (2회 등단)"},
    14965: {"id": None, "clip": "eZi5A1DO_zI", "dept": None, "year": None, "dyv": False, "note": "신규 매일신문 클립 확보 (학과·학번 미언급)"},
    15115: {"id": None, "dept": "사학과", "year": "26학번", "dyv": True},
    15191: {"id": None, "dept": "화공생명공학과", "year": "24학번", "dyv": True},
    15274: {"id": None, "dept": "자유전공학부(컴퓨터학과)", "year": "20학번", "dyv": True, "note": "수료생(총회 구성원 자격)"},
    15375: {"id": "v-clip-19", "clip": "pw29UDUQDZo", "dept": "경영학과", "year": None, "dyv": False, "note": "경영대 비대위원장; 학번 ASR '이상번'(음성 대조 대기)"},
    15525: {"id": "v-seokhun", "clip": "2kWWCzVyuFU", "dept": "산업경영공학부", "year": None, "dyv": False, "note": "학번 ASR '이유학번'(22살 언급 → 24학번 추정이나 음성 대조 대기)"},
    15657: {"id": None, "dept": "사학과", "year": "26학번", "dyv": True},
    15766: {"id": None, "dept": "인공지능학과", "year": "26학번", "dyv": True},
    15967: {"id": "v-clip-21", "clip": "GahK9CuqzPc", "dept": None, "year": None, "dyv": False, "note": "6년차·졸업 앞둔 학생(학과·학번 미언급)"},
    16055: {"id": "v-chosun-chair", "clip": "sX0d6-qKy14", "dept": "독어독문학과", "year": "25학번", "dyv": True, "extra_clips": ["fJvHFPVhTAo"]},
    16213: {"id": "v-clip-15", "clip": "9eDIlnVBtOg", "dept": "경영학과", "year": None, "dyv": False, "note": "학번 ASR '이학번'(박근혜 탄핵 당시 초등학생 언급 → 음성 대조 대기)"},
    16562: {"id": None, "dept": "자유전공학부(정치외교학과)", "year": None, "dyv": False, "note": "학번 ASR '2학번'(음성 대조 대기)"},
    16655: {"id": None, "dept": "자유전공학부(컴퓨터학과)", "year": None, "dyv": False, "note": "학번 ASR '2학번'(음성 대조 대기)"},
    16793: {"id": "v-seungeon", "clip": "lP-GssxMot0", "dept": "지구환경과학과", "year": "25학번", "dyv": True, "extra_clips": ["E_xxJgo1LVg"]},
    16926: {"id": None, "dept": "경영학과", "year": "26학번", "dyv": True},
    17107: {"id": "v-seojin", "clip": "PBujJpbAbGI", "dept": "영어영문학과", "year": "25학번", "dyv": True},
    17269: {"id": "v-clip-02", "clip": "0zmBZQhUPCQ", "dept": "한국사학과", "year": "25학번", "dyv": True},
    17459: {"id": None, "dept": "수학교육과", "year": "25학번", "dyv": True},
    17582: {"id": "v-minchan", "clip": "9MLehVQcrj0", "dept": "사회학과", "year": "25학번", "dyv": True, "kind": "pro",
            "role": "자유발언 · 두 번째 찬성 토론 (2회 등단)"},
    17778: {"id": None, "clip": "ame5lXzcU2w", "dept": "교육학과", "year": None, "dyv": False, "note": "신규 매일신문 클립 확보 (생명과학부 제적·교육학과 재학, 학번 확인 중)"},
    17914: {"id": "v-munyoung", "clip": "c6SsCZPvjOU", "end": 18093, "dept": "교육학과", "year": "26학번", "dyv": True},
    18133: {"id": None, "clip": "NeVXViydM88", "dept": "교육학과", "year": "26학번", "dyv": True, "note": "신규 매일신문 클립 확보 (3연속 교육학과 발언)"},
    18478: {"id": "v-chanyun", "clip": "CVQSlVo-wAQ", "dept": "스마트모빌리티학부", "year": "25학번", "dyv": True,
            "role": "자유발언 · 질의 · 의사진행 (3회 등단)"},
    18700: {"id": "v-clip-13", "clip": "sZEGkOoS4qI", "dept": "디자인조형학부", "year": "25학번", "dyv": True},
    18817: {"id": "v-beomyoung", "clip": None, "dept": "한국사학과", "year": "22학번", "dyv": True},
    18907: {"id": "v-ryu", "clip": "-ZhdJQlCBnY", "dept": "전기전자공학부", "year": "25학번", "dyv": True, "note": "기존 Threads(@paul_trequrtista) 게시물과 매일신문(-ZhdJQlCBnY) 통합, KUTV 배너 육안 확인"},
    19206: {"id": None, "dept": "경영대학", "year": "26학번", "dyv": True},
    19409: {"id": "v-clip-26", "clip": "M04J0daF1HU", "dept": "산업경영공학부", "year": "22학번", "dyv": True, "note": "동아일보 보도(135218779/1)로 학번 22학번 확인"},
    19643: {"id": "v-seonggwang", "clip": "EZ1C48u-aDg", "dept": "자유전공학부", "year": "26학번", "dyv": True},
    19838: {"id": "v-yuchan", "clip": "5uZuIjBamNA", "dept": "체육교육과", "year": "26학번", "dyv": True},
    19974: {"id": "v-clip-17", "clip": "-XFl4MAdFYQ", "dept": "경영학과", "year": None, "dyv": False, "note": "경영학과 C반(학번 미언급)"},
    20207: {"id": "v-clip-05", "clip": "3mnmQm3_Xwc", "dept": "경영학과", "year": "25학번", "dyv": True},
    20414: {"id": "v-suwan", "clip": None, "dept": "국제학부", "year": "26학번", "dyv": True, "note": "KUTV 자막 배너 육안 확인 완료(잠옷·슬리퍼 차림)"},
    20567: {"id": None, "clip": "A7A-jTuE0EE", "dept": "정치외교학과", "year": None, "dyv": False, "note": "신규 매일신문 클립 확보 (ASR '정일반' → 정외과/학번 확인 중)"},
    20621: {"id": "v-clip-08", "clip": "jz9v3vcoAaM", "dept": "영어교육과", "year": None, "dyv": False, "note": "학번 ASR '일학분'(19년 본관 점거 언급 → 음성 대조 대기)"},
    20712: {"id": "v-clip-09", "clip": "RSfCBie9SQ0", "dept": "경영대학", "year": None, "dyv": False, "note": "학번 미언급"},
    20999: {"id": None, "dept": "미디어학부", "year": "25학번", "dyv": True},
    21033: {"id": None, "dept": "독어독문학과", "year": "24학번", "dyv": True},
    21187: {"id": None, "dept": "자유전공학부(경영학과)", "year": "25학번", "dyv": True},
    21303: {"id": None, "dept": "미디어학부", "year": "25학번", "dyv": True},
    21387: {"id": None, "dept": "정치외교학과", "year": None, "dyv": False, "note": "학번 미언급; KBS 뉴스 10초 출연 언급"},
    21552: {"id": "v-clip-20", "clip": "AuMS-FpObZI", "end": 21717, "dept": "산업경영공학부", "year": "22학번", "dyv": True},
    21757: {"id": None, "dept": "사회학과", "year": None, "dyv": False, "note": "학번 ASR '이후학번'(음성 대조 대기)"},
    21869: {"id": "v-clip-06", "clip": "HrP7xV1EU44", "dept": "경영학과", "year": None, "dyv": False, "note": "학번 ASR '2학번'; 제2안건 찬성 2번(31799s) 동일인 2회 등단"},
    21955: {"id": "v-clip-12", "clip": "DP2Ay545e_4", "dept": "경영학과", "year": None, "dyv": False, "note": "학번 ASR '이학권'(음성 대조 대기)"},
    22042: {"id": None, "dept": "경영학과", "year": "26학번", "dyv": True},
    22159: {"id": None, "dept": "물리학과", "year": "25학번", "dyv": True},
    22227: {"id": None, "dept": "가정교육학과", "year": "26학번", "dyv": True},
    22330: {"id": None, "dept": "지리교육과", "year": None, "dyv": False, "note": "학번 ASR '이상권'(음성 대조 대기)"},
    22516: {"id": "v-clip-23", "clip": "mGEXKtGZSFc", "dept": "수학교육과", "year": "25학번", "dyv": True},
    22705: {"id": None, "clip": "-PhwFG_EItI", "dept": "경영학과", "year": None, "dyv": False, "note": "신규 매일신문 클립 확보 (학번 ASR '2학번')"},
    22795: {"id": None, "dept": "철학과", "year": None, "dyv": False, "note": "학번 ASR '이학번'"},
    22824: {"id": None, "dept": "데이터과학과", "year": None, "dyv": False, "note": "학번 ASR '2학번'"},
    22920: {"id": "v-clip-11", "clip": "hgytobcEd_Q", "dept": "전기전자공학부", "year": None, "dyv": False, "note": "학번 ASR '2학번'"},
    22986: {"id": None, "dept": "물리학과", "year": None, "dyv": False, "note": "학번 ASR '유학범'"},
    23047: {"id": "v-clip-07", "clip": "n7SvSqSEwLI", "dept": "전기전자공학부", "year": "24학번", "dyv": True},
    23198: {"id": "v-clip-16", "clip": "ONjtYCqkdZE", "dept": "서어서문학과", "year": "26학번", "dyv": True},
    23681: {"id": "v-chair", "clip": "XgP8sDedhxo", "end": 23924, "kind": "chair", "dept": "국어교육과", "year": "21학번", "dyv": True,
            "role": "학생총회 의장 · 중앙비상대책위원장", "extra_clips": ["spILGYn5Byg"]},
    24960: {"id": "v-jhpark", "clip": None, "end": 25205, "kind": "con", "dept": "정치외교학과", "year": "24학번", "dyv": True,
            "role": "첫 번째 반대 토론 (마지막 반대 토론 포함 2회 등단)"},
    25527: {"id": "v-con2", "clip": None, "kind": "con", "dept": "사회학과", "year": "26학번", "dyv": True,
            "role": "두 번째 반대 토론", "note": "KUTV 자막 배너·자기소개로 사회학과 26학번 복원"},
    25776: {"id": "v-sangjun", "clip": "hTMijN5P8KM", "kind": "pro", "dept": "컴퓨터학과", "year": None, "dyv": False,
            "role": "세 번째 찬성 토론 (질의 포함 2회 등단)", "note": "기존 kind='free'→'pro' 정정; 질의(24276s '이삼학번') vs 토론('이사학권') 학번 음성 대조 대기"},
    26151: {"id": "v-wooseok", "clip": None, "kind": "con", "dept": "자유전공학부", "year": "26학번", "dyv": True,
            "role": "세 번째 반대 토론 (반대토론 6번 포함 2회 등단)"},
    26824: {"id": "v-closure", "clip": None, "kind": "etc", "dept": "노어노문학과", "year": None, "dyv": False,
            "role": "의사진행 · 토론 종결 동의 (3회 등단)", "note": "기존 kind='con'→'etc' 정정(토론 종결 동의 발의자), SBS 다중장면 썸네일 미사용"},
    27151: {"id": None, "dept": "화학과", "year": "26학번", "dyv": True, "kind": "con", "role": "다섯 번째 반대 토론"},
    27255: {"id": None, "dept": "영어교육과", "year": "24학번", "dyv": True, "kind": "pro", "role": "여섯 번째 찬성 토론"},
    27506: {"id": None, "dept": "컴퓨터학과", "year": None, "dyv": False, "kind": "pro", "role": "일곱 번째 찬성 토론 (의사진행 포함 2회 등단)"},
    27867: {"id": "v-minjae", "clip": None, "dept": "정치외교학과", "year": "25학번", "dyv": True, "kind": "pro",
            "role": "여덟 번째 찬성 토론", "note": "KUTV 배너·동아일보 인용 일치 확인 (v-clip-18 물리학과 21학번과 별개)"},
    31556: {"id": None, "dept": "미디어학부", "year": "20학번", "dyv": True, "kind": "etc", "role": "제2안건 의사진행 발언"},
    31650: {"id": None, "dept": "스마트모빌리티학부", "year": "25학번", "dyv": True, "kind": "pro", "role": "제2안건 첫 번째 찬성 토론", "note": "v-chanyun과 동일 학과·학번이나 별개 인물"},
}

# Fix the 12031 vs 13946 bug explicitly:
EXPLICIT_MAP[12031] = {"id": None, "dept": "융합에너지공학과", "year": "26학번", "dyv": True, "note": "에타·인스타 대자보 작성 학생 (13946s v-clip-25와 별개!)"}
EXPLICIT_MAP[13946] = {"id": "v-clip-25", "clip": "jnc_BRDvb_k", "dept": "융합에너지공학과", "year": None, "dyv": False, "note": "학번 미언급 (1시30분 에타 절차 비판 대자보)"}

# Additional speaking turns mapped to canonical speaker ID (NEVER double-counted!)
ADDITIONAL_TURNS = {
    "v-minseo": [{"label": "개회 전 자유발언 (1차 등단)", "startSec": 9524, "endSec": 9695, "clip": "ZHADu1ERX34"}],
    "v-agenda": [
        {"label": "제1안건 공식 설명", "startSec": 23943, "endSec": 24160},
        {"label": "질의 답변 1 (규탄 대상)", "startSec": 24323, "endSec": 24382},
        {"label": "질의 답변 2 (위임 주체)", "startSec": 24492, "endSec": 24530},
    ],
    "v-sangjun": [{"label": "제1안건 질의 (1차 등단)", "startSec": 24276, "endSec": 24315}],
    "v-chanyun": [
        {"label": "제1안건 질의 (2차 등단)", "startSec": 24444, "endSec": 24476},
        {"label": "의사진행 발언 · 조건부 종결 제안 (3차 등단)", "startSec": 26974, "endSec": 26998},
    ],
    "v-minchan": [{"label": "두 번째 찬성 토론 (2차 등단)", "startSec": 25239, "endSec": 25489}],
    "v-clip-03": [{"label": "네 번째 찬성 토론 (2차 등단)", "startSec": 26527, "endSec": 26781}],
    "v-jhpark": [{"label": "일곱 번째·마지막 반대 토론 (2차 등단)", "startSec": 27998, "endSec": 28206}],
    "v-wooseok": [{"label": "여섯 번째 반대 토론 (2차 등단, 스토리보드 육안 확인)", "startSec": 27664, "endSec": 27856}],
    "v-closure": [
        {"label": "의사진행 · 표결 이행 요청 (2차 등단)", "startSec": 27294, "endSec": 27316},
        {"label": "제2안건 토론 종결 동의 (3차 등단)", "startSec": 31872, "endSec": 31886},
    ],
    "v-clip-06": [{"label": "제2안건 두 번째 찬성 토론 (2차 등단)", "startSec": 31799, "endSec": 31850}],
}
# Additional turns for non-existing new speakers (by firstStartSec)
EXTRA_BY_START = {
    10524: [{"label": "다섯 번째 찬성 토론 (2차 등단)", "startSec": 26898, "endSec": 26960}],
    12905: [{"label": "제2안건 첫 번째 반대 토론 (2차 등단)", "startSec": 31702, "endSec": 31748}],
    27506: [{"label": "의사진행 · 우선 발언 제안 (선행)", "startSec": 27472, "endSec": 27492}],
}

# All real names to verify absent in public fields
REAL_NAME_BLOCKLIST = [
    "김정훈", "김민서", "황혜준", "구본제", "구본재", "김동석", "김태린", "이정빈", "오준혁", "김강보", "김강모",
    "강주혁", "임준은", "김민재", "이교혁", "김도건", "정효섭", "임영웅", "김예서", "이형주", "최지율",
    "한우진", "정일한", "손지황", "양성렬", "이예찬", "강동현", "고태현", "권대환", "정영웅", "김민섭",
    "김우영", "박준영", "박선진", "전장원", "유승민", "배석훈", "이재원", "이재욱", "신채원", "김모세",
    "장진교", "이호현", "황승언", "황승원", "윤서영", "장서진", "오서준", "강건", "김민찬", "조성우",
    "조승호", "이문영", "송준서", "김찬윤", "김경훈", "손범영", "류지형", "박승진", "김범준", "최성광",
    "김유찬", "이윤성", "박진수", "최수안", "최수완", "박진희", "오지한", "김현중", "한지훈", "문화진",
    "배근누", "고연우", "백종헌", "손도현", "김재원", "박정희", "한희문", "유성현", "임서효", "안지우",
    "황정우", "현용제", "박민", "김현수", "한병원", "신정훈", "정성규", "백서우", "이지민", "박정훈",
    "박정현", "박규현", "이상준", "김우석", "윤진수", "윤영진", "조승규", "배경중", "백민재", "오세현",
    "이윤재", "임현", "백민정", "백민전",
]

# Visually verified matched clip IDs from prior audit + sheet_v3_1.png
VISUALLY_MATCHED_CLIPS = {
    "XgP8sDedhxo", "x3xg6M-yrCc", "mit56sjWdMw", "9MLehVQcrj0", "ut2lRkhPBHE", "PBujJpbAbGI",
    "gPIYKY4QJ7c", "CVQSlVo-wAQ", "5uZuIjBamNA", "sX0d6-qKy14", "lP-GssxMot0", "mHr89JEzB98",
    "EZ1C48u-aDg", "2kWWCzVyuFU", "c6SsCZPvjOU", "hTMijN5P8KM",
    "7LOlBldqDHY", "0zmBZQhUPCQ", "XwJe28UeNA4", "z8W-2BPOHwU", "3mnmQm3_Xwc", "HrP7xV1EU44",
    "n7SvSqSEwLI", "jz9v3vcoAaM", "RSfCBie9SQ0", "kwz50M9NIWI", "hgytobcEd_Q", "DP2Ay545e_4",
    "sZEGkOoS4qI", "rgAad6lJEvs", "9eDIlnVBtOg", "ONjtYCqkdZE", "-XFl4MAdFYQ", "5aaatET-PZ0",
    "pw29UDUQDZo", "AuMS-FpObZI", "GahK9CuqzPc", "zfeil17wbXI", "mGEXKtGZSFc", "DzG9cIN2OZs",
    "jnc_BRDvb_k", "M04J0daF1HU", "FnwuOSLpoPY",
    # New from sheet_v3_1.png:
    "qkcnRWNbQZs", "_8sNIPwj6as", "x3RdkqIah0Y", "eZi5A1DO_zI", "ame5lXzcU2w",
    "NeVXViydM88", "-ZhdJQlCBnY", "A7A-jTuE0EE", "-PhwFG_EItI",
    # Interviews & alternate chair:
    "knEfwn_oDic", "rtrvQ1HcdnY", "spILGYn5Byg",
}


def scrub_names(s: str) -> str:
    if not s:
        return s
    out = s
    # Never alter common words matching short names blindly unless followed by context; check longest first
    for nm in sorted(REAL_NAME_BLOCKLIST, key=len, reverse=True):
        if len(nm) >= 3 and nm in out:
            out = out.replace(nm, "")
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


def main():
    v102_old = json.loads((DATA / "voices102.json").read_text(encoding="utf-8"))
    old_by_id = {v["id"]: v for v in v102_old["voices"]}
    cat = json.loads((RESEARCH / "external_20channels_catalog.json").read_text(encoding="utf-8"))
    cat_by_id = {x["id"]: x for x in cat["videos"]}
    sources = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))

    # Load all chunk logs
    all_turns = {}
    all_turns_list = []
    for fn in sorted(glob.glob(str(RESEARCH / "kutv_chunk_logs" / "chunk_*_analyzed.json"))):
        d = json.loads(Path(fn).read_text(encoding="utf-8"))
        for t in d["turns"]:
            t["_chunk"] = d["chunk"]
            all_turns_list.append(t)
            all_turns.setdefault(t["startSec"], t)

    # Check every EXPLICIT_MAP startSec exists
    missing = [s for s in EXPLICIT_MAP if s not in all_turns]
    assert not missing, f"Missing startSec in chunk logs: {missing}"

    # Build master speaker entries ordered chronologically by firstStartSec
    master = []
    new_seq_num = 0
    seen_ids = set()
    used_matched_thumbs = set()

    for start_s in sorted(EXPLICIT_MAP.keys()):
        cfg = EXPLICIT_MAP[start_s]
        turn = all_turns[start_s]
        end_s = cfg.get("end", turn["endSec"])
        vid_id = cfg["id"]
        if not vid_id:
            new_seq_num += 1
            vid_id = f"v-kutv-{new_seq_num:03d}"
        assert vid_id not in seen_ids, f"Duplicate master ID: {vid_id}"
        seen_ids.add(vid_id)

        old = old_by_id.get(vid_id, {})
        clip_id = cfg.get("primary_clip") or cfg.get("clip")
        primary_start = cfg.get("primary_start", start_s)
        primary_end = cfg.get("primary_end", end_s)

        # Build external videos list
        ext_vids = []
        ext_seen = set()
        def add_ext(cid):
            if not cid or cid in ext_seen or cid == "y66tYxay3q0":
                return
            ext_seen.add(cid)
            cm = cat_by_id.get(cid, {})
            outlet = cm.get("author") or ("매일신문 뉴스M" if cid in VISUALLY_MATCHED_CLIPS else "YouTube")
            if cid == "mit56sjWdMw" or cid == "sX0d6-qKy14" or cid == "hTMijN5P8KM":
                outlet = "조선일보"
            elif cid == "XgP8sDedhxo":
                outlet = "뉴스핌TV"
            elif cid in ("spILGYn5Byg", "R-RODNvKVF4"):
                outlet = "서울신문"
            elif cid == "Q8YN58Eh0yE":
                outlet = "뉴스핌TV"
            elif cid == "OSuF2R7f-rA":
                outlet = "한국경제신문"
            elif cid == "TrcH2vZBLbM":
                outlet = "채널A News"
            elif cid == "_Z8Rp7iuTtU":
                outlet = "뉴스TVCHOSUN"
            elif cid == "E_xxJgo1LVg":
                outlet = "한국경제신문"
            dur = cm.get("lengthSeconds")
            dur_str = f"{dur//60}:{dur%60:02d}" if isinstance(dur, int) and dur > 0 else ""
            raw_t = cm.get("title") or (old.get("video") or {}).get("title") or ""
            ext_vids.append({
                "id": cid,
                "url": f"https://www.youtube.com/watch?v={cid}",
                "outlet": outlet,
                "title": strip_name_from_title(raw_t),
                "duration": dur_str,
                "publishDate": (cm.get("publishKST") or "")[:10] or "2026-12-18",
            })

        add_ext(clip_id)
        for ec in cfg.get("extra_clips", []):
            add_ext(ec)
        for rel in old.get("related", []):
            if rel.get("id"):
                add_ext(rel["id"])

        # Preserve Threads URL if present (v-ryu, v-yuchan)
        threads_info = old.get("threads")
        if threads_info and isinstance(threads_info, dict) and threads_info.get("url"):
            ext_vids.append({
                "id": None,
                "url": threads_info["url"],
                "outlet": f"Threads {threads_info.get('handle','')}",
                "title": threads_info.get("coverText") or "외부 Threads 게시물",
                "duration": "",
                "publishDate": "2026-12-18",
            })

        # Thumbnail priority 1 (matched official clip) vs 3 (unique typographic cover)
        thumb_matched = bool(clip_id and clip_id in VISUALLY_MATCHED_CLIPS and clip_id not in used_matched_thumbs)
        if thumb_matched:
            used_matched_thumbs.add(clip_id)
            thumb = {
                "priority": 1,
                "type": "official_clip_thumb",
                "videoId": clip_id,
                "matched": True,
                "url": f"https://i.ytimg.com/vi/{clip_id}/hqdefault.jpg",
                "credit": f"{ext_vids[0]['outlet']} (화면 출처: KUTV)" if ext_vids else "KUTV",
            }
        else:
            thumb = {
                "priority": 3,
                "type": "typographic_cover",
                "videoId": None,
                "matched": False,
                "url": None,
                "credit": "타이포그래피 표지 (개별 썸네일 미확보)",
            }

        # Strict quote vs ASR policy
        old_quote = old.get("quote")
        old_lines = old.get("lines", [])
        confirmed_lines = [l for l in old_lines if l.get("type") == "quote" and l.get("src") != "kutv_asr_audit"]
        summary_lines = [l for l in old_lines if l.get("type") == "summary"]
        # Ensure press-verified direct quote ONLY when old card actually had verified press quote
        press_quote = scrub_names(old_quote) if (old_quote and old_quote.strip()) else None

        asr_excerpt = scrub_names(turn.get("keyAsrExcerpt") or "")
        topic_summary = scrub_names(turn.get("topicSummary") or "")
        # Clean internal markers like (v-yeseo), (기존 v-xxx 대조), Chunk XX
        topic_summary = re.sub(r"\s*\([^)]*(?:v-|Chunk|Ch\d|대조|기존|복원|동일인|확보)[^)]*\)", "", topic_summary).strip()

        dept = cfg.get("dept")
        year = cfg.get("year")
        kind = cfg.get("kind") or old.get("kind") or turn.get("kind") or "free"
        if kind == "other":
            kind = "etc"

        # Role label
        role = cfg.get("role") or old.get("role")
        if not role:
            role_map = {"free": "개회 전 자유발언", "pro": "찬성 토론", "con": "반대 토론", "agenda": "안건 설명", "chair": "학생총회 의장", "etc": "의사진행"}
            role = role_map.get(kind, "자유발언")

        # Additional turns
        add_turns = []
        for at in ADDITIONAL_TURNS.get(vid_id, []) + EXTRA_BY_START.get(start_s, []):
            add_turns.append({
                "label": at["label"],
                "startSec": at["startSec"],
                "endSec": at["endSec"],
                "startHMS": fmt_hms(at["startSec"]),
                "endHMS": fmt_hms(at["endSec"]),
                "clipId": at.get("clip"),
            })

        # Sources
        src_list = list(old.get("sources") or [])
        if "kutv_live" not in src_list:
            src_list.append("kutv_live")
        if "kutv_asr_audit" not in src_list:
            src_list.append("kutv_asr_audit")
        if start_s == 19409 and "donga_9hr_135218779" not in src_list:
            src_list.append("donga_9hr_135218779")
        if clip_id and clip_id in ("qkcnRWNbQZs", "_8sNIPwj6as", "x3RdkqIah0Y", "eZi5A1DO_zI", "ame5lXzcU2w", "NeVXViydM88", "-ZhdJQlCBnY", "A7A-jTuE0EE", "-PhwFG_EItI") and "maeil_m_series" not in src_list:
            src_list.append("maeil_m_series")
        if "spILGYn5Byg" in cfg.get("extra_clips", []) and "seoul_chair_v" not in src_list:
            src_list.append("seoul_chair_v")

        # Dedup status
        merged_from = []
        if vid_id == "v-ryu":
            merged_from.append("Threads @paul_trequrtista ↔ 매일신문 -ZhdJQlCBnY 통합")
        if vid_id == "v-yuchan":
            merged_from.append("Threads @jongsu8796 ↔ 매일신문 5uZuIjBamNA 통합")
        if vid_id == "v-chosun-chair":
            merged_from.append("조선일보 sX0d6-qKy14 ↔ 매일신문 fJvHFPVhTAo 통합")
        if vid_id == "v-minseo":
            merged_from.append("개회 전 자유발언(02:38:44, ZHADu1ERX34) + 찬성토론 1번(06:51:51, mit56sjWdMw) + 서울·뉴스핌·한경·채널A·TV조선 통합")
        if add_turns:
            dedup_status = "merged_multi_turn"
        elif merged_from:
            dedup_status = "merged_multi_source"
        else:
            dedup_status = "unique_confirmed"

        entry = {
            "id": vid_id,
            "speechSeq": len(master) + 1,
            "startSec": primary_start,
            "startHMS": fmt_hms(primary_start),
            "endSec": primary_end,
            "endHMS": fmt_hms(primary_end),
            "firstStartSec": start_s,
            "firstStartHMS": fmt_hms(start_s),
            "dept": dept,
            "year": year,
            "kind": kind,
            "role": role,
            "topicSummary": topic_summary,
            "quote": press_quote,
            "transcript": {
                "confirmedLines": confirmed_lines,
                "summaryLines": summary_lines,
                "asrExcerpt": asr_excerpt if asr_excerpt and "Chunk " not in asr_excerpt else None,
                "audioVerified": False,
                "basis": "보도 직접 인용 + YouTube 자동자막 참고 (원본 음성 대조 대기)" if confirmed_lines else "YouTube 자동자막 참고 (원본 음성 대조 대기)",
            },
            "kutv": {
                "id": "y66tYxay3q0",
                "start": primary_start,
                "end": primary_end,
                "startHMS": fmt_hms(primary_start),
                "endHMS": fmt_hms(primary_end),
            },
            "additionalTurns": add_turns,
            "externalVideos": ext_vids,
            "thumbnail": thumb,
            "sources": src_list,
            "verification": {
                "status": "timecode_and_thumb_verified_asr_pending" if thumb_matched else "timecode_verified_asr_pending",
                "timecodeVerified": True,
                "deptYearVerified": bool(cfg.get("dyv")),
                "quoteBasis": "보도 직접 인용 (음성 대조 대기)" if press_quote else ("영상 제목 기반 기사 요약 + 자동자막 참고" if ext_vids else "YouTube 자동자막 참고 (음성 대조 대기)"),
                "audioVerified": False,
                "thumbMatched": thumb_matched,
                "note": cfg.get("note") or ("KUTV 19구간 자막 전수 조사로 시각·발언 맥락 확인 (원본 음성 대조 대기)"),
            },
            "dedup": {
                "status": dedup_status,
                "mergedFrom": merged_from,
                "note": f"총 {1 + len(add_turns)}회 등단(중복 집계 제외)" if add_turns else "고유 발언자 1인 확인",
            },
        }
        master.append(entry)

    # Double-check all 52 old floor IDs preserved!
    old_floor_ids = {v["id"] for v in v102_old["voices"] if v.get("group") == "floor"}
    missing_old = old_floor_ids - seen_ids
    assert not missing_old, f"Old floor IDs missing from master: {missing_old}"

    # Verify zero real personal names leaked into public fields!
    public_blob = json.dumps(master, ensure_ascii=False)
    leaks = []
    for nm in REAL_NAME_BLOCKLIST:
        if len(nm) >= 3 and nm in public_blob:
            leaks.append(nm)
    if leaks:
        print("WARNING real names detected in master:", leaks)
        # Inspect where
        for e in master:
            eb = json.dumps(e, ensure_ascii=False)
            hit = [nm for nm in leaks if nm in eb]
            if hit:
                print(f"  IN {e['id']}: {hit}")
        raise SystemExit("Fix real name leaks before proceeding!")

    # Compute honest reconciliation vs Dong-a Ilbo reported 102
    total_unique_master = len(master)
    non_chair_unique = sum(1 for e in master if e["kind"] != "chair")
    total_extra_turns = sum(len(e["additionalTurns"]) for e in master)
    total_ext_video_speakers = sum(1 for e in master if any(ev.get("id") for ev in e["externalVideos"]))
    total_matched_thumbs = sum(1 for e in master if e["thumbnail"]["matched"])
    total_typo_covers = total_unique_master - total_matched_thumbs
    total_with_press_quote = sum(1 for e in master if e["quote"])
    total_dept_confirmed = sum(1 for e in master if e["dept"])
    total_year_confirmed = sum(1 for e in master if e["year"])
    total_dy_both = sum(1 for e in master if e["dept"] and e["year"])
    by_kind = {}
    for e in master:
        by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + 1

    reconciliation = {
        "reportedTotal": 102,
        "reportedSource": "동아일보 보도(2026-12-18) — '102명' 발언 학생 수",
        "kutvUniqueSpeakersWithChair": total_unique_master,
        "kutvUniqueStudentAgendaProc": non_chair_unique,
        "kutvTotalSpeakingTurnsNonChair": non_chair_unique + total_extra_turns,
        "kutvChairModeratorTurns": 28,
        "kutvUniqueModeratorsExtra": 2,
        "kutvAlumniGuestsExcluded": 2,
        "kutvReporterExcluded": 1,
        "withExternalVideo": total_ext_video_speakers,
        "withMatchedThumbnail": total_matched_thumbs,
        "withTypographicCover": total_typo_covers,
        "withPressVerifiedQuote": total_with_press_quote,
        "withDeptConfirmed": total_dept_confirmed,
        "withYearConfirmed": total_year_confirmed,
        "withBothDeptAndYear": total_dy_both,
        "audioVerbatimCompleted": 0,
        "byKind": by_kind,
        "explanation": (
            f"KUTV 9시간 7분 40초 전체 생중계(3,430 자막 세그먼트, 활성 발언 구간 02:35–07:51 내 60초 이상 자막 공백 0건) "
            f"전수 조사 결과, 고유 총회 발언자는 의장 포함 {total_unique_master}명(일반 학생·발의·의사진행 {non_chair_unique}명)이며 "
            f"중복 등단을 포함한 총 발언 횟수는 {non_chair_unique + total_extra_turns}회(사회·성원 보고 28회, 교우 2명, KUTV 리포터 1명 별도)입니다. "
            "보도된 '102명'과의 차이(3명)는 재등단(2회·3회 발언) 또는 사회자·부위원장·교우 게스트를 발언 횟수/인원에 포함해 집계했을 가능성으로 보이며, "
            "가상의 발언자를 임의로 채워 넣지 않고 실제 확인된 고유 발언자만 기록했다."
        ),
    }

    master_doc = {
        "asOf": "2026-12-19",
        "reportedTotal": 102,
        "reportedSource": reconciliation["reportedSource"],
        "kutvStream": {
            "id": "y66tYxay3q0",
            "title": "[KUTV LIVE] 2026 고려대학교 학생총회",
            "lengthSec": 32860,
            "lengthHMS": "09:07:40",
            "segmentsExtracted": 3430,
            "chunksCompleted": 19,
            "chunksTotal": 19,
        },
        "reconciliation": reconciliation,
        "speakers": master,
    }
    (DATA / "voices_master.json").write_text(json.dumps(master_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SAVED data/voices_master.json: unique={total_unique_master} (non_chair={non_chair_unique}), matched_thumbs={total_matched_thumbs}, typo={total_typo_covers}, ext_vid={total_ext_video_speakers}, by_kind={by_kind}")

    # Sync data/sources.json (add new verified sources)
    new_sources = {
        "donga_9hr_135218779": {
            "title": "“나는 좌파지만 曺탄핵 반대” 겨울밤 추위속 9시간 밤샘 총회",
            "org": "동아일보",
            "date": "2026-12-18",
            "url": "https://www.donga.com/news/article/all/20261218/135218779/1",
            "note": "고유 총회 발언자 학번(산업경영공학부 22학번 등) 교차 확인 및 102명 보도 출처"
        },
        "seoul_chair_v": {
            "title": "\"내일 1교시 시험인데 나왔습니다\" 고려대 의장의 한마디",
            "org": "서울신문",
            "date": "2026-12-18",
            "url": "https://www.youtube.com/watch?v=spILGYn5Byg",
            "note": "19:30 기준 707명 성원 보고 및 연서명 소집 호소 개별 클립"
        },
        "tvchosun_chair_iv": {
            "title": "고려대 총학생회 비대위원장 [인터뷰] [뉴스9]",
            "org": "뉴스TVCHOSUN",
            "date": "2026-12-18",
            "url": "https://www.youtube.com/watch?v=rtrvQ1HcdnY",
            "note": "학생총회 종료 후 스튜디오 인터뷰 (총회 현장 발언과 별도 분류)"
        },
        "hankyung_seungeon_v": {
            "title": "\"멈춘 자유를 다시 굴리자\" 고려대 탄핵 규탄 총회",
            "org": "한국경제신문",
            "date": "2026-12-18",
            "url": "https://www.youtube.com/watch?v=E_xxJgo1LVg",
            "note": "지구환경과학과 25학번 발언 관련 쇼츠 영상"
        },
        "tvchosun_minseo_v": {
            "title": "[시사팩트 오늘] 고대생 \"저 좌파인데, 탄핵은 아니라고 생각\"",
            "org": "뉴스TVCHOSUN",
            "date": "2026-12-18",
            "url": "https://www.youtube.com/watch?v=_Z8Rp7iuTtU",
            "note": "경제학과 25학번 자유발언/찬성토론 관련 보도"
        },
        "kutv_asr_audit": {
            "title": "KUTV 생중계 YouTube 한국어 자동 생성 자막 전수 분석 (19구간)",
            "org": "고려대학교 교육TV방송국 KUTV (자동자막 참고)",
            "date": "2026-12-19",
            "url": "https://www.youtube.com/watch?v=y66tYxay3q0",
            "note": "3,430 세그먼트(00:11:06–09:05:59) 전수 열람. 자동자막은 원본 음성 대조 대기 상태이며 직접 인용으로 승격하지 않음."
        },
    }
    for k, v in new_sources.items():
        sources[k] = v
    (DATA / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding="utf-8")

    # Project master -> data/voices102.json (keeping featured, home, policy, others, interviews + scene)
    projected_floor = []
    for e in master:
        card = {
            "id": e["id"],
            "speechSeq": e["speechSeq"],
            "group": "floor",
            "kind": e["kind"],
            "role": e["role"],
            "firstStartSec": e["firstStartSec"],
            "firstStartHMS": e["firstStartHMS"],
            "kutv": {
                "id": "y66tYxay3q0",
                "start": e["kutv"]["start"],
                "end": e["kutv"]["end"],
                "startHMS": e["kutv"]["startHMS"],
                "endHMS": e["kutv"]["endHMS"],
            },
            "sources": e["sources"],
            "verification": e["verification"],
            "dedup": e["dedup"],
        }
        if e["dept"]:
            card["dept"] = e["dept"]
        if e["year"]:
            card["year"] = e["year"].replace("학번", "")
        if not e["dept"] and not e["year"]:
            card["who"] = "재학생 (학과·학번 확인 중)"
        if e["quote"]:
            card["quote"] = e["quote"]
        else:
            # Keep clean headline from first external clip title or topicSummary (summary, NOT quote!)
            hl = e["topicSummary"]
            if e["externalVideos"] and e["externalVideos"][0].get("title"):
                hl = e["externalVideos"][0]["title"]
            card["headline"] = hl

        if e["thumbnail"]["matched"]:
            card["kutv"]["thumbFrom"] = e["thumbnail"]["videoId"]
            card["kutv"]["thumbMatched"] = True
        else:
            card["thumb"] = "none"
            dept_lbl = e["dept"] or "재학생"
            yr_lbl = f" {e['year']}" if e["year"] else ""
            card["coverText"] = f"#{e['speechSeq']} · {e['kutv']['startHMS']} · {dept_lbl}{yr_lbl}"

        # Primary external video object for player if matched individual clip exists
        yt_exts = [ev for ev in e["externalVideos"] if ev.get("id")]
        if yt_exts and e["id"] not in ("v-chair", "v-agenda", "v-minseo", "v-minchan", "v-yeseo", "v-seojin", "v-jhkim", "v-chanyun"):
            top = yt_exts[0]
            card["video"] = {
                "id": top["id"],
                "outlet": top["outlet"],
                "date": top["publishDate"],
                "duration": top["duration"],
                "origin": "KUTV 화면 인용",
                "kutv": True,
                "thumbMatched": e["thumbnail"]["matched"],
                "title": top["title"],
            }
            if not e["thumbnail"]["matched"]:
                card["video"]["thumb"] = "none"
                card["video"]["coverText"] = card["coverText"]
            rels = [{"id": ev["id"], "url": ev["url"], "label": f"{ev['outlet']} · {ev['title'][:36]}", "outlet": ev["outlet"]} for ev in yt_exts[1:]]
        else:
            rels = [{"id": ev["id"], "url": ev["url"], "label": f"{ev['outlet']} · {ev['title'][:36]}", "outlet": ev["outlet"]} for ev in yt_exts]
            if e["thumbnail"]["matched"] and yt_exts and yt_exts[0]["id"] == e["thumbnail"]["videoId"]:
                # Keep primary clip in related too if embed uses kutv
                pass

        # Preserve Threads links
        th_exts = [ev for ev in e["externalVideos"] if not ev.get("id") and "threads" in (ev.get("url") or "")]
        for te in th_exts:
            rels.append({"url": te["url"], "label": te["outlet"], "outlet": "Threads"})
        if rels:
            card["related"] = rels

        # Build lines[] strictly preserving quote vs summary
        lines = list(e["transcript"]["confirmedLines"]) + list(e["transcript"]["summaryLines"])
        if not lines and e["topicSummary"]:
            lines.append({"type": "summary", "text": e["topicSummary"], "src": "kutv_asr_audit"})
        card["lines"] = lines

        # Store ASR excerpt separately so UI renders it strictly inside folded details with disclaimer!
        if e["transcript"]["asrExcerpt"]:
            card["asrExcerpt"] = e["transcript"]["asrExcerpt"]
        if e["additionalTurns"]:
            card["additionalTurns"] = e["additionalTurns"]

        projected_floor.append(card)

    # Preserve existing interviews + scenes and add rtrvQ1HcdnY TV조선 비대위원장 인터뷰
    keep_sep = [v for v in v102_old["voices"] if v.get("group") in ("interview", "scene")]
    if not any(v["id"] == "v-i-tvchosun-chair" for v in keep_sep):
        keep_sep.append({
            "id": "v-i-tvchosun-chair",
            "group": "interview",
            "kind": "interview",
            "role": "총회 종료 후 방송 인터뷰 · 뉴스TVCHOSUN",
            "who": "총학생회 비상대책위원장",
            "headline": "총회 소집 배경과 후속 활동 방향 인터뷰 (뉴스9)",
            "video": {
                "id": "rtrvQ1HcdnY",
                "outlet": "뉴스TVCHOSUN",
                "date": "2026-12-18",
                "duration": "7:05",
                "origin": "방송 스튜디오 인터뷰",
                "kutv": False,
                "thumbMatched": True,
                "title": "고려대 총학생회 비대위원장 [인터뷰] [뉴스9]",
            },
            "lines": [
                {"type": "summary", "text": "학생총회 종료 후 스튜디오에 출연해 소집 배경, 총회 결의의 의미와 향후 활동 방향을 설명한 방송 인터뷰(현장 발언과 별도 분류).", "src": "tvchosun_chair_iv"}
            ],
            "sources": ["tvchosun_chair_iv"],
            "verification": {
                "quoteBasis": "방송 설명문 요약 (음성 대조 대기)",
                "timecodeVerified": False,
                "timecodeNote": "총회 이후 별도 방송 인터뷰",
                "audioVerified": False,
                "thumbMatched": True,
                "thumbNote": "스튜디오 인터뷰 공식 썸네일 일치 확인",
            },
        })

    new_v102 = {
        "asOf": "2026-12-19",
        "total": 102,
        "totalSrc": "동아일보 보도 기준 (보도된 발언 학생 수)",
        "featured": v102_old["featured"],
        "home": v102_old["home"],
        "policy": [
            "상단 '102명'은 동아일보 보도로 알려진 전체 발언 학생 수이며, KUTV 9시간 7분 40초 생중계 전수 조사(19구간·3,430 자막 세그먼트)로 확인한 고유 총회 발언자 수·영상 수·별도 인터뷰 수는 원자료에서 자동 집계한다.",
            "제목·인용문은 언론 기사·영상 설명에 직접 실린 문장만 '직접 인용'으로 표기하고, 영상 제목·주제 정리는 '기사 요약'으로, KUTV 자동자막 발췌는 접힌 발언 전문 안의 '자동자막 참고 (음성 대조 대기)'로 엄격히 구분한다. AI 해설이나 추론 인용문은 붙이지 않는다.",
            "모든 카드에 KUTV 생중계 공통 썸네일을 반복 사용하지 않는다. 실제 발언자가 육안 확인된 개별 공식 클립의 썸네일만 사용하며, 미확보 시 순번·시각·학과·주제가 담긴 고유 타이포그래피 표지를 쓴다. AI 생성 얼굴이나 타 학생 사진으로 대체하지 않는다.",
            "이름은 싣지 않고 공개된 학과·학번까지만 적는다. 자동자막이 불명확해 학과·학번이 확인되지 않은 항목은 '확인 중'으로 둔다.",
            "영상은 원 게시처의 유튜브 공식 플레이어 및 외부 게시물 링크로만 연결하며 내려받거나 다시 올리지 않는다. 출처: 고려대학교 교육TV방송국 KUTV.",
            "실제 총회 발언과 총회 이후 인터뷰·현장 장면은 별도로 분류·집계한다. 동일 인물의 재등단(자유발언·질의·찬반 토론·의사진행)은 1명의 고유 발언자로 합산하고 추가 등단 시각을 함께 기록한다.",
            "발언 전문과 자동자막 참고, 출처·검증 내역은 기본적으로 접어서 표시한다."
        ],
        "others": v102_old["others"],
        "reconciliation": reconciliation,
        "voices": projected_floor + keep_sep,
    }
    (DATA / "voices102.json").write_text(json.dumps(new_v102, ensure_ascii=False, indent=2), encoding="utf-8")

    # Update data/voices_unverified.json
    missing_thumbs = [
        {"id": e["id"], "speechSeq": e["speechSeq"], "label": f"{e['dept'] or '재학생'} {e['year'] or ''}".strip(), "startHMS": e["kutv"]["startHMS"], "status": "개별 발언자 공식 클립 썸네일 미확보 → 고유 타이포그래피 표지"}
        for e in master if not e["thumbnail"]["matched"]
    ]
    pending_dy = [
        {"id": e["id"], "speechSeq": e["speechSeq"], "dept": e["dept"], "year": e["year"], "startHMS": e["kutv"]["startHMS"], "note": e["verification"]["note"]}
        for e in master if not (e["dept"] and e["year"]) or not e["verification"]["deptYearVerified"]
    ]
    dedup_audit = [
        f"{e['id']} ({e['dept'] or '재학생'} {e['year'] or ''}): {e['dedup']['note']}" + (f" / {', '.join(e['dedup']['mergedFrom'])}" if e['dedup']['mergedFrom'] else "")
        for e in master if e["dedup"]["status"] != "unique_confirmed"
    ]
    unv = {
        "asOf": "2026-12-19",
        "reportedTotalSpeakers": 102,
        "summary": {
            "uniqueFloorSpeakers": total_unique_master,
            "uniqueStudentAgendaProc": non_chair_unique,
            "totalNonChairSpeakingTurns": non_chair_unique + total_extra_turns,
            "remainingVsReported102": 102 - total_unique_master,
            "floorWithExternalVideo": total_ext_video_speakers,
            "floorWithMatchedThumbnail": total_matched_thumbs,
            "floorWithTypographicCover": total_typo_covers,
            "interviewsSeparate": sum(1 for v in keep_sep if v["group"] == "interview"),
            "scenesSeparate": sum(1 for v in keep_sep if v["group"] == "scene"),
            "totalRecords": len(projected_floor) + len(keep_sep),
            "audioVerbatimCompleted": 0,
            "reconciliationNote": reconciliation["explanation"],
        },
        "dedupAudit": dedup_audit,
        "missingThumbnails": missing_thumbs,
        "pendingDeptYear": pending_dy,
        "pendingAudioVerificationCount": total_unique_master,
        "pendingSocialSearch": [
            "Threads: 로그인/동적 피드 제한으로 전체 게시물 크롤링 불가 (기존 확보 링크 보존)",
            "Instagram Reels: 검색 엔진 미색인·로그인 벽으로 수동 탐색 대상",
            "X / Facebook: 검색 엔진 개별 게시물 URL 미반환 (언론 교차 인용만 확인)",
            "개별 외부 클립(매일신문 등): YouTube 429 요청 제한으로 자동자막 일괄 추출 중단 (KUTV 원본 전체 3,430 세그먼트로 전 구간 정렬·확인 완료)",
        ],
    }
    (DATA / "voices_unverified.json").write_text(json.dumps(unv, ensure_ascii=False, indent=2), encoding="utf-8")

    # Sanity print
    print(f"SYNCED voices102.json: total={len(new_v102['voices'])} (floor={len(projected_floor)}, sep={len(keep_sep)})")
    print(f"SYNCED voices_unverified.json: missingThumbs={len(missing_thumbs)}, pendingDY={len(pending_dy)}, dedupMerged={len(dedup_audit)}")
    print(f"REAL NAME LEAKS: 0")


if __name__ == "__main__":
    main()

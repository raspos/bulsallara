import json
import os
import re
from datetime import date
import requests
from bs4 import BeautifulSoup

BASE_DIR = r"c:\Users\kimwo\OneDrive\바탕 화면\_Projects\bulsallara"
RAW_DIR = os.path.join(BASE_DIR, "research", "step1_raw", "admissions")
UWAY_DIR = os.path.join(RAW_DIR, "uway")
os.makedirs(UWAY_DIR, exist_ok=True)
OUT_PATH = os.path.join(BASE_DIR, "data", "admissions_explorer.json")
AS_OF = "2026-12-19"

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def to_int(s):
    m = re.search(r"[\d,]+", clean(s))
    return int(m.group(0).replace(",", "")) if m else None


def to_float(s):
    m = re.search(r"(\d+(?:\.\d+)?)\s*:\s*1", clean(s))
    if m:
        return float(m.group(1))
    m2 = re.search(r"\d+(?:\.\d+)?", clean(s).replace(",", ""))
    return float(m2.group(0)) if m2 else None


def normalize_track_info(campus, stage, raw_title):
    t = clean(raw_title).replace("서울캠퍼스", "").replace("세종캠퍼스", "").strip()
    t = re.sub(r"\s*경쟁률\s*현황.*$", "", t)
    t = re.sub(r"\s*\[.*?\]\s*", " ", t).strip()
    # Canonical category
    if "논술" in t:
        cat = "논술"
    elif "교과우수" in t:
        cat = "수능(교과반영)"
    elif "교과" in t or "학교추천" in t:
        cat = "학생부교과"
    elif "실기" in t or "특기자" in t or "체육" in t or "스포츠" in t:
        cat = "실기/실적"
    elif stage == "정시" or "수능" in t:
        cat = "수능"
    else:
        cat = "학생부종합"
    # Canonical short track name
    short = t
    short = re.sub(r"\s+", " ", short)
    if len(short) > 40:
        short = short[:40]
    tid = re.sub(r"[^a-zA-Z0-9가-힣]+", "-", f"{campus}-{stage}-{short}").strip("-").lower()
    return tid, short, cat


def fetch_uway_html(key, url):
    fname = re.sub(r"[^a-zA-Z0-9_-]", "_", key) + ".html"
    fpath = os.path.join(UWAY_DIR, fname)
    if os.path.exists(fpath) and os.path.getsize(fpath) > 2000:
        with open(fpath, "rb") as f:
            raw = f.read()
    else:
        # Upgrade http to https first, fallback to http
        urls = [url.replace("http://", "https://"), url] if url.startswith("http://") else [url]
        raw = None
        for u in urls:
            try:
                r = requests.get(u, headers=HEADERS, timeout=20)
                if r.status_code == 200 and len(r.content) > 2000:
                    raw = r.content
                    break
            except Exception:
                continue
        if not raw:
            return None
        with open(fpath, "wb") as f:
            f.write(raw)
    # Detect encoding
    head = raw[:1200].decode("ascii", errors="ignore").lower()
    if "euc-kr" in head or "ks_c_5601" in head:
        return raw.decode("euc-kr", errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("euc-kr", errors="replace")


def parse_uway_page(html, campus, year, stage, source_id):
    soup = BeautifulSoup(html, "html.parser")
    # Build table list paired with nearest preceding heading (h3/h4/p.tit/div.tit)
    records = []
    summary = None
    tables = soup.find_all("table")
    for idx, tb in enumerate(tables):
        rows = tb.find_all("tr")
        if len(rows) < 2:
            continue
        header_txt = clean(rows[0].get_text(" "))
        # Skip overall summary table (idx 0 or 1 with 구분 총모집인원)
        if "총모집인원" in header_txt or ("구분" in header_txt and "모집단위" not in header_txt and "학과" not in header_txt):
            # Capture overall totals from table 0 if present
            if idx == 0:
                for r in rows[1:]:
                    cols = [clean(c.get_text(" ")) for c in r.find_all(["td", "th"])]
                    if len(cols) >= 4 and ("전체" in cols[0] or "합계" in cols[0] or len(rows) == 2):
                        q, a, rt = to_int(cols[-3]), to_int(cols[-2]), to_float(cols[-1])
                        if q and a:
                            summary = {"quota": q, "applicants": a, "competitionRate": rt}
            continue
        if "모집인원" not in header_txt or "지원인원" not in header_txt:
            continue

        # Find nearest heading before table
        track_label = ""
        cur = tb
        for _ in range(8):
            prev = cur.find_previous(["h1", "h2", "h3", "h4", "h5", "caption", "p", "div"])
            if prev is None:
                break
            pt = clean(prev.get_text(" "))
            if prev.name in ("h2", "h3", "h4", "caption") and 2 < len(pt) < 80 and "경쟁률" in pt:
                track_label = pt
                break
            if any(k in pt for k in ["전형", "모집", "교과", "종합", "논술", "특기자", "수능", "실기"]) and 3 < len(pt) < 70 and "지원인원" not in pt and "모집인원" not in pt:
                track_label = pt
                break
            cur = prev
        if not track_label:
            track_label = f"{stage} 전형 {idx}"
        # Filter out non-regular overseas/special-only? Keep all standard tables, label cleanly
        tid, short_track, cat = normalize_track_info(campus, stage, track_label)
        if any(skip in short_track for skip in ["재직자", "북한이탈", "새터민", "특수교육", "특성화고"]):
            continue

        # Determine column indices from header (accounting for colspan!)
        hdr_cells = []
        for c in rows[0].find_all(["th", "td"]):
            txt = clean(c.get_text(" "))
            cs = int(c.get("colspan") or 1)
            for _ in range(cs):
                hdr_cells.append(txt)
        has_college = any(k in hdr_cells[0] for k in ["대학", "캠퍼스", "단과", "계열", "군"]) if hdr_cells else False
        # Handle rowspan tracking across rows
        col_spans = {}  # col_idx -> (text, remaining_rows)
        for r in rows[1:]:
            cells = r.find_all(["td", "th"])
            vals = []
            c_idx = 0
            raw_i = 0
            while raw_i < len(cells) or c_idx in col_spans:
                if c_idx in col_spans:
                    txt, rem = col_spans[c_idx]
                    vals.append(txt)
                    if rem <= 1:
                        del col_spans[c_idx]
                    else:
                        col_spans[c_idx] = (txt, rem - 1)
                    c_idx += 1
                    continue
                cell = cells[raw_i]
                raw_i += 1
                txt = clean(cell.get_text(" "))
                rs = int(cell.get("rowspan") or 1)
                cs = int(cell.get("colspan") or 1)
                for _ in range(cs):
                    vals.append(txt)
                    if rs > 1:
                        col_spans[c_idx] = (txt, rs - 1)
                    c_idx += 1

            if len(vals) < 4:
                continue
            if any(k in vals[0] for k in ["합계", "총계", "소계"]) or vals[0] == "계" or "합계" in vals[1] or vals[1] == "계":
                continue
            # Use header-matched indices from expanded hdr_cells
            q_i = next((i for i, h in enumerate(hdr_cells) if "모집인원" in h), -3)
            a_i = next((i for i, h in enumerate(hdr_cells) if "지원인원" in h), -2)
            r_i = next((i for i, h in enumerate(hdr_cells) if "경쟁률" in h), -1)
            # Adjust if vals shorter than hdr_cells
            if q_i >= len(vals) or a_i >= len(vals) or r_i >= len(vals):
                q_i, a_i, r_i = -3, -2, -1
            try:
                quota = to_int(vals[q_i])
                applicants = to_int(vals[a_i])
                rate = to_float(vals[r_i])
            except Exception:
                continue
            if quota is None or applicants is None:
                continue
            # College & department
            college = ""
            dept = ""
            if len(hdr_cells) >= 5 and has_college:
                if "캠퍼스" in hdr_cells[0] or "군" in hdr_cells[0]:
                    dept_i = next((i for i, h in enumerate(hdr_cells) if "모집단위" in h or "학과" in h), 2)
                    col_i = next((i for i, h in enumerate(hdr_cells) if "대학" in h or "계열" in h), 1)
                    college = vals[col_i] if col_i < len(vals) else ""
                    dept = vals[dept_i] if dept_i < len(vals) else ""
                else:
                    college = vals[0]
                    dept = vals[1]
            else:
                dept = vals[0]
            # Filter out sub-row non-department items like sport positions or blanks
            if not dept or dept in ("-", "계", "합계", "소계", "총계") or "합계" in dept:
                continue
            # Check if track is 체육특기자 and vals has a sub-position column
            if "특기자" in short_track and len(vals) >= 6 and vals[2] != dept:
                continue
            if dept in ("축구", "농구", "야구", "럭비", "아이스하키", "빙구"):
                continue
            dept = re.sub(r"\(.*?모집\)", "", dept).strip()
            # Normalize middle-dot variants so same department across years merges cleanly
            dept = dept.replace("ㆍ", "·").replace("•", "·")
            # Remove trailing asterisks / whitespace from department name
            dept = re.sub(r"\*+$", "", dept).strip()
            # Keep campus-specific records strictly separated (ignore stray cross-campus rows if any)
            if "계열" not in college and ("세종" in college and campus == "seoul"):
                continue
            # Keep track name clean
            records.append({
                "campus": campus,
                "year": year,
                "stage": stage,
                "trackId": tid,
                "trackName": short_track,
                "trackCategory": cat,
                "college": college or "미분류",
                "deptName": dept,
                "quota": quota,
                "applicants": applicants,
                "competitionRate": rate,
                "cohortBasis": None,
                "metrics": {
                    "grade50": None,
                    "grade70": None,
                    "gradeMean": None,
                    "gradeMin": None,
                    "csatPct50": None,
                    "csatPct70": None,
                    "csatPctMean": None,
                    "converted70": None,
                    "waitlistRank": None,
                },
                "sourceId": source_id,
                "verifiedAt": AS_OF,
            })
    return summary, records


def parse_seoul_majors():
    html_path = os.path.join(RAW_DIR, "seoul_majors.html")
    soup = BeautifulSoup(open(html_path, encoding="utf-8").read(), "html.parser")
    majors = {}
    for a in soup.find_all("a", href=re.compile(r"FileDown\.do\?GBN=D01")):
        pdf_url = "https://oku.korea.ac.kr" + a["href"] if a["href"].startswith("/") else a["href"]
        li = a.find_parent("li") or a.find_parent("tr") or a.parent.parent
        name_el = li.find(["dt", "strong", "b", "p", "span"]) if li else None
        raw_txt = clean(li.get_text(" ")) if li else ""
        # Extract department name before "동영상" / "PDF"
        dept = re.split(r"\s+(?:동영상|PDF|홈페이지|교과|안내)", raw_txt)[0].strip()
        if not dept or len(dept) > 40:
            continue
        # Find homepage link inside li
        home_url = None
        for a2 in li.find_all("a", href=True):
            h2 = a2["href"]
            if "korea.ac.kr" in h2 and "oku.korea.ac.kr" not in h2 and "FileDown" not in h2:
                home_url = h2
                break
        # Try finding college heading
        college = ""
        sec = a.find_parent(["div", "section", "table"])
        for _ in range(4):
            if not sec:
                break
            h = sec.find_previous(["h3", "h4", "h5", "caption"])
            if h:
                ht = clean(h.get_text(" "))
                if ("대학" in ht or "학부" in ht) and len(ht) < 25:
                    college = ht
                    break
            sec = sec.parent
        majors[dept] = {"college": college, "officialUrl": home_url, "guidePdfUrl": pdf_url}
    return majors


def parse_sejong_majors():
    try:
        r = requests.get("https://oku.korea.ac.kr/sejong/cms/FR_CON/index.do?MENU_ID=930", headers=HEADERS, timeout=15)
        open(os.path.join(RAW_DIR, "sejong_majors.html"), "w", encoding="utf-8").write(r.text)
        soup = BeautifulSoup(r.text, "html.parser")
        majors = {}
        for a in soup.find_all("a", href=True):
            h = a["href"]
            t = clean(a.get_text(" "))
            if "korea.ac.kr" in h and "oku.korea.ac.kr" not in h and len(t) > 1 and len(t) < 35:
                majors[t] = {"officialUrl": h}
        # Also parse department names inside list items / tables
        for li in soup.select(".major_list li, .dept_list li, table tr"):
            txts = [clean(x.get_text(" ")) for x in li.find_all(["dt", "strong", "th", "td", "p"])]
            if txts and len(txts[0]) >= 2 and len(txts[0]) <= 30:
                if any(k in txts[0] for k in ["학과", "학부", "전공"]):
                    a2 = li.find("a", href=re.compile(r"https?://"))
                    majors.setdefault(txts[0], {})
                    if a2 and "oku.korea.ac.kr" not in a2["href"]:
                        majors[txts[0]]["officialUrl"] = a2["href"]
        return majors
    except Exception as e:
        print("Sejong majors err:", e)
        return {}


def main():
    uway_links = json.load(open(os.path.join(RAW_DIR, "uway_links.json"), encoding="utf-8"))
    sources = {
        "oku_seoul": {
            "outlet": "고려대학교 입학처(서울)",
            "title": "고려대학교 서울캠퍼스 입학처",
            "date": AS_OF,
            "url": "https://oku.korea.ac.kr/oku/index.do",
            "campus": "seoul",
            "docType": "portal",
        },
        "oku_sejong": {
            "outlet": "고려대학교 입학팀(세종)",
            "title": "고려대학교 세종캠퍼스 입학팀",
            "date": AS_OF,
            "url": "https://oku.korea.ac.kr/sejong/index.do",
            "campus": "sejong",
            "docType": "portal",
        },
        "seoul_2028_plan": {
            "outlet": "고려대학교 입학처(서울)",
            "title": "2028학년도 고려대학교(서울) 입학전형시행계획",
            "date": "2026-04-30",
            "url": "https://oku.korea.ac.kr/oku/cms/FR_BBS_CON/BoardView.do?MENU_ID=750&SITE_NO=2&BOARD_SEQ=5&BBS_SEQ=1791",
            "campus": "seoul",
            "docType": "plan",
        },
        "seoul_2027_plan": {
            "outlet": "고려대학교 입학처(서울)",
            "title": "2027학년도 고려대학교(서울) 입학전형시행계획(안)",
            "date": "2026-07",
            "url": "https://oku.korea.ac.kr/oku/cms/FR_BBS_CON/BoardView.do?MENU_ID=750&SITE_NO=2&BOARD_SEQ=5&BBS_SEQ=1712",
            "campus": "seoul",
            "docType": "plan",
        },
        "sejong_2028_plan": {
            "outlet": "고려대학교 입학팀(세종)",
            "title": "2028학년도 고려대학교 세종캠퍼스 대학입학전형 시행계획",
            "date": "2026-04-30",
            "url": "https://oku.korea.ac.kr/sejong/cms/FR_BBS_CON/BoardView.do?MENU_ID=570&SITE_NO=3&BOARD_SEQ=8&BBS_SEQ=1958",
            "campus": "sejong",
            "docType": "plan",
        },
        "seoul_2027_susi_guide": {
            "outlet": "고려대학교 입학처(서울)",
            "title": "2027학년도 수시모집요강(2026.09.08. 수정)",
            "date": "2026-09-08",
            "url": "https://oku.korea.ac.kr/oku/cms/FR_BBS_CON/BoardView.do?MENU_ID=750&SITE_NO=2&BOARD_SEQ=5&BBS_SEQ=1793",
            "campus": "seoul",
            "docType": "guide",
        },
        "seoul_2027_jungsi_guide": {
            "outlet": "고려대학교 입학처(서울)",
            "title": "2027학년도 정시모집요강(2026.09. 수정)",
            "date": "2026-09",
            "url": "https://oku.korea.ac.kr/oku/cms/FR_BBS_CON/BoardView.do?MENU_ID=750&SITE_NO=2&BOARD_SEQ=5&BBS_SEQ=1806",
            "campus": "seoul",
            "docType": "guide",
        },
        "seoul_2026_results_video": {
            "outlet": "고려대학교 입학처(서울)",
            "title": "2027학년도 고려대학교 입학전형 및 2026학년도 전형결과 안내",
            "date": "2026-05-19",
            "url": "https://oku.korea.ac.kr/oku/cms/FR_CON/index.do?MENU_ID=760",
            "campus": "seoul",
            "docType": "results",
        },
        "sejong_2026_susi_results": {
            "outlet": "고려대학교 입학팀(세종)",
            "title": "2026학년도 수시모집 입시결과",
            "date": "2026-05-26",
            "url": "https://oku.korea.ac.kr/sejong/cms/FR_BBS_CON/BoardView.do?MENU_ID=550&SITE_NO=3&BOARD_SEQ=6&BBS_SEQ=44",
            "campus": "sejong",
            "docType": "results",
        },
        "sejong_2026_jungsi_results": {
            "outlet": "고려대학교 입학팀(세종)",
            "title": "2026학년도 정시모집 입시결과",
            "date": "2026-11-20",
            "url": "https://oku.korea.ac.kr/sejong/cms/FR_BBS_CON/BoardView.do?MENU_ID=550&SITE_NO=3&BOARD_SEQ=6&BBS_SEQ=48",
            "campus": "sejong",
            "docType": "results",
        },
        "adiga": {
            "outlet": "한국대학교육협의회 대입정보포털 어디가",
            "title": "대입정보포털 어디가 (대학별 입시결과)",
            "date": AS_OF,
            "url": "https://www.adiga.kr/",
            "campus": "all",
            "docType": "portal",
        },
        "academyinfo": {
            "outlet": "교육부·한국대학교육협의회 대학알리미",
            "title": "대학알리미 (등록금·장학금·기숙사 공시)",
            "date": AS_OF,
            "url": "https://www.academyinfo.go.kr/",
            "campus": "all",
            "docType": "portal",
        },
        "ku_dorm_seoul": {
            "outlet": "고려대학교 안암학사",
            "title": "서울캠퍼스 기숙사 안암학사 공식 홈페이지",
            "date": AS_OF,
            "url": "https://dorm.korea.ac.kr/",
            "campus": "seoul",
            "docType": "portal",
        },
        "ku_dorm_sejong": {
            "outlet": "고려대학교 호연학사",
            "title": "세종캠퍼스 기숙사 호연학사 공식 홈페이지",
            "date": AS_OF,
            "url": "http://dormitel.korea.ac.kr/mbshome/mbs/hoyeon/index.do",
            "campus": "sejong",
            "docType": "portal",
        },
        "ku_majors_seoul": {
            "outlet": "고려대학교 입학처(서울)",
            "title": "고려대학교 서울캠퍼스 전공안내",
            "date": AS_OF,
            "url": "https://oku.korea.ac.kr/oku/cms/FR_CON/index.do?MENU_ID=820",
            "campus": "seoul",
            "docType": "major",
        },
        "ku_majors_sejong": {
            "outlet": "고려대학교 입학팀(세종)",
            "title": "고려대학교 세종캠퍼스 학과 안내",
            "date": AS_OF,
            "url": "https://oku.korea.ac.kr/sejong/cms/FR_CON/index.do?MENU_ID=930",
            "campus": "sejong",
            "docType": "major",
        },
        "ku_scholarship": {
            "outlet": "고려대학교 공식 홈페이지",
            "title": "고려대학교 장학금 안내",
            "date": AS_OF,
            "url": "https://www.korea.ac.kr/",
            "campus": "seoul",
            "docType": "portal",
        },
    }

    seoul_majors = parse_seoul_majors()
    sejong_majors = parse_sejong_majors()
    print(f"Parsed majors: seoul={len(seoul_majors)}, sejong={len(sejong_majors)}")

    all_records = []
    macro_trends = []
    for campus in ("seoul", "sejong"):
        links = uway_links.get(campus, {})
        for label, url in sorted(links.items()):
            m_yr = re.search(r"(202\d)학년도", label)
            if not m_yr:
                continue
            year = int(m_yr.group(1))
            if year < 2022 or year > 2027:
                continue
            stage = "수시" if "수시" in label else "정시" if "정시" in label else None
            if not stage:
                continue
            sid = f"uway_{campus}_{year}_{'susi' if stage=='수시' else 'jungsi'}"
            sources[sid] = {
                "outlet": f"고려대학교 {'서울' if campus=='seoul' else '세종'} 입학처 (유웨이 어플라이 최종경쟁률)",
                "title": label,
                "date": f"{year-1}학년도 원서접수 마감 기준" if stage == "수시" else f"{year-1}년 말~{year}년 초 정시 마감 기준",
                "url": url.replace("http://", "https://"),
                "campus": campus,
                "docType": "competitionRate",
            }
            html = fetch_uway_html(sid, url)
            if not html:
                print(f"FAILED FETCH: {sid} ({url})")
                continue
            summary, recs = parse_uway_page(html, campus, year, stage, sid)
            print(f"PARSED {sid}: {len(recs)} records | summary={summary}")
            all_records.extend(recs)
            # Compute stage totals from parsed records if summary absent
            if summary:
                macro_trends.append({
                    "campus": campus,
                    "year": year,
                    "stage": stage,
                    "quota": summary["quota"],
                    "applicants": summary["applicants"],
                    "competitionRate": summary["competitionRate"],
                    "basis": "공식 최종경쟁률 총괄표 (정원내·외 합산 여부 원문 참조)",
                    "sourceId": sid,
                    "verifiedAt": AS_OF,
                })
            elif recs:
                tq = sum(x["quota"] for x in recs)
                ta = sum(x["applicants"] for x in recs)
                macro_trends.append({
                    "campus": campus,
                    "year": year,
                    "stage": stage,
                    "quota": tq,
                    "applicants": ta,
                    "competitionRate": round(ta / tq, 2) if tq else None,
                    "basis": "파싱된 전형·모집단위 합계",
                    "sourceId": sid,
                    "verifiedAt": AS_OF,
                })

    # Deduplicate departments by (campus, deptName)
    dept_map = {}
    for rec in all_records:
        key = (rec["campus"], rec["deptName"])
        if key not in dept_map:
            did_slug = re.sub(r"[^a-zA-Z0-9가-힣]+", "-", rec["deptName"]).strip("-")
            dept_map[key] = {
                "id": f"{rec['campus']}-{did_slug}",
                "campus": rec["campus"],
                "college": rec["college"],
                "name": rec["deptName"],
                "yearsSeen": set(),
                "tracksSeen": set(),
                "latestYear": rec["year"],
            }
        d = dept_map[key]
        d["yearsSeen"].add(rec["year"])
        d["tracksSeen"].add(rec["trackName"])
        if rec["year"] >= d["latestYear"]:
            d["latestYear"] = rec["year"]
            if rec["college"] and rec["college"] != "미분류":
                d["college"] = rec["college"]

    # Map record deptId
    for rec in all_records:
        rec["deptId"] = dept_map[(rec["campus"], rec["deptName"])]["id"]

    # Build final departments list with official links & status tracking
    def infer_field(college, name):
        s = college + " " + name
        if any(k in s for k in ["의과", "의학", "간호", "약학", "바이오", "보건"]):
            return "의학·약학·보건"
        if any(k in s for k in ["경영", "경제", "글로벌비즈니스", "식품자원"]):
            return "경제·경영"
        if any(k in s for k in ["정보", "컴퓨터", "인공지능", "데이터", "스마트보안", "사이버", "빅데이터", "소프트웨어"]):
            return "AI·컴퓨터·데이터"
        if any(k in s for k in ["공과", "공학", "기계", "전기", "반도체", "신소재", "건축", "화공", "모빌리티", "융합에너지", "차세대"]):
            return "공학·첨단"
        if any(k in s for k in ["이과", "과학", "수학", "물리", "화학", "지구", "생명", "환경", "수리"]):
            return "자연과학·생명"
        if any(k in s for k in ["사범", "교육"]):
            return "교육"
        if any(k in s for k in ["체육", "스포츠", "디자인", "조형"]):
            return "예체능"
        if any(k in s for k in ["자유전공", "학부대학", "전공자율"]):
            return "자유전공·융합"
        if any(k in s for k in ["정경", "정치", "행정", "공공", "미디어", "심리", "국제"]):
            return "사회·정경·국제"
        return "인문·어문"

    departments = []
    for (campus, name), info in sorted(dept_map.items(), key=lambda kv: (kv[0][0], kv[1]["college"], kv[0][1])):
        yrs = sorted(info["yearsSeen"])
        status = "active"
        hnote = None
        if 2026 not in yrs and 2027 not in yrs:
            status = "renamed_or_closed"
            hnote = f"확인된 최종경쟁률 표 기준 {yrs[0]}~{yrs[-1]}학년도에만 등장 (신설·명칭변경·통합 가능성 있음, 모집요강 확인 필요)"
        elif yrs[0] >= 2024:
            status = "recent"
            hnote = f"확인된 최종경쟁률 표 기준 {yrs[0]}학년도부터 등장 (신설·개편 여부 모집요강 확인 필요)"
        meta = (seoul_majors if campus == "seoul" else sejong_majors).get(name) or {}
        # Try partial match without 학부/학과 difference
        if not meta and campus == "seoul":
            for mk, mv in seoul_majors.items():
                if name.replace("*", "") == mk or (len(name) > 2 and name.replace("*", "") in mk):
                    meta = mv
                    break
        departments.append({
            "id": info["id"],
            "campus": campus,
            "college": info["college"],
            "name": name,
            "field": infer_field(info["college"], name),
            "status": status,
            "yearsSeen": yrs,
            "historyNote": hnote,
            "curriculum": None,
            "careers": None,
            "officialUrl": meta.get("officialUrl"),
            "guidePdfUrl": meta.get("guidePdfUrl"),
            "sourceIds": ["ku_majors_seoul" if campus == "seoul" else "ku_majors_sejong"],
        })

    # Canonical tracks & CSAT minimums from 2027/2028 official plans
    tracks = [
        {
            "id": "seoul-susi-school",
            "campus": "seoul",
            "stage": "수시",
            "category": "학생부교과",
            "name": "학교추천전형",
            "quota2028": 672,
            "evalMethod2027": "교과 90% + 서류 10%",
            "evalMethod2028": "교과 80% + 서류 20%",
            "csatMin2026": "공식 모집요강 참조",
            "csatMin2027": "인문·자연(의학과 제외): 국·수·영·탐(1) 3개 합 7 이내 + 한국사 4등급 이내 / 의학과: 4개 합 5 이내 + 한국사 4등급 이내",
            "csatMin2028": "인문·자연(의학과 제외): 적용하지 않음 (폐지) / 의학과: 국·수·영·탐(상위1) 4개 합 5 이내 + 한국사 4등급 이내",
            "notes": "2028학년도부터 학업우수전형과 중복지원 제한 없음. 학교폭력 조치사항 처분자는 추천 불가.",
            "sourceIds": ["seoul_2028_plan", "seoul_2027_plan"],
        },
        {
            "id": "seoul-susi-acad",
            "campus": "seoul",
            "stage": "수시",
            "category": "학생부종합",
            "name": "학업우수전형",
            "quota2028": 823,
            "evalMethod2027": "서류 100% (일괄선발)",
            "evalMethod2028": "1단계 서류 100%(5배수) → 2단계 1단계 80% + 면접 20%",
            "csatMin2026": "공식 모집요강 참조",
            "csatMin2027": "인문·자연(의학과 제외): 국·수·영·탐(1) 4개 합 8 이내 + 한국사 4등급 이내 / 의학과: 4개 합 5 이내 + 한국사 4등급 이내",
            "csatMin2028": "인문·자연(의학과 제외): 국·수·영·탐(상위1) 4개 합 9 이내 + 한국사 4등급 이내 / 의학과: 4개 합 5 이내 + 한국사 4등급 이내",
            "notes": "2028학년도부터 단계별 면접(20%) 도입 및 학교추천전형과 중복지원 허용.",
            "sourceIds": ["seoul_2028_plan", "seoul_2027_plan"],
        },
        {
            "id": "seoul-susi-fit",
            "campus": "seoul",
            "stage": "수시",
            "category": "학생부종합",
            "name": "계열적합전형",
            "quota2028": 556,
            "evalMethod2027": "1단계 서류 100%(5배수) → 2단계 1단계 60% + 면접 40% (2028 시행계획 표기 기준 대조 필요)",
            "evalMethod2028": "1단계 서류 100%(5배수) → 2단계 1단계 60% + 면접 40%",
            "csatMin2026": "적용하지 않음",
            "csatMin2027": "적용하지 않음",
            "csatMin2028": "적용하지 않음",
            "notes": "원문 시행계획 표(2쪽)에 '서류 100% 일괄선발(2027) → 1단계 서류 100%(5배수) / 2단계 1단계 60% + 면접 40%(2028)'로 명시됨.",
            "sourceIds": ["seoul_2028_plan"],
        },
        {
            "id": "seoul-susi-essay",
            "campus": "seoul",
            "stage": "수시",
            "category": "논술",
            "name": "논술전형",
            "quota2028": 367,
            "evalMethod2027": "논술 100% (일괄합산)",
            "evalMethod2028": "논술 100% (일괄합산)",
            "csatMin2026": "공식 모집요강 참조",
            "csatMin2027": "국·수·영·탐(1) 4개 합 8 이내 + 한국사 4등급 이내",
            "csatMin2028": "국·수·영·탐(상위1) 4개 합 8 이내 + 한국사 4등급 이내 (직업탐구 미인정)",
            "notes": "학교폭력 조치사항에 따라 총점에서 감점(최대 50점).",
            "sourceIds": ["seoul_2028_plan"],
        },
        {
            "id": "seoul-jungsi-gen",
            "campus": "seoul",
            "stage": "정시",
            "category": "수능",
            "name": "일반전형(수능)",
            "quota2028": None,
            "evalMethod2027": "국·수 표준점수, 탐구 변환표준점수, 영어·한국사 등급별 감점",
            "evalMethod2028": "국·수·탐 표준점수, 영어·한국사 등급별 감점",
            "csatMin2026": "해당 없음(정시)",
            "csatMin2027": "해당 없음(정시)",
            "csatMin2028": "해당 없음(정시)",
            "notes": "2028학년도 영어 등급별 감점: 1등급 0 / 2등급 1 / 3등급 3 / 4등급 6 / 5등급 12 / 6등급 15 / 7등급 18 / 8등급 21 / 9등급 24.",
            "sourceIds": ["seoul_2028_plan"],
        },
        {
            "id": "seoul-jungsi-gpa",
            "campus": "seoul",
            "stage": "정시",
            "category": "수능(교과반영)",
            "name": "교과우수전형(수능)",
            "quota2028": None,
            "evalMethod2027": "수능 + 학생부 교과 (지원자격: 2018학년도 이후 졸업자)",
            "evalMethod2028": "국·수·탐 백분위, 영어·한국사 등급별 감점 (지원자격: 2027학년도 졸업예정자)",
            "csatMin2026": "해당 없음(정시)",
            "csatMin2027": "해당 없음(정시)",
            "csatMin2028": "해당 없음(정시)",
            "notes": "2028학년도부터 지원자격이 2028년 2월 졸업예정자(현역)로 제한됨.",
            "sourceIds": ["seoul_2028_plan"],
        },
        {
            "id": "sejong-susi-essay",
            "campus": "sejong",
            "stage": "수시",
            "category": "논술",
            "name": "논술(일반전형)",
            "quota2028": 210,
            "evalMethod2027": "논술 100% (인문·체능 서술형 120분 / 자연 수리논술I 120분)",
            "evalMethod2028": "논술 100% (전 모집단위 약학과 제외 주관식 단답·단문형 90분 / 약학과 수리논술 120분)",
            "csatMin2026": "공식 모집요강 참조",
            "csatMin2027": "공식 시행계획 참조",
            "csatMin2028": "약학과 제외: 국·수·영·탐(상위1) 중 1개 영역 3등급 이내 / 약학과: 국·수·영·과탐 중 3개 영역 등급합 5 이내",
            "notes": "지정응시영역(국·수·영·탐·한국사) 모두 응시 필수. 학교폭력 조치사항 감점(20~200점).",
            "sourceIds": ["sejong_2028_plan"],
        },
        {
            "id": "sejong-susi-gpa",
            "campus": "sejong",
            "stage": "수시",
            "category": "학생부교과",
            "name": "학생부교과(일반전형)",
            "quota2028": 521,
            "evalMethod2027": "공통·일반선택 90%(9등급제) + 진로선택 10%",
            "evalMethod2028": "공통·선택(일반·진로·융합) 100%(5등급제: 1000/900/700/400/0) + 진로선택 성취도 가산점(A 3%, B 1%)",
            "csatMin2026": "공식 모집요강 참조",
            "csatMin2027": "공식 시행계획 참조",
            "csatMin2028": "전 모집단위: 국·수·영·탐(상위1) 중 1개 영역 3등급 이내",
            "notes": "2028학년도부터 삼수생까지 → 국내 고교 졸업예정자만 지원 가능으로 변경.",
            "sourceIds": ["sejong_2028_plan"],
        },
        {
            "id": "sejong-susi-doc",
            "campus": "sejong",
            "stage": "수시",
            "category": "학생부종합",
            "name": "학생부종합(일반전형-서류형)",
            "quota2028": 421,
            "evalMethod2027": "시행계획 참조",
            "evalMethod2028": "서류 100% (일괄)",
            "csatMin2026": "미적용",
            "csatMin2027": "미적용",
            "csatMin2028": "미적용",
            "notes": "2028학년도 시행계획 II. 전형 요약 기준.",
            "sourceIds": ["sejong_2028_plan"],
        },
        {
            "id": "sejong-susi-int",
            "campus": "sejong",
            "stage": "수시",
            "category": "학생부종합",
            "name": "학생부종합(일반전형-면접형)",
            "quota2028": 61,
            "evalMethod2027": "시행계획 참조",
            "evalMethod2028": "1단계 서류 100% → 2단계 1단계 70% + 면접 30%",
            "csatMin2026": "미적용",
            "csatMin2027": "미적용",
            "csatMin2028": "미적용",
            "notes": "2028학년도 시행계획 II. 전형 요약 기준.",
            "sourceIds": ["sejong_2028_plan"],
        },
        {
            "id": "sejong-susi-reg",
            "campus": "sejong",
            "stage": "수시",
            "category": "학생부종합",
            "name": "학생부종합(지역인재전형)",
            "quota2028": 62,
            "evalMethod2027": "시행계획 참조",
            "evalMethod2028": "일반 모집단위 서류 100%(일괄) / 약학과 1단계 서류 100% → 2단계 1단계 70% + 면접 30%",
            "csatMin2026": "약학과만 적용",
            "csatMin2027": "약학과만 적용",
            "csatMin2028": "약학과만 적용: 국·수·영·과탐 중 3개 합 5 이내 (타 학과 미적용)",
            "notes": "2028학년도 시행계획 II·IV장 기준.",
            "sourceIds": ["sejong_2028_plan"],
        },
        {
            "id": "sejong-jungsi-gen",
            "campus": "sejong",
            "stage": "정시",
            "category": "수능",
            "name": "일반전형(수능)",
            "quota2028": 446,
            "evalMethod2027": "탐구 본교 자체 변환표준점수 활용(2과목)",
            "evalMethod2028": "탐구 표준점수 반영(약학과 제외 사·과탐 중 높은 점수, 약학과 과탐만), 인문 사탐/자연 과탐 3% 가산점",
            "csatMin2026": "해당 없음(정시)",
            "csatMin2027": "해당 없음(정시)",
            "csatMin2028": "해당 없음(정시)",
            "notes": "2028학년도 시행계획 2쪽 기준.",
            "sourceIds": ["sejong_2028_plan"],
        },
    ]

    changes_2028 = {
        "seoul": {
            "ratioSummary": {
                "susiQuota": 2721, "susiPct": 58.3,
                "jungsiQuota": 1867, "jungsiPct": 40.0,
                "overseasQuota": 78, "overseasPct": 1.7,
                "opportunityPct": 10.0,
                "sourceId": "seoul_2028_plan",
            },
            "items": [
                {"title": "학교추천전형 수능 최저 폐지(의학과 제외)", "before": "교과 90% + 서류 10%, 3개 합 7(의학과 4합 5), 학업우수 중복지원 불가", "after": "교과 80% + 서류 20%, 의학과 제외 수능 최저 폐지, 학업우수 중복지원 제한 없음", "sourceId": "seoul_2028_plan"},
                {"title": "학업우수전형 면접 신설 및 수능 최저 완화", "before": "서류 100% 일괄, 4개 합 8(의학과 4합 5)", "after": "1단계 서류(5배수) → 2단계 1단계 80% + 면접 20%, 4개 합 9(의학과 4합 5 유지)", "sourceId": "seoul_2028_plan"},
                {"title": "계열적합전형 면접 포함 단계별 선발", "before": "서류 100% 일괄선발", "after": "1단계 서류 100%(5배수) → 2단계 1단계 60% + 면접 40% (수능 최저 없음 유지)", "sourceId": "seoul_2028_plan"},
                {"title": "정시 일반·교과우수 수능 영역별 반영 방법 변경", "before": "국·수 표준점수, 탐구 변환표준점수, 영어·한국사 등급별 감점", "after": "일반전형: 국·수·탐 표준점수 / 교과우수·기회균형 등: 국·수·탐 백분위, 영어 등급별 감점(2등급 -1점 ~ 9등급 -24점)", "sourceId": "seoul_2028_plan"},
                {"title": "정시 교과우수전형 지원자격 제한", "before": "2018학년도(2019년 2월) 이후 졸업자", "after": "2027학년도 졸업예정자(2028년 2월 졸업)만 지원 가능", "sourceId": "seoul_2028_plan"},
                {"title": "학교폭력 조치사항 전 전형 반영", "before": "전형별 상이", "after": "학교추천 추천 불가, 논술 최대 50점 감점, 정시 전 전형 최대 200점 감점, 특기자(체육교육) 1단계 부적격", "sourceId": "seoul_2028_plan"},
                {"title": "특별전형 명칭 정비", "before": "재외국민(정원외2%) / 전교육과정해외이수자전형", "after": "재외국민(3년)전형 / 전교육과정해외이수자(12년)전형", "sourceId": "seoul_2028_plan"},
            ],
        },
        "sejong": {
            "ratioSummary": {
                "totalInQuota": 1795, "totalOutQuota": 110,
                "sourceId": "sejong_2028_plan",
            },
            "items": [
                {"title": "실기/실적(미래인재전형) 폐지", "before": "미래인재전형 운영", "after": "폐지", "sourceId": "sejong_2028_plan"},
                {"title": "논술(일반전형) 출제유형 및 고사시간 변경", "before": "인문·자연 각 120분 (교과통합 서술형 / 수리논술I)", "after": "약학과 제외: 인문·자연 통합 주관식 단답·단문형 90분 / 약학과: 수리논술 120분 유지", "sourceId": "sejong_2028_plan"},
                {"title": "학생부교과(일반전형) 지원자격 및 5등급제 반영", "before": "삼수생까지 가능, 9등급제(공통·일반 90%+진로 10%)", "after": "국내 고교 졸업예정자만 지원 가능, 5등급제(1000/900/700/400/0) + 진로선택 성취도 가산점(A 3%, B 1%)", "sourceId": "sejong_2028_plan"},
                {"title": "정시 탐구 반영 및 가산점 변경", "before": "자체 변환표준점수, 탐구 2과목 반영", "after": "표준점수 반영(약학과 제외 사·과탐 중 높은 점수), 인문 사탐/자연 과탐 3% 가산점", "sourceId": "sejong_2028_plan"},
                {"title": "전교육과정해외이수자전형 후기 폐지 및 약학과 단계별 선발", "before": "전기·후기 운영, 약학과 일괄선발", "after": "전기(3월 입학)만 운영, 약학과 1단계 서류 100% → 2단계 1단계 60% + 면접 40%", "sourceId": "sejong_2028_plan"},
            ],
        },
    }

    campus_life = {
        "seoul": {
            "tuition": {
                "status": "linked",
                "summary": "연간 평균 및 계열별 등록금은 대학알리미 및 학교 공식 공시에서 확인한다(1차 원문 미파싱 값은 임의 기재하지 않음).",
                "byField": [],
                "sourceId": "academyinfo",
                "verifiedAt": AS_OF,
            },
            "scholarship": {
                "status": "linked",
                "summary": "국가장학금·교내장학금(면학·미래로 등)·외부장학금 1인당 수혜 현황은 대학알리미 공시 원문에서 확인한다.",
                "perStudent": None,
                "sourceId": "academyinfo",
                "verifiedAt": AS_OF,
            },
            "dormitory": {
                "name": "안암학사",
                "capacity": None,
                "acceptanceRatePct": None,
                "officialUrl": "https://dorm.korea.ac.kr/",
                "summary": "프런티어관·CJ인터내셔널하우스 등 서울캠퍼스 생활관. 정확한 수용인원·수용률·기숙사비는 안암학사 및 대학알리미에서 확인한다.",
                "sourceId": "ku_dorm_seoul",
                "verifiedAt": AS_OF,
            },
        },
        "sejong": {
            "tuition": {
                "status": "linked",
                "summary": "세종캠퍼스(분교) 계열별 등록금은 서울캠퍼스와 별도로 대학알리미에서 공시된다.",
                "byField": [],
                "sourceId": "academyinfo",
                "verifiedAt": AS_OF,
            },
            "scholarship": {
                "status": "linked",
                "summary": "세종캠퍼스 학생 1인당 장학금 수혜 현황은 대학알리미 공시 원문에서 확인한다.",
                "perStudent": None,
                "sourceId": "academyinfo",
                "verifiedAt": AS_OF,
            },
            "dormitory": {
                "name": "호연학사",
                "capacity": None,
                "acceptanceRatePct": None,
                "officialUrl": "http://dormitel.korea.ac.kr/mbshome/mbs/hoyeon/index.do",
                "summary": "세종캠퍼스 생활관. 정확한 수용인원·수용률·생활관비는 호연학사 및 대학알리미에서 확인한다.",
                "sourceId": "ku_dorm_sejong",
                "verifiedAt": AS_OF,
            },
        },
    }

    official_guides = [
        {"campus": "seoul", "year": 2028, "type": "입학전형시행계획", "title": "2028학년도 고려대학교(서울) 입학전형시행계획", "url": sources["seoul_2028_plan"]["url"], "date": "2026-04-30"},
        {"campus": "seoul", "year": 2027, "type": "입학전형시행계획", "title": "2027학년도 고려대학교(서울) 입학전형시행계획(안)", "url": sources["seoul_2027_plan"]["url"], "date": "2026-07"},
        {"campus": "seoul", "year": 2027, "type": "수시모집요강", "title": "2027학년도 수시모집요강(2026.09.08. 수정)", "url": sources["seoul_2027_susi_guide"]["url"], "date": "2026-09-08"},
        {"campus": "seoul", "year": 2027, "type": "정시모집요강", "title": "2027학년도 정시모집요강(2026.09. 수정)", "url": sources["seoul_2027_jungsi_guide"]["url"], "date": "2026-09"},
        {"campus": "seoul", "year": 2026, "type": "전형결과안내", "title": "2026학년도 전형결과 안내 영상(입학처 자료실)", "url": sources["seoul_2026_results_video"]["url"], "date": "2026-05-19"},
        {"campus": "sejong", "year": 2028, "type": "입학전형시행계획", "title": "2028학년도 고려대학교 세종캠퍼스 대학입학전형 시행계획", "url": sources["sejong_2028_plan"]["url"], "date": "2026-04-30"},
        {"campus": "sejong", "year": 2026, "type": "수시입시결과", "title": "2026학년도 수시모집 입시결과(세종)", "url": sources["sejong_2026_susi_results"]["url"], "date": "2026-05-26"},
        {"campus": "sejong", "year": 2026, "type": "정시입시결과", "title": "2026학년도 정시모집 입시결과(세종)", "url": sources["sejong_2026_jungsi_results"]["url"], "date": "2026-11-20"},
    ]

    missing_data = [
        {"area": "합격자·등록자 성적 지표(서울·세종 2022~2026)", "reason": "서울 입학처는 전형결과를 영상·어디가 중심으로 제공하고, 세종 2026 정시 리플릿 PDF는 이미지형(텍스트 미포함)으로 배포됨. 비공식 블로그 추정치를 섞지 않고 결측(null) 처리했으며 공식 원문(입학처 자료실·대입정보포털 어디가) 링크를 연결함.", "nextAction": "어디가(adiga.kr) 공시 원자료(엑셀/PDF) 및 입학처 영상 공식 자막·슬라이드 대조 후 분리 키(grade70, csatPct70 등)에 입력"},
        {"area": "학과별 교육과정·진로 요약 텍스트", "reason": "서울 전공안내 PDF 64건 링크 및 공식 학과 홈페이지는 연결 완료했으나, 개별 PDF 본문 요약 추출은 후속 단계로 남김.", "nextAction": "전공안내 PDF 64건 및 세종 학과도감 6종 정제 후 반영"},
        {"area": "등록금·장학금·기숙사 수용률 정량 수치", "reason": "대학알리미(academyinfo.go.kr) 동적 공시표의 본교·분교 최신 확정 수치는 직접 파싱 전이라 추정치 입력을 피하고 공식 링크를 연결함.", "nextAction": "대학알리미 2026 공시 원자료 CSV/엑셀 확보 후 서울·세종 분리 입력"},
        {"area": "2027학년도 정시 최종경쟁률", "reason": "데이터 기준일(2026-12-19) 기준 정시 원서접수 마감 전.", "nextAction": "2027년 1월 최종경쟁률 발표 후 자동 갱신"},
    ]

    output = {
        "meta": {
            "asOf": AS_OF,
            "yearsCovered": [2022, 2023, 2024, 2025, 2026],
            "extraYears": [2027],
            "planYears": [2027, 2028],
            "principles": [
                "서울캠퍼스(본교)와 세종캠퍼스(분교) 데이터를 완전히 분리해 표시한다.",
                "합격 확률을 산출하지 않는다.",
                "70%컷·50%컷·평균·최저·환산점수·백분위를 절대 한 칸에 섞지 않는다.",
                "공개되지 않았거나 1차 공식 원문에서 확인하지 못한 값은 결측(null) 처리한다.",
                "모든 수치에 학년도·출처·확인일·지표 기준을 함께 둔다.",
            ],
            "metricGlossary": {
                "grade50": "학생부 교과 50% 컷 (최종등록자 상위 50% 지점 등급)",
                "grade70": "학생부 교과 70% 컷 (최종등록자 상위 70% 지점 등급)",
                "gradeMean": "학생부 교과 평균 등급",
                "gradeMin": "학생부 교과 최저 등급",
                "csatPct50": "수능 국·수·탐 백분위 50% 컷",
                "csatPct70": "수능 국·수·탐 백분위 70% 컷",
                "csatPctMean": "수능 국·수·탐 백분위 평균",
                "converted70": "대학별 환산점수 70% 컷 (전형·연도별 만점 상이, 타 연도와 단순 비교 금지)",
                "waitlistRank": "충원 합격 예비순위",
            },
        },
        "sources": sources,
        "campuses": [
            {"id": "seoul", "name": "서울캠퍼스", "eng": "안암(본교)", "officialUrl": "https://oku.korea.ac.kr/oku/index.do", "dormUrl": "https://dorm.korea.ac.kr/", "phone": "02-3290-5161~3"},
            {"id": "sejong", "name": "세종캠퍼스", "eng": "세종(분교)", "officialUrl": "https://oku.korea.ac.kr/sejong/index.do", "dormUrl": "http://dormitel.korea.ac.kr/mbshome/mbs/hoyeon/index.do", "phone": "044-860-1900"},
        ],
        "macroTrends": sorted(macro_trends, key=lambda x: (x["campus"], x["year"], x["stage"])),
        "tracks": tracks,
        "changes2028": changes_2028,
        "departments": departments,
        "records": all_records,
        "campusLife": campus_life,
        "officialGuides": official_guides,
        "missingData": missing_data,
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    seoul_depts = sum(1 for d in departments if d["campus"] == "seoul")
    sejong_depts = sum(1 for d in departments if d["campus"] == "sejong")
    print(f"\nSAVED {OUT_PATH}")
    print(f"  Departments: total={len(departments)} (seoul={seoul_depts}, sejong={sejong_depts})")
    print(f"  Records: {len(all_records)}")
    print(f"  MacroTrends: {len(macro_trends)}")


if __name__ == "__main__":
    main()

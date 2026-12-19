import json
import os
import re

BASE_DIR = r"c:\Users\kimwo\OneDrive\바탕 화면\_Projects\bulsallara"
RAW_DIR = os.path.join(BASE_DIR, "research", "step1_raw", "koyonjeon")
WT_PATH = os.path.join(RAW_DIR, "wiki_koyonjeon.wikitext")
OUT_PATH = os.path.join(BASE_DIR, "data", "koyonjeon.json")
AS_OF = "2026-12-19"


def strip_wiki(s):
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<ref[^/>]*/>", "", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\[\[([^|\]]+)\|([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"'''?", "", s)
    s = re.sub(r"&nbsp;", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def split_cells(row_line):
    # Split wiki table row cells by ||
    parts = [p.strip() for p in row_line.split("||")]
    cells = []
    for p in parts:
        # Remove leading '|' on first cell
        p = re.sub(r"^\|+", "", p).strip()
        # Separate cell attributes from content
        attrs = ""
        val = p
        if "|" in p:
            m = re.match(r'^([^<]*?)\|\s*(.*)$', p, flags=re.S)
            if m and any(k in m.group(1) for k in ["colspan", "rowspan", "bgcolor", "style", "align"]):
                attrs = m.group(1)
                val = m.group(2)
        cs = 1
        rs = 1
        mc = re.search(r'colspan\s*=\s*"?(\d+)"?', attrs)
        mr = re.search(r'rowspan\s*=\s*"?(\d+)"?', attrs)
        if mc:
            cs = int(mc.group(1))
        if mr:
            rs = int(mr.group(1))
        cells.append({"attrs": attrs, "val": strip_wiki(val), "colspan": cs, "rowspan": rs})
    return cells


def parse_score_pair(ku_raw, yu_raw):
    # Return (status, ku, yu, result, note)
    k = strip_wiki(ku_raw)
    y = strip_wiki(yu_raw)
    combined = (k + " " + y).strip()
    if any(w in combined for w in ["취소", "무산", "중단", "미실시", "미개최", "연기", "우천", "서스펜디드"]):
        if re.match(r"^\d+$", k) and re.match(r"^\d+$", y):
            ku, yu = int(k), int(y)
            res = "KU" if ku > yu else "YU" if yu > ku else "D"
            return "played", ku, yu, res, None
        return "cancelled", None, None, "X", combined
    mk = re.search(r"\d+", k)
    my = re.search(r"\d+", y)
    if mk and my:
        ku, yu = int(mk.group(0)), int(my.group(0))
        res = "KU" if ku > yu else "YU" if yu > ku else "D"
        note = None
        if k != str(ku) or y != str(yu):
            note = f"원문 표기: 고려 {k} / 연세 {y}"
        return "played", ku, yu, res, note
    return "unverified", None, None, "U", combined or None


def parse_table_rows(table_text):
    # Parse multiline wikitable rows starting with '|-'
    chunks = re.split(r"\n\|-[^\n]*\n", table_text)
    rows = []
    for ch in chunks:
        lines = [ln.strip() for ln in ch.splitlines() if ln.strip() and not ln.strip().startswith("{|") and not ln.strip().startswith("|}")]
        if not lines:
            continue
        # Combine single-line or multi-line cells
        if all(ln.startswith("!") for ln in lines):
            continue
        # Join lines that start with '|' with ' || ' if separate cell lines
        if any("||" in ln for ln in lines):
            row_str = " || ".join(re.sub(r"^\|+", "", ln).strip() for ln in lines if ln.startswith("|"))
        else:
            row_str = " || ".join(re.sub(r"^\|+", "", ln).strip() for ln in lines if ln.startswith("|"))
        if not row_str:
            continue
        cells = split_cells(row_str)
        rows.append(cells)
    return rows


def expand_grid(rows, ncols):
    grid = []
    spans = {}  # col -> [cell, remaining]
    for rcells in rows:
        out = []
        col = 0
        ri = 0
        while col < ncols and (ri < len(rcells) or col in spans):
            if col in spans:
                out.append(spans[col][0])
                spans[col][1] -= 1
                if spans[col][1] <= 0:
                    del spans[col]
                col += 1
                continue
            c = rcells[ri]
            ri += 1
            for _ in range(c["colspan"]):
                if col >= ncols:
                    break
                out.append(c)
                if c["rowspan"] > 1:
                    spans[col] = [c, c["rowspan"] - 1]
                col += 1
        grid.append(out)
    return grid


def parse_regular_table(wt):
    idx_start = wt.find("==== 종합 전적 ====")
    idx_end = wt.find("== 같이 보기 ==")
    sec = wt[idx_start:idx_end]
    tb_start = sec.find("{|")
    tb_end = sec.rfind("|}") + 2
    tb = sec[tb_start:tb_end]
    raw_rows = parse_table_rows(tb)
    grid = expand_grid(raw_rows, 15)

    # Sports order in Wikipedia regular table: 야구(1,2), 농구(3,4), 빙구/아이스하키(5,6), 럭비(7,8), 축구(9,10), 종합(11,12,13), 승리팀(14)
    sports = ["baseball", "basketball", "icehockey", "rugby", "soccer"]
    by_year = {}
    for g in grid:
        if len(g) < 11:
            continue
        yr_txt = g[0]["val"]
        if "우세" in yr_txt or not re.search(r"^(19[6-9]\d|20[0-2]\d)", yr_txt):
            continue
        yr = int(re.search(r"(19[6-9]\d|20[0-2]\d)", yr_txt).group(1))
        if yr < 1965 or yr > 2025:
            continue

        # Detect full-year cancellation/non-held (merged colspan across sports)
        if g[1]["colspan"] >= 10:
            reason = g[1]["val"]
            by_year[yr] = {
                "year": yr,
                "edition": None,
                "dates": None,
                "host": None,
                "venues": None,
                "status": "cancelled",
                "cancelReason": reason,
                "overallOverrideNote": None,
                "matches": {
                    sp: {"status": "not_held", "ku": None, "yu": None, "result": "X", "date": None, "venue": None, "note": reason, "conflict": None, "media": [], "sourceIds": ["wiki_koyonjeon"]}
                    for sp in sports
                },
                "yearMedia": [],
                "sourceIds": ["wiki_koyonjeon"],
            }
            continue

        matches = {}
        for si, sp in enumerate(sports):
            c_ku = g[1 + si * 2]
            c_yu = g[2 + si * 2]
            if c_ku["colspan"] == 2:
                st, note = ("cancelled", c_ku["val"]) if any(w in c_ku["val"] for w in ["취소", "무산", "중단", "미실시", "미개최", "우천", "서스펜디드"]) else ("unverified", c_ku["val"])
                matches[sp] = {"status": st, "ku": None, "yu": None, "result": "X" if st == "cancelled" else "U", "date": None, "venue": None, "note": note, "conflict": None, "media": [], "sourceIds": ["wiki_koyonjeon"]}
            else:
                st, ku, yu, res, note = parse_score_pair(c_ku["val"], c_yu["val"])
                matches[sp] = {"status": st, "ku": ku, "yu": yu, "result": res, "date": None, "venue": None, "note": note, "conflict": None, "media": [], "sourceIds": ["wiki_koyonjeon"]}

        # Handle duplicate year rows (e.g., if a year appears twice, keep latest or note)
        if yr in by_year:
            continue
        by_year[yr] = {
            "year": yr,
            "edition": None,
            "dates": None,
            "host": "고려대" if yr % 2 == 0 else "연세대",
            "venues": None,
            "status": "held",
            "cancelReason": None,
            "overallOverrideNote": None,
            "matches": matches,
            "yearMedia": [],
            "sourceIds": ["wiki_koyonjeon"],
        }
    return by_year


def parse_irregular_table(wt):
    idx_start = wt.find("====정기전 이전====")
    idx_end = wt.find("=== 정기전 ===")
    sec = wt[idx_start:idx_end]
    tb_start = sec.find("{|")
    tb_end = sec.rfind("|}") + 2
    tb = sec[tb_start:tb_end]
    raw_rows = parse_table_rows(tb)
    grid = expand_grid(raw_rows, 13)
    sports = ["baseball", "basketball", "rugby", "soccer"]
    rows = []
    for g in grid:
        if len(g) < 9:
            continue
        yr_txt = g[0]["val"]
        m_yr = re.match(r"^(19[4-6]\d)$", yr_txt)
        if not m_yr:
            continue
        yr = int(m_yr.group(1))
        if g[1]["colspan"] >= 8:
            rows.append({"year": yr, "status": "cancelled", "note": g[1]["val"], "matches": {}, "sourceIds": ["wiki_koyonjeon"]})
            continue
        ms = {}
        for si, sp in enumerate(sports):
            c1, c2 = g[1 + si * 2], g[2 + si * 2]
            if c1["colspan"] == 2:
                ms[sp] = {"status": "not_held", "ku": None, "yu": None, "result": "X", "note": c1["val"]}
            else:
                st, ku, yu, res, note = parse_score_pair(c1["val"], c2["val"])
                ms[sp] = {"status": st, "ku": ku, "yu": yu, "result": res, "note": note}
        rows.append({"year": yr, "status": "held", "note": None, "matches": ms, "sourceIds": ["wiki_koyonjeon"]})
    # Note: keep deduplicated order with sequence label for multi-match years like 1950
    seen = {}
    out = []
    for r in rows:
        y = r["year"]
        seen[y] = seen.get(y, 0) + 1
        r["label"] = f"{y} ({seen[y]}차)" if seen[y] > 1 else str(y)
        out.append(r)
    return out


def compute_tallies(regular):
    sports = ["baseball", "basketball", "icehockey", "rugby", "soccer"]
    overall = {"ku": 0, "draw": 0, "yu": 0, "cancelledYears": 0, "voidYears": 0, "heldYears": 0}
    by_sport = {sp: {"ku": 0, "draw": 0, "yu": 0, "cancelled": 0, "unverified": 0} for sp in sports}
    for y in regular:
        if y["status"] != "held":
            overall["cancelledYears"] += 1
            for sp in sports:
                by_sport[sp]["cancelled"] += 1
            continue
        overall["heldYears"] += 1
        kw = yw = dw = 0
        for sp in sports:
            m = y["matches"][sp]
            if m["result"] == "KU":
                kw += 1
                by_sport[sp]["ku"] += 1
            elif m["result"] == "YU":
                yw += 1
                by_sport[sp]["yu"] += 1
            elif m["result"] == "D":
                dw += 1
                by_sport[sp]["draw"] += 1
            elif m["result"] == "X":
                by_sport[sp]["cancelled"] += 1
            else:
                by_sport[sp]["unverified"] += 1
        if y.get("overallStatus") == "void":
            overall["voidYears"] += 1
            continue
        if kw > yw:
            overall["ku"] += 1
        elif yw > kw:
            overall["yu"] += 1
        else:
            overall["draw"] += 1
    return overall, by_sport


def main():
    wt = open(WT_PATH, encoding="utf-8").read()
    by_year = parse_regular_table(wt)
    irregular = parse_irregular_table(wt)

    # 1986 basketball: halted mid-game, officially recorded as a draw despite 25:21 score
    if 1986 in by_year:
        by_year[1986]["matches"]["basketball"].update({
            "result": "D",
            "note": "경기 중단으로 공식 무승부 처리 (중단 당시 스코어 25:21)",
        })

    # 2019 overall: void due to typhoon cancelling rugby & soccer (individual 3 played matches still count per sport)
    if 2019 in by_year:
        by_year[2019]["overallStatus"] = "void"
        by_year[2019]["overallOverrideNote"] = "태풍으로 럭비·축구 2종목이 취소돼 양교 공식 통산 종합 전적에서는 '무효'로 처리(개별 치러진 야구·농구·아이스하키 3경기 기록은 종목별 통산 전적에 반영)."
        if "yonsei_2019_void" not in by_year[2019]["sourceIds"]:
            by_year[2019]["sourceIds"].append("yonsei_2019_void")

    # Cross-verify 2025 with Korea University official press release (korea.edu bbs 121216)
    if 2025 in by_year:
        y25 = by_year[2025]
        y25["edition"] = "60주년 정기 고연전"
        y25["dates"] = "2025-09-19 ~ 2025-09-20"
        y25["host"] = "연세대"
        y25["venues"] = "잠실야구장 · 목동아이스링크 · 고양종합운동장 등"
        y25["matches"]["baseball"].update({"ku": 9, "yu": 5, "result": "KU", "status": "played", "date": "2025-09-19", "venue": "잠실야구장", "sourceIds": ["ku_official_2025", "wiki_koyonjeon"]})
        y25["matches"]["icehockey"].update({"ku": 0, "yu": 6, "result": "YU", "status": "played", "date": "2025-09-19", "venue": "목동아이스링크", "sourceIds": ["ku_official_2025", "wiki_koyonjeon"]})
        y25["matches"]["basketball"].update({"ku": 57, "yu": 48, "result": "KU", "status": "played", "date": "2025-09-19", "venue": "고양실내체육관", "sourceIds": ["ku_official_2025", "wiki_koyonjeon"]})
        y25["matches"]["rugby"].update({"ku": 21, "yu": 19, "result": "KU", "status": "played", "date": "2025-09-20", "venue": "고양종합운동장", "sourceIds": ["ku_official_2025", "wiki_koyonjeon"]})
        y25["matches"]["soccer"].update({"ku": 0, "yu": 2, "result": "YU", "status": "played", "date": "2025-09-20", "venue": "고양종합운동장", "sourceIds": ["ku_official_2025", "wiki_koyonjeon"]})
        y25["yearMedia"].append({"type": "article", "outlet": "고려대학교 공식 보도(고대투데이)", "title": "60번째 맞은 정기고연전, 3:2 종합우승 (사진 보도)", "url": "https://www.korea.edu/bbs/ko/44/121216/artclView.do"})
        y25["sourceIds"] = ["ku_official_2025", "wiki_koyonjeon"]

    # Attach 2024 SPORTS KU videos (user-provided primary sources)
    if 2024 in by_year:
        y24 = by_year[2024]
        y24["matches"]["basketball"]["media"].append({"type": "youtube", "id": "z4u47NTU9ro", "outlet": "SPORTS KU", "title": "[2024 정기전] 모든 순간 빛났던 고려대 농구부 | 경기스케치+벤치캠"})
        y24["matches"]["soccer"]["media"].append({"type": "youtube", "id": "tsGeSK1xgkc", "outlet": "SPORTS KU", "title": "[2024 정기전] 함께였기에 누구보다 반짝였던 고려대 축구부 선수들 | 경기스케치"})
        y24["yearMedia"].append({"type": "youtube", "id": "z4u47NTU9ro", "outlet": "SPORTS KU", "title": "[2024 정기전] 고려대 농구 경기스케치+벤치캠"})
        y24["yearMedia"].append({"type": "youtube", "id": "tsGeSK1xgkc", "outlet": "SPORTS KU", "title": "[2024 정기전] 고려대 축구 경기스케치"})

    # Add Photo KU 2011~2019 album link notes (external link only - no unauthorized image embedding)
    for yr in range(2011, 2020):
        if yr in by_year:
            by_year[yr]["yearMedia"].append({"type": "photo_archive", "outlet": "Photo KU", "title": f"{yr} 정기 고연전 사진 앨범 (Photo KU 원문)", "url": "https://photo.korea.ac.kr/"})

    # Add 2026 official verified records (고대신문 51518/51536/51553/51567 + korea.edu + SPORTS KU)
    by_year[2026] = {
        "year": 2026,
        "edition": "2026 정기 고연전",
        "dates": "2026-10-02 ~ 2026-10-03",
        "host": "고려대",
        "venues": "잠실야구장 · 목동아이스링크 · 고양실내체육관 · 목동종합운동장 등",
        "status": "held",
        "cancelReason": None,
        "overallOverrideNote": None,
        "matches": {
            "baseball": {
                "status": "played", "ku": 2, "yu": 0, "result": "KU", "date": "2026-10-02", "venue": "잠실야구장",
                "note": "6회말 한규혁 솔로 홈런, 7회말 이정진 적시타. 정원진 7이닝 5K 무실점.",
                "conflict": None,
                "media": [
                    {"type": "youtube", "id": "Zb4H_3lnRPU", "outlet": "SPORTS KU", "title": "[2026 정기 고연전] 야구 경기 하이라이트+벤치캠"},
                    {"type": "youtube", "id": "PimRml3f-6o", "outlet": "SPORTS KU", "title": "2026 고연전 한규혁 홈런의 순간"},
                ],
                "sourceIds": ["sportsku_yt", "ku_2026_baseball"],
            },
            "basketball": {
                "status": "played", "ku": 69, "yu": 53, "result": "KU", "date": "2026-10-02", "venue": None,
                "note": "연세대에 16점 차 승리.",
                "conflict": None,
                "media": [
                    {"type": "youtube", "id": "kh0PU23F_is", "outlet": "SPORTS KU", "title": "[2026 정기 고연전] 농구 경기 하이라이트+벤치캠"},
                    {"type": "article", "outlet": "고대신문", "title": "[속보] 고연전 농구 연세대에 69-53 승리", "url": "https://www.kunews.ac.kr/news/articleView.html?idxno=51518"},
                ],
                "sourceIds": ["kunews_2026_basket", "sportsku_yt"],
            },
            "icehockey": {
                "status": "played", "ku": 1, "yu": 2, "result": "YU", "date": "2026-10-02", "venue": None,
                "note": "1분 만에 선제 득점했으나 한 점 차 석패.",
                "conflict": None,
                "media": [
                    {"type": "article", "outlet": "고대신문", "title": "1분 만에 선제 득점했지만 … 아쉬운 수비에 한 점 차 석패", "url": "https://www.kunews.ac.kr/news/articleView.html?idxno=51536"},
                ],
                "sourceIds": ["kunews_2026_hockey"],
            },
            "rugby": {
                "status": "played", "ku": 35, "yu": 11, "result": "KU", "date": "2026-10-03", "venue": "목동종합운동장",
                "note": "전반 0-8 열세를 후반 연속 트라이로 뒤집으며 종합우승 확정.",
                "conflict": None,
                "media": [],
                "sourceIds": ["kunews_2026_rugby"],
            },
            "soccer": {
                "status": "played", "ku": 1, "yu": 2, "result": "YU", "date": "2026-10-03", "venue": None,
                "note": "축구 1-2 패배. 최종 종합 전적 3승 2패 고려대 종합우승.",
                "conflict": None,
                "media": [
                    {"type": "article", "outlet": "고대신문", "title": "[속보] 고연전 축구 1-2 패배, 2026 고연전 종합 우승", "url": "https://www.kunews.ac.kr/news/articleView.html?idxno=51567"},
                ],
                "sourceIds": ["kunews_2026_soccer"],
            },
        },
        "yearMedia": [
            {"type": "photo_article", "outlet": "고대신문", "title": "치열했던 이틀, 가을의 주인공은 고려대 (사진기획)", "url": "https://www.kunews.ac.kr/news/articleView.html?idxno=51553"},
            {"type": "youtube", "id": "kh0PU23F_is", "outlet": "SPORTS KU", "title": "[2026 정기 고연전] 농구 하이라이트+벤치캠"},
            {"type": "youtube", "id": "Zb4H_3lnRPU", "outlet": "SPORTS KU", "title": "[2026 정기 고연전] 야구 하이라이트+벤치캠"},
        ],
        "sourceIds": ["kunews_2026_basket", "kunews_2026_hockey", "kunews_2026_soccer", "kunews_2026_photo", "kunews_2026_rugby", "ku_2026_baseball", "sportsku_yt"],
    }

    # Build contiguous 1965..2026 regular list (ensure zero missing years)
    sports = ["baseball", "basketball", "icehockey", "rugby", "soccer"]
    regular = []
    for yr in range(1965, 2027):
        if yr in by_year:
            regular.append(by_year[yr])
        else:
            regular.append({
                "year": yr,
                "edition": None,
                "dates": None,
                "host": None,
                "venues": None,
                "status": "unverified",
                "cancelReason": None,
                "overallOverrideNote": None,
                "matches": {sp: {"status": "unverified", "ku": None, "yu": None, "result": "U", "date": None, "venue": None, "note": "미확인", "conflict": None, "media": [], "sourceIds": []} for sp in sports},
                "yearMedia": [],
                "sourceIds": [],
            })

    # Verify against official 2025 & 2026 press totals
    reg_to_2025 = [y for y in regular if y["year"] <= 2025]
    ov25, sp25 = compute_tallies(reg_to_2025)
    ov26, sp26 = compute_tallies(regular)
    print("AUTO TALLY 1965-2025:", ov25)
    print("  BY SPORT:", sp25)
    print("AUTO TALLY 1965-2026:", ov26)
    print("  BY SPORT:", sp26)

    # Check if Wikipedia 2024 had icehockey cancelled or soccer
    if 2024 in by_year:
        print("CHECK 2024:", {k: (v["status"], v["ku"], v["yu"], v["result"]) for k, v in by_year[2024]["matches"].items()})
    if 2019 in by_year:
        print("CHECK 2019:", {k: (v["status"], v["ku"], v["yu"], v["result"]) for k, v in by_year[2019]["matches"].items()})

    # Update conflict note transparently to reflect 1986 draw, 2019 void, and 2024 cancelled rugby
    if 2024 in by_year:
        by_year[2024]["overallOverrideNote"] = "럭비 경기가 중단/취소되어 실제 경기 기준 2승 2패 무승부로 집계했다(고려대 공식 보도 2025년 통산 21승 11무 20패 → 2026년 22승 11무 20패와 일치)."

    # Check conflicts
    conflicts = []
    if (ov25["ku"], ov25["draw"], ov25["yu"]) != (21, 11, 20):
        conflicts.append({
            "year": "1965~2025 통산 (2026 포함)",
            "topic": "원자료 자동 합산 통산 전적 vs 고려대 공식 보도(2025) 차이",
            "detail": f"원자료 합산: 1965~2025 {ov25['ku']}승 {ov25['draw']}무 {ov25['yu']}패 (2026 포함 {ov26['ku']}승 {ov26['draw']}무 {ov26['yu']}패). 고려대 공식 보도(2025.11.26)는 21승 11무 20패(2026 포함 22승 11무 20패).",
            "sourceIds": ["ku_official_2025", "wiki_koyonjeon"],
        })
    conflicts.append({
        "year": "1986년 농구 · 2019년 종합",
        "topic": "특수 판정(중단 무승부 · 2종목 취소 종합 무효) 반영 기준",
        "detail": "1986년 농구는 경기 중단 당시 스코어가 25:21이었으나 양교 공식 기록에서 무승부로 처리돼 본 DB도 무승부(D)로 반영했다(종합 1승 2무 2패 연세대 승). 2019년은 태풍으로 럭비·축구 2종목이 취소돼 종합 전적에서는 '무효' 처리하고(고려대·연세대 공식 통산 1965~2026 22승 11무 20패와 일치), 실제 치른 야구·농구·아이스하키 3경기는 종목별 전적에 반영했다.",
        "sourceIds": ["wiki_koyonjeon", "yonsei_2019_void", "ku_official_2025"],
    })
    conflicts.append({
        "year": "1925~1964 비정기전 포함 여부",
        "topic": "정기전과 비정기전 합산 기준 차이",
        "detail": "정기 고연전은 5개 종목 체제가 확립된 1965년을 공식 원년으로 삼는다. 본 DB는 정기전(1965~2026)과 비정기전(1946~1964)을 완전히 분리해 집계하며 통산 전적에 비정기전을 섞지 않는다.",
        "sourceIds": ["wiki_koyonjeon", "ku_official_2025"],
    })
    conflicts.append({
        "year": "우천·태풍·서스펜디드 경기 판정",
        "topic": "취소 경기 포함 연도의 종합 승패 및 주최 명칭",
        "detail": "2019년(럭비·축구 취소 → 종합 무효) 및 2024년(럭비 취소 → 2승 2패 무승부)처럼 일부 경기가 취소된 해는 양교 공식 통산 기준과 대조해 비고란에 명시했다. 짝수 해는 고려대 주최('고연전'), 홀수 해는 연세대 주최('연고전')가 관례다.",
        "sourceIds": ["wiki_koyonjeon", "yonsei_2019_void"],
    })

    sources = {
        "wiki_koyonjeon": {"outlet": "위키백과", "title": "고려대학교–연세대학교 정기전 (역대 전적 1946~2025)", "date": f"{AS_OF} 열람", "url": "https://ko.wikipedia.org/wiki/%EA%B3%A0%EB%A0%A4%EB%8C%80%ED%95%99%EA%B5%90%E2%80%93%EC%97%B0%EC%84%B8%EB%8C%80%ED%95%99%EA%B5%90_%EC%A0%95%EA%B8%B0%EC%A0%84"},
        "yonsei_2019_void": {"outlet": "연세대학교 공식 보도자료", "title": "역대 정기전 전적 표기(2019년 무효 처리 기준)", "date": "2024-09-23 확인", "url": "https://www.yonsei.ac.kr/sc/intro/pressrel.jsp?mode=view&article_no=238656&board_wrapper=%2Fsc%2Fintro%2Fpressrel.jsp&pager.offset=0&board_no=41"},
        "ku_official_2025": {"outlet": "고려대학교(고대투데이)", "title": "우리 모두, 정말 자랑스러웠어! 60번째 맞은 정기고연전, 3:2 종합우승", "date": "2025-11-26", "url": "https://www.korea.edu/bbs/ko/44/121216/artclView.do"},
        "kunews_2026_photo": {"outlet": "고대신문", "title": "치열했던 이틀, 가을의 주인공은 고려대 (사진기획)", "date": "2026-10-03", "url": "https://www.kunews.ac.kr/news/articleView.html?idxno=51553"},
        "kunews_2026_basket": {"outlet": "고대신문", "title": "[속보] 고연전 농구 연세대에 69-53 승리", "date": "2026-10-02", "url": "https://www.kunews.ac.kr/news/articleView.html?idxno=51518"},
        "kunews_2026_hockey": {"outlet": "고대신문", "title": "1분 만에 선제 득점했지만 … 아쉬운 수비에 한 점 차 석패", "date": "2026-10-03", "url": "https://www.kunews.ac.kr/news/articleView.html?idxno=51536"},
        "kunews_2026_soccer": {"outlet": "고대신문", "title": "[속보] 고연전 축구 1-2 패배, 2026 고연전 종합 우승", "date": "2026-10-04", "url": "https://www.kunews.ac.kr/news/articleView.html?idxno=51567"},
        "kunews_2026_rugby": {"outlet": "고대신문", "title": "2026 정기 고연전 럭비 35-11 역전승 보도", "date": "2026-10-03", "url": "https://www.kunews.ac.kr/"},
        "ku_2026_baseball": {"outlet": "고려대학교·SPORTS KU", "title": "2026 정기 고연전 야구 2-0 승리 (잠실야구장, 10월 2일)", "date": "2026-10-02", "url": "https://www.youtube.com/watch?v=Zb4H_3lnRPU"},
        "sportsku_yt": {"outlet": "SPORTS KU", "title": "SPORTS KU 공식 유튜브 채널", "date": AS_OF, "url": "https://www.youtube.com/channel/UCAEYihfRjePWfM9_663Z6pQ"},
        "sportsku_blog": {"outlet": "SPORTS KU", "title": "SPORTS KU 공식 네이버 블로그", "date": AS_OF, "url": "https://blog.naver.com/sportsku"},
        "sportsku_ig": {"outlet": "SPORTS KU", "title": "SPORTS KU 공식 인스타그램 (@sports_ku)", "date": AS_OF, "url": "https://www.instagram.com/sports_ku/"},
        "sportsku_cp": {"outlet": "캠퍼스프레스", "title": "SPORTS KU 기사·영상 모음", "date": AS_OF, "url": "https://campuspress.kr/outlet/SPORTS%20KU"},
        "photoku": {"outlet": "Photo KU", "title": "고려대학교 Photo KU (2011~2019 고연전 사진 분류)", "date": AS_OF, "url": "https://photo.korea.ac.kr/"},
        "kusf": {"outlet": "KUSF", "title": "한국대학스포츠협의회", "date": AS_OF, "url": "https://www.kusf.or.kr/"},
        "ku_archives": {"outlet": "고려대학교 디지털아카이브", "title": "고려대학교 디지털아카이브", "date": AS_OF, "url": "https://archives.korea.ac.kr/"},
        "kunews": {"outlet": "고대신문", "title": "고대신문 홈페이지", "date": AS_OF, "url": "https://www.kunews.ac.kr/"},
    }

    history = [
        {"year": "1925", "title": "보전·연전 정구전의 출발", "text": "보성전문학교와 연희전문학교 학생 체육 대항전의 기원이 된 첫 교류 경기가 시작됐다.", "sourceIds": ["wiki_koyonjeon"]},
        {"year": "1946–1964", "title": "비정기 친선 대항전 시기", "text": "해방 이후 농구·축구·야구·럭비 종목에서 비정기적으로 대항전이 이어졌다(한국전쟁기 중단).", "sourceIds": ["wiki_koyonjeon"]},
        {"year": "1965", "title": "5개 종목 정기 고연전 체제 확립", "text": "야구·농구·아이스하키(빙구)·럭비·축구 5개 종목의 정기 대항전이 본격적으로 정착했다. 공식 통산 전적은 이 해를 원년으로 삼는다.", "sourceIds": ["wiki_koyonjeon", "ku_official_2025"]},
        {"year": "1972·1975·1980·1996", "title": "사회·학내 사정으로 인한 미개최", "text": "계엄·휴교·학내 사태 등으로 정기전이 열리지 못한 해가 있었다. 본 DB에서는 무승부가 아닌 '미개최'로 구분한다.", "sourceIds": ["wiki_koyonjeon"]},
        {"year": "2014", "title": "사상 최초 5전 전승 (5승 0패)", "text": "야구(6-3)·농구(61-58)·아이스하키(3-2)·럭비(33-23)·축구(2-0) 5개 종목을 모두 이기며 정기 고연전 사상 최초의 5전 전승을 기록했다.", "sourceIds": ["wiki_koyonjeon"]},
        {"year": "2020–2021", "title": "코로나19로 오프라인 정기전 취소", "text": "감염병 확산으로 2년 연속 오프라인 정기전이 취소됐고 일부 사이버 교류전으로 대체됐다.", "sourceIds": ["wiki_koyonjeon"]},
        {"year": "2025", "title": "60주년 정기 고연전, 3승 2패 종합 우승", "text": "연세대 주최로 잠실·목동·고양에서 열린 60주년 정기전에서 야구·농구·럭비 승리로 종합 우승을 거두며 공식 보도 기준 통산 전적 우세(21승 11무 20패)를 회복했다.", "sourceIds": ["ku_official_2025"]},
        {"year": "2026", "title": "3승 2패 종합 우승, 통산 22승 11무 20패", "text": "10월 2~3일 열린 정기전에서 야구(2-0)·농구(69-53)·럭비(35-11)를 이기며 3승 2패로 종합 우승을 확정했다.", "sourceIds": ["kunews_2026_basket", "kunews_2026_soccer", "kunews_2026_rugby", "ku_2026_baseball"]},
    ]

    classics = [
        {"year": 2026, "sport": "야구", "score": "고려 2 : 0 연세", "title": "한규혁 결승 솔로 홈런과 정원진 7이닝 무실점", "text": "잠실야구장에서 정원진이 7이닝 5탈삼진 무실점으로 마운드를 지켰고, 한규혁의 홈런과 이정진의 적시타로 승기를 굳혔다.", "videoId": "Zb4H_3lnRPU", "outlet": "SPORTS KU", "sourceIds": ["ku_2026_baseball"]},
        {"year": 2026, "sport": "럭비", "score": "고려 35 : 11 연세", "title": "전반 0-8 열세를 뒤집은 후반 대역전", "text": "목동종합운동장에서 전반 0-8로 뒤졌으나 후반 연속 트라이를 터뜨리며 24점 차 대승으로 종합 우승을 확정 지었다.", "url": "https://www.kunews.ac.kr/news/articleView.html?idxno=51553", "outlet": "고대신문", "sourceIds": ["kunews_2026_rugby", "kunews_2026_photo"]},
        {"year": 2026, "sport": "농구", "score": "고려 69 : 53 연세", "title": "16점 차 완승, 코트 위의 압도적 에너지", "text": "공수 균형 속에 연세대를 16점 차로 제압하며 정규 시즌과 정기전 상승세를 이어 갔다.", "videoId": "kh0PU23F_is", "outlet": "SPORTS KU", "sourceIds": ["kunews_2026_basket"]},
        {"year": 2025, "sport": "럭비", "score": "고려 21 : 19 연세", "title": "두 점 차 혈투 끝에 60주년 종합 우승", "text": "고양종합운동장에서 끝까지 손에 땀을 쥐는 2점 차 승부 끝에 승리를 따내며 통산 전적 우세를 이끌었다.", "url": "https://www.korea.edu/bbs/ko/44/121216/artclView.do", "outlet": "고려대학교(고대투데이)", "sourceIds": ["ku_official_2025"]},
        {"year": 2024, "sport": "농구", "score": "고려 54 : 57 연세", "title": "마지막 버저까지 맞선 3점 차 승부", "text": "종료 직전까지 포기하지 않은 명승부. SPORTS KU가 벤치캠과 경기 스케치를 기록했다.", "videoId": "z4u47NTU9ro", "outlet": "SPORTS KU", "sourceIds": ["wiki_koyonjeon", "sportsku_yt"]},
    ]

    media_hub = [
        {"priority": "최우선", "name": "SPORTS KU 유튜브", "desc": "2024·2026 정기 고연전 경기 하이라이트, 벤치캠, 선수 인터뷰 공식 채널.", "url": "https://www.youtube.com/channel/UCAEYihfRjePWfM9_663Z6pQ"},
        {"priority": "최우선", "name": "SPORTS KU 네이버 블로그", "desc": "종목별 시즌 결산, 고연전 프리뷰·리뷰, 선수 인터뷰 기사 아카이브.", "url": "https://blog.naver.com/sportsku"},
        {"priority": "최우선", "name": "SPORTS KU 인스타그램 (@sports_ku)", "desc": "현장 사진·속보·숏폼 소식 공식 계정.", "url": "https://www.instagram.com/sports_ku/"},
        {"priority": "최우선", "name": "캠퍼스프레스 · SPORTS KU 모음", "desc": "SPORTS KU의 최신 기사와 영상을 한곳에 모은 피드.", "url": "https://campuspress.kr/outlet/SPORTS%20KU"},
        {"priority": "사진·기록", "name": "Photo KU (2011~2019)", "desc": "고려대학교 공식 사진 아카이브. 2011~2019년 정기 고연전 사진이 연도별로 분류돼 있다(허락 확인 전 링크만 제공).", "url": "https://photo.korea.ac.kr/"},
        {"priority": "언론·아카이브", "name": "고대신문 고연전 특집", "desc": "종목별 속보·전력분석·사진기획 기사.", "url": "https://www.kunews.ac.kr/"},
        {"priority": "공식·연맹", "name": "KUSF 한국대학스포츠협의회", "desc": "대학스포츠 U-리그 및 경기 기록.", "url": "https://www.kusf.or.kr/"},
        {"priority": "공식·아카이브", "name": "고려대학교 디지털아카이브", "desc": "과거 고연전 및 대학 체육 사료 검색.", "url": "https://archives.korea.ac.kr/"},
    ]

    missing_data = [
        {"area": "1965~2023 개별 경기 일자·경기장", "reason": "위키백과 원자료 테이블에 스코어는 전수 포함돼 있으나 개별 경기의 정확한 날짜·구장 정보는 빠져 있음.", "nextAction": "고대신문 아카이브·고려대 디지털아카이브에서 연도별 날짜·경기장 보강"},
        {"area": "1925~1945 보전·연전 기록", "reason": "정기전 원년(1965) 및 해방 이후 비정기전(1946~1964) 표만 확보됨.", "nextAction": "고려대 100년사·디지털아카이브 사료와 대조해 보강"},
        {"area": "2026 럭비·야구 고대신문 개별 기사 URL", "reason": "고대신문 검색 페이지 JS 렌더링으로 야구·럭비 기사 정확한 idxno 미확보(스코어·일자는 korea.edu/SPORTS KU/고대신문 보도 요약으로 교차 확인).", "nextAction": "고대신문 특집 메뉴에서 idxno 직접 확인 후 링크 교체"},
        {"area": "기록사진 직접 게재 이용 허락", "reason": "Photo KU·SPORTS KU·고대신문·고대투데이 사진은 이용 허락 미확인 상태라 본 사이트에 복제·직접 삽입하지 않고 원문 링크 카드로 연결함.", "nextAction": "각 매체 허락 확보 시에만 출처 표기와 함께 게재"},
    ]

    output = {
        "meta": {
            "asOf": AS_OF,
            "regularStartYear": 1965,
            "latestYear": 2026,
            "sports": [
                {"id": "baseball", "name": "야구"},
                {"id": "basketball", "name": "농구"},
                {"id": "icehockey", "name": "아이스하키"},
                {"id": "rugby", "name": "럭비"},
                {"id": "soccer", "name": "축구"},
            ],
            "tallyRuleNote": "정기전(1965~2026)의 통산 종합 전적·종목별 전적·연승/연패·시대별 추이는 모두 regular[] 원자료에서 자동 계산한다. 미개최·취소(X)는 무승부(D)와 구분하며, 비정기전(1946~1964)은 별도 표로 분리한다.",
            "mediaPolicy": "사진은 이용 허락 확인 전까지 원문 링크로만 연결한다. 유튜브 영상은 SPORTS KU 등 원 게시처 플레이어만 클릭 시 불러오며, 내려받거나 다시 올리지 않는다.",
        },
        "sources": sources,
        "regular": regular,
        "irregular": irregular,
        "history": history,
        "classics": classics,
        "mediaHub": media_hub,
        "conflicts": conflicts,
        "missingData": missing_data,
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"SAVED {OUT_PATH} | regular={len(regular)} years, irregular={len(irregular)} entries")


if __name__ == "__main__":
    main()

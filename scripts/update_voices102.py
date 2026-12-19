"""Build verified data/voices102.json and data/voices_unverified.json.

Preserves all existing verified records, removes repeated KUTV live common
thumbnails, upgrades 10 existing + adds 34 new floor speakers and 2 new interviews,
enforces privacy (no personal names in speaker labels), and tags every line as
'quote' (direct verified quotation) or 'summary' (factual press summary).
"""

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RES = ROOT / "research"


def fmt_dur(sec: int) -> str:
    sec = int(sec or 0)
    m, s = divmod(sec, 60)
    return f"{m}:{s:02d}"


def clean_maeil_headline(title: str) -> str:
    # "[고려대학교 학생총회 연설] 홍길동 \"...\"" or "| ..." or "'...'"
    t = re.sub(r"^\[고려대학교 학생총회 연설\]\s*", "", title).strip()
    if t.startswith("자유발언"):
        t = re.sub(r"^자유발언\s*[\|:]\s*", "", t).strip()
    else:
        # Remove leading 2-4 char Korean name token followed by space/quote/pipe
        t = re.sub(r"^[가-힣]{2,4}\s*", "", t, count=1).strip()
    t = re.sub(r"^[\|:]\s*", "", t).strip()
    # Strip surrounding straight or curly quotes for crisp headline display
    if (t.startswith('"') and t.endswith('"')) or (t.startswith("'") and t.endswith("'")):
        t = t[1:-1].strip()
    return t


def tag_lines(lines):
    out = []
    for l in lines or []:
        item = dict(l)
        item.setdefault("type", "quote")
        out.append(item)
    return out


def main() -> None:
    orig = json.loads((DATA / "voices102.json").read_text(encoding="utf-8"))
    clips_list = json.loads((RES / "individual_clips_full.json").read_text(encoding="utf-8"))
    clips = {c["id"]: c for c in clips_list if not c.get("err")}

    # Map existing voices by id for clean preservation & deterministic updates
    by_id = {v["id"]: dict(v) for v in orig["voices"]}

    def get_meta(vid: str):
        c = clips.get(vid, {})
        return fmt_dur(c.get("len", 0)), c.get("len", 0)

    def ensure_related(v, new_items):
        cur = list(v.get("related") or [])
        seen = {(r.get("id"), r.get("url")) for r in cur}
        for it in new_items:
            k = (it.get("id"), it.get("url"))
            if k not in seen:
                seen.add(k)
                cur.append(it)
        v["related"] = cur

    def add_sources(v, sids):
        cur = list(v.get("sources") or [])
        for s in sids:
            if s not in cur:
                cur.append(s)
        v["sources"] = cur

    def add_lines(v, extra_lines):
        cur = tag_lines(v.get("lines") or [])
        seen = {l["text"] for l in cur}
        for l in extra_lines:
            if l["text"] not in seen:
                seen.add(l["text"])
                cur.append(l)
        v["lines"] = cur

    # --- Upgrade existing 18 floor speakers ---
    # 1. v-chair (국어교육과 21, 학생총회 의장 · 중앙비상대책위원장)
    v = by_id["v-chair"]
    v["dept"] = "국어교육과"
    v["year"] = "21"
    v["role"] = "학생총회 의장 · 중앙비상대책위원장"
    v.pop("who", None)
    v["kutv"]["thumbFrom"] = "XgP8sDedhxo"
    v["kutv"]["thumbMatched"] = True
    v["floorSeq"] = v["kutv"]["start"]
    v["lines"] = tag_lines(v["lines"])
    add_lines(v, [
        {"type": "quote", "text": "학우들이 꼭 2000명을 채워줄 거라는 믿음이 있었다", "src": "chosun_9hr"},
        {"type": "quote", "text": "학생들은 민주주의가 비틀리고 있다는 생각이 들면 언제든 행동할 수 있는 존재", "src": "chosun_9hr"},
    ])
    ensure_related(v, [
        {"outlet": "뉴스핌TV", "id": "XgP8sDedhxo", "note": "정족수 미달 중 의장 호소", "edited": True},
        {"outlet": "KUTV NEWS", "id": "MWGJNT8adfk", "note": "총회 결과 리포트", "edited": True},
    ])
    add_sources(v, ["chosun_9hr", "chosun_hotpack", "newspim_chair_v"])
    v["verification"]["thumbMatched"] = True
    v["verification"]["thumbNote"] = "뉴스핌TV 의장 호소 개별 클립(XgP8sDedhxo) 썸네일 일치 확인"

    # 2. v-agenda (국어교육과 21, 대표 소집 요구인 · 안건 설명)
    v = by_id["v-agenda"]
    v["kutv"]["thumbFrom"] = "x3xg6M-yrCc"
    v["kutv"]["thumbMatched"] = True
    v["floorSeq"] = v["kutv"]["start"]
    v["lines"] = tag_lines(v["lines"])
    add_lines(v, [
        {"type": "quote", "text": "작은 실천이라도 가치가 있다는 걸 느꼈다", "src": "chosun_hotpack"},
    ])
    ensure_related(v, [
        {"outlet": "매일신문 뉴스M", "id": "x3xg6M-yrCc", "note": "자유발언 개별 영상(출처: KUTV)", "edited": True},
    ])
    add_sources(v, ["chosun_hotpack", "maeil_m_series"])
    v["verification"]["thumbMatched"] = True
    v["verification"]["thumbNote"] = "매일신문 뉴스M 개별 연설 영상(x3xg6M-yrCc) 썸네일 일치 확인"

    # 3. v-minseo (경제학과 25, 첫 번째 찬성 토론)
    v = by_id["v-minseo"]
    v["kutv"]["thumbFrom"] = "mit56sjWdMw"
    v["kutv"]["thumbMatched"] = True
    v["floorSeq"] = v["kutv"]["start"]
    v["lines"] = tag_lines(v["lines"])
    add_lines(v, [
        {"type": "quote", "text": "탄핵소추가 헌법상 가능하다고 해서 그것이 탄핵이 정당하다는 근거가 될 수는 없다", "src": "chosun_9hr"},
    ])
    ensure_related(v, [
        {"outlet": "조선일보", "id": "mit56sjWdMw", "note": "개별 편집 영상(출처: KUTV)", "edited": True},
        {"outlet": "매일신문 뉴스M", "id": "ZHADu1ERX34", "note": "개별 연설 영상(출처: KUTV)", "edited": True},
    ])
    add_sources(v, ["chosun_minseo_v", "chosun_9hr", "chosun_18", "maeil_m_series"])
    v["verification"]["thumbMatched"] = True
    v["verification"]["thumbNote"] = "조선일보 개별 클립(mit56sjWdMw) 썸네일 일치 확인"

    # 4. v-jhpark (정치외교학과 24, 첫 번째 반대 토론) -> NO matched individual thumb
    v = by_id["v-jhpark"]
    v["kutv"]["thumb"] = "none"
    v["kutv"]["thumbMatched"] = False
    v["kutv"].pop("thumbFrom", None)
    v["floorSeq"] = v["kutv"]["start"]
    v["lines"] = tag_lines(v["lines"])
    add_lines(v, [
        {"type": "quote", "text": "쿠데타에 침묵하고 그 가담자들에 대한 처벌을 방해하고도 사법부 수장에 앉아 있게 된다면 그것이야말로 위험한 선례가 될 것", "src": "chosun_9hr"},
        {"type": "quote", "text": "사법부 독립이 위헌·위법 행위에 대한 책임으로부터의 자유를 뜻하는 것은 아니다", "src": "inews24"},
        {"type": "quote", "text": "비상계엄에 반대했던 학우들이라면 안건을 부결시켜야 한다", "src": "chosun_hotpack"},
    ])
    add_sources(v, ["chosun_9hr", "chosun_hotpack"])
    v["verification"]["thumbMatched"] = False
    v["verification"]["thumbNote"] = "개별 발언자 일치 썸네일 미확보 — 텍스트 중심 표지 사용"

    # 5. v-minchan (사회학과 25, 두 번째 찬성 토론)
    v = by_id["v-minchan"]
    v["kutv"]["thumbFrom"] = "9MLehVQcrj0"
    v["kutv"]["thumbMatched"] = True
    v["floorSeq"] = v["kutv"]["start"]
    v["lines"] = tag_lines(v["lines"])
    add_lines(v, [
        {"type": "quote", "text": "입법부의 견제 권한은 결코 사법부 위에 군림할 권한이 아니다", "src": "chosun_9hr"},
        {"type": "quote", "text": "계엄 선포권이 있다고 함부로 계엄을 선포해도 되는 것이 아니듯, 탄핵소추권이 있다고 함부로 탄핵을 남발해도 되느냐", "src": "chosun_9hr"},
        {"type": "quote", "text": "2년 전 겨울 우리가 지키고자 한 것은 민주당이 아니라 우리 헌법 체제였다", "src": "chosun_9hr"},
    ])
    ensure_related(v, [
        {"outlet": "매일신문 뉴스M", "id": "9MLehVQcrj0", "note": "개별 연설 영상(출처: KUTV)", "edited": True},
    ])
    add_sources(v, ["chosun_9hr", "maeil_m_series"])
    v["verification"]["thumbMatched"] = True
    v["verification"]["thumbNote"] = "매일신문 뉴스M 개별 연설 영상(9MLehVQcrj0) 썸네일 일치 확인"

    # 6. v-con2 (두 번째 반대 토론자) -> NO matched individual thumb
    v = by_id["v-con2"]
    v["kutv"]["thumb"] = "none"
    v["kutv"]["thumbMatched"] = False
    v["kutv"].pop("thumbFrom", None)
    v["floorSeq"] = v["kutv"]["start"]
    v["lines"] = tag_lines(v["lines"])
    v["verification"]["thumbMatched"] = False
    v["verification"]["thumbNote"] = "개별 발언자 일치 썸네일 미확보 — 텍스트 중심 표지 사용"

    # 7. v-closure (노어노문학과, 토론 종결 동의) -> crowd thumbnail suppressed
    v = by_id["v-closure"]
    v.pop("who", None)
    v["dept"] = "노어노문학과"
    v["video"]["thumb"] = "none"
    v["video"]["thumbMatched"] = False
    v["video"]["coverText"] = "SBS 뉴스 보도 · 토론 종결 동의"
    v["lines"] = tag_lines(v["lines"])
    add_lines(v, [
        {"type": "quote", "text": "찬반 토론과 관계없는 자신의 이야기를 하는 사람이 많은데 의장님이 제지해주시면 좋겠다", "src": "maeil_debate"},
    ])
    add_sources(v, ["chosun_9hr", "chosun_18"])
    v["verification"]["thumbMatched"] = False
    v["verification"]["thumbNote"] = "SBS 리포트 썸네일이 다중 장면이므로 텍스트 중심 표지 사용"

    # 8. v-yeseo (경제학과 22, 자유발언)
    v = by_id["v-yeseo"]
    v["kutv"]["thumbFrom"] = "ut2lRkhPBHE"
    v["kutv"]["thumbMatched"] = True
    v["floorSeq"] = v["kutv"]["start"]
    v["lines"] = tag_lines(v["lines"])
    add_lines(v, [
        {"type": "quote", "text": "무의미할 가능성이 높다면, 정말로 무의미하니까 그걸 하면 안 되는 겁니까", "src": "chosun_18"},
    ])
    ensure_related(v, [
        {"outlet": "매일신문 뉴스M", "id": "ut2lRkhPBHE", "note": "개별 연설 영상(출처: KUTV)", "edited": True},
    ])
    add_sources(v, ["chosun_9hr", "chosun_18", "maeil_m_series"])
    v["verification"]["thumbMatched"] = True
    v["verification"]["thumbNote"] = "매일신문 뉴스M 개별 연설 영상(ut2lRkhPBHE) 썸네일 일치 확인"

    # 9. v-seojin (영어영문학과 25, 자유발언)
    v = by_id["v-seojin"]
    v["year"] = "25"
    v["kutv"]["thumbFrom"] = "PBujJpbAbGI"
    v["kutv"]["thumbMatched"] = True
    v["floorSeq"] = v["kutv"]["start"]
    v["lines"] = tag_lines(v["lines"])
    add_lines(v, [
        {"type": "quote", "text": "정말 부끄러운 것은 우리가 살아가는 이 나라가 어떻게 돌아가는지조차 알려고 하지 않는 무관심", "src": "chosun_9hr"},
        {"type": "quote", "text": "당장 세상이 바뀌지 않는다고 해서 우리의 목소리까지 의미가 없어지는 건 아니다", "src": "chosun_18"},
    ])
    ensure_related(v, [
        {"outlet": "매일신문 뉴스M", "id": "PBujJpbAbGI", "note": "개별 연설 영상(출처: KUTV)", "edited": True},
    ])
    add_sources(v, ["kmib_guard", "chosun_9hr", "chosun_18", "maeil_m_series"])
    v["verification"]["thumbMatched"] = True
    v["verification"]["thumbNote"] = "매일신문 뉴스M 개별 연설 영상(PBujJpbAbGI) 썸네일 일치 확인"

    # 10. v-jhkim (경영학과 26, 자유발언 첫 발언자)
    v = by_id["v-jhkim"]
    v["kutv"]["thumbFrom"] = "gPIYKY4QJ7c"
    v["kutv"]["thumbMatched"] = True
    v["floorSeq"] = v["kutv"]["start"]
    v["lines"] = tag_lines(v["lines"])
    add_sources(v, ["maeil_m_series"])
    ensure_related(v, [
        {"outlet": "매일신문 뉴스M", "id": "gPIYKY4QJ7c", "note": "개별 연설 영상(출처: KUTV)", "edited": True},
    ])
    v["verification"]["thumbMatched"] = True
    v["verification"]["thumbNote"] = "매일신문 뉴스M 개별 연설 영상(gPIYKY4QJ7c) 썸네일 일치 확인"

    # 11. v-daehwan (서어서문학과 26) -> NO matched individual thumb
    v = by_id["v-daehwan"]
    v["kutv"]["thumb"] = "none"
    v["kutv"]["thumbMatched"] = False
    v["kutv"].pop("thumbFrom", None)
    v["floorSeq"] = v["kutv"]["start"]
    v["verification"]["thumbMatched"] = False
    v["verification"]["thumbNote"] = "개별 발언자 일치 썸네일 미확보 — 텍스트 중심 표지 사용"

    # 12. v-chanyun (스마트모빌리티학부 25)
    v = by_id["v-chanyun"]
    v["kutv"]["thumbFrom"] = "CVQSlVo-wAQ"
    v["kutv"]["thumbMatched"] = True
    v["floorSeq"] = v["kutv"]["start"]
    ensure_related(v, [
        {"outlet": "매일신문 뉴스M", "id": "CVQSlVo-wAQ", "note": "개별 연설 영상(출처: KUTV)", "edited": True},
    ])
    add_sources(v, ["maeil_m_series"])
    v["verification"]["thumbMatched"] = True
    v["verification"]["thumbNote"] = "매일신문 뉴스M 개별 연설 영상(CVQSlVo-wAQ) 썸네일 일치 확인"

    # 13. v-beomyoung (한국사학과 22) -> NO matched individual thumb
    v = by_id["v-beomyoung"]
    v["kutv"]["thumb"] = "none"
    v["kutv"]["thumbMatched"] = False
    v["kutv"].pop("thumbFrom", None)
    v["floorSeq"] = v["kutv"]["start"]
    v["verification"]["thumbMatched"] = False
    v["verification"]["thumbNote"] = "개별 발언자 일치 썸네일 미확보 — 텍스트 중심 표지 사용"

    # 14. v-ryu (Threads) -> keep external link, no matched thumb
    v = by_id["v-ryu"]
    v["threads"]["thumbMatched"] = False
    v["verification"]["thumbMatched"] = False
    v["verification"]["thumbNote"] = "외부 Threads 링크 연결 — 텍스트 중심 표지 사용"

    # 15. v-yuchan -> upgrade to verified 매일신문 뉴스M clip 5uZuIjBamNA, keep Threads in related
    v = by_id["v-yuchan"]
    old_th = v.pop("threads", None)
    dur_s, _ = get_meta("5uZuIjBamNA")
    v["who"] = "재학생 (학과·학번 확인 중)"
    v["role"] = "개회 전 자유발언 · 개별 보도 영상"
    v["headline"] = "끝까지 남아 고대의 단합을 보여주자"
    v["video"] = {
        "id": "5uZuIjBamNA",
        "outlet": "매일신문 뉴스M",
        "date": "2026-12-18",
        "duration": dur_s or "1:55",
        "origin": "KUTV 생중계 화면",
        "kutv": True,
        "thumbMatched": True,
        "title": "끝까지 남아 고대의 단합을 보여주자",
    }
    if old_th:
        ensure_related(v, [{"outlet": f"Threads {old_th['handle']}", "url": old_th["url"], "note": "외부 SNS 클립(36초)"}])
    add_sources(v, ["maeil_m_series"])
    v["verification"] = {
        "quoteBasis": "개별 보도 영상 제목 기준(음성 전문 대조 대기)",
        "timecodeVerified": False,
        "timecodeNote": "개별 클립 확보(1분 55초) · KUTV 생중계 위치 대조 대기",
        "audioVerified": False,
        "thumbMatched": True,
        "thumbNote": "매일신문 뉴스M 개별 연설 영상(5uZuIjBamNA) 썸네일 일치 확인",
    }

    # 16. v-minjae (정치외교학과 25, text-only)
    v = by_id["v-minjae"]
    v["lines"] = tag_lines(v["lines"])
    v["verification"]["thumbMatched"] = False
    v["verification"]["thumbNote"] = "영상 위치 미확인 — 텍스트 중심 표지"

    # 17. v-wooseok (자유전공학부 26, verified opposition debate speaker distinct from v-con2)
    v = by_id["v-wooseok"]
    v["kind"] = "con"
    v["role"] = "반대 토론 · 탄핵 찬성 주장"
    v["lines"] = tag_lines(v["lines"])
    add_lines(v, [
        {"type": "quote", "text": "다수당인 민주당이 조 대법원장 탄핵소추안을 의결했다고 해서 우리가 규탄안을 내게 된다면, 조 대법원장의 위헌·위법한 행위에 대한 책임은 그대로 사라지게 된다", "src": "khan"},
        {"type": "summary", "text": "민주당의 탄핵소추안 발의 횟수보다 조 대법원장의 구체적인 위헌·위법 행위 여부를 따지는 것이 중요하다며 규탄 결의에 반대했다.", "src": "inews24"},
    ])
    add_sources(v, ["khan", "chosun_9hr"])
    v["verification"]["thumbMatched"] = False
    v["verification"]["thumbNote"] = "개별 썸네일 미확보 — 텍스트 중심 표지"

    # 18. v-chosun-chair (학과 학생회장) -> already verified sX0d6-qKy14, add fJvHFPVhTAo in related
    v = by_id["v-chosun-chair"]
    v["video"]["thumbMatched"] = True
    v["lines"] = tag_lines(v["lines"])
    ensure_related(v, [
        {"outlet": "매일신문 뉴스M", "id": "fJvHFPVhTAo", "note": "개별 연설 영상(출처: KUTV)", "edited": True},
    ])
    add_sources(v, ["maeil_m_series"])
    v["verification"]["thumbMatched"] = True
    v["verification"]["thumbNote"] = "조선일보 개별 클립(sX0d6-qKy14) 썸네일 일치 확인"

    # --- Existing 6 interviews + 1 scene ---
    for iid in ("v-i-oh", "v-i-ahn", "v-i-minji", "v-i-bang", "v-i-campus"):
        vi = by_id[iid]
        vi["lines"] = tag_lines(vi.get("lines") or [])
        vi["verification"]["thumbMatched"] = False
    # v-i-kbs-bio: multi-scene KBS broadcast -> suppress crowd thumb
    vk = by_id["v-i-kbs-bio"]
    vk["video"]["thumb"] = "none"
    vk["video"]["thumbMatched"] = False
    vk["video"]["coverText"] = "KBS 뉴스 리포트 · 현장 인터뷰"
    vk["lines"] = tag_lines(vk.get("lines") or [])
    vk["verification"]["thumbMatched"] = False
    vk["verification"]["thumbNote"] = "다중 장면 뉴스 리포트 썸네일 — 텍스트 중심 표지 사용"
    # v-vote scene
    vv = by_id["v-vote"]
    vv["verification"]["thumbMatched"] = False

    # --- 6 NEW quoted floor speakers with speaker-matched individual video clips ---
    def mk_quoted_clip(vid_id, yt_id, dept, year, who, role, quote, lines, sources, related=None, outlet="매일신문 뉴스M", thumb_note=None):
        dur_s, _ = get_meta(yt_id)
        obj = {
            "id": vid_id,
            "kind": "free",
            "group": "floor",
            "role": role,
            "quote": quote,
            "video": {
                "id": yt_id,
                "outlet": outlet,
                "date": "2026-12-18",
                "duration": dur_s,
                "origin": "KUTV 생중계 화면" if outlet == "매일신문 뉴스M" else "KUTV 화면 인용",
                "kutv": True,
                "thumbMatched": True,
                "title": clean_maeil_headline(clips.get(yt_id, {}).get("title", quote[:40])),
            },
            "lines": tag_lines(lines),
            "sources": sources,
            "verification": {
                "quoteBasis": "언론 기사·영상 설명 원문 대조",
                "timecodeVerified": False,
                "timecodeNote": f"개별 클립 확보({dur_s}) · KUTV 생중계 위치 대조 대기",
                "audioVerified": False,
                "thumbMatched": True,
                "thumbNote": thumb_note or f"{outlet} 개별 연설 영상({yt_id}) 썸네일 일치 확인",
            },
        }
        if dept:
            obj["dept"] = dept
        if year:
            obj["year"] = year
        if who:
            obj["who"] = who
        if related:
            obj["related"] = related
        return obj

    new_quoted = [
        mk_quoted_clip(
            "v-seungeon", "lP-GssxMot0", "지구환경과학과", "25", None, "개회 전 자유발언",
            "멈춘 자유를 굴립시다. 잠든 정의를 깨웁시다. 참된 진리를 좇읍시다",
            [
                {"type": "quote", "text": "풍문에 만족하지 않고 현장을 찾아갈 때 우리는 운명을 만납니다. 운명을 만나는 자리를 광장이라고 합시다.", "src": "chosun_9hr"},
                {"type": "quote", "text": "학생들의 목소리를 왜곡하지 마십시오", "src": "chosun_18"},
                {"type": "quote", "text": "멈춘 자유를 굴립시다. 잠든 정의를 깨웁시다. 참된 진리를 좇읍시다", "src": "chosun_18"},
                {"type": "summary", "text": "최인훈의 소설 《광장》 서문을 인용하며 기말고사 시험을 앞두고도 잠시 이탈했다가 돌아왔다고 밝혔다.", "src": "chosun_9hr"},
            ],
            ["chosun_9hr", "chosun_18", "maeil_m_series", "kutv_live"],
            related=[{"outlet": "한국경제 Shorts", "id": "E_xxJgo1LVg", "note": "편집 쇼츠(51초)", "edited": True}],
        ),
        mk_quoted_clip(
            "v-donghyun", "mHr89JEzB98", "의학과", "21", None, "개회 전 자유발언",
            "추운 겨울밤 서너 시간씩 밖에서 기다리는 학우들이야말로 침묵하지 않고 정권에 맞서 싸운다는 고려대 정신을 계승한 것",
            [
                {"type": "quote", "text": "입학 때부터 고려대의 ‘4·18 정신’을 생각해 왔다", "src": "chosun_hotpack"},
                {"type": "quote", "text": "추운 겨울밤 서너 시간씩 밖에서 기다리는 학우들이야말로 침묵하지 않고 정권에 맞서 싸운다는 고려대 정신을 계승한 것", "src": "chosun_hotpack"},
            ],
            ["chosun_hotpack", "maeil_m_series", "kutv_live"],
        ),
        mk_quoted_clip(
            "v-seonggwang", "EZ1C48u-aDg", "자유전공학부", "26", None, "개회 전 자유발언",
            "성인이 된 만큼 많은 자유를 얻었지만 그만큼 많은 책임도 지게 됐다. 2년 전처럼 비겁한 사람이 되지 않았으면 한다",
            [
                {"type": "quote", "text": "2년 전 고등학교 2학년이었다. 계엄이 위헌적이고 정의롭지 않다고 바로 판단할 수 있었지만, 수능이 1년도 남지 않았다는 이유로 행동하지 않았다", "src": "chosun_9hr"},
                {"type": "quote", "text": "성인이 된 만큼 많은 자유를 얻었지만 그만큼 많은 책임도 지게 됐다. 2년 전처럼 비겁한 사람이 되지 않았으면 한다", "src": "chosun_9hr"},
            ],
            ["chosun_9hr", "maeil_m_series", "kutv_live"],
        ),
        mk_quoted_clip(
            "v-seokhun", "2kWWCzVyuFU", "산업경영공학부", "26", None, "개회 전 자유발언",
            "각자가 생각하는 ‘더 나은 세상’이 다르기 때문에 다양한 이야기를 듣고 생각을 나누는 공론장이 필요하다고 생각해 참석했다",
            [
                {"type": "quote", "text": "각자가 생각하는 ‘더 나은 세상’이 다르기 때문에 다양한 이야기를 듣고 생각을 나누는 공론장이 필요하다고 생각해 참석했다", "src": "chosun_26"},
            ],
            ["chosun_26", "maeil_m_series", "kutv_live"],
        ),
        mk_quoted_clip(
            "v-munyoung", "c6SsCZPvjOU", "교육학과", "26", None, "개회 전 자유발언",
            "처음엔 대법원장 탄핵이 뭔지 잘 몰라서 올까 말까 고민을 많이 했는데, 완벽한 지식보다는 관심과 참여가 중요하다고 생각해서 나왔다",
            [
                {"type": "quote", "text": "처음엔 대법원장 탄핵이 뭔지 잘 몰라서 올까 말까 고민을 많이 했는데, 완벽한 지식보다는 관심과 참여가 중요하다고 생각해서 나왔다", "src": "chosun_26"},
            ],
            ["chosun_26", "maeil_m_series", "kutv_live"],
        ),
        mk_quoted_clip(
            "v-sangjun", "hTMijN5P8KM", None, None, "재학생 (학과·학번 확인 중)", "자유발언 · 개별 보도 영상",
            "우리가 규탄해야 할 건 특정 정당이나 헌법기관이 아니라 숙의와 타협을 저버린 강경주의",
            [
                {"type": "quote", "text": "이번 대법원장 탄핵 소추는 지난 수년간 대한민국의 헌법 기관들이 보여줘 온 제도적 자제의 상실에 방점을 찍는 사건", "src": "chosun_sangjun_v"},
                {"type": "quote", "text": "우리가 규탄해야 할 건 특정 정당이나 헌법기관이 아니라 숙의와 타협을 저버린 강경주의 그리고 헌법적 권한을 정치적 무기로 사용한 행태, 그리고 그 갈등의 비용을 국민에게 전가하는 무책임", "src": "chosun_sangjun_v"},
            ],
            ["chosun_sangjun_v", "kutv_live"],
            outlet="조선일보",
        ),
    ]

    # --- 27 additional verified individual podium clips from 매일신문 뉴스M ---
    clip_ids_27 = [
        "7LOlBldqDHY", "0zmBZQhUPCQ", "XwJe28UeNA4", "z8W-2BPOHwU", "3mnmQm3_Xwc",
        "HrP7xV1EU44", "n7SvSqSEwLI", "jz9v3vcoAaM", "RSfCBie9SQ0", "kwz50M9NIWI",
        "hgytobcEd_Q", "DP2Ay545e_4", "sZEGkOoS4qI", "rgAad6lJEvs", "9eDIlnVBtOg",
        "ONjtYCqkdZE", "-XFl4MAdFYQ", "5aaatET-PZ0", "pw29UDUQDZo", "AuMS-FpObZI",
        "GahK9CuqzPc", "zfeil17wbXI", "mGEXKtGZSFc", "DzG9cIN2OZs", "jnc_BRDvb_k",
        "M04J0daF1HU", "FnwuOSLpoPY",
    ]
    new_clips_27 = []
    for idx, yt_id in enumerate(clip_ids_27, 1):
        c = clips[yt_id]
        dur_s = fmt_dur(c["len"])
        hl = clean_maeil_headline(c["title"])
        new_clips_27.append({
            "id": f"v-clip-{idx:02d}",
            "kind": "free",
            "group": "floor",
            "who": "재학생 (학과·학번 확인 중)",
            "role": "개회 전 자유발언",
            "headline": hl,
            "quote": None,
            "video": {
                "id": yt_id,
                "outlet": "매일신문 뉴스M",
                "date": "2026-12-18",
                "duration": dur_s,
                "origin": "KUTV 생중계 화면",
                "kutv": True,
                "thumbMatched": True,
                "title": hl,
            },
            "lines": [
                {
                    "type": "summary",
                    "text": f"매일신문 뉴스M 개별 현장 영상 제목 기준 기록 — ‘{hl}’ (학과·학번 및 원본 음성 전문 대조 대기)",
                    "src": "maeil_m_series",
                }
            ],
            "sources": ["maeil_m_series", "kutv_live"],
            "verification": {
                "quoteBasis": "개별 보도 영상 제목 기준(음성 전문 대조 대기)",
                "timecodeVerified": False,
                "timecodeNote": f"개별 클립 확보({dur_s}) · KUTV 생중계 위치 대조 대기",
                "audioVerified": False,
                "thumbMatched": True,
                "thumbNote": f"매일신문 뉴스M 개별 연설 영상({yt_id}) 썸네일 일치 확인",
            },
        })

    # --- 1 new text-only floor speaker ---
    v_suwan = {
        "id": "v-suwan",
        "kind": "free",
        "group": "floor",
        "dept": "국제학부",
        "year": "26",
        "role": "자유발언 · 영상 위치 확인 중",
        "quote": "혼자 ‘정치학 입문’을 공부할 게 아니라, 나가서 참여하는 게 지식인의 본분이라고 생각했다",
        "lines": [
            {"type": "quote", "text": "혼자 ‘정치학 입문’을 공부할 게 아니라, 나가서 참여하는 게 지식인의 본분이라고 생각했다", "src": "chosun_26"},
            {"type": "summary", "text": "기숙사에 있다가 잠옷 차림으로 광장에 나왔다고 밝혔다.", "src": "chosun_26"},
        ],
        "sources": ["chosun_26", "chosun_9hr"],
        "verification": {
            "quoteBasis": "조선일보 기사 원문 대조",
            "timecodeVerified": False,
            "timecodeNote": "영상 위치 확인 중",
            "audioVerified": False,
            "thumbMatched": False,
            "thumbNote": "영상 미확보 — 텍스트 중심 표지",
        },
    }

    # --- 2 new interviews (separate from floor speakers) ---
    dur_after, _ = get_meta("knEfwn_oDic")
    new_interviews = [
        {
            "id": "v-i-seoul-after",
            "kind": "interview",
            "group": "interview",
            "who": "고려대 재학생들",
            "role": "총회 다음 날 캠퍼스 인터뷰",
            "headline": "\"좌파든 우파든...\" 고려대 학생이 전한 학생총회 후일담",
            "quote": None,
            "video": {
                "id": "knEfwn_oDic",
                "outlet": "서울신문",
                "date": "2026-12-18",
                "duration": dur_after or "1:37",
                "origin": "서울신문 현장 인터뷰",
                "thumbMatched": True,
                "title": "\"좌파든 우파든...\" 고려대 학생이 전한 학생총회 후일담",
            },
            "lines": [
                {"type": "summary", "text": "18일 총회 직후 서울신문이 고려대 재학생들을 만나 학생총회 이후의 생각을 들은 현장 인터뷰 영상이다.", "src": "seoul_after_v"},
            ],
            "sources": ["seoul_after_v"],
            "verification": {
                "quoteBasis": "서울신문 영상 설명 대조(음성 전문 대조 대기)",
                "timecodeVerified": True,
                "timecodeNote": f"개별 인터뷰 영상({dur_after or '1:37'})",
                "audioVerified": False,
                "thumbMatched": True,
                "thumbNote": "서울신문 인터뷰 영상(knEfwn_oDic) 썸네일 일치 확인",
            },
        },
        {
            "id": "v-i-jung-me26",
            "kind": "interview",
            "group": "interview",
            "dept": "기계공학과",
            "year": "26",
            "role": "현장 인터뷰 · 조선일보",
            "quote": "내일 오전에 시험이라 어차피 밤새 공부해야 한다. 광장에서 공부하면 졸지 않고 좋지 않겠냐",
            "lines": [
                {"type": "quote", "text": "내일 오전에 시험이라 어차피 밤새 공부해야 한다. 광장에서 공부하면 졸지 않고 좋지 않겠냐", "src": "chosun_hotpack"},
            ],
            "sources": ["chosun_hotpack"],
            "verification": {
                "quoteBasis": "조선일보 기사 원문 대조",
                "timecodeVerified": False,
                "timecodeNote": "기사 인터뷰(영상 없음)",
                "audioVerified": False,
                "thumbMatched": False,
                "thumbNote": "텍스트 인터뷰",
            },
        },
    ]

    # Assemble clean ordered voices list (preserving all 25 original + 34 new floor + 2 new interviews = 61)
    orig_floor_order = [
        "v-chair", "v-agenda", "v-minseo", "v-jhpark", "v-minchan", "v-con2", "v-closure",
        "v-yeseo", "v-seojin", "v-jhkim", "v-daehwan", "v-chanyun", "v-beomyoung",
        "v-ryu", "v-yuchan", "v-minjae", "v-wooseok", "v-chosun-chair",
    ]
    orig_interview_order = ["v-i-oh", "v-i-ahn", "v-i-minji", "v-i-bang", "v-i-campus", "v-i-kbs-bio"]

    voices_out = (
        [by_id[i] for i in orig_floor_order]
        + new_quoted
        + new_clips_27
        + [v_suwan]
        + [by_id[i] for i in orig_interview_order]
        + new_interviews
        + [by_id["v-vote"]]
    )

    out = {
        "asOf": "2026-12-19",
        "total": 102,
        "totalSrc": "동아일보 보도 기준 (보도된 발언 학생 수)",
        "featured": [
            "v-minseo", "v-yeseo", "v-seungeon", "v-seojin",
            "v-minchan", "v-chosun-chair", "v-sangjun", "v-chair",
        ],
        "home": [
            "v-minseo", "v-jhpark", "v-minchan", "v-yeseo",
            "v-seungeon", "v-seojin", "v-chosun-chair", "v-chair",
        ],
        "policy": [
            "상단 '102명'은 동아일보 보도로 알려진 전체 발언 학생 수이며, 실제 확보한 고유 총회 발언자 수와 영상 수는 원자료에서 별도로 자동 집계한다.",
            "제목·인용문은 언론 기사·영상 설명에 직접 실린 문장만 '직접 인용'으로 표기하고, 영상 제목 기반 정리는 '기사 요약'으로 구분한다. AI 해설이나 추론 인용문은 붙이지 않는다.",
            "모든 카드에 KUTV 생중계 공통 썸네일을 반복 사용하지 않는다. 실제 발언자가 확인된 개별 공식 클립의 썸네일만 사용하며, 미확보 시 텍스트 중심 다큐멘터리 표지를 쓴다. AI 생성 얼굴이나 타 학생 사진으로 대체하지 않는다.",
            "이름은 싣지 않고 공개된 학과·학번까지만 적는다. 학과·학번이 확인되지 않은 개별 영상은 '재학생 (학과·학번 확인 중)'으로 둔다.",
            "영상은 원 게시처의 유튜브 공식 플레이어 및 외부 게시물 링크로만 연결하며 내려받거나 다시 올리지 않는다. 출처: 고려대학교 교육TV방송국 KUTV.",
            "실제 총회 발언과 총회 이후 인터뷰·현장 장면은 별도로 분류·집계한다.",
            "발언 전문과 출처·검증 내역은 기본적으로 접어서 표시한다.",
        ],
        "others": orig["others"],
        "voices": voices_out,
    }

    (DATA / "voices102.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Write structured unverified backlog
    floor_list = [v for v in voices_out if v["group"] == "floor"]
    floor_with_vid = [v for v in floor_list if v.get("kutv") or v.get("video") or v.get("threads")]
    floor_matched = [v for v in floor_list if v.get("verification", {}).get("thumbMatched")]
    interviews = [v for v in voices_out if v["group"] == "interview"]
    scenes = [v for v in voices_out if v["group"] == "scene"]

    unverified = {
        "asOf": "2026-12-19",
        "reportedTotalSpeakers": 102,
        "summary": {
            "uniqueFloorSpeakers": len(floor_list),
            "remainingSpeakersEstimate": 102 - len(floor_list),
            "floorWithVideoOrSns": len(floor_with_vid),
            "floorWithMatchedThumbnail": len(floor_matched),
            "interviewsSeparate": len(interviews),
            "scenesSeparate": len(scenes),
            "totalRecords": len(voices_out),
            "audioVerbatimCompleted": sum(1 for v in voices_out if v.get("verification", {}).get("audioVerified")),
        },
        "dedupAudit": [
            "v-con2(두 번째 반대 토론자, 25508~25745) ≠ v-wooseok(자유전공학부 26학번, 탄핵 찬성 주장 반대 토론자) — 별개 발언자 확인",
            "v-minjae(정치외교학과 25학번, 동아일보 인용) ≠ v-clip-18(5aaatET-PZ0, 매일신문 '4·18 선언문' 자유발언) — 내용 불일치, 별개 인물",
            "v-wooseok(자유전공학부 26학번) ≠ v-seonggwang(자유전공학부 26학번, EZ1C48u-aDg) — 발언 내용·입장 상이, 별개 인물",
            "v-yuchan(기존 Threads @jongsu8796 36초) → 매일신문 뉴스M 개별 영상(5uZuIjBamNA, 1:55)으로 통합하고 Threads 링크는 관련 영상에 보존",
            "v-chosun-chair(조선일보 sX0d6-qKy14) ↔ 매일신문 뉴스M(fJvHFPVhTAo) — 동일 발언 중복 확인, 조선일보 대표 + 매일신문 관련 영상 연결",
            "v-minseo(KUTV 24700~24940) ↔ 조선일보(mit56sjWdMw)·서울신문(R-RODNvKVF4)·매일신문(ZHADu1ERX34)·뉴스핌TV(Q8YN58Eh0yE)·한국경제(OSuF2R7f-rA)·채널A(TrcH2vZBLbM) — 1개 카드로 통합",
        ],
        "missingThumbnails": [
            {"id": "v-jhpark", "label": "정치외교학과 24학번 (첫 번째 반대 토론)", "status": "KUTV 생중계 구간 확보(24940~25228), 개별 발언자 썸네일 미확보 → 텍스트 표지"},
            {"id": "v-con2", "label": "반대 토론자 (두 번째 반대 토론)", "status": "KUTV 생중계 구간 확보(25508~25745), 개별 발언자 썸네일 미확보 → 텍스트 표지"},
            {"id": "v-closure", "label": "노어노문학과 (토론 종결 동의)", "status": "SBS 리포트 다중 장면 썸네일 → 텍스트 표지"},
            {"id": "v-daehwan", "label": "서어서문학과 26학번 (자유발언)", "status": "KUTV 생중계 구간 확보(14400~14545), 개별 발언자 썸네일 미확보 → 텍스트 표지"},
            {"id": "v-beomyoung", "label": "한국사학과 22학번 (자유발언)", "status": "KUTV 생중계 구간 확보(18800~18900), 개별 발언자 썸네일 미확보 → 텍스트 표지"},
            {"id": "v-ryu", "label": "재학생 (Threads @paul_trequrtista)", "status": "외부 SNS 게시물 링크, KUTV 타임코드 및 썸네일 미확보 → 텍스트 표지"},
            {"id": "v-i-kbs-bio", "label": "바이오공학부 (KBS 뉴스 인터뷰)", "status": "다중 장면 뉴스 리포트 썸네일 → 텍스트 표지"},
        ],
        "pendingDeptAndTranscript": [
            {"id": c["id"], "videoId": c["video"]["id"], "headline": c["headline"], "needs": ["학과·학번 확인", "KUTV 생중계 시각 대조", "원본 음성 직접 받아쓰기"]}
            for c in new_clips_27
        ],
        "pendingVideo": [
            {"id": "v-minjae", "dept": "정치외교학과 25학번", "needs": "KUTV 생중계 타임코드 및 개별 클립 탐색"},
            {"id": "v-wooseok", "dept": "자유전공학부 26학번", "needs": "한국일보(JIjFssxuMvc 1:37) 외 개별 클립·KUTV 위치 확인"},
            {"id": "v-suwan", "dept": "국제학부 26학번", "needs": "KUTV 생중계 타임코드 및 개별 클립 탐색"},
        ],
        "pendingSocialSearch": [
            {"platform": "Instagram Reels", "status": "로그인/동적 렌더링 제한으로 직접 수집 미완료 — #고려대학교학생총회 #고대자유발언 수동 확인 필요"},
            {"platform": "Threads", "status": "기존 3건(v-ryu, v-yuchan 통합, v-minseo 관련) 외 추가 학생 발언 클립 수동 탐색 필요"},
        ],
    }

    (DATA / "voices_unverified.json").write_text(json.dumps(unverified, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Sanity printout
    print(f"DONE: total={len(voices_out)}, floor={len(floor_list)}, floor_vid={len(floor_with_vid)}, floor_matched={len(floor_matched)}, interviews={len(interviews)}, scenes={len(scenes)}")
    print("\n--- Sample cleaned headlines (checking zero personal names leaked) ---")
    for c in new_clips_27:
        print(f"  {c['id']} ({c['video']['id']}, {c['video']['duration']}): {c['headline']}")


if __name__ == "__main__":
    main()

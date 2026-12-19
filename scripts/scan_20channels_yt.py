import datetime as dt
import glob
import json
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(r"c:\Users\kimwo\OneDrive\바탕 화면\_Projects\bulsallara")
RESEARCH = ROOT / "research"
RESEARCH.mkdir(parents=True, exist_ok=True)
EXE = glob.glob(r"C:\Users\kimwo\AppData\Local\ms-playwright\chromium-1255\**\chrome.exe", recursive=True)[0]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
}

CHANNELS = [
    ("매일신문 뉴스M", "UCcF2D1ZILOzD0l3LCgPaZmw", ["매일신문 뉴스M"]),
    ("조선일보", "UCdp4_yTBhQmB8E339Lafzow", ["조선일보"]),
    ("서울신문", None, ["서울신문", "서울신문TV", "서울신문 공식"]),
    ("한국경제", None, ["한국경제신문", "한국경제TV", "한경코리아마켓"]),
    ("한국일보", None, ["한국일보", "한국일보(hankookilbo.com)"]),
    ("국민일보", None, ["국민일보", "국민일보 공식"]),
    ("중앙일보", None, ["중앙일보", "The JoongAng"]),
    ("동아일보", None, ["동아일보", "채널A News"]),
    ("뉴스1", None, ["뉴스1", "뉴스1TV"]),
    ("뉴스핌", None, ["뉴스핌TV", "뉴스핌"]),
    ("SBS", None, ["SBS 뉴스", "SBS News"]),
    ("KBS", None, ["KBS News", "KBS 뉴스"]),
    ("MBC", None, ["MBCNEWS", "MBC 뉴스"]),
    ("JTBC", None, ["JTBC News", "JTBC 뉴스"]),
    ("YTN", None, ["YTN", "YTN news"]),
    ("채널A", None, ["채널A News", "채널A"]),
    ("TV조선", None, ["뉴스TVCHOSUN", "TVCHOSUN"]),
    ("MBN", None, ["MBN News", "MBN 뉴스"]),
    ("고대신문", None, ["고대신문", "고대신문TV"]),
    ("KUTV", "UCHoSLRf3KOn90Qw8D6L4ZtQ", ["고려대학교 교육TV방송국 KUTV"]),
]

GLOBAL_KEYWORDS = [
    "고려대 학생총회",
    "고대 학생총회",
    "안암의 밤",
    "고려대 자유발언",
    "고려대 소신발언",
    "고려대 학생 발언",
    "고려대 총회 풀영상",
]

CH_KEYWORDS = ["고려대", "학생총회", "자유발언", "고대"]

KST = dt.timezone(dt.timedelta(hours=9))
CUTOFF_KST = dt.datetime(2026, 12, 17, 0, 0, 0, tzinfo=KST)


def fetch_html(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def extract_json(html: str, marker: str):
    idx = html.find(marker)
    if idx < 0:
        return None
    s = html.find("{", idx)
    if s < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(html, s)
        return obj
    except Exception:
        return None


def walk_items(obj, out_videos: dict, out_playlists: dict, source_tag: str):
    if isinstance(obj, dict):
        if "videoRenderer" in obj:
            vr = obj["videoRenderer"]
            vid = vr.get("videoId")
            if vid:
                t = "".join(r.get("text", "") for r in vr.get("title", {}).get("runs", []))
                pub = vr.get("publishedTimeText", {}).get("simpleText", "")
                dur = vr.get("lengthText", {}).get("simpleText", "")
                ch_runs = vr.get("ownerText", {}).get("runs", []) or vr.get("longBylineText", {}).get("runs", [])
                ch_name = ch_runs[0].get("text", "") if ch_runs else ""
                ch_id = ""
                if ch_runs:
                    ch_id = ch_runs[0].get("navigationEndpoint", {}).get("browseEndpoint", {}).get("browseId", "")
                rec = out_videos.setdefault(vid, {"id": vid, "title": t, "pubText": pub, "durText": dur, "channel": ch_name, "channelId": ch_id, "tags": []})
                if not rec["title"] and t:
                    rec["title"] = t
                if source_tag not in rec["tags"]:
                    rec["tags"].append(source_tag)
        elif "playlistVideoRenderer" in obj:
            pvr = obj["playlistVideoRenderer"]
            vid = pvr.get("videoId")
            if vid:
                t = "".join(r.get("text", "") for r in pvr.get("title", {}).get("runs", []))
                dur = pvr.get("lengthText", {}).get("simpleText", "")
                rec = out_videos.setdefault(vid, {"id": vid, "title": t, "pubText": "", "durText": dur, "channel": "", "channelId": "", "tags": []})
                if source_tag not in rec["tags"]:
                    rec["tags"].append(source_tag)
        elif "shortsLockupViewModel" in obj:
            sv = obj["shortsLockupViewModel"]
            vid = sv.get("onTap", {}).get("innertubeCommand", {}).get("reelWatchEndpoint", {}).get("videoId", "")
            t = sv.get("overlayMetadata", {}).get("primaryText", {}).get("content", "")
            if vid:
                rec = out_videos.setdefault(vid, {"id": vid, "title": t, "pubText": "short", "durText": "", "channel": "", "channelId": "", "tags": []})
                if source_tag not in rec["tags"]:
                    rec["tags"].append(source_tag)
        elif "reelItemRenderer" in obj:
            rr = obj["reelItemRenderer"]
            vid = rr.get("videoId")
            t = rr.get("headline", {}).get("simpleText", "")
            if vid:
                rec = out_videos.setdefault(vid, {"id": vid, "title": t, "pubText": "short", "durText": "", "channel": "", "channelId": "", "tags": []})
                if source_tag not in rec["tags"]:
                    rec["tags"].append(source_tag)
        elif "playlistRenderer" in obj:
            plr = obj["playlistRenderer"]
            pid = plr.get("playlistId")
            t = plr.get("title", {}).get("simpleText", "")
            if pid and t:
                out_playlists[pid] = {"id": pid, "title": t, "tag": source_tag}
        elif "lockupViewModel" in obj:
            lv = obj["lockupViewModel"]
            cid = lv.get("contentId", "")
            ctype = lv.get("contentType", "")
            if ctype == "LOCKUP_CONTENT_TYPE_PLAYLIST" and cid:
                t = lv.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {}).get("content", "")
                if t:
                    out_playlists[cid] = {"id": cid, "title": t, "tag": source_tag}
        for v in obj.values():
            walk_items(v, out_videos, out_playlists, source_tag)
    elif isinstance(obj, list):
        for v in obj:
            walk_items(v, out_videos, out_playlists, source_tag)


def resolve_channel(name: str, known_id: str, aliases: list):
    if known_id:
        return {"name": name, "channelId": known_id, "resolvedTitle": name, "method": "known"}
    queries = [f"{aliases[0]} 유튜브 공식", aliases[0]]
    for q in queries:
        try:
            url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(q)}&sp=EgIQAg%253D%253D"
            html = fetch_html(url)
            d = extract_json(html, "var ytInitialData = ")
            cands = []
            def walk(o):
                if isinstance(o, dict):
                    if "channelRenderer" in o:
                        cr = o["channelRenderer"]
                        cid = cr.get("channelId", "")
                        title = cr.get("title", {}).get("simpleText", "")
                        subs = cr.get("videoCountText", {}).get("simpleText", "") or cr.get("subscriberCountText", {}).get("simpleText", "")
                        cands.append((cid, title, subs))
                    for v in o.values():
                        walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(d)
            if cands:
                # prefer exact/alias match
                for al in aliases:
                    for cid, title, subs in cands:
                        if title.replace(" ", "").lower() == al.replace(" ", "").lower():
                            return {"name": name, "channelId": cid, "resolvedTitle": title, "method": f"exact:{q}"}
                for al in aliases:
                    for cid, title, subs in cands:
                        if al.replace(" ", "").lower() in title.replace(" ", "").lower():
                            return {"name": name, "channelId": cid, "resolvedTitle": title, "method": f"sub:{q}"}
                return {"name": name, "channelId": cands[0][0], "resolvedTitle": cands[0][1], "method": f"first:{q}"}
        except Exception as e:
            last_err = str(e)
    return {"name": name, "channelId": None, "resolvedTitle": None, "method": "failed"}


def is_ku_relevant(title: str) -> bool:
    t = title or ""
    return any(k in t for k in ["고려대", "고대", "안암", "조희대", "학생총회", "자유발언", "시국선언", "중앙광장", "KUTV"])


def fetch_player_meta(vid: str):
    try:
        html = fetch_html(f"https://www.youtube.com/watch?v={vid}", timeout=18)
        pr = extract_json(html, "var ytInitialPlayerResponse = ")
        if not pr:
            return None
        vd = pr.get("videoDetails", {})
        mf = pr.get("microformat", {}).get("playerMicroformatRenderer", {})
        pub_raw = mf.get("publishDate") or mf.get("uploadDate") or ""
        pub_kst = None
        if pub_raw:
            try:
                if len(pub_raw) == 10:
                    pub_kst = dt.datetime.fromisoformat(pub_raw + "T12:00:00+09:00")
                else:
                    pub_kst = dt.datetime.fromisoformat(pub_raw.replace("Z", "+00:00")).astimezone(KST)
            except Exception:
                pass
        return {
            "id": vid,
            "title": vd.get("title", ""),
            "author": vd.get("author", ""),
            "channelId": vd.get("channelId", ""),
            "lengthSeconds": int(vd.get("lengthSeconds", 0) or 0),
            "publishDate": pub_raw,
            "publishKST": pub_kst.isoformat() if pub_kst else None,
            "isAfterDec17": (pub_kst >= CUTOFF_KST) if pub_kst else None,
            "isLiveContent": bool(vd.get("isLiveContent")),
            "viewCount": int(vd.get("viewCount", 0) or 0),
            "shortDescription": (vd.get("shortDescription", "") or "")[:1200],
            "hasCaptions": bool(pr.get("captions", {}).get("playerCaptionsTracklistRenderer", {}).get("captionTracks")),
        }
    except Exception as e:
        return {"id": vid, "error": str(e)}


def classify_video(m: dict) -> str:
    t = (m.get("title") or "")
    d = (m.get("shortDescription") or "")
    dur = m.get("lengthSeconds") or 0
    author = m.get("author") or ""
    if "시국선언" in t and "학생총회" not in t:
        return "other_declaration"
    if m.get("id") == "y66tYxay3q0":
        return "kutv_master_live"
    if dur >= 1800 or "풀영상" in t or "LIVE" in t or "🔴" in t or "생중계" in t:
        return "livestream_mirror"
    if "학생총회" in t or "고대" in t or "고려대" in t or "안암" in t:
        if "인터뷰" in t or "듣고" in t or "반응" in t:
            return "interview"
        if "[고려대학교 학생총회 연설]" in t or "[고려대 학생총회]" in t or "자유발언" in t and not any(x in t for x in ["하이라이트", "모음", "총정리", "재구성", "판읽기", "요약"]):
            if dur <= 600:
                return "individual_speech_clip"
        if "연설" in t and dur <= 600 and not any(x in t for x in ["하이라이트", "모음", "총정리"]):
            return "individual_speech_clip"
        if any(x in t for x in ["하이라이트", "모음", "재구성", "판읽기", "총정리", "9시간", "102명", "2151명", "2,151명", "가결", "뉴스", "현장"]):
            if dur <= 420 and ("발언" in t or "연설" in t) and author in ("매일신문 뉴스M", "조선일보", "뉴스핌TV") and not any(x in t for x in ["하이라이트", "모음", "재구성", "판읽기"]):
                return "individual_speech_clip"
            return "news_or_highlight"
        if dur <= 420 and ("\"" in t or "“" in t or "‘" in t) and any(x in t for x in ["고려대", "고대", "학생총회", "탄핵", "자유발언"]):
            return "possible_individual_clip"
        return "news_or_highlight"
    return "other_ku"


def pw_scroll_channel(channel_id: str, name: str, max_scrolls: int = 12):
    """Use Playwright to scroll /videos and /shorts and /search?query=학생총회 on high-yield channels."""
    found = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=EXE, headless=True)
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        page = ctx.new_page()
        for tab_url, tag in [
            (f"https://www.youtube.com/channel/{channel_id}/videos", f"pw:{name}:videos"),
            (f"https://www.youtube.com/channel/{channel_id}/shorts", f"pw:{name}:shorts"),
            (f"https://www.youtube.com/channel/{channel_id}/search?query={urllib.parse.quote('학생총회')}", f"pw:{name}:search_assembly"),
            (f"https://www.youtube.com/channel/{channel_id}/search?query={urllib.parse.quote('고려대')}", f"pw:{name}:search_ku"),
        ]:
            try:
                page.goto(tab_url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(2000)
                prev_cnt = 0
                stale = 0
                for _ in range(max_scrolls):
                    page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
                    page.wait_for_timeout(1200)
                    cnt = page.evaluate("() => document.querySelectorAll('ytd-rich-item-renderer, ytd-video-renderer, ytd-reel-item-renderer, ytm-shorts-lockup-view-model').length")
                    if cnt == prev_cnt:
                        stale += 1
                        if stale >= 3:
                            break
                    else:
                        stale = 0
                        prev_cnt = cnt
                items = page.evaluate("""() => {
                    const res = [];
                    document.querySelectorAll('a[href*="/watch?v="], a[href*="/shorts/"]').forEach(a => {
                        const h = a.getAttribute('href') || '';
                        const t = (a.getAttribute('title') || a.innerText || '').replace(/\\s+/g, ' ').trim();
                        if (t && t.length >= 4) res.push({h, t});
                    });
                    return res;
                }""")
                for it in items:
                    m = re.search(r"(?:watch\?v=|/shorts/)([A-Za-z0-9_-]{11})", it["h"])
                    if m and is_ku_relevant(it["t"]):
                        vid = m.group(1)
                        rec = found.setdefault(vid, {"id": vid, "title": it["t"][:200], "pubText": "", "durText": "", "channel": name, "channelId": channel_id, "tags": []})
                        if tag not in rec["tags"]:
                            rec["tags"].append(tag)
            except Exception as e:
                print(f"  PW err {name} {tab_url}: {e}", flush=True)
        b.close()
    print(f"  PW scroll {name}: {len(found)} relevant IDs", flush=True)
    return found


def main():
    print("=== 1. Resolving 20 YouTube channels ===", flush=True)
    resolved = []
    for name, known_id, aliases in CHANNELS:
        r = resolve_channel(name, known_id, aliases)
        resolved.append(r)
        print(f"  {name}: {r['channelId']} ({r['resolvedTitle']}, {r['method']})", flush=True)

    videos = {}
    playlists = {}

    print("\n=== 2. Channel-scoped search, /videos, /shorts, /playlists ===", flush=True)
    for r in resolved:
        cid = r["channelId"]
        name = r["name"]
        if not cid:
            continue
        urls = [
            (f"https://www.youtube.com/channel/{cid}/videos", f"ch:{name}:videos"),
            (f"https://www.youtube.com/channel/{cid}/shorts", f"ch:{name}:shorts"),
            (f"https://www.youtube.com/channel/{cid}/playlists", f"ch:{name}:playlists"),
        ]
        for kw in CH_KEYWORDS:
            urls.append((f"https://www.youtube.com/channel/{cid}/search?query={urllib.parse.quote(kw)}", f"ch:{name}:q={kw}"))
        before = len(videos)
        for u, tag in urls:
            try:
                html = fetch_html(u, timeout=18)
                d = extract_json(html, "var ytInitialData = ")
                if d:
                    tmp_v = {}
                    walk_items(d, tmp_v, playlists, tag)
                    for vid, rec in tmp_v.items():
                        if is_ku_relevant(rec["title"]) or "q=" in tag:
                            if is_ku_relevant(rec["title"]):
                                cur = videos.setdefault(vid, rec)
                                for tg in rec["tags"]:
                                    if tg not in cur["tags"]:
                                        cur["tags"].append(tg)
                                if not cur.get("channel"):
                                    cur["channel"] = name
                                if not cur.get("channelId"):
                                    cur["channelId"] = cid
            except Exception as e:
                print(f"  err {name} {tag}: {e}", flush=True)
        print(f"  {name}: +{len(videos)-before} new KU IDs (total={len(videos)})", flush=True)

    print("\n=== 3. Scanning matching playlists ===", flush=True)
    rel_playlists = [pl for pl in playlists.values() if is_ku_relevant(pl["title"]) or "학생총회" in pl["title"] or "총회" in pl["title"]]
    print(f"  Found {len(playlists)} total playlists, {len(rel_playlists)} relevant", flush=True)
    for pl in rel_playlists:
        try:
            html = fetch_html(f"https://www.youtube.com/playlist?list={pl['id']}", timeout=20)
            d = extract_json(html, "var ytInitialData = ")
            tmp_v = {}
            walk_items(d, tmp_v, {}, f"pl:{pl['id']}")
            for vid, rec in tmp_v.items():
                cur = videos.setdefault(vid, rec)
                if f"pl:{pl['id']}" not in cur["tags"]:
                    cur["tags"].append(f"pl:{pl['id']}")
            print(f"  PL {pl['id']} '{pl['title']}': {len(tmp_v)} videos", flush=True)
        except Exception as e:
            print(f"  PL err {pl['id']}: {e}", flush=True)

    print("\n=== 4. Global YouTube search (7 keywords) ===", flush=True)
    for kw in GLOBAL_KEYWORDS:
        # Both relevance and upload-date sorted (sp=CAI%253D)
        for sp, sp_tag in [("", "rel"), ("&sp=CAI%253D", "date")]:
            try:
                url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(kw)}{sp}"
                html = fetch_html(url, timeout=20)
                d = extract_json(html, "var ytInitialData = ")
                tmp_v = {}
                walk_items(d, tmp_v, playlists, f"global:{kw}:{sp_tag}")
                added = 0
                for vid, rec in tmp_v.items():
                    if is_ku_relevant(rec["title"]):
                        if vid not in videos:
                            added += 1
                        cur = videos.setdefault(vid, rec)
                        tg = f"global:{kw}:{sp_tag}"
                        if tg not in cur["tags"]:
                            cur["tags"].append(tg)
                print(f"  global '{kw}' ({sp_tag}): {len(tmp_v)} raw, +{added} new KU", flush=True)
            except Exception as e:
                print(f"  global err '{kw}': {e}", flush=True)

    print("\n=== 5. Deep Playwright scroll on high-yield channels ===", flush=True)
    # Count candidate IDs per resolved channel
    high_yield = ["매일신문 뉴스M", "조선일보", "뉴스핌", "서울신문", "한국경제", "한국일보", "YTN", "KBS", "MBC", "SBS", "JTBC", "채널A", "TV조선", "MBN", "고대신문", "KUTV"]
    for r in resolved:
        if r["name"] in high_yield and r["channelId"]:
            max_s = 16 if r["name"] in ("매일신문 뉴스M", "뉴스핌", "조선일보") else 6
            pw_found = pw_scroll_channel(r["channelId"], r["name"], max_scrolls=max_s)
            for vid, rec in pw_found.items():
                cur = videos.setdefault(vid, rec)
                for tg in rec["tags"]:
                    if tg not in cur["tags"]:
                        cur["tags"].append(tg)

    # Also include any existing IDs from data/voices102.json and research/individual_clips_full.json
    existing_v = json.loads((ROOT / "data/voices102.json").read_text(encoding="utf-8"))
    for v in existing_v.get("voices", []):
        for k_id in [v.get("video", {}).get("id") if isinstance(v.get("video"), dict) else None,
                     v.get("kutv", {}).get("thumbFrom") if isinstance(v.get("kutv"), dict) else None]:
            if k_id and len(k_id) == 11 and k_id != "y66tYxay3q0":
                videos.setdefault(k_id, {"id": k_id, "title": "", "tags": ["existing_voices102"]})
        for rel in v.get("related", []):
            rid = rel.get("id")
            if rid and len(rid) == 11 and rid != "y66tYxay3q0":
                videos.setdefault(rid, {"id": rid, "title": rel.get("label", ""), "tags": ["existing_voices102_related"]})

    print(f"\n=== 6. Fetching exact player metadata for {len(videos)} candidate video IDs ===", flush=True)
    metas = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(fetch_player_meta, vid): vid for vid in videos.keys()}
        done = 0
        for f in as_completed(futs):
            vid = futs[f]
            done += 1
            res = f.result()
            if res:
                res["tags"] = videos[vid].get("tags", [])
                res["category"] = classify_video(res)
                metas[vid] = res
            if done % 50 == 0 or done == len(videos):
                print(f"  fetched {done}/{len(videos)}", flush=True)

    # Filter strictly Dec 17+ KST
    after17 = {vid: m for vid, m in metas.items() if m.get("isAfterDec17") is True and is_ku_relevant(m.get("title", "") + " " + m.get("shortDescription", "")[:200])}
    # Always include y66tYxay3q0
    if "y66tYxay3q0" in metas:
        after17["y66tYxay3q0"] = metas["y66tYxay3q0"]

    # Per-channel summary across 20 target channels
    ch_summary = []
    for r in resolved:
        cid = r["channelId"]
        items = [m for m in after17.values() if m.get("channelId") == cid]
        indiv = [m for m in items if m.get("category") in ("individual_speech_clip", "possible_individual_clip")]
        ch_summary.append({
            "name": r["name"],
            "channelId": cid,
            "resolvedTitle": r["resolvedTitle"],
            "totalDec17Plus": len(items),
            "individualClipCount": len(indiv),
            "videoIds": [m["id"] for m in sorted(items, key=lambda x: x.get("publishKST") or "")],
        })

    cat_counts = {}
    for m in after17.values():
        c = m.get("category", "?")
        cat_counts[c] = cat_counts.get(c, 0) + 1

    out = {
        "asOf": "2026-12-19",
        "cutoffKST": CUTOFF_KST.isoformat(),
        "channelsResolved": resolved,
        "relevantPlaylists": rel_playlists,
        "totalCandidatesFetched": len(metas),
        "totalDec17PlusRelevant": len(after17),
        "categoryCounts": cat_counts,
        "channelSummary": ch_summary,
        "videos": sorted(after17.values(), key=lambda x: (x.get("publishKST") or "", x.get("author") or "")),
    }
    (RESEARCH / "external_20channels_catalog.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nDONE! Saved external_20channels_catalog.json: totalDec17Plus={len(after17)}, cats={cat_counts}", flush=True)
    for cs in ch_summary:
        print(f"  {cs['name']}: total={cs['totalDec17Plus']}, indiv={cs['individualClipCount']}", flush=True)


if __name__ == "__main__":
    main()

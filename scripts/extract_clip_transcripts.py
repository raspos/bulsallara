import json
import glob
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(r"c:\Users\kimwo\OneDrive\바탕 화면\_Projects\bulsallara")
RESEARCH = ROOT / "research"
OUT_DIR = RESEARCH / "clip_transcripts"
OUT_DIR.mkdir(parents=True, exist_ok=True)
EXE = glob.glob(r"C:\Users\kimwo\AppData\Local\ms-playwright\chromium-1255\**\chrome.exe", recursive=True)[0]


def parse_hms(s: str) -> int:
    parts = [int(x) for x in s.strip().split(":") if x.isdigit()]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return -1


def fmt_hms(sec: int) -> str:
    h, rem = divmod(max(0, int(sec)), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def norm(s: str) -> str:
    return re.sub(r"[^가-힣a-zA-Z0-9]", "", s or "").lower()


def extract_one(page, vid: str) -> dict:
    url = f"https://www.youtube.com/watch?v={vid}"
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(2800)
        clicked = "none"
        for _ in range(2):
            clicked = page.evaluate("""() => {
                const exp = document.querySelector('tp-yt-paper-button#expand') || document.querySelector('#description-inline-expander #expand');
                if (exp) { try { exp.scrollIntoView(); exp.click(); } catch(e){} }
                const btns = [...document.querySelectorAll('ytd-video-description-transcript-section-renderer button, button[aria-label*="스크립트"], button[aria-label*="transcript" i]')];
                const vis = btns.filter(b => b.offsetParent !== null);
                if (vis.length) { vis[0].scrollIntoView(); vis[0].click(); return 'vis:' + vis.length; }
                if (btns.length) { btns[0].click(); return 'js:' + btns.length; }
                return 'none';
            }""")
            if clicked != "none":
                break
            page.wait_for_timeout(1800)
        cnt = 0
        for _ in range(10):
            cnt = page.evaluate("() => document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model').length")
            if cnt > 0:
                break
            page.wait_for_timeout(700)
        segs = []
        if cnt > 0:
            raw = page.evaluate("""() => {
                return [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')].map(el => {
                    const tsEl = el.querySelector('.segment-timestamp, .ytwTranscriptSegmentViewModelTimestamp, [class*="timestamp" i], [class*="Timestamp"]');
                    const txEl = el.querySelector('.segment-text, yt-formatted-string, .yt-core-attributed-string, [class*="text" i]');
                    let ts = tsEl ? tsEl.textContent.trim() : '';
                    let tx = txEl ? txEl.textContent.trim() : '';
                    return { ts, tx, raw: el.innerText.replace(/\\s+/g, ' ').trim() };
                });
            }""")
            for r in raw:
                m = re.search(r"(\d{1,2}:\d{2}(?::\d{2})?)", r["ts"] or r["raw"])
                if not m:
                    continue
                sec = parse_hms(m.group(1))
                tx = re.sub(r"^(?:\d+시간\s*)?(?:\d+분\s*)?(?:\d+초\s*)", "", r["tx"]).strip()
                if not tx or tx == r["ts"]:
                    tx = re.sub(r"^\d{1,2}:\d{2}(?::\d{2})?\s*", "", r["raw"])
                    tx = re.sub(r"^(?:\d+시간\s*)?(?:\d+분\s*)?(?:\d+초\s*)", "", tx).strip()
                segs.append({"sec": sec, "text": re.sub(r"\s+", " ", tx)})
        return {"videoId": vid, "clicked": clicked, "segmentCount": len(segs), "segments": segs}
    except Exception as e:
        return {"videoId": vid, "error": str(e), "segmentCount": 0, "segments": []}


def build_kutv_ngram_index(kutv_segs: list, n: int = 8):
    """Build character n-gram index over concatenated normalized KUTV text, mapping char pos -> segment index."""
    chars = []
    pos_to_sec = []
    for s in kutv_segs:
        ns = norm(s["text"])
        if not ns:
            continue
        chars.append(ns)
        pos_to_sec.extend([s["sec"]] * len(ns))
    full = "".join(chars)
    idx = {}
    for i in range(0, max(0, len(full) - n + 1), 2):
        g = full[i:i + n]
        lst = idx.get(g)
        if lst is None:
            idx[g] = [i]
        elif len(lst) < 8:
            lst.append(i)
    return full, pos_to_sec, idx


def align_clip(clip_text: str, full: str, pos_to_sec: list, idx: dict, kutv_segs: list, n: int = 8):
    nc = norm(clip_text)
    if len(nc) < 20:
        return None
    # Vote on candidate offset = kutv_pos - clip_pos bucketed by 15 chars
    votes = {}
    hits_pos = {}
    step = max(2, len(nc) // 60)
    total_probes = 0
    for j in range(0, max(0, len(nc) - n + 1), step):
        g = nc[j:j + n]
        total_probes += 1
        positions = idx.get(g)
        if not positions:
            continue
        for p in positions:
            off = (p - j) // 25 * 25
            votes[off] = votes.get(off, 0) + 1
            hits_pos.setdefault(off, []).append(p)
    if not votes:
        return None
    best_off, best_votes = max(votes.items(), key=lambda x: x[1])
    # Also combine neighbor bucket
    combo_votes = best_votes + votes.get(best_off - 25, 0) + votes.get(best_off + 25, 0)
    ps = hits_pos[best_off] + hits_pos.get(best_off - 25, []) + hits_pos.get(best_off + 25, [])
    if not ps:
        return None
    score = round(combo_votes / max(1, total_probes), 3)
    if score < 0.08 or combo_votes < 3:
        return {"matched": False, "score": score, "votes": combo_votes}
    # Estimate span from best offset + clip length
    est_start_pos = max(0, min(len(pos_to_sec) - 1, min(ps)))
    est_end_pos = max(est_start_pos, min(len(pos_to_sec) - 1, max(ps) + n))
    start_sec = pos_to_sec[est_start_pos]
    end_sec = pos_to_sec[est_end_pos]
    # Pre-context (45s prior) to recover trimmed self-introduction
    pre_segs = [s for s in kutv_segs if start_sec - 50 <= s["sec"] <= start_sec + 10]
    pre_text = " ".join(s["text"] for s in pre_segs)
    return {
        "matched": True,
        "score": score,
        "votes": combo_votes,
        "kutvStartSec": start_sec,
        "kutvEndSec": end_sec,
        "kutvStartHMS": fmt_hms(start_sec),
        "kutvEndHMS": fmt_hms(end_sec),
        "preContextText": pre_text[:500],
    }


def main():
    cat = json.loads((RESEARCH / "external_20channels_catalog.json").read_text(encoding="utf-8"))
    v102 = json.loads((ROOT / "data/voices102.json").read_text(encoding="utf-8"))
    kutv = json.loads((RESEARCH / "kutv_full_transcript.json").read_text(encoding="utf-8"))
    kutv_segs = kutv["segments"]

    # Collect all individual/possible individual/interview clip IDs
    target_ids = {}
    for m in cat["videos"]:
        if m.get("category") in ("individual_speech_clip", "possible_individual_clip", "interview"):
            target_ids[m["id"]] = {"title": m.get("title", ""), "author": m.get("author", ""), "lengthSeconds": m.get("lengthSeconds", 0), "category": m.get("category")}
    for v in v102.get("voices", []):
        for k_id in [v.get("video", {}).get("id") if isinstance(v.get("video"), dict) else None,
                     v.get("kutv", {}).get("thumbFrom") if isinstance(v.get("kutv"), dict) else None]:
            if k_id and len(k_id) == 11 and k_id != "y66tYxay3q0":
                target_ids.setdefault(k_id, {"title": v.get("role", ""), "author": "", "lengthSeconds": 0, "category": "existing_voices102"})

    print(f"Extracting transcripts for {len(target_ids)} clip IDs...", flush=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=EXE, headless=True)
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        page = ctx.new_page()
        for i, (vid, info) in enumerate(sorted(target_ids.items()), 1):
            out_path = OUT_DIR / f"{vid}.json"
            if out_path.exists():
                existing = json.loads(out_path.read_text(encoding="utf-8"))
                if existing.get("segmentCount", 0) > 0:
                    print(f"  [{i}/{len(target_ids)}] {vid}: cached ({existing['segmentCount']} segs)", flush=True)
                    continue
            res = extract_one(page, vid)
            res["title"] = info["title"]
            res["author"] = info["author"]
            res["category"] = info["category"]
            out_path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  [{i}/{len(target_ids)}] {vid}: {res['segmentCount']} segs ({res['author'] or info['category']})", flush=True)
        b.close()

    print("\nAligning clips to KUTV full transcript...", flush=True)
    full, pos_to_sec, idx = build_kutv_ngram_index(kutv_segs, n=8)
    alignments = []
    matched_n = 0
    for vid, info in sorted(target_ids.items()):
        p_file = OUT_DIR / f"{vid}.json"
        if not p_file.exists():
            continue
        data = json.loads(p_file.read_text(encoding="utf-8"))
        text = " ".join(s["text"] for s in data.get("segments", []))
        al = align_clip(text, full, pos_to_sec, idx, kutv_segs, n=8)
        if al and al.get("matched"):
            matched_n += 1
        rec = {
            "videoId": vid,
            "author": info["author"],
            "title": info["title"],
            "category": info["category"],
            "lengthSeconds": info["lengthSeconds"],
            "segmentCount": data.get("segmentCount", 0),
            "alignment": al,
        }
        alignments.append(rec)

    out = {"totalClips": len(alignments), "matchedCount": matched_n, "clips": alignments}
    (RESEARCH / "clip_kutv_alignment.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DONE! Aligned {matched_n}/{len(alignments)} clips -> clip_kutv_alignment.json", flush=True)


if __name__ == "__main__":
    main()

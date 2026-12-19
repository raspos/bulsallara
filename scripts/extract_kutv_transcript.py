import glob
import json
import os
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(r"c:\Users\kimwo\OneDrive\바탕 화면\_Projects\bulsallara")
RESEARCH = ROOT / "research"
CHUNKS_DIR = RESEARCH / "kutv_chunks"
RESEARCH.mkdir(parents=True, exist_ok=True)
CHUNKS_DIR.mkdir(parents=True, exist_ok=True)

VIDEO_ID = "y66tYxay3q0"
URL = f"https://www.youtube.com/watch?v={VIDEO_ID}"
EXE = glob.glob(r"C:\Users\kimwo\AppData\Local\ms-playwright\chromium-1255\**\chrome.exe", recursive=True)[0]


def parse_hms(s: str) -> int:
    s = s.strip()
    parts = [int(x) for x in s.split(":") if x.isdigit()]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return -1


def fmt_hms(sec: int) -> str:
    h, rem = divmod(max(0, int(sec)), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def chunk_label(idx: int, start_s: int, end_s: int) -> str:
    sh, sm = divmod(start_s // 60, 60)
    eh, em = divmod((end_s + 59) // 60, 60) if end_s % 60 else divmod(end_s // 60, 60)
    return f"chunk_{idx:02d}_{sh:02d}{sm:02d}_{eh:02d}{em:02d}"


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=EXE, headless=True)
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        page = ctx.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4500)

        meta = page.evaluate("""() => {
            const pr = window.ytInitialPlayerResponse || {};
            const vd = pr.videoDetails || {};
            const mf = (pr.microformat || {}).playerMicroformatRenderer || {};
            const sb = ((pr.storyboards || {}).playerStoryboardSpecRenderer || {}).spec || '';
            return {
                videoId: vd.videoId,
                title: vd.title,
                author: vd.author,
                channelId: vd.channelId,
                lengthSeconds: Number(vd.lengthSeconds || 0),
                isLiveContent: !!vd.isLiveContent,
                viewCount: vd.viewCount,
                publishDate: mf.publishDate,
                uploadDate: mf.uploadDate,
                liveBroadcastDetails: mf.liveBroadcastDetails || null,
                shortDescription: vd.shortDescription || '',
                storyboardSpec: sb
            };
        }""")
        print("META:", meta["title"], "len=", meta["lengthSeconds"], "pub=", meta["publishDate"], flush=True)
        (RESEARCH / "kutv_storyboard_meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        # Wait for page hydration and transcript button to attach
        clicked = "none"
        for attempt in range(1, 5):
            page.wait_for_timeout(3000)
            clicked = page.evaluate("""() => {
                const exp = document.querySelector('tp-yt-paper-button#expand') || document.querySelector('#description-inline-expander #expand');
                if (exp) { try { exp.scrollIntoView(); exp.click(); } catch(e){} }
                const btns = [...document.querySelectorAll('ytd-video-description-transcript-section-renderer button, button[aria-label*="스크립트"], button[aria-label*="transcript" i]')];
                const vis = btns.filter(b => b.offsetParent !== null);
                if (vis.length) { vis[0].scrollIntoView(); vis[0].click(); return 'vis:' + vis.length; }
                if (btns.length) { btns[0].click(); return 'js:' + btns.length; }
                return 'none';
            }""")
            print(f"Transcript click attempt {attempt}: {clicked}", flush=True)
            if clicked != "none":
                break
            page.evaluate("window.scrollTo(0, 450)")
        page.wait_for_timeout(6000)

        # Wait up to 30s for segments to appear (and retry clicking if 0)
        cnt = 0
        for i in range(30):
            cnt = page.evaluate("() => document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model').length")
            if cnt > 0:
                break
            if i == 10:
                page.evaluate("""() => {
                    const btns = [...document.querySelectorAll('ytd-video-description-transcript-section-renderer button, button[aria-label*="스크립트"]')];
                    btns.forEach(b => { try { b.click(); } catch(e){} });
                }""")
            page.wait_for_timeout(1000)
        print("Initial segments DOM count:", cnt, flush=True)

        # Sample DOM structure of first segment
        sample_html = page.evaluate("""() => {
            const el = document.querySelector('ytd-transcript-segment-renderer, transcript-segment-view-model');
            return el ? { tag: el.tagName, html: el.outerHTML.slice(0, 600), text: el.innerText } : null;
        }""")
        print("Sample seg:", sample_html["tag"] if sample_html else None, repr(sample_html["text"]) if sample_html else None, flush=True)

        # Extract all segments cleanly
        raw_segs = page.evaluate("""() => {
            const els = [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')];
            return els.map(el => {
                const tsEl = el.querySelector('.segment-timestamp, .ytwTranscriptSegmentViewModelTimestamp, [class*="timestamp" i], [class*="Timestamp"]');
                const txEl = el.querySelector('.segment-text, yt-formatted-string, .yt-core-attributed-string, [class*="text" i]');
                let ts = tsEl ? tsEl.textContent.trim() : '';
                let tx = txEl ? txEl.textContent.trim() : '';
                if (!ts || !tx) {
                    const m = el.innerText.replace(/\\s+/g, ' ').trim().match(/^(\\d{1,2}:\\d{2}(?::\\d{2})?)\\s+(.*)$/);
                    if (m) {
                        if (!ts) ts = m[1];
                        if (!tx) tx = m[2];
                    }
                }
                return { ts, tx, raw: el.innerText.replace(/\\s+/g, ' ').trim() };
            });
        }""")

        segments = []
        last_sec = -1
        for r in raw_segs:
            ts = r["ts"]
            m = re.search(r"(\d{1,2}:\d{2}(?::\d{2})?)", ts)
            if not m:
                continue
            sec = parse_hms(m.group(1))
            if sec < 0:
                continue
            # Strip spoken-duration prefix like "11분 6초 " or "1시간 2분 3초 " if leaked into tx
            tx = r["tx"]
            tx = re.sub(r"^(?:\d+시간\s*)?(?:\d+분\s*)?(?:\d+초\s*)", "", tx).strip()
            tx = re.sub(r"\s+", " ", tx)
            # Clean exact duplicate if ts == tx
            if not tx or tx == ts:
                raw_rest = re.sub(r"^\d{1,2}:\d{2}(?::\d{2})?\s*", "", r["raw"])
                raw_rest = re.sub(r"^(?:\d+시간\s*)?(?:\d+분\s*)?(?:\d+초\s*)", "", raw_rest).strip()
                tx = raw_rest
            segments.append({"sec": sec, "hms": fmt_hms(sec), "ts": m.group(1), "text": tx})
            last_sec = sec

        # Sort just in case and preserve order for same timestamp
        segments.sort(key=lambda x: x["sec"])
        total_len = meta["lengthSeconds"] or 32860

        out_full = {
            "videoId": VIDEO_ID,
            "title": meta["title"],
            "lengthSeconds": total_len,
            "lengthHMS": fmt_hms(total_len),
            "segmentCount": len(segments),
            "firstSec": segments[0]["sec"] if segments else None,
            "firstHMS": segments[0]["hms"] if segments else None,
            "lastSec": segments[-1]["sec"] if segments else None,
            "lastHMS": segments[-1]["hms"] if segments else None,
            "basis": "YouTube 한국어 자동 생성 자막 (ASR, 원본 음성 대조 대기)",
            "segments": segments,
        }
        (RESEARCH / "kutv_full_transcript.json").write_text(
            json.dumps(out_full, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"SAVED kutv_full_transcript.json: {len(segments)} segs, {out_full['firstHMS']} -> {out_full['lastHMS']}", flush=True)

        # Gaps >= 60s
        gaps = []
        if segments:
            if segments[0]["sec"] >= 60:
                gaps.append({"startSec": 0, "endSec": segments[0]["sec"], "durSec": segments[0]["sec"],
                             "startHMS": "00:00:00", "endHMS": segments[0]["hms"], "note": "stream start before first ASR segment"})
            for a, b_seg in zip(segments, segments[1:]):
                diff = b_seg["sec"] - a["sec"]
                if diff >= 60:
                    gaps.append({"startSec": a["sec"], "endSec": b_seg["sec"], "durSec": diff,
                                 "startHMS": a["hms"], "endHMS": b_seg["hms"],
                                 "before": a["text"][:60], "after": b_seg["text"][:60]})
            if total_len - segments[-1]["sec"] >= 60:
                gaps.append({"startSec": segments[-1]["sec"], "endSec": total_len, "durSec": total_len - segments[-1]["sec"],
                             "startHMS": segments[-1]["hms"], "endHMS": fmt_hms(total_len), "note": "after last ASR segment"})
        (RESEARCH / "kutv_gaps.json").write_text(
            json.dumps({"thresholdSec": 60, "count": len(gaps), "gaps": gaps}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"SAVED kutv_gaps.json: {len(gaps)} gaps >= 60s", flush=True)

        # Split into 19 sequential 30-minute chunks (0..1800, ..., 32400..total_len)
        chunk_summary = []
        idx = 1
        for start_s in range(0, total_len, 1800):
            end_s = min(start_s + 1800, total_len)
            sub = [s for s in segments if start_s <= s["sec"] < end_s] if end_s < total_len else [s for s in segments if start_s <= s["sec"] <= end_s]
            lbl = chunk_label(idx, start_s, end_s)
            cj = {
                "chunk": idx,
                "label": lbl,
                "startSec": start_s,
                "endSec": end_s,
                "startHMS": fmt_hms(start_s),
                "endHMS": fmt_hms(end_s),
                "segmentCount": len(sub),
                "segments": sub,
            }
            (CHUNKS_DIR / f"{lbl}.json").write_text(json.dumps(cj, ensure_ascii=False, indent=2), encoding="utf-8")
            lines = [f"# Chunk {idx:02d}: {fmt_hms(start_s)} - {fmt_hms(end_s)} ({len(sub)} segments)"]
            for s in sub:
                lines.append(f"[{s['hms']}] ({s['sec']}s) {s['text']}")
            (CHUNKS_DIR / f"{lbl}.txt").write_text("\n".join(lines), encoding="utf-8")
            chunk_summary.append({"chunk": idx, "label": lbl, "startHMS": fmt_hms(start_s), "endHMS": fmt_hms(end_s), "segmentCount": len(sub)})
            idx += 1
        (CHUNKS_DIR / "_index.json").write_text(json.dumps(chunk_summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"SAVED {len(chunk_summary)} chunks in {CHUNKS_DIR}", flush=True)

        # Scroll comments section to find viewer-posted timestamp indexes
        ts_comments = []
        try:
            page.evaluate("window.scrollTo(0, 700)")
            page.wait_for_timeout(2500)
            for _ in range(8):
                page.evaluate("window.scrollBy(0, 1200)")
                page.wait_for_timeout(1200)
            # Click 'read more' on long comments
            page.evaluate("document.querySelectorAll('ytd-comment-thread-renderer #more').forEach(el => { try { el.click(); } catch(e){} })")
            page.wait_for_timeout(800)
            all_comments = page.evaluate("""() => {
                return [...document.querySelectorAll('ytd-comment-thread-renderer')].map(t => ({
                    author: (t.querySelector('#author-text')?.innerText || '').trim(),
                    text: (t.querySelector('#content-text')?.innerText || '').trim()
                }));
            }""")
            for c in all_comments:
                if re.search(r"\b\d{1,2}:\d{2}(?::\d{2})?\b", c["text"]):
                    ts_comments.append(c)
            print(f"Comments scanned: {len(all_comments)}, with timestamps: {len(ts_comments)}", flush=True)
        except Exception as e:
            print("Comment scan warning:", e, flush=True)

        (RESEARCH / "kutv_comments_timestamps.json").write_text(
            json.dumps({"count": len(ts_comments), "comments": ts_comments}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        b.close()


if __name__ == "__main__":
    main()

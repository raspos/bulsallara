"""
KUTV 원본 영상(y66tYxay3q0) 기반 발언자별 후보 프레임 추출 · 품질 평가 ·
Contact Sheet 제작 · 최종 WebP 다큐멘터리 썸네일/모자이크/타임라인 생성 파이프라인.

원칙:
- 대용량 영상 원본과 후보 프레임은 research/(gitignored)에만 저장한다.
- YouTube 접근/다운로드는 수행하지 않으며, 사용자가 준비한 로컬 영상 파일을 입력으로 사용한다.
- 허용 보정: 최소 밝기·대비 균형, 약한 자연 샤프닝, 16:9 리사이징(원본 해상도 초과 확대 금지).
- 금지: AI 얼굴 생성/복원, 표정 변경, 배경 합성, 워터마크(KUTV 로고) 제거.

사용 예시:
  python scripts/extract_kutv_thumbs.py --probe
  python scripts/extract_kutv_thumbs.py --mode extract
  python scripts/extract_kutv_thumbs.py --mode extract --only v-minseo --force
  python scripts/extract_kutv_thumbs.py --mode score
  python scripts/extract_kutv_thumbs.py --build-final
  python scripts/extract_kutv_thumbs.py --timeline-only
"""

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from skimage.filters import laplace
from skimage.metrics import structural_similarity as ssim

ROOT = Path(r"c:\Users\kimwo\OneDrive\바탕 화면\_Projects\bulsallara")
RESEARCH = ROOT / "research"
VIDEO_CACHE = RESEARCH / "video_cache"
CAND_DIR = RESEARCH / "kutv_candidates"
TL_CAND_DIR = RESEARCH / "kutv_timeline_candidates"
SHEET_DIR = RESEARCH / "kutv_contact_sheets"
MASTER_PATH = ROOT / "data" / "voices_master.json"
MANIFEST_PATH = ROOT / "data" / "voices_thumbs_manifest.json"
META_PATH = RESEARCH / "kutv_video_meta.json"
SCORED_PATH = CAND_DIR / "scored_candidates.json"
SELECTED_PATH = RESEARCH / "kutv_selected_frames.json"

OUT_VOICES = ROOT / "assets" / "images" / "voices"
OUT_VOICES_M = OUT_VOICES / "m"
OUT_VOICES_S = OUT_VOICES / "s"
OUT_TIMELINE = ROOT / "assets" / "images" / "timeline"
OUT_TIMELINE_M = OUT_TIMELINE / "m"

KUTV_VIDEO_ID = "y66tYxay3q0"
KUTV_CREDIT = "영상·사진 출처 | 고려대학교 교육TV방송국 KUTV"

# 「광장의 9시간」 주요 장면 후보 (실제 KUTV 자막 및 행사 기록 기반)
TIMELINE_SCENES = [
    {"id": "01", "slug": "convene", "eventClock": "12/17 18:30경", "startSec": 690, "endSec": 780,
     "title": "학생총회 소집과 첫 준비", "desc": "영하권 기온과 기말고사 기간, 중앙광장에 학생들이 모이기 시작하며 방송·음향 점검과 입장이 진행됐다."},
    {"id": "02", "slug": "early-wait", "eventClock": "12/17 19:00경", "startSec": 2264, "endSec": 2350,
     "title": "초반 참석 인원 부족 광장", "desc": "첫 성원 안내 당시 약 510명이 모인 상태로, 정족수 2,000명에 크게 못 미친 채 대기가 이어졌다."},
    {"id": "03", "slug": "open-mic-start", "eventClock": "12/17 20:58경", "startSec": 9310, "endSec": 9490,
     "title": "자유발언을 이어가는 학생들", "desc": "대기 시간 중 오픈마이크가 열려 학번과 학과를 넘나드는 첫 학생 발언이 시작됐다."},
    {"id": "04", "slug": "after-exam", "eventClock": "12/17 23:00경", "startSec": 16460, "endSec": 16560,
     "title": "기말고사를 마치고 합류하는 학생들", "desc": "오후 11시 무렵 대형 강의 시험 종료 이후 학생들이 속속 광장으로 돌아와 자리가 채워졌다."},
    {"id": "05", "slug": "support-goods", "eventClock": "12/18 00:12경", "startSec": 20935, "endSec": 21000,
     "title": "졸업생·익명의 간식과 핫팩 지원", "desc": "선배와 후원자들의 커피·간식·핫팩 전달 안내가 이어지며 추위 속 대기를 지탱했다."},
    {"id": "06", "slug": "cheering", "eventClock": "12/17 19:48경", "startSec": 5110, "endSec": 5200,
     "title": "학생들의 응원가와 현장 분위기", "desc": "개의를 기다리는 동안 응원가와 교가가 울려 퍼지며 추위 속 연대를 다졌다."},
    {"id": "07", "slug": "midnight", "eventClock": "12/18 00:00경", "startSec": 20129, "endSec": 20200,
     "title": "자정을 넘긴 중앙광장", "desc": "자정 집계에서 1,532명을 기록하며, 막차를 포기하고 남은 학생들의 발길이 이어졌다."},
    {"id": "08", "slug": "quorum-near", "eventClock": "12/18 00:52경", "startSec": 23290, "endSec": 23460,
     "title": "정족수 2,000명 충족 직전 정렬", "desc": "오픈마이크가 마무리되고 정확한 인원 집계와 표결을 위한 착석·오와열 정돈이 진행됐다."},
    {"id": "09", "slug": "opening", "eventClock": "12/18 01:04", "startSec": 23681, "endSec": 23730,
     "title": "2,151명 출석·공식 개의 선언", "desc": "소집 약 6시간 반 만인 오전 1시 4분, 출석 2,151명으로 학생총회 성사와 개의가 선언됐다."},
    {"id": "10", "slug": "debate", "eventClock": "12/18 01:20경", "startSec": 24711, "endSec": 24925,
     "title": "안건 발의 및 찬반 토론", "desc": "대표 소집 요구인의 안건 설명과 질의응답에 이어 찬성과 반대 토론이 번갈아 진행됐다."},
    {"id": "11", "slug": "voting", "eventClock": "12/18 02:46경", "startSec": 29470, "endSec": 29720,
     "title": "제1안건 거수 표결 진행", "desc": "찬반 토론 종결 후 참석자들이 피켓을 들어 거수 표결에 참여하고 집행부가 집계했다."},
    {"id": "12", "slug": "result", "eventClock": "12/18 02:58경", "startSec": 30187, "endSec": 30220,
     "title": "제1안건 가결 결과 발표", "desc": "총원 2,201명 중 찬성 2,166표, 반대 9표, 기권 26표로 규탄 결의안 가결이 발표됐다."},
    {"id": "13", "slug": "closing", "eventClock": "12/18 03:36경", "startSec": 32466, "endSec": 32585,
     "title": "학생총회 종료와 현장 정리", "desc": "제2안건까지 가결(2,009:3:22)된 뒤 산회 선언과 함께 학생들이 자발적으로 뒷정리에 나섰다."},
]

# KUTV 방송 내 시각 언급 앵커 (원본 시작 시각 ↔ 실제 행사 시각 대조 기록)
CLOCK_ANCHORS = [
    {"videoHMS": "01:10:19", "videoSec": 4219, "eventClockNote": "19:30 기준 성원 보고"},
    {"videoHMS": "01:35:34", "videoSec": 5734, "eventClockNote": "20:00 기준 성원 보고(848명 정정)"},
    {"videoHMS": "04:02:06", "videoSec": 14526, "eventClockNote": "22:30 기준 성원 보고(1,001명)"},
    {"videoHMS": "04:34:19", "videoSec": 16459, "eventClockNote": "23:00 기준 성원 보고(912명)"},
    {"videoHMS": "05:06:22", "videoSec": 18382, "eventClockNote": "23:30 기준 성원 보고(1,119명)"},
    {"videoHMS": "05:35:29", "videoSec": 20129, "eventClockNote": "00:00 자정 기준 성원 보고(1,532명)"},
    {"videoHMS": "06:03:40", "videoSec": 21820, "eventClockNote": "00:30 기준 성원 보고(1,718명)"},
    {"videoHMS": "06:35:18", "videoSec": 23718, "eventClockNote": "01:04 공식 개의 선언(2,151명)"},
    {"videoHMS": "08:45:30", "videoSec": 31530, "eventClockNote": "03:20 속회 선언"},
]


def fmt_hms(sec: float) -> str:
    sec_i = max(0, int(round(sec)))
    h, rem = divmod(sec_i, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def find_bin(name: str) -> str:
    p = shutil.which(name)
    if p:
        return p
    local_app = os.environ.get("LOCALAPPDATA", "")
    patterns = [
        os.path.join(local_app, "Microsoft", "WinGet", "Packages", "Gyan.FFmpeg*", "**", "bin", f"{name}.exe"),
        os.path.join(local_app, "Microsoft", "WinGet", "Links", f"{name}.exe"),
        rf"C:\ffmpeg\bin\{name}.exe",
    ]
    for pat in patterns:
        hits = glob.glob(pat, recursive=True)
        if hits:
            return hits[0]
    raise FileNotFoundError(f"{name} 실행 파일을 찾을 수 없습니다. winget으로 Gyan.FFmpeg를 설치하세요.")


def find_video(explicit: Optional[str]) -> Path:
    if explicit:
        vp = Path(explicit)
        if not vp.exists():
            raise FileNotFoundError(f"지정한 영상 파일이 없습니다: {vp}")
        return vp
    VIDEO_CACHE.mkdir(parents=True, exist_ok=True)
    for ext in ("*.mp4", "*.mkv", "*.webm", "*.mov"):
        hits = sorted(VIDEO_CACHE.glob(ext))
        if hits:
            return hits[0]
    raise FileNotFoundError(
        f"로컬 원본 영상이 없습니다. {VIDEO_CACHE} 폴더에 {KUTV_VIDEO_ID}.mp4 (또는 .mkv/.webm)를 저장한 뒤 다시 실행하세요."
    )


def run_probe(ffprobe: str, video_path: Path) -> dict:
    cmd = [
        ffprobe, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(video_path),
    ]
    raw = subprocess.check_output(cmd, text=True, encoding="utf-8", errors="ignore")
    info = json.loads(raw)
    vstream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    fmt = info.get("format", {})
    fps_raw = vstream.get("r_frame_rate", "0/1")
    num, den = (int(x) for x in fps_raw.split("/")) if "/" in fps_raw else (0, 1)
    fps = round(num / den, 3) if den else 0
    meta = {
        "videoPath": str(video_path),
        "fileName": video_path.name,
        "fileSizeBytes": int(fmt.get("size", 0) or video_path.stat().st_size),
        "durationSec": round(float(fmt.get("duration", 0) or 0), 2),
        "durationHMS": fmt_hms(float(fmt.get("duration", 0) or 0)),
        "width": int(vstream.get("width", 0) or 0),
        "height": int(vstream.get("height", 0) or 0),
        "fps": fps,
        "codec": vstream.get("codec_name", ""),
        "bitRate": int(fmt.get("bit_rate", 0) or 0),
        "clockOffsetAnchors": CLOCK_ANCHORS,
        "estimatedStreamStartKST": "2026-12-17 약 18:23~18:29 KST (안내 앵커별 5분 내 편차 존재 — 개별 발언자 정확한 시각은 원본 화면 시계·자막 기준)",
    }
    META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[PROBE] {meta['fileName']}: {meta['width']}x{meta['height']} @ {meta['fps']}fps, {meta['durationHMS']} ({meta['codec']})")
    return meta


def sample_timestamps(start_s: int, end_s: int, is_scene: bool = False) -> list:
    dur = max(1, end_s - start_s)
    if is_scene:
        pad_a = min(5.0, dur * 0.1)
        pad_b = min(5.0, dur * 0.1)
        n = 8
    else:
        # Exclude opening transition & closing exit
        pad_a = min(6.0, dur * 0.15) if dur >= 16 else dur * 0.1
        pad_b = min(5.0, dur * 0.15) if dur >= 16 else dur * 0.1
        if dur <= 60:
            n = 15
        elif dur >= 180:
            n = 24
        else:
            n = 18
    lo = start_s + pad_a
    hi = max(lo + 0.5, end_s - pad_b)
    if n <= 1:
        return [round((lo + hi) / 2, 2)]
    return [round(lo + (hi - lo) * i / (n - 1), 2) for i in range(n)]


def extract_frame(ffmpeg: str, video_path: Path, sec: float, out_path: Path, force: bool = False) -> bool:
    if out_path.exists() and not force and out_path.stat().st_size > 2000:
        return True
    cmd = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{sec:.2f}",
        "-i", str(video_path),
        "-frames:v", "1",
        "-q:v", "2",
        str(out_path),
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0 and out_path.exists() and out_path.stat().st_size > 2000


def mode_extract(ffmpeg: str, video_path: Path, only_id: Optional[str], timeline_only: bool, force: bool):
    master = json.loads(MASTER_PATH.read_text(encoding="utf-8"))
    if not timeline_only:
        CAND_DIR.mkdir(parents=True, exist_ok=True)
        speakers = master["speakers"]
        if only_id:
            speakers = [s for s in speakers if s["id"] == only_id]
            if not speakers:
                raise SystemExit(f"발언 ID를 찾을 수 없습니다: {only_id}")
        print(f"[EXTRACT] 대상 발언 {len(speakers)}건 후보 프레임 추출 시작...")
        for idx, sp in enumerate(speakers, 1):
            sp_dir = CAND_DIR / sp["id"]
            sp_dir.mkdir(parents=True, exist_ok=True)
            ts_list = sample_timestamps(sp["startSec"], sp["endSec"], is_scene=False)
            ok = 0
            for ci, t in enumerate(ts_list, 1):
                fp = sp_dir / f"c{ci:02d}_{int(round(t)):05d}s.jpg"
                if extract_frame(ffmpeg, video_path, t, fp, force=force):
                    ok += 1
            if idx % 10 == 0 or idx == len(speakers) or only_id:
                print(f"  [{idx}/{len(speakers)}] #{sp['speechSeq']:02d} {sp['id']}: {ok}/{len(ts_list)} frames", flush=True)

    if not only_id:
        TL_CAND_DIR.mkdir(parents=True, exist_ok=True)
        print(f"[EXTRACT] 「광장의 9시간」 장면 {len(TIMELINE_SCENES)}건 후보 추출...")
        for sc in TIMELINE_SCENES:
            sc_dir = TL_CAND_DIR / sc["id"]
            sc_dir.mkdir(parents=True, exist_ok=True)
            ts_list = sample_timestamps(sc["startSec"], sc["endSec"], is_scene=True)
            ok = 0
            for ci, t in enumerate(ts_list, 1):
                fp = sc_dir / f"t{ci:02d}_{int(round(t)):05d}s.jpg"
                if extract_frame(ffmpeg, video_path, t, fp, force=force):
                    ok += 1
            print(f"  TL {sc['id']} {sc['title']}: {ok}/{len(ts_list)} frames", flush=True)


def evaluate_image(path: Path) -> dict:
    im = Image.open(path).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Upper-center podium speaker box (avoid lower-third banner & top corner logo)
    cy0, cy1 = int(h * 0.12), int(h * 0.68)
    cx0, cx1 = int(w * 0.25), int(w * 0.75)
    roi_g = gray[cy0:cy1, cx0:cx1]
    roi_rgb = arr[cy0:cy1, cx0:cx1]

    # 1. Sharpness via Laplacian variance
    lap = laplace(roi_g / 255.0)
    sharp = float(np.var(lap))
    sharp_score = min(1.0, np.log1p(sharp * 1800.0) / np.log1p(22.0))

    # 2. Brightness / exposure (reject black fades & blown-out flashes)
    mean_l = float(np.mean(roi_g))
    if mean_l < 22 or mean_l > 235:
        exp_score = 0.05
    else:
        exp_score = max(0.0, 1.0 - abs(mean_l - 122.0) / 115.0)

    # 3. Contrast
    std_l = float(np.std(roi_g))
    con_score = min(1.0, std_l / 62.0)

    # 4. Skin-tone / subject presence in podium upper-center (YCbCr heuristic)
    r, g, b = roi_rgb[:, :, 0], roi_rgb[:, :, 1], roi_rgb[:, :, 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
    skin = (y > 45) & (cb >= 77) & (cb <= 127) & (cr >= 133) & (cr <= 173)
    skin_ratio = float(np.mean(skin))
    # Ideal podium portrait: ~4%~28% skin in upper-center ROI
    if skin_ratio < 0.015:
        subj_score = 0.12
    elif skin_ratio <= 0.32:
        subj_score = min(1.0, 0.35 + skin_ratio * 4.5)
    else:
        subj_score = 0.7

    # 5. Low-resolution thumb for perceptual similarity dedup
    small = np.asarray(im.resize((32, 18), Image.Resampling.BILINEAR).convert("L"), dtype=np.float32)

    total = round(100.0 * (0.34 * sharp_score + 0.22 * exp_score + 0.18 * con_score + 0.26 * subj_score), 2)
    # 이름 자막(하단 붉은 상자)이 있으면 크게 감점: 실명 비공개 원칙상 자막 없는 장면 우선
    ai = arr.astype(np.int16); lb = ai[int(h*.70):int(h*.88), int(w*.33):int(w*.67)]
    caption = float(((lb[...,0] > 140) & (lb[...,1] < 90) & (lb[...,2] < 110) & (lb[...,0] - lb[...,1] > 70)).mean())
    if caption >= 0.01:
        total = round(total - 40.0, 2)
    return {
        "file": str(path),
        "name": path.name,
        "w": w,
        "h": h,
        "sharpness": round(sharp, 6),
        "lumaMean": round(mean_l, 1),
        "lumaStd": round(std_l, 1),
        "skinRatio": round(skin_ratio, 4),
        "score": total,
        "caption": round(caption, 3),
        "_small": small,
    }


def load_font(size: int, bold: bool = True):
    candidates = [r"C:\Windows\Fonts\malgunbd.ttf", r"C:\Windows\Fonts\malgun.ttf"] if bold else [r"C:\Windows\Fonts\malgun.ttf"]
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def mode_score(only_id: Optional[str]):
    master = json.loads(MASTER_PATH.read_text(encoding="utf-8"))
    speakers = master["speakers"]
    if only_id:
        speakers = [s for s in speakers if s["id"] == only_id]

    results = {}
    chosen_smalls = {}
    for sp in speakers:
        sp_dir = CAND_DIR / sp["id"]
        files = sorted(sp_dir.glob("*.jpg"))
        if not files:
            results[sp["id"]] = {"speechSeq": sp["speechSeq"], "candidates": [], "warning": "후보 프레임 없음"}
            continue
        scored = [evaluate_image(fp) for fp in files]
        scored.sort(key=lambda x: x["score"], reverse=True)

        # Deduplicate near-identical candidates within speaker (SSIM > 0.94)
        top = []
        for cand in scored:
            if any(ssim(cand["_small"], prev["_small"], data_range=255.0) > 0.94 for prev in top):
                continue
            top.append(cand)
            if len(top) >= 5:
                break
        if len(top) < min(3, len(scored)):
            for cand in scored:
                if cand not in top:
                    top.append(cand)
                if len(top) >= 5:
                    break

        chosen_smalls[sp["id"]] = top[0]["_small"]
        clean_top = []
        for c in top:
            m = re.search(r"_(\d+)s\.jpg$", c["name"])
            sec = int(m.group(1)) if m else sp["startSec"]
            cc = {k: v for k, v in c.items() if k != "_small"}
            cc["extractSec"] = sec
            cc["extractHMS"] = fmt_hms(sec)
            clean_top.append(cc)
        results[sp["id"]] = {"speechSeq": sp["speechSeq"], "dept": sp.get("dept"), "year": sp.get("year"), "candidates": clean_top}

    # Cross-speaker near-duplicate check
    dup_flags = []
    ids = list(chosen_smalls.keys())
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            sv = float(ssim(chosen_smalls[ids[i]], chosen_smalls[ids[j]], data_range=255.0))
            if sv > 0.94:
                dup_flags.append({"a": ids[i], "b": ids[j], "ssim": round(sv, 3)})

    # Timeline scoring
    tl_results = {}
    for sc in TIMELINE_SCENES:
        sc_dir = TL_CAND_DIR / sc["id"]
        files = sorted(sc_dir.glob("*.jpg"))
        if not files:
            continue
        scored = [evaluate_image(fp) for fp in files]
        scored.sort(key=lambda x: x["score"], reverse=True)
        clean_top = []
        for c in scored[:4]:
            m = re.search(r"_(\d+)s\.jpg$", c["name"])
            sec = int(m.group(1)) if m else sc["startSec"]
            cc = {k: v for k, v in c.items() if k != "_small"}
            cc["extractSec"] = sec
            cc["extractHMS"] = fmt_hms(sec)
            clean_top.append(cc)
        tl_results[sc["id"]] = {"title": sc["title"], "eventClock": sc["eventClock"], "candidates": clean_top}

    out = {"speakers": results, "crossSpeakerDupFlags": dup_flags, "timeline": tl_results}
    SCORED_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[SCORE] 평가 완료: speakers={len(results)}, timeline={len(tl_results)}, crossDupFlags={len(dup_flags)}")

    # Build Contact Sheets (6 speakers per page x 4 candidates)
    SHEET_DIR.mkdir(parents=True, exist_ok=True)
    f_hdr = load_font(15, True)
    f_sub = load_font(12, False)
    tw, th = 288, 162
    per_page = 6
    items = sorted(results.items(), key=lambda kv: kv[1]["speechSeq"])
    for pi in range(0, len(items), per_page):
        batch = items[pi:pi + per_page]
        cw = 220 + 4 * (tw + 10) + 12
        ch = 16 + len(batch) * (th + 30)
        sheet = Image.new("RGB", (cw, ch), (22, 18, 18))
        dr = ImageDraw.Draw(sheet)
        for ri, (vid, info) in enumerate(batch):
            y = 12 + ri * (th + 30)
            dr.text((12, y + 18), f"#{info['speechSeq']:02d} {vid}", fill=(255, 220, 140), font=f_hdr)
            dr.text((12, y + 42), f"{info.get('dept') or '학과 미확인'} {info.get('year') or ''}", fill=(240, 235, 225), font=f_sub)
            for ci, cand in enumerate(info.get("candidates", [])[:4]):
                x = 220 + ci * (tw + 10)
                im = Image.open(cand["file"]).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
                sheet.paste(im, (x, y))
                dr.text((x + 2, y + th + 3), f"{ci+1}. {cand['extractHMS']}  점수 {cand['score']}" + ("  [자막]" if cand.get("caption", 0) >= 0.01 else ""), fill=(215, 210, 200), font=f_sub)
        sp_path = SHEET_DIR / f"candidates_page_{pi//per_page + 1:02d}.png"
        sheet.save(sp_path)
    print(f"[SHEETS] {(len(items) + per_page - 1)//per_page}장 생성 -> {SHEET_DIR}")

    # Timeline contact sheet (all 8 candidates per scene, chronological by file)
    if tl_results and not only_id:
        tw2, th2 = 200, 112
        rows = TIMELINE_SCENES
        cw = 240 + 8 * (tw2 + 6) + 10
        ch = 12 + len(rows) * (th2 + 26)
        sheet = Image.new("RGB", (cw, ch), (22, 18, 18))
        dr = ImageDraw.Draw(sheet)
        for ri, sc in enumerate(rows):
            y = 8 + ri * (th2 + 26)
            dr.text((10, y + 20), f"TL {sc['id']} {sc['eventClock']}", fill=(255, 220, 140), font=f_hdr)
            dr.text((10, y + 44), sc["title"][:16], fill=(240, 235, 225), font=f_sub)
            files = sorted((TL_CAND_DIR / sc["id"]).glob("*.jpg"))
            for ci, fp in enumerate(files[:8]):
                x = 240 + ci * (tw2 + 6)
                im = Image.open(fp).convert("RGB").resize((tw2, th2), Image.Resampling.LANCZOS)
                sheet.paste(im, (x, y))
                dr.text((x + 2, y + th2 + 2), fp.name, fill=(215, 210, 200), font=f_sub)
        sheet.save(SHEET_DIR / "timeline_candidates.png")
        print("[SHEETS] timeline_candidates.png 생성")


def gentle_documentary_enhance(im: Image.Image) -> Image.Image:
    """허용 범위 내 최소 보정: 미세 자동대비(35% 혼합) + 약한 자연 샤프닝. AI/워터마크 제거 없음."""
    ac = ImageOps.autocontrast(im, cutoff=0.2)
    blended = Image.blend(im, ac, alpha=0.35)
    blended = ImageEnhance.Color(blended).enhance(1.03)
    blended = blended.filter(ImageFilter.UnsharpMask(radius=1.0, percent=45, threshold=3))
    return blended


def save_webp_sizes(im: Image.Image, p_lg: Path, p_m: Optional[Path] = None, p_s: Optional[Path] = None):
    nw, nh = im.size
    # Never upscale above native dimensions! 원본이 640x360 이하이면 lg(원본 크기)+s(480x270)만 생성.
    if nw <= 640:
        targets = [(p_lg, 640, 360, 90)]
    else:
        targets = [(p_lg, 1280, 720, 88)]
        if p_m is not None:
            targets.append((p_m, 640, 360, 84))
    if p_s is not None:
        targets.append((p_s, 480, 270, 84))
    for dest, max_w, max_h, q in targets:
        dest.parent.mkdir(parents=True, exist_ok=True)
        tw, th = min(nw, max_w), min(nh, max_h)
        # Preserve 16:9 aspect
        ratio = min(tw / nw, th / nh)
        rw, rh = max(1, int(round(nw * ratio))), max(1, int(round(nh * ratio)))
        out = im.resize((rw, rh), Image.Resampling.LANCZOS) if (rw, rh) != (nw, nh) else im
        out.save(dest, "WEBP", quality=q, method=6)


def mask_name_caption(im: Image.Image) -> Image.Image:
    """이름 자막 칸만 단색으로 덮는다(실명 비공개). 워터마크·화면비는 그대로."""
    im = im.copy(); w, h = im.size
    ImageDraw.Draw(im).rounded_rectangle([int(w * .30), int(h * .695), int(w * .70), int(h * .935)], radius=6, fill=(24, 14, 15))
    return im


def mode_finalize(auto_select: bool = False):
    if not SCORED_PATH.exists():
        raise SystemExit("scored_candidates.json이 없습니다. 먼저 --mode score를 실행하세요.")
    scored = json.loads(SCORED_PATH.read_text(encoding="utf-8"))
    master = json.loads(MASTER_PATH.read_text(encoding="utf-8"))

    if SELECTED_PATH.exists():
        selected = json.loads(SELECTED_PATH.read_text(encoding="utf-8"))
    elif auto_select:
        selected = {
            "speakers": {vid: info["candidates"][0]["name"] for vid, info in scored["speakers"].items() if info.get("candidates")},
            "timeline": {tid: info["candidates"][0]["name"] for tid, info in scored.get("timeline", {}).items() if info.get("candidates")},
        }
        SELECTED_PATH.write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        raise SystemExit(
            f"{SELECTED_PATH}가 없습니다. Contact Sheet를 육안 검수한 뒤 선택 파일을 작성하거나 --auto-select 옵션을 지정하세요."
        )

    manifest_items = []
    mosaic_imgs = []
    seen_sha = {}

    for sp in master["speakers"]:
        vid = sp["id"]
        seq = sp["speechSeq"]
        info = scored["speakers"].get(vid, {})
        pick_name = selected.get("speakers", {}).get(vid)
        cand = next((c for c in info.get("candidates", []) if c["name"] == pick_name), None)
        if not cand:
            continue
        src = Image.open(cand["file"]).convert("RGB")
        masked = vid in selected.get("masked", [])
        if masked:
            src = mask_name_caption(src)
        im = gentle_documentary_enhance(src)
        f_lg = OUT_VOICES / f"{seq:03d}.webp"
        f_m = OUT_VOICES_M / f"{seq:03d}.webp"
        f_s = OUT_VOICES_S / f"{seq:03d}.webp"
        save_webp_sizes(im, f_lg, None, f_s)
        sha = hashlib.sha256(f_lg.read_bytes()).hexdigest()[:16]
        if sha in seen_sha:
            raise SystemExit(f"중복 해시 감지: {vid} == {seen_sha[sha]} ({sha})")
        seen_sha[sha] = vid
        mosaic_imgs.append((seq, vid, im.resize((160, 90), Image.Resampling.LANCZOS)))
        manifest_items.append({
            "id": vid,
            "speechSeq": seq,
            "extractSec": cand["extractSec"],
            "extractHMS": cand["extractHMS"],
            "nativeWidth": cand["w"],
            "nativeHeight": cand["h"],
            "score": cand["score"],
            "sha256": sha,
            "captionMasked": masked,
            "sprite": len(mosaic_imgs) - 1,
            "paths": {
                "lg": f"assets/images/voices/{seq:03d}.webp",
                "s": f"assets/images/voices/s/{seq:03d}.webp",
            },
            "w": min(640, cand["w"]),
            "h": min(360, cand["h"]),
            "kutvUrlAtFrame": f"https://www.youtube.com/watch?v={KUTV_VIDEO_ID}&t={cand['extractSec']}s",
            "credit": KUTV_CREDIT,
        })

    # Timeline scenes
    tl_manifest = []
    for sc in TIMELINE_SCENES:
        tid = sc["id"]
        info = scored.get("timeline", {}).get(tid, {})
        pick_name = selected.get("timeline", {}).get(tid)
        cand = next((c for c in info.get("candidates", []) if c["name"] == pick_name), None)
        if not cand and pick_name and (TL_CAND_DIR / tid / pick_name).exists():
            m = re.search(r"_(\d+)s\.jpg$", pick_name); sec = int(m.group(1))
            cand = {"file": str(TL_CAND_DIR / tid / pick_name), "extractSec": sec, "extractHMS": fmt_hms(sec)}
        if not cand:
            continue
        im = gentle_documentary_enhance(Image.open(cand["file"]).convert("RGB"))
        f_lg = OUT_TIMELINE / f"{tid}.webp"
        f_s = OUT_TIMELINE / "s" / f"{tid}.webp"
        save_webp_sizes(im, f_lg, None, f_s)
        tl_manifest.append({
            **sc,
            "extractSec": cand["extractSec"],
            "extractHMS": cand["extractHMS"],
            "paths": {"lg": f"assets/images/timeline/{tid}.webp", "s": f"assets/images/timeline/s/{tid}.webp"},
            "kutvUrlAtFrame": f"https://www.youtube.com/watch?v={KUTV_VIDEO_ID}&t={cand['extractSec']}s",
            "credit": KUTV_CREDIT,
        })

    # Build final all-speaker Contact Sheet + SNS share mosaic (1200x630)
    if mosaic_imgs:
        cols = 10
        rows = (len(mosaic_imgs) + cols - 1) // cols
        cs = Image.new("RGB", (cols * 164 + 4, rows * 108 + 4), (16, 12, 12))
        dr = ImageDraw.Draw(cs)
        fn = load_font(11, True)
        for i, (seq, vid, thumb) in enumerate(mosaic_imgs):
            r, c = divmod(i, cols)
            x, y = 4 + c * 164, 4 + r * 108
            cs.paste(thumb, (x, y))
            dr.text((x + 2, y + 91), f"#{seq:02d} {vid}", fill=(245, 225, 170), font=fn)
        SHEET_DIR.mkdir(parents=True, exist_ok=True)
        cs.save(SHEET_DIR / "final_all_speakers.png")

        # 1200x630 mosaic OG (14 cols x 7 rows = 98 tiles)
        og = Image.new("RGB", (1200, 630), (20, 12, 14))
        # 16:9 타일 비율을 지키며 전원이 들어가는 열 수를 고른다(99명 → 11열 × 9행)
        n = len(mosaic_imgs)
        mc = next(c for c in range(8, 30) if (-(-n // c)) * (1200 // c) * 9 // 16 <= 630)
        mr = -(-n // mc); tw = 1200 // mc; th = tw * 9 // 16
        x0, y0 = (1200 - mc * tw) // 2, (630 - mr * th) // 2
        for i, (_, _, thumb) in enumerate(mosaic_imgs):
            r, c = divmod(i, mc)
            og.paste(thumb.resize((tw, th), Image.Resampling.LANCZOS), (x0 + c * tw, y0 + r * th))
        og.save(OUT_VOICES / "mosaic-og.jpg", "JPEG", quality=88)

        # 모자이크 스프라이트(14열×7행, 타일 160×90): 페이지가 한 장만 내려받게
        sp_rows = (len(mosaic_imgs) + 13) // 14
        sp_img = Image.new("RGB", (14 * 160, sp_rows * 90), (20, 12, 14))
        for i, (_, _, thumb) in enumerate(mosaic_imgs):
            r, c = divmod(i, 14)
            sp_img.paste(thumb, (c * 160, r * 90))
        sp_img.save(OUT_VOICES / "mosaic-sprite.webp", "WEBP", quality=82, method=6)

    MANIFEST_PATH.write_text(
        json.dumps({"asOf": "2026-12-19", "videoId": KUTV_VIDEO_ID, "credit": KUTV_CREDIT, "mosaicSprite": {"src": "assets/images/voices/mosaic-sprite.webp", "cols": 14, "rows": (len(mosaic_imgs) + 13) // 14, "tileW": 160, "tileH": 90}, "voices": manifest_items, "timeline": tl_manifest}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[FINALIZE] 완료: voices={len(manifest_items)}, timeline={len(tl_manifest)}, manifest={MANIFEST_PATH}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", help="로컬 KUTV 원본 영상 경로")
    ap.add_argument("--probe", action="store_true", help="ffprobe 메타데이터만 추출")
    ap.add_argument("--mode", choices=["extract", "score", "finalize"], help="실행 단계")
    ap.add_argument("--only", help="특정 발언 ID만 재추출/평가")
    ap.add_argument("--timeline-only", action="store_true", help="광장의 9시간 장면만 추출")
    ap.add_argument("--build-final", action="store_true", help="최종 WebP·모자이크·manifest 제작")
    ap.add_argument("--auto-select", action="store_true", help="selected 파일이 없을 때 최고 점수 후보 자동 기록")
    ap.add_argument("--force", action="store_true", help="기존 캐시 무시 재추출")
    args = ap.parse_args()

    if args.mode == "score":
        mode_score(args.only)
        return
    if args.build_final or args.mode == "finalize":
        mode_finalize(auto_select=args.auto_select)
        return

    ffmpeg = find_bin("ffmpeg")
    ffprobe = find_bin("ffprobe")
    video_path = find_video(args.video)
    run_probe(ffprobe, video_path)
    if args.probe:
        return
    mode_extract(ffmpeg, video_path, args.only, args.timeline_only, args.force)


if __name__ == "__main__":
    main()

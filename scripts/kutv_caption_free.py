"""발언 구간을 1초 간격으로 훑어 이름 자막(붉은 하단 상자)이 없는 프레임을 후보에 추가한다.
원본 해상도 그대로 저장, 확대·워터마크 제거 없음. 결과: research/kutv_candidates/<id>/f_<sec>s.jpg (최대 6장)"""
import json, subprocess, sys, tempfile, shutil
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import extract_kutv_thumbs as K

def caption_ratio(path):
    a = np.asarray(Image.open(path).convert("RGB"), dtype=np.int16); h, w, _ = a.shape
    r = a[int(h*.70):int(h*.88), int(w*.33):int(w*.67)]
    return float(((r[...,0] > 140) & (r[...,1] < 90) & (r[...,2] < 110) & (r[...,0] - r[...,1] > 70)).mean())

def main():
    video = K.find_video(sys.argv[1] if len(sys.argv) > 1 else None); ff = K.find_bin("ffmpeg")
    only = sys.argv[2] if len(sys.argv) > 2 else None
    master = json.loads(K.MASTER_PATH.read_text(encoding="utf-8")); report = {}
    for sp in master["speakers"]:
        if only and sp["id"] != only: continue
        d = K.CAND_DIR / sp["id"]; d.mkdir(parents=True, exist_ok=True)
        s, e = sp["startSec"], sp["endSec"]
        tmp = Path(tempfile.mkdtemp())
        subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-ss", str(s), "-i", str(video), "-t", str(max(1, e - s)),
                        "-vf", "fps=1", "-q:v", "2", str(tmp / "%05d.jpg")], capture_output=True)
        free = []
        for f in sorted(tmp.glob("*.jpg")):
            if caption_ratio(f) < 0.01:
                ev = K.evaluate_image(f); ev["sec"] = s + int(f.stem) - 1; free.append(ev)
        free.sort(key=lambda x: x["score"], reverse=True); kept = []
        for c in free:
            if any(abs(c["sec"] - k["sec"]) < 4 for k in kept): continue
            kept.append(c); shutil.copy(c["file"], d / f"f_{c['sec']:05d}s.jpg")
            if len(kept) >= 6: break
        shutil.rmtree(tmp, ignore_errors=True)
        report[sp["id"]] = {"freeFrames": len(free), "kept": [k["sec"] for k in kept]}
        print(f"#{sp['speechSeq']:02d} {sp['id']}: 자막없음 {len(free)}초, 저장 {len(kept)}", flush=True)
    out = K.ROOT / "research" / "kutv_caption_free.json" if hasattr(K, "ROOT") else Path("research/kutv_caption_free.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    main()

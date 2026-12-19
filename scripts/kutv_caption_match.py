"""이름 자막 구간(run)을 기존 발언자 구간과 대조해, 어느 발언자에도 속하지 않는 자막 구간을 뽑고 장면을 1장씩 저장."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import extract_kutv_thumbs as K
codes = json.loads(Path("research/kutv_caption_scan.json").read_text())["codes"]
runs, i = [], 0
while i < len(codes):
    if codes[i] == "n":
        j = i
        while j < len(codes) and (codes[j] == "n" or (codes[j] != "n" and "n" in codes[j:j + 4])): j += 1
        if j - i >= 3: runs.append((i, j))
        i = j
    else: i += 1
M = json.loads(K.MASTER_PATH.read_text(encoding="utf-8"))["speakers"]
def owner(s, e):
    best = None
    for sp in M:
        ov = min(e, sp["endSec"] + 10) - max(s, sp["startSec"] - 10)
        if ov > 0 and (best is None or ov > best[0]): best = (ov, sp["id"])
    return best[1] if best else None
out, un = [], []
for s, e in runs:
    o = owner(s, e); out.append({"s": s, "e": e, "hms": K.fmt_hms(s), "owner": o})
    if not o: un.append(out[-1])
d = Path("research/kutv_unmatched"); d.mkdir(exist_ok=True)
video = K.find_video(sys.argv[1] if len(sys.argv) > 1 else None); ff = K.find_bin("ffmpeg")
for u in un:
    K.extract_frame(ff, video, u["s"] + 2, d / f"u_{u['s']:05d}s.jpg")
covered = {r["owner"] for r in out if r["owner"]}
Path("research/kutv_caption_runs.json").write_text(json.dumps({"runs": out, "unmatched": un, "speakersWithCaption": len(covered),
    "speakersWithoutCaption": [sp["id"] for sp in M if sp["id"] not in covered]}, ensure_ascii=False, indent=1), encoding="utf-8")
print("name runs", len(runs), "| matched speakers", len(covered), "| unmatched runs", len(un))
for u in un: print(" ", u["hms"], u["e"] - u["s"], "s")

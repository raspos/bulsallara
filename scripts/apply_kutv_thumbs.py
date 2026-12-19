"""manifest(data/voices_thumbs_manifest.json)를 voices102.json에 반영하고 data/voices_timeline.json을 만든다."""
import json
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "data"
man = json.loads((R / "voices_thumbs_manifest.json").read_text(encoding="utf-8"))
vp = R / "voices102.json"; V = json.loads(vp.read_text(encoding="utf-8"))
by = {m["id"]: m for m in man["voices"]}
n = 0
for v in V["voices"]:
    m = by.get(v["id"])
    if v.get("kutv"):
        v["durationSec"] = max(0, v["kutv"]["end"] - v["kutv"]["start"])
        v["kutvUrl"] = f"https://www.youtube.com/watch?v={v['kutv']['id']}&t={v['kutv']['start']}s"
    if m:
        v["kthumb"] = {"lg": m["paths"]["lg"], "s": m["paths"]["s"], "w": m["w"], "h": m["h"], "sec": m["extractSec"],
                       "hms": m["extractHMS"], "sprite": m["sprite"], "captionMasked": m.get("captionMasked", False)}
        n += 1
    else:
        v.pop("kthumb", None)
V["mosaicSprite"] = {"src": man["mosaicSprite"]["src"], "cols": man["mosaicSprite"]["cols"], "rows": man["mosaicSprite"]["rows"]}
vp.write_text(json.dumps(V, ensure_ascii=False, indent=1), encoding="utf-8")
uv = R / "voices_unverified.json"
if uv.exists():
    U = json.loads(uv.read_text(encoding="utf-8"))
    U["missingThumbs"] = [v["id"] for v in V["voices"] if v.get("group") == "floor" and not v.get("kthumb")]
    U["missingThumbnails"] = [x for x in U.get("missingThumbnails", []) if x.get("id") in U["missingThumbs"]]
    uv.write_text(json.dumps(U, ensure_ascii=False, indent=1), encoding="utf-8")
TL = {
    "intro": "2026년 12월 17일 저녁 소집부터 18일 새벽 폐회까지, KUTV 생중계 화면으로 다시 본 중앙광장의 시간.",
    "phases": {
        "stream": {"text": "9시간 7분", "note": "KUTV 생중계 영상 길이"},
        "wait": {"text": "약 6시간 35분", "note": "18:30 소집 ~ 01:04 개의"},
        "session": {"text": "약 2시간 27분", "note": "01:04 개의 ~ 폐회"},
    },
    "scenes": man["timeline"],
}
(R / "voices_timeline.json").write_text(json.dumps(TL, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"kthumb {n}건 반영, timeline {len(TL['scenes'])}장면")

"""KUTV 생중계 전체를 1초 간격으로 훑어 하단 붉은 자막의 종류를 기록한다.
name: 이름 자막(가운데 좁은 상자), banner: '학우 자유 발언'·'찬반 토론' 등 넓은 띠, none.
결과: research/kutv_caption_scan.json (초별 코드 문자열 n/b/-)"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import extract_kutv_thumbs as K
video = K.find_video(sys.argv[1] if len(sys.argv) > 1 else None); ff = K.find_bin("ffmpeg")
W, H = 128, 24  # 하단 x .25~.75, y .69~.90 영역 축소
p = subprocess.Popen([ff, "-hide_banner", "-loglevel", "error", "-i", str(video), "-vf",
    f"fps=1,crop=iw*0.5:ih*0.21:iw*0.25:ih*0.69,scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
codes = []
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    a = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.int16)
    red = (a[..., 0] > 140) & (a[..., 1] < 90) & (a[..., 2] < 110) & (a[..., 0] - a[..., 1] > 70)
    centre = red[:, int(W * .24):int(W * .76)].mean()   # 원본 x .37~.63
    edge = np.concatenate([red[:, :int(W * .16)], red[:, int(W * .84):]], axis=1).mean()  # 원본 x .25~.33, .67~.75
    codes.append("b" if edge > 0.05 and centre > 0.05 else "n" if centre > 0.05 else "-")
Path("research/kutv_caption_scan.json").write_text(json.dumps({"fps": 1, "codes": "".join(codes)}), encoding="utf-8")
print(len(codes), "s;", "name s:", codes.count("n"), "banner s:", codes.count("b"))

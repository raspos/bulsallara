"""Split the 2026-12-19 5-newspaper front-page collage without resizing or altering pixels."""

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(
    r"C:\Users\kimwo\.gemini\antigravity\brain\7468841d-9e19-4f59-93f8-bdfeee414aed\.user_uploaded\media_1797648105552_43dc5fbf.jpg"
)
OUT_DIR = ROOT / "assets" / "frontpages"

# Non-overlapping gutter windows excluding the bottom caption band (y >= 686)
WINDOWS = [
    ("kmib-20261219.jpg", (0, 0, 340, 344)),
    ("donga-20261219.jpg", (340, 0, 680, 344)),
    ("chosun-20261219.jpg", (680, 0, 1024, 344)),
    ("joongang-sunday-20261219.jpg", (0, 344, 516, 686)),
    ("hankookilbo-20261219.jpg", (516, 344, 1024, 686)),
]


def tight_nonwhite_box(gray: Image.Image, window: tuple[int, int, int, int], thr: int = 248) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = window
    sub = gray.crop(window)
    mask = sub.point(lambda p: 255 if p < thr else 0)
    bbox = mask.getbbox()
    if not bbox:
        raise ValueError(f"No content found in window {window}")
    bx0, by0, bx1, by1 = bbox
    return (x0 + bx0, y0 + by0, x0 + bx1, y0 + by1)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    im = Image.open(SRC).convert("RGB")
    gray = im.convert("L")
    print(f"Source: {SRC} ({im.size[0]}x{im.size[1]}, {im.mode})")
    for filename, win in WINDOWS:
        box = tight_nonwhite_box(gray, win)
        crop = im.crop(box)
        out_path = OUT_DIR / filename
        crop.save(out_path, format="JPEG", quality=95, subsampling=0)
        print(f"{filename}: box={box} size={crop.size[0]}x{crop.size[1]} bytes={out_path.stat().st_size}")


if __name__ == "__main__":
    main()

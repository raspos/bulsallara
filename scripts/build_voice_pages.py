"""Generate dedicated speaker detail pages (voices/<id>.html),
1200x630 typographic OG images (assets/og/voices/<id>.jpg), and update sitemap.xml.

Zero AI-generated faces, zero unauthorized scraped images.
"""

import html
import json
import pathlib
import re
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
VOICES_DIR = ROOT / "voices"
OG_DIR = ROOT / "assets" / "og" / "voices"
SITEMAP = ROOT / "sitemap.xml"

FONT_SERIF_BOLD = r"C:\Windows\Fonts\HANBatangB.ttf"
FONT_SANS_BOLD = r"C:\Windows\Fonts\malgunbd.ttf"
FONT_SANS = r"C:\Windows\Fonts\malgun.ttf"

KIND_LABEL = {
    "free": "자유발언",
    "pro": "찬성 토론",
    "con": "반대 토론",
    "chair": "학생총회 의장",
    "agenda": "안건 설명",
    "scene": "현장 장면",
    "interview": "총회 이후 인터뷰",
    "etc": "총회 발언",
}

BADGE_COLOR = {
    "pro": (155, 27, 42),      # crimson
    "con": (42, 90, 138),      # slate blue
    "chair": (185, 138, 58),   # ochre
    "agenda": (185, 138, 58),
    "scene": (185, 138, 58),
    "interview": (110, 90, 82),
    "free": (122, 14, 27),     # blood
    "etc": (122, 14, 27),
}


def speaker_label(v: dict) -> str:
    parts = []
    if v.get("dept"):
        parts.append(v["dept"])
    if v.get("year"):
        parts.append(f"{v['year']}학번")
    return " ".join(parts) or v.get("who") or "재학생"


def display_title(v: dict) -> str:
    if v.get("quote"):
        return f"“{v['quote']}”"
    return v.get("headline") or f"{speaker_label(v)}의 발언"


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int, max_lines: int = 4):
    # Word-aware wrap with fallback char-level break for long Korean tokens
    words = text.split(" ")
    lines = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip() if cur else w
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
                if len(lines) == max_lines:
                    break
            # Break single overly long word
            part = ""
            for ch in w:
                if draw.textlength(part + ch, font=font) <= max_w:
                    part += ch
                else:
                    lines.append(part)
                    if len(lines) == max_lines:
                        break
                    part = ch
            if len(lines) == max_lines:
                cur = ""
                break
            cur = part
    if cur and len(lines) < max_lines:
        lines.append(cur)
    # Ellipsize last line if text was truncated
    joined = " ".join(lines).replace(" ", "")
    orig_compact = text.replace(" ", "")
    if len(joined) < len(orig_compact) and lines:
        last = lines[-1]
        while last and draw.textlength(last + "…", font=font) > max_w:
            last = last[:-1]
        lines[-1] = last.rstrip() + "…"
    return lines


def render_og(v: dict, out_path: pathlib.Path) -> None:
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), (43, 11, 14))  # --card #2b0b0e
    draw = ImageDraw.Draw(img)

    # Subtle velvet gradient right edge band
    for x in range(W):
        t = x / W
        r = int(43 + (74 - 43) * (t ** 1.6))
        g = int(11 + (14 - 11) * (t ** 1.6))
        b = int(14 + (19 - 14) * (t ** 1.6))
        draw.line([(x, 0), (x, H)], fill=(r, g, b))

    # Left crimson accent bar + subtle frame border
    draw.rectangle([0, 0, 26, H], fill=(155, 27, 42))
    draw.rectangle([26, 0, W - 1, H - 1], outline=(90, 38, 42), width=2)

    # Subtle top gold rule
    draw.rectangle([86, 72, 180, 76], fill=(185, 138, 58))

    f_badge = ImageFont.truetype(FONT_SANS_BOLD, 24)
    f_sub = ImageFont.truetype(FONT_SANS, 23)
    f_who = ImageFont.truetype(FONT_SANS_BOLD, 30)
    f_brand = ImageFont.truetype(FONT_SANS_BOLD, 24)
    f_meta = ImageFont.truetype(FONT_SANS, 22)

    kind_txt = KIND_LABEL.get(v["kind"], "총회 발언")
    if v.get("order"):
        kind_txt = f"{kind_txt} · 발언 순서 {v['order']}"
    bcol = BADGE_COLOR.get(v["kind"], (155, 27, 42))
    bw = int(draw.textlength(kind_txt, font=f_badge)) + 36
    draw.rectangle([86, 98, 86 + bw, 144], fill=bcol)
    draw.text((104, 106), kind_txt, font=f_badge, fill=(241, 235, 223))

    # Quote / headline label
    tag = "직접 인용" if v.get("quote") else "기사·영상 제목 요약"
    draw.text((86 + bw + 20, 108), tag, font=f_sub, fill=(226, 192, 126))

    text = display_title(v)
    # Pick font size based on length for balanced documentary poster look
    k = v.get("kthumb")
    photo = ROOT / k["lg"] if k else None
    if photo and photo.exists():
        # KUTV 실제 발언 장면(원본 640x360, 확대 없음)을 오른쪽에 두고 출처를 붙인다
        ph = Image.open(photo).convert("RGB").resize((560, 315), Image.Resampling.LANCZOS)
        img.paste(ph, (W - 86 - ph.width, 100))
        draw.text((W - 86 - ph.width, 100 + ph.height + 6), "사진 · KUTV 생중계 영상 갈무리 " + k["hms"],
                  font=ImageFont.truetype(FONT_SANS, 18), fill=(200, 180, 170))
        fsize = 34 if len(text) <= 40 else 30 if len(text) <= 70 else 26
        max_w, max_lines = W - 86 - ph.width - 86 - 30, 6
    else:
        fsize = 54 if len(text) <= 34 else 46 if len(text) <= 58 else 40
        max_w, max_lines = W - 172, 4
    f_quote = ImageFont.truetype(FONT_SERIF_BOLD, fsize)
    lines = wrap_text(draw, text, f_quote, max_w=max_w, max_lines=max_lines)
    lh = int(fsize * 1.42)
    y_start = 186 if len(lines) >= 3 else 210
    for i, ln in enumerate(lines):
        draw.text((86, y_start + i * lh), ln, font=f_quote, fill=(244, 239, 230))

    # Speaker info
    who = speaker_label(v)
    role = v.get("role") or ""
    who_line = f"{who}  ·  {role}" if role else who
    draw.line([(86, 478), (W - 86, 478)], fill=(185, 138, 58), width=2)
    draw.text((86, 498), who_line[:46], font=f_who, fill=(242, 182, 170))

    # Footer brand line
    draw.text((86, 558), "102개의 목소리 · 압제를 불살라라", font=f_brand, fill=(241, 235, 223))
    right_txt = "2026.12.18 고려대학교 학생총회"
    rw = draw.textlength(right_txt, font=f_meta)
    draw.text((W - 86 - rw, 560), right_txt, font=f_meta, fill=(205, 190, 176))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="JPEG", quality=90, optimize=True)


def render_html(v: dict, out_path: pathlib.Path) -> None:
    vid_id = v["id"]
    who = speaker_label(v)
    kind = KIND_LABEL.get(v["kind"], "총회 발언")
    title_main = display_title(v)
    page_title = f"{who} — {kind} | 102개의 목소리 — 압제를 불살라라"
    short_desc = f"{who} ({v.get('role') or kind}) · {title_main} — 2026년 12월 17~18일 고려대학교 학생총회 발언 기록."
    short_desc = short_desc[:158]
    canonical = f"https://ku.databrew.co.kr/voices/{vid_id}.html"
    og_img = f"https://ku.databrew.co.kr/assets/og/voices/{vid_id}.jpg"
    e = html.escape

    fallback_lines = "".join(
        f"<li>{'[직접 인용] ' if l.get('type') != 'summary' else '[기사 요약] '}{e(l.get('text', ''))}</li>"
        for l in (v.get("lines") or [])
    )

    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(page_title)}</title>
<meta name="description" content="{e(short_desc)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="압제를 불살라라">
<meta property="og:title" content="{e(who + ' — ' + title_main[:60])}">
<meta property="og:description" content="{e(short_desc)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="{e(og_img)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(who + ' — ' + title_main[:60])}">
<meta name="twitter:description" content="{e(short_desc)}">
<meta name="twitter:image" content="{e(og_img)}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:alt" content="{e(who + ' · ' + kind + ' · 102개의 목소리')}">
<meta name="theme-color" content="#2b0b0e">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;800;900&family=Noto+Serif+KR:wght@500;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../css/style.css?v=20261219v7">
<link rel="stylesheet" href="../css/voices.css?v=20261219v7">
</head>
<body data-page="voice-detail" data-voice-id="{e(vid_id)}" data-root="../">
<main>
<section class="block dark v-detail-section"><div class="wrap">
  <a class="v-back-link" href="../voices.html">← 102개의 목소리 전체 보기</a>
  <div id="voiceDetail">
    <span class="kick" style="color:#e8a096">{e(kind)}</span>
    <h1 class="v-detail-title">{e(title_main)}</h1>
    <p class="v-detail-who">{e(who)}{(' · ' + e(v.get('role'))) if v.get('role') else ''}</p>
    {f'<ul class="v-fallback-lines">{fallback_lines}</ul>' if fallback_lines else ''}
  </div>
</div></section>
</main>
<script src="../js/site.js?v=20261219v7"></script>
<script src="../js/voices-archive.js?v=20261219v7"></script>
<script src="../js/pages.js?v=20261219v7"></script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")


def update_sitemap(voices: list[dict]) -> None:
    raw = SITEMAP.read_text(encoding="utf-8")
    # Preserve every non-/voices/ <url>...</url> entry including <lastmod>
    base_urls = [
        m.strip() for m in re.findall(r"<url>.*?</url>", raw, re.S)
        if "/voices/" not in m
    ]
    voice_urls = [
        f"<url><loc>{html.escape('https://ku.databrew.co.kr/voices/' + v['id'] + '.html')}</loc><lastmod>2026-12-19</lastmod></url>"
        for v in voices
    ]
    body = "\n".join(f"  {u}" for u in (base_urls + voice_urls))
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'
    SITEMAP.write_text(xml, encoding="utf-8")


def main() -> None:
    data = json.loads((DATA / "voices102.json").read_text(encoding="utf-8"))
    voices = data["voices"]
    # Clean stale generated files if any ID was removed
    valid_ids = {v["id"] for v in voices}
    if VOICES_DIR.exists():
        for f in VOICES_DIR.glob("*.html"):
            if f.stem not in valid_ids:
                f.unlink()
    if OG_DIR.exists():
        for f in OG_DIR.glob("*.jpg"):
            if f.stem not in valid_ids:
                f.unlink()

    for v in voices:
        render_og(v, OG_DIR / f"{v['id']}.jpg")
        render_html(v, VOICES_DIR / f"{v['id']}.html")
    update_sitemap(voices)
    print(f"GENERATED: {len(voices)} detail pages in voices/, {len(voices)} OG images (1200x630) in assets/og/voices/, updated sitemap.xml")


if __name__ == "__main__":
    main()

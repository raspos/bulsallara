import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(r"c:\Users\kimwo\OneDrive\바탕 화면\_Projects\bulsallara")
DATA_DIR = ROOT / "data"
REPORT_PATH = ROOT / "research" / "validation_report.json"

errors = []
warnings = []
summary = {}


def err(msg):
    errors.append(msg)
    print(f"[FAIL] {msg}")


def warn(msg):
    warnings.append(msg)
    print(f"[WARN] {msg}")


def ok(msg):
    print(f"[OK]   {msg}")


# 1. Valid JSON parse for every file in data/*.json
loaded = {}
for p in sorted(DATA_DIR.glob("*.json")):
    try:
        loaded[p.name] = json.loads(p.read_text(encoding="utf-8"))
        ok(f"JSON valid: data/{p.name}")
    except Exception as e:
        err(f"JSON invalid: data/{p.name} ({e})")

# 2. admissions_explorer.json checks
ae = loaded.get("admissions_explorer.json")
if ae:
    depts = ae.get("departments", [])
    recs = ae.get("records", [])
    srcs = ae.get("sources", {})
    seoul_d = [d for d in depts if d.get("campus") == "seoul"]
    sejong_d = [d for d in depts if d.get("campus") == "sejong"]
    other_d = [d for d in depts if d.get("campus") not in ("seoul", "sejong")]
    if other_d:
        err(f"admissions_explorer: {len(other_d)} departments missing valid campus")
    dept_campus = {d["id"]: d["campus"] for d in depts}
    allowed_metrics = {"grade50", "grade70", "gradeMean", "gradeMin", "csatPct50", "csatPct70", "csatPctMean", "converted70", "waitlistRank"}
    bad_campus = 0
    bad_src = 0
    bad_metric_key = 0
    bad_verified = 0
    mixed_metrics = 0
    for r in recs:
        if r.get("campus") != dept_campus.get(r.get("deptId")):
            bad_campus += 1
        if r.get("sourceId") not in srcs:
            bad_src += 1
        if not r.get("verifiedAt"):
            bad_verified += 1
        m = r.get("metrics") or {}
        if set(m.keys()) != allowed_metrics:
            bad_metric_key += 1
        # Confirm no string mixing in numeric fields
        for k, v in m.items():
            if v is not None and not isinstance(v, (int, float)):
                mixed_metrics += 1
    if bad_campus: err(f"admissions_explorer: {bad_campus} records campus mismatch")
    if bad_src: err(f"admissions_explorer: {bad_src} records missing sourceId")
    if bad_verified: err(f"admissions_explorer: {bad_verified} records missing verifiedAt")
    if bad_metric_key: err(f"admissions_explorer: {bad_metric_key} records bad metric keys")
    if mixed_metrics: err(f"admissions_explorer: {mixed_metrics} non-numeric metric values")
    summary["admissions"] = {
        "departments_total": len(depts),
        "departments_seoul": len(seoul_d),
        "departments_sejong": len(sejong_d),
        "records_total": len(recs),
        "years_in_records": sorted(set(r["year"] for r in recs)),
        "macro_trends": len(ae.get("macroTrends", [])),
    }
    ok(f"admissions_explorer checked: seoul={len(seoul_d)}, sejong={len(sejong_d)}, records={len(recs)}")

# 3. koyonjeon.json checks & independent tally recomputation
kj = loaded.get("koyonjeon.json")
if kj:
    reg = kj.get("regular", [])
    years = [r["year"] for r in reg]
    expected_years = list(range(1965, 2027))
    if sorted(years) != expected_years:
        err(f"koyonjeon: regular years mismatch (got {len(years)}, expected {len(expected_years)})")
    sports = ["baseball", "basketball", "icehockey", "rugby", "soccer"]
    ov = {"ku": 0, "draw": 0, "yu": 0, "cancelled_years": 0, "void_years": 0, "held_years": 0}
    ov25 = {"ku": 0, "draw": 0, "yu": 0}
    sp_tot = {sp: {"ku": 0, "draw": 0, "yu": 0, "cancelled": 0, "unverified": 0} for sp in sports}
    bad_results = 0
    for y in reg:
        if y["status"] != "held":
            ov["cancelled_years"] += 1
            for sp in sports:
                m = y["matches"][sp]
                if m["result"] != "X":
                    bad_results += 1
                sp_tot[sp]["cancelled"] += 1
            continue
        ov["held_years"] += 1
        kw = yw = 0
        for sp in sports:
            m = y["matches"][sp]
            if m["status"] == "played":
                if m["ku"] is None or m["yu"] is None:
                    bad_results += 1
                is_official_halt_draw = (m["result"] == "D" and "중단" in (m.get("note") or ""))
                exp_r = "KU" if m["ku"] > m["yu"] else "YU" if m["yu"] > m["ku"] else "D"
                if m["result"] != exp_r and not is_official_halt_draw:
                    bad_results += 1
            if m["result"] == "KU":
                kw += 1; sp_tot[sp]["ku"] += 1
            elif m["result"] == "YU":
                yw += 1; sp_tot[sp]["yu"] += 1
            elif m["result"] == "D":
                sp_tot[sp]["draw"] += 1
            elif m["result"] == "X":
                sp_tot[sp]["cancelled"] += 1
            else:
                sp_tot[sp]["unverified"] += 1
        if y.get("overallStatus") == "void":
            ov["void_years"] += 1
            continue
        if kw > yw:
            ov["ku"] += 1
            if y["year"] <= 2025: ov25["ku"] += 1
        elif yw > kw:
            ov["yu"] += 1
            if y["year"] <= 2025: ov25["yu"] += 1
        else:
            ov["draw"] += 1
            if y["year"] <= 2025: ov25["draw"] += 1
    if bad_results:
        err(f"koyonjeon: {bad_results} match result logic mismatches")
    if (ov25["ku"], ov25["draw"], ov25["yu"]) != (21, 11, 20):
        err(f"koyonjeon 1965-2025 auto tally {ov25['ku']}W-{ov25['draw']}D-{ov25['yu']}L != expected 21W-11D-20L")
    if (ov["ku"], ov["draw"], ov["yu"]) != (22, 11, 20):
        err(f"koyonjeon 1965-2026 auto tally {ov['ku']}W-{ov['draw']}D-{ov['yu']}L != expected 22W-11D-20L")
    summary["koyonjeon"] = {
        "regular_years": len(reg),
        "irregular_entries": len(kj.get("irregular", [])),
        "overall_1965_2025": ov25,
        "overall_1965_2026": ov,
        "by_sport": sp_tot,
    }
    ok(f"koyonjeon checked: {len(reg)} regular years, {len(kj.get('irregular', []))} irregular entries, tally={ov['ku']}W-{ov['draw']}D-{ov['yu']}L (void={ov['void_years']})")

# 4. voices102.json & voices_unverified.json checks (thumbnails, OG, detail pages)
v102 = loaded.get("voices102.json")
v_unver = loaded.get("voices_unverified.json")
src_keys = set((loaded.get("sources.json") or {}).get("sources", {}).keys())
if not v_unver:
    err("voices_unverified.json missing")
if v102:
    from PIL import Image
    vs = v102.get("voices", [])
    ids = [v["id"] for v in vs]
    if len(ids) != len(set(ids)):
        err("voices102: duplicate IDs detected")
    bad_grp = [v["id"] for v in vs if v.get("group") not in ("floor", "interview", "scene")]
    if bad_grp:
        err(f"voices102: invalid group on {bad_grp}")
    seen_thumbs = {}
    bad_thumb = 0
    bad_pages = 0
    bad_src_ref = 0
    for v in vs:
        vid_id = v["id"]
        # Enforce zero repeated y66tYxay3q0 thumbnails
        if v.get("kutv"):
            tf = v["kutv"].get("thumbFrom")
            if tf == "y66tYxay3q0":
                err(f"voices102: {vid_id} uses prohibited y66tYxay3q0 common thumbnail")
                bad_thumb += 1
            if not tf and v["kutv"].get("thumb") != "none" and not v.get("kthumb"):
                err(f"voices102: {vid_id} KUTV entry missing thumbFrom or thumb='none'")
                bad_thumb += 1
            if tf:
                if not v["kutv"].get("thumbMatched"):
                    err(f"voices102: {vid_id} has thumbFrom={tf} without thumbMatched=true")
                    bad_thumb += 1
                if tf in seen_thumbs:
                    err(f"voices102: duplicate matched thumbnail {tf} on {seen_thumbs[tf]} and {vid_id}")
                    bad_thumb += 1
                seen_thumbs[tf] = vid_id
        elif v.get("video"):
            if v["video"].get("thumb") != "none":
                vid_yt = v["video"].get("id")
                if not v["video"].get("thumbMatched"):
                    err(f"voices102: {vid_id} video {vid_yt} missing thumbMatched=true or thumb='none'")
                    bad_thumb += 1
                if vid_yt in seen_thumbs:
                    err(f"voices102: duplicate matched thumbnail {vid_yt} on {seen_thumbs[vid_yt]} and {vid_id}")
                    bad_thumb += 1
                seen_thumbs[vid_yt] = vid_id
        # Verify static detail page + matching OG image (1200x630)
        dp = ROOT / "voices" / f"{vid_id}.html"
        ogp = ROOT / "assets" / "og" / "voices" / f"{vid_id}.jpg"
        exp_og = f"https://ku.databrew.co.kr/assets/og/voices/{vid_id}.jpg"
        if not dp.is_file():
            err(f"voices102: missing detail page {dp}")
            bad_pages += 1
        elif exp_og not in dp.read_text(encoding="utf-8"):
            err(f"voices102: {dp} missing expected og:image {exp_og}")
            bad_pages += 1
        if not ogp.is_file():
            err(f"voices102: missing OG image {ogp}")
            bad_pages += 1
        else:
            with Image.open(ogp) as im:
                if im.size != (1200, 630):
                    err(f"voices102: OG image {ogp} size {im.size} != (1200, 630)")
                    bad_pages += 1
        for sid in v.get("sources", []):
            if sid not in src_keys:
                err(f"voices102: {vid_id} missing sourceId '{sid}' in sources.json")
                bad_src_ref += 1

    floor = [v for v in vs if v.get("group") == "floor"]
    floor_vid = [v for v in floor if v.get("kutv") or v.get("video") or v.get("threads")]
    floor_matched = [v for v in floor if v.get("verification", {}).get("thumbMatched")]
    interviews = [v for v in vs if v.get("group") == "interview"]
    scenes = [v for v in vs if v.get("group") == "scene"]
    summary["voices102"] = {
        "total_cards": len(vs),
        "floor": len(floor),
        "floor_with_video": len(floor_vid),
        "floor_thumb_matched": len(floor_matched),
        "unique_matched_thumbs": len(seen_thumbs),
        "interviews": len(interviews),
        "interviews_with_video": sum(1 for v in interviews if v.get("video") or v.get("kutv") or v.get("threads")),
        "scenes": len(scenes),
    }
    if not (bad_thumb or bad_pages or bad_src_ref):
        ok(f"voices102 checked: total={len(vs)}, floor={len(floor)} (video={len(floor_vid)}, matched={len(floor_matched)}), unique_thumbs={len(seen_thumbs)}, interview={len(interviews)}, scene={len(scenes)}, detail_pages+OG=OK")

# 5. history.json vs chronicle.json consistency (2011 & 2016)
hist = loaded.get("history.json")
chron = loaded.get("chronicle.json")
if hist and chron:
    a11 = next((a for a in hist["assemblies"] if a["year"] == "2011"), None)
    a16 = next((a for a in hist["assemblies"] if a["year"] == "2016"), None)
    c11 = next((e for e in chron["events"] if e["id"] == "ku-history-32"), None)
    c16 = next((e for e in chron["events"] if e["id"] == "ku-history-34"), None)
    if not (a11 and "2011년 3월 31일" in a11["date"] and c11 and c11["date"] == "2011-03-31"):
        err("2011 student assembly date mismatch between history.json and chronicle.json")
    else:
        ok("2011 student assembly date aligned (2011-03-31)")
    if not (a16 and "4개 안건" in a16["agenda"] and "네 개 안건" in a16["note"] and c16 and "네 안건" in c16["title"]):
        err("2016 student assembly agenda count mismatch between history.json and chronicle.json")
    else:
        ok("2016 student assembly agenda count aligned (4 agendas)")

# 5b. frontpages.json checks
fp = loaded.get("frontpages.json")
src_map = (loaded.get("sources.json") or {}).get("sources", {})
if not fp:
    err("frontpages.json missing")
else:
    from PIL import Image
    papers = fp.get("papers", [])
    expected_ids = ["kmib", "donga", "chosun", "joongang-sunday", "hankookilbo"]
    got_ids = [p.get("id") for p in papers]
    if got_ids != expected_ids:
        err(f"frontpages: paper ids mismatch (got {got_ids}, expected {expected_ids})")
    bad_fp = 0
    for p in papers:
        img_path = ROOT / p.get("image", "")
        if not img_path.is_file():
            err(f"frontpages: missing image {p.get('image')}")
            bad_fp += 1
        else:
            with Image.open(img_path) as im:
                if (im.width, im.height) != (p.get("width"), p.get("height")):
                    err(f"frontpages: size mismatch for {p['id']} ({im.width}x{im.height} != {p.get('width')}x{p.get('height')})")
                    bad_fp += 1
        if not str(p.get("articleUrl", "")).startswith("https://"):
            err(f"frontpages: articleUrl not https for {p['id']}")
            bad_fp += 1
        if p.get("relatedArticle") and not str(p["relatedArticle"].get("url", "")).startswith("https://"):
            err(f"frontpages: relatedArticle.url not https for {p['id']}")
            bad_fp += 1
        if not isinstance(p.get("permissionCleared"), bool):
            err(f"frontpages: permissionCleared must be boolean for {p['id']}")
            bad_fp += 1
        for sid in p.get("sourceIds", []):
            if sid not in src_map:
                err(f"frontpages: missing sourceId '{sid}' for {p['id']}")
                bad_fp += 1
    for sid in fp.get("sources", []):
        if sid not in src_map:
            err(f"frontpages: missing top-level sourceId '{sid}'")
            bad_fp += 1
    idx_html = (ROOT / "index.html").read_text(encoding="utf-8")
    p_nums = idx_html.find('id="homeNums"')
    p_fp = idx_html.find('id="homeFrontpages"')
    p_clips = idx_html.find('id="homeClips"')
    if not (0 < p_nums < p_fp < p_clips):
        err(f"index.html order mismatch: homeNums={p_nums}, homeFrontpages={p_fp}, homeClips={p_clips}")
        bad_fp += 1
    asm_html = (ROOT / "assembly.html").read_text(encoding="utf-8")
    if 'id="aFrontpages"' not in asm_html:
        err("assembly.html missing id='aFrontpages'")
        bad_fp += 1
    summary["frontpages"] = {
        "count": len(papers),
        "cleared": sum(1 for p in papers if p.get("permissionCleared")),
        "pending": sum(1 for p in papers if not p.get("permissionCleared")),
    }
    if not bad_fp:
        ok(f"frontpages checked: {len(papers)} outlets, dims exact, order homeNums < homeFrontpages < homeClips, cleared={summary['frontpages']['cleared']}/{len(papers)}")

# 6. Ban 'ANAM 1905' across all public files
banned = "ANAM 1905"
hits = []
for sub in list(ROOT.glob("*.html")) + list((ROOT / "js").glob("*.js")) + list((ROOT / "css").glob("*.css")) + list(DATA_DIR.glob("*.json")):
    txt = sub.read_text(encoding="utf-8", errors="ignore")
    if banned in txt.upper():
        hits.append(str(sub.relative_to(ROOT)))
if hits:
    err(f"Banned string '{banned}' found in: {hits}")
else:
    ok(f"Zero occurrences of '{banned}' in public HTML/JS/CSS/JSON")

# 7. Verify css/style.css is completely untouched since backup dc22f13
diff = subprocess.run(["git", "-C", str(ROOT), "diff", "dc22f13", "--", "css/style.css"], capture_output=True, text=True).stdout.strip()
if diff:
    err("css/style.css was modified (user requested design preservation)")
else:
    ok("css/style.css untouched vs dc22f13 (0 lines changed)")

# 8. Save report
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
report = {"errors": errors, "warnings": warnings, "summary": summary}
REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nVALIDATION DONE: {len(errors)} errors, {len(warnings)} warnings -> {REPORT_PATH}")
sys.exit(1 if errors else 0)

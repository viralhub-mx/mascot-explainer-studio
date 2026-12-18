#!/usr/bin/env python3
"""
qa_extra.py — the gates added on 17/12 (used by run_qa.py; each part can also run alone).

G9  numbers_on_screen : every number the video draws (cards, pills, steps, bars, CTA, captions, channel line)
                        must be in episode.json "validNumbers". Read from the render data (scene.json) — what
                        Remotion draws is exactly this data, so no OCR is needed. Counters: only the final value is
                        drawn except a <= 0.3 s run-up from >= 80% on big money values (see design_tokens timing).
G10 visual_matches    : for every sentence, 2 frames (40% and 80% of the sentence) + the sentence go to a vision
                        model that never saw the maker's reasoning: "does the picture say what the sentence says?"
                        Fail -> the sentence and the second are reported.
G2b phone_text        : (a) every text token x 390/1080 must be >= 10 px (exact); (b) every second the frame's text
                        lines are measured (at full resolution, converted to the 390 px phone width) and a line
                        whose font em measures < 8 px blocks (measurement reads low on lower-case, see code).
                        A 390 px phone-size sheet is saved for the eye: qc_phone_390.jpg
Contact sheet 1 s     : qc_contact_1s.jpg — one frame per second, with the second printed under each frame.

Key: env NR_KEY (never printed).
Usage: python scripts/qa_extra.py <candidate.mp4> --episode episodes/<id>/episode.json [--only g9|g10|phone|sheet]
"""
import argparse
import base64
import io
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
TOK = json.loads((APP / "src" / "design_tokens.json").read_text(encoding="utf-8"))
FFMPEG = "ffmpeg"
CHAT_URL = "http://127.0.0.1:20128/v1/chat/completions"
VISION_MODEL = os.environ.get("VISION_MODEL", "cx/gpt-6.2-sol")
NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")
# fields that are never drawn as text
NOT_DRAWN = {"key", "type", "at", "src", "aspect", "fit", "fitResolved", "meaning", "forbid", "draw", "tone", "pillTone",
             "w", "h", "bg", "t", "grow", "vsT", "typeT", "sendT", "heartT", "followT", "newT", "afterT", "frac",
             "typeAt", "heartAt", "followAt", "newAt", "afterAt", "resultT", "resultAt", "op", "logo", "follow", "vs", "value_num", "_anchorT",
             # v3.9 timing / media fields (not drawn)
             "noteT", "noteAt", "thresholdFrac", "coinT", "amountT", "amountAt", "totalT", "totalAt", "markT", "markAt", "coins",
             "pixabay", "pixabayAlt", "focus", "lang", "fallbackSrc", "subject", "emphasis", "endT", "endAt", "frac", "morph", "parallax", "size",
             # v4 emphasis fields (not drawn)
             "hlT", "circleT", "highlightAt", "circleAt", "circleRow", "compare", "reason", "morphFrom", "flag", "check", "negate"}


def font(size: int):
    for p in ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def grab(mp4: Path, t: float, width: int | None = None) -> Image.Image:
    vf = ["-vf", f"scale={width}:-2:flags=area"] if width else []
    raw = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1", *vf, "-f", "image2pipe",
                          "-vcodec", "png", "-"], stdout=subprocess.PIPE, check=True).stdout
    return Image.open(io.BytesIO(raw)).convert("RGB")


# ---------------- G9 ----------------
def norm_num(s: str) -> str:
    s = s.strip(".,")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):  # 12.600 -> 12600
        s = s.replace(".", "")
    return s


def drawn_strings(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in NOT_DRAWN:
                continue
            yield from drawn_strings(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from drawn_strings(v, f"{path}[{i}]")
    elif isinstance(obj, (str, int, float)) and not isinstance(obj, bool):
        yield path, str(obj)


def g9_numbers(scene: dict, valid: list) -> dict:
    allowed = {norm_num(m) for v in valid for m in NUM_RE.findall(str(v))}
    seen, bad = {}, []
    sources = [("channel", scene.get("channelName", "")), ("channel", scene.get("channelTagline", "")),
               ("sign", " ".join(scene.get("signTextLines", [])))]
    for b in scene["beats"]:
        sources.append((f"{b['id']}.caption@{b['caption']['start']:.1f}s", b["caption"]["text"]))
        for c in b["cards"]:
            for path, s in drawn_strings(c):
                if path == ".heartTarget":
                    s = f"{int(float(s)):,}".replace(",", ".")  # drawn as vi-VN "1.500"
                sources.append((f"{b['id']}.{c['key']}{path}@{c['t']:.1f}s", s))
    for where, s in sources:
        for m in NUM_RE.findall(s):
            n = norm_num(m)
            seen.setdefault(n, where)
            if n not in allowed:
                bad.append({"number": m, "where": where, "text": s})
    uniq = {(x["number"], x["where"]): x for x in bad}
    return {"pass": bool(valid) and not uniq, "valid_declared": [str(v) for v in valid],
            "numbers_on_screen": sorted(seen), "unknown": list(uniq.values())[:40],
            **({} if valid else {"detail": "episode.json has no 'validNumbers' list"})}


# ---------------- G2c ----------------
def g2c_font(scene: dict) -> dict:
    """G2c: the real font is shipped and loaded — public/fonts/BeVietnamPro-{weights}.ttf exist, every character drawn
    in this episode (cards, captions, channel line) has a glyph in every weight, and MascotExplainer.tsx loads them with
    delayRender + cancelRender (a font that fails to load stops the render instead of falling back silently)."""
    from fontTools.ttLib import TTFont
    fdir = ROOT / "remotion-app" / "public" / "fonts"
    weights = ["Regular", "SemiBold", "Bold", "ExtraBold", "Black"]
    problems = []
    tsx = (ROOT / "remotion-app" / "src" / "MascotExplainer.tsx").read_text(encoding="utf-8")
    for need in ("delayRender('Loading Be Vietnam Pro')", "cancelRender(e)", "document.fonts.check"):
        if need not in tsx:
            problems.append(f"MascotExplainer.tsx lacks {need}")
    if "Be Vietnam Pro" not in TOK["font"]["family"].split(",")[0]:
        problems.append("design_tokens font.family does not start with Be Vietnam Pro")
    text = " ".join([scene.get("channelName", ""), scene.get("channelTagline", ""), " ".join(scene.get("signTextLines", []))] +
                    [b["caption"]["text"] for b in scene["beats"]] + [s for b in scene["beats"] for c in b["cards"] for _, s in drawn_strings(c)])
    chars = {ch for ch in text if not ch.isspace() and ord(ch) < 0x2000}
    for w in weights:
        f = fdir / f"BeVietnamPro-{w}.ttf"
        if not f.exists():
            problems.append(f"missing {f.name}")
            continue
        cmap = TTFont(str(f)).getBestCmap()
        miss = sorted(ch for ch in chars if ord(ch) not in cmap)
        if miss:
            problems.append(f"{f.name} has no glyph for {''.join(miss)}")
    return {"pass": not problems, "family": TOK["font"]["family"], "chars_checked": len(chars), "problems": problems}


# ---------------- G11 ----------------
def g11_order(scene: dict, early_tol: float = 0.3) -> dict:
    """G11 timing/order of what is shown (from the render data):
    (a) nothing that is anchored to a word shows more than 0.3 s before that word is spoken;
    (b) a result card (bigstat / stat / strike) never shows before the '=' step that computes it (same beat)."""
    bad = []
    for b in scene["beats"]:
        for c in b["cards"]:
            els = [(c, c["key"])] + [(it, f"{c['key']}.item{k + 1}") for k, it in enumerate(c.get("items", []))]
            els += [(c[sd], f"{c['key']}.{sd}") for sd in ("left", "mid", "right") if isinstance(c.get(sd), dict)]
            for el, name in els:
                if el.get("_anchorT") is not None and el.get("t") is not None and el["t"] < el["_anchorT"] - early_tol:
                    bad.append({"rule": "early", "beat": b["id"], "element": name, "shows_at": el["t"], "word_at": el["_anchorT"],
                                "early_sec": round(el["_anchorT"] - el["t"], 2)})
        eq_t = [it["t"] for c in b["cards"] if c["type"] == "steps" for it in c["items"] if it.get("op") == "="]
        for c in b["cards"]:
            if eq_t and c["type"] in ("bigstat", "stat", "strike") and b["start"] - 0.01 <= c["t"] < max(eq_t) - 0.05:
                bad.append({"rule": "result_before_steps", "beat": b["id"], "element": c["key"], "shows_at": c["t"],
                            "equals_step_at": max(eq_t)})
    uniq = {(x["rule"], x["element"]): x for x in bad}
    return {"pass": not uniq, "early_tolerance_sec": early_tol, "problems": list(uniq.values())[:30]}


# ---------------- G10 ----------------
G10_Q = """Bạn là người kiểm duyệt độc lập cho video giải thích dạng dọc (Facebook Reels, tiếng Việt).
Hai ảnh là 2 khung hình chụp GIỮA lúc giọng đọc câu sau (ảnh 1 ở ~40% câu, ảnh 2 ở ~80% câu):
"{sentence}"
Câu trước: "{prev}"

Phần hình gồm các thẻ/ô ở nửa trên khung (bỏ qua dòng phụ đề chạy chữ và linh vật cú ở dưới).
Hỏi: phần hình (thẻ, số, ảnh) có NÓI ĐÚNG Ý của câu đang đọc không? Sai nghĩa là: hình nói một ý khác/ngược với câu
(ví dụ câu "test bằng lô hàng nhỏ" mà hình chỉ có "Ôm kho lớn"), hình còn là ý của câu trước không liên quan,
số trên hình khác số trong câu, hoặc vùng thẻ gần như trống / chỉ còn thẻ mờ.
Hình chỉ minh hoạ một phần ý của câu vẫn là ĐÚNG nếu không nói điều khác.
Trả lời CHỈ bằng JSON:
{{"khop": true/false, "thay_gi": "1 câu: trên hình đang nói gì", "ly_do": "nếu không khớp: chỗ nào lệch"}}"""


def b64(img: Image.Image, max_side=900) -> str:
    im = img.copy()
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def ask(content: list) -> dict:
    key = os.environ.get("NR_KEY")
    if not key:
        return {"error": "NR_KEY is not set"}
    body = {"model": VISION_MODEL, "temperature": 0, "messages": [{"role": "user", "content": content}]}
    req = urllib.request.Request(CHAT_URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            txt = json.load(r)["choices"][0]["message"]["content"]
    except Exception as e:  # network / model error -> the gate fails, never passes silently
        return {"error": f"vision call failed: {type(e).__name__}"}
    m = re.search(r"\{.*\}", txt, re.S)
    try:
        return json.loads(m.group(0)) if m else {"error": f"no JSON: {txt[:160]}"}
    except json.JSONDecodeError:
        return {"error": f"bad JSON: {m.group(0)[:160]}"}


def g10_visual(mp4: Path, scene: dict, qc: Path) -> dict:
    """Per sentence, in parallel (VISION_WORKERS): 2 frames + sentence -> vision verdict.
    Cached by (beat cards + times, image files, renderer code, sentence, previous sentence, model, prompt): an
    unchanged sentence is not asked again."""
    import vh_cache
    from concurrent.futures import ThreadPoolExecutor
    from slots import renderer_sig
    rsig = renderer_sig()
    out = qc / "g10"
    out.mkdir(parents=True, exist_ok=True)
    jobs, prev = [], ""
    for b in scene["beats"]:
        cap = b["caption"]
        d = cap["end"] - cap["start"]
        jobs.append((b, [round(cap["start"] + d * 0.4, 2), round(cap["start"] + d * 0.8, 2)], prev))
        prev = cap["text"]

    def one(job):
        b, ts, prev_t = job
        cap = b["caption"]
        imgs = [grab(mp4, t) for t in ts]
        for t, im in zip(ts, imgs):
            im.resize((360, 640)).save(out / f"{b['id']}_{t:.2f}.jpg", quality=80)
        # key = what decides the picture (the beat's cards with their times, the image files, the renderer code, the
        # two seconds) — NOT pixels: h264 frames are not bit-identical between renders of the same scene
        srcs = sorted({x["src"] for c in b["cards"] for x in [c.get("image")] + [(c.get(sd) or {}).get("image") for sd in
                       ("left", "mid", "right", "before", "after")] if x})
        k = vh_cache.key("g10-v2", VISION_MODEL, G10_Q, cap["text"], prev_t, ts, b["cards"], rsig, b["start"],
                         *[ROOT / "remotion-app" / "public" / sp for sp in srcs])
        v = vh_cache.get("g10", k)
        cached = v is not None
        if not cached:
            v = ask([{"type": "text", "text": G10_Q.format(sentence=cap["text"], prev=prev_t or "(không có)")},
                     *[{"type": "image_url", "image_url": {"url": b64(im)}} for im in imgs]])
            if v.get("khop") is True:
                vh_cache.put("g10", k, v)
        ok = v.get("khop") is True
        return {"beat": b["id"], "sentence": cap["text"], "seconds": ts, "pass": ok, "cached": cached, **v}

    with ThreadPoolExecutor(max_workers=int(os.environ.get("VISION_WORKERS", "5"))) as ex:
        rows = list(ex.map(one, jobs))
    for r in rows:
        print(f"  [G10 {'PASS' if r['pass'] else 'FAIL'}]{'(cache)' if r['cached'] else ''} {r['seconds'][0]:5.1f}s "
              f"{r['sentence'][:60]}" + ("" if r["pass"] else f" -> {r.get('ly_do') or r.get('error')}"))
    failed = [{"second": r["seconds"][0], "sentence": r["sentence"], "why": r.get("ly_do") or r.get("error")} for r in rows if not r["pass"]]
    return {"pass": not failed, "model": VISION_MODEL, "sentences": len(rows), "cached": sum(r["cached"] for r in rows),
            "failed": failed, "rows": rows}


# ---------------- G2b phone text ----------------
def text_lines(gray: np.ndarray, k: float):
    """Text lines in a FULL-resolution frame, sizes converted to the phone scale k (=390/1080).
    Measuring at full resolution then scaling is exact; counting pixels of a 390 px image is +-1 px (~15%).
    Returns [(y_full, x0, x1, em_phone_px, n_parts)]. em ~ median glyph/word height / 0.72 (cap height)."""
    from scipy import ndimage
    # background = median over ~120 px (computed at 1/4 scale): wide enough that even 170 px counters stay "ink"
    small = ndimage.median_filter(gray[::4, ::4], size=31)
    bg = np.repeat(np.repeat(small, 4, 0), 4, 1)[: gray.shape[0], : gray.shape[1]]
    ink = np.abs(gray.astype(int) - bg.astype(int)) > 60
    lab, _ = ndimage.label(ink, structure=np.ones((3, 3)))
    allp = [(sl[0].start, sl[0].stop, sl[1].start, sl[1].stop) for sl in ndimage.find_objects(lab)]
    parts = [g for g in allp if 12 <= g[1] - g[0] <= 90 and g[3] - g[2] <= 25 * (g[1] - g[0])]
    # holes inside a filled shape (the counters of "0" in white text on an orange pill) are not text: drop any part
    # lying wholly inside another, bigger shape -- checked against ALL shapes, also ones too tall to be text
    # (a 120 px pill holds the counters of "3.000Đ": round 4 false G2b hit)
    inside = lambda a, b: a != b and b[0] <= a[0] and a[1] <= b[1] and b[2] <= a[2] and a[3] <= b[3]
    area = lambda g: (g[1] - g[0]) * (g[3] - g[2])
    big = sorted(allp, key=area, reverse=True)
    parts = [g for g in parts if not any(inside(g, o) for o in big if area(o) > area(g))]
    parts.sort(key=lambda g: g[2])
    lines = []
    for g in parts:
        cy, h = (g[0] + g[1]) / 2, g[1] - g[0]
        for L in lines:
            if abs(L["cy"] - cy) <= 0.3 * L["h"] and 0.6 <= h / L["h"] <= 1.6 and g[2] - L["x1"] <= 1.5 * L["h"]:
                L["g"].append(g)
                L["x1"] = max(L["x1"], g[3])
                L["h"] = float(np.median([x[1] - x[0] for x in L["g"]]))
                L["cy"] = float(np.median([(x[0] + x[1]) / 2 for x in L["g"]]))
                break
        else:
            lines.append({"cy": cy, "h": float(h), "x0": g[2], "x1": g[3], "g": [g]})
    res = []
    for L in lines:
        hs = np.array([x[1] - x[0] for x in L["g"]])
        if len(hs) < 4 or L["x1"] - L["x0"] < 4 * L["h"]:
            continue
        # caps: ~0.72 em tall; lower-case words: the tallest (ascender / Vietnamese mark) ~0.98 em
        em_full = max(float(np.percentile(hs, 60)) / 0.72, float(np.percentile(hs, 90)) / 0.98)
        res.append((round(L["cy"], 1), L["x0"], L["x1"], round(em_full * k, 1), len(hs)))
    return res


def phone_text(mp4: Path, dur: float, qc: Path) -> dict:
    W = TOK.get("phone", {}).get("widthPx", 390)
    need = TOK.get("phone", {}).get("minTextPx", 10)
    zone_top, zone_bot = TOK["zone"]["top"], TOK["subtitle"]["top"] + TOK["subtitle"]["height"]
    k = W / 1080
    # token floor first (deterministic): every text token, shrunk to the phone width
    small = {n: round(v * k, 1) for n, v in TOK["font"].items() if n != "family" and v * k < need}
    from concurrent.futures import ThreadPoolExecutor

    def lines_at(t):
        g = np.asarray(grab(mp4, float(t)).convert("L"))
        return [{"t": round(float(t), 1), "y": round(cy + zone_top), "x": [int(x0), int(x1)], "em_phone_px": em, "parts": ng}
                for (cy, x0, x1, em, ng) in text_lines(g[zone_top:zone_bot], k)]
    with ThreadPoolExecutor(max_workers=6) as ex:
        worst = [r for rows in ex.map(lines_at, np.arange(0.5, dur - 0.2, 1.0)) for r in rows]
    worst.sort(key=lambda r: r["em_phone_px"])
    # measured em is exact for capitals (+-0.3 px) but reads ~25% low on short lower-case lines with few tall
    # letters ("món cần mua"), so the pixel check blocks below 80% of the floor; the token floor above is exact.
    too_small = [r for r in worst if r["em_phone_px"] < need * 0.8]
    return {"pass": not small and not too_small, "phone_width": W, "min_text_px": need,
            "token_px_at_phone": {n: round(v * k, 1) for n, v in TOK["font"].items() if n != "family"},
            "tokens_below_floor": small, "measured_lines": len(worst), "smallest_lines": worst[:8],
            "too_small_lines": too_small[:10]}


# ---------------- 1 s contact sheet ----------------
def contact_1s(mp4: Path, dur: float, out: Path, cols=10, w=216, step=1.0) -> str:
    ts = [float(t) for t in np.arange(0.5, dur, step)]
    h = int(w * 16 / 9)
    rows = (len(ts) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 26)), "white")
    d = ImageDraw.Draw(sheet)
    f = font(18)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=6) as ex:
        ims = list(ex.map(lambda t: grab(mp4, t, w), ts))
    for i, (t, im) in enumerate(zip(ts, ims)):
        x, y = (i % cols) * w, (i // cols) * (h + 26)
        sheet.paste(im.resize((w, h)), (x, y))
        d.text((x + 6, y + h + 3), f"{t:.1f}s", fill="black", font=f)
    sheet.save(out, quality=88)
    return str(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    ap.add_argument("--episode", required=True)
    ap.add_argument("--only", choices=["g9", "g10", "phone", "sheet"])
    a = ap.parse_args()
    ep = json.loads(Path(a.episode).read_text(encoding="utf-8-sig"))
    scene = json.loads((APP / "src" / "active_episode" / "scene.json").read_text(encoding="utf-8"))
    qc = ROOT / "outputs" / ep["id"] / "qc"
    qc.mkdir(parents=True, exist_ok=True)
    mp4 = Path(a.mp4)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                               capture_output=True, text=True).stdout)
    if a.only in (None, "g9"):
        print(json.dumps(g9_numbers(scene, ep.get("validNumbers", [])), ensure_ascii=False, indent=1)[:3000])
    if a.only in (None, "phone"):
        print(json.dumps(phone_text(mp4, dur, qc), ensure_ascii=False, indent=1)[:3000])
    if a.only in (None, "sheet"):
        print(contact_1s(mp4, dur, qc / "qc_contact_1s.jpg"))
        print(contact_1s(mp4, dur, qc / "qc_phone_390.jpg", cols=5, w=390, step=5.0))
    if a.only in (None, "g10"):
        r = g10_visual(mp4, scene, qc)
        print(json.dumps({k: v for k, v in r.items() if k != "rows"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()


# ---------------- G15 (v3.9 r2, blocking) ----------------
OCR_BIN = ROOT / "outputs" / "_cache" / "bin" / "ocr_vision"
# only letters Vision returns for digits of THIS font (Cyrillic З/О, Latin O); "đ"/"Đ" read as D/0 is handled below
CONFUSABLE = str.maketrans({"З": "3", "з": "3", "О": "0", "о": "0", "O": "0"})


def _ocr_bin() -> Path:
    """compile scripts/ocr_vision.swift (Apple Vision, offline) once per source change"""
    src = ROOT / "scripts" / "ocr_vision.swift"
    if not OCR_BIN.exists() or OCR_BIN.stat().st_mtime < src.stat().st_mtime:
        OCR_BIN.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["swiftc", "-O", str(src), "-o", str(OCR_BIN)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return OCR_BIN


def _num_tokens(text: str) -> list[str]:
    """numbers in one OCR line; letters that look like digits are mapped ONLY inside a digit run (З.000đ -> 3.000)"""
    out = []
    # a number starts with a digit at the start of a word (after a space or + - − ( : /), never glued to a letter or
    # a symbol: r3 tnt01, the Meta logo was read as "∞0"
    for m in re.finditer(r"(?<![^\s+\-−(:/])[\dЗз][\dЗзОоO.,]*", text):
        tok = m.group(0)
        if not re.search(r"\d", tok):
            continue
        tok = tok.translate(CONFUSABLE).strip(".,")
        if re.fullmatch(r"\d{1,3}(,\d{3})+", tok):  # 4,200 read for 4.200
            tok = tok.replace(",", ".")
        if re.fullmatch(r"[\d.,]+", tok):
            out.append(norm_num(tok))
    return out


def g15_number_frames(mp4: Path, scene: dict, qc: Path, window: float = 1.0) -> dict:
    """Ô số không bao giờ hiện giá trị sai (QUY_TRINH §4): EVERY frame (30 fps) of the first `window` s after any element
    that draws a number appears is cropped to the card zone and read with Apple Vision OCR. Every number read must be a
    number drawn by the cards on screen in that sentence (G9 list of that beat); anything else = a wrong number on
    screen (a count/roll caught mid-way, digits mixed up) -> FAIL. Text cut by the zone edge (card sliding in) is skipped."""
    import shutil
    import tempfile
    from qa_v38 import frames as grab_frames
    TOKZ = json.loads((ROOT / "remotion-app" / "src" / "design_tokens.json").read_text(encoding="utf-8"))["zone"]
    crop = (TOKZ["left"], TOKZ["top"], 1080 - TOKZ["left"] - TOKZ["right"], TOKZ["height"])
    starts = set()
    for b in scene["beats"]:
        for c in b["cards"]:
            for path, s in drawn_strings(c):
                if NUM_RE.search(s):
                    starts.add(round(c["t"], 3))
                    break
            for k in ("newT", "afterT", "resultT", "amountT", "totalT", "vsT"):
                if c.get(k) is not None:
                    starts.add(round(c[k], 3))
            for it in c.get("items", []) + [c.get(sd) for sd in ("left", "mid", "right", "from", "to") if isinstance(c.get(sd), dict)]:
                if it.get("t") is not None and any(NUM_RE.search(s) for _, s in drawn_strings(it)):
                    starts.add(round(it["t"], 3))
    # merge into 30 fps frame indices
    fps = 30
    idx = sorted({int(round(t * fps)) + k for t in starts for k in range(int(window * fps)) if (t * fps + k) / fps < scene["durationSec"]})
    tmp = Path(tempfile.mkdtemp(prefix="g15_", dir=str(qc)))
    files, fidx = [], []
    runs, cur = [], []
    for i in idx:  # contiguous runs -> one ffmpeg call each
        if cur and i != cur[-1] + 1:
            runs.append(cur)
            cur = []
        cur.append(i)
    if cur:
        runs.append(cur)
    for r in runs:
        fr = grab_frames(mp4, r[0] / fps, len(r) / fps, fps, crop)
        for k, f in enumerate(fr[: len(r)]):
            p = tmp / f"f{r[k] if k < len(r) else r[-1]:05d}.png"
            Image.fromarray(f).save(p)
            files.append(p)
            fidx.append(r[k])
    if not files:
        shutil.rmtree(tmp, ignore_errors=True)
        return {"pass": True, "frames": 0, "detail": "no number on screen"}
    out = []
    binp = str(_ocr_bin())
    for k in range(0, len(files), 120):
        res = subprocess.run([binp, *map(str, files[k:k + 120])], stdout=subprocess.PIPE, text=True, check=True).stdout
        out += [json.loads(x) for x in res.splitlines() if x.strip()]
    by_file = {o["file"]: o["lines"] for o in out}
    # reference: the SETTLED frames of each sentence (last 0.1 s, nothing animating). OCR quirks on static content (a
    # photo texture read "200", "6.600đ / 60.000đ" read "-02") appear there too and are not animation errors; a number
    # that is read ONLY while things move (a roll / count / reveal caught mid-way) still fails.
    ref_files = []
    for b in scene["beats"]:
        tr = b["end"] - 0.1
        if tr <= b["start"] or not any(b["start"] <= i / fps < b["end"] for i in idx):
            continue
        fr = grab_frames(mp4, tr, 1 / fps, fps, crop)
        if len(fr):
            rp = tmp / f"ref_{b['id']}.png"
            Image.fromarray(fr[0]).save(rp)
            ref_files.append((b["id"], rp))
    ref_tokens: dict[str, set] = {}
    if ref_files:
        res = subprocess.run([binp, *[str(p) for _, p in ref_files]], stdout=subprocess.PIPE, text=True, check=True).stdout
        got = {json.loads(x)["file"]: json.loads(x)["lines"] for x in res.splitlines() if x.strip()}
        for bid, rp in ref_files:
            ref_tokens[bid] = {n for ln in got.get(str(rp), []) for n in _num_tokens(ln["text"])}
    bad = []
    ref_img = {bid: np.asarray(Image.open(rp).convert("L"), np.float32) for bid, rp in ref_files}
    for p, fi in zip(files, fidx):
        t = fi / fps
        b = next((x for x in scene["beats"] if x["start"] <= t < x["end"]), scene["beats"][-1])
        near = [x for x in scene["beats"] if x["start"] - 1.5 / fps <= t < x["end"] + 1.5 / fps]  # frame grab may be 1 frame off
        if b.get("enter") and b["enter"].get("anim") in ("morph", "reveal", "match_wipe") and t < b["enter"]["t"] + 0.6:
            near += [x for x in scene["beats"] if x["end"] <= b["start"] + 1e-6][-1:]  # old scene still drawn under the mask
        allowed = {norm_num(m) for x in near for c in x["cards"] for _, s in drawn_strings(c) for m in NUM_RE.findall(s)}
        for x in near:
            allowed |= ref_tokens.get(x["id"], set())
        cur = None
        if any(c["key"] == "_" for c in b["cards"]):
            pass
        for ln in by_file.get(str(p), []):
            x, y, w, h = ln["box"]
            if x < 0.004 or x + w > 0.996 or y < 0.004 or y + h > 0.996:
                continue  # cut by the zone edge while sliding in
            for n in _num_tokens(ln["text"]):
                if n in allowed:
                    continue
                # OCR artefacts, not numbers on screen: "3.000đ" read "3.0000" (đ as 0); a row cut at its left edge
                # while it slides ("…,600đ" of "3.600đ"); a lone digit glued to letters ("k0")
                if len(n) > 1 and norm_num(n[:-1]) in allowed and not re.search(r"[đĐ]", ln["text"]):
                    continue
                if re.match(r"^\s*[.,]", ln["text"]) and any(a.endswith(n) for a in allowed):
                    continue
                if len(n) == 1 and re.search(r"[A-Za-zÀ-ỹ]" + n + r"|" + n + r"[A-Za-zÀ-ỹ]", ln["text"]):
                    continue
                if n not in allowed and b["id"] in ref_img:
                    # the line's pixels equal the settled frame -> static content misread by OCR, not a number caught
                    # mid-animation (only a region that is MOVING can show a wrong in-between number)
                    if cur is None:
                        cur = np.asarray(Image.open(p).convert("L"), np.float32)
                    H_, W_ = cur.shape
                    x0, x1 = max(0, int(x * W_) - 4), min(W_, int((x + w) * W_) + 4)
                    y0, y1 = max(0, int((1 - y - h) * H_) - 4), min(H_, int((1 - y) * H_) + 4)
                    if x1 > x0 and y1 > y0 and float(np.abs(cur[y0:y1, x0:x1] - ref_img[b["id"]][y0:y1, x0:x1]).mean()) < 6.0:
                        continue
                if n not in allowed:
                    bad.append({"t": round(t, 3), "read": ln["text"], "number": n, "beat": b["id"], "frame": p.name})
    # keep the evidence of the failing frames only
    keep = {x["frame"] for x in bad}
    ev = qc / "g15_bad_frames"
    if keep:
        ev.mkdir(exist_ok=True)
        for p in files:
            if p.name in keep:
                shutil.copy2(p, ev / p.name)
    shutil.rmtree(tmp, ignore_errors=True)
    return {"pass": not bad, "frames": len(files), "numbers_windows": len(starts), "bad": bad[:40], "n_bad": len(bad),
            **({"evidence": str(ev)} if keep else {})}

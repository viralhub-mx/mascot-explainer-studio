#!/usr/bin/env python3
"""
image_check.py — Check every image IN ITS SLOT, exactly as the video renders it, with a separate AI (vision model).

1. renders the "Slot-Probe" composition (needs scene.json from compose_scene.py):
     frame 2i   = the real video frame when image slot i is fully on screen
     frame 2i+1 = the same frame with that slot painted magenta (to find the slot rectangle)
2. crops the real frame to the slot -> outputs/<id>/qc/slots/<slot>.png  (+ the whole frame for context)
3. checks the slot aspect against the declared "aspect" (|ln ratio| <= 0.15)
4. asks a vision model (9router chat, default cx/gpt-6.2-sol; it never saw the maker's reasoning) whether the
   picture in the slot illustrates the sentence, whether the main object is cut, forbidden things, people, English text
   (verdicts + slot geometry cached by content in outputs/_cache/; vision calls run 5 in parallel)
5. writes outputs/<id>/qc/image_check.json + qc_image_slots.jpg; exit 1 if any slot fails
   --redraw N : redraw failed images with gen_image.py (feedback = the checker's reason), up to N rounds

Key: env NR_KEY (never printed).
Usage: python scripts/image_check.py episodes/<id>/episode.json [--redraw 2] [--model cx/gpt-6.2-sol]
"""
import argparse
import base64
import io
import json
import math
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
CHAT_URL = "http://127.0.0.1:20128/v1/chat/completions"
ASPECT_TOL = 0.15
VISION_WORKERS = int(os.environ.get("VISION_WORKERS", "5"))

QUESTION = """Bạn là người kiểm duyệt hình ảnh độc lập cho video giải thích dạng dọc (Facebook Reels, tiếng Việt).
Ảnh 1 là Ô ẢNH đúng như khi phát video (đã cắt/khung sẵn). Ảnh 2 là toàn khung hình lúc đó (để hiểu ngữ cảnh).
Câu thoại đang đọc lúc đó: "{sentence}"
Ý RIÊNG của ô ảnh này (chấm theo ý này là chính; ô có thể là một vế của phép so sánh, vế kia nằm ở ô khác): "{meaning}"
Điều cấm trong ảnh: {forbid}

Chỉ chấm ẢNH TRONG Ô (ảnh 1), bỏ qua chữ/thẻ do video vẽ đè lên (nhãn cam, chữ phụ đề).
Trả lời CHỈ bằng JSON, không thêm chữ nào khác:
{{"minh_hoa_dung": true/false,  // ảnh trong ô thể hiện đúng "ý riêng" ở trên và không trái nghĩa với câu thoại
 "vat_chinh_bi_cat": true/false, // vật chính bị khung cắt mất phần quan trọng
 "co_dieu_cam": true/false,      // có bất kỳ điều cấm nào ở trên
 "co_nguoi_hoac_tay": true/false,
 "co_chu_tieng_anh": true/false, // có chữ tiếng Anh/chữ đọc được trong ảnh gốc
 "mo_ta": "1 câu: trong ô thấy gì",
 "ly_do": "nếu có lỗi: lỗi gì, cần vẽ lại thế nào"}}"""


def render_probe(out_dir: Path) -> list[Path]:
    import active
    # v4 fix (same as slots.render_probe): fresh sub-folder per render — stale frames with a shorter padded name
    # ("element-0.png" next to "element-00.png") shifted every slot onto another slot's frame
    import time
    out_dir = out_dir / f"r{int(time.time() * 1000)}"
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = ["npx", "remotion", "render", "src/index.ts", "Slot-Probe", str(out_dir), "--sequence", "--image-format=png",
           "--concurrency=2", "--log=error", *active.props_args()]
    print("[PROBE] rendering Slot-Probe frames...")
    subprocess.run(cmd, cwd=APP, check=True)
    return sorted(out_dir.glob("*.png"))


def magenta_bbox(img: Image.Image):
    a = np.asarray(img.convert("RGB")).astype(int)
    m = (a[..., 0] > 225) & (a[..., 1] < 50) & (a[..., 2] > 225)
    ys, xs = np.nonzero(m)
    if len(xs) < 500:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def b64(img: Image.Image, max_side=1024) -> str:
    im = img.copy()
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def ask_vision(model: str, slot_img: Image.Image, frame_img: Image.Image, probe: dict) -> dict:
    key = os.environ.get("NR_KEY")
    if not key:
        sys.exit("NR_KEY is not set (see scripts/gen_image.py --help)")
    q = QUESTION.format(sentence=probe["sentence"], meaning=probe.get("meaning") or probe["sentence"],
                        forbid=", ".join(probe.get("forbid") or []) or "(không)")
    body = {"model": model, "temperature": 0, "messages": [{"role": "user", "content": [
        {"type": "text", "text": q},
        {"type": "image_url", "image_url": {"url": b64(slot_img)}},
        {"type": "image_url", "image_url": {"url": b64(frame_img, 768)}},
    ]}]}
    req = urllib.request.Request(CHAT_URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        txt = json.load(r)["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        return {"error": f"no JSON in answer: {txt[:200]}"}
    raw = re.sub(r"//[^\n]*", "", m.group(0))
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"error": f"bad JSON: {raw[:200]}"}


def check_once(ep_id: str, model: str) -> list[dict]:
    """Every slot: geometry (cached by layout) + vision verdict (cached by image bytes + slot + sentence + rules).
    Renders Slot-Probe only if some slot is not cached; vision calls run in parallel (VISION_WORKERS)."""
    import vh_cache
    from concurrent.futures import ThreadPoolExecutor
    from slots import geometry, layout_sig, renderer_sig
    import active
    scene = json.loads((active.src_dir(ep_id) / "scene.json").read_text(encoding="utf-8"))
    if scene["id"] != ep_id:
        sys.exit(f"scene.json is for {scene['id']}, not {ep_id} — run compose_scene.py first")
    qc = vh_paths.out_root() / ep_id / "qc"
    slot_dir = qc / "slots"
    slot_dir.mkdir(parents=True, exist_ok=True)
    beats = {b["id"]: b for b in scene["beats"]}
    rsig = renderer_sig()
    keys = {}
    for p in scene["probes"]:
        keys[p["slot"]] = vh_cache.key("imgcheck-v3" if scene.get("khuon") else "imgcheck-v2", model, QUESTION, APP / "public" / p["src"], layout_sig(beats[p["beat"]], rsig),
                                       p["slot"], p["sentence"], p.get("meaning"), p.get("forbid"), p["aspect"])
    cached = {sl: vh_cache.get("imgcheck", k) for sl, k in keys.items()}
    frames = None
    if any(v is None for v in cached.values()):
        frames = render_probe(vh_paths.out_root() / ep_id / "_work" / "probe")
    geo = geometry(scene, vh_paths.out_root() / ep_id / "_work" / "probe", frames)

    def one(i_p):
        i, p = i_p
        r = {"slot": p["slot"], "src": p["src"], "t": p["t"], "sentence": p["sentence"], "declared_aspect": p["aspect"]}
        if cached[p["slot"]] is not None:
            return {**cached[p["slot"]], **r, "cached": True}
        g = geo.get(p["slot"])
        if not g:
            return {**r, "passed": False, "reason": "slot not visible in probe frame"}
        real = Image.open(frames[2 * i]).convert("RGB")
        x0, y0, w, h = g
        bb = (x0, y0, x0 + w, y0 + h)
        crop = real.crop(bb)
        name = re.sub(r"[^\w.-]", "_", p["slot"])
        crop.save(slot_dir / f"{name}.png")
        real.save(slot_dir / f"{name}__frame.jpg", quality=85)
        aw, ah = (float(v) for v in p["aspect"].split(":"))
        measured = w / h
        aspect_ok = abs(math.log(measured / (aw / ah))) <= ASPECT_TOL
        if scene.get("khuon") == "v5":  # khuôn mới tự co ô theo bố cục: ảnh được cắt tới 45 % miễn là máy nhìn không thấy cắt vật chính
            aspect_ok = min(measured, aw / ah) / max(measured, aw / ah) >= 0.55
        v = ask_vision(model, crop, real, p)
        ok = (not v.get("error") and v.get("minh_hoa_dung") is True and not v.get("vat_chinh_bi_cat")
              and not v.get("co_dieu_cam") and not v.get("co_nguoi_hoac_tay") and not v.get("co_chu_tieng_anh"))
        reasons = []
        if not aspect_ok:
            reasons.append(f"slot is {w}x{h} = {measured:.2f}:1 but declared {p['aspect']} -> set \"aspect\" to "
                           f"\"{round(measured * 100)}:100\" and redraw/recheck")
        if not ok:
            reasons.append(v.get("error") or v.get("ly_do") or "vision check failed")
        r.update(slot_px=[x0, y0, w, h], measured_aspect=round(measured, 3), aspect_ok=aspect_ok, vision=v,
                 passed=bool(aspect_ok and ok), reason="; ".join(reasons))
        if r["passed"]:  # only verdicts that passed are reused; a failure is always asked again
            vh_cache.put("imgcheck", keys[p["slot"]], {k: r[k] for k in ("slot_px", "measured_aspect", "aspect_ok", "vision", "passed", "reason")})
        return r

    with ThreadPoolExecutor(max_workers=VISION_WORKERS) as ex:
        results = list(ex.map(one, enumerate(scene["probes"])))
    for r in results:
        v = r.get("vision", {})
        print(f"  [{'PASS' if r['passed'] else 'FAIL'}]{'(cache)' if r.get('cached') else ''} {r['slot']:<22} "
              f"{r.get('measured_aspect', '?')} {r['src'].split('/')[-1]} :: {v.get('mo_ta', '')} "
              f"{('-> ' + r['reason']) if r.get('reason') else ''}")
    sheet(results, slot_dir, qc / "qc_image_slots.jpg")
    return results


def sheet(results, slot_dir: Path, out: Path):
    tiles = []
    for r in results:
        name = re.sub(r"[^\w.-]", "_", r["slot"])
        p = slot_dir / f"{name}.png"
        im = Image.open(p).convert("RGB") if p.exists() else Image.new("RGB", (400, 300), "#888")
        im.thumbnail((480, 360))
        tile = Image.new("RGB", (500, 460), "#FFFFFF")
        tile.paste(im, ((500 - im.width) // 2, 8))
        d = ImageDraw.Draw(tile)
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 18)
        except OSError:
            font = ImageFont.load_default()
        col = (40, 140, 60) if r.get("passed") else (200, 40, 40)
        d.text((10, 376), f"{'PASS' if r.get('passed') else 'FAIL'} {r['slot']}", fill=col, font=font)
        d.text((10, 400), (r.get("vision", {}).get("mo_ta") or "")[:52], fill=(40, 40, 40), font=font)
        d.text((10, 424), (r.get("reason") or "")[:52], fill=(160, 40, 40), font=font)
        tiles.append(tile)
    cols = 3
    rows = max(1, math.ceil(len(tiles) / cols))
    canvas = Image.new("RGB", (cols * 500, rows * 460), "#EEEEEE")
    for i, t in enumerate(tiles):
        canvas.paste(t, ((i % cols) * 500, (i // cols) * 460))
    canvas.save(out, quality=88)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--model", default="cx/gpt-6.2-sol")
    ap.add_argument("--redraw", type=int, default=0, help="redraw failed images up to N rounds")
    a = ap.parse_args()
    ep_path = Path(a.episode_json).resolve()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    results = check_once(ep["id"], a.model)
    rounds = 0
    while a.redraw and rounds < a.redraw and any(not r["passed"] for r in results):
        rounds += 1
        from gen_image import draw_one, iter_images
        specs = {s["src"]: (sent, s) for sent, s in iter_images(ep)}
        for r in results:
            if r["passed"] or not r.get("aspect_ok", True):
                continue  # aspect mismatch needs an episode.json fix, not a redraw
            sent, spec = specs[r["src"]]
            print(f"[REDRAW {rounds}] {r['src']} because: {r['reason']}")
            draw_one(sent, spec, feedback=r["reason"])
        subprocess.run([sys.executable, str(ROOT / "scripts" / "compose_scene.py"), str(ep_path)], check=False)
        results = check_once(ep["id"], a.model)
    out = vh_paths.out_root() / ep["id"] / "qc" / "image_check.json"
    out.write_text(json.dumps({"model": a.model, "redraw_rounds": rounds, "slots": results}, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    bad = [r["slot"] for r in results if not r["passed"]]
    print(f"[IMAGE CHECK] {len(results) - len(bad)}/{len(results)} slots pass -> {out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
gen_image.py — Draw an episode image with the AI image model (9router) FROM ITS SLOT SPEC in episode.json:
  image.meaning  what the picture must say (the sentence's idea)
  image.forbid   what must not appear (e.g. "biểu đồ đi lên" when the sentence is about fees being deducted)
  image.aspect   the slot's frame aspect -> generated at the nearest model size, then centre-cropped to it
  image.draw     optional concrete scene description

Key: env NR_KEY hoặc kho 9router trên máy (never printed). Thoát 3 = hết máy vẽ (docs/MODEL_DU_PHONG.md).

Usage:
  python scripts/gen_image.py episodes/<id>/episode.json --missing          # draw every slot whose file is missing
  python scripts/gen_image.py episodes/<id>/episode.json --src <path> [--feedback "lý do lần trước trượt"]
An existing file is never deleted: it is renamed to <name>.prevN.jpg before the new one is written.

Song song (Sếp duyệt 20/12/2026: đo 8 ảnh vẽ lần lượt 24–38 s/ảnh = 222 s, chặn đường găng sau giọng 414 s/tập):
  --missing vẽ tối đa VH_IMG_AI_PAR ảnh cùng lúc (mặc định 6; đo 8 ảnh: 256 s lần lượt, 66 s với 4, 45 s với 8, 0 lỗi 429). Lỗi 429 / 5xx / mạng -> thử lại VH_IMG_AI_RETRY lần
  (mặc định 1, rồi mới sang máy vẽ dự phòng; Sếp chốt 24/12/2026), chờ theo Retry-After hoặc lũy thừa 2 (4, 8, 16 s … trần 60 s) + ngẫu nhiên. Thứ tự nguồn không đổi: script
  này chỉ chạy cho ô đã trượt kho -> Pixabay/Pexels -> web/Wikimedia (build_episode.py gọi sau pixabay_media).
"""
import argparse
import base64
import io
import json
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doi_model as DM  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "remotion-app" / "public"
URL = "http://127.0.0.1:20128/v1/images/generations"
MODEL = DM.chinh("ve_anh")["id"]  # config/model_buoc.json, bước "ve_anh"; mức vẽ (quality) cũng lấy ở đó
SIZES = {"1536x1024": 1.5, "1024x1536": 2 / 3, "1024x1024": 1.0}
PAR = max(1, int(os.environ.get("VH_IMG_AI_PAR", "6")))  # đo 20/12: 8 ảnh = 256 s (1), 66 s (4), 45 s (8), 0 lỗi 429
RETRY = max(0, int(os.environ.get("VH_IMG_AI_RETRY", "1")))
HET_MAY_VE = 3  # mã thoát: hết máy vẽ, người viết phải đổi sang ảnh thật khác
RETRY_CODES = {429, 500, 502, 503, 504}
STATS = {"retries": 0, "429": 0}
_LOCK = threading.Lock()

# Sếp 20/12/2026: the AI picture is the LAST source (library -> Pixabay/Pexels -> official web / Wikimedia) and must look
# like a real, clear photo: one obvious main subject, real materials, no invented lettering
STYLE = ("A real photograph, not an illustration or 3D render: shot on a full-frame camera, 50 mm lens, true-to-life "
         "materials and textures, natural soft warm daylight, bright airy cream and beige tones that match a #F5F1E8 cream "
         "background, light shallow depth of field. ONE clear main subject, sharp and in focus, filling most of the frame, "
         "fully visible (not cut by the frame), with an uncluttered background; props must never outshine it. "
         "No gibberish or fake lettering anywhere. Absolutely NO people, NO hands, "
         "NO fingers, NO readable text, NO letters, NO numbers, NO logos, NO brand marks, NO watermark; any label, "
         "screen text, sticker or tag must be blank or replaced by plain grey bars.")


def iter_images(ep: dict):
    from noi_chinh_thuc import THAT
    from pixabay_media import fill_src
    fill_src(ep)  # real-picture slots ("pixabay" / "webSrc") get their derived src; drawn only when no real source passed
    for seg in ep["segments"]:
        for i, ph in enumerate(seg["phrases"]):
            for card in (ph.get("cards") or []) + (ph.get("addCards") or []):
                for spec in [card.get("image")] + [(card.get(sd) or {}).get("image") for sd in ("left", "mid", "right", "before", "after", "tu", "den")] + \
                        [it.get("image") for it in card.get("items") or [] if isinstance(it, dict)]:
                    if spec and spec.get("loai") not in THAT:  # khai là ảnh màn hình, ảnh chụp thật thì không vẽ thay
                        yield ph["text"], spec


def build_prompt(sentence: str, spec: dict, feedback: str | None) -> tuple[str, str, float]:
    aw, ah = (float(x) for x in spec["aspect"].split(":"))
    aspect = aw / ah
    size = min(SIZES, key=lambda s: abs(SIZES[s] - aspect) / SIZES[s])
    frame = (f"The final picture will be cropped to a {spec['aspect']} frame (width:height). Keep the main subject "
             f"complete and centred inside that {spec['aspect']} area, with clear empty margin on every side, so nothing "
             f"important is cut by the crop.")
    forbid = "; ".join(spec.get("forbid", []))
    p = [
        spec.get("draw") or f"Illustrate this idea: {spec.get('meaning', sentence)}.",
        f"Meaning the picture must convey (Vietnamese): {spec.get('meaning', sentence)}.",
        f"It illustrates this voice-over sentence (Vietnamese): \"{sentence}\".",
        f"Strictly forbidden in the picture (Vietnamese list): {forbid}." if forbid else "",
        frame,
        STYLE,
    ]
    if feedback:
        p.append(f"A previous attempt was rejected because: {feedback}. Fix exactly that.")
    return " ".join(x for x in p if x), size, aspect


def backoff_sec(attempt: int, retry_after: str | None = None) -> float:
    """seconds to wait before retry number `attempt` (1-based): Retry-After when the server sends one, else 4·2^(n-1) ≤ 60 s,
    plus up to 1 s of jitter so parallel workers do not hit the router again at the same instant"""
    try:
        base = float(retry_after) if retry_after else 0.0
    except ValueError:
        base = 0.0
    if base <= 0:
        base = min(60.0, 4.0 * 2 ** (attempt - 1))
    return min(60.0, base) + random.random()


def _post(req, timeout: int, sleep=time.sleep) -> dict:
    """POST with retry/backoff on 429 / 5xx / network errors (RETRY times); other HTTP errors raise at once.
    Hết hạn mức (9router trả 503 kèm "usage limit") -> ném LoiModel ngay, chờ cũng vô ích"""
    for attempt in range(RETRY + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            loi = DM.loi_http(e)  # đọc thân trả lời, chỉ đọc được 1 lần
            if loi.loai == DM.HET:
                raise loi from None
            if e.code not in RETRY_CODES or attempt == RETRY:
                e.loi = loi
                raise
            cho = re.search(r"reset after (\d+)s\b", loi.chi_tiet)
            wait = backoff_sec(attempt + 1, (e.headers.get("Retry-After") if e.headers else None) or (cho and cho[1]))
            with _LOCK:
                STATS["retries"] += 1
                STATS["429"] += e.code == 429
            print(f"[IMG] 9router HTTP {e.code} -> thử lại sau {wait:.0f} s ({attempt + 1}/{RETRY})", flush=True)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == RETRY:
                raise
            wait = backoff_sec(attempt + 1)
            with _LOCK:
                STATS["retries"] += 1
            print(f"[IMG] 9router {type(e).__name__} -> thử lại sau {wait:.0f} s ({attempt + 1}/{RETRY})", flush=True)
        sleep(wait)
    raise RuntimeError("unreachable")


def goi_9router(m, body: dict, timeout: int = 600) -> bytes:
    """1 ảnh từ 9router -> bytes; lỗi thành LoiModel đã phân loại (dùng chung với ve_dang.py)"""
    DM._cam_goi()
    req = urllib.request.Request(URL, data=json.dumps({"model": m["id"], "n": 1, **body}).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + DM.khoa_router(), "Content-Type": "application/json"})
    try:
        item = _post(req, timeout)["data"][0]
        if item.get("b64_json"):
            return base64.b64decode(item["b64_json"])
        with urllib.request.urlopen(item["url"], timeout=120) as r2:
            return r2.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        loi = getattr(e, "loi", None) or DM.loi_http(e)
        loi.da_thu_lai = True  # _post đã thử lại
        raise loi from None


def generate(prompt: str, size: str, timeout: int = 600, ten: str = "") -> Image.Image:
    """bước "ve_anh": 9router, hết hạn mức thì công cụ vẽ của Antigravity; hết cả hai thì ném DungModel (cach_khac = anh_that)"""
    dung = {}

    def lam(m):
        dung["id"] = m["id"] if m.cong_cu == "9router_anh" else f"{m.khoa}:{m['id']}"
        if m.cong_cu == "9router_anh":
            return Image.open(io.BytesIO(goi_9router(m, {"prompt": prompt, "size": size, "quality": DM.muc("ve_anh")}, timeout)))
        return DM.ve_anh_agy(m, f"{prompt} Picture size about {size} (width x height).")
    img = DM.chay_buoc("ve_anh", lam, so=DM.so_tap(), ten=ten).convert("RGB")
    img.info["model"] = dung["id"]
    return img


def crop_to(img: Image.Image, aspect: float) -> Image.Image:
    w, h = img.size
    if w / h > aspect:
        nw = int(round(h * aspect))
        x = (w - nw) // 2
        return img.crop((x, 0, x + nw, h))
    nh = int(round(w / aspect))
    y = (h - nh) // 2
    return img.crop((0, y, w, y + nh))


def draw_one(sentence: str, spec: dict, feedback: str | None = None) -> Path:
    prompt, size, aspect = build_prompt(sentence, spec, feedback)
    t = time.time()
    img = generate(prompt, size, ten=Path(spec["src"]).name)
    may_ve = img.info.get("model", MODEL)
    img = crop_to(img, aspect)
    long_side = 1344
    if img.width >= img.height:
        img = img.resize((long_side, int(round(long_side / aspect))), Image.LANCZOS)
    else:
        img = img.resize((int(round(long_side * aspect)), long_side), Image.LANCZOS)
    out = PUBLIC / spec["src"]
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        n = 1
        while out.with_name(f"{out.stem}.prev{n}{out.suffix}").exists():
            n += 1
        out.rename(out.with_name(f"{out.stem}.prev{n}{out.suffix}"))
    img.save(out, "JPEG", quality=90)
    log = out.with_suffix(".prompt.txt")
    log.write_text(f"model={may_ve} quality={DM.muc('ve_anh')} size={size} crop={spec['aspect']}\n\n{prompt}\n", encoding="utf-8")
    print(f"[IMG] {spec['src']} {img.size} in {time.time() - t:.0f}s (prompt saved to {log.name})")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--missing", action="store_true")
    ap.add_argument("--src", action="append", default=[])
    ap.add_argument("--feedback")
    ap.add_argument("--dry-run", action="store_true", help="print prompts only")
    ap.add_argument("--par", type=int, default=PAR, help="số ảnh vẽ cùng lúc (mặc định VH_IMG_AI_PAR hoặc 6)")
    a = ap.parse_args()
    ep = json.loads(Path(a.episode_json).read_text(encoding="utf-8-sig"))
    jobs = wanted(ep, a.missing, a.src)
    if not jobs:
        print("[IMG] nothing to draw")
        return
    if a.dry_run:
        for sentence, spec in jobs:
            print(spec["src"], "::", build_prompt(sentence, spec, a.feedback))
        return
    failed = draw_many(jobs, a.feedback, a.par)
    if failed:
        sys.exit(HET_MAY_VE if any(e.startswith("DungModel") for _, e in failed) else 1)


def wanted(ep: dict, missing: bool, srcs: list) -> list:
    """(sentence, spec) to draw, one per src, in episode order"""
    done, jobs = set(), []
    for sentence, spec in iter_images(ep):
        if spec["src"] in done:
            continue
        if (missing and not (PUBLIC / spec["src"]).exists()) or spec["src"] in srcs:
            done.add(spec["src"])
            jobs.append((sentence, spec))
    return jobs


def draw_many(jobs: list, feedback: str | None = None, par: int = PAR, draw=None) -> list:
    """draw every job, at most `par` at once (each src is its own file -> no shared state). One failed picture does not stop
    the others; -> list of (src, error). Prints the wall time and how many retries / 429s the router caused."""
    draw = draw or draw_one
    par = max(1, min(par, len(jobs)))
    t0 = time.time()
    failed = []
    print(f"[IMG] vẽ {len(jobs)} ảnh, {par} cùng lúc", flush=True)
    with ThreadPoolExecutor(max_workers=par) as ex:
        futs = {ex.submit(draw, sentence, spec, feedback): spec["src"] for sentence, spec in jobs}
        for f in as_completed(futs):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001
                failed.append((futs[f], f"{type(e).__name__}: {e}"))
                print(f"[IMG] LỖI {futs[f]}: {type(e).__name__}: {e}", flush=True)
    print(f"[IMG] xong {len(jobs) - len(failed)}/{len(jobs)} ảnh trong {time.time() - t0:.0f} s "
          f"({par} cùng lúc, thử lại {STATS['retries']} lần, 429: {STATS['429']})", flush=True)
    return failed


if __name__ == "__main__":
    main()

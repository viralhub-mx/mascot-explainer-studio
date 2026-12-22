#!/usr/bin/env python3
"""
gen_image.py — Draw an episode image with the AI image model (9router) FROM ITS SLOT SPEC in episode.json:
  image.meaning  what the picture must say (the sentence's idea)
  image.forbid   what must not appear (e.g. "biểu đồ đi lên" when the sentence is about fees being deducted)
  image.aspect   the slot's frame aspect -> generated at the nearest model size, then centre-cropped to it
  image.draw     optional concrete scene description

Key: env NR_KEY (never printed). Load it without echoing, e.g.
  export NR_KEY=$(sqlite3 ~/.9router/db/data.sqlite "select key from apiKeys where name='Default Key' limit 1")

Usage:
  python scripts/gen_image.py episodes/<id>/episode.json --missing          # draw every slot whose file is missing
  python scripts/gen_image.py episodes/<id>/episode.json --src <path> [--feedback "lý do lần trước trượt"]
An existing file is never deleted: it is renamed to <name>.prevN.jpg before the new one is written.

Song song (Sếp duyệt 20/12/2026 sau tnt04b: 8 ảnh vẽ lần lượt 24–38 s/ảnh = 222 s, chặn đường găng sau giọng 414 s/tập):
  --missing vẽ tối đa VH_IMG_AI_PAR ảnh cùng lúc (mặc định 6; đo tnt04b 8 ảnh: 256 s lần lượt, 66 s với 4, 45 s với 8, 0 lỗi 429). Lỗi 429 / 5xx / mạng -> thử lại tối đa VH_IMG_AI_RETRY lần
  (mặc định 4), chờ theo Retry-After hoặc lũy thừa 2 (4, 8, 16 s … trần 60 s) + ngẫu nhiên. Thứ tự nguồn không đổi: script
  này chỉ chạy cho ô đã trượt kho -> Pixabay/Pexels -> web/Wikimedia (build_episode.py gọi sau pixabay_media).
"""
import argparse
import base64
import io
import json
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "remotion-app" / "public"
URL = "http://127.0.0.1:20128/v1/images/generations"
MODEL = "cx/gpt-image-2.6-sunburst"
SIZES = {"1536x1024": 1.5, "1024x1536": 2 / 3, "1024x1024": 1.0}
PAR = max(1, int(os.environ.get("VH_IMG_AI_PAR", "6")))  # đo 20/12: 8 ảnh = 256 s (1), 66 s (4), 45 s (8), 0 lỗi 429
RETRY = max(0, int(os.environ.get("VH_IMG_AI_RETRY", "4")))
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
    from pixabay_media import fill_src
    fill_src(ep)  # real-picture slots ("pixabay" / "webSrc") get their derived src; drawn only when no real source passed
    for seg in ep["segments"]:
        for i, ph in enumerate(seg["phrases"]):
            for card in (ph.get("cards") or []) + (ph.get("addCards") or []):
                for spec in [card.get("image")] + [(card.get(sd) or {}).get("image") for sd in ("left", "mid", "right", "before", "after", "tu", "den")] + \
                        [it.get("image") for it in card.get("items") or [] if isinstance(it, dict)]:
                    if spec:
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
    """POST with retry/backoff on 429 / 5xx / network errors (RETRY times); other HTTP errors raise at once"""
    for attempt in range(RETRY + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_CODES or attempt == RETRY:
                raise
            wait = backoff_sec(attempt + 1, e.headers.get("Retry-After") if e.headers else None)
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


def generate(prompt: str, size: str, timeout: int = 600) -> Image.Image:
    key = os.environ.get("NR_KEY")
    if not key:
        sys.exit("NR_KEY is not set (see --help; never paste the key into files or chat)")
    body = {"model": MODEL, "prompt": prompt, "size": size, "n": 1}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    d = _post(req, timeout)
    item = d["data"][0]
    if item.get("b64_json"):
        raw = base64.b64decode(item["b64_json"])
    else:
        with urllib.request.urlopen(item["url"], timeout=120) as r2:
            raw = r2.read()
    return Image.open(io.BytesIO(raw)).convert("RGB")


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
    img = crop_to(generate(prompt, size), aspect)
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
    log.write_text(f"model={MODEL} size={size} crop={spec['aspect']}\n\n{prompt}\n", encoding="utf-8")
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
        sys.exit(1)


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

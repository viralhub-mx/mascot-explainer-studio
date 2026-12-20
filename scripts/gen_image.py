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
"""
import argparse
import base64
import io
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "remotion-app" / "public"
URL = "http://127.0.0.1:20128/v1/images/generations"
MODEL = "cx/gpt-image-2.6-sunburst"
SIZES = {"1536x1024": 1.5, "1024x1536": 2 / 3, "1024x1024": 1.0}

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
                for spec in [card.get("image")] + [(card.get(sd) or {}).get("image") for sd in ("left", "mid", "right", "before", "after")]:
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


def generate(prompt: str, size: str, timeout: int = 600) -> Image.Image:
    key = os.environ.get("NR_KEY")
    if not key:
        sys.exit("NR_KEY is not set (see --help; never paste the key into files or chat)")
    body = {"model": MODEL, "prompt": prompt, "size": size, "n": 1}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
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
    a = ap.parse_args()
    ep = json.loads(Path(a.episode_json).read_text(encoding="utf-8-sig"))
    done = set()
    for sentence, spec in iter_images(ep):
        if spec["src"] in done:
            continue
        want = (a.missing and not (PUBLIC / spec["src"]).exists()) or spec["src"] in a.src
        if not want:
            continue
        done.add(spec["src"])
        if a.dry_run:
            print(spec["src"], "::", build_prompt(sentence, spec, a.feedback))
            continue
        draw_one(sentence, spec, a.feedback)
    if not done:
        print("[IMG] nothing to draw")


if __name__ == "__main__":
    main()

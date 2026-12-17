#!/usr/bin/env python3
"""
prepare_mascot.py — Turns hand-drawn mascot art into the 12 sprites Remotion uses:
  mascot_<n>_<pose>_closed.png / mascot_<n>_<pose>_open.png   (n_pose = 1_curious ... 6_sign)

Each pose MUST come with its own real closed-beak and open-beak drawing (no more beak cut-and-paste
between poses). Two input layouts are supported:

  --sheets DIR   6 two-frame sheets on white, file name contains the pose word
                 (curious, shocked, pointing, magnifier, eureka, sign).
                 LEFT half = beak closed, RIGHT half = beak open, same drawing otherwise.
  --pairs DIR    12 images on white (or transparent), file names contain the pose word and
                 'closed' or 'open', e.g. curious_closed.png / curious_open.png.

Steps: cut out the outer white background, crop both frames of a pose with the SAME box,
scale so the character is --height px tall, then run the beak-pair check (mascot_pair_qc.py):
the closed/open difference must sit in a small box around the beak, otherwise the script fails.
It also measures the sign board of the `sign` pose and writes remotion-app/src/mascot_meta.json
so the "Đến lượt bạn!" text lands on the board.

Usage:
  python scripts/prepare_mascot.py --sheets path/to/sheets/ --out-dir remotion-app/public/mascot
  python scripts/prepare_mascot.py --pairs  path/to/pairs/  --out-dir remotion-app/public/mascot
  python scripts/prepare_mascot.py --check-only --out-dir remotion-app/public/mascot
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mascot_pair_qc import POSES, check_dir  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def pose_word(pose: str) -> str:
    return pose.split("_", 1)[1]


def find_file(folder: Path, *words: str) -> Path:
    hits = [p for p in sorted(folder.iterdir())
            if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") and all(w in p.stem.lower() for w in words)]
    if "closed" not in words and "open" in words:
        hits = [p for p in hits if "closed" not in p.stem.lower()]
    if len(hits) != 1:
        raise SystemExit(f"[ERR] expected exactly 1 file containing {words} in {folder}, found {[h.name for h in hits]}")
    return hits[0]


def load_rgb_on_white(path: Path) -> np.ndarray:
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(bg, im)
    return np.array(im.convert("RGB"))


def outer_white_alpha(rgb: np.ndarray, tol: int = 14) -> np.ndarray:
    """Alpha = 0 for near-white pixels connected to the image border (keeps eye whites / sign board)."""
    h, w = rgb.shape[:2]
    near_white = (rgb.min(2) >= 255 - 3 * tol).astype(np.uint8)
    n, lab = cv2.connectedComponents(near_white, connectivity=4)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    fg = (~bg).astype(np.uint8)
    alpha = fg * 255
    # anti-aliased edge: the 2 px band just outside the drawing fades by its distance from white
    ring = (cv2.dilate(fg, np.ones((5, 5), np.uint8)) > 0) & bg
    soft = np.clip((255.0 - rgb.min(2).astype(np.float32)) * (255.0 / 60.0), 0, 255).astype(np.uint8)
    alpha[ring] = soft[ring]
    return alpha


def decontaminate(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Remove the white halo from semi-transparent edge pixels."""
    a = alpha.astype(np.float32)[..., None] / 255.0
    out = rgb.astype(np.float32)
    edge = (a > 0.02) & (a < 0.98)
    fixed = np.clip((out - (1.0 - a) * 255.0) / np.maximum(a, 0.02), 0, 255)
    out = np.where(edge, fixed, out)
    return np.dstack([out.astype(np.uint8), alpha])


def build_pair(closed_rgb: np.ndarray, open_rgb: np.ndarray, height: int, pad: int = 14):
    if open_rgb.shape != closed_rgb.shape:
        open_rgb = cv2.resize(open_rgb, (closed_rgb.shape[1], closed_rgb.shape[0]), interpolation=cv2.INTER_AREA)
    ac, ao = outer_white_alpha(closed_rgb), outer_white_alpha(open_rgb)
    union = (ac > 20) | (ao > 20)
    ys, xs = np.where(union)
    y0, y1 = max(0, ys.min() - pad), min(union.shape[0], ys.max() + pad + 1)
    x0, x1 = max(0, xs.min() - pad), min(union.shape[1], xs.max() + pad + 1)
    s = height / float(y1 - y0)
    out = []
    for rgb, a in ((closed_rgb, ac), (open_rgb, ao)):
        rgba = decontaminate(rgb, a)[y0:y1, x0:x1]
        im = Image.fromarray(rgba, "RGBA")
        if abs(s - 1.0) > 1e-3:
            im = im.resize((round(im.width * s), height), Image.LANCZOS)
        out.append(im)
    return out[0], out[1], round(s, 3), int(y1 - y0)


def sign_board_box(rgba: Image.Image) -> dict | None:
    """Largest enclosed bright rectangle inside the sign sprite, as fractions of sprite size."""
    a = np.array(rgba)
    rgb, al = a[..., :3], a[..., 3]
    bright = ((rgb.min(2) > 225) & (al > 200)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bright, connectivity=4)
    if n <= 1:
        return None
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    x, y, w, h = st[i, :4]
    H, W = al.shape
    return {"x": round(x / W, 4), "y": round(y / H, 4), "w": round(w / W, 4), "h": round(h / H, 4)}


def main():
    ap = argparse.ArgumentParser(description="Prepare 6-pose mascot sprites with real closed/open beak pairs")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--sheets", help="Folder with 6 two-frame sheets (left closed, right open)")
    src.add_argument("--pairs", help="Folder with 12 images (<pose>..closed / <pose>..open)")
    src.add_argument("--check-only", action="store_true", help="Only run the beak-pair check on --out-dir")
    ap.add_argument("--out-dir", default=str(ROOT / "remotion-app" / "public" / "mascot"))
    ap.add_argument("--height", type=int, default=1100, help="Sprite height in px (character + floating props)")
    ap.add_argument("--meta-out", default=str(ROOT / "remotion-app" / "src" / "mascot_meta.json"))
    ap.add_argument("--allow-fail", action="store_true", help="Write sprites even if a pair fails the check")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not args.check_only:
        meta = {"sprites": {}, "signBoard": None}
        for pose in POSES:
            word = pose_word(pose)
            if args.sheets:
                sheet = load_rgb_on_white(find_file(Path(args.sheets), word))
                half = sheet.shape[1] // 2
                closed_rgb, open_rgb = sheet[:, :half].copy(), sheet[:, half:2 * half].copy()
            else:
                closed_rgb = load_rgb_on_white(find_file(Path(args.pairs), word, "closed"))
                open_rgb = load_rgb_on_white(find_file(Path(args.pairs), word, "open"))
            ci, oi, scale, native_h = build_pair(closed_rgb, open_rgb, args.height)
            ci.save(out_dir / f"mascot_{pose}_closed.png", optimize=True)
            oi.save(out_dir / f"mascot_{pose}_open.png", optimize=True)
            meta["sprites"][pose] = {"w": ci.width, "h": ci.height, "nativeHeight": native_h, "scale": scale}
            if word == "sign":
                meta["signBoard"] = sign_board_box(ci)
            print(f"[OK] {pose}: {ci.width}x{ci.height} (native crop {native_h}px, scale {scale})")
        Path(args.meta_out).write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(f"[OK] meta -> {args.meta_out}")

    results = check_dir(out_dir, out_dir / "mascot_beak_pairs_qc.jpg")
    for r in results:
        flag = "OK  " if r.get("ok") else "FAIL"
        print(f"[PAIR {flag}] {r['pose']}: box={r.get('bbox_frac')} diff_px={r.get('diff_px')} "
              f"outside_px={r.get('outside_px')} {r.get('reason', '')}")
    print(f"[OK] Close-up QC of 6 beak pairs: {out_dir / 'mascot_beak_pairs_qc.jpg'}")
    bad = [r["pose"] for r in results if not r.get("ok")]
    if bad:
        print(f"[ERR] beak pairs failed: {bad}. Redraw those poses (only the beak may differ).")
        if not args.allow_fail:
            sys.exit(1)


if __name__ == "__main__":
    main()

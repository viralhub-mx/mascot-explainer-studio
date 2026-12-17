#!/usr/bin/env python3
"""
mascot_pair_qc.py — Automatic check that each mascot _closed/_open pair differs ONLY at the beak.

For every pose the two sprites are aligned (ECC affine), diffed, and the changed pixels must form
one small cluster inside the head: bounding box <= 20% of character width and <= 14% of character
height, centred in the upper 60% of the character, with (almost) no changed pixels elsewhere.
A pair with no difference at all also fails (the mouth would never move).

Usage:
  python scripts/mascot_pair_qc.py remotion-app/public/mascot            # check + write QC image
  python scripts/mascot_pair_qc.py remotion-app/public/mascot --strict   # exit 1 if any pair fails
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

BASE_POSES = ["1_curious", "2_shocked", "3_pointing", "4_magnifier", "5_eureka", "6_sign"]
# v3.8: 6 more poses from the upstream repo (registered; G5 blocks any pose an episode uses whose pair fails)
EXTRA_POSES = ["7_warning", "8_gavel", "9_book", "10_thumbsup", "11_sad", "12_celebrate"]
POSES = BASE_POSES + EXTRA_POSES
MIN_SPRITE_H = 350  # Sếp v3.8: a beak pair under 350 px is reported (it is upscaled and blurs on screen)


def to_rgb_on_white(img: np.ndarray) -> np.ndarray:
    if img.ndim == 3 and img.shape[2] == 4:
        a = img[..., 3:4].astype(np.float32) / 255.0
        return (img[..., :3].astype(np.float32) * a + 255.0 * (1.0 - a)).astype(np.uint8)
    return img[..., :3]


def check_pair(closed: np.ndarray, open_: np.ndarray, thr: int = 48, max_w: float = 0.20,
               max_h: float = 0.14, min_blob: int = 40) -> tuple[dict, np.ndarray]:
    """closed/open: HxWx3|4 uint8 RGB(A). Returns (result dict, diff mask)."""
    c = to_rgb_on_white(closed)
    o = to_rgb_on_white(open_)
    if o.shape != c.shape:
        o = cv2.resize(o, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_AREA)
    gc = cv2.cvtColor(c, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    go = cv2.cvtColor(o, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        _, warp = cv2.findTransformECC(
            cv2.GaussianBlur(gc, (0, 0), 2), cv2.GaussianBlur(go, (0, 0), 2), warp, cv2.MOTION_AFFINE,
            (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 1)
        o = cv2.warpAffine(o, warp, (c.shape[1], c.shape[0]), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                           borderValue=(255, 255, 255))
    except cv2.error:
        pass
    d = (np.abs(c.astype(np.int16) - o.astype(np.int16)).max(2) > thr).astype(np.uint8)
    d = cv2.morphologyEx(d, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(d)
    keep = np.zeros_like(d)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= min_blob:
            keep[lab == i] = 1
    fg = (c.min(2) < 235).astype(np.uint8)
    ys, xs = np.where(fg > 0)
    cx0, cy0, cx1, cy1 = xs.min(), ys.min(), xs.max(), ys.max()
    cw, ch = max(1, cx1 - cx0), max(1, cy1 - cy0)
    res = {"char_box": [int(cx0), int(cy0), int(cx1), int(cy1)],
           "align_shift_px": [round(float(warp[0, 2]), 2), round(float(warp[1, 2]), 2)]}
    if keep.sum() == 0:
        res.update(ok=False, reason="no difference between closed and open (beak never moves)", diff_px=0)
        return res, keep
    merged = cv2.dilate(keep, np.ones((25, 25), np.uint8))
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(merged)
    main = 1 + int(np.argmax(st2[1:, cv2.CC_STAT_AREA]))
    inside = (lab2 == main) & (keep > 0)
    outside = int(((keep > 0) & ~inside).sum())
    yy, xx = np.where(inside)
    bx0, by0, bx1, by1 = xx.min(), yy.min(), xx.max(), yy.max()
    bw, bh = (bx1 - bx0) / cw, (by1 - by0) / ch
    cyrel = ((by0 + by1) / 2 - cy0) / ch
    ok = bw <= max_w and bh <= max_h and cyrel <= 0.6 and outside <= 0.02 * inside.sum() + 50
    res.update(ok=bool(ok), bbox=[int(bx0), int(by0), int(bx1), int(by1)],
               bbox_frac=[round(float(bw), 3), round(float(bh), 3)], center_y_frac=round(float(cyrel), 3),
               diff_px=int(inside.sum()), outside_px=outside,
               reason="" if ok else "difference is not confined to a small beak box")
    return res, keep


def check_dir(mascot_dir: Path, qc_path: Path | None = None, poses: list[str] | None = None) -> list[dict]:
    """Check pose pairs in a sprite folder (default: all 12); optionally write a close-up QC image."""
    results, tiles = [], []
    for pose in poses or POSES:
        cp, op = mascot_dir / f"mascot_{pose}_closed.png", mascot_dir / f"mascot_{pose}_open.png"
        if not (cp.exists() and op.exists()):
            results.append({"pose": pose, "ok": False, "reason": "missing file"})
            continue
        c = np.array(Image.open(cp).convert("RGBA"))
        o = np.array(Image.open(op).convert("RGBA"))
        r, _ = check_pair(c, o)
        r["pose"] = pose
        r["sprite_h"] = int(c.shape[0])
        if c.shape[0] < MIN_SPRITE_H:
            r.update(ok=False, reason=(r.get("reason") + "; " if r.get("reason") else "") + f"sprite {c.shape[0]} px tall < {MIN_SPRITE_H} px")
        results.append(r)
        if qc_path is not None:
            h = c.shape[0]
            if "bbox" in r:
                x0, y0, x1, y1 = r["bbox"]
                cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            else:
                cx, cy = c.shape[1] // 2, int(h * 0.35)
            half = max(60, int(h * 0.11))
            tile = []
            for img in (c, o):
                rgb = to_rgb_on_white(img)
                pad = cv2.copyMakeBorder(rgb, half, half, half, half, cv2.BORDER_CONSTANT, value=(245, 241, 232))
                crop = pad[cy:cy + 2 * half, cx:cx + 2 * half]
                tile.append(Image.fromarray(crop).resize((240, 240), Image.LANCZOS))
            tiles.append((pose, r["ok"], tile))
    if qc_path is not None and tiles:
        sheet = Image.new("RGB", (len(tiles) * 250 + 10, 2 * 250 + 40), (245, 241, 232))
        from PIL import ImageDraw
        dr = ImageDraw.Draw(sheet)
        for i, (pose, ok, (ci, oi)) in enumerate(tiles):
            sheet.paste(ci, (10 + i * 250, 10))
            sheet.paste(oi, (10 + i * 250, 260))
            dr.text((14 + i * 250, 508), f"{pose} {'OK' if ok else 'FAIL'}", fill=(31, 31, 31) if ok else (200, 30, 30))
        sheet.save(qc_path, quality=95)
    return results


def main():
    ap = argparse.ArgumentParser(description="Check mascot closed/open beak pairs")
    ap.add_argument("mascot_dir", nargs="?", default="remotion-app/public/mascot")
    ap.add_argument("--qc-out", default="", help="Close-up QC image path (default: <dir>/mascot_beak_pairs_qc.jpg)")
    ap.add_argument("--strict", action="store_true", help="Exit 1 when any pair fails")
    args = ap.parse_args()
    d = Path(args.mascot_dir)
    res = check_dir(d, Path(args.qc_out) if args.qc_out else d / "mascot_beak_pairs_qc.jpg")
    for r in res:
        print(json.dumps(r, ensure_ascii=False))
    bad = [r["pose"] for r in res if not r.get("ok")]
    print(f"[MASCOT QC] all {len(res)} pairs OK" if not bad else f"[MASCOT QC] FAILED pairs: {bad}")
    if bad and args.strict:
        sys.exit(1)


if __name__ == "__main__":
    main()

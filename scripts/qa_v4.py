#!/usr/bin/env python3
"""
qa_v4.py — 4 cổng bố cục v4 (Sếp 18/12/2026, tnt01 v4: "căn giữa; không nền đen phủ kín; không khung chỉ có chữ;
không ô chờ trống"). Gọi từ run_qa.py; chạy riêng:  python scripts/qa_v4.py <mp4> --scene <scene.json>

  G16 dark      nền tối phủ rộng: mỗi khung (5 khung/s) trong vùng thẻ, phần điểm ảnh TỐI và PHẲNG (độ sáng < 70,
                lệch chuẩn cục bộ thấp — không tính ảnh chụp có bóng tối) > 10 % vùng thẻ liên tục > 0,5 s -> trượt.
  G17 text-only khung chỉ có chữ: theo scene.json, khoảng thời gian vùng thẻ chỉ có thẻ chữ (tiêu đề, nhãn, chữ bật,
                thẻ logo/icon chưa có mục nào hiện) mà không có hình (ảnh, logo, icon, dòng tiền, hoá đơn, bảng tính,
                CTA…) > 0,5 s -> trượt (chừa 1,2 s cuối video sau câu chót).
  G18 centre    lệch tâm: mỗi khung, khối nội dung vùng thẻ (điểm ảnh khác màu giấy) có tâm ngang lệch > 40 px khỏi
                tâm vùng thẻ liên tục > 0,5 s -> trượt (bỏ 0,6 s quanh mỗi lần đổi cảnh: thẻ đang trượt vào).
  G19 waiting   ô chờ trống: theo scene.json, ô giữ chỗ hiện trước nội dung > 0,3 s -> trượt: đầu dòng tiền nét đứt
                (flow.to chưa tới), ô kết quả "? ? ?" của bảng tính (không có morph), vế so sánh chưa hiện của split
                compare.
"""
import argparse
import json
import subprocess
import shutil
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
TOK = json.loads((ROOT / "remotion-app" / "src" / "design_tokens.json").read_text(encoding="utf-8"))
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FPS = 5
DARK_MAX_FRAC, DARK_MAX_SEC = 0.10, 0.5
TEXT_ONLY_MAX_SEC = 0.5
CENTRE_MAX_PX, CENTRE_MAX_SEC = 40, 0.5
WAIT_MAX_SEC = 0.3
PAPER = np.array([0xF5, 0xF1, 0xE8], np.int16)
GRAPHIC = {"image", "flow", "invoice", "calc", "cta", "bars", "bar_threshold", "stat", "bigstat", "steps", "beforeafter",
           "strike", "boxes", "progress"}


def zone_frames(mp4: Path) -> np.ndarray:
    z = TOK["zone"]
    x, y, w, h = z["left"], z["top"], 1080 - z["left"] - z["right"], z["height"]
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(mp4), "-vf", f"fps={FPS},crop={w}:{h}:{x}:{y}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "pipe:1"], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def runs(flags: list[bool], min_len: int) -> list[tuple[float, float]]:
    out, s = [], None
    for i, f in enumerate(flags + [False]):
        if f and s is None:
            s = i
        elif not f and s is not None:
            if i - s > min_len:
                out.append((round(s / FPS, 1), round(i / FPS, 1)))
            s = None
    return out


def g16_dark(fr: np.ndarray) -> dict:
    fracs = []
    for f in fr:
        g = f.astype(np.float32).mean(2)
        m = ndimage.uniform_filter(g, 9)
        sd = np.sqrt(np.maximum(ndimage.uniform_filter(g * g, 9) - m * m, 0))
        fracs.append(float(((g < 70) & (sd < 12)).mean()))
    bad = runs([x > DARK_MAX_FRAC for x in fracs], int(DARK_MAX_SEC * FPS))
    return {"pass": not bad, "max_frac": round(max(fracs), 3), "limit": DARK_MAX_FRAC, "runs": bad}


def card_bands(f: np.ndarray) -> list[tuple[int, int]]:
    """white card boxes stacked in the zone: rows mostly near-white, grouped (paper rows separate the cards)"""
    white = (f >= 248).all(2)
    rows = white.mean(1) > 0.35
    out, s = [], None
    for y, r in enumerate(list(rows) + [False]):
        if r and s is None:
            s = y
        elif not r and s is not None:
            if y - s > 120:  # a card, not the title strip of a split side
                out.append((s, y))
            s = None
    return out


def g18_centre(fr: np.ndarray, scene: dict) -> dict:
    """content of each white card (not the numbered header, which is left-aligned by design) centred in its card"""
    changes = [b["start"] for b in scene["beats"]]
    offs = []
    for i, f in enumerate(fr):
        t = i / FPS
        b = next((x for x in scene["beats"] if x["start"] <= t < x["end"]), None)
        if b is None or any(c - 0.1 <= t <= c + 0.6 for c in changes):
            offs.append(0.0)
            continue
        bands = card_bands(f)
        if bands and b["cards"] and b["cards"][0]["type"] == "header":
            bands = bands[1:]
        worst = 0.0
        for y0, y1 in bands:
            box = f[y0:y1].astype(np.int16)
            wcols = np.where((box >= 248).all(2).mean(0) > 0.3)[0]
            if len(wcols) < 20:
                continue
            ink = (np.abs(box - 255).max(2) > 60)
            ink[:, :wcols[0] + 8] = False
            ink[:, wcols[-1] - 8:] = False
            cols = np.where(ink.sum(0) > 4)[0]
            if len(cols) < 20:
                continue
            off = (cols[0] + cols[-1]) / 2 - (wcols[0] + wcols[-1]) / 2
            worst = max(worst, abs(float(off)), key=abs)
        offs.append(worst)
    bad = runs([abs(o) > CENTRE_MAX_PX for o in offs], int(CENTRE_MAX_SEC * FPS))
    return {"pass": not bad, "max_offset_px": round(max(map(abs, offs)), 1), "limit_px": CENTRE_MAX_PX, "runs": bad}


def shows_graphic(c: dict, t: float) -> bool:
    if c["t"] > t:
        return False
    if c["type"] in GRAPHIC:
        return True
    if c["type"] in ("logos", "icons"):
        return any(it["t"] <= t for it in c.get("items", []))
    if c["type"] == "split":
        return any(isinstance(c.get(s), dict) and (c[s].get("image") or c[s].get("icon") or c[s].get("logo"))
                   and c[s].get("t", c["t"]) <= t for s in ("left", "mid", "right"))
    if c["type"] == "header":
        return False
    return bool(c.get("image"))


def g17_text_only(scene: dict) -> dict:
    end = scene.get("lastSpeechEnd", scene["durationSec"]) + 1.2
    bad, step = [], 0.05
    for b in scene["beats"]:
        t, s = b["start"], None
        while t < min(b["end"], end):
            only_text = not any(shows_graphic(c, t) for c in b["cards"])
            if only_text and s is None:
                s = t
            if (not only_text or t + step >= min(b["end"], end)) and s is not None:
                if t - s > TEXT_ONLY_MAX_SEC:
                    bad.append({"beat": b["id"], "from": round(s, 2), "to": round(t, 2), "sentence": b["caption"]["text"]})
                s = None
            t += step
    return {"pass": not bad, "limit_sec": TEXT_ONLY_MAX_SEC, "spans": bad}


def g19_waiting(scene: dict) -> dict:
    bad, seen = [], set()
    for b in scene["beats"]:
        for c in b["cards"]:
            if c["key"] in seen:
                continue
            seen.add(c["key"])
            waits = []
            if c["type"] == "flow" and isinstance(c.get("to"), dict):
                waits.append(("flow.to nét đứt", c["to"].get("t", c["t"]) - c["t"]))
            if c["type"] == "calc" and not c.get("morphIn") and c.get("resultT") is not None:
                waits.append(("calc '? ? ?'", c["resultT"] - c["t"]))
            if c["type"] == "split" and c.get("compare"):
                for s in ("left", "right"):
                    waits.append((f"split.{s} trống", c[s].get("t", c["t"]) - c["t"]))
            for what, w in waits:
                if w > WAIT_MAX_SEC:
                    bad.append({"card": c["key"], "beat": b["id"], "what": what, "wait_sec": round(w, 2)})
    return {"pass": not bad, "limit_sec": WAIT_MAX_SEC, "slots": bad}


def run(mp4: Path, scene: dict) -> dict:
    fr = zone_frames(mp4)
    return {"G16_dark_background": g16_dark(fr), "G17_text_only_frame": g17_text_only(scene),
            "G18_off_centre": g18_centre(fr, scene), "G19_waiting_slot": g19_waiting(scene)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    ap.add_argument("--scene", default=str(ROOT / "remotion-app" / "src" / "active_episode" / "scene.json"))
    a = ap.parse_args()
    res = run(Path(a.mp4), json.loads(Path(a.scene).read_text(encoding="utf-8")))
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if all(g["pass"] for g in res.values()) else 1)

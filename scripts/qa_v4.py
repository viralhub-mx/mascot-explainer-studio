#!/usr/bin/env python3
"""
qa_v4.py — 4 cổng bố cục v4 (Sếp 18/12/2026, tnt01 v4: "căn giữa; không nền đen phủ kín; không khung chỉ có chữ;
không ô chờ trống"). Gọi từ run_qa.py; chạy riêng:  python scripts/qa_v4.py <mp4> --scene <scene.json>

  G16 dark      nền tối phủ rộng: mỗi khung (5 khung/s) trong vùng thẻ, phần điểm ảnh TỐI và PHẲNG (độ sáng < 70,
                lệch chuẩn cục bộ thấp — không tính ảnh chụp có bóng tối) > 10 % vùng thẻ liên tục > 0,5 s -> trượt.
  G17 text-only khung chỉ có chữ: theo scene.json, khoảng thời gian vùng thẻ chỉ có thẻ chữ (tiêu đề, nhãn, chữ bật,
                thẻ logo/icon chưa có mục nào hiện) mà không có hình (ảnh, logo, icon, dòng tiền, hoá đơn, bảng tính,
                CTA…) > 0,5 s -> trượt (chừa 1,2 s cuối video sau câu chót).
  G18 centre    lệch tâm: mỗi khung, mỗi khối nội dung (điểm ảnh khác hẳn màu giấy, tách nhau bởi >= 26 dòng trống, bỏ
                tiêu đề phần) có tâm ngang lệch > 40 px khỏi tâm vùng thẻ liên tục > 0,5 s -> trượt (bỏ 0,6 s quanh mỗi
                lần đổi cảnh). v4.2: không phụ thuộc màu hộp (cardTheme) và nền giấy trôi; báo thêm (cảnh báo) khối nội
                dung lệch dọc > 120 px. Khối rộng được lệch tới 12 % bề rộng của nó (nhãn 2 nút dài ngắn khác nhau).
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
           "strike", "boxes", "progress", "hienThi", "khungCuoi"}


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


INK_DIFF = 60      # a pixel far from the paper colour: text, accent/dark fills, borders, photos (grid lines ~15, card
                   # fills of every cardTheme <= 25: neither counts, so the measure does not depend on the box colour
                   # or on the drifting paper grid)
EDGE_PX = 12       # left/right zone edge strips (card side borders) are not content
GAP_ROWS = 44      # >= 44 empty rows separate two cards (card padding ~24 + zone gap 16 + next padding ~22); inside a card gaps are smaller
V_CENTRE_WARN_PX = 120


def ink_groups(f: np.ndarray) -> tuple[np.ndarray, list[tuple[int, int]]]:
    ink = np.abs(f.astype(np.int16) - PAPER).max(2) > INK_DIFF
    ink[:, :EDGE_PX] = False
    ink[:, -EDGE_PX:] = False
    rows = ink.sum(1) > 3
    out, s, gap = [], None, 0
    for y, r in enumerate(list(rows) + [False] * (GAP_ROWS + 1)):
        if r:
            if s is None:
                s = y
            gap = 0
            last = y
        elif s is not None:
            gap += 1
            if gap >= GAP_ROWS:
                out.append((s, last + 1))
                s, gap = None, 0
    return ink, out


def g18_centre(fr: np.ndarray, scene: dict) -> dict:
    """v4.2 (19/12/2026): content centred in the card zone. Every card spans the zone width (invoice: centred 86 %),
    so a card's horizontal centre IS the zone centre: per content group (rows of ink separated by >= GAP_ROWS empty
    rows), the ink's horizontal centre must sit within CENTRE_MAX_PX of the zone centre. The numbered header (first
    group when the beat opens with a header) is left-aligned by design and skipped. Theme- and background-agnostic
    (ink = far from the paper colour). Also reports (warning only) how far the content block below the header sits
    from the vertical centre of the space left for it ("đặt cao chờ pill")."""
    changes = [b["start"] for b in scene["beats"]]
    offs, voffs = [], []
    for i, f in enumerate(fr):
        t = i / FPS
        b = next((x for x in scene["beats"] if x["start"] <= t < x["end"]), None)
        if b is None or any(c - 0.1 <= t <= c + 0.6 for c in changes):
            offs.append(0.0)
            voffs.append(0.0)
            continue
        ink, groups = ink_groups(f)
        top = 0
        if groups and b["cards"] and b["cards"][0]["type"] == "header":
            top = groups[0][1]
            groups = groups[1:]
        W = f.shape[1]
        worst = 0.0
        for y0, y1 in groups:
            cols = np.where(ink[y0:y1].sum(0) > 2)[0]
            if len(cols) < 20 or y1 - y0 < 24:
                continue
            off = (cols[0] + cols[-1]) / 2 - W / 2
            # a wide row (labels of two nodes of different length) may sit a little off; a narrow block (one pill,
            # 2 of 3 boxes) must be centred: excess over max(40 px, 12 % of the block width) counts
            lim = max(CENTRE_MAX_PX, 0.12 * (cols[-1] - cols[0]))
            if abs(off) > lim:
                worst = max(worst, float(off), key=abs)
        offs.append(worst)
        if groups:
            vy = (groups[0][0] + groups[-1][1]) / 2 - (top + f.shape[0]) / 2
            voffs.append(float(vy))
        else:
            voffs.append(0.0)
    bad = runs([abs(o) > 0 for o in offs], int(CENTRE_MAX_SEC * FPS))
    vwarn = runs([abs(o) > V_CENTRE_WARN_PX for o in voffs], int(CENTRE_MAX_SEC * FPS))
    return {"pass": not bad, "max_offset_px": round(max(map(abs, offs)), 1), "limit_px": CENTRE_MAX_PX, "runs": bad,
            "vertical_warn_runs": vwarn, "max_vertical_offset_px": round(max(map(abs, voffs)), 1) if voffs else 0.0}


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
    import active
    ap.add_argument("--scene", default=str(active.src_dir() / "scene.json"), help="mặc định: thư mục riêng của tập VH_ACTIVE_EP")
    a = ap.parse_args()
    res = run(Path(a.mp4), json.loads(Path(a.scene).read_text(encoding="utf-8")))
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if all(g["pass"] for g in res.values()) else 1)

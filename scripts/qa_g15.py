#!/usr/bin/env python3
"""
qa_g15.py — G15 "số trên màn hình luôn đúng" (cổng chặn 7), bản v4.1 (18/12/2026, hết báo nhầm).

Luật (Sếp duyệt đề xuất KTE mục A/E): chỉ đọc số khi số ĐỨNG YÊN. Một số đang chạy hiệu ứng (lăn, đếm, morph,
trượt vào, mặt nạ chuyển cảnh) thay đổi từng khung nên không được đọc; một số SAI mà đứng yên trên màn hình (ví dụ
số lăn dừng ở "8 305", thẻ in nhầm "7.300đ") thì bị bắt.

Cách làm
  1. Khung lấy mẫu: 15 khung/s trong 1,5 s đầu sau mỗi lúc một số xuất hiện (t của thẻ / mục, newT, resultT, amountT…)
     + 1 khung gần cuối mỗi câu có số. Vùng thẻ (design_tokens.zone), OCR Apple Vision (scripts/ocr_vision.swift).
  2. Mỗi dòng OCR chứa số chỉ được chấm khi vùng điểm ảnh của dòng gần như không đổi so với khung −2 và +2 (±67 ms):
     sai khác trung bình < STILL_DIFF mức xám. Đang đổi = đang chạy hiệu ứng -> bỏ qua.
  3. Bỏ qua (không phải số do thẻ vẽ):
       - chữ nằm trên ẢNH CHỤP (bản đồ, quả địa cầu, con dấu, nhãn hàng trong ảnh…): viền quanh dòng chữ có kết cấu ảnh
         (tỉ lệ điểm có độ dốc mạnh >= PHOTO_EDGE_FRAC) — thẻ giao diện là mảng màu phẳng;
       - ký hiệu trên đồng xu (thẻ flow, coinSymbol "đ"/"$" đọc thành "0"/"d"): dòng chỉ có 1 ký tự;
       - mã vạch: dãy 8–14 chữ số liền không dấu ngăn;
       - ô chờ nét đứt / ký hiệu ₫ đọc thành '0000' (số chỉ toàn chữ 0); ô '? ? ?' đọc thành '3??';
       - dòng OCR độ tin < MIN_CONF (đoán từ kết cấu, không phải chữ);
       - số tiêu đề phần (header "num": 01, 02…) của mọi phần trong tập;
       - dòng bị mép vùng thẻ cắt (thẻ đang trượt vào).
  4. Số còn lại phải là số do thẻ của câu đó (hoặc câu liền kề, lệch 1 khung) vẽ; còn lại = SAI -> FAIL, khung bằng
     chứng chép vào qc/g15_bad_frames/.

CLI (thử riêng):  python scripts/qa_g15.py <mp4> [--scene remotion-app/src/active_episode/scene.json] [--qc DIR]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
FPS = 30
STEP = 2            # 15 sampled frames / s
WINDOW = 1.5        # s after a number appears
STILL_D = 2         # neighbour frames compared (±2 = ±67 ms)
STILL_DIFF = 2.5    # mean |grey diff| over the line box: below = the line is not moving
PHOTO_EDGE_FRAC = 0.20  # ring 24 px around the line: map/stamp/box-label text 0.24-0.39, UI cards <= 0.15
PHOTO_PAD = 24
SAME_DIFF = 0.35    # mean |grey diff| (half-res) under which a frame is the same picture as the last OCR'd one
INK_CLIP = 200      # grey clipped at 200 before that diff: the drifting ruled-paper grid / glow (all > 200) never counts
MIN_CONF = 0.4      # Vision gives 0.3 to texture guesses (box icons in a photo read '190'); card text reads 0.5-1.0
OCR_BIN = vh_paths.cache_dir() / "bin" / "ocr_vision"
CONFUSABLE = str.maketrans({"З": "3", "з": "3", "О": "0", "о": "0", "O": "0"})
TIME_KEYS = ("newT", "afterT", "resultT", "amountT", "totalT", "vsT")


def _ocr_bin() -> Path:
    src = ROOT / "scripts" / "ocr_vision.swift"
    if not OCR_BIN.exists() or OCR_BIN.stat().st_mtime < src.stat().st_mtime:
        OCR_BIN.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["swiftc", "-O", str(src), "-o", str(OCR_BIN)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return OCR_BIN


def num_tokens(text: str) -> list[str]:
    """numbers in one OCR line; look-alike letters mapped ONLY inside a digit run (З.000đ -> 3.000); a number starts at
    a word start (never glued to a letter/symbol: the Meta logo read '∞0')"""
    from qa_extra import norm_num
    out = []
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


def number_starts(scene: dict) -> list[float]:
    from qa_extra import NUM_RE, drawn_strings
    starts = set()
    for b in scene["beats"]:
        for c in b["cards"]:
            if any(NUM_RE.search(s) for _, s in drawn_strings(c)):
                starts.add(round(c["t"], 3))
            for k in TIME_KEYS:
                if c.get(k) is not None:
                    starts.add(round(c[k], 3))
            subs = list(c.get("items", [])) + [c.get(sd) for sd in ("left", "mid", "right", "from", "to") if isinstance(c.get(sd), dict)]
            for it in subs:
                if isinstance(it, dict) and it.get("t") is not None and any(NUM_RE.search(s) for _, s in drawn_strings(it)):
                    starts.add(round(it["t"], 3))
    return sorted(starts)


def sample_frames(scene: dict) -> list[int]:
    dur = scene["durationSec"]
    idx = set()
    for t in number_starts(scene):
        f0 = int(round(t * FPS))
        idx |= {f0 + k for k in range(0, int(WINDOW * FPS), STEP)}
        b = next((x for x in scene["beats"] if x["start"] <= t < x["end"]), None)
        if b is not None:
            idx.add(int((b["end"] - 0.15) * FPS))
    last = int(dur * FPS) - 1 - STILL_D
    return sorted(i for i in idx if STILL_D <= i <= last)


def grab(mp4: Path, f0: int, n: int, crop) -> np.ndarray:
    from qa_v38 import frames
    return frames(mp4, f0 / FPS, n / FPS, FPS, crop)[:n]


def is_photo_text(rgb: np.ndarray, box_px) -> bool:
    """the ring around the text line has photo texture (many strong gradients), not a flat UI colour"""
    x0, y0, x1, y1 = box_px
    H, W = rgb.shape[:2]
    pad = PHOTO_PAD
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    g = rgb[Y0:Y1, X0:X1].astype(np.float32).mean(2)
    if g.shape[0] < 3 or g.shape[1] < 3:
        return False
    gx = np.abs(np.diff(g, axis=1))[:-1, :]
    gy = np.abs(np.diff(g, axis=0))[:, :-1]
    edge = (gx + gy) > 14
    ring = np.ones_like(edge)
    ring[max(0, y0 - Y0 - 2):y1 - Y0 + 2, max(0, x0 - X0 - 2):x1 - X0 + 2] = False
    if ring.sum() < 50:
        return False
    return float(edge[ring].mean()) >= PHOTO_EDGE_FRAC


def allowed_for(scene: dict, t: float) -> set[str]:
    from qa_extra import NUM_RE, drawn_strings, norm_num
    near = [x for x in scene["beats"] if x["start"] - 1.5 / FPS <= t < x["end"] + 1.5 / FPS]
    b = next((x for x in scene["beats"] if x["start"] <= t < x["end"]), scene["beats"][-1])
    if b.get("enter") and t < b["enter"].get("t", b["start"]) + 0.8:
        near += [x for x in scene["beats"] if x["end"] <= b["start"] + 1e-6][-1:]  # old scene still drawn under a transition
    return {norm_num(m) for x in near for c in x["cards"] for _, s in drawn_strings(c) for m in NUM_RE.findall(s)}


def so_trong_anh(o) -> list:
    if isinstance(o, dict):
        return list(o.get("soTrongAnh") or []) + [n for v in o.values() for n in so_trong_anh(v)]
    return [n for v in o for n in so_trong_anh(v)] if isinstance(o, list) else []


def g15_number_frames(mp4: Path, scene: dict, qc: Path, keep_evidence: bool = True) -> dict:
    from qa_extra import norm_num
    tokz = json.loads((ROOT / "remotion-app" / "src" / "design_tokens.json").read_text(encoding="utf-8"))["zone"]
    crop = (tokz["left"], tokz["top"], 1080 - tokz["left"] - tokz["right"], tokz["height"])
    header_nums = {norm_num(str(c["num"])) for b in scene["beats"] for c in b["cards"] if c.get("type") == "header" and c.get("num")}
    idx = sample_frames(scene)
    if not idx:
        return {"pass": True, "frames": 0, "detail": "no number on screen"}
    # contiguous runs including the ±STILL_D neighbours -> one ffmpeg call each
    need = sorted({i + d for i in idx for d in (-STILL_D, 0, STILL_D)})
    runs, cur = [], []
    for i in need:
        if cur and i > cur[-1] + 1:
            runs.append(cur)
            cur = []
        cur.append(i)
    runs.append(cur)
    qc.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="g15_", dir=str(qc)))
    grey: dict[int, np.ndarray] = {}
    files: dict[int, Path] = {}
    want = set(idx)
    # v4.2 (cổng nhanh): a sampled frame whose card zone is pixel-identical (mean |diff| < SAME_DIFF) to the last frame
    # sent to OCR reuses that frame's OCR — a still card is read once, not 15 times a second; OCR runs in parallel
    rep_of: dict[int, int] = {}

    def same(g1, g2) -> bool:
        return float(np.abs(np.minimum(g1[::2, ::2], INK_CLIP) - np.minimum(g2[::2, ::2], INK_CLIP)).mean()) < SAME_DIFF

    def grab_span(span):
        """frames f0..f1 decoded ONCE, streamed (one seek per span, not one per short run: each seek re-decoded from
        the key frame — 130 s of ffmpeg CPU for one episode); keeps only the needed frames"""
        from qa_v38 import FFMPEG
        f0, f1 = span
        x, y, w, h = (v - v % 2 for v in crop)
        cmd = [FFMPEG, "-v", "error", "-ss", f"{f0 / FPS:.3f}", "-t", f"{(f1 - f0 + 1) / FPS:.3f}", "-i", str(mp4), "-vf",
               f"fps={FPS},crop={w}:{h}:{x}:{y}", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]
        pr = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        n, g_out, f_out, i = w * h * 3, {}, {}, f0
        while i <= f1:
            buf = pr.stdout.read(n)
            if len(buf) < n:
                break
            if i in need:
                f = np.frombuffer(buf, np.uint8).reshape(h, w, 3)
                g_out[i] = f.astype(np.float32).mean(2)
                if i in want:
                    p = tmp / f"f{i:05d}.bmp"  # uncompressed: PNG encoding was ~10 s; only the OCR'd ones are read
                    Image.fromarray(f).save(p)
                    f_out[i] = p
            i += 1
        pr.stdout.close()
        pr.wait()
        return g_out, f_out
    # need -> a few long spans (split at big gaps, then into <= 8 pieces for parallel decoding)
    spans = []
    for r in runs:
        if spans and r[0] - spans[-1][1] <= 2 * FPS:
            spans[-1][1] = r[-1]
        else:
            spans.append([r[0], r[-1]])
    total = sum(b - a + 1 for a, b in spans)
    piece = max(60, total // 8 + 1)
    cut = []
    for a, b in spans:
        while b - a + 1 > piece:
            cut.append((a, a + piece - 1))
            a += piece
        cut.append((a, b))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=8) as ex:
        for g_out, f_out in ex.map(grab_span, cut):
            grey.update(g_out)
            files.update(f_out)
    last = None
    for i in sorted(files):
        if last is not None and same(grey[i], grey[last]):
            rep_of[i], files[i] = last, files[last]  # same picture as the last OCR'd frame: reuse its OCR
        else:
            rep_of[i] = last = i
    binp = str(_ocr_bin())
    order = sorted(files)
    reps = sorted({rep_of[i] for i in order})
    ocr: dict[str, list] = {}

    def ocr_chunk(chunk):
        return subprocess.run([binp, *[str(files[i]) for i in chunk]], stdout=subprocess.PIPE, text=True, check=True).stdout
    n_par = 8
    chunks = [reps[k::n_par] for k in range(n_par) if reps[k::n_par]]
    with ThreadPoolExecutor(max_workers=n_par) as ex:
        for res in ex.map(ocr_chunk, chunks):
            for x in res.splitlines():
                if x.strip():
                    o = json.loads(x)
                    ocr[o["file"]] = o["lines"]
    bad, stats = [], {"lines_with_numbers": 0, "moving": 0, "photo": 0, "coin": 0, "barcode": 0, "edge": 0, "header": 0, "checked": 0}
    for i in order:
        p = files[i]
        t = i / FPS
        allowed = allowed_for(scene, t)
        # khuôn v5: số in sẵn trong ảnh chụp (mặt máy tính, tờ tiền), khai ở ô ảnh "soTrongAnh": ["12"]
        trong_anh = {norm_num(str(n)) for b in scene["beats"] if b["start"] <= t < b["end"] for c in b["cards"] for n in so_trong_anh(c)}
        g = grey[i]
        H, W = g.shape
        rgb = None
        for ln in ocr.get(str(p), []):
            toks = num_tokens(ln["text"])
            if not toks:
                continue
            stats["lines_with_numbers"] += 1
            x, y, w, h = ln["box"]
            if x < 0.004 or x + w > 0.996 or y < 0.004 or y + h > 0.996:
                stats["edge"] += 1
                continue
            x0, x1 = max(0, int(x * W) - 3), min(W, int((x + w) * W) + 3)
            y0, y1 = max(0, int((1 - y - h) * H) - 3), min(H, int((1 - y) * H) + 3)
            if x1 <= x0 or y1 <= y0:
                continue
            moving = False
            for d in (-STILL_D, STILL_D):
                n = grey.get(i + d)
                if n is None or float(np.abs(g[y0:y1, x0:x1] - n[y0:y1, x0:x1]).mean()) >= STILL_DIFF:
                    moving = True
                    break
            if moving:
                stats["moving"] += 1
                continue
            text = ln["text"].strip()
            if ln.get("conf", 1.0) < MIN_CONF:
                stats["low_conf"] = stats.get("low_conf", 0) + 1
                continue
            if len(re.sub(r"\s", "", text)) <= 1:
                stats["coin"] += 1
                continue
            unknown = [n for n in toks if n not in allowed and n not in trong_anh]
            if not unknown:
                stats["checked"] += 1
                continue
            if rgb is None:
                rgb = np.asarray(Image.open(p).convert("RGB"))
            if is_photo_text(rgb, (x0, y0, x1, y1)):
                stats["photo"] += 1
                continue
            stats["checked"] += 1
            for n in unknown:
                if re.fullmatch(r"0+", n):
                    stats["zeros"] = stats.get("zeros", 0) + 1
                    continue
                if "?" in text and re.fullmatch(r"[\d?\s]+", text):  # '? ? ?' placeholder read '3??'
                    stats["placeholder"] = stats.get("placeholder", 0) + 1
                    continue
                if re.fullmatch(r"\d{8,14}", n):
                    stats["barcode"] += 1
                    continue
                if n in header_nums and re.match(r"^\s*0?\d\b", text):
                    stats["header"] += 1
                    continue
                # OCR artefacts on a STILL line: "3.000đ" read "3.0000" (đ as 0)
                if len(n) > 1 and norm_num(n[:-1]) in allowed and not re.search(r"[đĐ]", text):
                    continue
                bad.append({"t": round(t, 3), "read": ln["text"], "number": n, "frame": p.name,
                            "beat": next((b["id"] for b in scene["beats"] if b["start"] <= t < b["end"]), "")})
    keep = {x["frame"] for x in bad}
    ev = qc / "g15_bad_frames"
    if keep and keep_evidence:
        ev.mkdir(exist_ok=True)
        for p in files.values():
            if p.name in keep:
                shutil.copy2(p, ev / p.name)
        # older runs' frames may sit in the same folder: this list names the frames of THIS run
        (ev / "_this_run.json").write_text(json.dumps(sorted(keep)), encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    return {"pass": not bad, "frames": len(files), "ocr_frames": len(reps), "numbers_windows": len(number_starts(scene)), "stats": stats,
            "bad": bad[:40], "n_bad": len(bad), **({"evidence": str(ev)} if keep and keep_evidence else {})}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    import active
    ap.add_argument("--scene", default=str(active.src_dir() / "scene.json"), help="mặc định: thư mục riêng của tập VH_ACTIVE_EP")
    ap.add_argument("--qc", default="")
    a = ap.parse_args()
    mp4 = Path(a.mp4).resolve()
    scene = json.loads(Path(a.scene).read_text(encoding="utf-8"))
    qc = Path(a.qc) if a.qc else mp4.parent / "qc"
    r = g15_number_frames(mp4, scene, qc)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    main()

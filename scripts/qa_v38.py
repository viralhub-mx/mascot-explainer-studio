#!/usr/bin/env python3
"""
qa_v38.py — checks added in the v3.8 tool round (upstream repo checks + Sếp's v3.8 QA list), used by run_qa.py.

  chop_open_runs   lipsync post-process: the beak sprite is only open/closed, so consecutive open Rhubarb shapes
                   (C,D,E,F,H) look like ONE stuck-open beak. Long open runs get short closed blips.
  G5b lipsync      flap rate >= 2.0 open/close changes per second of speech (upstream check) AND no open run
                   longer than 0.28 s (Sếp v3.8 "mỏ đơ mở > 0,28 s").                                   BLOCKS
  G5c pose         'curious' ("?") only on a sentence that is a question (AGENTS.md rule; upstream warned).  BLOCKS
  G12 transitions  10+ frames/s around every scene change: no empty or see-through card-zone frame (round 4 had
                   an empty frame then a ~30 % ghost at 3.5/13.2/22.7/26.5/36.8 s).                    BLOCKS
  G13 tail audio   the end scene (after the last word) is not louder than the quiet gaps mid-video
                   (music only) by more than 2 dB (round 4: ~3-5 dB, single-pass loudnorm pumped the tail). BLOCKS
  G2d follow strip one line at 1080x1920 (measured: the accent-bordered strip is <= 100 px tall).       BLOCKS
  W  orphan words  caption whose last line is a lone short word (measured lines)                         WARNS
  W  duplicate img same image file used by cards of different scenes                                   WARNS
  sheet            qc_lipsync_strip_2s.jpg (8 frames over 2 s at 4 fps, beak close-up; upstream sheet)
"""
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
TOK = json.loads((APP / "src" / "design_tokens.json").read_text(encoding="utf-8"))
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
OPEN = {"C", "D", "E", "F", "H"}
MAX_OPEN_SEC = 0.28
MIN_FLAP_RATE = 2.0


# ---------------- lipsync ----------------
def chop_open_runs(cues: list[dict], max_open: float = 0.24, blip: float = 0.07) -> list[dict]:
    """Split every continuous open stretch longer than max_open with closed 'B' blips (2 frames) so the beak
    never stays open more than max_open. Returns a new cue list (same coverage, same start/end)."""
    out: list[dict] = []
    run: list[dict] = []

    def flush():
        if not run:
            return
        a, b = run[0]["start"], run[-1]["end"]
        if b - a <= max_open + 1e-6:
            out.extend(run)
        else:
            n = int(np.ceil((b - a + blip) / (max_open + blip)))
            seg = (b - a - (n - 1) * blip) / n
            t = a
            for k in range(n):
                e = t + seg
                # keep the original open shape that is active at the middle of this piece
                mid = (t + e) / 2
                val = next((c["value"] for c in run if c["start"] <= mid < c["end"]), run[0]["value"])
                out.append({"start": round(t, 3), "end": round(e, 3), "value": val})
                if k < n - 1:
                    out.append({"start": round(e, 3), "end": round(e + blip, 3), "value": "B"})
                t = e + blip
        run.clear()

    for c in cues:
        if c["value"] in OPEN:
            run.append(c)
        else:
            flush()
            out.append(c)
    flush()
    return out


def open_runs(cues: list[dict]) -> list[tuple[float, float]]:
    runs, cur = [], None
    for c in cues:
        if c["value"] in OPEN:
            cur = cur or [c["start"], c["end"]]
            cur[1] = c["end"]
        elif cur:
            runs.append(tuple(cur))
            cur = None
    if cur:
        runs.append(tuple(cur))
    return runs


def g5b_lipsync(cues: list[dict]) -> dict:
    speech = sum(c["end"] - c["start"] for c in cues if c["value"] not in ("X", "A"))
    flaps, prev = 0, False
    for c in cues:
        o = c["value"] in OPEN
        if o != prev:
            flaps += 1
            prev = o
    rate = round(flaps / max(speech, 1.0), 2)
    long_runs = [(round(a, 2), round(b - a, 2)) for a, b in open_runs(cues) if b - a > MAX_OPEN_SEC + 1e-6]
    return {"pass": rate >= MIN_FLAP_RATE and not long_runs, "flap_rate_per_s": rate, "min_rate": MIN_FLAP_RATE,
            "max_open_sec": MAX_OPEN_SEC, "longest_open_sec": round(max((b - a for a, b in open_runs(cues)), default=0), 2),
            "open_runs_too_long": long_runs[:10]}


def g5c_pose(scene: dict) -> dict:
    bad = [{"beat": b["id"], "text": b["caption"]["text"]} for b in scene["beats"]
           if b["caption"].get("pose") == "curious" and "?" not in b["caption"]["text"]]
    return {"pass": not bad, "curious_on_statement": bad}


def duplicate_images(scene: dict) -> list[dict]:
    """same image file in cards of DIFFERENT scenes (a card kept across sentences is not a duplicate)"""
    uses: dict[str, set] = {}
    scene_no = -1
    for b in scene["beats"]:
        if b.get("enter"):
            scene_no += 1
        for c in b["cards"]:
            imgs = [c.get("image")] + [c.get(s, {}).get("image") for s in ("left", "mid", "right", "before", "after")]
            for im in imgs:
                if im and im.get("src"):
                    uses.setdefault(im["src"], set()).add(scene_no)
    return [{"src": k, "scenes": sorted(v)} for k, v in uses.items() if len(v) > 1]


def lipsync_strip(mp4: Path, out: Path, start: float = 5.0) -> Path:
    M = TOK["mascot"]
    y = M["top"] + 40
    subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", str(start), "-t", "2.0", "-i", str(mp4), "-vf",
                    f"fps=4,crop=420:420:330:{y},tile=4x2", "-frames:v", "1", "-q:v", "2", str(out)], check=True)
    return out


# ---------------- frames ----------------
def frames(mp4: Path, t0: float, dur: float, fps: int, crop: tuple[int, int, int, int]) -> np.ndarray:
    """(n, h, w, 3) uint8 frames from t0 for dur seconds at fps, cropped (x, y, w, h)."""
    x, y, w, h = (v - v % 2 for v in crop)  # yuv420 crops snap to even sizes
    raw = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{max(0, t0):.3f}", "-t", f"{dur:.3f}", "-i", str(mp4), "-vf",
                          f"fps={fps},crop={w}:{h}:{x}:{y}", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"],
                         stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def strong_px(f: np.ndarray, bg: np.ndarray) -> int:
    """pixels clearly drawn (far from the paper colour): dark text, photos, accent fills. A see-through card has none."""
    return int((np.abs(f.astype(np.int16) - bg).max(2) > 110).sum())


def g12_transitions(mp4: Path, scene: dict, qc: Path) -> dict:
    """Every scene change: frames at 30 fps from 0.1 s before to 0.4 s after. Each frame from the change on must
    show the new scene opaque: strong pixels >= 20 % of the settled frame (0.7 s later). An empty or faded frame has
    (almost) none (round 4: 0-5 %); an opaque card popping in at 92 % scale keeps ~85 % of its pixels. Sheet: qc/qc_transitions.jpg (10 fps rows)."""
    z = TOK["zone"]
    crop = (z["left"], z["top"], 1080 - z["left"] - z["right"], z["height"])
    bg = np.array([0xF5, 0xF1, 0xE8], np.int16)
    starts = [b["enter"]["t"] for b in scene["beats"] if b.get("enter") and b["enter"]["t"] > 0.05]

    def one(t):
        fr = frames(mp4, t - 0.1, 0.5, 30, crop)
        settled = frames(mp4, t + 0.7, 0.04, 30, crop)
        ref = strong_px(settled[0], bg) if len(settled) else 0
        rows, bad = [], []
        for k, f in enumerate(fr):
            ts = round(t - 0.1 + k / 30, 3)
            n = strong_px(f, bg)
            rows.append((ts, n))
            if ts >= t + 1 / 60 and n < 0.2 * ref:
                bad.append({"t": ts, "strong_px": n, "settled_px": ref})
        return {"t": t, "frames": rows, "bad": bad}
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(one, starts))
    # sheet: per transition one row of 5 frames at 10 fps (t-0.1 .. t+0.3)
    try:
        from PIL import Image, ImageDraw
        tiles = []
        for r in res:
            fr = frames(mp4, r["t"] - 0.1, 0.5, 10, crop)
            tiles.append((r["t"], [Image.fromarray(f).resize((crop[2] // 5, crop[3] // 5)) for f in fr[:5]]))
        if tiles:
            tw, th = tiles[0][1][0].size
            sheet = Image.new("RGB", (5 * tw + 70, len(tiles) * (th + 4)), (255, 255, 255))
            d = ImageDraw.Draw(sheet)
            for i, (t, ims) in enumerate(tiles):
                d.text((4, i * (th + 4) + th // 2), f"{t:.2f}s", fill=(0, 0, 0))
                for j, im in enumerate(ims):
                    sheet.paste(im, (70 + j * tw, i * (th + 4)))
            sheet.save(qc / "qc_transitions.jpg", quality=88)
    except Exception as e:  # the sheet is for people; the gate result stands without it
        print(f"[QA] transition sheet skipped: {e}")
    bad = [b for r in res for b in r["bad"]]
    return {"pass": not bad, "scene_changes": len(starts), "frames_checked": sum(len(r["frames"]) for r in res),
            "bad_frames": bad[:12], "sheet": str(qc / "qc_transitions.jpg")}


# ---------------- audio ----------------
_AUD: dict[str, float] = {}


def sfx_audible_sec(rel: str) -> float:
    """seconds until a sound file falls 40 dB under its peak for good"""
    if rel not in _AUD:
        sr = 24000
        a = np.abs(np.frombuffer(subprocess.run([FFMPEG, "-v", "error", "-i", str(APP / "public" / rel), "-ac", "1", "-ar",
                                                 str(sr), "-f", "f32le", "pipe:1"], stdout=subprocess.PIPE, check=True).stdout,
                                 np.float32))
        loud = np.where(a > a.max() * 0.01)[0] if a.size else np.array([0])
        _AUD[rel] = float(loud[-1]) / sr if loud.size else 0.0
    return _AUD[rel]


def g13_tail_audio(mp4: Path, scene: dict, max_db: float = 2.0) -> dict:
    """End scene vs the quiet gaps mid-video, both as the MEDIAN of 100 ms window levels (short clicks do not move a
    median). Gap windows start 0.25 s after a word's end (Whisper word ends come early; the voice still rings) and
    stop 0.05 s before the next word, and no sound effect may still be ringing there -> music alone. Tail windows:
    from 0.3 s after the last word to the end. Round 4 (single-pass loudnorm) pumped the music up in the tail."""
    sr = 24000
    a = np.frombuffer(subprocess.run([FFMPEG, "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", str(sr), "-f", "f32le",
                                      "pipe:1"], stdout=subprocess.PIPE, check=True).stdout, np.float32)
    db = lambda x: float(10 * np.log10(np.mean(x.astype(np.float64) ** 2) + 1e-12))
    win = lambda s, e: [db(a[int(t * sr):int((t + 0.1) * sr)]) for t in np.arange(s, e - 0.1 + 1e-6, 0.1)]
    words = [w for b in scene["beats"] for w in b["caption"]["words"]]
    ring = [(c["t"], c["t"] + sfx_audible_sec(c["file"])) for c in scene["sfx"]]
    gap_w = []
    for w0, w1 in zip(words, words[1:]):
        s, e = w0["end"] + 0.25, w1["start"] - 0.05
        if e - s >= 0.1:
            for t in np.arange(s, e - 0.1 + 1e-6, 0.1):
                if not any(r0 < t + 0.1 and t < r1 for r0, r1 in ring):
                    gap_w.append(db(a[int(t * sr):int((t + 0.1) * sr)]))
    tail_w = win(words[-1]["end"] + 0.3, len(a) / sr)
    if len(gap_w) < 3 or not tail_w:
        return {"pass": True, "detail": f"not enough quiet windows to compare ({len(gap_w)})"}
    ref, tail = float(np.median(gap_w)), float(np.median(tail_w))
    return {"pass": tail - ref <= max_db, "tail_db": round(tail, 1), "quiet_gap_db": round(ref, 1),
            "tail_minus_gap_db": round(tail - ref, 1), "max_db": max_db, "gap_windows": len(gap_w), "tail_windows": len(tail_w)}


# ---------------- text layout ----------------
def g2d_follow_strip(mp4: Path, scene: dict) -> dict:
    """The follow strip (white pill with an accent border) must be ONE text line: its height <= 100 px
    (one 30 px line + padding ~= 76 px; two lines ~= 116 px). Measured on the frame 0.6 s after it appears."""
    cta = next((c for b in scene["beats"] for c in b["cards"] if c["type"] == "cta" and c.get("follow", True) is not False
                and c.get("followT") is not None), None)
    if not cta:
        return {"pass": True, "detail": "no follow strip"}
    t = min(cta["followT"] + 0.6, scene["durationSec"] - 0.1)
    z = TOK["zone"]
    f = frames(mp4, t, 0.04, 30, (0, z["top"], 1080, z["height"]))[0].astype(np.int16)
    acc = np.array([0xCC, 0x6B, 0x49], np.int16)
    m = (np.abs(f - acc).max(2) < 40)
    rows = np.where(m.sum(1) > 300)[0]  # the top/bottom border lines run across the strip
    if rows.size < 2:
        return {"pass": False, "detail": "follow strip border not found on the frame", "t": t}
    # the strip is the LAST group of accent border rows in the card zone
    groups = np.split(rows, np.where(np.diff(rows) > 160)[0] + 1)
    g = groups[-1]
    h = int(g[-1] - g[0])
    cols = np.where(m[g[0]:g[-1] + 1].any(0))[0]
    return {"pass": bool(h <= 100 and cols[0] > 0 and cols[-1] < 1079), "strip_height_px": h, "max_px": 100,
            "x": [int(cols[0]), int(cols[-1])], "t": round(t, 2), "text": cta.get("followText")}


def orphan_words(mp4: Path, scene: dict) -> list[dict]:
    """Caption lines measured in the frame at 70 % of each sentence: a last line < 22 % as wide as the widest
    line (a lone short word) is reported."""
    from qa_extra import text_lines
    S = TOK["subtitle"]
    out = []

    def one(b):
        t = b["caption"]["start"] + 0.7 * (b["caption"]["end"] - b["caption"]["start"])
        g = frames(mp4, t, 0.04, 30, (0, S["top"], 1080, S["height"]))[0].mean(2).astype(np.uint8)
        ls = sorted(text_lines(g, 1.0), key=lambda r: r[0])
        if len(ls) >= 2:
            w = [x1 - x0 for _, x0, x1, _, _ in ls]
            if w[-1] < 0.22 * max(w):
                return {"beat": b["id"], "t": round(t, 1), "text": b["caption"]["text"], "last_line_px": int(w[-1]),
                        "widest_px": int(max(w))}
        return None
    with ThreadPoolExecutor(max_workers=6) as ex:
        out = [r for r in ex.map(one, scene["beats"]) if r]
    return out

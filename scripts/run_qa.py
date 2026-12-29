#!/usr/bin/env python3
"""
run_qa.py — Automatic QA GATE for a rendered episode. Any failed gate => exit 1 and build_episode.py does NOT
publish <id>-FINAL.mp4. Thresholds live in config/voice_profile.json, remotion-app/src/design_tokens.json and below.

Gates
  G1 coverage   WARNING ONLY (Sếp 17/12/2026: not a hard rule, does not block FINAL). Every 2nd frame: card zone
                (y 285-1045, x 48-1032) covered by real content (parts < 1.5 % of the zone — a lone VS, one pill — do not
                count). Warn when below 35 % for > 0.5 s; the stretches are listed in qa_report.json and marked in red
                on qc_contact_30.jpg for the checker.
  G2 fonts      MascotExplainer.tsx has no literal fontSize numbers; tokens body >= 34 px, label/pill/step >= 30 px.
  G2c font      (qa_extra.py) the real Be Vietnam Pro TTFs ship in public/fonts, cover every character drawn, and the
                renderer loads them with delayRender/cancelRender (no silent fallback to a system font).
  G2b phone     (qa_extra.py) every font token x 390/1080 >= 10 px, and text lines measured every second (converted to
                a 390 px wide phone) — a line whose em measures < 8 px blocks. Sheet: qc_phone_390.jpg.
  G3 length     45 s <= video < 120 s (from 120 s on it BLOCKS; 60-120 s is only noted; under 45 s warns), and end scene <= tailHoldMaxSec (3 s) after the last word heard in the mix.
  G4 voice      vòng 6: each sentence cut from the final mix, transcribed by mlx turbo AND faster-whisper medium: BLOCKS on any word both mis-hear (Quoc Thinh: no transcription, only the pauses);
                pause between sentences on voice.mp3 >= min_pause_gate_sec (0.30); plus WER <= phrase_wer_max (0.20) each,
                mean <= mean_wer_max (0.08).
  G5 beak pairs the 6 base poses + every pose the episode uses: closed/open sprites differ only at the beak, sprite
                >= 350 px tall (scripts/mascot_pair_qc.py; 12 poses registered, failing ones listed as unusable).
  G5b lipsync   (qa_v38.py) flap rate >= 2/s of speech and no beak open > 0.28 s (build_audio chops long open runs).
  G5c pose      (qa_v38.py) 'curious' only on a question sentence (has "?").
  G12 scenes    (qa_v38.py) 30 fps around every scene change: no empty / see-through card-zone frame. qc_transitions.jpg.
  G13 tail      (qa_v38.py) end scene not louder than the music-only gaps mid-video by > 2 dB.
  G2d follow    (qa_v38.py) the "+ FOLLOW" strip is one line (<= 100 px tall).
  warnings      W_orphan_words (caption last line a lone short word), W_duplicate_images (same file in 2+ scenes).
  G16-G19       (qa_v4.py, chặn) nền tối phủ > 10 % vùng thẻ > 0,5 s · khung chỉ có chữ > 0,5 s · nội dung thẻ lệch
                tâm > 40 px > 0,5 s · ô chờ trống (dòng tiền nét đứt, '? ? ?', vế so sánh) > 0,3 s.
  G20 repeat    (anti_repeat.py, cảnh báo) so với các tập trước: bài nhạc khác 3 tập gần nhất, trùng
                cảnh thân bài <= 50 % (65 % khi thư viện nhỏ) với 5 tập gần, ảnh không dùng lại trong 10 tập, chuyển cảnh
                không quá 2 lần liền. Tập ĐẠT -> ghi episodes/<id>/fingerprint.json.
  G21 rhythm    (qa_cuts.py, cảnh báo) PySceneDetect: đoạn dài nhất không đổi cảnh <= 12 s (nhịp hình, bang_so.json video.hinh_dung_toi_da_giay).
  G22 direction (qa_cuts.py, chặn) 2 lần chuyển cảnh liền nhau không cùng hướng (scene.json enter + cắt thật trên video).
  S1–S12 safe    (qa_safe.py) máy tự kiểm theo lỗi Sếp đã chê: chặn với khuôn v5, khuôn cũ chỉ cảnh báo.
  pre-render    (dry_check.py, cùng báo cáo: "pre_render") D1 thời lượng, D2 neo chữ, D3 ô ảnh — chạy trước render, lỗi
                gộp vào CÙNG 1 vòng sửa với các cổng dưới (item 47: lớp MÁY 1 lượt, 1 báo cáo).
  G6 format     1080x1920, yuv420p, tv range, bt709 primaries/transfer/matrix, AAC 48 kHz stereo.
  G7 loudness   integrated loudness -14.5 LUFS +- 1.0.
  G8 images     outputs/<id>/qc/image_check.json: every image slot passed the AI check, same files as now.
  G9 numbers    (qa_extra.py) every number drawn on screen (cards, pills, steps, bars, CTA, captions) is in
                episode.json "validNumbers". Unknown number = fail (where + text listed).
  G11 order     (qa_extra.py) nothing shows > 0.3 s before its anchor word; a result card (bigstat/stat/strike) never
                shows before the '=' step that computes it.
  G10 visual    (qa_extra.py) per sentence 2 frames (40 % / 80 %) + the sentence -> vision model: does the picture
                say the sentence's idea? Fail lists the sentence and second. Detail: qc/g10_visual.json.
Sheets for the human/AI grader (not gates): qc_contact_1s.jpg (one frame per second), qc_phone_390.jpg, qc_contact_30.jpg (30 frames, one every duration/30 ~= 1.5 s),
qc_sheet_9grid.jpg, qc_closeup_1x1.jpg, qc_coverage.png, qc_mascot_pairs.jpg. Report: qc/qa_report.json.

Usage: python scripts/run_qa.py outputs/<id>/<file>.mp4 --episode episodes/<id>/episode.json [--skip-wer]
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
import active  # noqa: E402  thư mục riêng của tập đang dựng
import ngoai_le as NL  # noqa: E402
from chia_cau import gop_moc  # noqa: E402
from bang_so import BS  # noqa: E402
from mascot_pair_qc import BASE_POSES, check_dir  # noqa: E402
from qa_v38 import (duplicate_images, g2d_follow_strip, g5b_lipsync, g5c_pose, g12_transitions, g13_tail_audio,  # noqa: E402
                    lipsync_strip, orphan_words)

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
TOK = json.loads((APP / "src" / "design_tokens.json").read_text(encoding="utf-8"))
PROFILE = json.loads((ROOT / "config" / "voice_profile.json").read_text(encoding="utf-8"))

COVERAGE_MIN = 0.35
COVERAGE_MAX_LOW_SEC = 0.5
SMALL_COMPONENT = 0.015
LUFS_TARGET, LUFS_TOL = BS["video"]["do_to_lufs"], BS["video"]["do_to_sai_so"]
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"
# v3.8: the 6 blocking gates (name -> run_qa checks); everything else is a warning
CORE_GATES = {
    "1 kỹ thuật phát sóng (1080×1920, yuv420p bt709, 48 kHz, −14,5 LUFS)": ("G6_format", "G7_loudness"),
    "2 nhép mỏ (≥ 2 nhịp/s, không đơ mở > 0,28 s)": ("G5b_lipsync",),
    "3 cặp mỏ dáng dùng (khác ≥ 350 px)": ("G5_beak_pairs",),
    "4 dáng khớp câu (curious chỉ câu hỏi)": ("G5c_pose_context",),
    "5 không trùng ảnh (mỗi ảnh tối đa 1 lần)": ("G14_duplicate_images",),
    "6 giọng (chỗ nghỉ giữa câu; Hải Đăng thêm: không chữ nào cả 2 mô hình Whisper cùng nghe sai)": ("G4_voice_wer",),
    # v3.9 r2 (Sếp soát 18/12/2026: số lăn hiện "2¹%", "8 305", "80%"): luật cũ "ô số không bao giờ
    # hiện giá trị sai" thành cổng chặn — OCR (Apple Vision) mọi khung 1 s đầu của mỗi số (qa_extra.g15_number_frames)
    "7 số trên màn hình luôn đúng (OCR mọi khung 1 s đầu mỗi số)": ("G15_number_frames",),
    # v4 (Sếp 18/12/2026): bố cục — không nền tối phủ rộng, không khung chỉ có chữ, nội dung thẻ căn giữa,
    # không ô chờ trống (scripts/qa_v4.py)
    "8 bố cục v4 (nền tối ≤ 10 %, không khung chỉ chữ > 0,5 s, căn giữa, ô chờ ≤ 0,3 s)":
        ("G16_dark_background", "G17_text_only_frame", "G18_off_centre", "G19_waiting_slot"),
}
# item 47 (lớp MÁY gộp 1 lượt, Sếp duyệt 21/12/2026): PySceneDetect — 2 lần chuyển cảnh liền nhau không cùng hướng (qa_cuts.py)
CORE_GATES["10 chuyển cảnh không cùng hướng 2 lần liền (PySceneDetect + scene.json)"] = ("G22_transition_direction",)
# Sếp chốt 24/12/2026: luật nhạc chung mọi khuôn, đo riêng giọng và riêng nhạc trên video cuối (qa_nhac.py)
CORE_GATES["11 nhạc và mức giọng (riêng giọng −14,5 LUFS, nhạc −14 dB dưới giọng, đều, đúng kho)"] = ("G23_nhac_va_giong", "R2_nhac_khac_tap_truoc")
CORE_GATES["12 búa mở màn của khuôn v5 (gõ xong rồi đọc trong 1 giây, tiếng búa 120 % giọng)"] = ("V5_bua_mo_man", "V5_bua_to_nhat")
ANTI_REPEAT_BLOCKING = False  # G20 chống lặp: cảnh báo tới khi Sếp bật (xem scripts/anti_repeat.py)
if ANTI_REPEAT_BLOCKING:
    CORE_GATES["9 chống lặp (nhạc, cảnh thân bài, ảnh, chuyển cảnh)"] = ("G20_anti_repeat",)
W, H = 1080, 1920


def font(size: int):
    for p in ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def g3_do_dai(dur: float) -> dict:
    """khuôn cũ và v5 (không có ngoại lệ độ dài)"""
    return {"pass": NL.trong(dur), "duration": round(dur, 2), "range": list(NL.CU.dai), "qua_tran": NL.qua_tran(dur), "nhac": NL.nhac_dai(dur)}


def probe(mp4: Path) -> dict:
    out = subprocess.run([FFPROBE, "-v", "error", "-show_entries",
                          "format=duration:stream=codec_type,codec_name,width,height,pix_fmt,color_space,color_primaries,"
                          "color_transfer,color_range,sample_rate,channels,r_frame_rate", "-of", "json", str(mp4)],
                         stdout=subprocess.PIPE, text=True, check=True).stdout
    return json.loads(out)


def background_ref(t: float = 0.0, box=None) -> np.ndarray:
    """The page background exactly as CSS draws it (cream + 44 px grid of 1.5 px lines, 16 % alpha). v4.2: the grid
    drifts (design_tokens.bgMotion dx, dy px/s) — the reference at time t is shifted the same way. box=(x0, y0, w, h)
    builds only that crop (float32: G1 calls this for every sampled frame)."""
    x0, y0, w, h = box or (0, 0, W, H)
    bg = np.array([int(TOK["color"]["bg"][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    line = np.array([160, 148, 132], np.float32)
    bm = TOK.get("bgMotion", {})
    hz = bm.get("stepHz", 0)
    if hz:  # same formula as paperBackground(): whole-pixel diagonal steps hz times a second
        n = int(np.floor(t * hz))
        ox, oy = (n * round(bm.get("dx", 0) / hz)) % 44, (n * round(bm.get("dy", 0) / hz)) % 44
    else:
        ox, oy = (bm.get("dx", 0) * t) % 44, (bm.get("dy", 0) * t) % 44
    cov = np.zeros(44, np.float32)
    cov[0], cov[1] = 1.0, 0.5
    # a line at x = ox (+ k*44), anti-aliased over the fractional offset
    cx = np.roll(cov, int(ox)) * (1 - ox % 1) + np.roll(cov, int(ox) + 1) * (ox % 1)
    cy = np.roll(cov, int(oy)) * (1 - oy % 1) + np.roll(cov, int(oy) + 1) * (oy % 1)
    ax = (np.tile(cx, W // 44 + 1)[:W] * 0.16)[x0:x0 + w].astype(np.float32)
    ay = (np.tile(cy, H // 44 + 1)[:H] * 0.16)[y0:y0 + h].astype(np.float32)
    row = bg[None, :] * (1 - ax[:, None]) + line[None, :] * ax[:, None]          # (w, 3)
    return row[None, :, :] * (1 - ay[:, None, None]) + line[None, None, :] * ay[:, None, None]  # (h, w, 3)


def card_fill_segment():
    """v4.2: the card fill of the active theme (design_tokens.cardThemes[cardTheme]) as a colour segment first..last
    gradient stop. Cream cards sit only ~12-26 RGB from the paper (under the >30 ink threshold), so G1 also counts a
    4x4 block whose mean colour lies on this segment (and is not the paper)."""
    th = TOK.get("cardThemes", {}).get(TOK.get("cardTheme", ""), {})
    stops = re.findall(r"#[0-9A-Fa-f]{6}", th.get("bg", "")) or [th.get("solid", "#FFFFFF")]
    rgb = [np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) for c in (stops[0], stops[-1])]
    return rgb[0], rgb[1]


def seg_dist(a: np.ndarray, A: np.ndarray, B: np.ndarray) -> np.ndarray:
    v = B - A
    vv = float(v @ v)
    t = np.clip(((a - A) @ v) / vv, 0, 1) if vv > 0 else np.zeros(a.shape[:-1], np.float32)
    return np.linalg.norm(a - (A + t[..., None] * v), axis=-1)


CARD_FILL_TOL = 4.0     # block mean within 4 RGB of the card gradient ...
CARD_FILL_MIN_BG = 6.0  # ... and more than 6 RGB away from the paper reference


def coverage_series(mp4: Path, fps: float, step: int = 2):
    z = TOK["zone"]
    x0, y0, zw, zh = z["left"], z["top"], W - z["left"] - z["right"], z["height"]
    moving = bool(TOK.get("bgMotion", {}).get("dx") or TOK.get("bgMotion", {}).get("dy"))
    ref0 = background_ref(0.0, (x0, y0, zw, zh))
    fill = card_fill_segment()
    cmd = [FFMPEG, "-v", "error", "-i", str(mp4), "-vf", f"select='not(mod(n\\,{step}))',crop={zw}:{zh}:{x0}:{y0}",
           "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    def one(k: int, buf: bytes):
        a = np.frombuffer(buf, np.uint8).reshape(zh, zw, 3).astype(np.float32)
        ref = background_ref(k * step / fps, (x0, y0, zw, zh)) if moving else ref0
        diff = np.abs(a - ref).sum(axis=2) > 30
        m = diff.reshape(zh // 4, 4, zw // 4, 4).mean(axis=(1, 3)) > 0.4  # 4x4 blocks
        ba = a.reshape(zh // 4, 4, zw // 4, 4, 3).mean(axis=(1, 3))
        br = ref.reshape(zh // 4, 4, zw // 4, 4, 3).mean(axis=(1, 3))
        m |= (seg_dist(ba, *fill) < CARD_FILL_TOL) & (np.linalg.norm(ba - br, axis=-1) > CARD_FILL_MIN_BG)
        # pad before closing: cards span the full zone width and scipy erodes at the array edge, which broke the
        # border ring and left fill_holes nothing to fill
        m = np.pad(m, 4, mode="edge")
        m = ndimage.binary_closing(m, iterations=3)[4:-4, 4:-4]
        m = ndimage.binary_fill_holes(m)
        lab, nlab = ndimage.label(m)
        if nlab:
            sizes = ndimage.sum(m, lab, range(1, nlab + 1))
            keep = sum(s for s in sizes if s >= SMALL_COMPONENT * m.size)
        else:
            keep = 0
        return round(k * step / fps, 3), keep / m.size

    from concurrent.futures import ThreadPoolExecutor
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = zw * zh * 3
    series, pending, k = [], [], 0
    with ThreadPoolExecutor(max_workers=6) as ex:  # numpy/scipy release the GIL; at most 24 frames held at once
        while True:
            buf = p.stdout.read(n)
            if len(buf) < n:
                break
            pending.append(ex.submit(one, k, buf))
            k += 1
            if len(pending) >= 24:
                series += [f.result() for f in pending]
                pending = []
        series += [f.result() for f in pending]
    p.wait()
    return series


def low_runs(series, fps_s: float):
    runs, start = [], None
    for t, c in series + [(series[-1][0] + 1 / fps_s, 1.0)]:
        if c < COVERAGE_MIN and start is None:
            start = t
        elif c >= COVERAGE_MIN and start is not None:
            runs.append((start, t))
            start = None
    return runs


def coverage_plot(series, out: Path):
    wpx, hpx = 1600, 360
    im = Image.new("RGB", (wpx, hpx), "white")
    d = ImageDraw.Draw(im)
    dur = series[-1][0] or 1
    ythr = hpx - 30 - COVERAGE_MIN * (hpx - 50)
    d.line([(40, ythr), (wpx - 10, ythr)], fill=(220, 60, 60), width=2)
    pts = [(40 + t / dur * (wpx - 60), hpx - 30 - c * (hpx - 50)) for t, c in series]
    d.line(pts, fill=(40, 90, 160), width=2)
    for s in range(0, int(dur) + 1, 5):
        x = 40 + s / dur * (wpx - 60)
        d.text((x, hpx - 25), f"{s}s", fill=(80, 80, 80), font=font(16))
    d.text((44, 6), f"card-zone coverage (red line = {int(COVERAGE_MIN * 100)}% gate)", fill=(30, 30, 30), font=font(18))
    im.save(out)


def font_gate() -> tuple[bool, str]:
    tsx = (APP / "src" / "MascotExplainer.tsx").read_text(encoding="utf-8")
    literals = re.findall(r"fontSize:\s*\d+", tsx)
    f, mn = TOK["font"], TOK["min"]
    problems = []
    if literals:
        problems.append(f"literal fontSize in TSX: {literals[:5]}")
    if mn["body"] < 34 or mn["label"] < 30:  # floors set by Sếp 17/12: body 34 px, label/pill/step 30 px
        problems.append(f"min tokens lowered: {mn}")
    for k, v in f.items():
        if k == "family":
            continue
        need = mn["label"] if k in ("label", "pill") else mn["body"]
        if v < need:
            problems.append(f"font.{k}={v} < {need}")
    return (not problems), "; ".join(problems) or f"tokens ok (body {f['body']}px, label {f['label']}px, pill {f['pill']}px, caption {f['caption']}px)"


def loudness(mp4: Path) -> float:
    p = subprocess.run([FFMPEG, "-nostats", "-i", str(mp4), "-af", "ebur128", "-f", "null", "-"], stderr=subprocess.PIPE, text=True)
    m = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", p.stderr)
    return float(m[-1]) if m else 0.0


def wer_gate(mp4: Path, timings: dict, chi: set | None = None, pron: dict | None = None):
    """Vòng 6: every sentence is cut from the FINAL mix (window = middle of the pause before -> middle of the pause after)
    and transcribed by BOTH models (mlx large-v3-turbo + faster-whisper medium, like the checker's per-sentence pass).
    A script word that both models mis-hear at the same position blocks (g4_accept in voice_profile = ignored words).
    r/d/gi, tr/ch (đọc như nhau) chỉ vào "cung_am" để cảnh báo. chi = chỉ nghe các câu có số thứ tự này (đếm từ 0).
    pron = load_pron(ep) của tập, để cách chép riêng của tập ("asr_alias" trong episode.json) có hiệu lực."""
    import asr  # cached by audio content + model
    from vi_text import both_wrong, cung_am, load_pron, wer_vs_script, wrong_words
    pron = pron or load_pron()
    accept = PROFILE.get("g4_accept", {})
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    audio = np.frombuffer(raw, np.float32)
    caps = gop_moc([c for seg in timings["segments"] for c in seg["captions"]])  # câu chia nhiều cụm phụ đề vẫn nghe trọn câu
    rows, last_end = [], 0.0
    for k, c in enumerate(caps):
        if chi is not None and not set(c["cum"]) & set(chi):
            continue
        lo = max(0.0, c["start"] - 0.3) if k == 0 else (caps[k - 1]["end"] + c["start"]) / 2
        hi = c["end"] + 0.6 if k + 1 == len(caps) else (c["end"] + caps[k + 1]["start"]) / 2
        clip = audio[int(lo * 16000):int(hi * 16000)]
        a = asr.transcribe(clip)
        if a["words"]:
            last_end = max(last_end, lo + a["words"][-1][2])
        wm = wrong_words(c["text"], a["text"], pron)
        # v4.2 (cổng nhanh, KHÔNG yếu hơn): a word blocks only when BOTH models mis-hear it, so the second model
        # (faster-whisper on CPU, ~80 % of G4 time) runs only on sentences the first model already mis-hears.
        # Unchanged sentences of a re-mix hit the ASR cache (keyed by the audio samples) and cost nothing.
        b = asr.transcribe(clip, *asr.SECOND) if wm else None
        bw = both_wrong(c["text"], a["text"], b["text"], pron, accept) if b else []
        giong = cung_am(c["text"], a["text"], b["text"], pron) if b else []
        wer, ref, _ = wer_vs_script(c["text"], a["text"], pron)
        rows.append({"n": c["tu_cum"], "tu": round(lo, 2), "den": round(hi, 2), "cung_am": giong, "text": c["text"], "heard": a["text"], "heard_fw": b["text"] if b else None,
                     "wer": round(max(0.0, wer - len(giong) / max(1, len(ref))), 3),
                     "wer_fw": round(wer_vs_script(c["text"], b["text"], pron)[0], 3) if b else None,
                     "wrong_mlx": list(wm.values()),
                     "wrong_fw": list(wrong_words(c["text"], b["text"], pron).values()) if b else [], "both_wrong": bw})
    wer_gate.last_word_end = last_end
    return rows


def cong_giong(rows: list[dict], pz: dict, khong_so_chu: bool) -> dict:
    """cổng 6 từ kết quả wer_gate và pause_gate. khong_so_chu: giọng Quoc Thinh, rows rỗng, chỉ còn chỗ nghỉ giữa câu"""
    mean = float(np.mean([r["wer"] for r in rows])) if rows else 0.0
    worst = max(rows, key=lambda r: r["wer"], default={"wer": 0.0})
    bad = [{"text": r["text"], "both_wrong": r["both_wrong"], "mlx": r["heard"], "fw": r["heard_fw"]} for r in rows if r["both_wrong"]]
    return {"pass": bool(rows or khong_so_chu) and not bad and pz["pass"] and worst["wer"] <= PROFILE["phrase_wer_max"] and mean <= PROFILE["mean_wer_max"],
            "khong_so_chu": khong_so_chu, "both_models_wrong": bad, "pauses": pz,
            "one_model_wrong": [{"text": r["text"][:40], "mlx": r["wrong_mlx"], "fw": r["wrong_fw"]} for r in rows if (r["wrong_mlx"] or r["wrong_fw"]) and not r["both_wrong"]],
            "phrase_max": PROFILE["phrase_wer_max"], "mean_max": PROFILE["mean_wer_max"], "mean": round(mean, 3), "worst": worst, "phrases": rows}


def luu_doan_nghe(mp4: Path, rows: list[dict], qc: Path) -> list[dict]:
    """câu chỉ lệch ở cặp r/d/gi, tr/ch: cắt đoạn tiếng trong bản cuối ra qc/nghe_lai/ để Sếp nghe thử -> dòng cảnh báo cho báo cáo"""
    ra = []
    for r in rows:
        if r.get("cung_am") and not r["both_wrong"]:
            f = qc / "nghe_lai" / f"cau_{r['n'] + 1:02d}.mp3"
            f.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", str(r["tu"]), "-t", f"{r['den'] - r['tu']:.2f}", "-i", str(mp4), "-vn", "-b:a", "128k", str(f)], check=True, stdin=subprocess.DEVNULL)
            ra.append({"cau": r["n"] + 1, "text": r["text"], "lech": [f"{x['chu']} → {' / '.join(x['nghe'])}" for x in r["cung_am"]], "doan_nghe": str(f)})
    return ra


def pause_gate(timings: dict, min_pause: float, rel_db: float = -38.0, voice: Path | None = None) -> dict:
    """silence between two sentences, measured on the clean voice track (voice.mp3): longest run of 10 ms frames
    below peak-38 dB around the caption boundary; every boundary must be >= min_pause"""
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(voice or active.pub_dir() / "voice.mp3"), "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
    pcm = np.frombuffer(raw, np.float32)
    n = len(pcm) // 160
    r = np.sqrt(np.mean(pcm[:n * 160].reshape(n, 160) ** 2, axis=1) + 1e-12)
    quiet = 20 * np.log10(r / r.max()) < rel_db
    caps = gop_moc([c for seg in timings["segments"] for c in seg["captions"]])
    out = []
    for k in range(len(caps) - 1):
        i0, i1 = int((caps[k]["end"] - 0.25) * 100), int((caps[k + 1]["start"] + 0.25) * 100)
        best = run = 0
        for q in quiet[max(0, i0):min(n, i1)]:
            run = run + 1 if q else 0
            best = max(best, run)
        out.append({"after": caps[k]["text"][:40], "t": round(caps[k]["end"], 2), "pause": round(best * 0.01, 2)})
    short = [o for o in out if o["pause"] < min_pause]
    return {"pass": not short, "min_pause": min_pause, "shortest": min(out, key=lambda o: o["pause"]) if out else None,
            "too_short": short, "pauses": [o["pause"] for o in out]}


def contact_sheet(mp4: Path, dur: float, fps: float, out: Path, n=30, cols=6, warn_runs=()):
    tw, th = 270, 480
    times = [(k + 0.5) * dur / n for k in range(n)]
    frames = [min(int(round(t * fps)), int(dur * fps) - 1) for t in times]
    sel = "+".join(f"eq(n\\,{f})" for f in frames)
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(mp4), "-vf", f"select='{sel}',scale={tw}:{th}", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, check=True).stdout
    imgs = [Image.frombytes("RGB", (tw, th), raw[i * tw * th * 3:(i + 1) * tw * th * 3]) for i in range(len(raw) // (tw * th * 3))]
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 26)), "white")
    d = ImageDraw.Draw(sheet)
    for i, (im, t) in enumerate(zip(imgs, times)):
        x, y = (i % cols) * tw, (i // cols) * (th + 26)
        sheet.paste(im, (x, y + 26))
        low = any(a - 0.05 <= t <= b + 0.05 for a, b in warn_runs)
        d.text((x + 6, y + 3), f"#{i + 1:02d}  {t:5.1f}s" + ("  G1: vùng thẻ trống?" if low else ""),
               fill=(200, 30, 30) if low else (20, 20, 20), font=font(18))
        if low:
            d.rectangle([x + 1, y + 26, x + tw - 2, y + 26 + th - 1], outline=(220, 30, 30), width=4)
    sheet.save(out, quality=88)
    return round(dur / n, 2)


def legacy_sheets(mp4: Path, total_frames: int, out_dir: Path):
    picks = [int(total_frames * r) for r in (0.05, 0.14, 0.22, 0.36, 0.49, 0.62, 0.76, 0.87, 0.96)]
    sel9 = "+".join(f"eq(n,{n})" for n in picks)
    subprocess.run([FFMPEG, "-y", "-i", str(mp4), "-vf", f"select='{sel9}',scale=360:640,tile=3x3", "-frames:v", "1", "-q:v", "2",
                    str(out_dir / "qc_sheet_9grid.jpg")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    sel4 = "+".join(f"eq(n,{n})" for n in (picks[0], picks[1], picks[4], picks[8]))
    subprocess.run([FFMPEG, "-y", "-i", str(mp4), "-vf", f"select='{sel4}',crop=600:600:240:1200,tile=2x2", "-frames:v", "1", "-q:v", "2",
                    str(out_dir / "qc_closeup_1x1.jpg")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)


def sha1(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()[:12] if p.exists() else ""


def run_qa(mp4: Path, out_dir: Path, ep_id: str | None = None, skip_wer: bool = False) -> dict:
    qc = out_dir / "qc"
    qc.mkdir(parents=True, exist_ok=True)
    gates = {}
    info = probe(mp4)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), {})
    dur = float(info["format"]["duration"])
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    fps = num / den

    import time as _time
    from concurrent.futures import ThreadPoolExecutor
    tim, t0 = {}, _time.time()
    t_all = _time.time()

    def lap(name):
        nonlocal t0
        tim[name] = round(_time.time() - t0, 1)
        t0 = _time.time()

    def timed(name, fn, *args):
        """run fn in a side thread; its own wall time goes to tim[name] (side threads do not touch t0 / lap)"""
        def run():
            ts = _time.time()
            try:
                return fn(*args)
            finally:
                tim[name] = round(_time.time() - ts, 1)
        return pool.submit(run)

    # Song song (Sếp duyệt 20/12/2026: đo thật G4 = 220 s / 5 lần render, các cổng khác 172 s, trước đây chạy nối
    # tiếp): G4 chép lời (mlx GPU + faster-whisper CPU), G10 nhìn AI (mạng) và tờ soát (ffmpeg) chạy ở luồng phụ, các cổng
    # còn lại (đọc khung / OCR / numpy) chạy ở luồng chính. Các cổng ghi file khác nhau trong qc/; G3 đợi G4 (đuôi sau
    # chữ cuối). VH_QA_PAR=0 -> chạy nối tiếp như cũ (so sánh / gỡ lỗi).
    par = os.environ.get("VH_QA_PAR", "1") != "0"
    pool = ThreadPoolExecutor(max_workers=3 if par else 1)
    act_src, act_pub = active.src_dir(ep_id), active.pub_dir(ep_id)  # thư mục riêng của tập (scripts/active.py)
    timings = json.loads((act_src / "timings.json").read_text(encoding="utf-8"))
    scene = json.loads((act_src / "scene.json").read_text(encoding="utf-8"))

    from vi_text import load_pron
    ep_json = ROOT / "episodes" / (ep_id or "") / "episode.json"
    ep = json.loads(ep_json.read_text(encoding="utf-8-sig")) if ep_json.exists() else {}

    import giong_eleven as GE
    f_vr = vh_paths.out_root() / (ep_id or "") / "_work" / "voice_report.json"
    khong_so_chu = GE.la_giong_chinh(json.loads(f_vr.read_text(encoding="utf-8")) if f_vr.exists() else None)

    def g4_job():
        if khong_so_chu:  # Quoc Thinh: không nghe lại bản trộn; chữ cuối lấy theo mốc của bản đọc
            return [], max(w["end"] for s in timings["segments"] for c in s["captions"] for w in c["words"])
        rows = wer_gate(mp4, timings, pron=load_pron(ep))
        return rows, wer_gate.last_word_end

    def g10_job():
        g10 = g10_visual(mp4, scene, qc)
        (qc / "g10_visual.json").write_text(json.dumps(g10, ensure_ascii=False, indent=2), encoding="utf-8")
        return g10

    from qa_extra import contact_1s, g9_numbers, g10_visual, phone_text
    f_g4 = timed("G4 chép lời bản trộn", g4_job) if par and not skip_wer else None
    f_g10 = timed("G10 hình khớp câu (AI, song song)", g10_job) if par else None
    # G1 coverage
    series = coverage_series(mp4, fps)
    runs = low_runs(series, fps / 2)
    bad_runs = [(round(s, 2), round(e, 2)) for s, e in runs if e - s > COVERAGE_MAX_LOW_SEC]
    coverage_plot(series, qc / "qc_coverage.png")
    covs = [c for _, c in series]
    gates["G1_coverage"] = {"pass": not bad_runs, "blocking": False, "min_required": COVERAGE_MIN, "max_low_sec": COVERAGE_MAX_LOW_SEC,
                            "mean": round(float(np.mean(covs)), 3), "min": round(min(covs), 3),
                            "low_runs_over_limit": bad_runs, "all_low_runs": [(round(s, 2), round(e, 2)) for s, e in runs]}
    lap("G1 phủ vùng thẻ")
    # G2 fonts
    ok, msg = font_gate()
    gates["G2_fonts"] = {"pass": ok, "detail": msg}
    # G3 length
    gates["G3_length"] = g3_do_dai(dur)
    total_frames = int(round(dur * fps))

    def sheets_job():
        s1 = contact_1s(mp4, dur, qc / "qc_contact_1s.jpg")
        ph = contact_1s(mp4, dur, qc / "qc_phone_390.jpg", cols=5, w=390, step=5.0)
        legacy_sheets(mp4, total_frames, qc)
        st = contact_sheet(mp4, dur, fps, qc / "qc_contact_30.jpg", warn_runs=bad_runs)
        return s1, ph, st
    f_sheets = timed("tờ soát (contact sheets)", sheets_job) if par else None

    def g4_finish():
        if skip_wer:
            gates["G4_voice_wer"] = {"pass": False, "detail": "skipped (--skip-wer) -> cannot publish FINAL"}
            return
        rows, last_word_end = f_g4.result()
        gates["G4_voice_wer"] = cong_giong(rows, pause_gate(timings, float(PROFILE.get("min_pause_gate_sec", 0.3)), voice=act_pub / "voice.mp3"), khong_so_chu)
        gates["G4_voice_wer"]["cung_am"] = luu_doan_nghe(mp4, rows, qc)
        # end scene measured from the LAST WORD HEARD in the final mix (not from the caption end, which includes the
        # take's trailing silence): must stay <= tailHoldMaxSec
        tail = round(dur - last_word_end, 2)
        tmax = TOK["timing"]["tailHoldMaxSec"]
        gates["G3_length"].update(tail_after_last_word=tail, tail_max=tmax, pass_=None)
        gates["G3_length"].pop("pass_")
        gates["G3_length"]["pass"] = gates["G3_length"]["pass"] and tail <= tmax
        vr = vh_paths.out_root() / (ep_id or "") / "_work" / "voice_report.json"
        if vr.exists():
            gates["G4_voice_wer"]["all_takes_deviate (warn)"] = json.loads(vr.read_text(encoding="utf-8"))["summary"]["phrases_all_takes_deviate"]
    if not par:  # sequential (old order): G4 right here
        f_g4 = None if skip_wer else timed("G4 chép lời bản trộn", g4_job)
        g4_finish()
        t0 = _time.time()
    # G5 beak pairs
    # v3.8: 12 poses are registered; the 6 base poses + every pose THIS episode uses must pass, others are only listed
    scene0 = scene
    used = {b["caption"]["pose"] for b in scene0["beats"]}
    pairs = check_dir(APP / "public" / "mascot", qc / "qc_mascot_pairs.jpg")
    must = [r for r in pairs if r["pose"] in BASE_POSES or r["pose"].split("_", 1)[1] in used]
    # v3.8 gate = the upstream rule: >= 350 px change between the closed and open sprite, and nothing changes outside
    # the beak (outside_px == 0); the sprite-height rule (>= 350 px tall, else upscaled ~1.6x on screen) only warns
    def beak_ok(r):
        mdir = APP / "public" / "mascot"
        c = next(iter(sorted(mdir.glob(f"mascot_{r['pose']}_closed.png"))), None)
        if c is None:
            return False, 0
        a = np.array(Image.open(c).convert("RGBA"), dtype=np.int16)
        o = np.array(Image.open(str(c).replace("_closed", "_open")).convert("RGBA"), dtype=np.int16)
        ch = int((np.abs(a - o).sum(axis=2) > 25).sum()) if a.shape == o.shape else 0
        return ch >= 350 and not r.get("outside_px"), ch
    core = {r["pose"]: beak_ok(r) for r in pairs}
    gates["G5_beak_pairs"] = {"pass": all(core[r["pose"]][0] for r in must),
                              "failed": [r["pose"] for r in must if not core[r["pose"]][0]],
                              "changed_px": {p: v[1] for p, v in core.items()}, "poses_used": sorted(used),
                              "warn_small_sprite": [f"{r['pose']}: {r.get('reason')}" for r in pairs if not r.get("ok")]}
    lc = json.loads((act_src / "lipsync.json").read_text(encoding="utf-8"))["mouthCues"]
    gates["G5b_lipsync"] = g5b_lipsync(lc)
    gates["G5c_pose_context"] = g5c_pose(scene0)
    lipsync_strip(mp4, qc / "qc_lipsync_strip_2s.jpg")
    # G6 format
    fmt_ok = (v.get("width") == 1080 and v.get("height") == 1920 and v.get("pix_fmt") == "yuv420p" and v.get("color_range") == "tv"
              and v.get("color_space") == "bt709" and v.get("color_primaries") == "bt709" and v.get("color_transfer") == "bt709"
              and a.get("sample_rate") == "48000" and a.get("channels") == 2)
    gates["G6_format"] = {"pass": fmt_ok, "video": {k: v.get(k) for k in ("codec_name", "width", "height", "pix_fmt", "color_range",
                                                                            "color_space", "color_primaries", "color_transfer")},
                          "audio": {k: a.get(k) for k in ("codec_name", "sample_rate", "channels")}}
    # G7 loudness
    lufs = loudness(mp4)
    gates["G7_loudness"] = {"pass": abs(lufs - LUFS_TARGET) <= LUFS_TOL, "integrated_lufs": lufs, "target": LUFS_TARGET, "tol": LUFS_TOL}
    # G8 images
    ic = out_dir / "qc" / "image_check.json"
    want = sorted({p["slot"] for p in scene["probes"]})
    if not want:
        gates["G8_images"] = {"pass": True, "detail": "no image slots"}
    elif not ic.exists():
        gates["G8_images"] = {"pass": False, "detail": "image_check.json missing — run scripts/image_check.py"}
    else:
        d = json.loads(ic.read_text(encoding="utf-8"))
        got = {r["slot"]: r for r in d["slots"]}
        missing = [s for s in want if s not in got]
        failed = [s for s in want if s in got and not got[s]["passed"]]
        stale = [s for s in want if s in got and ic.stat().st_mtime < (APP / "public" / got[s]["src"]).stat().st_mtime]
        gates["G8_images"] = {"pass": not (missing or failed or stale), "slots": len(want), "missing": missing, "failed": failed,
                              "redrawn_after_check": stale}

    # G9 numbers on screen / G2b phone text / G10 picture says the sentence (qa_extra.py)
    gates["G9_numbers"] = g9_numbers(scene, ep.get("validNumbers", []))
    from qa_extra import g11_order, g2c_font
    gates["G11_order_timing"] = g11_order(scene)
    gates["G2c_font_loaded"] = g2c_font(scene)
    lap("G5–G9 (mỏ, định dạng, LUFS, ảnh, số)")
    gates["G2b_phone_text"] = phone_text(mp4, dur, qc)
    lap("G2b chữ cỡ điện thoại")
    from qa_extra import g15_number_frames
    gates["G15_number_frames"] = g15_number_frames(mp4, scene, qc)
    lap("G15 số đúng từng khung (OCR)")
    # v3.8 gates: scene changes without see-through frames, end scene not louder than mid-video gaps, one-line follow
    gates["G12_transitions"] = g12_transitions(mp4, scene, qc)
    gates["G13_tail_audio"] = g13_tail_audio(mp4, scene)
    gates["G2d_follow_one_line"] = g2d_follow_strip(mp4, scene)
    orph, dups = orphan_words(mp4, scene), duplicate_images(scene)
    gates["W_orphan_words"] = {"pass": not orph, "blocking": False, "captions": orph}
    gates["W_compose_rules"] = {"pass": not scene.get("_warnings"), "rules": scene.get("_warnings", [])}
    gates["G14_duplicate_images"] = {"pass": not dups, "images": dups}  # v3.8: each image at most once (blocking)
    from qa_v4 import run as qa_v4_run
    gates.update(qa_v4_run(mp4, scene))
    lap("G12/G13/G2d chuyển cảnh, đuôi âm, dải follow")
    # v4.1 (đề xuất KTE mục A, Sếp duyệt 18/12/2026): chống lặp với các tập trước (scripts/anti_repeat.py) — CHỈ CẢNH BÁO
    # ở run_qa (sau render); luồng make_episode gọi anti_repeat.check() TRƯỚC render. Bật chặn: ANTI_REPEAT_BLOCKING = True
    from anti_repeat import gate_for_run_qa
    gates["G20_anti_repeat"] = gate_for_run_qa(ep_id, scene)
    r2 = gates["G20_anti_repeat"].get("rules", {}).get("R2_bgm", {"pass": True})
    gates["R2_nhac_khac_tap_truoc"] = dict(r2)  # bài nhạc lặp thì chặn ở mọi khuôn, các luật lặp khác của khuôn cũ vẫn chỉ cảnh báo
    lap("G20 chống lặp (dấu vân tay)")
    import qa_nhac
    from khuon import cat_nhac
    gates["G23_nhac_va_giong"] = qa_nhac.cong(mp4, ep, act_pub / "voice.mp3", float(scene["durationSec"]), cat_nhac(scene)) if ep else {"pass": True, "detail": "không có episode.json"}
    if scene.get("buaDau"):  # khuôn v5 có búa mở màn (27/12/2026): cùng hai cổng với khuôn v6
        import qa_v6
        B, t1 = BS["cu"]["bua_dau"], qa_v6.tu_dau_toi_loi(act_pub / "voice.mp3")
        gates["V5_bua_mo_man"] = {"pass": scene["buaDau"]["go"] < t1 <= B["cau_1_toi_da"], "go_luc": round(scene["buaDau"]["go"], 2), "cau_1_luc": t1, "toi_da": B["cau_1_toi_da"]}
        gates["V5_bua_to_nhat"] = qa_v6.muc_bua(mp4, scene["buaDau"]["go"], act_pub / "voice.mp3")
    lap("G23 nhạc và mức giọng")
    # item 47: nhịp cắt (G21, cảnh báo) + hướng chuyển cảnh (G22, chặn) — PySceneDetect trên video thật, cùng báo cáo
    from qa_cuts import run as cuts_run
    gates.update(cuts_run(mp4, scene))
    lap("G21/G22 nhịp cắt + hướng chuyển (PySceneDetect)")
    # Đợt 1.4 (Sếp duyệt 22/12/2026): máy tự kiểm theo lỗi Sếp đã chê — chặn với khuôn v5, chỉ báo với tập khuôn cũ
    from qa_safe import kiem as safe_run
    vr = out_dir / "_work" / "voice_report.json"
    safe = safe_run(mp4, scene, ep, None, json.loads(vr.read_text(encoding="utf-8")) if vr.exists() else None, ROOT / "remotion-app" / "public", qc / "qa_safe")
    v5 = scene.get("khuon") == "v5"
    for k, g in safe["cong"].items():
        gates[f"{k}_safe"] = {"pass": g["dat"] is not False, "ten": g["ten"], "chi_tiet": g["chi_tiet"], "chan_v5": g["chan"], **({"khong_do": True} if g["dat"] is None else {})}
    if ep:
        import dem_hinh
        gates["HINH_THAT"] = dem_hinh.cong(ROOT / "episodes" / ep_id / "episode.json", scene, None, qc / "qa_safe" / "khung")
    lap("S1–S12 máy tự kiểm (qa_safe)")
    if not par:
        f_g10 = timed("G10 hình khớp câu (AI, song song)", g10_job)
        f_g10.result()
        f_sheets = timed("tờ soát (contact sheets)", sheets_job)
        f_sheets.result()
    t_wait = _time.time()
    g10 = f_g10.result()
    gates["G10_visual_matches"] = {k: v for k, v in g10.items() if k != "rows"}
    sheet_1s, phone_sheet, step = f_sheets.result()
    if par:
        g4_finish()
    pool.shutdown()
    tim["chờ luồng phụ (G4/G10/tờ soát)"] = round(_time.time() - t_wait, 1)
    tim["TỔNG cổng QA (thời gian thực)"] = round(_time.time() - t_all, 1)
    # v3.8 (Sếp 18/12/2026): exactly 6 PASS/FAIL gates block FINAL (docs/QUY_TRINH_CHUAN.md mục 4 + the upstream
    # run_qa FAIL_* checks); every other check still runs but only WARNS (table "kiểm thêm, chỉ cảnh báo" in
    # docs/QUY_TRINH_CHUAN.md) until Sếp decides to keep or drop it
    for k, g in gates.items():
        g["blocking"] = any(k in grp for grp in CORE_GATES.values()) or bool(v5 and g.get("chan_v5"))
        if k in ("G16_dark_background", "G18_off_centre") and v5:
            g["blocking"] = False  # đo theo thẻ giấy kem của khuôn cũ: ảnh thật tối màu / cú và số lệch trái bị tính nhầm là lỗi
        if k == "G3_length" and g["qua_tran"]:
            g["blocking"] = True  # Sếp chốt 26/12/2026: từ 120 giây trở lên thì chặn, mọi khuôn
        if k == "G20_anti_repeat" and v5:
            g["blocking"] = bool(BS["chong_lap"]["chan"])  # khuôn v5 có thư viện kiểu đủ rộng -> lặp là chặn
        if k == "G22_transition_direction" and not v5:
            g["blocking"] = False  # khuôn cũ luôn trượt trái: chỉ báo, để tập cũ dựng lại không bị kẹt
    gates["core_gates"] = {"pass": True, "blocking": False, "six": {name: all(gates[k]["pass"] for k in ks if k in gates)
                                                                  for name, ks in CORE_GATES.items()}}
    passed = all(g["pass"] for g in gates.values() if g.get("blocking", True))
    if passed and ep_id:
        # the episode is final: record its fingerprint for the next episodes' anti-repeat checks
        from anti_repeat import fingerprint_from, write as fp_write
        fpp = ROOT / "episodes" / ep_id / "fingerprint.json"
        old_fp = json.loads(fpp.read_text(encoding="utf-8")) if fpp.exists() else {}
        if ep:
            fp_write(fingerprint_from(ep, scene, made_at=old_fp.get("made_at"), hook_type=ep.get("hookType") or old_fp.get("hook_type")))
    warnings = [k for k, g in gates.items() if not g.get("blocking", True) and not g["pass"]]
    pre = out_dir / "_make" / "dry_check.json"  # lớp MÁY 1 báo cáo (item 47): kết quả kiểm trước render nằm cùng file
    pre_render = json.loads(pre.read_text(encoding="utf-8")) if pre.exists() else None
    report = {"mp4": str(mp4), "sha1": sha1(mp4), "passed": passed, "timing": tim, "warnings": warnings, "gates": gates,
              "pre_render": pre_render,
              "sheets": {"contact_1s": sheet_1s, "phone_390": phone_sheet, "contact_30": str(qc / "qc_contact_30.jpg"), "contact_step_sec": step, "grid9": str(qc / "qc_sheet_9grid.jpg"),
                         "closeup": str(qc / "qc_closeup_1x1.jpg"), "coverage": str(qc / "qc_coverage.png"),
                         "mascot_pairs": str(qc / "qc_mascot_pairs.jpg"), "lipsync_strip": str(qc / "qc_lipsync_strip_2s.jpg"),
                         "transitions": str(qc / "qc_transitions.jpg")}}
    (qc / "qa_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("=== QA GATES ===")
    for k, g in gates.items():
        brief = {kk: vv for kk, vv in g.items() if kk not in ("pass", "phrases", "all_low_runs", "smallest_lines", "token_px_at_phone", "numbers_on_screen")}
        tag = "—" if g.get("khong_do") else "PASS" if g["pass"] else ("WARN" if not g.get("blocking", True) else "FAIL")
        print(f"  [{tag}] {k}: {json.dumps(brief, ensure_ascii=False)[:300]}")
    print(f"[QA] {'ALL BLOCKING GATES PASS' if passed else 'BLOCKED'}{' · warnings: ' + ', '.join(warnings) if warnings else ''} -> {qc / 'qa_report.json'}")
    print(f"[QA] contact sheet (30 frames, every {step}s): {qc / 'qc_contact_30.jpg'}")
    print(f"[QA] contact sheet (1 frame / second): {sheet_1s} · phone size 390 px: {phone_sheet}")
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    ap.add_argument("--episode", help="episode.json (for its id)")
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--skip-wer", action="store_true")
    a = ap.parse_args()
    mp4 = Path(a.mp4).resolve()
    ep_id = json.loads(Path(a.episode).read_text(encoding="utf-8-sig"))["id"] if a.episode else None
    out = Path(a.out_dir) if a.out_dir else (vh_paths.out_root() / ep_id if ep_id else mp4.parent)
    r = run_qa(mp4, out, ep_id, a.skip_wer)
    sys.exit(0 if r["passed"] else 1)


if __name__ == "__main__":
    main()

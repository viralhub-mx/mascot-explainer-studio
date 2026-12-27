#!/usr/bin/env python3
"""
build_audio.py — Voice pack for one episode (schema v2).

Giọng chính là Quoc Thinh (ElevenLabs): đọc cả bài một lượt, scripts/giong_eleven.py. Không tạo được thì cả bài đọc lại bằng Hải Đăng (VieNeu) theo
cách dưới đây; tập khai "voice" là một giọng VieNeu cũng đi đường này. Luật: docs/GIONG_DOC.md.

VieNeu, for every phrase (= one sentence / beat):
  1. text -> pronunciation dictionary (config/pronunciation_vi.json, TTS input only)
  2. voice_mode "sentence" (default, vòng 6): VieNeu-TTS reads each sentence on its own, all at ONE tempo, 3 takes;
     a take is clean when BOTH ASR models (mlx turbo + faster-whisper medium) hear every word; none clean -> up to
     "extra_takes_if_bad" more; takes are trimmed to speech and joined with a fixed pause (sentence_pause_sec).
     ("whole" = one-pass read cut per sentence, vòng 5, not the default.)
  3. faster-whisper (medium, int8) transcribes every take with word timestamps
  4. the take whose transcript is closest to the script (WER, numbers/aliases normalized) wins
  5. script words get start/end times from the chosen take (anchors for the visuals)

Outputs:
  <public/active/<id>/>voice.mp3 (scripts/active.py)  loudnorm -14.5 LUFS
  outputs/<id>/_active/timings.json                segments -> captions -> words[{w,n,start,end}]
  outputs/<id>/_active/lipsync.json                beak cues from the voice loudness (librosa RMS, v3.8 — Rhubarb dropped)
  outputs/<id>/_active/beats.json                  BGM downbeats
  outputs/<id>/_work/voice_report.json             WER of every take, chosen take, warnings

Takes are cached by (tts text, voice, take no.) in outputs/<id>/_work/audio_parts/takes/ so a rebuild
after a layout fix does not re-roll the voice. --fresh-tts ignores the cache.
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import re
import subprocess
import sys
import threading
from pathlib import Path

import librosa
import numpy as np
from bang_so import BS, bua_dau_v5, giong_cua, giong_doc, ho_v6, nhip_moi, so_tieng, ten_vieneu  # noqa: E402
import giong_eleven as GE  # noqa: E402  giọng chính, đọc cả bài một lượt
import nhac  # noqa: E402  đoạn nhạc của tập
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chia_cau import gop_cau  # noqa: E402
import doi_model  # noqa: E402  sổ ghi giọng, credit của tập
from vi_text import (align_caption, apply_alias, apply_pronunciation, both_wrong, cer_vs_script, dem_ai, doc_ai, expand_numbers,  # noqa: E402
                     load_pron, loi_asr_alias, loi_doc_ai, loi_vieneu, norm_display, timed_hyp, tokenize, wer_vs_script, wrong_words)

ROOT = Path(__file__).resolve().parent.parent
PROFILE = ROOT / "config" / "voice_profile.json"


def load_profile() -> dict:
    d = {"takes": 3, "extra_takes_if_bad": 3, "take_deviates_wer": 0.10, "phrase_wer_max": 0.20,
         "whisper_model": "medium", "lead_sec": 0.18, "segment_pause_default": 0.45}
    if PROFILE.exists():
        d.update({k: v for k, v in json.loads(PROFILE.read_text(encoding="utf-8")).items() if not k.startswith("_")})
    return d


def find_ffmpeg() -> str:
    return shutil.which("ffmpeg") or "ffmpeg"


def get_duration(ffmpeg: str, path: Path) -> float:
    p = subprocess.run([ffmpeg, "-i", str(path)], stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    for line in p.stderr.splitlines():
        if "Duration:" in line:
            t = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def make_silence(ffmpeg: str, path: Path, sec: float) -> None:
    subprocess.run(
        [ffmpeg, "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{sec:.3f}", str(path)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )


def pcm16k(ffmpeg: str, path: Path) -> np.ndarray:
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.float32)


def transcribe(ffmpeg: str, wav: Path) -> dict:
    import asr  # backend + content cache (scripts/asr.py)
    return asr.transcribe(pcm16k(ffmpeg, wav))


NUM_WORDS = {"không", "một", "mốt", "hai", "ba", "bốn", "tư", "năm", "lăm", "sáu", "bảy", "tám", "chín", "mười", "mươi",
             "trăm", "nghìn", "ngàn", "triệu", "linh", "lẻ", "phần"}


def norm_tokens(text: str, pron: dict) -> list[str]:
    return apply_alias([w for x in expand_numbers(tokenize(text))[0:1] for w in x], pron)


def key_phrases(text: str, keywords: list[str], pron: dict) -> list[list[str]]:
    """key words of a sentence = its declared "keywords" + every run of number words (vòng 5: must be heard right)"""
    keys = [norm_tokens(k, pron) for k in keywords]
    ref, run = norm_tokens(text, pron), []
    for w in ref + [""]:
        if w in NUM_WORDS and not (w == "phần" and not run and False):
            run.append(w)
        else:
            if run and run != ["phần"]:
                keys.append(run)
            run = []
    return [k for k in keys if k]


def missing_keys(text: str, hyp: str, keys: list[list[str]], pron: dict) -> list[str]:
    """keys not found IN ORDER in the hypothesis (numbers normalized like the WER)"""
    _, _, h = wer_vs_script(text, hyp, pron)
    miss, pos = [], 0
    for k in keys:
        n = len(k)
        hit = next((i for i in range(pos, len(h) - n + 1) if h[i:i + n] == k), None)
        if hit is None:
            hit = next((i for i in range(0, len(h) - n + 1) if h[i:i + n] == k), None)  # out of order still heard
            if hit is None:
                miss.append(" ".join(k))
                continue
        pos = hit + n
    return miss


def two_model_check(ffmpeg: str, wav: Path, text: str, keys: list[list[str]], pron: dict) -> dict:
    """ASR with the main model (mlx turbo) and the second one (faster-whisper medium); key words must pass in BOTH"""
    import asr
    pcm = pcm16k(ffmpeg, wav)
    a = asr.transcribe(pcm)
    b = asr.transcribe(pcm, *asr.SECOND)
    ma, mb = missing_keys(text, a["text"], keys, pron), missing_keys(text, b["text"], keys, pron)
    return {"hyp": a["text"], "words": a["words"], "hyp2": b["text"], "wer": round(wer_vs_script(text, a["text"], pron)[0], 3),
            "wer2": round(wer_vs_script(text, b["text"], pron)[0], 3), "cer": round(cer_vs_script(text, a["text"], pron), 3),
            "miss": ma, "miss2": mb, "wrong": list(wrong_words(text, a["text"], pron).values()),
            "wrong2": list(wrong_words(text, b["text"], pron).values()), "both": both_wrong(text, a["text"], b["text"], pron)}


# v3.9 r3 (18/12/2026): cổng 6 (G4) nghe câu trong BẢN TRỘN nhạc nền; một bản đọc "sạch" khi nghe riêng vẫn có
# thể bị cả 2 mô hình nghe sai trong bản trộn ("thuế" -> "thuê"). Bộ chọn bản nghe thêm bản trộn nhạc nền ở đúng mức
# cuối (-14 dB dưới giọng, bgm_volume) cho mọi bản đã sạch; bản chỉ sạch khi cả 2 cách nghe đều không có chữ cả 2 cùng sai.
_BGM: dict = {"pcm": None}


def set_music_bed(ffmpeg: str, bgm_path: Path) -> None:
    _BGM["pcm"] = pcm16k(ffmpeg, bgm_path)


def music_both_wrong(ffmpeg: str, wav: Path, text: str, pron: dict) -> list:
    import asr
    bed = _BGM["pcm"]
    if bed is None:
        return []
    v = pcm16k(ffmpeg, wav).astype(np.float64)
    n = len(v)
    rv = np.sqrt(np.mean(v ** 2) + 1e-12)
    loop = np.tile(bed, int(np.ceil(2 * n / len(bed))) + 2).astype(np.float64)
    bad: list = []
    # the music under a sentence depends on where it lands: 3 spots of the bed, the take must survive all of them
    # v4: 5 spots at -12 dB (2 dB harsher than the final -14 dB) — 3 spots at -14 dB still let "thuế" -> "thuê/thế" through
    for off in (0, len(bed) // 5, 2 * len(bed) // 5, 3 * len(bed) // 5, 4 * len(bed) // 5):
        m = loop[off:off + n]
        mix = (v + m * (rv / (np.sqrt(np.mean(m ** 2)) + 1e-12)) * 10 ** (-12.0 / 20)).astype(np.float32)
        a, b = asr.transcribe(mix), asr.transcribe(mix, *asr.SECOND)
        bad += [w for w in both_wrong(text, a["text"], b["text"], pron) if w not in bad]
    return bad


DEFAULT_KEYS = ["gấp", "chênh", "cộng", "món", "giá bán", "trở lên", "shopee", "tiktok"]


def sentence_keys(text: str, ph: dict, pron: dict) -> list[list[str]]:
    """declared keywords + the default key words that occur in the sentence + every number"""
    ref = " " + " ".join(norm_tokens(text, pron)) + " "
    extra = [k for k in DEFAULT_KEYS if " " + " ".join(norm_tokens(k, pron)) + " " in ref]
    seen, out = set(), []
    for k in key_phrases(text, list(ph.get("keywords", [])) + extra, pron):
        if tuple(k) not in seen:
            seen.add(tuple(k)); out.append(k)
    return out


def speech_bounds(ffmpeg: str, wav: Path, rel_db: float = -38.0) -> tuple[float, float, float]:
    """(first, last) 10 ms frame above peak-38 dB, total length — measures the take's own lead/tail silence"""
    pcm = pcm16k(ffmpeg, wav)
    n = len(pcm) // 160
    if n == 0:
        return 0.0, 0.0, 0.0
    r = np.sqrt(np.mean(pcm[:n * 160].reshape(n, 160) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(r / r.max())
    on = np.where(db > rel_db)[0]
    return float(on[0] * 0.01), float((on[-1] + 1) * 0.01), len(pcm) / 16000


def trim_take(ffmpeg: str, wav: Path, out: Path, pre: float = 0.05, post: float = 0.08) -> Path:
    """cut the take to its speech + small margins (a plain cut at measured edges, NOT silenceremove), so the pause
    between sentences is exactly the silence we insert"""
    s0, s1, tot = speech_bounds(ffmpeg, wav)
    a, b = max(0.0, s0 - pre), min(tot, s1 + post)
    if not out.exists():
        subprocess.run([ffmpeg, "-y", "-i", str(wav), "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-af",
                        f"afade=t=in:st=0:d=0.01,afade=t=out:st={max(0.0, b - a - 0.02):.3f}:d=0.02", "-ar", "48000", "-ac", "2",
                        str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return out


def sentence_mode_phrase(ph: dict, vx: "Voice", pron: dict, ffmpeg: str, audio_parts: Path, prof: dict, boost_db: float):
    """Vòng 6 (Sếp): every sentence read on its own, ALL at the same tempo; 3 takes; a take is clean when BOTH models
    (mlx large-v3-turbo + faster-whisper medium) hear every word; no clean take -> up to 3 more; still none -> the take
    with the fewest words both models mis-hear, flagged (the script is never changed)."""
    text = ph["text"]
    keys = sentence_keys(text, ph, pron)
    tts_text = apply_pronunciation(doc_ai(text, ph.get("docAI")), pron)
    first, extra = int(prof.get("takes", 3)), int(prof.get("extra_takes_if_bad", 3))
    # Sếp 18/12/2026: a sentence may ask for more extra takes ("extraTakes"), same session + tempo; capped at 9
    extra = max(extra, min(int(ph.get("extraTakes", extra)), 9))
    flow = bool(prof.get("flow_strict"))  # make_episode.py: 1 take/sentence; also re-read odd silences / odd speed
    if flow:
        extra = int(prof.get("extra_takes_if_bad", 2))  # the per-sentence extraTakes is ignored in the flow
    clean = lambda c: not c["wrong"] and not c["wrong2"] and not c["music_both"] and not c.get("odd")
    rank = lambda c: (len(c["both"]), len(c["music_both"]), len(c["miss"]) + len(c["miss2"]), len(c["wrong"]) + len(c["wrong2"]), c["wer"] + c["wer2"], c["cer"])
    cands = []
    k = 0
    while k < first + extra:
        t = vx.take(tts_text, k, boost_db)
        clip = trim_take(ffmpeg, t["wav"], audio_parts / f"trim_{Path(t['wav']).stem}.wav")
        c = {"take": k, "wav": clip, "dur": get_duration(ffmpeg, clip), **two_model_check(ffmpeg, clip, text, keys, pron)}
        c["music_both"] = music_both_wrong(ffmpeg, clip, text, pron) if not c["wrong"] and not c["wrong2"] else []
        c["odd"] = take_oddities(c, prof) if flow else []
        cands.append(c)
        k += 1
        if k >= first and any(clean(c) for c in cands):
            break
    best = min(cands, key=lambda c: (len(c.get("odd", [])) > 0, *rank(c)) if flow else rank(c))
    if flow and best.get("odd"):
        print(f"      [VOICE] still odd after {len(cands)} take(s): {best['odd']}")
    return cands, best, {"keys": [" ".join(x) for x in keys], "clean": clean(best)}


# ---------------------------------------------------------------- v5 flow voice (make_episode, Sếp duyệt 19/12/2026)
# 1 take/sentence; model 2 only when model 1 hears a word wrong; a take is re-read only when BOTH models mis-hear the
# same word (or the music mix does, or an odd pause/speed); the same word wrong in 2 reads -> the TTS spelling from
# config/tts_lexicon.json ("fallback") is tried once, else stop re-reading and flag the word for a script change.
def flow_check(ffmpeg: str, clip: Path, text: str, keys: list[list[str]], pron: dict) -> dict:
    import asr
    pcm = pcm16k(ffmpeg, clip)
    a = asr.transcribe(pcm)
    wa = list(wrong_words(text, a["text"], pron).values())
    r = {"hyp": a["text"], "words": a["words"], "hyp2": "", "wer": round(wer_vs_script(text, a["text"], pron)[0], 3), "wer2": 0.0,
         "cer": round(cer_vs_script(text, a["text"], pron), 3), "miss": missing_keys(text, a["text"], keys, pron), "miss2": [],
         "wrong": wa, "wrong2": [], "both": [], "asr_calls": 1}
    if wa:
        b = asr.transcribe(pcm, *asr.SECOND)
        r.update(hyp2=b["text"], wer2=round(wer_vs_script(text, b["text"], pron)[0], 3), miss2=missing_keys(text, b["text"], keys, pron),
                 wrong2=list(wrong_words(text, b["text"], pron).values()), both=both_wrong(text, a["text"], b["text"], pron),
                 asr_calls=2)
    return r


def music_flow(ffmpeg: str, wav: Path, text: str, pron: dict, spots: int = 1) -> tuple[list, int]:
    """the take under the music bed at -12 dB, `spots` places of the bed (voice_profile flow_music_spots, 1 since
    19/12/2026: 3 spots made 2/3 of all ASR calls); model 2 only for a spot model 1 got wrong. The places start at an
    offset fixed by the sentence text, so different sentences sample different parts of the bed."""
    import asr
    bed = _BGM["pcm"]
    if bed is None:
        return [], 0
    v = pcm16k(ffmpeg, wav).astype(np.float64)
    n = len(v)
    rv = np.sqrt(np.mean(v ** 2) + 1e-12)
    loop = np.tile(bed, int(np.ceil(2 * n / len(bed))) + 2).astype(np.float64)
    bad, calls = [], 0
    base = int(hashlib.sha1(text.encode("utf-8")).hexdigest()[:8], 16) % len(bed)
    for j in range(spots):
        off = (base + j * len(bed) // spots) % len(bed)
        m = loop[off:off + n]
        mix = (v + m * (rv / (np.sqrt(np.mean(m ** 2)) + 1e-12)) * 10 ** (-12.0 / 20)).astype(np.float32)
        a = asr.transcribe(mix)
        calls += 1
        if wrong_words(text, a["text"], pron):
            b = asr.transcribe(mix, *asr.SECOND)
            calls += 1
            bad += [w for w in both_wrong(text, a["text"], b["text"], pron) if w not in bad]
    return bad, calls


def flow_phrase(ph: dict, vx: "Voice", pron: dict, ffmpeg: str, audio_parts: Path, prof: dict, boost_db: float, pre=None):
    """pre = Future of take 0 already synthesised by the TTS pipeline thread (or None)"""
    from vi_text import lexicon_fallback
    text = ph["text"]
    keys = sentence_keys(text, ph, pron)
    tts_text = loi_vieneu(ph, pron)
    max_takes = 1 + int(prof.get("extra_takes_if_bad", 2))
    hard_cap = max_takes + int(prof.get("flow_lexicon_extra", 2))  # one more read per lexicon spelling, at most this many
    cands, note, tried = [], "", {tts_text}
    k = 0
    force = ph.get("forceTake")  # v4 thử 21/12: bản đã chọn bằng đo (đúng chữ 2 mô hình + tốc độ + cao độ), cùng phiên
    if force:
        tts_text, k, pre = force["tts"], int(force["k"]), None
        max_takes = hard_cap = k + 1
        tried = {tts_text}
    while k < max_takes:
        proc = pre.result() if (k == 0 and pre is not None) else vx.synth(tts_text, k, boost_db)
        clip = trim_take(ffmpeg, proc, audio_parts / f"trim_{Path(proc).stem}.wav")
        c = {"take": k, "wav": clip, "dur": get_duration(ffmpeg, clip), "tts_text": tts_text, **flow_check(ffmpeg, clip, text, keys, pron)}
        c["music_both"], mc = music_flow(ffmpeg, clip, text, pron, int(prof.get("flow_music_spots", 1))) if not c["both"] else ([], 0)
        c["asr_calls"] += mc
        c["odd"] = take_oddities(c, prof)
        if prof.get("_tran_tho") and tieng_giay(c["tts_text"], c["dur"]) > prof["_tran_tho"]:
            c["odd"].append(f"đọc nhanh {tieng_giay(c['tts_text'], c['dur']):.2f} tiếng/giây > {prof['_tran_tho']:.2f}")
        cands.append(c)
        k += 1
        if not c["both"] and not c["music_both"] and not c["odd"]:
            break
        if len(cands) >= 2:  # same word wrong in two reads: re-reading again is useless
            w0 = set(cands[-2]["both"] + cands[-2]["music_both"])
            same = [w for w in c["both"] + c["music_both"] if w in w0]
            if same:
                alt = lexicon_fallback(doc_ai(text, ph.get("docAI")), same, pron, tried) if k < hard_cap else None
                if alt:
                    print(f"      [VOICE] '{', '.join(same)}' sai ở 2 lần đọc -> thử cách viết từ điển: {alt}")
                    tts_text = alt
                    tried.add(alt)
                    max_takes = min(hard_cap, max(max_takes, k + 1))
                    continue
                note = (f"CẦN ĐỔI LỜI hoặc thêm từ điển: '{', '.join(same)}' sai ở 2 lần đọc"
                        + (f" (đã thử {len(tried) - 1} cách viết trong từ điển)" if len(tried) > 1 else ""))
                print(f"      [VOICE] {note}")
                break
    rank = lambda c: (len(c["both"]), len(c["music_both"]), len(c.get("odd", [])), len(c["miss"]) + len(c["miss2"]), c["wer"] + c["wer2"], c["cer"])
    best = min(cands, key=rank)
    clean = not best["both"] and not best["music_both"] and not best["odd"]
    return cands, best, {"keys": [" ".join(x) for x in keys], "clean": clean, "note": note, "tts_text": best["tts_text"],
                         "asr_calls": sum(c["asr_calls"] for c in cands)}


def take_oddities(c: dict, prof: dict) -> list[str]:
    """make_episode.py flow (1 take/sentence): a take is re-read when, besides a wrong word, it has an abnormal
    silence inside the sentence (gap between two words > flow_max_gap_sec) or a speed far from the profile
    (words/s outside +-flow_rate_tol of words_per_sec)."""
    out, w = [], c.get("words") or []
    gaps = [b[1] - a[2] for a, b in zip(w, w[1:])] if w and len(w[0]) >= 3 else []
    mx = float(prof.get("flow_max_gap_sec", 0.55))
    if gaps and max(gaps) > mx:
        out.append(f"lặng giữa câu {max(gaps):.2f} s > {mx}")
    if w and len(w[0]) >= 3:
        span = max(0.3, w[-1][2] - w[0][1])
        rate, ref, tol = len(w) / span, float(prof.get("words_per_sec", 4.73)), float(prof.get("flow_rate_tol", 0.25))
        if abs(rate / ref - 1) > tol:
            out.append(f"tốc độ {rate:.2f} từ/s lệch > {int(tol * 100)} % so với {ref}")
    return out


def _lang_trong_cau(x: np.ndarray, sr: int, thr: float = -36.0) -> list[tuple[int, int]]:
    """các đoạn lặng (mẫu đầu, mẫu cuối) nằm GIỮA câu, đo năng lượng khung 5 ms"""
    h = sr // 200
    n = len(x) // h
    m = x[:n * h].mean(axis=1) if x.ndim > 1 else x[:n * h]
    db = 20 * np.log10(np.sqrt(np.mean(m.reshape(n, h) ** 2, axis=1)) + 1e-9)
    db -= np.percentile(db, 97)
    out, s = [], None
    for q, v in enumerate(db < thr):
        if v and s is None:
            s = q
        if not v and s is not None:
            if s > 0:
                out.append((s * h, q * h))
            s = None
    return out


MEP = 0.13  # trim_take chừa 0,05 s trước + 0,08 s sau tiếng nói


def tieng_giay(spoken: str, dur: float) -> float:
    return so_tieng(spoken) / max(0.2, dur - MEP)


def chinh_nhip(ffmpeg: str, wav: Path, text: str, spoken: str, out: Path, rut: bool = True, dich: float | None = None) -> dict:
    """BỘ CHỈNH NHỊP CHUẨN (Sếp chốt 22/12/2026): kéo từng câu về đích 4,46 tiếng/giây bằng atempo trong
    khoảng 0,86–1,06 và rút lặng trong câu (chỉ dấu phẩy / hai chấm được nghỉ lâu, chỗ khác ≤ 0,09 s); lặp tới khi tốc độ
    SAU khi rút đúng đích. rut=False: chỉ atempo (dự phòng khi rút lặng làm máy nghe sai chữ)."""
    import soundfile as sf
    g = BS["giong"]
    dich, (lo, hi) = float(dich or g["dich_tieng_giay"]), g["atempo_khoang"]
    n_dau = len(re.findall(r"[,:;]", text))
    syl = so_tieng(spoken)
    tempo = max(lo, min(hi, dich / tieng_giay(spoken, get_duration(ffmpeg, wav))))
    tmp = out.with_name(out.stem + "_t.wav")
    for _ in range(4):
        subprocess.run([ffmpeg, "-loglevel", "error", "-y", "-i", str(wav), "-af", f"atempo={tempo:.4f}", "-ar", "48000", "-ac", "2", str(tmp)],
                       stdin=subprocess.DEVNULL, check=True)
        x, sr = sf.read(str(tmp))
        lang = _lang_trong_cau(x, sr)
        giu = set(sorted(lang, key=lambda z: z[0] - z[1])[:n_dau])
        parts, p, nghi, f = [], 0, [], int(0.006 * sr)
        for a, b in lang:
            mx = int((g["nghi_trong_cau_max"] if (a, b) in giu else g["nghi_cho_khac_max"]) * sr)
            if rut and b - a > mx:
                c, e = a + mx // 2, b - (mx - mx // 2)
                seg = x[p:c].copy()
                seg[-f:] *= np.linspace(1, 0, f)[:, None]
                parts.append(seg)
                p = e
                x[p:p + f] = x[p:p + f] * np.linspace(0, 1, f)[:, None]
                nghi.append(round(mx / sr, 2))
            elif b - a > 0.05 * sr:
                nghi.append(round((b - a) / sr, 2))
        parts.append(x[p:])
        y = np.concatenate(parts)
        rate = syl / max(0.2, len(y) / sr - MEP)
        if abs(rate - dich) < 0.02:
            break
        moi = max(lo, min(hi, tempo * dich / rate))
        if abs(moi - tempo) < 1e-4:
            break
        tempo = moi
    sf.write(str(out), y, sr)
    return {"wav": out, "dur": len(y) / sr, "tieng_giay": round(rate, 2), "atempo": round(tempo, 3), "nghi_trong_cau": nghi}


def nhip_cau(ffmpeg: str, best: dict, text: str, spoken: str, keys: list, pron: dict, audio_parts: Path) -> dict:
    """chỉnh nhịp bản đã chọn rồi CHÉP LỜI LẠI (mốc chữ và độ đúng lấy từ bản sau chỉnh)"""
    kq, d0 = None, float(BS["giong"]["dich_tieng_giay"])
    # máy nghe sai thanh sau khi chỉnh -> thử thêm vài tốc độ sát đích, vẫn dưới trần (22/12/2026: có câu gốc rõ, bản kéo bị nghe "hoá" ra "hoa")
    for rut, dich in ((True, d0), (False, d0), (True, d0 + 0.03), (True, d0 - 0.08), (True, d0 - 0.16), (True, d0 - 0.24), (True, d0 - 0.34)):
        out = audio_parts / f"nhip{'' if rut else '_atempo'}{'' if dich == d0 else f'_{dich:.2f}'}_{Path(best['wav']).stem}.wav"
        r = chinh_nhip(ffmpeg, Path(best["wav"]), text, spoken, out, rut, dich)
        c = {**best, **r, **flow_check(ffmpeg, out, text, keys, pron), "_goc": best, "rut_lang": rut}
        if kq is None or len(c["both"]) < len(kq["both"]):
            kq = c
        if not c["both"]:
            break
    return kq


def chia_moc(cum: list[dict], words: list[dict], goc: float, pose: str) -> list[dict]:
    """mốc từng chữ của một câu trọn -> phụ đề của từng cụm trong câu; cụm sau bắt đầu ngay khi đọc tới chữ đầu của nó"""
    ra, i = [], 0
    for k, p in enumerate(cum):
        w = words[i:i + len(p["text"].split())]
        i += len(w)
        dau = goc + (max(0.0, w[0]["start"] - 0.03))
        ra.append({"text": p["text"], "hl": p.get("hl", []), "pose": p.get("pose", pose), **({"noi": True} if k else {}),
                   "start": round(max(dau, ra[-1]["end"]) if ra else dau, 3), "end": round(goc + w[-1]["end"], 3),
                   "words": [{**x, "start": round(goc + x["start"], 3), "end": round(goc + x["end"], 3)} for x in w]})
    return ra


def khoang_nghi(ep: dict, prof: dict, seg: dict, ph: dict, idx: int) -> float:
    """lặng sau 1 câu. Nhịp chung: ~0,22 s trong mục, ~0,52 s khi sang mục. Tập cũ khai voiceTempo: như lúc dựng."""
    het_doan = idx + 1 >= len(seg["phrases"])
    if nhip_moi(ep):
        g = BS["giong"]
        if ho_v6(ep) and ph.get("goBua"):  # khuôn v6: câu tóm ý xong là nhát búa, giọng nhường chỗ
            return float(g["nghi_go_bua"])
        muc, (lo, hi) = (g["nghi_sang_muc"], g["nghi_sang_muc_khoang"]) if het_doan else (g["nghi_giua_cau"], g["nghi_giua_cau_khoang"])
        vt = next((k for k, s in enumerate(ep["segments"]) if s is seg), -1)
        sau = ep["segments"][vt + 1]["phrases"][0] if het_doan and 0 <= vt < len(ep["segments"]) - 1 else {}
        if any(c.get("type") == "khungCuoi" and c.get("kieu") in ("go_bua", "auto") for c in sau.get("cards") or []):
            muc = hi  # chỗ cho nhát búa trước lời mời: nghỉ dài nhất trong khoảng Sếp cho phép
        return min(hi, max(lo, float((seg.get("pause") if het_doan else ph.get("pauseAfter")) or muc)))
    if not het_doan:  # v3.8: pauseAfter 0.15–0.25 s between the short sentences of a segment
        lo, hi = ep.get("pauseAfterRange") or prof.get("pause_after_range", [0.15, 0.25])  # v3 thử 21/12: tập tự đặt khoảng nghỉ
        return min(hi, max(lo, float(ph.get("pauseAfter", prof.get("sentence_pause_sec", 0.2)))))
    return float(seg.get("pause", prof["segment_pause_default"]))  # end of a segment (idea change)


class Voice:
    """Lazy VieNeu + faster-whisper, take cache on disk.
    Nạp VieNeu là giữ khoá máy "voice" + "tts" (proc_slot.giu_giong) tới khi dong() hoặc tiến trình thoát."""

    def __init__(self, voice: str, tempo: float, cache: Path, fresh: bool, whisper_model: str, session: str = ""):
        self.voice, self.tempo, self.cache, self.fresh, self.session = voice, tempo, cache, fresh, session
        self.whisper_model = whisper_model
        self.ffmpeg = find_ffmpeg()
        self._tts = None
        self._asr = None
        self._nap = threading.Lock()
        self.pool = None
        cache.mkdir(parents=True, exist_ok=True)

    @property
    def tts(self):
        with self._nap:
            if self._tts is None:
                import proc_slot
                proc_slot.giu_giong()  # trước cả import: thư viện giọng cũng nặng
                try:
                    from vieneu import Vieneu
                    print(f"[TTS] Loading VieNeu-TTS (voice: {self.voice})...")
                    self._tts = Vieneu()
                except BaseException as e:
                    proc_slot.nha_giong()
                    if not isinstance(e, Exception):
                        raise
                    import kiem_tieng
                    raise RuntimeError(f"không nạp được giọng dự phòng VieNeu ({type(e).__name__}: {str(e)[:120]}). "
                                       + (f"Mô hình tải lần đầu cần mạng, chạy: {kiem_tieng.TAI}" if kiem_tieng.co_goi("vieneu") else f"Thiếu gói vieneu, {kiem_tieng.PIP}")) from e
            return self._tts

    def dong(self) -> None:
        """đưa VieNeu ra khỏi RAM rồi mới nhả khoá máy; gọi lại nhiều lần không sao, đọc tiếp thì tự nạp và khoá lại"""
        if self.pool is not None:  # luồng đọc trước còn câu chờ (khi lỗi giữa chừng) thì bỏ, không để nó nạp lại mô hình
            self.pool.shutdown(wait=True, cancel_futures=True)
        with self._nap:
            if self._tts is None:
                return
            import gc
            import proc_slot
            try:
                getattr(self._tts, "close", lambda: None)()
            finally:
                self._tts = None
                gc.collect()
                if "torch" in sys.modules and sys.modules["torch"].backends.mps.is_available():
                    sys.modules["torch"].mps.empty_cache()
                proc_slot.nha_giong()

    def doc(self, chu: str, ra: Path) -> None:
        """bước 11: VieNeu đọc ra file; lỗi thì chạy lại đúng 1 lần, vẫn lỗi thì dừng (không đổi giọng)"""
        import doi_model
        doi_model.thu_lai("giong", lambda: self.tts.save(self.tts.infer(chu, voice=self.voice), str(ra)), khoa="vieneu")

    def process(self, raw: Path, proc: Path, boost_db: float) -> None:
        if self.fresh or not proc.exists():
            raw_dur = get_duration(self.ffmpeg, raw)
            fade_out = max(0.05, raw_dur / self.tempo - 0.03)
            af = (f"atempo={self.tempo},equalizer=f=115:t=q:w=1.2:g=2.4,equalizer=f=3000:t=q:w=1.4:g=1.4,"
                  f"volume={boost_db}dB,afade=t=in:st=0:d=0.015,afade=t=out:st={fade_out:.3f}:d=0.025")
            subprocess.run([self.ffmpeg, "-y", "-i", str(raw), "-af", af, "-ar", "48000", "-ac", "2", str(proc)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    def whole(self, tts_full: str, boost_db: float) -> Path:
        """the WHOLE script read once, at one tempo (Sếp vòng 5); cached by text + voice"""
        key = hashlib.sha1(f"{tts_full}|{self.voice}|whole0".encode()).hexdigest()[:12]
        raw = self.cache / f"whole_{key}_raw.wav"
        if self.fresh or not raw.exists():
            print(f"[TTS] reading the whole script in one pass ({len(tts_full)} chars)...")
            self.doc(tts_full, raw)
        proc = self.cache / f"whole_{key}_{self.tempo}_{boost_db}.wav"
        self.process(raw, proc, boost_db)
        return proc

    def synth(self, tts_text: str, k: int, boost_db: float) -> Path:
        """TTS + tempo/EQ only (no ASR) -> processed wav; cached on disk; safe to call from the TTS pipeline thread"""
        if not hasattr(Voice, "_tts_lock"):
            Voice._tts_lock = threading.Lock()
        sess = f"|{self.session}" if self.session else ""
        key = hashlib.sha1(f"{tts_text}|{self.voice}|{k}{sess}".encode()).hexdigest()[:12]
        raw = self.cache / f"{key}_raw.wav"
        with Voice._tts_lock:
            if self.fresh or not raw.exists():
                tmp = raw.with_suffix(".part.wav")
                self.doc(tts_text, tmp)  # khoá máy nằm ở self.tts, giữ suốt lúc mô hình còn trong RAM
                tmp.replace(raw)
        proc = self.cache / f"{key}_{self.tempo}_{boost_db}.wav"
        if self.fresh or not proc.exists():
            self.process(raw, proc, boost_db)
        return proc

    def take(self, tts_text: str, k: int, boost_db: float) -> dict:
        # v3.8: every take of an episode comes from ONE recording session (voiceSession in episode.json); a new session
        # (any re-record) re-reads EVERY sentence in the same run — no mixing takes from different days
        sess = f"|{self.session}" if self.session else ""  # no voiceSession = the takes already on disk (before v3.8)
        key = hashlib.sha1(f"{tts_text}|{self.voice}|{k}{sess}".encode()).hexdigest()[:12]
        raw = self.cache / f"{key}_raw.wav"
        if self.fresh or not raw.exists():
            self.doc(tts_text, raw)
        proc = self.cache / f"{key}_{self.tempo}_{boost_db}.wav"
        if self.fresh or not proc.exists():
            raw_dur = get_duration(self.ffmpeg, raw)
            fade_out = max(0.05, raw_dur / self.tempo - 0.03)
            af = (f"atempo={self.tempo},equalizer=f=115:t=q:w=1.2:g=2.4,equalizer=f=3000:t=q:w=1.4:g=1.4,"
                  f"volume={boost_db}dB,afade=t=in:st=0:d=0.015,afade=t=out:st={fade_out:.3f}:d=0.025")
            subprocess.run([self.ffmpeg, "-y", "-i", str(raw), "-af", af, "-ar", "48000", "-ac", "2", str(proc)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        a = transcribe(self.ffmpeg, proc)  # cached by audio content + ASR model
        return {"take": k, "wav": proc, "dur": get_duration(self.ffmpeg, proc), "hyp": a["text"], "words": a["words"]}


def split_whole(ep: dict, vx: "Voice", pron: dict, audio_parts: Path, ffmpeg: str) -> dict:
    """Read the whole script once, find each sentence in it (ASR words aligned to the script) and cut the recording
    at the quietest 10 ms between two sentences. -> {(segment, phrase): {"wav", "dur"}}"""
    import difflib
    import asr
    phrases = [(seg["id"], i, ph) for seg in ep["segments"] for i, ph in enumerate(seg["phrases"])]
    tts_full = " ".join(apply_pronunciation(ph["text"], pron) for _, _, ph in phrases)
    whole = vx.whole(tts_full, 0.3)
    pcm = pcm16k(ffmpeg, whole)
    a = asr.transcribe(pcm)
    owner, ref = [], []
    for n, (_, _, ph) in enumerate(phrases):
        ws = [w for _, x in norm_display(ph["text"], pron) for w in x]
        ref += ws
        owner += [n] * len(ws)
    hyp = timed_hyp([tuple(w) for w in a["words"]], ref, pron)
    span: list[list[float]] = [[] for _ in phrases]
    sm = difflib.SequenceMatcher(None, ref, [h[0] for h in hyp], autojunk=False)
    for i0, j0, n in sm.get_matching_blocks():
        for k in range(n):
            span[owner[i0 + k]] += [hyp[j0 + k][1], hyp[j0 + k][2]]
    if any(not sp for sp in span):
        raise RuntimeError(f"whole read: sentence(s) {[n + 1 for n, sp in enumerate(span) if not sp]} not found in the transcript")
    total = len(pcm) / 16000
    rms = lambda t: float(np.sqrt(np.mean(pcm[int(t * 16000):int(t * 16000) + 160] ** 2) + 1e-12))
    cuts = [0.0]
    for n in range(len(phrases) - 1):
        lo, hi = max(span[n]), min(span[n + 1])
        if hi - lo < 0.04:
            lo, hi = hi - 0.12, hi
        grid = np.arange(lo, hi, 0.01)
        cuts.append(float(min(grid, key=rms)) if len(grid) else (lo + hi) / 2)
    cuts.append(total)
    out = {}
    for n, (sid, i, _) in enumerate(phrases):
        clip = audio_parts / f"whole_{sid}_{i}.wav"
        subprocess.run([ffmpeg, "-y", "-i", str(whole), "-ss", f"{cuts[n]:.3f}", "-to", f"{cuts[n + 1]:.3f}", "-ar", "48000", "-ac", "2",
                        str(clip)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        out[(sid, i)] = {"wav": clip, "dur": get_duration(ffmpeg, clip)}
    print(f"[TTS] whole read {total:.1f}s cut into {len(phrases)} sentences")
    return out


def pad_to(ffmpeg: str, wav: Path, lead: float, tail: float, out: Path) -> Path:
    subprocess.run([ffmpeg, "-y", "-i", str(wav), "-af", f"adelay={int(lead * 1000)}:all=1,apad=pad_dur={tail:.3f}", "-ar", "48000",
                    "-ac", "2", str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return out


def whole_mode_phrase(ph: dict, clip: dict, vx: "Voice", pron: dict, ffmpeg: str, audio_parts: Path, prof: dict):
    """version 0 = the sentence cut from the one-pass read; if a key word / number is not heard right by BOTH models
    (or WER > retake_if_wer_over), the sentence alone is read again at the SAME tempo, up to 3 versions in total.
    Retakes get the same silence before/after as the cut, so the rhythm of the one-pass read stays."""
    text = ph["text"]
    keys = key_phrases(text, ph.get("keywords", []), pron)
    v0 = {"take": "whole", **clip, **two_model_check(ffmpeg, clip["wav"], text, keys, pron)}
    cands = [v0]
    bad = lambda c: bool(c["miss"] or c["miss2"]) or c["wer"] > float(prof.get("retake_if_wer_over", 0.05))
    if bad(v0):
        w0 = v0["words"]
        lead0 = w0[0][1] if w0 else 0.1
        tail0 = max(0.05, v0["dur"] - (w0[-1][2] if w0 else v0["dur"]))
        tts_text = apply_pronunciation(text, pron)
        for k in range(1, int(prof.get("max_versions_per_sentence", 3))):
            t = vx.take(tts_text, k - 1, 0.3)
            tw = t["words"]
            lead = max(0.0, lead0 - (tw[0][1] if tw else 0.0))
            tail = max(0.0, tail0 - (t["dur"] - (tw[-1][2] if tw else t["dur"])))
            padded = pad_to(ffmpeg, t["wav"], lead, tail, audio_parts / f"retake_{Path(t['wav']).stem}_{lead:.2f}_{tail:.2f}.wav")
            c = {"take": f"retake{k}", "wav": padded, "dur": get_duration(ffmpeg, padded),
                 **two_model_check(ffmpeg, padded, text, keys, pron)}
            cands.append(c)
            if not bad(c):
                break
    best = min(cands, key=lambda c: (len(c["miss"]) + len(c["miss2"]), c["wer"], c["wer2"], c["cer"]))
    return cands, best, {"keys": [" ".join(k) for k in keys]}


def rms_lipsync(ffmpeg: str, out_voice: Path, total_dur: float, timeline: list) -> tuple[list[dict], int, float]:
    """v3.8 (upstream): beak open/closed per 30 fps frame from the loudness (librosa RMS) of the Vietnamese voice —
    silence -> closed; speech -> flaps with the voice, never held > 0.20 s (Rhubarb dropped: English-only)."""
    print("[LIPSYNC] Computing Vietnamese RMS syllable envelope (30fps, max hold 0.20s)...")
    v_proc = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(out_voice), "-ac", "1", "-ar", "22050", "-f", "f32le", "pipe:1"],
        stdout=subprocess.PIPE, check=True,
    )
    vy = np.frombuffer(v_proc.stdout, dtype=np.float32)
    rms = librosa.feature.rms(y=vy, frame_length=1024, hop_length=735, center=True)[0]
    n_frames = int(np.ceil(total_dur * 30))
    if len(rms) < n_frames:
        rms = np.pad(rms, (0, n_frames - len(rms)))
    else:
        rms = rms[:n_frames]

    cap_spans = [(c["start"], c["end"]) for s in timeline for c in s["captions"]]
    in_cap = np.array([any(a <= (i / 30.0) <= b for a, b in cap_spans) for i in range(n_frames)], dtype=bool)
    speech_vals = rms[in_cap & (rms > 0.004)]
    sil_thresh = float(max(0.012, np.percentile(speech_vals, 15))) if len(speech_vals) > 0 else 0.015
    kernel = np.ones(7, dtype=np.float32) / 7.0
    local_ma = np.convolve(rms, kernel, mode="same")

    states = []
    prev = False
    run_len = 0
    for i in range(n_frames):
        speaking_now = bool(in_cap[i] and rms[i] > sil_thresh)
        if not speaking_now:
            nxt = False
        else:
            raw_open = bool(rms[i] >= local_ma[i] * 0.94)
            if raw_open == prev:
                if run_len >= 6:  # hard anti-freeze cap: 6 frames = 0.20s
                    nxt = not prev
                else:
                    nxt = prev
            else:
                nxt = raw_open if run_len >= 3 else prev  # anti-jitter min 3 frames (~5-6 flaps/s)
        if nxt == prev:
            run_len += 1
        else:
            prev = nxt
            run_len = 1
        states.append(nxt)

    mouth_cues = []
    cur_start = 0
    for i in range(1, n_frames + 1):
        if i == n_frames or states[i] != states[cur_start]:
            mouth_cues.append({
                "start": round(cur_start / 30.0, 3),
                "end": round(i / 30.0, 3),
                "value": "D" if states[cur_start] else "X",
            })
            cur_start = i

    flaps = max(0, len(mouth_cues) - 1)
    return mouth_cues, flaps, float(in_cap.sum() / 30.0)


def nen_nhac(ffmpeg: str, episode_json: Path, ep: dict) -> None:
    """đoạn nhạc của tập để nghe thử giọng trên nền nhạc. Chưa có giọng nên cắt theo độ dài ước lượng; cùng bài, cùng giây bắt đầu với bản trộn"""
    nhac.chuan_bi(episode_json, ep)
    set_music_bed(ffmpeg, nhac.cat(ffmpeg, ep, nhac.uoc_dai(ep)))


def them_phay(ep_id: str, so):
    """người viết thêm dấu phẩy ở chỗ lấy hơi cho câu đọc nhanh -> hàm nhận [(câu, bản đang gửi)], trả {câu: bản mới}. Người viết là tay hay lỗi thì trả rỗng (vẫn đọc lại được)"""
    import doi_model as DM
    lan = [0]

    def lam(ds: list[tuple[str, str]]) -> dict:
        if os.environ.get("VH_WRITER") == "manual":
            return {}
        lan[0] += 1
        de = ("Giọng máy đọc quá nhanh các câu dưới. Với MỖI câu, chép lại đúng nguyên từng chữ và thêm một hoặc hai dấu phẩy ở chỗ người nói tự nhiên lấy hơi "
              "(vd \"Pha trà thế này.\" -> \"Pha trà, thế này.\"). Không thêm, bớt, đổi chữ nào. Khác với bản đang dùng.\n"
              + "\n".join(f"{i}. {b}" for i, (_, b) in enumerate(ds, 1)) + "\n\nTrả về JSON: {\"cau\": [{\"so\": 1, \"viet\": \"...\"}]}")
        try:
            kq = DM.chay_buoc("sua_dung", lambda m: DM.hoi(m, de, f"doc_som_{lan[0]}", ep_id, timeout=300), so=so, ten=f"doc_som_{lan[0]}")
            return {ds[int(x["so"]) - 1][0]: re.sub(r"\s+", " ", str(x["viet"])).strip() for x in (kq.get("parsed") or {}).get("cau") or [] if 0 < int(x["so"]) <= len(ds)}
        except (DM.DungModel, KeyError, TypeError, ValueError) as e:
            print(f"[GIỌNG] chưa thêm được dấu phẩy ({e}), đọc lại như cũ")
            return {}
    return lam


def doc_som(episode_json: Path, work_dir: Path) -> dict:
    """đọc và nghe lại cả bài khi mới có lời đã khoá (chưa có cảnh, chưa có nhạc) -> {"cach": {câu: bản gửi giọng}, "luot"} hoặc {"vieneu": True}. Bản đọc đạt nằm trong bộ đệm, lần dựng dùng lại"""
    ep = json.loads(episode_json.read_text(encoding="utf-8-sig"))
    if giong_cua(ep) != "eleven":
        return {"vieneu": True}
    import kiem_tieng
    loi = loi_doc_ai(ep) + (kiem_tieng.chan(ep, nhac_nen=False) or kiem_tieng.tai_whisper())
    if loi:
        raise GE.GiongTruot("chưa đọc câu nào. " + " · ".join(loi))
    return doc_eleven(episode_json, work_dir, som=True) or {"vieneu": True}


def doc_eleven(episode_json: Path, work_dir: Path, fresh: bool = False, som: bool = False) -> dict | None:
    """giọng chính đọc cả bài. None = tập này đọc bằng VieNeu: khai tên giọng VieNeu, hoặc không tạo được giọng chính (lý do nằm trong sổ của tập).
    Chạy TRƯỚC khoá máy "voice": khoá đó chỉ để giữ chỗ cho VieNeu."""
    import asr
    import doi_model as DM
    ep = json.loads(episode_json.read_text(encoding="utf-8-sig"))
    if giong_cua(ep) != "eleven":
        return None
    prof, pron, ffmpeg, so = load_profile(), load_pron(ep), find_ffmpeg(), DM.so_tap(ep["id"])
    if not som:
        nen_nhac(ffmpeg, episode_json, ep)  # nhạc lỗi thì dừng ở đây, chưa tốn credit
    cau, nhip = [], {k: v for k, v in ep.items() if k != "voiceTempo"}  # voiceTempo là hệ số của giọng VieNeu ở tập cũ
    for seg in ep["segments"]:
        for ph, vt in gop_cau(seg["phrases"]):  # câu dài chia nhiều cụm phụ đề: giọng vẫn đọc nguyên câu
            idx = vt[-1]
            cau.append({"text": ph["text"], "tts": GE.loi_gui(ph), "keys": sentence_keys(ph["text"], ph, pron), "nghi": khoang_nghi(nhip, prof, seg, ph, idx)})

    def kiem(wav: Path, c: dict) -> dict:  # cùng phép nghe lại với bản đọc VieNeu 1 bản/câu
        r = flow_check(ffmpeg, wav, c["text"], c["keys"], pron)
        r["music_both"], them = music_flow(ffmpeg, wav, c["text"], pron, int(prof.get("flow_music_spots", 1))) if not r["both"] else ([], 0)
        return {**r, "asr_calls": r["asr_calls"] + them}

    tu_luot = 0
    if fresh:  # đọc mới hoàn toàn: thử lại từ giọng chính, bỏ qua bản đã có (vẫn giữ trên đĩa)
        so.ghi(viec="tu_dau", buoc="giong")
        m = DM.chinh("giong")
        tu_luot = max([-1, *GE.ban_co(GE.kho(" ".join(c["tts"] for c in cau), m, giong_doc("eleven")))]) + 1
    audio_parts = work_dir / "audio_parts"
    audio_parts.mkdir(parents=True, exist_ok=True)
    if som:
        phay = them_phay(ep["id"], so)
        return DM.chay_buoc("giong", lambda m: GE.doc_som(cau, m, so, ffmpeg, pron, lambda w: asr.transcribe(pcm16k(ffmpeg, w)), kiem, audio_parts, phay)
                            if m.cong_cu == "elevenlabs" else {"vieneu": True}, so)
    kq = DM.chay_buoc("giong", lambda m: GE.doc_ca_bai(cau, m, so, ffmpeg, pron, lambda w: asr.transcribe(pcm16k(ffmpeg, w)), kiem, audio_parts, tu_luot)
                      if m.cong_cu == "elevenlabs" else {"vieneu": True}, so)
    return None if "vieneu" in kq else kq


_PHIEN = threading.RLock()  # khoá "voice" tính theo tiến trình, nên 2 luồng cùng tiến trình xếp hàng ở đây


def build_audio_pack(episode_json: Path, active_src_dir: Path, active_pub_dir: Path, work_dir: Path,
                     fresh: bool = False, takes: int | None = None) -> dict:
    """Giọng của MỘT tập trong MỘT phiên liền (luật Sếp): khi chạy 2–3 tập cùng lúc, cả khâu giọng của tập này giữ
    khoá máy "voice" (1 tập một lúc) — không đọc xen kẽ câu của tập khác, không chia câu ra nhiều tiến trình.
    Xong khâu giọng (kể cả khi lỗi) thì đưa VieNeu ra khỏi RAM rồi mới nhả khoá, nên lúc render không ôm mô hình."""
    from proc_slot import slot
    ep = json.loads(episode_json.read_text(encoding="utf-8-sig"))
    loi = loi_doc_ai(ep) + loi_asr_alias(ep)
    if loi:
        raise GE.GiongTruot("chưa đọc câu nào. " + " · ".join(loi))
    import kiem_tieng
    loi = kiem_tieng.chan(ep, nhac_nen=False) or kiem_tieng.tai_whisper()  # đủ máy nghe lại rồi mới đọc, khỏi tốn credit cho bản không kiểm được
    if loi:
        raise GE.GiongTruot("máy chưa đủ đồ làm tiếng, chưa đọc câu nào. " + " · ".join(loi))
    ca_bai = doc_eleven(episode_json, work_dir, fresh)
    if ca_bai:  # giọng chính gọi qua mạng, không nạp VieNeu nên không cần khoá máy
        return _build_audio_pack(episode_json, active_src_dir, active_pub_dir, work_dir, fresh, takes, ca_bai=ca_bai)
    with _PHIEN, slot("voice", 1):
        mo: list[Voice] = []
        try:
            return _build_audio_pack(episode_json, active_src_dir, active_pub_dir, work_dir, fresh, takes, mo=mo)
        finally:
            for vx in mo:
                vx.dong()


def _build_audio_pack(episode_json: Path, active_src_dir: Path, active_pub_dir: Path, work_dir: Path,
                      fresh: bool = False, takes: int | None = None, ca_bai: dict | None = None, mo: list | None = None) -> dict:
    """ca_bai: bản đọc cả bài của giọng chính (doc_eleven); None = đọc từng câu bằng VieNeu. mo: chỗ ghi mô hình đã mở để người gọi đóng"""
    prof = load_profile()
    ffmpeg = find_ffmpeg()
    ep = json.loads(episode_json.read_text(encoding="utf-8-sig"))
    pron = load_pron(ep)
    if ho_v6(ep):  # khuôn v6 luôn đọc theo luồng 1 bản/câu, kể cả khi người viết quên khai (thiếu thì trước đây rơi về 3 bản/câu)
        ep.setdefault("voiceTakes", 1)
    if ep.get("voiceTakes"):  # make_episode.py flow: 1 take/sentence, at most voiceRetakes re-reads of a bad one
        prof.update({"takes": int(ep["voiceTakes"]), "extra_takes_if_bad": int(ep.get("voiceRetakes", 2)), "flow_strict": True})
    n_takes = int(takes or prof["takes"])  # first pass: 1 take per sentence (voice_profile "takes")
    retake_wer = float(prof.get("retake_if_wer_over", 0.05))
    extra = int(prof["extra_takes_if_bad"])

    # Sếp chốt 22/12/2026: mặc định = nhịp chuẩn (từng câu về 4,46 tiếng/giây). Tập cũ khai "voiceTempo" -> 1 hệ số như lúc dựng
    chinh = nhip_moi(ep)
    tempo = 1.0 if chinh else float(ep["voiceTempo"])
    if chinh:  # bản đọc nhanh tới mức atempo 0,86 không kéo nổi về trần thì đọc lại
        prof["_tran_tho"] = float(BS["giong"]["tran_tieng_giay"]) / float(BS["giong"]["atempo_khoang"][0])
    audio_parts = work_dir / "audio_parts"
    audio_parts.mkdir(parents=True, exist_ok=True)
    nen_nhac(ffmpeg, episode_json, ep)
    active_src_dir.mkdir(parents=True, exist_ok=True)
    active_pub_dir.mkdir(parents=True, exist_ok=True)
    vx = Voice(ten_vieneu(ep), tempo, audio_parts / "takes", fresh, prof["whisper_model"], str(ep.get("voiceSession", "")))
    if mo is not None:
        mo.append(vx)  # build_audio_pack đóng mô hình

    parts: list[Path] = []
    timeline, report = [], []
    import khuon6
    # khuôn v6: chừa chỗ cho búa mở màn; tập cũ ghi búa cuối thì vào lời như lúc dựng
    fc = khuon6.tim_canh(episode_json)
    mo_man = bua_dau_v5(ep) or ho_v6(ep) and not khuon6.bua_cuoi(ep, json.loads(fc.read_text(encoding="utf-8")) if fc.exists() else None)
    lead = float(BS["cu"]["bua_dau"]["cau_1"] if mo_man else prof["lead_sec"])
    cursor = lead
    lead_p = audio_parts / "_lead.wav"
    make_silence(ffmpeg, lead_p, lead)
    parts.append(lead_p)

    mode = prof.get("voice_mode", "sentence")
    whole_mode, sentence_mode = mode == "whole" and not ca_bai, mode == "sentence" or bool(ca_bai)
    if whole_mode and not prof.get("allow_whole_read"):
        raise SystemExit("voice_mode 'whole' (the whole script in one breath) is forbidden by v3.8 — use 'sentence'")
    if not sentence_mode and any(p.get("noi") for s in ep["segments"] for p in s["phrases"]):
        raise SystemExit("câu dài chia cụm chỉ chạy với voice_mode 'sentence'")
    all_phr = [(seg["id"], vt[0]) for seg in ep["segments"] for _, vt in gop_cau(seg["phrases"])]
    clips: dict[tuple[str, int], dict] = {}
    if whole_mode:
        clips = split_whole(ep, vx, pron, audio_parts, ffmpeg)
    flow = bool(prof.get("flow_strict")) and sentence_mode
    pre: dict = {}
    pool = None
    if flow and not ca_bai:  # TTS pipeline: take 0 of every sentence is synthesised ahead while the main thread transcribes
        from concurrent.futures import ThreadPoolExecutor
        pool = ThreadPoolExecutor(max_workers=1)
        for seg in ep["segments"]:
            for ph, (i, *_) in gop_cau(seg["phrases"]):
                pre[(seg["id"], i)] = pool.submit(vx.synth, loi_vieneu(ph, pron), 0,
                                                  seg.get("boost_db", 0.3))
        vx.pool = pool
    import time as _time
    t_voice0, asr_calls = _time.time(), 0
    for seg in ep["segments"]:
        seg_start = cursor
        captions = []
        boost_db = seg.get("boost_db", 0.3)
        for ph, vt in gop_cau(seg["phrases"]):
            idx = vt[0]
            text = ph["text"]
            tts_text = loi_vieneu(ph, pron)
            cands = []
            if sentence_mode:
                if ca_bai:
                    best = ca_bai["cau"][len(report)]
                    cands, info = [best], {"keys": [" ".join(k) for k in sentence_keys(text, ph, pron)], "clean": True}
                    tts_text, asr_calls = GE.loi_gui(ph), asr_calls + best["asr_calls"]
                elif flow:
                    cands, best, info = flow_phrase(ph, vx, pron, ffmpeg, audio_parts, prof, boost_db, pre.get((seg["id"], idx)))
                    tts_text, asr_calls = info["tts_text"], asr_calls + info["asr_calls"]
                else:
                    cands, best, info = sentence_mode_phrase(ph, vx, pron, ffmpeg, audio_parts, prof, boost_db)
                if chinh and not ca_bai:
                    best = nhip_cau(ffmpeg, best, text, tts_text, [k.split() for k in info["keys"]], pron, audio_parts)
                    info["clean"] = info["clean"] and not best["both"]
                    if best["tieng_giay"] > BS["giong"]["tran_tieng_giay"] + 0.02:
                        info["note"] = f"{info.get('note', '')} · còn {best['tieng_giay']} tiếng/giây > trần dù đã atempo {best['atempo']}".strip(" ·")
                words, matched = align_caption(text, [tuple(w) for w in best["words"]], best["dur"], pron)
                deviate = not info["clean"]
                flag = f"BOTH_MODELS_WRONG {best['both']}" if best["both"] else (f"MUSIC_BOTH_WRONG {best['music_both']}" if best["music_both"] else ("ONE_MODEL_WRONG" if deviate else ""))
                print(f"  [{seg['id']}#{idx}] takes={[(c['take'], c['wrong'], c['wrong2']) + ((c['music_both'],) if c['music_both'] else ()) for c in cands]} -> take {best['take']} {flag}"
                      f"\n      script: {text}\n      mlx   : {best['hyp']}\n      fw    : {best['hyp2']}")
                report.append({
                    "segment": seg["id"], "phrase": idx, "so_cum": len(vt), "text": text, "tts_text": tts_text, "keys": info["keys"],
                    "takes": [{"take": c["take"], "wer": c["wer"], "wer2": c["wer2"], "cer": c["cer"], "hyp": c["hyp"], "hyp2": c["hyp2"],
                               "wrong_mlx": c["wrong"], "wrong_fw": c["wrong2"], "both_wrong": c["both"],
                               "missing_keys_mlx": c["miss"], "missing_keys_fw": c["miss2"], "dur": round(c["dur"], 3)} for c in cands],
                    "chosen": best["take"], "chosen_index": cands.index(best.get("_goc", best)), "tieng_giay": best.get("tieng_giay"), "atempo": best.get("atempo"), "nghi_trong_cau": best.get("nghi_trong_cau"), "wer": best["wer"], "wer_fw": best["wer2"],
                    "heard": best["hyp"], "heard_fw": best["hyp2"], "both_wrong": best["both"], "word_match": round(matched, 3),
                    "all_takes_deviate": bool(best["both"]), "one_model_wrong": deviate and not best["both"],
                    "n_takes": len(cands), "odd": best.get("odd", []), "music_both": best.get("music_both", []),
                    "note": info.get("note", ""), "clip": str(best["wav"]),
                })
                captions += chia_moc([seg["phrases"][i] for i in vt], words, cursor, seg.get("pose", "pointing"))
                parts.append(best["wav"])
                cursor += best["dur"]
                last = (seg["id"], idx) == all_phr[-1]
                if ca_bai and not last:  # chỗ nghỉ tự nhiên nằm sẵn trong bản đọc, chỉ chèn phần còn thiếu
                    if best["them"]:
                        gap_p = audio_parts / f"_gap_{best['them']:.3f}.wav"
                        make_silence(ffmpeg, gap_p, best["them"])
                        parts.append(gap_p)
                        cursor += best["them"]
                    continue
                if last:
                    gap = float(prof.get("final_pause_sec", 0.3))
                else:
                    gap = khoang_nghi(ep, prof, seg, ph, vt[-1])
                gap -= 0.13  # the trimmed clips keep 0.05 s before + 0.08 s after the speech
                gap_p = audio_parts / f"_gap_{gap:.3f}.wav"
                make_silence(ffmpeg, gap_p, gap)
                parts.append(gap_p)
                cursor += gap
                continue
            if whole_mode:
                cands, best, info = whole_mode_phrase(ph, clips[(seg["id"], idx)], vx, pron, ffmpeg, audio_parts, prof)
                words, matched = align_caption(text, [tuple(w) for w in best["words"]], best["dur"], pron)
                deviate = bool(best["miss"] or best["miss2"])
                flag = "KEY_WORDS_STILL_WRONG" if deviate else ""
                print(f"  [{seg['id']}#{idx}] versions={[(c['take'], c['wer'], c['miss'], c['miss2']) for c in cands]} -> "
                      f"{best['take']} {flag}\n      script: {text}\n      mlx   : {best['hyp']}\n      fw    : {best['hyp2']}")
                report.append({
                    "segment": seg["id"], "phrase": idx, "text": text, "tts_text": tts_text, "keys": info["keys"],
                    "takes": [{"take": c["take"], "wer": c["wer"], "wer2": c["wer2"], "cer": c["cer"], "hyp": c["hyp"], "hyp2": c["hyp2"],
                               "missing_keys_mlx": c["miss"], "missing_keys_fw": c["miss2"], "dur": round(c["dur"], 3)} for c in cands],
                    "chosen": best["take"], "chosen_index": cands.index(best), "wer": best["wer"], "heard": best["hyp"],
                    "heard_fw": best["hyp2"], "word_match": round(matched, 3), "all_takes_deviate": deviate,
                })
                # caption = speech span inside the clip (the clip keeps the natural pauses of the one-pass read)
                captions.append({
                    "text": text, "hl": ph.get("hl", []), "pose": ph.get("pose", seg.get("pose", "pointing")),
                    "start": round(cursor + max(0.0, words[0]["start"] - 0.05), 3), "end": round(cursor + words[-1]["end"], 3),
                    "words": [{**w, "start": round(cursor + w["start"], 3), "end": round(cursor + w["end"], 3)} for w in words],
                })
                parts.append(best["wav"])
                cursor += best["dur"]
                continue

            k = 0
            limit = n_takes
            while k < limit:
                t = vx.take(tts_text, k, boost_db)
                t["wer"] = round(wer_vs_script(text, t["hyp"], pron)[0], 3)
                t["cer"] = round(cer_vs_script(text, t["hyp"], pron), 3)
                cands.append(t)
                k += 1
                if k == limit and limit == n_takes and min(c["wer"] for c in cands) > retake_wer:
                    limit += extra  # only a sentence that came out wrong gets a few more takes
            best = min(cands, key=lambda c: (c["wer"], c["cer"], c["take"]))
            words, matched = align_caption(text, [tuple(w) for w in best["words"]], best["dur"], pron)
            deviate = all(c["wer"] > prof["take_deviates_wer"] for c in cands)
            flag = "ALL_TAKES_DEVIATE" if deviate else ""
            print(f"  [{seg['id']}#{idx}] WER takes={[c['wer'] for c in cands]} -> take {best['take']} "
                  f"({best['wer']}) {flag}\n      script: {text}\n      heard : {best['hyp']}")
            report.append({
                "segment": seg["id"], "phrase": idx, "text": text, "tts_text": tts_text,
                "takes": [{"take": c["take"], "wer": c["wer"], "cer": c["cer"], "hyp": c["hyp"], "dur": round(c["dur"], 3)} for c in cands],
                "chosen": best["take"], "wer": best["wer"], "heard": best["hyp"],
                "word_match": round(matched, 3), "all_takes_deviate": deviate,
            })
            dur = best["dur"]
            captions.append({
                "text": text,
                "hl": ph.get("hl", []),
                "pose": ph.get("pose", seg.get("pose", "pointing")),
                "start": round(cursor, 3),
                "end": round(cursor + dur, 3),
                "words": [{**w, "start": round(cursor + w["start"], 3), "end": round(cursor + w["end"], 3)} for w in words],
            })
            parts.append(best["wav"])
            cursor += dur
            gap = float(ph.get("pauseAfter", 0.0))
            if gap > 0:
                gap_p = audio_parts / f"{seg['id']}_{idx}_gap.wav"
                make_silence(ffmpeg, gap_p, gap)
                parts.append(gap_p)
                cursor += gap

        if not whole_mode and not sentence_mode:  # whole: the reader's own pauses; sentence: fixed pause per sentence
            pause_sec = float(seg.get("pause", prof["segment_pause_default"]))
            pause_p = audio_parts / f"{seg['id']}_pause.wav"
            make_silence(ffmpeg, pause_p, pause_sec)
            parts.append(pause_p)
            cursor += pause_sec
        timeline.append({"id": seg["id"], "pose": seg.get("pose", "pointing"),
                         "start": round(seg_start, 3), "end": round(cursor, 3), "captions": captions})

    concat_txt = audio_parts / "_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in parts), encoding="utf-8")
    raw_wav = audio_parts / "_raw_full.wav"
    subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), str(raw_wav)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    out_voice = active_pub_dir / "voice.mp3"
    subprocess.run([ffmpeg, "-y", "-i", str(raw_wav), "-af", f"loudnorm=I={BS['video']['do_to_lufs']}:TP=-2.0:LRA=7", "-ar", "48000",
                    "-b:a", "192k", str(out_voice)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    total_dur = get_duration(ffmpeg, out_voice)

    speech = sum(r["takes"][r.get("chosen_index", r["chosen"])]["dur"] for r in report)
    nwords = sum(len(c["words"]) for s in timeline for c in s["captions"])
    timings_obj = {"totalDuration": round(total_dur, 3), "speechEnd": round(cursor, 3), "segments": timeline}
    (active_src_dir / "timings.json").write_text(json.dumps(timings_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    wers = [r["wer"] for r in report]
    summary = {
        "episode": ep["id"], "voice_total_sec": round(total_dur, 2), "speech_sec": round(speech, 2),
        "words": nwords, "words_per_sec_speech": round(nwords / max(speech, 0.1), 2),
        "mean_wer": round(float(np.mean(wers)), 3), "max_wer": max(wers),
        "phrases_all_takes_deviate": [f"{r['segment']}#{r['phrase']}" for r in report if r["all_takes_deviate"]],
        "phrase_wer_max_gate": prof["phrase_wer_max"],
        "voice_sec": round(_time.time() - t_voice0, 1), "flow": flow, "asr_calls": asr_calls,
        "takes_total": sum(r.get("n_takes", len(r["takes"])) for r in report),
        "sentences_reread": sum(1 for r in report if r.get("n_takes", len(r["takes"])) > 1),
        "need_script_change": [r["note"] for r in report if r.get("note")],
        "cau_co_AI": [i + 1 for i, r in enumerate(report) if dem_ai(r["text"])],  # máy không kiểm chắc được, cần người nghe
        "giong": GE.tom_tat(doi_model.so_tap(ep["id"]), ep, ca_bai),
    }
    if pool is not None:
        pool.shutdown(wait=False)
    (work_dir / "voice_report.json").write_text(json.dumps({"summary": summary, "phrases": report}, ensure_ascii=False, indent=2),
                                                encoding="utf-8")

    mouth_cues, flaps, speech_sec = rms_lipsync(ffmpeg, out_voice, total_dur, timeline)
    lipsync_out = active_src_dir / "lipsync.json"
    lipsync_out.write_text(json.dumps({"metadata": {"method": "librosa RMS (v3.8 upstream), max hold 0.20 s"}, "mouthCues": mouth_cues},
                                      indent=1), encoding="utf-8")
    print(f"[LIPSYNC] Done: {flaps} transitions / {speech_sec:.1f}s speech = {flaps/max(speech_sec,1):.2f} flaps/sec (max hold <= 0.20s)")

    bgm_rel = ep["bgmFile"]
    proc = subprocess.run([ffmpeg, "-v", "error", "-i", str(nhac.cat(ffmpeg, ep, total_dur)), "-t", str(int(total_dur) + 8), "-ac", "1",
                           "-ar", "22050", "-f", "f32le", "pipe:1"], stdout=subprocess.PIPE, check=True)
    y = np.frombuffer(proc.stdout, dtype=np.float32)
    tempo_bpm, beat_frames = librosa.beat.beat_track(y=y, sr=22050, units="frames")
    bpm = float(tempo_bpm[0]) if hasattr(tempo_bpm, "__len__") else float(tempo_bpm)
    if bpm < 60.0:
        print(f"[WARN_BGM_NO_BEAT] BGM '{bgm_rel}' BPM={bpm:.1f} < 60 (no clear rhythm).")
    beat_times = librosa.frames_to_time(beat_frames, sr=22050)
    downbeats_frame = [int(round(t * 30)) for i, t in enumerate(beat_times) if i % 4 == 0]
    (active_src_dir / "beats.json").write_text(json.dumps({"bpm": round(bpm, 1), "downbeats_frame": downbeats_frame}, indent=2),
                                               encoding="utf-8")

    print(f"[OK] Voice {total_dur:.2f}s | speech {speech:.2f}s | {summary['words_per_sec_speech']} words/s | "
          f"mean WER {summary['mean_wer']} max {summary['max_wer']}")
    if summary["phrases_all_takes_deviate"]:
        print(f"[WARN] All takes deviate from the script in: {summary['phrases_all_takes_deviate']} (see voice_report.json)")
    return timings_obj


def main():
    ap = argparse.ArgumentParser(description="Voice (Quoc Thinh, or VieNeu takes) + whisper selection + word timings + lipsync + beats")
    ap.add_argument("episode_json")
    ap.add_argument("--fresh-tts", action="store_true", help="đọc mới hoàn toàn: thử lại từ giọng chính, bỏ qua bản đọc đã lưu. Tốn thêm credit ElevenLabs")
    ap.add_argument("--takes", type=int, help="takes per phrase (default from config/voice_profile.json)")
    ap.add_argument("--out-dir", help="write voice.mp3/timings/lipsync/beats here (src/ + public/) instead of active_episode "
                                      "— warms the take/ASR cache for a later build (make_batch voice lane, measurements)")
    ap.add_argument("--flow", action="store_true", help="force the make_episode voice flow (voiceTakes 1, voiceRetakes 2)")
    ap.add_argument("--session", help="override voiceSession (a new session = every sentence read fresh; for measuring)")
    ap.add_argument("--work-dir", help="override outputs/<id>/_work (measurements without touching the episode's takes)")
    ap.add_argument("--doc-som", type=Path, metavar="KQ.json", help="chỉ đọc và nghe lại lời vừa khoá, chưa cần cảnh và nhạc; ghi cách viết đã dùng ra file này")
    a = ap.parse_args()
    ep_path = Path(a.episode_json).resolve()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    if a.flow or a.session:
        import tempfile
        if a.flow:
            ep.setdefault("voiceTakes", 1)
            ep.setdefault("voiceRetakes", 2)
        if a.session:
            ep["voiceSession"] = a.session
        tmp = Path(tempfile.mkdtemp(prefix="ep_", dir=str(vh_paths.out_root() / ep["id"]))) / "episode.json"
        tmp.write_text(json.dumps(ep, ensure_ascii=False), encoding="utf-8")
        ep_path = tmp
    if a.out_dir:
        src, pub = Path(a.out_dir) / "src", Path(a.out_dir) / "public"
    else:
        import active  # thư mục riêng của tập (chạy nhiều tập cùng lúc không đè nhau)
        src, pub = active.src_dir(ep["id"]), active.pub_dir(ep["id"])
    work = Path(a.work_dir) if a.work_dir else vh_paths.out_root() / ep["id"] / "_work"
    try:
        if a.doc_som:
            a.doc_som.write_text(json.dumps(doc_som(ep_path, work), ensure_ascii=False, indent=1), encoding="utf-8")
            return
        build_audio_pack(ep_path, src, pub, work, fresh=a.fresh_tts, takes=a.takes)
    except (doi_model.DungModel, nhac.LoiNhac) as e:
        sys.exit(f"[STOP] {e}")


if __name__ == "__main__":
    main()

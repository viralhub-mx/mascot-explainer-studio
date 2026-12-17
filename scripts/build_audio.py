#!/usr/bin/env python3
"""
build_audio.py — Voice pack for one episode (schema v2).

For every phrase (= one sentence / beat):
  1. text -> pronunciation dictionary (config/pronunciation_vi.json, TTS input only)
  2. voice_mode "sentence" (default, vòng 6): VieNeu-TTS reads each sentence on its own, all at ONE tempo, 3 takes;
     a take is clean when BOTH ASR models (mlx turbo + faster-whisper medium) hear every word; none clean -> up to
     "extra_takes_if_bad" more; takes are trimmed to speech and joined with a fixed pause (sentence_pause_sec).
     ("whole" = one-pass read cut per sentence, vòng 5, not the default.)
  3. faster-whisper (medium, int8) transcribes every take with word timestamps
  4. the take whose transcript is closest to the script (WER, numbers/aliases normalized) wins
  5. script words get start/end times from the chosen take (anchors for the visuals)

Outputs:
  remotion-app/public/active_episode/voice.mp3     loudnorm -14.5 LUFS
  remotion-app/src/active_episode/timings.json     segments -> captions -> words[{w,n,start,end}]
  remotion-app/src/active_episode/lipsync.json     Rhubarb mouth cues
  remotion-app/src/active_episode/beats.json       BGM downbeats
  outputs/<id>/_work/voice_report.json             WER of every take, chosen take, warnings

Takes are cached by (tts text, voice, take no.) in outputs/<id>/_work/audio_parts/takes/ so a rebuild
after a layout fix does not re-roll the voice. --fresh-tts ignores the cache.
"""
import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vi_text import (align_caption, apply_alias, apply_pronunciation, both_wrong, cer_vs_script, expand_numbers,  # noqa: E402
                     load_pron, norm_display, timed_hyp, tokenize, wer_vs_script, wrong_words)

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


def find_rhubarb() -> Path:
    exe = "rhubarb.exe" if "windows" in platform.system().lower() else "rhubarb"
    p = ROOT / "tools" / "rhubarb" / exe
    if not p.exists():
        raise FileNotFoundError(f"Rhubarb not found at {p}. Run: python scripts/setup_tools.py")
    return p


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
    tts_text = apply_pronunciation(text, pron)
    first, extra = int(prof.get("takes", 3)), int(prof.get("extra_takes_if_bad", 3))
    clean = lambda c: not c["wrong"] and not c["wrong2"]
    rank = lambda c: (len(c["both"]), len(c["miss"]) + len(c["miss2"]), len(c["wrong"]) + len(c["wrong2"]), c["wer"] + c["wer2"], c["cer"])
    cands = []
    k = 0
    while k < first + extra:
        t = vx.take(tts_text, k, boost_db)
        clip = trim_take(ffmpeg, t["wav"], audio_parts / f"trim_{Path(t['wav']).stem}.wav")
        cands.append({"take": k, "wav": clip, "dur": get_duration(ffmpeg, clip), **two_model_check(ffmpeg, clip, text, keys, pron)})
        k += 1
        if k >= first and any(clean(c) for c in cands):
            break
    best = min(cands, key=rank)
    return cands, best, {"keys": [" ".join(x) for x in keys], "clean": clean(best)}


class Voice:
    """Lazy VieNeu + faster-whisper, take cache on disk."""

    def __init__(self, voice: str, tempo: float, cache: Path, fresh: bool, whisper_model: str):
        self.voice, self.tempo, self.cache, self.fresh = voice, tempo, cache, fresh
        self.whisper_model = whisper_model
        self.ffmpeg = find_ffmpeg()
        self._tts = None
        self._asr = None
        cache.mkdir(parents=True, exist_ok=True)

    @property
    def tts(self):
        if self._tts is None:
            from vieneu import Vieneu
            print(f"[TTS] Loading VieNeu-TTS (voice: {self.voice})...")
            self._tts = Vieneu()
        return self._tts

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
            self.tts.save(self.tts.infer(tts_full, voice=self.voice), str(raw))
        proc = self.cache / f"whole_{key}_{self.tempo}_{boost_db}.wav"
        self.process(raw, proc, boost_db)
        return proc

    def take(self, tts_text: str, k: int, boost_db: float) -> dict:
        key = hashlib.sha1(f"{tts_text}|{self.voice}|{k}".encode()).hexdigest()[:12]
        raw = self.cache / f"{key}_raw.wav"
        if self.fresh or not raw.exists():
            self.tts.save(self.tts.infer(tts_text, voice=self.voice), str(raw))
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


def build_audio_pack(episode_json: Path, active_src_dir: Path, active_pub_dir: Path, work_dir: Path,
                     fresh: bool = False, takes: int | None = None) -> dict:
    prof = load_profile()
    pron = load_pron()
    ffmpeg = find_ffmpeg()
    rhubarb = find_rhubarb()
    ep = json.loads(episode_json.read_text(encoding="utf-8-sig"))
    n_takes = int(takes or prof["takes"])  # first pass: 1 take per sentence (voice_profile "takes")
    retake_wer = float(prof.get("retake_if_wer_over", 0.05))
    extra = int(prof["extra_takes_if_bad"])

    tempo = float(ep.get("voiceTempo", 0.99))
    audio_parts = work_dir / "audio_parts"
    audio_parts.mkdir(parents=True, exist_ok=True)
    active_src_dir.mkdir(parents=True, exist_ok=True)
    active_pub_dir.mkdir(parents=True, exist_ok=True)
    vx = Voice(ep.get("voice", "Hải Đăng"), tempo, audio_parts / "takes", fresh, prof["whisper_model"])

    parts: list[Path] = []
    timeline, report = [], []
    lead = float(prof["lead_sec"])
    cursor = lead
    lead_p = audio_parts / "_lead.wav"
    make_silence(ffmpeg, lead_p, lead)
    parts.append(lead_p)

    mode = prof.get("voice_mode", "sentence")
    whole_mode, sentence_mode = mode == "whole", mode == "sentence"
    all_phr = [(seg["id"], i) for seg in ep["segments"] for i in range(len(seg["phrases"]))]
    clips: dict[tuple[str, int], dict] = {}
    if whole_mode:
        clips = split_whole(ep, vx, pron, audio_parts, ffmpeg)
    for seg in ep["segments"]:
        seg_start = cursor
        captions = []
        boost_db = seg.get("boost_db", 0.3)
        for idx, ph in enumerate(seg["phrases"]):
            text = ph["text"]
            tts_text = apply_pronunciation(text, pron)
            cands = []
            if sentence_mode:
                cands, best, info = sentence_mode_phrase(ph, vx, pron, ffmpeg, audio_parts, prof, boost_db)
                words, matched = align_caption(text, [tuple(w) for w in best["words"]], best["dur"], pron)
                deviate = not info["clean"]
                flag = f"BOTH_MODELS_WRONG {best['both']}" if best["both"] else ("ONE_MODEL_WRONG" if deviate else "")
                print(f"  [{seg['id']}#{idx}] takes={[(c['take'], c['wrong'], c['wrong2']) for c in cands]} -> take {best['take']} {flag}"
                      f"\n      script: {text}\n      mlx   : {best['hyp']}\n      fw    : {best['hyp2']}")
                report.append({
                    "segment": seg["id"], "phrase": idx, "text": text, "tts_text": tts_text, "keys": info["keys"],
                    "takes": [{"take": c["take"], "wer": c["wer"], "wer2": c["wer2"], "cer": c["cer"], "hyp": c["hyp"], "hyp2": c["hyp2"],
                               "wrong_mlx": c["wrong"], "wrong_fw": c["wrong2"], "both_wrong": c["both"],
                               "missing_keys_mlx": c["miss"], "missing_keys_fw": c["miss2"], "dur": round(c["dur"], 3)} for c in cands],
                    "chosen": best["take"], "chosen_index": cands.index(best), "wer": best["wer"], "wer_fw": best["wer2"],
                    "heard": best["hyp"], "heard_fw": best["hyp2"], "both_wrong": best["both"], "word_match": round(matched, 3),
                    "all_takes_deviate": bool(best["both"]), "one_model_wrong": deviate and not best["both"],
                })
                captions.append({
                    "text": text, "hl": ph.get("hl", []), "pose": ph.get("pose", seg.get("pose", "pointing")),
                    "start": round(cursor + max(0.0, words[0]["start"] - 0.03), 3), "end": round(cursor + words[-1]["end"], 3),
                    "words": [{**w, "start": round(cursor + w["start"], 3), "end": round(cursor + w["end"], 3)} for w in words],
                })
                parts.append(best["wav"])
                cursor += best["dur"]
                last = (seg["id"], idx) == all_phr[-1]
                gap = float(prof.get("question_pause_sec", 0.45)) if text.rstrip().endswith("?") else float(prof.get("sentence_pause_sec", 0.40))
                if last:
                    gap = float(prof.get("final_pause_sec", 0.3))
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
    subprocess.run([ffmpeg, "-y", "-i", str(raw_wav), "-af", "loudnorm=I=-14.5:TP=-2.0:LRA=7", "-ar", "48000",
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
    }
    (work_dir / "voice_report.json").write_text(json.dumps({"summary": summary, "phrases": report}, ensure_ascii=False, indent=2),
                                                encoding="utf-8")

    wav16 = audio_parts / "_voice_16k.wav"
    subprocess.run([ffmpeg, "-y", "-i", str(out_voice), "-ac", "1", "-ar", "16000", str(wav16)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    lipsync_out = active_src_dir / "lipsync.json"
    print("[LIPSYNC] Running Rhubarb Lip Sync v1.14.0...")
    subprocess.run([str(rhubarb), "-q", "-r", "phonetic", "-f", "json", "-o", str(lipsync_out), str(wav16)], check=True)
    # v3.8: the beak sprite is only open/closed, so back-to-back open shapes read as one stuck-open beak:
    # cut every open stretch to <= 0.24 s with 2-frame closed blips (G5b blocks > 0.28 s)
    from qa_v38 import chop_open_runs
    ls = json.loads(lipsync_out.read_text(encoding="utf-8"))
    n0 = len(ls["mouthCues"])
    ls["mouthCues"] = chop_open_runs(ls["mouthCues"])
    ls.setdefault("metadata", {})["openRunsChopped"] = len(ls["mouthCues"]) - n0
    lipsync_out.write_text(json.dumps(ls, ensure_ascii=False, indent=1), encoding="utf-8")

    bgm_rel = ep.get("bgmFile", "bgm/bgm_pixabay_chill_piano.mp3")
    bgm_path = ROOT / "remotion-app" / "public" / bgm_rel
    proc = subprocess.run([ffmpeg, "-v", "error", "-i", str(bgm_path), "-t", str(int(total_dur) + 8), "-ac", "1",
                           "-ar", "22050", "-f", "f32le", "pipe:1"], stdout=subprocess.PIPE, check=True)
    y = np.frombuffer(proc.stdout, dtype=np.float32)
    tempo_bpm, beat_frames = librosa.beat.beat_track(y=y, sr=22050, units="frames")
    bpm = float(tempo_bpm[0]) if hasattr(tempo_bpm, "__len__") else float(tempo_bpm)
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
    ap = argparse.ArgumentParser(description="VieNeu takes + whisper selection + word timings + lipsync + beats")
    ap.add_argument("episode_json")
    ap.add_argument("--fresh-tts", action="store_true", help="ignore cached takes")
    ap.add_argument("--takes", type=int, help="takes per phrase (default from config/voice_profile.json)")
    a = ap.parse_args()
    ep_path = Path(a.episode_json).resolve()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    build_audio_pack(ep_path, ROOT / "remotion-app" / "src" / "active_episode", ROOT / "remotion-app" / "public" / "active_episode",
                     ROOT / "outputs" / ep["id"] / "_work", fresh=a.fresh_tts, takes=a.takes)


if __name__ == "__main__":
    main()

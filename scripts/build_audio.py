#!/usr/bin/env python3
"""
build_audio.py — Voice pack for one episode (schema v2).

For every phrase (= one sentence / beat):
  1. text -> pronunciation dictionary (config/pronunciation_vi.json, TTS input only)
  2. VieNeu-TTS makes 1 take per sentence (voice_profile "takes"); only a sentence whose WER > "retake_if_wer_over"
     gets up to "extra_takes_if_bad" more takes; each tempo/EQ processed; ASR = scripts/asr.py (mlx-whisper, cached)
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
from vi_text import align_caption, apply_pronunciation, cer_vs_script, load_pron, wer_vs_script  # noqa: E402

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

    for seg in ep["segments"]:
        seg_start = cursor
        captions = []
        boost_db = seg.get("boost_db", 0.3)
        for idx, ph in enumerate(seg["phrases"]):
            text = ph["text"]
            tts_text = apply_pronunciation(text, pron)
            cands = []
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

    speech = sum(r["takes"][r["chosen"]]["dur"] for r in report)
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

#!/usr/bin/env python3
"""pron_test.py — Try TTS spellings of hard words: N takes each, faster-whisper back, report WER.
Usage: python scripts/pron_test.py "câu gốc" ["câu viết lại" ...] [--takes 3]
The first sentence is the script (reference); every candidate is spoken and scored against it.
Giữ khoá giọng của cả máy từ trước khi nạp mô hình tới lúc thoát (proc_slot.giu_giong); tập khác đang đọc thì chờ."""
import argparse, subprocess, tempfile
import numpy as np
from vi_text import wer_vs_script, load_pron
from proc_slot import giu_giong

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ref"); ap.add_argument("cands", nargs="*")
    ap.add_argument("--takes", type=int, default=3); ap.add_argument("--voice", default="Hải Đăng")
    a = ap.parse_args(); pron = load_pron()
    giu_giong()  # trước khi nạp; không nhả tay, tiến trình thoát thì hết giữ
    from vieneu import Vieneu
    from faster_whisper import WhisperModel
    tts = Vieneu(); asr = WhisperModel("medium", device="cpu", compute_type="int8")
    for cand in [a.ref] + a.cands:
        scores = []
        for _ in range(a.takes):
            wav = tts.infer(cand, voice=a.voice)
            with tempfile.NamedTemporaryFile(suffix=".wav") as f:
                tts.save(wav, f.name)
                raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f.name, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
            segs, _ = asr.transcribe(np.frombuffer(raw, np.float32), language="vi", beam_size=5, without_timestamps=True)
            hyp = " ".join(s.text.strip() for s in segs)
            w, _, _ = wer_vs_script(a.ref, hyp, pron); scores.append(round(w, 3))
            print(f"  [{cand}] -> {hyp}  WER={w:.3f}")
        print(f"== {cand}: WER takes={scores} best={min(scores)} mean={np.mean(scores):.3f}")

if __name__ == "__main__":
    main()

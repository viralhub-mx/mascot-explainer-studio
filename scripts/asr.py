"""asr.py — one speech-to-text entry for the whole pipeline (take picking, G4, pron_test).

Backend from config/voice_profile.json:
  "asr_backend": "mlx"    -> mlx-whisper on the Apple GPU (asr_model_mlx, default mlx-community/whisper-large-v3-turbo)
  "asr_backend": "faster" -> faster-whisper on CPU int8 (whisper_model, default medium)
Results are cached by (audio samples, backend, model) in outputs/_cache/asr/.
"""
import json
import threading
from pathlib import Path

import numpy as np

import vh_cache

ROOT = Path(__file__).resolve().parent.parent
PROFILE = json.loads((ROOT / "config" / "voice_profile.json").read_text(encoding="utf-8"))
BACKEND = PROFILE.get("asr_backend", "faster")
MODEL = PROFILE.get("asr_model_mlx", "mlx-community/whisper-large-v3-turbo") if BACKEND == "mlx" else PROFILE.get("whisper_model", "medium")
_lock = threading.Lock()
_fw = None


def name() -> str:
    return f"{BACKEND}:{MODEL}"


SECOND = ("faster", PROFILE.get("whisper_model", "medium")) if BACKEND == "mlx" else \
    ("mlx", PROFILE.get("asr_model_mlx", "mlx-community/whisper-large-v3-turbo"))


def transcribe(pcm16k: np.ndarray, backend: str | None = None, model: str | None = None) -> dict:
    """-> {"text": str, "words": [[word, start, end], ...]} (seconds from the start of pcm16k).
    Default backend/model from voice_profile; pass backend/model (e.g. asr.SECOND) for the second opinion
    (vòng 5: key words must be heard right by BOTH models)."""
    BACKEND, MODEL = (backend, model) if backend else (globals()["BACKEND"], globals()["MODEL"])
    k = vh_cache.key("asr-v1", f"{BACKEND}:{MODEL}", pcm16k.astype(np.float32).tobytes())
    hit = vh_cache.get("asr", k)
    if hit is not None:
        return hit

    def nghe():
        try:
            return _nghe()
        except Exception as e:  # noqa: BLE001
            import kiem_tieng
            thieu = [f"{g} ({m})" for g, m, f in kiem_tieng.whisper() if not (kiem_tieng.co_goi(g) and kiem_tieng.co_mo_hinh(m, f))]
            if not thieu:
                raise
            raise RuntimeError(f"máy chưa có đủ mô hình nghe lại: {', '.join(thieu)}. Chạy: {kiem_tieng.TAI}. Lỗi gốc: {type(e).__name__}: {str(e)[:120]}") from e

    def _nghe():
        global _fw
        with _lock:  # one model, one GPU/CPU stream at a time
            if BACKEND == "mlx":
                import mlx_whisper
                o = mlx_whisper.transcribe(pcm16k.astype(np.float32), path_or_hf_repo=MODEL, language="vi", word_timestamps=True,
                                           condition_on_previous_text=False)
                segs = o.get("segments", [])
                texts = [s["text"].strip() for s in segs]
                words = [[w["word"].strip(), round(float(w["start"]), 3), round(float(w["end"]), 3)] for s in segs for w in s.get("words", [])]
            else:
                if _fw is None or _fw[0] != MODEL:
                    from faster_whisper import WhisperModel
                    _fw = (MODEL, WhisperModel(MODEL, device="cpu", compute_type="int8"))
                segs, _ = _fw[1].transcribe(pcm16k, language="vi", beam_size=5, word_timestamps=True)
                texts, words = [], []
                for s in segs:
                    texts.append(s.text.strip())
                    words += [[w.word.strip(), round(float(w.start), 3), round(float(w.end), 3)] for w in (s.words or [])]
        return texts, words

    import doi_model
    texts, words = doi_model.thu_lai("nghe_lai", nghe)  # bước 12: lỗi thì chạy lại đúng 1 lần, vẫn lỗi thì dừng
    res = {"text": " ".join(texts).strip(), "words": words}
    vh_cache.put("asr", k, res)
    return res

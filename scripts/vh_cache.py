"""vh_cache.py — content-addressed cache shared by every build step (outputs/_cache/, outside git).

key = sha1 of everything the result depends on (text, voice, pronunciation, model, image bytes, frame pixels...).
Same inputs -> the stored result is reused; any change -> new key -> recomputed. Nothing is ever deleted.
Disable with --no-cache on build_episode.py (sets VH_NO_CACHE=1 for every sub-step).
"""
import hashlib
import json
import os
from pathlib import Path
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

ROOT = Path(__file__).resolve().parent.parent
DIR = vh_paths.cache_dir()


def enabled() -> bool:
    return os.environ.get("VH_NO_CACHE") != "1"


def key(*parts) -> str:
    h = hashlib.sha1()
    for p in parts:
        if isinstance(p, (bytes, bytearray)):
            h.update(p)
        elif isinstance(p, Path):
            h.update(p.read_bytes())
        else:
            h.update(json.dumps(p, ensure_ascii=False, sort_keys=True, default=str).encode())
        h.update(b"\x00")
    return h.hexdigest()[:20]


def get(ns: str, k: str):
    p = DIR / ns / f"{k}.json"
    if enabled() and p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def put(ns: str, k: str, value) -> None:
    p = DIR / ns / f"{k}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    import threading
    tmp = p.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")  # 2 tập cùng lúc có thể ghi cùng 1 khoá
    tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)

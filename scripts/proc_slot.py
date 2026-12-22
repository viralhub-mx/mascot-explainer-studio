#!/usr/bin/env python3
"""
proc_slot.py — giới hạn số tiến trình dùng chung một tài nguyên trên máy (khoá file, chịu được tiến trình chết).

  with slot("neon"):  ...   # tối đa VH_NEON_MAX (mặc định 2) lượt agy/Neon chạy cùng lúc trên máy (make_batch.py pha A/B)
  with slot("tts"):   ...   # 1 tiến trình đọc VieNeu một lúc (GPU/MPS) — làn giọng của make_batch chạy song song làn dựng
  with slot("render"): ...  # render Remotion + trộn nhạc + cổng QA: tối đa VH_RENDER_SLOTS (mặc định 1) tập cùng lúc

Mỗi chỗ = 1 file khoá <thư mục khoá>/<tên>.<i>.lock giữ bằng fcntl.flock; tiến trình chết thì hệ điều hành tự nhả khoá.
Thư mục khoá: $VH_HOME/locks nếu có, không thì outputs/_cache/locks trong repo.
"""
import fcntl
import os
import time
from contextlib import contextmanager
from pathlib import Path
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MAX = {"neon": int(os.environ.get("VH_NEON_MAX", "2")), "tts": 1,
               # render + nhạc + cổng QA của 1 tập (build_episode.py): máy 3 slot, tối đa 1 render cùng lúc (luật Viral Hub)
               "render": int(os.environ.get("VH_RENDER_SLOTS", "1"))}


def lock_dir() -> Path:
    vh = os.environ.get("VH_HOME")
    d = Path(vh) / "locks" if vh and (Path(vh) / "locks").is_dir() else vh_paths.cache_dir() / "locks"
    d.mkdir(parents=True, exist_ok=True)
    return d


@contextmanager
def slot(name: str, n: int | None = None, poll: float = 2.0):
    n = n or DEFAULT_MAX.get(name, 1)
    d, t0, said = lock_dir(), time.time(), False
    while True:
        for i in range(n):
            fh = open(d / f"{name}.{i}.lock", "a+")
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                fh.close()
                continue
            waited = time.time() - t0
            if said:
                print(f"[SLOT] {name}: vào chỗ {i} sau {waited:.0f} s chờ", flush=True)
            try:
                fh.seek(0)
                fh.truncate()
                fh.write(f"{os.getpid()} {time.strftime('%H:%M:%S')}\n")
                fh.flush()
                yield i
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)
                fh.close()
            return
        if not said:
            print(f"[SLOT] {name}: đủ {n} chỗ đang chạy — chờ", flush=True)
            said = True
        time.sleep(poll)

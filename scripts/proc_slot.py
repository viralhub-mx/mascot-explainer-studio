#!/usr/bin/env python3
"""
proc_slot.py — giới hạn số tiến trình dùng chung một tài nguyên trên máy (khoá file, chịu được tiến trình chết).

  with slot("neon"):  ...   # tối đa VH_NEON_MAX (mặc định 2) lượt agy/Neon chạy cùng lúc trên máy (make_batch.py pha A/B)
  giu_giong()               # trước khi nạp VieNeu: giữ "voice" rồi "tts" tới khi mô hình ra khỏi RAM — cả máy 1 tiến trình giọng
  with slot("render"): ...  # render Remotion + trộn nhạc + cổng QA: tối đa VH_RENDER_SLOTS (mặc định 1) tập cùng lúc

Mỗi chỗ = 1 file khoá <thư mục khoá>/<tên>.<i>.lock giữ bằng fcntl.flock; tiến trình chết thì hệ điều hành tự nhả khoá.
"voice" và "tts" tính theo cả tiến trình nên lấy lồng được, kể cả từ nhiều luồng. Các tên khác: mỗi lượt gọi 1 chỗ, KHÔNG gọi lồng.
Thư mục khoá: $VH_HOME/locks (không đặt VH_HOME thì lấy mặc định của vh_paths.vh_home), để mọi workspace chặn được nhau.
Máy không có thư mục đó thì outputs/_cache/locks trong repo. Áp cho mọi tên khoá.
"""
import fcntl
import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MAX = {"neon": int(os.environ.get("VH_NEON_MAX", "2")), "tts": 1,
               # render + nhạc + cổng QA của 1 tập (build_episode.py): máy 3 slot, tối đa 1 render cùng lúc (luật Viral Hub)
               "render": int(os.environ.get("VH_RENDER_SLOTS", "1"))}


def lock_dir() -> Path:
    chung = vh_paths.vh_home() / "locks"
    d = chung if chung.is_dir() else vh_paths.cache_dir() / "locks"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _vao(name: str, n: int, poll: float) -> tuple[int, int]:
    """chờ tới khi giữ được 1 chỗ -> (số chỗ, fd). fd là số nguyên nên không bị dọn sớm: chỉ _ra() hoặc tiến trình thoát mới nhả."""
    d, t0, said = lock_dir(), time.time(), False
    while True:
        for i in range(n):
            fd = os.open(d / f"{name}.{i}.lock", os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o644)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                os.close(fd)
                continue
            except BaseException:
                os.close(fd)
                raise
            if said:
                print(f"[SLOT] {name}: vào chỗ {i} sau {time.time() - t0:.0f} s chờ", flush=True)
            os.ftruncate(fd, 0)
            os.write(fd, f"{os.getpid()} {time.strftime('%H:%M:%S')}\n".encode())
            return i, fd
        if not said:
            print(f"[SLOT] {name}: đủ {n} chỗ đang chạy — chờ", flush=True)
            said = True
        time.sleep(poll)


def _ra(fd: int) -> None:
    fcntl.flock(fd, fcntl.LOCK_UN)
    os.close(fd)


class _CaTienTrinh:
    """1 khoá máy do CẢ tiến trình giữ, có đếm: luồng nào lấy lồng thêm cũng vào ngay, lượt nhả cuối mới nhả khoá máy"""

    def __init__(self):
        self.lock, self.dem, self.fd = threading.Lock(), 0, -1


_GIONG = {"voice": _CaTienTrinh(), "tts": _CaTienTrinh()}


def giu(name: str, poll: float = 2.0) -> None:
    """lấy khoá "voice" / "tts" cho cả tiến trình (gọi lồng được); mỗi lần giu() đi với 1 lần nha()"""
    g = _GIONG[name]
    with g.lock:  # đang chờ khoá máy thì dem = 0, tức không luồng nào của tiến trình này đang cần nhả
        if g.dem == 0:
            _, g.fd = _vao(name, 1, poll)
        g.dem += 1


def nha(name: str) -> None:
    g = _GIONG[name]
    with g.lock:
        g.dem -= 1
        if g.dem == 0:
            _ra(g.fd)


def giu_giong(poll: float = 2.0) -> None:
    """gọi TRƯỚC khi nạp VieNeu. Luôn "voice" rồi "tts" (đúng thứ tự của build_audio_pack, kể cả bản code cũ).
    Không gọi nha_giong() thì khoá giữ tới lúc tiến trình thoát."""
    giu("voice", poll)
    try:
        giu("tts", poll)
    except BaseException:
        nha("voice")
        raise


def nha_giong() -> None:
    """chỉ gọi khi mô hình đã ra khỏi RAM"""
    nha("tts")
    nha("voice")


@contextmanager
def slot(name: str, n: int | None = None, poll: float = 2.0):
    if name in _GIONG:
        giu(name, poll)
        try:
            yield 0
        finally:
            nha(name)
        return
    i, fd = _vao(name, n or DEFAULT_MAX.get(name, 1), poll)
    try:
        yield i
    finally:
        _ra(fd)

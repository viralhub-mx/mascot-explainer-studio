#!/usr/bin/env python3
"""kiem_tieng.py — máy này đã đủ đồ để làm tiếng chưa: ffmpeg, gói Python, hai mô hình nghe lại, giọng chính, giọng dự phòng, nhạc nền.

Thiếu gì thì nói đúng lệnh phải chạy. make_episode.py gọi chan() trước bước asset và build_audio.py gọi trước khi đọc, để không tốn tiền ảnh hay credit
giọng rồi mới dừng vì thiếu file. Không in khoá API ra, không gọi máy chủ giọng.

  python scripts/kiem_tieng.py                    # in bảng; mã 1 nếu có món thiếu làm luồng phải dừng
  VH_MODE=run python scripts/kiem_tieng.py --tai  # máy mới: tải nhạc, hai mô hình nghe lại và mô hình giọng dự phòng (khoảng 4 GB)
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bang_so import giong_cua  # noqa: E402

DU, TU_TAI, THIEU, NHAC_NHO = "đủ", "tự tải", "THIẾU", "nhắc"
PIP = "cài: .venv/bin/pip install -r requirements.txt (chạy luồng bằng đúng .venv đó)"
TAI = "VH_MODE=run python scripts/kiem_tieng.py --tai"
VIENEU = ("pnnbao-ump/VieNeu-TTS-v3-Turbo", "config.json")


def co_goi(ten: str) -> bool:
    if ten in sys.modules:
        return True
    try:
        return importlib.util.find_spec(ten) is not None
    except ValueError:
        return False


def co_mo_hinh(repo: str, file: str) -> bool:
    """đã nằm trong bộ đệm Hugging Face của máy (không gọi mạng)"""
    if Path(repo).is_dir():
        return True
    if not co_goi("huggingface_hub"):
        return False
    from huggingface_hub import try_to_load_from_cache
    p = try_to_load_from_cache(repo, file)
    return isinstance(p, str) and Path(p).exists()


def whisper() -> list[tuple[str, str, str]]:
    """(gói, kho mô hình, file chính) của hai máy nghe lại"""
    import asr
    ra = []
    for may, m in ((asr.BACKEND, asr.MODEL), asr.SECOND):
        ra.append(("mlx_whisper", m, "weights.safetensors") if may == "mlx" else ("faster_whisper", m if "/" in m else f"Systran/faster-whisper-{m}", "model.bin"))
    return ra


def tai_whisper() -> list[str]:
    """tải mô hình nghe lại còn thiếu -> các lỗi"""
    loi = []
    for goi, repo, file in whisper():
        if not co_goi(goi) or co_mo_hinh(repo, file):
            continue
        print(f"[TIẾNG] tải mô hình nghe lại {repo} (khoảng 1,6 GB, chỉ lần đầu)", flush=True)
        try:
            from huggingface_hub import snapshot_download
            snapshot_download(repo)
        except Exception as e:  # noqa: BLE001  mất mạng, hết đĩa, kho đổi tên: đều phải báo chứ không chết giữa bài
            loi.append(f"không tải được mô hình nghe lại {repo} ({type(e).__name__}: {str(e)[:160]}). Kiểm mạng và ổ đĩa rồi chạy: {TAI}")
    return loi


def co_khoa_eleven() -> bool:
    import giong_eleven as GE
    return bool(GE.khoa_api(GE.may_chu()))


def soat(ep: dict | None = None, nhac_nen: bool = True) -> list[tuple[str, str, str]]:
    """(món, tình trạng, việc phải làm). ep: chỉ đòi đúng thứ tập này cần"""
    ra = []
    thieu = [x for x in ("ffmpeg", "ffprobe") if not shutil.which(x)]
    ra.append(("ffmpeg", THIEU, f"thiếu {', '.join(thieu)}; cài: brew install ffmpeg") if thieu else ("ffmpeg", DU, ""))
    thieu = [x for x in ("numpy", "scipy", "librosa", "soundfile") if not co_goi(x)]
    ra.append(("gói xử lý tiếng", THIEU, f"thiếu {', '.join(thieu)}; {PIP}") if thieu else ("gói xử lý tiếng", DU, ""))
    for goi, repo, file in whisper():
        ten = f"nghe lại: {repo}"
        ra.append((ten, THIEU, f"thiếu gói {goi}; {PIP}") if not co_goi(goi) else (ten, DU, "") if co_mo_hinh(repo, file)
                  else (ten, TU_TAI, f"máy tự tải lần đầu, cần mạng; tải trước: {TAI}"))
    chinh, khoa = giong_cua(ep or {}) == "eleven", co_khoa_eleven()
    vn = co_goi("vieneu")
    if chinh:
        ra.append(("giọng chính Quoc Thinh", DU, "") if khoa else
                  ("giọng chính Quoc Thinh", NHAC_NHO, "chưa có khoá ELEVENLABS_API_KEY nên cả bài sẽ đọc bằng giọng dự phòng Hải Đăng. Muốn giọng chính: thêm dòng ELEVENLABS_API_KEY=… vào $VH_HOME/config/secrets.env"))
    can = not (chinh and khoa)  # không gọi được giọng chính thì bắt buộc phải có giọng dự phòng
    ra.append(("giọng dự phòng Hải Đăng", THIEU if can else NHAC_NHO, f"thiếu gói vieneu; {PIP}") if not vn else ("giọng dự phòng Hải Đăng", DU, "") if co_mo_hinh(*VIENEU)
              else ("giọng dự phòng Hải Đăng", TU_TAI, f"mô hình tự tải khi dùng lần đầu, cần mạng; tải trước: {TAI}"))
    if nhac_nen:
        ra.append(_nhac(ep))
    return ra


def _nhac(ep: dict | None) -> tuple[str, str, str]:
    import khuon6
    import nhac
    hong, can = [], None if ep is None or nhac.loi(ep, file=False) else ep["bgmFile"]  # tập chưa chọn bài thì máy có thể chọn bất kỳ bài nào trong kho
    for b in khuon6.doc_kho("nhac")["bai"]:
        try:
            nhac.tep(b)
        except nhac.LoiNhac as e:
            hong.append((b["file"], str(e)))
    if not hong:
        return "nhạc nền", DU, ""
    chan = can is None or any(f == can for f, _ in hong)
    sai = [e for _, e in hong if "sai sha256" in e]
    return "nhạc nền", THIEU if chan else NHAC_NHO, f"thiếu hoặc hỏng {len(hong)} bài trong {nhac.vh_paths.nhac_dir()}: {', '.join(f for f, _ in hong)}. " + (sai[0] if sai else "Tải: VH_MODE=run python scripts/nhac.py tai")


def chan(ep: dict | None = None, nhac_nen: bool = True) -> list[str]:
    """các món thiếu làm luồng phải dừng, kèm việc phải làm. Rỗng = làm tiếng được"""
    return [f"{ten}: {viec}" for ten, tt, viec in soat(ep, nhac_nen) if tt == THIEU]


def bang(ep: dict | None = None) -> int:
    ds = soat(ep)
    for ten, tt, viec in ds:
        print(f"[TIẾNG] {tt:<7} {ten}" + (f": {viec}" if viec else ""))
    return sum(tt == THIEU for _, tt, _ in ds)


def tai() -> list[str]:
    """tải mọi thứ tải được; món nào hỏng thì báo rồi làm tiếp món sau"""
    import tempfile
    import nhac
    loi = []
    try:
        nhac.tai()
    except (nhac.LoiNhac, OSError) as e:
        loi.append(f"nhạc nền: {e}")
    loi += tai_whisper()
    if co_goi("vieneu") and not co_mo_hinh(*VIENEU):
        import build_audio as BA
        with tempfile.TemporaryDirectory() as t:
            v = BA.Voice("", 1.0, Path(t), False, "")
            try:
                v.tts  # nạp thử là tự tải đủ file; đi qua khoá giọng của cả máy
            except Exception as e:  # noqa: BLE001
                loi.append(f"giọng dự phòng: {e}")
            finally:
                v.dong()
    return loi


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tai", action="store_true", help="tải nhạc và các mô hình còn thiếu")
    ap.add_argument("--episode", help="chỉ đòi đúng thứ tập này cần")
    a = ap.parse_args()
    if a.tai and os.environ.get("VH_MODE") != "run":
        sys.exit("[TIẾNG] --tai ghi vào kho nhạc thật: cần VH_MODE=run")
    for x in tai() if a.tai else []:
        print(f"[TIẾNG] LỖI {x}")
    ep = json.loads(Path(a.episode).read_text(encoding="utf-8-sig")) if a.episode else None
    sys.exit(1 if bang(ep) else 0)


if __name__ == "__main__":
    main()

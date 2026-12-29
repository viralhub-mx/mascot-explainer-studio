#!/usr/bin/env python3
"""setup_tools.py — máy mới: soát và cài đủ đồ để chạy luồng. Thiếu gì thì in đúng lệnh phải chạy.

  .venv/bin/python scripts/setup_tools.py          # chỉ soát, in bảng; mã 1 nếu còn món bắt buộc bị thiếu
  VH_MODE=run .venv/bin/python scripts/setup_tools.py --cai    # tự cài phần cài được: gói Python, gói Remotion, trình duyệt dựng hình, nhạc, mô hình giọng (khoảng 5 GB)

Không cài phần cần mật khẩu hay tài khoản (Homebrew, đăng nhập claude, khoá API): chỉ in lệnh. Không bao giờ in khoá ra.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
sys.path.insert(0, str(ROOT / "scripts"))
import active  # noqa: E402
import vh_paths  # noqa: E402

DU, THIEU, NHAC = "đủ", "THIẾU", "nhắc"
PIP = ".venv/bin/pip install -r requirements.txt"
GOI = ("numpy", "scipy", "PIL", "cv2", "librosa", "soundfile", "fontTools", "scenedetect", "faster_whisper", "mlx_whisper", "vieneu")
LENH = (("ffmpeg", "brew install ffmpeg"), ("ffprobe", "brew install ffmpeg"), ("node", "brew install node"), ("npm", "brew install node"),
        ("swiftc", "xcode-select --install"), ("claude", "curl -fsSL https://claude.ai/install.sh | bash, rồi chạy `claude` để đăng nhập"))


def co_goi(ten: str) -> bool:
    return importlib.util.find_spec(ten) is not None


def soat() -> list[tuple[str, str, str]]:
    """(món, tình trạng, việc phải làm), không gồm phần tiếng (kiem_tieng.py)"""
    ra = [("Python 3.12", DU, "") if sys.version_info[:2] == (3, 12) else ("Python 3.12", NHAC, f"đang chạy {sys.version.split()[0]}; bộ gói mới thử với 3.12: brew install python@3.12")]
    ra += [(c, DU, "") if shutil.which(c) else (c, THIEU, viec) for c, viec in LENH]
    thieu = [g for g in GOI if not co_goi(g)]
    ra.append(("gói Python", THIEU, f"thiếu {', '.join(thieu)}; chạy: {PIP}") if thieu else ("gói Python", DU, ""))
    co = (APP / "node_modules" / "remotion").is_dir()
    ra.append(("gói Remotion", DU, "") if co else ("gói Remotion", THIEU, "chạy: (cd remotion-app && npm ci)"))
    import doan_phim
    try:
        doan_phim.tim_chrome()
        ra.append(("trình duyệt chụp trang", DU, ""))
    except doan_phim.LoiQuay:
        ra.append(("trình duyệt chụp trang", THIEU, "cài Google Chrome, hoặc chạy: (cd remotion-app && npx remotion browser ensure)"))
    if not shutil.which("agy") and "agy" not in os.environ.get("VH_TAT_CONG_CU", ""):
        ra.append(("agy", NHAC, "không có Antigravity CLI: các bước nghiên cứu, soát, chấm đi sang model dự phòng. Đặt VH_TAT_CONG_CU=agy cho khỏi thử"))
    import pixabay_media
    for ten, viec in (("PIXABAY_API_KEY", "không có thì ít ảnh thật; khoá miễn phí ở https://pixabay.com/api/docs/"), ("NR_KEY", "không có thì không vẽ được ảnh AI (9router)")):
        co = pixabay_media._key(ten) if ten != "NR_KEY" else os.environ.get(ten) or (Path.home() / ".9router" / "db" / "data.sqlite").exists()
        ra.append((ten, DU, "") if co else (ten, NHAC, viec))
    import khuon_cu_ga
    thieu = khuon_cu_ga.thieu_tieng()
    ra.append(("tiếng động ngoài git", DU, "") if not thieu else ("tiếng động ngoài git", NHAC, f"thiếu {len(thieu)} file, cần cho hai khuôn cu_ga, cu_ke (giấy phép cấm phát lại nên không nằm trong repo). "
              "Xem tên và link: .venv/bin/python scripts/khuon_cu_ga.py tieng; tải về rồi nạp: … tieng --tu <thư mục>"))
    return ra


def cai() -> list[str]:
    """cài phần cài được -> các lỗi"""
    loi = []
    for ten, can, lenh, cho in (("gói Python", any(not co_goi(g) for g in GOI), [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], ROOT),
                                ("gói Remotion", not (APP / "node_modules" / "remotion").is_dir(), ["npm", "ci", "--no-audit", "--no-fund"], APP),
                                ("trình duyệt dựng hình", True, active.remotion("browser", "ensure"), APP)):
        if not can:
            continue
        print(f"[CÀI] {ten}: {' '.join(lenh)}", flush=True)
        try:
            ma = subprocess.run(lenh, cwd=cho).returncode
        except OSError as e:
            ma = e
        if ma:
            loi.append(f"{ten}: lệnh hỏng ({ma})")
    importlib.invalidate_caches()
    return loi


def main() -> int:
    ap = argparse.ArgumentParser(description="soát và cài đồ cho máy mới")
    ap.add_argument("--cai", action="store_true", help="tự cài phần cài được")
    ap.add_argument("--skip-skills", action="store_true", help=argparse.SUPPRESS)  # cờ cũ, không còn tác dụng
    a = ap.parse_args()
    if a.cai and sys.prefix == sys.base_prefix:
        print("Chạy bằng môi trường riêng của repo: python3.12 -m venv .venv && .venv/bin/python scripts/setup_tools.py --cai")
        return 1
    if a.cai and os.environ.get("VH_MODE") != "run":
        print("--cai ghi vào kho nhạc chung, nên cần VH_MODE=run: VH_MODE=run .venv/bin/python scripts/setup_tools.py --cai")
        return 1
    loi = cai() if a.cai else []
    (APP / "public" / "active_episode").mkdir(parents=True, exist_ok=True)
    active.tao_mau()  # repo không chứa dữ liệu tập: tạo file rỗng để Remotion và tsc biên dịch được
    nha = vh_paths.vh_home()
    (nha / "locks").mkdir(parents=True, exist_ok=True)  # khoá chung để nhiều bản clone trên một máy tự chờ nhau
    print(f"Thư mục dữ liệu chung (VH_HOME): {nha}")
    if (nho := vh_paths.nho_vh_home()):
        print(nho)
    import kiem_tieng
    if a.cai:
        loi += kiem_tieng.tai()
    ds = soat()
    for ten, tt, viec in ds:
        print(f"[MÁY]   {tt:<7} {ten}" + (f": {viec}" if viec else ""))
    try:
        tieng = kiem_tieng.bang()
    except ImportError as e:  # chưa cài gói Python nào: phần tiếng chưa kiểm được, đừng sập
        print(f"[TIẾNG] THIẾU   chưa kiểm được phần tiếng vì thiếu gói {e.name}; cài bằng: VH_MODE=run .venv/bin/python scripts/setup_tools.py --cai")
        tieng = 1
    hong = tieng + sum(tt == THIEU for _, tt, _ in ds)
    for x in loi:
        print("[CÀI] LỖI", x)
    print("Còn món THIẾU: làm theo lệnh ghi ở từng dòng rồi chạy lại lệnh này." if hong or loi else "Đủ đồ. Chạy thử: .venv/bin/python -m unittest discover -s tests")
    return 1 if hong or loi else 0


if __name__ == "__main__":
    sys.exit(main())

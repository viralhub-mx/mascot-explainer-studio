"""vh_paths.py — NƠI GHI kết quả và file trung gian (item 47, Sếp duyệt 21/12/2026).

Luật chung: mọi kết quả của một việc ghi vào `data/<mã>/<Ma_viec>/` (VH_JOB_DIR do `init-job`
in ra), không ghi vào repo. Trước đây mọi script ghi `outputs/<id>/` trong repo. Giờ:

  VH_JOB_DIR có  -> out_root()   = $VH_JOB_DIR/work/            (file trung gian từng tập: <id>/_make, _work, _active, qc, rounds)
                    out_dir(id)  = $VH_JOB_DIR/work/<id>/
                    cache_dir()  = $VH_JOB_DIR/../_cache/          (bộ đệm dùng chung các việc của cùng dự án: giọng, ảnh, nhìn AI)
                    deliver()    -> $VH_JOB_DIR/v<N>/  (FINAL.mp4 + BAO_CAO + kịch bản)  và  $VH_JOB_DIR/qc/  (báo cáo kiểm)
  VH_JOB_DIR không có -> outputs/ trong repo như cũ (lệnh lẻ, test, máy khác chưa có init-job).

Biến thêm (chỉ để test / máy khác): VH_OUT_ROOT (ghi đè out_root), VH_CACHE_DIR (ghi đè cache_dir), VH_NHAC_DIR (kho mp3 nhạc nền), VH_TIENG_DIR (kho tiếng động ngoài git).
VH_MODE=edit: init-job đã cấp VH_JOB_DIR trong data/_sandbox/ — script không cần biết thêm gì.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NHO_VH_HOME = Path("~/.config/mascot-explainer/vh_home")  # một dòng: thư mục dữ liệu chung của máy này (setup_tools.py ghi khi chạy với VH_HOME)


def job_dir() -> Path | None:
    v = os.environ.get("VH_JOB_DIR", "").strip()
    return Path(v).expanduser().resolve() if v else None


def out_root() -> Path:
    if os.environ.get("VH_OUT_ROOT"):
        return Path(os.environ["VH_OUT_ROOT"]).expanduser().resolve()
    j = job_dir()
    return j / "work" if j else ROOT / "outputs"


def out_dir(ep_id: str) -> Path:
    return out_root() / ep_id


def ghi_chu_truot(od: Path, ep_id: str, ban_moi: Path, cong: list[str]) -> Path | None:
    """bản dựng lại trượt cổng trong khi outputs/<id>/ còn video của lần dựng trước: ghi ngay cạnh video đó là nó thuộc lần nào"""
    cu = [f for f in sorted(od.glob(f"{ep_id}-*.mp4"))]
    if not cu:
        return None
    gio = lambda f: datetime.fromtimestamp(f.stat().st_mtime).strftime("%H:%M %d/%m/%Y")  # noqa: E731
    p = od / f"{ep_id}-DOC-TRUOC.txt"
    p.write_text("\n".join([f"{f.name}: thuộc lần dựng trước, lúc {gio(f)}." for f in cu]
                           + [f"Bản dựng lại lúc {gio(ban_moi) if ban_moi.exists() else '?'} TRƯỢT cổng máy ({', '.join(cong) or 'xem qc/qa_report.json'}), không thay bản trên. Bản trượt: {ban_moi}"]) + "\n", encoding="utf-8")
    return p


def bo_ghi_chu(od: Path, ep_id: str) -> None:
    """đã có bản mới qua cổng: cất ghi chú cũ vào _work/"""
    p = od / f"{ep_id}-DOC-TRUOC.txt"
    if p.exists():
        (od / "_work").mkdir(exist_ok=True)
        p.replace(od / "_work" / p.name)


def cache_dir() -> Path:
    if os.environ.get("VH_CACHE_DIR"):
        return Path(os.environ["VH_CACHE_DIR"]).expanduser().resolve()
    j = job_dir()
    return j.parent / "_cache" if j else ROOT / "outputs" / "_cache"


_DA_NHAC: list = []


def vh_home() -> Path:
    """thư mục dữ liệu chung ngoài repo (khoá, kho nhạc, dấu vân tay): $VH_HOME; không đặt thì lấy chỗ máy đã nhớ (NHO_VH_HOME, để phiên
    không đặt biến này vẫn dùng chung kho và khoá), chưa nhớ thì ~/mascot-explainer-data. Đã nhớ thì luôn dùng chỗ đó,
    kể cả khi có sẵn thư mục mặc định; chỗ đã nhớ biến mất thì dừng, không lặng lẽ sang kho khác. Mọi script lấy ở đây, không ghi lại đường dẫn"""
    v, nho = os.environ.get("VH_HOME", "").strip(), NHO_VH_HOME.expanduser()
    if v:
        return Path(v).expanduser()
    if (cho := nho.read_text(encoding="utf-8").strip() if nho.is_file() else ""):
        if not Path(cho).is_dir():
            raise SystemExit(f"[KHO] không thấy thư mục dữ liệu chung {cho} (máy nhớ ở {nho}). Gắn lại ổ đĩa, hoặc chạy lại: VH_HOME=<thư mục> python scripts/setup_tools.py")
        return Path(cho)
    md = Path.home() / "mascot-explainer-data"
    if not (md / "data").is_dir() and not _DA_NHAC:
        _DA_NHAC.append(1)
        print(f"[KHO] chưa đặt VH_HOME và máy chưa nhớ chỗ nào, đang dùng {md} (chưa có dữ liệu). Đã có kho ở chỗ khác thì chạy một lần: VH_HOME=<thư mục> python scripts/setup_tools.py", file=sys.stderr)
    return md


def nho_vh_home() -> str:
    """ghi $VH_HOME đang đặt vào NHO_VH_HOME -> dòng báo, "" nếu không có gì phải ghi"""
    v, nho = os.environ.get("VH_HOME", "").strip(), NHO_VH_HOME.expanduser()
    v = str(Path(v).expanduser().resolve()) if v else ""
    if not v or (nho.is_file() and nho.read_text(encoding="utf-8").strip() == v):
        return ""
    nho.parent.mkdir(parents=True, exist_ok=True)
    nho.write_text(v + "\n", encoding="utf-8")
    return f"đã nhớ VH_HOME={v} cho máy này ở {nho}"


def nhac_dir() -> Path:
    """kho mp3 nhạc nền dùng chung, ngoài git (scripts/nhac.py)"""
    if os.environ.get("VH_NHAC_DIR"):
        return Path(os.environ["VH_NHAC_DIR"]).expanduser().resolve()
    return vh_home() / "data" / "kien-thuc-ecom" / "_nhac"


def tieng_dir() -> Path:
    """kho tiếng động có giấy phép cấm phát lại nguyên file, ngoài git (scripts/khuon_cu_ga.py tieng)"""
    if os.environ.get("VH_TIENG_DIR"):
        return Path(os.environ["VH_TIENG_DIR"]).expanduser().resolve()
    return vh_home() / "data" / "kien-thuc-ecom" / "_tieng"


def version_tag() -> str:
    """phiên bản giao hiện tại của việc (job.json "phien_ban", mặc định v1)"""
    j = job_dir()
    if j and (j / "job.json").exists():
        try:
            v = str(json.loads((j / "job.json").read_text(encoding="utf-8")).get("phien_ban") or "v1")
            return v if v.startswith("v") else f"v{v}"
        except Exception:  # noqa: BLE001
            pass
    return "v1"


def deliver(ep_id: str, files: list[Path], qc_files: list[Path]) -> Path | None:
    """copy the deliverables of one episode into $VH_JOB_DIR/v<N>/<id>/ and the check reports into $VH_JOB_DIR/qc/<id>/.
    Copy only (nothing is moved or deleted). No VH_JOB_DIR -> nothing to do (None)."""
    j = job_dir()
    if not j:
        return None
    dst, qdst = j / version_tag() / ep_id, j / "qc" / ep_id
    for d, group in ((dst, files), (qdst, qc_files)):
        for f in group:
            if f and Path(f).exists():
                d.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, d / Path(f).name)
    return dst

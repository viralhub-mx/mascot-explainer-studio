"""vh_paths.py — NƠI GHI kết quả và file trung gian (item 47, Sếp duyệt 21/12/2026).

Luật M4 (~/.claude/CLAUDE.md mục 2): mọi kết quả của một việc ghi vào `data/<mã>/<Ma_viec>/` (VH_JOB_DIR do `init-job`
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
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAY_M4 = Path("/Users/ViralHub-Universe")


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


def cache_dir() -> Path:
    if os.environ.get("VH_CACHE_DIR"):
        return Path(os.environ["VH_CACHE_DIR"]).expanduser().resolve()
    j = job_dir()
    return j.parent / "_cache" if j else ROOT / "outputs" / "_cache"


def vh_home() -> Path:
    """thư mục dữ liệu chung ngoài repo (khoá, kho nhạc, dấu vân tay): $VH_HOME; không đặt thì máy M4 dùng MAY_M4 (phiên Orca thường không đặt biến này),
    máy khác dùng thư mục mascot-explainer-data trong thư mục nhà. Mọi script lấy ở đây, không ghi lại đường dẫn"""
    v = os.environ.get("VH_HOME", "").strip()
    return Path(v).expanduser() if v else MAY_M4 if MAY_M4.is_dir() else Path.home() / "mascot-explainer-data"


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

"""bang_so.py — đọc BẢNG SỐ DUY NHẤT config/bang_so.json (Sếp chốt 22/12/2026). Không viết lại các số này ở nơi khác."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "config" / "bang_so.json"
BS: dict = json.loads(FILE.read_text(encoding="utf-8"))
KHUON_MOI = "v5"                      # episode.json "khuon": "v5" = bật khuôn mới; không khai = dựng như cũ
BO_CUC = ("B", "C", "A")
NGHIA = ("canh_bao", "thong_tin", "da_kiem", "vi_du")


def la_khuon_moi(ep: dict) -> bool:
    k = ep.get("khuon")
    if k in (None, ""):
        return False
    if k != KHUON_MOI:
        raise ValueError(f'"khuon": {k!r} không có — chỉ có "{KHUON_MOI}" (bỏ dòng này = khuôn cũ)')
    return True


def nhip_moi(ep: dict) -> bool:
    """bộ chỉnh nhịp tập 3 là MẶC ĐỊNH; chỉ tập cũ (không khai khuôn mới) còn ghi "voiceTempo" mới đi đường 1 hệ số như lúc dựng"""
    return la_khuon_moi(ep) or "voiceTempo" not in ep


def so_tieng(text: str) -> int:
    """số tiếng (âm tiết) khi đọc: "15%" = mười lăm phần trăm = 4 tiếng; chữ Việt cách nhau dấu cách = 1 tiếng"""
    import re
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from vi_text import expand_numbers
    ws = [re.sub(r"^[^\w]+|[^\w%]+$", "", w) for w in text.split()]
    return len(expand_numbers([w for w in ws if re.search(r"\w", w)])[0])

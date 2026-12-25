"""bang_so.py — đọc BẢNG SỐ DUY NHẤT config/bang_so.json (Sếp chốt 22/12/2026). Không viết lại các số này ở nơi khác."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "config" / "bang_so.json"
BS: dict = json.loads(FILE.read_text(encoding="utf-8"))
KHUON_MOI = "v5"                      # episode.json "khuon": "v5" = bật khuôn mới; không khai = dựng như cũ
KHUON_V6 = "v6"                       # khuôn v6 (docs/KHUON_V6.md), khuôn chuẩn cho tập mới từ 22/12/2026
KHUON_CU_GA = "cu_ga"                 # khuôn kể chuyện hai nhân vật (docs/KHUON_CU_GA.md, Sếp duyệt 25/12/2026); tên hiển thị ở assets/kho/cu_ga.json
HO_V6 = (KHUON_V6, KHUON_CU_GA)       # cùng luồng: episode.json chỉ giữ lời, canh.json giữ cảnh, dung_v6.py dựng, qa_v6.py kiểm
BO_CUC = ("B", "C", "A")
NGHIA = ("canh_bao", "thong_tin", "da_kiem", "vi_du")


def ho_v6(ep: dict | None) -> bool:
    """tập đi đường dựng của họ v6 (v6 hoặc cu_ga)"""
    return (ep or {}).get("khuon") in HO_V6


def la_khuon_moi(ep: dict) -> bool:
    k = ep.get("khuon")
    if k in (None, "", *HO_V6):  # họ v6 đi đường dựng riêng (dung_v6.py), không qua compose_scene
        return False
    if k != KHUON_MOI:
        raise ValueError(f'"khuon": {k!r} không có — chỉ có "{KHUON_MOI}", "{KHUON_V6}", "{KHUON_CU_GA}" (bỏ dòng này = khuôn cũ)')
    return True


def nhip_moi(ep: dict) -> bool:
    """bộ chỉnh nhịp chuẩn là MẶC ĐỊNH; chỉ tập cũ (không khai khuôn mới) còn ghi "voiceTempo" mới đi đường 1 hệ số như lúc dựng"""
    return la_khuon_moi(ep) or ho_v6(ep) or "voiceTempo" not in ep


def so_tieng(text: str) -> int:
    """số tiếng (âm tiết) khi đọc: "15%" = mười lăm phần trăm = 4 tiếng; chữ Việt cách nhau dấu cách = 1 tiếng"""
    import re
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from vi_text import expand_numbers
    ws = [re.sub(r"^[^\w]+|[^\w%]+$", "", w) for w in text.split()]
    return len(expand_numbers([w for w in ws if re.search(r"\w", w)])[0])

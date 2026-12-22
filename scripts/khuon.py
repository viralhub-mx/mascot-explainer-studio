"""khuon.py — phần ghép cảnh của KHUÔN MỚI (episode.json "khuon": "v5", Sếp duyệt 22/12/2026). Tài liệu: docs/KHUON_V5.md.

compose_scene.py gọi ap_dung() sau khi đã có beats. Tập không khai "khuon" không đi qua đây, dựng y như cũ.
"""
from __future__ import annotations

from bang_so import BO_CUC, BS, la_khuon_moi  # noqa: F401


class KhuonError(Exception):
    pass


def co_anh_lon(beat: dict) -> bool:
    """cảnh có thẻ ảnh chiếm chỗ -> đứng được bố cục C (cú đứng trong ảnh, không đè lên chữ số)"""
    the = [c for c in beat["cards"] if c["type"] not in ("header", "vs", "pills")]
    return bool(the) and the[-1]["type"] == "image"


def chon_bo_cuc(ph: dict, ep: dict, beat: dict, where: str, warn) -> str:
    b = ph.get("boCuc") or ep.get("boCuc") or BS["bo_cuc"]["mac_dinh"]
    if b not in BO_CUC:
        raise KhuonError(f"{where}: boCuc {b!r} không có, chỉ có {BO_CUC}")
    if b == "C" and not co_anh_lon(beat):
        if ph.get("boCuc") == "C":
            warn(f"{where}: bố cục C cần thẻ ảnh lớn ở cuối (cú đứng trong ảnh); cảnh này không có -> dùng B")
        return "B"
    return b


def ap_dung(ep: dict, beats: list[dict], phrases: list[dict], warn) -> dict:
    """điền boCuc cho từng câu; trả về các trường thêm vào scene.json"""
    for b, ph in zip(beats, phrases):
        b["boCuc"] = chon_bo_cuc(ph, ep, b, b["id"], warn)
    return {"khuon": ep["khuon"]}

"""kenh.py — thông tin kênh hiện trên hình, đọc từ MỘT chỗ: config/kenh.json. Mọi khuôn lấy tên nhóm, link nhóm ở đây; để trống thì ghi chữ chung, không bịa."""
from __future__ import annotations

import json
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "config" / "kenh.json"
CHUNG = "Nhóm của kênh"


def nhom() -> dict:
    """{"ten", "link"}; chưa có thì chuỗi rỗng"""
    k = json.loads(FILE.read_text(encoding="utf-8")).get("nhom") or {} if FILE.exists() else {}
    return {"ten": str(k.get("ten") or "").strip(), "link": str(k.get("link") or "").strip()}


def hai_dong(ten: str | None = None) -> list[str]:
    """tên nhóm chia thành hai dòng dài gần bằng nhau (khuôn v6 cần đúng hai dòng)"""
    tu = (ten or nhom()["ten"] or CHUNG).split()
    if len(tu) < 2:
        return [" ".join(tu), ""]
    i = min(range(1, len(tu)), key=lambda i: abs(len(" ".join(tu[:i])) - len(" ".join(tu[i:]))))
    return [" ".join(tu[:i]), " ".join(tu[i:])]


def dan_viet() -> str:
    """dòng dặn người viết cảnh, dùng chung mọi khuôn"""
    k = nhom()
    return (f"TÊN NHÓM: «{k['ten']}». " if k["ten"] else "TÊN NHÓM: chưa có, ghi chữ chung. ") + (
        f"Link nhóm: {k['link']}. " if k["link"] else "Chưa có link nhóm: ghi chữ chung (\"Link vào nhóm\"), KHÔNG bịa link. ") + "Tên và link lấy từ config/kenh.json; máy tự điền ở cảnh mời, đừng khai lại."

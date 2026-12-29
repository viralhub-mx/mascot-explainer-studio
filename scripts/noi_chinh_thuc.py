"""noi_chinh_thuc.py — câu có nhắc tên sàn, ứng dụng, công cụ, cơ quan không, và trang chính thức nào nên lấy ảnh màn hình (config/noi_chinh_thuc.json)."""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "config" / "noi_chinh_thuc.json"
THAT = ("man_hinh", "anh_chup", "doan_phim")
THU_TU = "màn hình của chính công cụ đang được nói tới (trang giới thiệu, trang tính năng có giao diện thật; đoạn phim quay trang đó) -> trang trợ giúp, văn bản toàn chữ, chỉ khi câu nói đúng nội dung trang -> kho kênh -> ảnh kho (Pixabay, Pexels, Wikimedia) -> ảnh AI"


@lru_cache(maxsize=1)
def _bang() -> list[tuple]:
    ds = [(t, n) for n in json.loads(FILE.read_text(encoding="utf-8"))["noi"] for t in n["ten"]]
    return [(re.compile(rf"(?<!\w){re.escape(t)}(?!\w)", re.I), t, n) for t, n in sorted(ds, key=lambda x: -len(x[0]))]


def nhac(cau: str) -> list[dict]:
    """các nơi được nhắc trong câu -> [{"ten", "loai", "trang"}], mỗi nơi một lần"""
    cau, out = unicodedata.normalize("NFC", cau or ""), {}
    for rx, t, n in _bang():
        if rx.search(cau):
            out.setdefault(n["ten"][0], dict(ten=t, loai=n["loai"], trang=n["trang"]))
    return list(out.values())


def web_truoc(cau: str, loai: str | None = None) -> bool:
    """ô này lấy trang chính thức trước kho và ảnh kho: câu nhắc tên một nơi, hoặc người viết khai là ảnh màn hình / ảnh chụp thật"""
    return loai in THAT or bool(nhac(cau))



_BUOC = re.compile(r"(?<!\w)(bấm|nhấn|(vào|mở|tìm|chọn) (đúng )?(mục|phần|trang|nút|ô|dòng|cài đặt|tài khoản|ứng dụng|app|menu|tab)|làm theo (hướng dẫn|các bước|từng bước)|tải (xuống|về)|dán (vào|link|đường)|quét mã)(?!\w)", re.I)


_PHU_DINH = re.compile(r"(?<!\w)(đừng|chớ|cấm|tránh|không|khỏi|chưa)(?!\w)(?:\s+\w+){0,4}\s*$", re.I)


def _co_buoc(t: str) -> bool:
    """câu có chỉ một bước phải làm không; bước nằm sau chữ phủ định trong cùng vế ("đừng bấm link lạ") là lời dặn tránh, không cần màn hình"""
    return any(not _PHU_DINH.search(re.split(r"[,.;:!?]", t[:m.start()])[-1]) for m in _BUOC.finditer(t))


def cau_buoc(loi: list[str]) -> list[int]:
    """bài chỉ cách làm trên một nơi có thật: số thứ tự các câu chỉ một bước phải bấm, một chỗ phải vào. Bài không nhắc nơi nào, hoặc chỉ lướt qua một câu như vậy thì trả []"""
    if not any(nhac(t) for t in loi):
        return []
    o = [i for i, t in enumerate(loi, 1) if _co_buoc(unicodedata.normalize("NFC", t))]
    return o if len(o) >= 2 else []


def nhac_nho(loi: list[str], co_that: set[int]) -> list[str]:
    """loi = các câu; co_that = số thứ tự câu đã có hình thật -> dòng nhắc (không chặn), mỗi nơi một dòng"""
    gom: dict[str, tuple] = {}
    for i, t in enumerate(loi, 1):
        for n in nhac(t):
            gom.setdefault(n["trang"][0], (n, []))[1].append(i)
    return [f"cảnh báo: câu {', '.join(map(str, cau))} nhắc {n['ten']} mà chưa có hình thật nào của nơi đó: ưu tiên màn hình của chính nơi đó, trang trợ giúp toàn chữ đứng sau ({', '.join(n['trang'])}) trước ảnh kho, ảnh AI"
            for n, cau in gom.values() if not co_that & set(cau)]

"""kenh.py — thông tin kênh hiện trên hình, đọc từ MỘT chỗ: config/kenh.json. Mọi khuôn lấy tên nhóm, link nhóm ở đây; để trống thì ghi chữ chung, không bịa."""
from __future__ import annotations

import json
import re
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "config" / "kenh.json"
CHUNG = "Nhóm của kênh"


def _doc() -> dict:
    return json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}


def _nhom(k: dict) -> dict:
    return {"ten": str(k.get("ten") or "").strip(), "link": str(k.get("link") or "").strip()}


def nhom() -> dict:
    """{"ten", "link"}; chưa có thì chuỗi rỗng"""
    return _nhom(_doc().get("nhom") or {})


# ---------------------------------------------------------------- bộ nhận diện theo kênh (tên kênh, nhóm, màu)
def cac_bo() -> list[str]:
    return list(_doc().get("bo_nhan_dien") or {})


BIEU_TUONG = ("can_can",)  # hình vẽ sẵn cho nhãn = BIEU_TUONG trong remotion-app/src/the_ke/TheKe.tsx


def _nhan(ma: str, n: dict) -> dict:
    """nhãn tên kênh phía trên thẻ; khai thiếu, màu sai dạng hay biểu tượng lạ: ValueError"""
    for k in ("chu", "nen", "mau_chu", "bieu_tuong", "nen_bieu_tuong"):
        if not str(n.get(k) or "").strip():
            raise ValueError(f"kênh {ma}: nhan thiếu {k!r} trong config/kenh.json")
    for k in ("nen", "mau_chu", "nen_bieu_tuong"):
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", n[k]):
            raise ValueError(f"kênh {ma}: nhan.{k} = {n[k]!r}, cần dạng #RRGGBB")
    if n["bieu_tuong"] not in BIEU_TUONG:
        raise ValueError(f"kênh {ma}: không có biểu tượng {n['bieu_tuong']!r}; có: {', '.join(BIEU_TUONG)}")
    return dict(n)


def bo(ep: dict | None = None) -> dict:
    """bộ nhận diện của tập: episode.json "kenh", không khai thì mac_dinh -> {"ma", "ten", "nhom": {"ten", "link"}, "mau": {} = màu gốc, "nhan": chỉ có khi kênh khai}. Mã lạ: ValueError"""
    d = _doc()
    ma = str((ep or {}).get("kenh") or d.get("mac_dinh") or "")
    b = (d.get("bo_nhan_dien") or {}).get(ma)
    if b is None:
        raise ValueError(f"không có bộ nhận diện kênh {ma!r} trong config/kenh.json; có: {', '.join(cac_bo())}")
    return {"ma": ma, "ten": b["ten"], "nhom": _nhom(b["nhom"]) if "nhom" in b else nhom(), "mau": b.get("mau") or {}, **({"nhan": _nhan(ma, b["nhan"])} if b.get("nhan") else {})}


def tuong_phan(a: str, b: str) -> float:
    """tỉ lệ tương phản WCAG 2 của hai màu #RRGGBB (1 tới 21)"""
    def sang(x: str) -> float:
        v = [int(x.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        r, g, b_ = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    x, y = sorted((sang(a), sang(b)), reverse=True)
    return round((x + 0.05) / (y + 0.05), 2)


MUC, GIAY, CHU_MO = "#1F1F1F", "#FFFDF9", "#5A5854"  # chữ, nền thẻ trắng, chữ phụ: màu gốc của repo (design_tokens.json, khuon6/nen.tsx)


def do_mau(ma: str) -> list[tuple[str, str, str, float]]:
    """mọi cặp chữ/nền mà khuôn the_ke vẽ -> [(tên, màu chữ, màu nền, tỉ lệ)]. Bộ không khai màu: chỉ còn nhãn, không nhãn thì []"""
    K = bo({"kenh": ma})
    m, n = K["mau"], K.get("nhan")
    nh = [("chữ trên nhãn tên kênh", n["mau_chu"], n["nen"]), ("biểu tượng trên nhãn tên kênh", n["nen"], n["nen_bieu_tuong"])] if n else []
    if not m:
        return [(*x, tuong_phan(*x[1:])) for x in nh]
    T = m["tong"]
    o = [("phụ đề trên nền", MUC, m["nen"]), ("từ khoá phụ đề trên nền", T["A"]["c"], m["nen"])]
    o += [(f"chữ trên băng màu {k}", t["on"], t["c"]) for k, t in T.items()]
    o += [(f"chữ đậm {k} trên thẻ {k}", t["dk"], t["tint"]) for k, t in T.items()]
    o += [(f"chữ thường trên thẻ {k}", MUC, t["tint"]) for k, t in T.items()]
    o += [("chữ nhấn trên thẻ trắng", T["A"]["c"], GIAY), ("con số xanh trên thẻ trắng", T["G"]["c"], GIAY), ("chữ phụ trên thẻ trắng", CHU_MO, GIAY)] + nh
    return [(n, a, b, tuong_phan(a, b)) for n, a, b in o]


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


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3 or sys.argv[1] != "do":
        sys.exit(f"python scripts/kenh.py do <mã bộ nhận diện>   ({', '.join(cac_bo())})")
    for n, a, b, x in do_mau(sys.argv[2]):
        print(f"{x:6.2f} : 1  {n}  ({a} trên {b})")

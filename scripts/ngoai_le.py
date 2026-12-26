"""ngoai_le.py — LUẬT ĐỘ DÀI chung và NGOẠI LỆ KHAI THEO TẬP. Nơi DUY NHẤT diễn giải hai thứ này; số ở config/bang_so.json (mục "video" và "loi").

LUẬT CHUNG, mọi khuôn (Sếp chốt 26/12/2026): video thật từ 45 giây tới DƯỚI 120 giây. 45–60 giây là mức ưu tiên; dài hơn thì máy chỉ nhắc (nhac_dai),
không chặn, không phải khai gì. Từ 120 giây trở lên thì chặn. Số câu chuẩn tăng theo độ dài (so_cau).

NGOẠI LỆ (họ khuôn v6), chỉ khi cần khoảng NGOÀI luật chung (video từ 120 giây, câu dài hơn 12 từ…), phải có lời cho phép. Khai trong narration.json
(bản gốc) và episode.json (máy chép sang):
  "ngoaiLe": {
    "thoiLuong": [45, 125],            giây; chỉ nới, không siết luật chung
    "tiengMoiCau": [5, 25],            áp cho mọi câu, kể cả câu cuối
    "soCau": [30, 30],
    "choPhep": {"nguoi": "Sếp", "ngay": "2026-12-23", "nguyenVan": "<nguyên văn câu cho phép>"},
    "ghiChu": "…"                      (tuỳ)
  }

Thiếu người, ngày, nguyên văn, hoặc khoảng viết sai: coi như KHÔNG khai (loi_khai() nói rõ vì sao). Bỏ trống khoảng nào thì khoảng đó giữ số
mặc định. Tập cũ khai kiểu "lyDo" (người viết tự khai, luật 23/12/2026) vẫn đọc được, nhưng mục đó không còn cần: tập theo luật chung.
Có narration.json thì mục ở episode.json luôn theo narration.json: người viết cảnh không tự khai được. Không có ngoại lệ cho từ giọng đọc
sai, tốc độ đọc, đáy sạch, chống lặp, điểm chấm hay giới hạn số vòng.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import NamedTuple

from bang_so import BS, ho_v6

KHOA = "ngoaiLe"
KHOANG = ("thoiLuong", "tiengMoiCau", "soCau")


LOI, DAI, MO = BS["loi"], BS["loi"]["dai"], BS["mo_dau"]
UU_TIEN, TRAN = (BS["video"]["dai_min"], BS["video"]["dai_max"]), BS["video"]["dai_tran"]  # giây: mức ưu tiên; trần (video phải DƯỚI số này)
KENH = json.loads((Path(__file__).resolve().parent.parent / "config" / "chu_de.json").read_text(encoding="utf-8"))  # khán giả, lời mời: dùng chung với topics.py, research.py


class Khoang(NamedTuple):
    dai: tuple = (UU_TIEN[0], TRAN)            # giây, cho cả video thật lẫn lời ước; so bằng trong()
    tieng: tuple = tuple(LOI["tu_moi_cau"])    # tiếng mỗi câu
    cuoi: int = LOI["tu_cau_cuoi"]             # trần riêng của câu cuối
    cau: tuple | None = None                   # số câu được cho phép riêng; None = theo độ dài, xem so_cau()
    khai: bool = False                         # tập có lời cho phép riêng hợp lệ


CU = Khoang()


# ---------------------------------------------------------------- luật độ dài: mọi cổng, mọi khuôn gọi các hàm này
def trong(giay: float, dai: tuple = CU.dai) -> bool:
    """độ dài có được không. Trần chung là DƯỚI 120 giây; khoảng được cho phép riêng thì tính cả hai đầu"""
    return dai[0] <= giay and (giay < dai[1] if dai[1] == TRAN else giay <= dai[1])


def qua_tran(giay: float, dai: tuple = CU.dai) -> bool:
    return giay >= dai[0] and not trong(giay, dai)


def doan_dai(dai: tuple = CU.dai) -> str:
    return f"từ {dai[0]:g} tới dưới {dai[1]:g}" if dai[1] == TRAN else doan(dai)


QUA_TRAN = "quá trần"


def do_dai_chu() -> str:
    """nói độ dài video trong lời nhắc"""
    return f"nhắm {doan(UU_TIEN)} giây, dài nhất dưới {TRAN} giây"


def loi_dai(giay: float, dai: tuple = CU.dai) -> str | None:
    """video thật ngoài khung thì trả lời báo lỗi (bắt đầu bằng «video »), không thì None"""
    return None if trong(giay, dai) else f"video {giay:.2f} s, {QUA_TRAN if qua_tran(giay, dai) else 'ngắn quá'}: khung {doan_dai(dai)} s"


def nhac_dai(giay: float, dai: tuple = CU.dai) -> str | None:
    """dài hơn mức ưu tiên mà vẫn dưới trần: chỉ nhắc"""
    return f"{giay:.1f} s, dài hơn mức ưu tiên {doan(UU_TIEN)} s: vẫn được, khung là {doan_dai(dai)} s" if giay > UU_TIEN[1] and trong(giay, dai) else None


def soat_dai(k6: dict) -> list[str]:
    """dòng soát độ dài cho các bộ dựng họ v6"""
    dai = tuple(k6.get("dai") or CU.dai)
    e, n = loi_dai(k6["dur"], dai), nhac_dai(k6["dur"], dai)
    return [e] if e else [f"(nhắc) video {n}"] if n else []


def so_cau(giay: float | None) -> tuple:
    """số câu chuẩn: 15–20 cho bài tới 60 giây, dài hơn thì thêm 0,4 câu mỗi giây vào cả hai đầu"""
    them = round(max(0.0, float(giay or 0) - UU_TIEN[1]) * LOI["them_cau_moi_giay"])
    return tuple(x + them for x in LOI["so_cau"])


def tu_khai(n) -> bool:
    """mục kiểu cũ: người viết tự khai lý do, không kèm lời cho phép"""
    return isinstance(n, dict) and "lyDo" in n and "choPhep" not in n


def loi_khai(d: dict | None) -> str | None:
    """vì sao mục ngoaiLe không dùng được; None = hợp lệ hoặc không khai"""
    n = (d or {}).get(KHOA)
    if n is None:
        return None
    if not isinstance(n, dict):
        return "phải là một mục {…}"
    if tu_khai(n):
        return None
    cp = n.get("choPhep")
    cp = cp if isinstance(cp, dict) else {}
    thieu = [t for k, t in (("nguoi", "người cho phép"), ("ngay", "ngày"), ("nguyenVan", "nguyên văn")) if not str(cp.get(k) or "").strip()]
    if thieu:
        return "choPhep thiếu " + ", ".join(thieu)
    try:
        date.fromisoformat(str(cp["ngay"]).strip())
    except ValueError:
        return f"ngày {cp['ngay']!r} không đúng dạng YYYY-MM-DD"
    for k in KHOANG:
        v = n.get(k)
        if v is not None and not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v) and 0 < v[0] <= v[1]):
            return f"{k} phải là [thấp, cao], đang là {v!r}"
    return None if any(n.get(k) for k in KHOANG) else "không khai khoảng nào"


def khoang(d: dict | None, v6: bool | None = None) -> Khoang:
    """ngưỡng của tập. d = episode.json hoặc narration.json (file sau không ghi khuôn: truyền v6)."""
    d = d or {}
    v6 = ho_v6(d) if v6 is None else v6
    if not v6 or not d.get(KHOA) or tu_khai(d[KHOA]) or loi_khai(d):
        return CU
    n = d[KHOA]
    tieng = tuple(n.get("tiengMoiCau") or CU.tieng)
    lo, hi = n.get("thoiLuong") or CU.dai
    return Khoang((min(lo, CU.dai[0]), max(hi, CU.dai[1])), tieng, max(CU.cuoi, tieng[1]) if n.get("tiengMoiCau") else CU.cuoi, tuple(n["soCau"]) if n.get("soCau") else None, True)


def nhac(d: dict | None, v6: bool | None = None) -> list[str]:
    """dòng cảnh báo cho --validate: ngoại lệ đang bật (ai cho, nguyên văn) hoặc khai hỏng"""
    d = d or {}
    if d.get(KHOA) is None:
        return []
    if isinstance(d[KHOA], dict) and "doNhac" in d[KHOA] and set(d[KHOA]) <= {"doNhac", "ghiChu"}:
        return ["cảnh báo: mục doNhac không còn cần, mọi tập đều đo nhạc trên đúng đoạn dùng trong video (build_episode.bgm_volume)"]
    if tu_khai(d[KHOA]):
        return [f"cảnh báo: mục ngoaiLe kiểu lyDo không còn cần, tập theo luật chung (video {doan_dai()} s); muốn ngoài khoảng đó phải có choPhep"]
    k, e = khoang(d, v6), loi_khai(d)
    if not k.khai:
        return [f"cảnh báo: mục ngoaiLe không dùng được, coi như không khai: {e or 'chỉ áp cho khuôn v6'}"]
    c = d[KHOA]["choPhep"]
    return [f"cảnh báo: tập có ngoại lệ (thời lượng {doan_dai(k.dai)} s, câu {doan(k.tieng)} tiếng, {doan(k.cau) + ' câu' if k.cau else 'số câu theo độ dài'}) — {c['nguoi']}, {c['ngay']}: «{c['nguyenVan']}»"]


def doan(x: tuple) -> str:
    return f"{x[0]:g}" if x[0] == x[1] else f"{x[0]:g}–{x[1]:g}"


# ---------------------------------------------------------------- narration.json là bản gốc
def theo_loi(ep: dict, ep_dir: Path) -> dict:
    """episode (bản chép) mang đúng mục ngoaiLe của narration.json; tập không có narration.json giữ nguyên"""
    p = Path(ep_dir) / "narration.json"
    if not p.exists():
        return ep
    goc = json.loads(p.read_text(encoding="utf-8")).get(KHOA)
    ep = {k: v for k, v in ep.items() if k != KHOA or goc is not None}
    if goc is not None:
        ep[KHOA] = goc
    return ep


def dong_bo(ep_json: Path) -> bool:
    """chép mục ngoaiLe từ narration.json sang episode.json trên đĩa; True = có ghi"""
    if not ep_json.exists():
        return False
    try:
        ep = json.loads(ep_json.read_text(encoding="utf-8-sig"))
    except ValueError:  # JSON hỏng: --validate báo
        return False
    moi = theo_loi(ep, ep_json.parent)
    if moi == ep:
        return False
    ep_json.write_text(json.dumps(moi, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


# ---------------------------------------------------------------- lời nhắc cho Opus / Neon
def dien(txt: str) -> str:
    """điền số của config/bang_so.json và khán giả, lời mời của config/chu_de.json vào lời nhắc: <<dai>> (mức ưu tiên), <<tran>>, <<cau>>, <<tu>>…"""
    gia = {"dai": doan(UU_TIEN), "cau": doan(so_cau(0)), "tu": doan(CU.tieng), "cuoi": CU.cuoi, "tb": doan(tuple(LOI["tu_trung_binh"])), "dai_max": UU_TIEN[1],
           "tran": TRAN, "uoc": DAI["uoc_nen_duoi"], "c90": doan(so_cau(90)), "c120": doan(so_cau(TRAN)), "giu": doan(tuple(DAI["giu_nguoi_xem_giay"])),
           "moi": LOI["loi_moi_toi_da_cau"], "khan_gia": KENH["khan_gia"], "vi_du": KENH["vi_du_theo_khan_gia"], "loi_moi": KENH["loi_moi"],
           "khong_khi": ", ".join(json.loads((Path(__file__).resolve().parent.parent / "assets/kho/nhac.json").read_text(encoding="utf-8"))["khong_khi"]),
           "kieu": " | ".join(MO["kieu"]), "kieu_mo_ta": "\n".join(f"   - `{k}`: {v}" for k, v in MO["kieu"].items()), "so_ban": MO["so_ban"], "cau_mo": MO["so_cau"]}
    return re.sub(r"<<(\w+)>>", lambda m: str(gia[m.group(1)]), txt)


def theo(txt: str, k: Khoang) -> str:
    """lời nhắc viết cho khuôn thường -> theo ngoại lệ của tập. Không có ngoại lệ: trả đúng từng byte (giữ bộ đệm lời nhắc)."""
    if not k.khai:
        return txt
    if k.dai == CU.dai:  # chỉ được nới số từ hay số câu: vẫn nhắm mức ưu tiên
        k_dai, tran = doan(UU_TIEN), f"{UU_TIEN[1]:g}"
    else:
        k_dai, tran = doan(k.dai), f"{k.dai[1]:g}"
    cau, tieng = doan(k.cau or so_cau(0)), doan(k.tieng)
    for a, b in ((rf"{doan(so_cau(0))} câu", f"{cau} câu"), (rf"{doan(CU.tieng)} (từ|TỪ)", rf"{tieng} \1"), (rf"{doan(UU_TIEN)} (giây|s)\b", rf"{k_dai} \1"), (r"~50 (giây|s)\b", rf"tối đa {tran} \1"),
                 (rf"(câu (?:CTA )?cuối) ≤ {CU.cuoi}", rf"\1 ≤ {k.cuoi:g}")):
        txt = re.sub(a, b, txt)
    return txt + ghi_chu(k)


def ghi_chu(k: Khoang) -> str:
    if not k.khai:
        return ""
    return (f"\n\nNGOẠI LỆ CỦA TẬP NÀY (người có quyền đã cho phép, thắng mọi chỗ ghi khác): video {doan_dai(k.dai)} giây, {doan(k.cau) + ' câu' if k.cau else 'số câu theo độ dài'}, mỗi câu {doan(k.tieng)} tiếng. "
            "KHÔNG rút ngắn, tách, gộp hay viết lại lời để vừa khuôn thường. Câu dài được máy tự chia phụ đề thành nhiều đoạn ngắn.\n")

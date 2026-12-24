"""ngoai_le.py — NGOẠI LỆ KHAI THEO TẬP (khuôn v6): thời lượng, số tiếng mỗi câu, số câu. Nơi DUY NHẤT đọc và diễn giải mục này.

Tập không khai: theo config/bang_so.json (video.dai_min–dai_max giây; mục "loi": số câu, số từ mỗi câu). Khai trong narration.json (bản gốc)
và episode.json (máy chép sang). Có 2 cách:

1. NGƯỜI VIẾT KHAI LÝ DO (Sếp chốt 23/12/2026), khi cắt cho vừa khuôn thì người xem hiểu sai hoặc không làm theo được:
  "ngoaiLe": {"thoiLuong": [45, 120], "lyDo": "<vì sao không cắt được>"}      (thoiLuong, soCau: tuỳ)
  Video thật ≤ 120 giây, lời ước ≤ 115 giây; câu vẫn 7–12 từ. Lý do và thời lượng hiện rõ trong narration.md: Sếp duyệt lời là duyệt luôn độ dài.

2. NGƯỜI CÓ QUYỀN CHO PHÉP RIÊNG, khi cần khoảng khác (vd câu dài hơn, video quá 120 giây):
  "ngoaiLe": {
    "thoiLuong": [45, 125],            giây
    "tiengMoiCau": [5, 25],            áp cho mọi câu, kể cả câu cuối
    "soCau": [30, 30],
    "choPhep": {"nguoi": "Sếp", "ngay": "2026-12-23", "nguyenVan": "<nguyên văn câu cho phép>"},
    "ghiChu": "…"                      (tuỳ)
  }

Thiếu lý do / người, ngày, nguyên văn, hoặc khoảng viết sai: coi như KHÔNG khai (loi_khai() nói rõ vì sao). Bỏ trống khoảng nào thì khoảng đó giữ số
mặc định. Có narration.json thì mục ở episode.json luôn theo narration.json: người viết cảnh không tự khai được. Không có ngoại lệ cho từ giọng đọc
sai, tốc độ đọc, đáy sạch, chống lặp, điểm chấm hay giới hạn số vòng.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import NamedTuple

from bang_so import BS

KHOA = "ngoaiLe"
KHOANG = ("thoiLuong", "tiengMoiCau", "soCau")


LOI, DAI, MO = BS["loi"], BS["loi"]["dai"], BS["mo_dau"]
KENH = json.loads((Path(__file__).resolve().parent.parent / "config" / "chu_de.json").read_text(encoding="utf-8"))  # khán giả, lời mời: dùng chung với topics.py, research.py


class Khoang(NamedTuple):
    dai: tuple = (BS["video"]["dai_min"], BS["video"]["dai_max"])  # giây, video thật
    tieng: tuple = tuple(LOI["tu_moi_cau"])    # tiếng mỗi câu
    cuoi: int = LOI["tu_cau_cuoi"]             # trần riêng của câu cuối
    cau: tuple = tuple(LOI["so_cau"])          # số câu
    khai: bool | str = False                   # tập có ngoại lệ hợp lệ: True = người có quyền cho phép riêng; chuỗi = lý do người viết khai

    @property
    def uoc(self) -> tuple:
        """khoảng cho thời lượng ƯỚC trước khi đọc: chừa chỗ dưới trần video thật (cho phép riêng quá trần thì theo đúng khoảng được cho)"""
        lo, hi = self.dai
        return (lo, hi if hi > DAI["tran_that"] else min(hi, DAI["tran_uoc"]))


CU = Khoang()


def _so_khoang(v) -> bool:
    return isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v) and 0 < v[0] <= v[1]


def tu_khai(n) -> bool:
    """mục do NGƯỜI VIẾT khai lý do (không kèm lời cho phép riêng)"""
    return isinstance(n, dict) and "lyDo" in n and "choPhep" not in n


def _loi_ly_do(n: dict) -> str | None:
    if not isinstance(n["lyDo"], str) or not n["lyDo"].strip():
        return "lyDo để trống"
    if n.get("tiengMoiCau") is not None:
        return "đổi số tiếng mỗi câu phải có choPhep riêng, không tự khai được"
    v, tran = n.get("thoiLuong"), DAI["tran_that"]
    if v is not None and not (_so_khoang(v) and CU.dai[0] <= v[0] and CU.dai[1] < v[1] <= tran):
        return f"thoiLuong tự khai phải nằm trong [{CU.dai[0]}, {tran}] và dài hơn {CU.dai[1]}, đang là {v!r}"
    if n.get("soCau") is not None and not _so_khoang(n["soCau"]):
        return f"soCau phải là [thấp, cao], đang là {n['soCau']!r}"
    return None


def gon_tu_khai(n) -> dict | None:
    """mục ngoaiLe lấy từ câu trả lời của người viết (Opus): chỉ giữ phần người viết được khai; lời cho phép riêng thì không bao giờ lấy từ đây"""
    if not tu_khai(n):
        return None
    n = {k: n[k] for k in ("thoiLuong", "soCau", "lyDo") if n.get(k) is not None}
    return None if "lyDo" not in n or _loi_ly_do(n) else n


def loi_khai(d: dict | None) -> str | None:
    """vì sao mục ngoaiLe không dùng được; None = hợp lệ hoặc không khai"""
    n = (d or {}).get(KHOA)
    if n is None:
        return None
    if not isinstance(n, dict):
        return "phải là một mục {…}"
    if tu_khai(n):
        return _loi_ly_do(n)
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
    v6 = d.get("khuon") == "v6" if v6 is None else v6
    if not v6 or not d.get(KHOA) or loi_khai(d):
        return CU
    n = d[KHOA]
    if tu_khai(n):
        return Khoang(tuple(n.get("thoiLuong") or (CU.dai[0], DAI["tran_that"])), CU.tieng, CU.cuoi, tuple(n.get("soCau") or (CU.cau[0], DAI["cau_120_giay"])), n["lyDo"].strip())
    tieng = tuple(n.get("tiengMoiCau") or CU.tieng)
    return Khoang(tuple(n.get("thoiLuong") or CU.dai), tieng, max(CU.cuoi, tieng[1]) if n.get("tiengMoiCau") else CU.cuoi, tuple(n.get("soCau") or CU.cau), True)


def nhac(d: dict | None, v6: bool | None = None) -> list[str]:
    """dòng cảnh báo cho --validate: ngoại lệ đang bật (ai cho, nguyên văn) hoặc khai hỏng"""
    d = d or {}
    if d.get(KHOA) is None:
        return []
    if isinstance(d[KHOA], dict) and "doNhac" in d[KHOA] and set(d[KHOA]) <= {"doNhac", "ghiChu"}:
        return ["cảnh báo: mục doNhac không còn cần, mọi tập đều đo nhạc trên đúng đoạn dùng trong video (build_episode.bgm_volume)"]
    k, e = khoang(d, v6), loi_khai(d)
    if not k.khai:
        return [f"cảnh báo: mục ngoaiLe không dùng được, coi như không khai: {e or 'chỉ áp cho khuôn v6'}"]
    if tu_khai(d[KHOA]):
        return [f"cảnh báo: tập dài hơn khuôn (video tối đa {k.dai[1]:g} s, lời ước tối đa {k.uoc[1]:g} s), người viết khai lý do: «{k.khai}»"]
    c = d[KHOA]["choPhep"]
    return [f"cảnh báo: tập có ngoại lệ (thời lượng {doan(k.dai)} s, câu {doan(k.tieng)} tiếng, {doan(k.cau)} câu) — {c['nguoi']}, {c['ngay']}: «{c['nguyenVan']}»"]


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
    """điền số của config/bang_so.json và khán giả, lời mời của config/chu_de.json vào lời nhắc: <<dai>>, <<cau>>, <<tu>>…"""
    gia = {"dai": doan(CU.dai), "dai_min": CU.dai[0], "cau": doan(CU.cau), "tu": doan(CU.tieng), "cuoi": CU.cuoi, "tb": doan(tuple(LOI["tu_trung_binh"])), "dai_max": CU.dai[1],
           "tran": DAI["tran_that"], "uoc": DAI["tran_uoc"], "c90": DAI["cau_90_giay"], "c120": DAI["cau_120_giay"], "giu": doan(tuple(DAI["giu_nguoi_xem_giay"])),
           "moi": LOI["loi_moi_toi_da_cau"], "khan_gia": KENH["khan_gia"], "vi_du": KENH["vi_du_theo_khan_gia"], "loi_moi": KENH["loi_moi"],
           "khong_khi": ", ".join(json.loads((Path(__file__).resolve().parent.parent / "assets/kho/nhac.json").read_text(encoding="utf-8"))["khong_khi"]),
           "kieu": " | ".join(MO["kieu"]), "kieu_mo_ta": "\n".join(f"   - `{k}`: {v}" for k, v in MO["kieu"].items()), "so_ban": MO["so_ban"], "cau_mo": MO["so_cau"]}
    return re.sub(r"<<(\w+)>>", lambda m: str(gia[m.group(1)]), txt)


def theo(txt: str, k: Khoang) -> str:
    """lời nhắc viết cho khuôn thường -> theo ngoại lệ của tập. Không có ngoại lệ: trả đúng từng byte (giữ bộ đệm lời nhắc)."""
    if not k.khai:
        return txt
    if isinstance(k.khai, str):  # người viết tự khai: luật chung đã nêu cách dài hơn khuôn, chỉ thêm ghi chú của tập
        return txt + ghi_chu(k)
    dai, cau, tieng, tran = doan(k.dai), doan(k.cau), doan(k.tieng), f"{k.dai[1]:g}"
    for a, b in ((rf"{doan(CU.cau)} câu", f"{cau} câu"), (rf"{doan(CU.tieng)} (từ|TỪ)", rf"{tieng} \1"), (rf"{doan(CU.dai)} (giây|s)\b", rf"{dai} \1"), (r"~50 (giây|s)\b", rf"tối đa {tran} \1"),
                 (rf"(câu (?:CTA )?cuối) ≤ {CU.cuoi}", rf"\1 ≤ {k.cuoi:g}")):
        txt = re.sub(a, b, txt)
    return txt + ghi_chu(k)


def ghi_chu(k: Khoang) -> str:
    if not k.khai:
        return ""
    if isinstance(k.khai, str):
        return (f"\n\nTẬP NÀY DÀI HƠN KHUÔN (thắng mọi chỗ ghi {doan(CU.dai)} giây, {doan(CU.cau)} câu): video tối đa {k.dai[1]:g} giây, lời ước tối đa {k.uoc[1]:g} giây, "
                f"vẫn {doan(k.tieng)} từ mỗi câu, câu cuối ≤ {k.cuoi:g}. Lý do người viết khai: «{k.khai}». "
                f"Lý do chỉ đúng khi cắt đi thì người xem hiểu sai hoặc không làm theo được; dài vì gộp nhiều chủ đề thì phải tách tập. "
                f"Cứ {doan(tuple(DAI['giu_nguoi_xem_giay']))} giây cần một câu giữ người xem.\n")
    return (f"\n\nNGOẠI LỆ CỦA TẬP NÀY (người có quyền đã cho phép, thắng mọi chỗ ghi khác): video {doan(k.dai)} giây, {doan(k.cau)} câu, mỗi câu {doan(k.tieng)} tiếng. "
            "KHÔNG rút ngắn, tách, gộp hay viết lại lời để vừa khuôn thường. Câu dài được máy tự chia phụ đề thành nhiều đoạn ngắn.\n")

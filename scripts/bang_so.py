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
KHUON_CU_KE = "cu_ke"                 # khuôn kể chuyện một mình cú luật sư (docs/KHUON_CU_KE.md, Sếp chốt 25/12/2026); tên hiển thị ở assets/kho/cu_ke.json
KE_CHUYEN = (KHUON_CU_GA, KHUON_CU_KE)  # cùng bộ dựng scripts/khuon_cu_ga.py
KHUON_THE_KE = "the_ke"               # thẻ thông tin, không nhân vật, không búa (docs/KHUON_THE_KE.md); tên hiển thị ở assets/kho/the_ke.json
HO_V6 = (KHUON_V6, *KE_CHUYEN, KHUON_THE_KE)  # cùng luồng: episode.json chỉ giữ lời, canh.json giữ cảnh, dung_v6.py dựng, qa_v6.py kiểm
BO_CUC = ("B", "C", "A")
NGHIA = ("canh_bao", "thong_tin", "da_kiem", "vi_du")


def ho_v6(ep: dict | None) -> bool:
    """tập đi đường dựng của họ v6 (v6, cu_ga, cu_ke, the_ke)"""
    return (ep or {}).get("khuon") in HO_V6


def the_ke(ep: dict | None) -> bool:
    """tập khuôn thẻ thông tin: không có cú, không có búa mở màn"""
    return (ep or {}).get("khuon") == KHUON_THE_KE


def ke_chuyen(ep: dict | None) -> bool:
    """tập dựng bằng bộ dựng kể chuyện (cu_ga, cu_ke)"""
    return (ep or {}).get("khuon") in KE_CHUYEN


def la_khuon_moi(ep: dict) -> bool:
    k = ep.get("khuon")
    if k in (None, "", *HO_V6):  # họ v6 đi đường dựng riêng (dung_v6.py), không qua compose_scene
        return False
    if k != KHUON_MOI:
        raise ValueError(f'"khuon": {k!r} không có — chỉ có "{KHUON_MOI}", {", ".join(chr(34) + k + chr(34) for k in HO_V6)} (bỏ dòng này = khuôn cũ)')
    return True


def bua_dau_v5(ep: dict | None) -> bool:
    """tập v5 khai "buaDau": true = búa mở màn trong 1 giây đầu như mọi khuôn mới (27/12/2026). Tập v5 cũ không khai thì dựng y như lúc trước"""
    return bool((ep or {}).get("buaDau")) and (ep or {}).get("khuon") == KHUON_MOI


def nhip_moi(ep: dict) -> bool:
    """bộ chỉnh nhịp chuẩn là MẶC ĐỊNH; chỉ tập cũ (không khai khuôn mới) còn ghi "voiceTempo" mới đi đường 1 hệ số như lúc dựng"""
    return la_khuon_moi(ep) or ho_v6(ep) or "voiceTempo" not in ep


def _doc(ten: str) -> dict:
    return json.loads((ROOT / "config" / ten).read_text(encoding="utf-8"))


def giong_doc(khoa: str) -> dict:
    """số liệu của một giọng (config/voice_profile.json mục "giong_doc"): eleven = Quoc Thinh, vieneu = Hải Đăng"""
    return _doc("voice_profile.json")["giong_doc"][khoa]


def giong_cua(ep: dict | None = None) -> str:
    """giọng tập sẽ dùng: khai tên một giọng VieNeu ở "voice" thì đúng giọng đó, còn lại theo giọng đứng đầu bảng model (bước "giong")"""
    return "vieneu" if _khai_vieneu(ep) else _doc("model_buoc.json")["buoc"]["giong"]["thu_tu"][0]


def _khai_vieneu(ep: dict | None) -> str | None:
    v, e = (ep or {}).get("voice"), giong_doc("eleven")
    return v if v and v.casefold() not in [x.casefold() for x in (e["ten"], *e["ten_khac"])] else None


def nhip_uoc(ep: dict | None = None) -> tuple[float, float]:
    """(từ mỗi giây, giây nghỉ sau mỗi câu) để ước độ dài khi chưa có tiếng, theo giọng tập sẽ dùng"""
    g = giong_doc(giong_cua(ep))
    return float(g["words_per_sec"]), float(g["pause_per_sentence_sec"])


def tran_toc_do(khoa: str = "vieneu") -> float:
    """trần tiếng/giây của một câu, riêng từng giọng (cổng S3)"""
    return float(BS["giong"]["tran_tieng_giay"] if khoa == "vieneu" else giong_doc(khoa)["tran_tieng_giay"])


def chan_toc_do(khoa: str = "vieneu") -> bool:
    """câu quá trần thì dừng (bước giọng và cổng S3) hay chỉ ghi số đo. Đổi ở một chỗ: config/voice_profile.json, giong_doc.<giọng>.chan_tran_toc_do; không khai là chặn"""
    return bool(giong_doc(khoa).get("chan_tran_toc_do", True))


def ten_vieneu(ep: dict | None = None) -> str:
    """tên giọng đưa cho VieNeu: giọng tập khai, không khai thì giọng dự phòng của kênh (Hải Đăng)"""
    return _khai_vieneu(ep) or giong_doc("vieneu")["ten"]


def so_tieng(text: str) -> int:
    """số tiếng (âm tiết) khi đọc: "15%" = mười lăm phần trăm = 4 tiếng; chữ Việt cách nhau dấu cách = 1 tiếng"""
    import re
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from vi_text import DOC_AI, doc_ai, expand_numbers
    text = doc_ai(text).replace(DOC_AI[0], "ây ai")  # "AI" đọc hai tiếng
    ws = [re.sub(r"^[^\w]+|[^\w%]+$", "", w) for w in text.split()]
    return len(expand_numbers([w for w in ws if re.search(r"\w", w)])[0])

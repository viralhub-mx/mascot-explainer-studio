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


# ------------------------------------------------------------------ thẻ hiển thị (2.1), cú tác động (2.2), khung cuối (2.5)
# kiểu -> các trường bắt buộc; "bo_cuc": bố cục kiểu đó đứng được
KIEU = {
    "anh_tran": {"can": ("image", "chu"), "bo_cuc": "BC"},
    "anh_so": {"can": ("image", "so"), "bo_cuc": "BC"},
    "chong_anh": {"can": ("items",), "bo_cuc": "B"},
    "khung_may": {"can": ("items", "nut"), "bo_cuc": "BC"},
    "logo_vat": {"can": ("image", "logo"), "bo_cuc": "BC"},
    "dong_tien": {"can": ("tu", "den"), "bo_cuc": "B"},
    "lo_ra": {"can": ("image", "chu", "che"), "bo_cuc": "BC"},
    "anh_nen_cu": {"can": ("image", "chu"), "bo_cuc": "C"},
}
KHUNG_CUOI = {
    "binh_luan": {"can": ("image", "tieuDe", "cauHoi", "moi"), "bo_cuc": "B"},
    "the_nhom": {"can": ("image", "tieuDe", "phu", "nut", "nutXong"), "bo_cuc": "B"},
    "go_bua": {"can": ("image", "items", "moi", "moiAt"), "bo_cuc": "B"},
}
VIEC = ("go", "day", "keo", "bam", "hat", "xe", "bua")
# việc hợp với từng kiểu (vật chính là gì thì làm được việc đó); việc đầu tiên là mặc định
VIEC_KIEU = {
    "anh_tran": ("go", "day", "keo", "hat", "xe"), "anh_so": ("go", "hat", "xe"), "chong_anh": ("day", "go", "keo"),
    "khung_may": ("bam",), "logo_vat": ("go", "day"), "dong_tien": ("keo",), "lo_ra": ("xe", "hat"), "anh_nen_cu": ("go", "day", "keo"),
    "binh_luan": ("bam",), "the_nhom": ("bam",), "go_bua": ("bua",),
}
TIENG = {"go": "cu_go", "day": "cu_day", "keo": "cu_keo", "bam": "send", "hat": "cu_hat", "xe": "cu_xe"}
TU_CHAY = ("dong_tien", "khung_may", "lo_ra", "binh_luan", "the_nhom")  # kiểu có vật chính luôn phải chuyển động
VAO_THE = 0.7   # thẻ vào xong, đứng yên rồi mới được chạm
LAY_DA, ROI = 0.44, 0.26
CHE_LAU, LO_LAU = 1.2, 1.4
GIU = {"go": 0.16, "day": 0.42, "keo": 0.42, "bam": 0.16, "hat": 0.16, "xe": 0.26}


def la_the_khuon(c: dict) -> bool:
    return c.get("type") in ("hienThi", "khungCuoi")


def anh_cua(c: dict):
    """mọi ô ảnh của một thẻ hiển thị: (đường chỉ, nơi chứa)"""
    if c.get("image"):
        yield "", c
    for k, it in enumerate(c.get("items") or []):
        if it.get("image"):
            yield f".{k}", it
    for sd in ("tu", "den"):
        if isinstance(c.get(sd), dict) and c[sd].get("image"):
            yield f".{sd}", c[sd]


def soat_the(c: dict, w: str) -> None:
    bang = KIEU if c["type"] == "hienThi" else KHUNG_CUOI
    if c.get("kieu") not in bang:
        raise KhuonError(f"{w}: kieu {c.get('kieu')!r} không có; chọn trong {sorted(bang)} hoặc \"auto\"")
    thieu = [k for k in bang[c["kieu"]]["can"] if not c.get(k)]
    if thieu:
        raise KhuonError(f"{w}: kiểu {c['kieu']} thiếu {thieu}")
    if c["kieu"] == "chong_anh" and len(c["items"]) not in (2, 3):
        raise KhuonError(f"{w}: chong_anh cần 2–3 ảnh")
    if c["kieu"] == "khung_may" and len(c["items"]) > 3:
        raise KhuonError(f"{w}: khung_may tối đa 3 dòng")
    if c["kieu"] == "go_bua" and not (1 <= len(c["items"]) <= 3 and all(i.get("at") for i in c["items"])):
        raise KhuonError(f"{w}: go_bua cần 1–3 dòng, dòng nào cũng có \"at\" (chữ đang đọc khi búa đập)")


def moc_the(c: dict, at, start: float, w: str, image_meta) -> None:
    """mốc giây cho các phần của thẻ hiển thị / khung cuối (compose_scene gọi sau khi đã có c['t'] và mốc items)"""
    soat_the(c, w)
    t = c["t"]
    for duong, noi in anh_cua(c):
        noi["image"] = image_meta(noi["image"], w + duong)
    c["soT"] = max(t, at(c.get("soAt"), t, w))
    if c.get("phuAt"):
        c["phuT"] = max(t, at(c["phuAt"], t, w))
    if c["kieu"] == "chong_anh":  # ảnh nằm đủ trên màn ngay từ đầu (xem kịp), tới chữ nào thì ảnh đó sáng màu
        for k, it in enumerate(c["items"]):
            it["sangT"] = max(t, at(it.get("at"), t + 0.3 * k, w))
            it["t"] = round(t + 0.14 * k, 3)
            it.pop("_anchorT", None)
    if c["kieu"] in ("khung_may", "logo_vat"):
        for k, it in enumerate(c.get("items") or []):
            if it.get("at"):
                it["sangT"] = max(t, at(it["at"], t, w))
                # dòng đầu có mặt cùng thẻ, chưa đánh dấu (khung không trống); đọc tới mới tích. Dòng sau hiện theo chữ
                it["t"] = t if k == 0 and c["kieu"] == "khung_may" else it["sangT"]
                if k == 0 and c["kieu"] == "khung_may":
                    it.pop("_anchorT", None)
    if c["kieu"] == "dong_tien":
        for sd in ("tu", "den"):  # ô có mặt từ đầu; "soT" = lúc hiện số tiền và sáng viền
            if c[sd].get("at"):
                c[sd]["soT"] = max(t, at(c[sd]["at"], t, w))
        if c.get("mat"):
            c["matT"] = max(t + 0.3, at(c.get("matAt"), t + 0.8, w))
    if c.get("tem"):
        c["temT"] = max(t + 0.3, at(c.get("temAt"), t + 1.0, w))
    if c["kieu"] == "binh_luan":
        c["goT"] = round(t + 0.25, 3)
        c["guiT"] = round(max(t + 1.2, at(c.get("guiAt"), t + 2.0, w)), 3)
        c["moiT"] = round(max(c["t"] + 0.4, at(c.get("moiAt"), c["guiT"] + 0.4, w)), 3)
    if c["kieu"] == "go_bua":
        c["buaT"] = [round(max(t + 0.95 + 0.5 * k, at(it["at"], t, w)), 3) for k, it in enumerate(c["items"])]
        for k in range(1, len(c["buaT"])):  # hai nhát cách nhau ít nhất 0,5 s để kịp vung
            c["buaT"][k] = round(max(c["buaT"][k], c["buaT"][k - 1] + 0.5), 3)
        for it, tb in zip(c["items"], c["buaT"]):
            it["t"] = tb
        c["moiT"] = round(max(c["buaT"][-1] + 0.45, at(c["moiAt"], t, w)), 3)


def moc_cu(ph: dict, stack: list[dict], at, start: float, end: float, w: str, warn) -> tuple[dict | None, list]:
    """phrase["cuLam"] = {"viec", "vao": chữ đang đọc} -> (beat["cuLam"], tiếng động). Thẻ hiển thị mà không khai thì báo:
    cú lên hình phải gây ra việc gì đó (Sếp chê v5)."""
    the = next((c for c in stack if la_the_khuon(c)), None)
    cl = ph.get("cuLam")
    if the is None:
        if cl:
            raise KhuonError(f"{w}: cuLam cần một thẻ hienThi / khungCuoi trong câu này")
        return None, []
    khac = [c["type"] for c in stack if c is not the and c["type"] != "header"]
    if khac:
        raise KhuonError(f"{w}: thẻ {the['type']} chiếm cả vùng thẻ, không đứng chung với {khac}")
    if the["kieu"] == "go_bua":
        if the["t"] < start - 1e-6:
            return None, []  # câu sau của cùng khung cuối
        return {"viec": "bua", "t": the["buaT"][0]}, [(t, "stamp") for t in the["buaT"]]
    # cú không lên thẻ: thẻ TỰ làm việc của nó đúng chữ (tiền tự chạy, nút tự nhận, tờ che tự mở) — "tuLam" hoặc mặc định
    co_cu = bool(cl)
    if not cl:
        cl = ph.get("tuLam") or ({} if the["kieu"] in TU_CHAY and the["t"] >= start - 1e-6 else None)
        if cl is None:
            return None, []
    viec = cl.get("viec") or VIEC_KIEU[the["kieu"]][0]
    if viec not in VIEC_KIEU[the["kieu"]]:
        raise KhuonError(f"{w}: việc {viec!r} không hợp kiểu {the['kieu']}; chọn trong {VIEC_KIEU[the['kieu']]}")
    if viec in ("hat", "xe") and not the.get("che"):
        raise KhuonError(f"{w}: việc {viec!r} cần \"che\" (chữ trên tờ che)")
    yen = the["t"] + (1.0 if the["kieu"] == "logo_vat" else VAO_THE)  # biển treo còn đung đưa lâu hơn
    if the["kieu"] == "chong_anh":
        yen = max(yen, the["items"][1]["t"] + 0.85)
    t = max(at(cl.get("vao"), the["t"] + 1.0, w), yen)
    tre = end - GIU[viec] - ROI
    if t > tre:  # chạm sát cuối câu thì cú chưa kịp về chỗ
        t = max(yen, tre)
    if viec in ("hat", "xe"):  # tờ che đủ lâu để đọc, thứ lộ ra cũng đủ lâu để xem (không thì thành chớp hình)
        t = max(t, the["t"] + CHE_LAU)
        if end - t < LO_LAU:
            warn(f"{w}: thứ lộ ra chỉ ở trên màn {end - t:.1f} s (< {LO_LAU} s) — chọn chữ neo sớm hơn, hoặc việc khác")
    if t + GIU[viec] + ROI > end + 0.05:
        warn(f"{w}: câu quá ngắn cho việc {viec!r}, cú về chỗ trễ {t + GIU[viec] + ROI - end:.2f} s")
    the_t = {"dong_tien": "den", "logo_vat": None}.get(the["kieu"])
    if the_t and not the[the_t].get("at"):
        the[the_t]["soT"] = round(t + GIU[viec], 3)  # tiền tới nơi thì ô đích mới sáng
    if the.get("tem") and not the.get("temAt"):
        the["temT"] = round(t, 3)
    return {"viec": viec, "t": round(t, 3), **({} if co_cu else {"cu": False})}, [(round(t, 3), TIENG[viec])]


def viec_lap(beats: list[dict]) -> tuple[int, list[str]]:
    """(số lần cú lên thẻ, các động tác bị lặp)"""
    from collections import Counter
    ds = [b["cuLam"]["viec"] for b in beats if b.get("cuLam") and b["cuLam"].get("cu") is not False]
    return len(ds), [k for k, n in Counter(ds).items() if n > 1]


def doi_dang(beats: list[dict]) -> list[str]:
    """hai câu liền nhau không cùng dáng, không dáng nào dùng dồn: đổi sang dáng ít dùng nhất CÙNG NHÓM NGHĨA"""
    from collections import Counter
    nhom, dem, ghi, truoc = BS["cu"]["nhom_dang"], Counter(), [], None
    tran = max(2, int(len(beats) * 0.25))
    for b in beats:
        p = b["caption"].get("pose") or "pointing"
        ho = next((v for v in nhom.values() if p in v), [p])
        if (p == truoc or dem[p] >= tran) and len(ho) > 1:
            moi = min((x for x in ho if x != truoc), key=lambda x: (dem[x], ho.index(x)))
            if moi != p:
                ghi.append(f"{b['id']}: {p} -> {moi}")
                b["caption"]["pose"] = p = moi
        dem[p] += 1
        truoc = p
    return ghi


# ------------------------------------------------------------------ màu có nghĩa (2.4)
_CANH_BAO = r"(không|mất|phí|trừ|trượt|lệch|khoá|khóa|hụt|phạt|treo|sai|cấm|chậm|rủi ro|thiếu)"
_DA_KIEM = r"(được|đúng|khớp|đạt|xong|đã|về tay|nhận|an toàn|đủ|thật)"
TONE = {"canh_bao": "accent", "thong_tin": "blue", "da_kiem": "green"}


def doan_nghia(text: str) -> str:
    """nghĩa của một nhãn theo chữ trên nhãn; "ví dụ" thắng, rồi cảnh báo, rồi đã kiểm, còn lại là thông tin"""
    import re
    t = f" {text.lower()} "
    if re.search(r"ví dụ", t):
        return "vi_du"
    if re.search(rf"(?<!\w){_CANH_BAO}(?!\w)", t):
        return "canh_bao"
    if re.search(rf"(?<!\w){_DA_KIEM}(?!\w)", t):
        return "da_kiem"
    return "thong_tin"


def to_mau(c: dict, w: str, warn) -> None:
    """điền "nghia" còn thiếu theo chữ; nhãn VÍ DỤ phải vàng; nhãn mất tiền / cảnh báo không được xanh lá"""
    def soat(o: dict, khoa: str, text: str):
        if not text:
            return
        doan = doan_nghia(text)
        if not o.get(khoa):
            o[khoa] = doan
        elif o[khoa] not in ("canh_bao", "thong_tin", "da_kiem", "vi_du", "thuong"):
            raise KhuonError(f"{w}: {khoa} {o[khoa]!r} không có; chọn canh_bao | thong_tin | da_kiem | vi_du | thuong")
        elif doan == "vi_du" and o[khoa] != "vi_du":
            warn(f"{w}: nhãn «{text}» là ví dụ -> màu vàng")
            o[khoa] = "vi_du"
        elif doan == "canh_bao" and o[khoa] == "da_kiem":
            warn(f"{w}: nhãn «{text}» nói chuyện mất tiền / cảnh báo mà tô xanh lá — xem lại nghĩa")
    if c["type"] == "header" and c.get("pill"):
        soat(c, "pillNghia", c["pill"])
        c["pillTone"] = TONE.get(c["pillNghia"], c.get("pillTone", "accent"))
    if la_the_khuon(c):
        soat(c, "nghia", " ".join(str(c.get(k) or "") for k in ("chu", "nhan", "phu", "nut", "tieuDe")).strip())
        if c.get("nhan"):
            soat(c, "nhanNghia", c["nhan"])
        for it in c.get("items") or []:
            soat(it, "nghia", it.get("text") or it.get("nhan") or "")
        for sd in ("tu", "den"):
            if isinstance(c.get(sd), dict) and c[sd].get("so"):
                c[sd].setdefault("nghia", "da_kiem" if sd == "den" else "thong_tin")


def ap_dung(ep: dict, beats: list[dict], phrases: list[dict], warn) -> dict:
    """điền boCuc cho từng câu; trả về các trường thêm vào scene.json"""
    for b, ph in zip(beats, phrases):
        if b["caption"].get("pose") == "sign":  # khuôn v5 bỏ bảng "Đến lượt bạn!": dáng cầm bảng sẽ là bảng trống
            b["caption"]["pose"] = "thumbsup"
        the = next((c for c in b["cards"] if la_the_khuon(c)), None)
        if the:
            duoc = (KIEU if the["type"] == "hienThi" else KHUNG_CUOI)[the["kieu"]]["bo_cuc"]
            muon = ph.get("boCuc") or ("C" if duoc == "C" else ep.get("boCuc") or BS["bo_cuc"]["mac_dinh"])
            if muon not in duoc:
                warn(f"{b['id']}: kiểu {the['kieu']} không đứng được bố cục {muon} -> {duoc[0]}")
                muon = duoc[0]
            b["boCuc"] = muon
        else:
            b["boCuc"] = chon_bo_cuc(ph, ep, b, b["id"], warn)
    for g in doi_dang(beats):
        print(f"[DÁNG CÚ] {g}")
    n, lap = viec_lap(beats)
    if n > BS["cu"]["tuong_tac_toi_da"]:
        warn(f"cú lên thẻ {n} lần > {BS['cu']['tuong_tac_toi_da']}: chỉ giữ ở ý chốt, câu khác đổi cuLam thành tuLam (thẻ tự chạy)")
    if lap:
        warn(f"cú lặp động tác {lap}: mỗi lần lên thẻ một động tác khác nhau")
    return {"khuon": ep["khuon"]}

#!/usr/bin/env python3
"""khuon_the_ke.py — bộ dựng khuôn the_ke (docs/KHUON_THE_KE.md): thẻ thông tin, không có nhân vật, không có búa mở màn.

Cùng luồng với họ v6: episode.json chỉ giữ lời, canh.json giữ cảnh; khuon6.ghep / soat / ban_do / so_la chuyển tập của khuôn này sang đây.
Mốc viết như mọi khuôn: "6:bấm chọn" = lúc đọc cụm đó ở câu 6; "S6" đầu câu 6; "E6" hết câu 6; cộng trừ giây: "6:chọn+0.3".

  python scripts/khuon_the_ke.py bang      bảng tra cho người viết file cảnh
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kenh  # noqa: E402
import khuon6  # noqa: E402
import ngoai_le  # noqa: E402
from bang_so import BS, KHUON_THE_KE as MA  # noqa: E402
from khuon6 import FPS, LoiCanh, Moc, PUB, doc_kho, rong_chu  # noqa: E402

SO = BS["the_ke"]
VU, CH = SO["vung"], SO["chu"]
W, RONG_DUOI = VU["w"], SO["cot_nut"]["x"] - VU["x"]
HUONG = ("slide_left", "slide_up", "slide_right", "slide_up")  # = HUONG trong remotion-app/src/the_ke/TheKe.tsx
_HINH = re.compile(r"\.(jpe?g|png|webp|svg)$", re.I)
CAM_HINH = ("mascot", "cu_ga/", "cu_ke/")  # khuôn này không có nhân vật nào của kênh

# kiểu: (dùng làm gì, trường bắt buộc, trường thêm)
KIEU = {
    "anh_tran": ("ảnh thật tràn khung + thẻ chữ to; hợp câu mở đầu, câu nói về một vật, một con số", "anh dong",
                 "`anh`; `dong` 1–2 dòng chữ; `doi` {dong, luc} thay chữ khi đọc tới; `tem` {chu, luc, doi?: {chu, luc}} con dấu đập xuống, `doi` là chữ thay vào sau; `so` {gia_tri, don_vi, luc, ben: trai|phai}; `logo` [..] + `logoLuc` {luc}; `mau`; `pos` \"28% 50%\""),
    "luoi_logo": ("4 logo có thật, đọc tên nào thì ô đó sáng", "tieu_de o", "`o` 4 mục {logo, ten, luc}; `doi` {chu, luc, mau} thay tiêu đề"),
    "ten_lon": ("một cái tên cần nhớ: logo, tên thật to, tên trang", "logo ten luc", "`dia_chi` tên trang, máy in kèm chữ «Trang web»; `nhan` đổi chữ đó, để \"\" thì tắt; không có trang web thì bỏ cả `dia_chi`; `anh` ảnh thật phía trên"),
    "man_hinh": ("ảnh màn hình THẬT, phóng tới đúng nút phải bấm và khoanh lại", "anh dia_chi buoc nut", "`anh` khai \"loai\": \"man_hinh\"; `buoc` [{so, chu, luc?}]; `nut` {chu: chữ y như trên trang, luc}; `con_tro` cham (chạm ngón tay, mặc định của ảnh dọc) | chuot (chỉ cho ảnh máy tính nằm ngang) | tat"),
    "buoc": ("các bước đánh số, bước đang nói mở to", "o", "`o` 2–4 mục {chu, luc?} thêm được {anh} hoặc {logo: [{logo, ten}], bam: {i, luc}}; `xong` số bước đã làm lúc vào cảnh"),
    "hang_khoa": ("hàng thẻ bị khoá", "tieu_de o khoa", "`o` 2–4 mục {logo, ten}; `khoa` {luc}; `bang` {chu, luc}"),
    "so_to": ("một con số thật to", "tren gia_tri don_vi luc", "`ngay` nhãn các ô nhỏ được tích dần; `anh` ảnh nền; `mau`"),
    "hoa_don": ("tờ hoá đơn: tên và giá từng dòng", "tieu_de dong", "`dong` 2–5 mục {ten, gia, mau, luc?, logo?}"),
    "lenh": ("ô câu lệnh để người xem chép, chữ gõ dần", "nhan lenh go the", "`nhan` phải có chữ «Ví dụ» nếu câu lệnh là ví dụ; `go` {luc, giay}; `the` 1–2 mục {anh, chu, luc?, mau} hoặc {chu, luc, mau} (hình slide vẽ sẵn); `nut` chữ trên nút (bỏ trống = «Chép», để \"\" thì tắt)"),
    "hai_cot": ("được và không được, nên và đừng", "tieu_de trai phai", "`trai`, `phai` {ten, mau, luc?, o: [{hinh | anh, chu, luc?}]}"),
    "thanh_muc": ("thanh đầy dần tới vạch rồi ngưng", "tieu_de dang vach ngung", "`dang` chữ lúc đang đầy; `vach` {chu, luc}; `ngung` {chu, luc}"),
    "so_do": ("ba việc nối nhau từ trên xuống", "o", "`o` 3 mục {chu, hinh | anh, mau, luc?}"),
    "moi_nhom": ("cảnh cuối: mời vào nhóm. Tên nhóm và link máy tự lấy ở config/kenh.json", "tieu_de ghim mui", "`tieu_de` 2 dòng; `ghim` {luc, chu?}; `mui` {luc}; chữ máy tự in, khai chữ khác thì đổi, khai \"\" thì tắt: `nhom` tên nhóm, `khung` («Bình luận»), `nhan` («Dòng ghim đầu tiên»), `ghim.chu` («Link vào nhóm» hoặc link của kênh), `chu_may` («Hỏi đáp» trên điện thoại vẽ); `anh` ảnh thật (không khai thì máy vẽ điện thoại); `ben` phai|trai, `dang` duoi|tren: máy tự đổi khi trùng tập trước"),
}
HINH_VE = ("store", "out", "swap", "bank", "wallet", "box", "truck", "ad", "lock", "eye", "link", "chat", "check", "doc", "user", "office", "globe", "clock", "card", "laptop", "pct", "warn", "cal", "scale", "tai")  # = Ico trong khuon6/nen.tsx + "tai"
MAU = ("A", "B", "G", "Y", "N")
CHUNG = {"id", "kieu", "cau", "vao", "nen_anh", "pos", "viDu", "nguon", "tieng", "hinh_that"}
CON_TRO = ("cham", "chuot", "tat")
KHONG_CHU = {"co", "con_tro", "o_khoa", "id", "kieu", "cau", "mau", "hinh", "anh", "nen_anh", "logo", "pos", "ben", "dang", "nguon", "xem", "bam", "phong", "nut", "viDu", "tieng", "luc", "t", "het", "vao", "giay", "xong", "hinh_that", "m"}
GHIM_CHUNG = "Link vào nhóm"
DANG_MOI = [dict(ben=b, dang=d) for d in ("duoi", "tren") for b in ("phai", "trai")]  # 4 khung kết khác nhau, đủ cho luật khác 3 tập gần nhất


def kho() -> dict:
    return doc_kho(MA)


def ten_hien_thi() -> str:
    return kho()["ten_hien_thi"]


# ---------------------------------------------------------------- phụ đề
def xep_dong(ws: list[str], co: float, rong: float) -> int:
    """số dòng khi xếp chữ đậm vào bề rộng"""
    dong, cur = 1, ""
    for w in ws:
        t = f"{cur} {w}".strip()
        if cur and rong_chu(t, co) > rong:
            dong, cur = dong + 1, w
        else:
            cur = t
    return dong


def _chu(w: str) -> str:
    return re.sub(r"[^\w%]+", "", w).casefold()


def chia_khuc(cap: dict) -> list[dict]:
    """câu dài hơn ô phụ đề thì chia khúc, mỗi khúc tối đa `dong` dòng; ưu tiên ngắt sau dấu phẩy, rồi tới chỗ hai khúc cân nhau"""
    p = SO["phu_de"]
    ws = cap["words"]

    def vua(a, b):
        return xep_dong([w["w"] for w in ws[a:b]], p["co"], p["w"] - 8) <= p["dong"]

    def chia(a, b):
        if vua(a, b) or b - a < 2:
            return [(a, b)]

        def diem(i):
            return (0 if ws[i - 1]["w"][-1] in ",;:." else 3) + abs(2 * i - a - b) / (b - a) * 4
        i = min(range(a + 1, b), key=diem)
        return chia(a, i) + chia(i, b)
    hl = set()
    gop = [_chu(w["w"]) for w in ws]
    for h in cap.get("hl") or []:
        t = [_chu(x) for x in h.split()]
        for i in range(len(gop) - len(t) + 1):
            if gop[i:i + len(t)] == t:
                hl |= set(range(i, i + len(t)))
    return [dict(start=ws[a]["start"], end=ws[b - 1]["end"], words=[dict(w=ws[i]["w"], start=ws[i]["start"], hl=i in hl) for i in range(a, b)]) for a, b in chia(0, len(ws))]


# ---------------------------------------------------------------- đi trong dữ liệu cảnh
def _di(o, khoa: str = ""):
    """(khoá gần nhất, chuỗi) của mọi chuỗi trong cảnh"""
    if isinstance(o, dict):
        for k, v in o.items():
            yield from _di(v, k)
    elif isinstance(o, list):
        for v in o:
            yield from _di(v, khoa)
    elif isinstance(o, str):
        yield khoa, o


def logo_canh(c: dict) -> list[str]:
    return list(dict.fromkeys(v for k, v in _di(c) if k == "logo" and _HINH.search(v)))


def anh_canh(c: dict) -> list[dict]:
    """ảnh (không kể logo) của một cảnh đã ghép: [{"src", "t", "het", "phu"?}]. Ảnh chỉ hiện khi đọc tới (bước đang mở, thẻ thứ hai) thì tính từ lúc đó"""
    o = []

    def them(src, t=None, het=None, phu=False):
        if isinstance(src, dict):
            src = src.get("src")
        if src:
            o.append(dict(src=src, t=c["t"] if t is None else t, het=c["het"] if het is None else het, **({"phu": True} if phu else {})))
    them(c.get("nen_anh"))
    them(c.get("anh"))
    if c["kieu"] == "buoc":
        for i, x in enumerate(c["o"]):
            sau = next((y["luc"] for y in c["o"][i + 1:] if y.get("luc") is not None), None)
            them(x.get("anh"), max(c["t"], x.get("luc") or 0), sau, True)
    elif c["kieu"] == "lenh":
        for x in c["the"]:
            them(x.get("anh"), max(c["t"], x.get("luc") or 0), None, x.get("luc") is not None)
    elif c["kieu"] == "so_do":
        for x in c["o"]:
            them(x.get("anh"))
    elif c["kieu"] == "hai_cot":
        for q in (c["trai"], c["phai"]):
            for x in q["o"]:
                them(x.get("anh"))
    return o


def chu_canh(c: dict) -> list[str]:
    """mọi chữ vẽ ra màn hình ở cảnh này, trừ phụ đề"""
    o = []

    def di(x, khoa=""):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "anh" or k in KHONG_CHU and not (k in ("dang", "nut") and c["kieu"] in ("thanh_muc", "lenh") and isinstance(v, str)):
                    if k == "logo" and isinstance(v, list):
                        di([y for y in v if isinstance(y, dict)])
                    continue
                di(v, k)
        elif isinstance(x, list):
            for v in x:
                di(v, khoa)
        elif isinstance(x, (str, int, float)) and not isinstance(x, bool) and str(x).strip() and khoa != "so" and not (khoa == "ngay" and re.fullmatch(r"T[2-7]|CN", str(x))):  # nhãn thứ trong tuần không phải số liệu
            o.append(str(x))
    di(c)
    return o


# ---------------------------------------------------------------- ghép
def _doi_moc(o, M, c):
    if isinstance(o, dict):
        return {k: M(v, c) if k == "luc" else _doi_moc(v, M, c) for k, v in o.items()}
    return [_doi_moc(x, M, c) for x in o] if isinstance(o, list) else o


def _hop_nut(anh: Path, n: dict, ten: str) -> dict:
    """chỗ của nút trên ảnh màn hình: người viết chỉ khai chữ y như trên trang, máy tìm trong bản đồ chữ ghi lúc chụp (dong_chu.py)"""
    if all(k in n for k in "xywh"):
        return n
    if not n.get("chu"):
        raise LoiCanh(f"cảnh {ten}: \"nut\" cần \"chu\" (chữ y như trên trang) hoặc x, y, w, h theo phần của ảnh")
    if not anh.exists():  # chưa tới bước asset: đặt tạm để soát mốc
        return {**n, "x": 0.3, "y": 0.2, "w": 0.4, "h": 0.05}
    import dong_chu
    d = dong_chu.doc(anh)
    if not d:
        raise LoiCanh(f"cảnh {ten}: ảnh {anh.name} không kèm bản đồ chữ nên máy không tìm được nút; khai thêm x, y, w, h của nút theo phần của ảnh (0 tới 1)")
    can = khuon6._nm(n["chu"])
    hop = [z for z in d["dong"] if len(z) > 5 and khuon6._nm(str(z[5])) == can] or [z for z in d["dong"] if len(z) > 5 and can and can in khuon6._nm(str(z[5]))]
    if not hop:
        raise LoiCanh(f"cảnh {ten}: trang không có chữ «{n['chu']}»; các dòng đầu: " + ", ".join(f"«{z[5]}»" for z in d["dong"][:8] if len(z) > 5))
    x0, y0, x1, y1 = hop[0][:4]
    a, b = max(0.0, x0 - 0.035), max(0.0, y0 - 0.012)
    return {**n, "x": round(a, 4), "y": round(b, 4), "w": round(min(1.0, x1 + 0.055) - a, 4), "h": round(min(1.0, y1 + 0.012) - b, 4)}


def _man_hinh(c: dict) -> None:
    f = PUB / (c["anh"] if isinstance(c["anh"], str) else c["anh"]["src"])
    w, h = 1170, 1800
    if f.exists():
        from PIL import Image
        with Image.open(f) as im:
            w, h = im.size
    nhin = (VU["day"] - VU["y"] - 196 - 104 - 16) / (W - 16) * w / h  # phần chiều cao ảnh nằm trong khung nhìn (cùng số với ManHinh trong canh.tsx)
    if nhin > 1:
        raise LoiCanh(f"cảnh {c['id']}: ảnh màn hình {f.name} {w}x{h} thấp quá, không lấp kín khung; chụp khổ dọc (\"ti_le\": \"{SO['ti_le_chup']}\")")
    c["anh"] = dict(src=c["anh"] if isinstance(c["anh"], str) else c["anh"]["src"], w=w, h=h)
    ngang = f.exists() and w > h
    c.setdefault("con_tro", "chuot" if ngang else "cham")
    if c["con_tro"] not in CON_TRO:
        raise LoiCanh(f"cảnh {c['id']}: \"con_tro\" là {', '.join(CON_TRO)}")
    if c["con_tro"] == "chuot" and not ngang:
        raise LoiCanh(f"cảnh {c['id']}: ảnh màn hình điện thoại không có con trỏ chuột, dùng \"con_tro\": \"cham\" hoặc \"tat\"")
    c["o_khoa"] = bool(re.fullmatch(r"[\w-]+(\.[\w-]+)+(/\S*)?", c["dia_chi"]))  # ổ khoá chỉ đi với tên trang web, tên ứng dụng thì không
    n = c["nut"] = _hop_nut(f, c["nut"], c["id"])
    c.setdefault("xem", [0, 0, 1])
    c.setdefault("phong", dict(x=0, y=round(min(1 - nhin, max(0.0, n["y"] - 0.032)), 4), rong=1, luc=max(c["t"] + 0.2, n["luc"] - 0.9)))


def _soat_truong(c: dict) -> None:
    k = c["kieu"]
    thieu = [x for x in KIEU[k][1].split() if x not in c]
    if thieu:
        raise LoiCanh(f"cảnh {c['id']} ({k}): thiếu {', '.join(thieu)}")
    co = CHUNG | set(KIEU[k][1].split()) | set(re.findall(r"`(\w+)`", KIEU[k][2])) | ({"nut", "co"} if k == "lenh" else {"xem", "phong"} if k == "man_hinh" else set())
    la = set(c) - co
    if la:
        raise LoiCanh(f"cảnh {c['id']} ({k}): không hiểu trường {', '.join(sorted(la))}; được dùng: {', '.join(sorted(co - {'id', 'kieu'}))}")
    so = {"luoi_logo": (4, 4), "buoc": (2, 4), "hang_khoa": (2, 4), "so_do": (3, 3)}.get(k)
    if so and not so[0] <= len(c["o"]) <= so[1]:
        raise LoiCanh(f"cảnh {c['id']} ({k}): \"o\" cần {so[0]}–{so[1]} mục, đang có {len(c['o'])}")
    for ten, so in (("dong", (1, 2) if k == "anh_tran" else (2, 5)), ("the", (1, 2)), ("tieu_de", (2, 2) if k == "moi_nhom" else None)):
        if so and ten in c and not (isinstance(c[ten], list) and so[0] <= len(c[ten]) <= so[1]):
            raise LoiCanh(f"cảnh {c['id']} ({k}): \"{ten}\" cần {so[0]}–{so[1]} mục")

    def di(o):
        if isinstance(o, dict):
            if o.get("mau") is not None and o["mau"] not in MAU:
                raise LoiCanh(f"cảnh {c['id']}: màu {o['mau']!r} không có; có {', '.join(MAU)}")
            if isinstance(o.get("hinh"), str) and o["hinh"] not in HINH_VE:
                raise LoiCanh(f"cảnh {c['id']}: hình {o['hinh']!r} không có; có {', '.join(HINH_VE)}")
            for v in o.values():
                di(v)
        elif isinstance(o, list):
            for v in o:
                di(v)
    di({x: v for x, v in c.items() if x != "tieng"})


def _tieng_san(c: dict) -> list[tuple[str, float]]:
    """tiếng đi kèm hành động của từng kiểu cảnh (người viết không phải khai)"""
    k, o = c["kieu"], []
    luc = lambda x: x.get("luc") if isinstance(x, dict) else None  # noqa: E731
    if k == "anh_tran":
        o = [("dap", luc(c.get("tem"))), ("dap", luc((c.get("tem") or {}).get("doi"))), ("dap", luc(c.get("so"))), ("cham", luc(c.get("doi")))]
    elif k == "luoi_logo":
        o = [("pop", luc(x)) for x in c["o"]] + [("xu", luc(c.get("doi")))]
    elif k == "ten_lon":
        o = [("cham", c["luc"])]
    elif k == "man_hinh":
        o = [("bam", luc(c["nut"]))]
    elif k == "buoc":
        o = [("pop", x["luc"]) for x in c["o"] if (x.get("luc") or 0) > c["t"] + 0.3] + [("bam", x["bam"]["luc"]) for x in c["o"] if x.get("bam")]
    elif k == "hang_khoa":
        o = [("khoa", luc(c["khoa"])), ("pop", luc(c.get("bang")))]
    elif k == "so_to":
        o = [("xu", c["luc"])]
    elif k == "hoa_don":
        o = [("pop", luc(x)) for x in c["dong"]]
    elif k == "lenh":
        o = [("pop", luc(x)) for x in c["the"]]
    elif k == "hai_cot":
        o = [("pop", luc(x)) for x in c["trai"]["o"]] + [("cham", luc(x)) for x in c["phai"]["o"]]
    elif k == "thanh_muc":
        o = [("dap", luc(c["ngung"]))]
    elif k == "so_do":
        o = [("pop", luc(x)) for x in c["o"]]
    elif k == "moi_nhom":
        o = [("bam", luc(c["ghim"]))]
    return [(n, t) for n, t in o if t is not None and t > 0.05]


def ghep(ep: dict, C: dict, caps: list, dang_ao: dict | None = None) -> tuple[dict, dict]:
    """-> (k6 props, mix), cùng dạng với khuon6.ghep. Ném LoiCanh kèm lý do dễ hiểu."""
    try:
        K = kenh.bo(ep)
    except ValueError as e:
        raise LoiCanh(str(e)) from None
    M, n, het = Moc(caps), len(caps), caps[-1]["end"]
    out: list[dict] = []
    if not C.get("canh"):
        raise LoiCanh("canh.json chưa có cảnh nào")
    for i, c0 in enumerate(C["canh"]):
        c = json.loads(json.dumps(c0))
        c.setdefault("id", f"c{i + 1}")
        if c.get("kieu") not in KIEU:
            raise LoiCanh(f"cảnh {c['id']}: không có kiểu {c.get('kieu')!r}; có: {', '.join(KIEU)}")
        _soat_truong(c)
        if out and out[-1]["kieu"] == c["kieu"]:
            raise LoiCanh(f"hai cảnh liền nhau {out[-1]['id']}, {c['id']} cùng kiểu «{c['kieu']}»: đổi một cảnh sang kiểu khác")
        c["cau"] = c["cau"] if isinstance(c.get("cau"), list) else [c.get("cau")]
        if not c["cau"] or any(not isinstance(x, int) or not 1 <= x <= n for x in c["cau"]):
            raise LoiCanh(f"cảnh {c['id']}: \"cau\" phải là số câu từ 1 tới {n}")
        c["t"] = 0.0 if i == 0 else round(max(0.0, M(c.pop("vao"), c) if c.get("vao") else M(f"S{c['cau'][0]}") - 0.1), 3)  # khung đầu tiên đã có đủ hình và chữ của câu 1
        c["m"] = {}
        c = _doi_moc(c, M, c)
        out.append(c)
        M.canh[c["id"]] = c
    dur = round((het + C.get("duoi", SO["duoi"])) * FPS) / FPS
    for a, b in zip(out, out[1:] + [None]):
        a["het"] = b["t"] if b else dur
        if a["het"] - a["t"] < 0.5:
            raise LoiCanh(f"cảnh {a['id']} ({a['kieu']}) chỉ dài {a['het'] - a['t']:.2f} s, hoặc các cảnh không theo thứ tự thời gian")
    kho_t, cues = kho()["tieng"], []

    def keu(ten, t, ghi, vol=None):
        if ten not in kho_t:
            raise LoiCanh(f"không có tiếng {ten!r}; có: {', '.join(kho_t)}")
        z = kho_t[ten]
        cues.append(dict(n=ghi, hinh=round(t, 3), sfx=z["file"], off=z["off"], vol=z["vol"] if vol is None else vol, chuoi="", t=round(max(0.0, t - z["off"]), 3)))
    for i, c in enumerate(out):
        if c["kieu"] == "man_hinh":
            _man_hinh(c)
        elif c["kieu"] == "moi_nhom":
            c.setdefault("ben", "phai")
            c.setdefault("dang", "duoi")
            if dict(ben=c["ben"], dang=c["dang"]) not in DANG_MOI:
                raise LoiCanh(f"cảnh {c['id']}: \"ben\" là phai hoặc trai, \"dang\" là duoi hoặc tren")
            c.setdefault("nhom", K["nhom"]["ten"] or kenh.CHUNG)
            c["ghim"].setdefault("chu", K["nhom"]["link"] or GHIM_CHUNG)
            if not any((c["ghim"]["chu"], c.get("khung", "Bình luận"), c.get("nhan", "Dòng ghim đầu tiên"))):
                raise LoiCanh(f"cảnh {c['id']}: tắt hết chữ ở khung bình luận thì thẻ trống; để lại ít nhất một trong \"khung\", \"nhan\", \"ghim.chu\"")
        khai = c.pop("tieng", None)
        if khai is not None:
            for ten, moc, *vol in khai:
                keu(ten, M(moc, c), f"{c['id']}: {ten}", vol[0] if vol else None)
            continue
        for ten, t in _tieng_san(c):
            if not any(abs(x["hinh"] - t) < SO["tieng_cach"] for x in cues):
                keu(ten, t, f"{c['id']}: {ten}")
        if i and not any(abs(x["hinh"] - c["t"]) < SO["tieng_cach"] for x in cues):
            keu("vut" if i % 2 else "truot", c["t"], f"{c['id']}: đổi cảnh")
    phu = [{**k, "cau": i} for i, c in enumerate(caps, 1) for k in chia_khuc(c)]
    for a, b in zip(phu, phu[1:] + [dict(start=dur + 0.04)]):
        a["het"] = round(b["start"] - 0.04, 3)
    phu[0]["tu"] = 0
    kh = ngoai_le.khoang(ep)
    k6 = dict(khuon=MA, caps=[{k: c[k] for k in ("text", "hl", "start", "end", "noi") if k in c} | {"words": [{k: w[k] for k in ("w", "start", "end")} for w in c["words"]]} for c in caps],
              dur=dur, canh=out, phu=phu, tro=[], dang=[], cu={}, hinh={}, bua={}, het=het, glue=C.get("dinh", []), kenh=dict(ma=K["ma"], ten=K["ten"], **({"nhan": K["nhan"]} if K.get("nhan") else {})), mau=K["mau"])
    if kh.khai:
        k6["dai"] = list(kh.dai)
    return k6, dict(dur=dur, music_cut=[[round(M(a), 3), round(M(b), 3)] for a, b in C.get("lang_nhac", [])], speech_end=het, cues=sorted(cues, key=lambda z: z["hinh"]), hit=None, khong_bua=True)


# ---------------------------------------------------------------- soát
def _nua(chu: str) -> str:
    """nửa dài hơn khi câu ngắn xếp thành hai dòng cân nhau (cùng cách với haiDong trong canh.tsx)"""
    t = chu.split()
    return min((max(" ".join(t[:i]), " ".join(t[i:]), key=lambda x: rong_chu(x, 100)) for i in range(1, len(t))), key=lambda x: rong_chu(x, 100), default=chu)


def _o_chu(c: dict) -> list[tuple[str, float]]:
    """(chữ, bề rộng được phép) của các dòng không xuống hàng: cùng số với canh.tsx. Cỡ nhỏ nhất vẫn tràn thì báo lỗi"""
    k, o, duoi = c["kieu"], [], 2 * (SO["cot_nut"]["x"] - 540) - 20
    ds = lambda x: x if isinstance(x, list) else [x]  # noqa: E731
    if k == "anh_tran":
        o = [(x, W - 90) for x in [*c["dong"], *(c.get("doi") or {}).get("dong", [])]] + [(x["chu"], W - 180) for x in (c.get("tem"), (c.get("tem") or {}).get("doi")) if x]
    elif k == "luoi_logo":
        o = [(c["tieu_de"], W - 220)] + ([(c["doi"]["chu"], W - 70)] if c.get("doi") else []) + [(x["ten"], 440) for x in c["o"]]
    elif k == "ten_lon":
        o = [(c["ten"], RONG_DUOI - 60)] + ([(" · ".join(x for x in (c.get("nhan", "Trang web"), c["dia_chi"]) if x), RONG_DUOI - 160)] if c.get("dia_chi") else [])
    elif k == "man_hinh":
        o = [(x["chu"], W - 230) for x in c["buoc"]] + [(c["dia_chi"], W - 160)]
    elif k == "buoc":
        o = [(x["chu"], W - 260) for x in c["o"]] + [(y["ten"], 226) for x in c["o"] for y in x.get("logo") or []]
    elif k == "hang_khoa":
        o = [(c["tieu_de"], W - 70)] + [(x["ten"], W - 440) for x in c["o"]] + ([(c["bang"]["chu"], RONG_DUOI - 190)] if c.get("bang") else [])
    elif k == "so_to":
        o = [(c["tren"], W - 80), (c["gia_tri"], W - 150), (c["don_vi"], duoi)]
    elif k == "hoa_don":
        o = [(c["tieu_de"], W - 220)] + [(x["ten"], 430) for x in c["dong"]] + [(x["gia"], 380) for x in c["dong"]]
    elif k == "lenh":
        o = [(c["nhan"], W - 330)] + [(x["chu"], (W - 26) / 2 - 50) for x in c["the"]]
    elif k == "hai_cot":
        o = [(c["tieu_de"], W - 70)] + [(q["ten"], (W - 26) / 2 - 60) for q in (c["trai"], c["phai"])] + [(x["chu"], (W - 26) / 2 - 50) for q in (c["trai"], c["phai"]) for x in q["o"]]
    elif k == "thanh_muc":
        o = [(c["tieu_de"], W - 70), (c["dang"], duoi), (c["ngung"]["chu"], W - 130), (c["vach"]["chu"], W - 120)]
    elif k == "so_do":
        o = [(x["chu"], w - (430 if x.get("anh") else 310)) for x, w in zip(c["o"], (W, W - 70, RONG_DUOI - 20))]
    elif k == "moi_nhom":
        rong = {("duoi", False): 579, ("duoi", True): 530, ("tren", False): 425, ("tren", True): 374}[(c.get("dang", "duoi"), bool(c.get("anh")))]  # bề rộng ô chữ thật, cùng số với MoiNhom trong canh.tsx
        o = [(x, rong) for x in ds(c["tieu_de"])] + [(c.get("nhan", ""), RONG_DUOI - 150), (c.get("chu_may", ""), 240), (c["ghim"]["chu"], 560) if c.get("nhan") != "" else (_nua(c["ghim"]["chu"]), 530),
            (c.get("khung", ""), RONG_DUOI - 200) if c["ghim"]["chu"] or c.get("nhan") != "" else (_nua(c["khung"]), RONG_DUOI - 90)]
    return [(str(a), b) for a, b in o]


def soat(k6: dict, mix: dict) -> list[str]:
    """luật của khuôn (docs/KHUON_THE_KE.md): mỗi dòng = 1 lỗi, "(nhắc)" = không chặn"""
    loi, caps, canh = [], k6["caps"], k6["canh"]
    if caps[0]["start"] > SO["cau_1_toi_da"]:
        loi.append(f"câu 1 bắt đầu lúc {caps[0]['start']:.2f} s, khuôn này vào lời ngay, tối đa {SO['cau_1_toi_da']} s: chạy lại bước giọng")
    dung = {i for c in canh for i in c["cau"]}
    thieu = [i for i in range(1, len(caps) + 1) if i not in dung]
    if thieu:
        loi.append(f"câu chưa có cảnh: {', '.join(map(str, thieu))}")
    if canh[-1]["kieu"] != "moi_nhom" or sum(c["kieu"] == "moi_nhom" for c in canh) != 1:
        loi.append("phải có đúng một cảnh \"moi_nhom\" và nó là cảnh cuối")
    if len({c["kieu"] for c in canh}) < SO["kieu_toi_thieu"]:
        loi.append(f"mới dùng {len({c['kieu'] for c in canh})} kiểu cảnh, cần ít nhất {SO['kieu_toi_thieu']}")
    for c in canh:
        dai = c["het"] - c["t"]
        if dai > SO["canh_dai"]:
            loi.append(f"cảnh {c['id']} dài {dai:.1f} s, tối đa {SO['canh_dai']} s: tách làm hai cảnh")
        if xau := sorted({v for _, v in _di(c) if v.startswith(CAM_HINH)}):
            loi.append(f"cảnh {c['id']}: khuôn này không có nhân vật, bỏ {', '.join(xau)}")
        for chu, w in _o_chu(c):
            if (r := rong_chu(chu, CH["san"])) > w:
                loi.append(f"cảnh {c['id']} ({c['kieu']}): chữ «{chu}» rộng {r:.0f} px dù đã ở cỡ nhỏ nhất, ô chỉ {w:.0f} px: viết ngắn lại")
        if c["kieu"] == "lenh" and xep_dong(c["lenh"].split(), c.get("co") or CH["tieu_de"], W - 90) > 4:
            loi.append(f"cảnh {c['id']} (lenh): câu lệnh dài quá 4 dòng, viết ngắn lại")
        so = [x for x in chu_canh(c) if re.search(r"\d", x)]
        if so and not c.get("viDu") and not c.get("nguon"):
            loi.append(f"cảnh {c['id']}: có số «{so[0]}» mà chưa khai \"nguon\": \"<mã nguồn trong research.json>\" hoặc \"viDu\": true (số minh hoạ, máy tự in nhãn VÍ DỤ)")
        for a in anh_canh(c):
            if a.get("phu") and a["het"] - a["t"] < 1.0:
                loi.append(f"(nhắc) cảnh {c['id']}: ảnh {Path(a['src']).name} chỉ hiện {a['het'] - a['t']:.1f} s")
    if not any(anh_canh(c) for c in canh[:1]):
        loi.append("cảnh đầu phải có ảnh thật: khung đầu tiên quyết định người xem có ở lại không")
    co_anh = sum(c["het"] - c["t"] for c in canh if anh_canh(c)) / k6["dur"]
    if co_anh < SO["anh_that_toi_thieu"]:
        loi.append(f"ảnh thật chỉ có mặt {co_anh:.0%} thời gian, cần ít nhất {SO['anh_that_toi_thieu']:.0%}: thêm \"anh\" hoặc \"nen_anh\" (dải ảnh phía trên thẻ) cho cảnh nói tới vật có thật")
    if n := k6["kenh"].get("nhan"):
        x0, _, x1, _ = hop_nhan(n)
        if x1 - x0 > SO["nhan_kenh"]["w"]:
            loi.append(f"nhãn tên kênh «{n['chu']}» rộng {x1 - x0:.0f} px, chỗ đặt chỉ {SO['nhan_kenh']['w']} px: rút gọn \"nhan.chu\" trong config/kenh.json")
    elif (r := rong_chu(k6["kenh"]["ten"], SO["ten_kenh"]["co"])) > SO["ten_kenh"]["w"]:
        loi.append(f"tên kênh «{k6['kenh']['ten']}» rộng {r:.0f} px, chỗ đặt chỉ {SO['ten_kenh']['w']} px: rút gọn \"ten\" trong config/kenh.json")
    if any("bua" in c["sfx"] for c in mix["cues"]):
        loi.append("khuôn này không có búa: bỏ tiếng búa")
    g = mix["cues"]
    loi += [f"(nhắc) hai tiếng sát nhau {q['hinh'] - p['hinh']:.2f} s: {p['n']} | {q['n']}" for p, q in zip(g, g[1:]) if q["hinh"] - p["hinh"] < 0.4]
    return loi + ngoai_le.soat_dai(k6)


def hop_nhan(n: dict) -> list[float]:
    """ô của nhãn tên kênh trên khung 1080 x 1920, kể cả viền: [x0, y0, x1, y1]"""
    z = SO["nhan_kenh"]
    w = z["trai"] + z["tron"] + z["khe"] + rong_chu(n["chu"], z["co"]) + z["phai"]
    return [round(540 - w / 2 - z["vien"], 1), z["y"] - z["vien"], round(540 + w / 2 + z["vien"], 1), z["y"] + z["h"] + z["vien"]]


# ---------------------------------------------------------------- dữ liệu cảnh cho các cổng máy + dấu vân tay
def _ta(c: dict) -> str:
    """một dòng tả cảnh để so lặp giữa các tập: kiểu + vật chính"""
    if c["kieu"] == "moi_nhom":
        return f"moi_nhom+ben_{c.get('ben', 'phai')}+{c.get('dang', 'duoi')}"
    vat = [Path(a["src"]).stem for a in anh_canh(c)][:2] or [Path(x).stem for x in logo_canh(c)][:2] or [v for k, v in _di(c) if k == "hinh"][:2]
    return "+".join([c["kieu"], *vat])


def ban_do(ep: dict, k6: dict, mix: dict) -> dict:
    """k6 -> scene.json cùng dạng với v6, để anti_repeat, qa_safe, qa_v6 có cái mà kiểm"""
    muc = [(s["id"], i) for s in ep["segments"] for i, _ in enumerate(s["phrases"])]
    thu, beats, dau = {c["id"]: i for i, c in enumerate(k6["canh"])}, [], set()
    for i, c in enumerate(k6["caps"], 1):
        cs = [x for x in k6["canh"] if i in x["cau"]] or [next(x for x in reversed(k6["canh"]) if x["t"] <= c["end"])]
        cards = [dict(key=x["id"], type=MA, kieu=_ta(x), t=x["t"], items=anh_canh(x), logos=[dict(logo=l, t=x["t"], het=x["het"]) for l in logo_canh(x)], chu=chu_canh(x)) for x in cs]
        b = dict(id=f"b{i:02d}_{muc[i - 1][0]}_{muc[i - 1][1]}", segment=muc[i - 1][0], start=c["start"], end=c["end"], caption=dict(c), cards=cards)
        moi = [x for x in cs if x["id"] not in dau]
        if moi and i > 1:
            b["enter"] = dict(anim=HUONG[thu[moi[0]["id"]] % len(HUONG)], t=moi[0]["t"])
        dau |= {x["id"] for x in cs}
        beats.append(b)
    return dict(id=ep["id"], khuon=MA, durationSec=k6["dur"], beats=beats, sfx=[dict(file=Path(c["sfx"]).name, t=c["t"]) for c in mix["cues"]],
                v6=dict(mo_dau=k6["canh"][0]["kieu"], ket=_ta(k6["canh"][-1]), tro=[], than=[_ta(x) for x in k6["canh"][1:-1]], loi=soat(k6, mix), khong_nhan_vat=True,
                        khuc=[dict(text=" ".join(w["w"] for w in p["words"]), start=p["start"], end=p["end"]) for p in k6["phu"]],
                        vung=dict(the=[VU["y"], VU["day"]], phu_de=[SO["phu_de"]["y"], SO["phu_de"]["y"] + SO["phu_de"]["h"]]), **({"nen": k6["mau"]["nen"]} if k6["mau"] else {}),
                        **({"nhan_kenh": dict(chu=k6["kenh"]["nhan"]["chu"], hop=hop_nhan(k6["kenh"]["nhan"]))} if k6["kenh"].get("nhan") else {})))


def so_la(ep: dict, k6: dict) -> list[str]:
    """số vẽ trên cảnh mà episode.json "validNumbers" không có"""
    co = {re.sub(r"\D", "", str(v)) for v in ep.get("validNumbers", [])}
    return sorted({f"{n} («{s}»)" for c in k6["canh"] for s in chu_canh(c) for n in re.findall(r"\d[\d.,]*", s) if re.sub(r"\D", "", n) not in co})


# ---------------------------------------------------------------- bảng asset, cổng riêng
def lap(ep: dict, C: dict) -> dict:
    """bảng asset theo câu, cùng dạng với asset_tap.lap"""
    k6, _ = ghep(ep, C, khuon6._caps_gia(ep, C))
    cau = [dict(cau=i + 1, loi=p["text"], the=[], anh=[], logo=[]) for i, p in enumerate(p for s in ep["segments"] for p in s["phrases"])]
    for c in k6["canh"]:
        for i in c["cau"]:
            cau[i - 1]["the"].append(_ta(c))
        d = cau[c["cau"][0] - 1]
        d["anh"] += [a["src"] for a in anh_canh(c)]
        d["logo"] += logo_canh(c)
    return dict(id=ep["id"], chu_de=C.get("chu_de", ""), cau=cau, tro=[], dang=[], kenh=k6["kenh"]["ma"], bua="không có búa, không có nhân vật", nhac=None, chi_phi_usd=0.0)


def loi_nguon(B: dict, credits: dict) -> list[str]:
    """logo của riêng tập phải có file và dòng nguồn trong credits.json (logo trong public/logos đã có sẵn nguồn)"""
    return [f"logo {a} chưa rõ nguồn (credits.json)" for a in sorted({a for c in B["cau"] for a in c["logo"]}) if not a.startswith("logos/") and not (credits.get(a) or {}).get("license")]


def cong_khong_nhan_vat(k6: dict, mix: dict) -> dict:
    """cổng riêng của khuôn: không hình cú, gà nào trong dữ liệu phim, không tiếng búa"""
    hinh = sorted({v for _, v in _di(k6["canh"]) if v.startswith(CAM_HINH)})
    bua = [c["n"] for c in mix["cues"] if "bua" in c["sfx"]]
    return {"pass": not hinh and not bua and not k6["cu"] and mix.get("khong_bua") is True, "hinh_nhan_vat": hinh, "tieng_bua": bua}


def bang_kieu() -> str:
    """bảng tra cho người viết file cảnh (make_episode.py nhét vào lời nhắc)"""
    K, N = kho(), doc_kho("nhac")
    o = [f"# BẢNG TRA KHUÔN {MA} (máy sinh từ mã và kho)", "", "| Kiểu cảnh | Dùng làm gì | Bắt buộc | Trường |", "|---|---|---|---|"]
    o += [f"| `{k}` | {a} | {', '.join(b.split())} | {c.replace('|', chr(92) + '|')} |" for k, (a, b, c) in KIEU.items()]
    o += ["", "Cảnh nào cũng nhận thêm: `cau` (số câu, hoặc [đầu, …, cuối]), `vao` (mốc vào cảnh, bỏ trống = đầu câu), `nen_anh` (ảnh thật làm dải phía trên thẻ), `pos` (phần ảnh giữ lại khi cắt, vd «28% 50%»), `viDu`, `nguon`, `tieng`.",
          "Mọi trường `luc` nhận mốc: \"6:bấm chọn\", \"S6\", \"E6\", \"6:chọn+0.3\".",
          "Màu: `A` nhấn, cảnh báo · `B` thông tin · `G` được, đúng · `Y` tiền, ví dụ · `N` trung tính. Mã màu thật theo bộ nhận diện của kênh, đừng ghi mã màu.",
          "Hình vẽ sẵn (`hinh`): " + ", ".join(f"`{x}`" for x in HINH_VE),
          "Tiếng (`tieng`: [[tên, mốc, âm lượng nếu cần], …]; bỏ trống thì máy tự đặt theo hành động): " + "; ".join(f"`{k}` {v['mo_ta']}" for k, v in K["tieng"].items()),
          "", "Không khí nhạc: " + ", ".join(N["khong_khi"])]
    return "\n".join(o)


if __name__ == "__main__":
    if sys.argv[1:] != ["bang"]:
        sys.exit(__doc__)
    print(bang_kieu())

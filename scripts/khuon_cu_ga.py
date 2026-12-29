#!/usr/bin/env python3
"""khuon_cu_ga.py — bộ dựng kể chuyện, dùng cho hai khuôn: cu_ga (docs/KHUON_CU_GA.md) và cu_ke, một mình cú luật sư (docs/KHUON_CU_KE.md).
Bật bằng "khuon": "cu_ga" | "cu_ke" trong episode.json. Kho chung ở assets/kho/cu_ga.json, phần riêng của cu_ke ở assets/kho/cu_ke.json.

cu_ga: gà là người xem, gặp chuyện; cú luật sư chốt. cu_ke: cú tự gặp chuyện, tự kể, tự chốt. Mỗi tập: episode.json (lời) + canh.json (cảnh khai bằng dữ liệu).
Cùng họ với khuôn v6: khuon6.ghep / soat / ban_do / so_la tự chuyển sang file này khi episode.json khai một trong hai khuôn, nên giọng, nhạc, trộn, cổng, chấm đi chung một đường.

  python scripts/khuon_cu_ga.py bang [--khuon cu_ke]                  # bảng tra: cảnh, lớp, dáng gà, dáng cú, đồ vật, tiếng
  python scripts/khuon_cu_ga.py tieng [--tu <thư mục>]                # soát tiếng để ngoài git; --tu: chép vào kho sau khi đối chiếu sha256
  python scripts/khuon6.py kiem | ghep episodes/<id>/episode.json     # soát, ghép (dùng chung với v6)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canh_man_hinh as MH  # noqa: E402
import dong_chu  # noqa: E402
import doan_phim  # noqa: E402
import khuon6  # noqa: E402
import ngoai_le  # noqa: E402
import vh_paths  # noqa: E402
from bang_so import BS, KHUON_CU_GA, KHUON_CU_KE  # noqa: E402
from khuon6 import FPS, PUB, LoiCanh, Moc, doc_kho, dong_phu_de, rong_chu  # noqa: E402

MA = KHUON_CU_GA
DAU = 0.09                       # cảnh cắt trước chữ đầu của câu bấy nhiêu giây
NANG, GIO, GO, ROI, RA = 0.03, 0.06, 0.335, 0.567, 0.6   # nhấc búa, giơ cao, búa chạm bàn, vật rơi xuống, hết phần mở màn (nhạc vào sau đó); câu 1 theo khuon6.BD
DUOI = 1.18                      # khuôn hình sau chữ cuối: gà "cục" một tiếng, cọng lông rơi xong
SAN = 1376                       # chỗ bàn chân
MEP, TREN, DUOI_CHU = 60, 280, 1400  # chữ cách hai mép >= 60 px, nằm trong y 280..1400
CANH_DAI = BS["video"]["hinh_dung_toi_da_giay"]
MAU = {"cam": "tiền mất, lời mời", "xanh_la": "tiền còn, được", "xanh": "thông tin", "do": "bị trừ, cảnh báo", "den": "trung tính"}
MA_MAU = {"cam": "#CC6B49", "xanh_la": "#3E5F2B", "xanh": "#2F5478", "do": "#93330F", "den": "#1F1F1F", "trang": "#FFFFFF"}
DONG = {"nhun": "nhún theo nhịp", "run": "run lẩy bẩy", "giat": "giật nảy một cái", "nhay": "nhảy mừng", "lac": "lắc lư", "gat": "gật hai cái", "giang": "giằng co",
        "vao_trai": "chạy vào từ trái", "vao_phai": "chạy vào từ phải", "vao_tren": "rơi từ trên xuống", "ra_trai": "chạy ra bên trái", "ra_phai": "chạy ra bên phải"}
NEN = {"am": dict(san=1270, quang=[540, 900, 470]), "cang": dict(san=1270, dac="#F0B08F", tia=True), "vui": dict(san=1270, dac="#F6D3B2", tia=True), "san_khau": dict(sanKhau=True), "tron": dict(san=1270)}
# tên lớp -> (ý nghĩa, trường riêng). Mọi lớp còn nhận: luc, den (hiện, tắt), x, y, di [[mốc, x, y], …]
LOP = {
    "ga": ("gà: tên dáng, hoặc [[dáng, mốc], …] để đổi dáng", "cao dong lat"),
    "cu": ("cú luật sư: như trên; mỗi lúc chỉ một con", "cao dong lat"),
    "vai": ("vai phụ khai ở \"vai\" của tập", "cao dong lat"),
    "do": ("đồ vật trong kho, hoặc khai ở \"vai\" của tập", "rong r dong lat"),
    "anh": ("ảnh minh hoạ trong khung (khai ở \"anh\")", "rong cao r"),
    "doan": ("đoạn quay màn hình / phim thật tắt tiếng (khai ở \"doan\", docs/DOAN_PHIM.md); bỏ trống x, y, rong, cao thì máy đặt đủ to ở phần trên, cú đứng thấp ở góc dưới (cao khoảng 420)", "rong cao"),
    "so": ("con số hoặc 1–3 chữ thật to, một dòng", "co mau"),
    "the": ("nhãn nhỏ chữ trắng", "co mau r"),
    "bang": ("bảng kem viền nâu, 1–3 dòng [\"…\", \"…\"]", "co mau r"),
    "tru": ("phép trừ: [[số, tên, mốc], …]; \"con\": [số, tên, mốc]", "con co"),
    "tien": ("chồng cọc tiền: số cọc 1–6", "rong"),
    "to_bay": ("tiền giấy bay tung: số tờ", "to"),
    "long_bay": ("lông bay: số cọng", "rong"),
    "hoi": ("dấu ? hoặc ! to", "co mau"),
    "mui": ("mũi tên chỉ xuống, nảy; r 90 chỉ sang trái, -90 chỉ sang phải. Đặt cạnh trang web thì luôn khai \"chi\": chữ y như trên trang ở dòng cần chỉ, máy tự đưa mũi tên tới; không khai thì máy tìm dòng trùng chữ với câu, không chắc thì bỏ mũi tên", "rong r chi"),
    "tim": ("tim bay lên: số trái", ""),
    "phao": ("pháo giấy: số mảnh", ""),
    "den": ("đèn sân khấu: true, chùm sáng rọi xuống", "rong dai toa"),
    "ban": ("bàn gỗ: true", "rong"),
}
CHUNG = {"luc", "tat", "x", "y", "di"}
NHAN_VAT = ("ga", "cu", "vai")
VAT = {"duoi": ("một bàn tay thò vào từ bên trái, túm đuôi giật phựt", 0, 1), "nguc": ("một bàn tay từ bên phải túm lông ngực, gà giằng ra", 1, 2), "rung": ("gà run, lông tự rụng ào", 2, 3)}
MO_CHU = ("\"chu_de\": bảng chữ 3–5 tiếng treo sẵn từ khung 0, người lướt tắt tiếng nhìn là biết video nói gì (vd \"Gửi PDF tốn lượt?\"). Hoặc \"vat\": vật chính nằm sẵn trên bàn từ khung 0, "
          "{\"do\": \"…\", \"rong\"} hay {\"anh\": \"…\"} (ảnh đó phải dùng tiếp ở cảnh câu 1). Phải có ít nhất một trong hai; có \"vat\" thì không khai \"roi\". ")
MOI_GHIM = ("lời mời vào nhóm: ô bình luận có link được ghim và tên nhóm, cú chỉ đúng nút bấm. \"cu\": " + " | ".join(MH.TRO_TAY) + "; \"ben\": \"trai\" | \"phai\" là bên cú đứng; đổi hai thứ này giữa các tập. "
            "Tên nhóm và link máy tự lấy ở config/kenh.json; tập cần khác thì khai \"nhom\", \"link\", đừng bịa. Đừng thêm chữ hay vật vào cảnh này")
KIEU = {
    "bua_mo": "MỞ MÀN, luôn là cảnh đầu, không có lời. " + MO_CHU + "\"roi\": vật rơi xuống sau nhát búa, một trong {\"tien\": 3} (cọc tiền), {\"do\": \"…\"}. \"ga\": dáng gà trước nhát búa",
    "dien": "cảnh thường: \"lop\" là danh sách lớp, lớp sau đè lớp trước",
    "vat_long": "gà mất lông, mức lông xuống một bậc. \"vat\": mốc nhổ; \"cach\": " + "; ".join(f"{k} = {v[0]} (mức {v[1]} → {v[2]})" for k, v in VAT.items()) + ". Mỗi cách một lần. Thêm chữ, vật bằng \"lop\"",
    "can_mat": "cận mặt gà sốc, 1–2 giây, chỉ khi gà còn mức lông 0–1; thường đặt \"vao\" giữa câu",
    **{k: v[0] + ". Thay \"cu\" bằng \"ga\": \"dáng\" (đúng mức lông) khi gà là người đang gặp chuyện" for k, v in MH.KIEU_MOI.items()},
    "moi_nhom": MOI_GHIM,
    "rieng": "cảnh viết riêng bằng mã, chỉ khi dữ liệu không diễn được: \"ve\": tên cảnh trong episodes/<id>/canh_rieng.tsx, \"m\": mốc, \"chu\": mọi chữ vẽ ra, \"dang\": dáng dùng",
}
KIEU_CU_KE = {  # khuôn cu_ke: không có gà nên bỏ vat_long, can_mat
    "bua_mo": "MỞ MÀN, luôn là cảnh đầu, không có lời: cú gõ búa, một vật rơi xuống bàn. " + MO_CHU + "\"roi\": một trong {\"tien\": 3} (cọc tiền), {\"do\": \"…\"}",
    "dien": KIEU["dien"],
    **{k: v[0] for k, v in MH.KIEU_MOI.items()},
    "moi_nhom": "luôn là cảnh cuối. " + MOI_GHIM,
    "rieng": KIEU["rieng"],
}
LOP_GA = ("ga", "long_bay")
CO_DINH = ("bua_mo", "moi_nhom", "chu_ky")
# cảnh kết máy tự dựng cho câu cuối -> (nhân vật chính bắt buộc). Thêm kiểu kết mới: thêm một dòng ở đây, một nhánh ở _ket, một hình ở KET trong co_dinh.tsx
KET = {"coc_dau": "ga"}


def dan(C: dict, ma: str = MA) -> dict:
    """dàn nhân vật của tập ("dan" trong canh.json), mặc định ở kho: chinh = "ga", tên một vai của tập, hoặc null (chỉ có cú);
    ket = một kiểu trong KET, hoặc "canh": tập tự khai cảnh cho câu cuối"""
    khai, md = C.get("dan") or {}, kho(ma)["dan"]
    if khai and ma == KHUON_CU_KE:
        raise LoiCanh(f"khuôn {ma} chỉ có một mình cú luật sư: bỏ \"dan\"")
    chinh = khai.get("chinh", md["chinh"])
    ket = khai.get("ket") or (md["ket"] if chinh == md["chinh"] else "canh")
    if chinh not in (None, "ga") and chinh not in C.get("vai", {}):
        raise LoiCanh(f"dan: nhân vật chính {chinh!r} chưa khai ở \"vai\"")
    if ket != "canh" and ket not in KET:
        raise LoiCanh(f"dan: không có cảnh kết {ket!r}; có: {', '.join(KET)}, canh")
    if ket != "canh" and KET[ket] != chinh:
        raise LoiCanh(f"dan: cảnh kết {ket!r} chỉ dùng khi nhân vật chính là {KET[ket]!r}; dàn khác thì để \"ket\": \"canh\" và khai cảnh cho câu cuối")
    return dict(chinh=chinh, ket=ket)


@lru_cache(maxsize=4)
def kho(ma: str = MA) -> dict:
    """kho của khuôn. cu_ke dùng chung tiếng, đồ vật, dáng cú với cu_ga, thêm phần riêng; không có gà"""
    K = doc_kho(MA)
    if ma == MA:
        return K
    R = doc_kho(ma)
    return {**K, **R, "ga": {}, "cu": {**K["cu"], **R["cu"]}, "do": {**{k: v for k, v in K["do"].items() if k not in R["bo_do"]}, **{k: {**v, "khuon": ma} for k, v in R["do"].items()}}}


def ten_hien_thi(ma: str = MA) -> str:
    return kho(ma)["ten_hien_thi"]


def chu_ky_mac_dinh() -> str:
    return kho()["chu_ky"]


def kho_cu(ma: str = MA) -> dict:
    """dáng cú dùng được: kho chung (trừ dáng đã ẩn) + dáng riêng của khuôn"""
    return {**{k: v for k, v in doc_kho("dang")["dang"].items() if not v.get("an")}, **kho(ma)["cu"]}


def file_cu(z: dict, mo: bool = False) -> Path:
    return PUB / f"{z['src']}_{'open' if mo else 'closed'}{z.get('ext', '.png')}"


@lru_cache(maxsize=128)
def _hop_cu(f: Path) -> tuple:
    """(rộng, cao, trái, trên, phải, dưới) của phần có hình trong ảnh"""
    from PIL import Image
    im = Image.open(f).convert("RGBA")
    return (*im.size, *im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())


# ---------------------------------------------------------------- tiếng để ngoài git
def tieng_dir() -> Path:
    return vh_paths.tieng_dir()


def thieu_tieng(ten: list[str] | None = None) -> list[str]:
    """tiếng ngoài git chưa có trong kho máy, hoặc sai file"""
    out = []
    for k, v in kho()["tieng"].items():
        if "file" not in v or (ten is not None and k not in ten):
            continue
        f = tieng_dir() / v["file"]
        if not f.exists():
            out.append(f"thiếu tiếng {v['file']}: «{v['ten']}» của {v['tac_gia']}, {v['nguon']}")
        elif hashlib.sha256(f.read_bytes()).hexdigest() != v["sha256"]:
            out.append(f"tiếng {v['file']} không đúng bản đã duyệt (sai sha256)")
    return out


def nap_tieng(tu: Path) -> list[str]:
    """chép tiếng từ thư mục `tu` vào kho máy, chỉ nhận đúng sha256; không ghi đè"""
    loi = []
    for v in kho()["tieng"].values():
        if "file" not in v:
            continue
        a, b = tu / v["file"], tieng_dir() / v["file"]
        if b.exists():
            continue
        if not a.exists() or hashlib.sha256(a.read_bytes()).hexdigest() != v["sha256"]:
            loi.append(f"{a}: {'không có' if not a.exists() else 'sai sha256, không chép'}")
            continue
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(a, b)
    return loi


def _file_tieng(ten: str) -> str:
    v = kho()["tieng"].get(ten)
    if not v:
        raise LoiCanh(f"không có tiếng {ten!r}; có: {', '.join(kho()['tieng'])}")
    if "git" in v and not (PUB / v["git"]).exists():
        raise LoiCanh(f"không có tiếng {v['git']}")
    return v.get("git") or str(tieng_dir() / v["file"])


# ---------------------------------------------------------------- ghép: dữ liệu -> lớp có giây, toạ độ, cỡ chữ
class _Ghep:
    def __init__(self, ep: dict, C: dict, caps: list, dang_ao: dict | None):
        self.ep, self.C, self.caps, self.M = ep, C, caps, Moc(caps)
        self.ma = ep.get("khuon") or MA
        self.K, self.cu_kho, self.hinh, self.tieng, self.cu = kho(self.ma), kho_cu(self.ma), {}, [], {}
        self.dan, self.pub = dan(C, self.ma), PUB
        self.bo_mui: list[str] = []  # cảnh có mũi tên bị bỏ vì không chỉ đúng dòng đang đọc
        self.doi = C.get("doi", 1)  # đời khuôn: 2 = từ 27/12/2026 (chữ chủ đề ở khung 0, cảnh mời là bình luận ghim); không khai = dựng y như trước
        if self.doi not in (1, 2):
            raise LoiCanh(f"\"doi\": {self.doi!r} không có, tập mới khai \"doi\": 2")
        self.kieu = KIEU if self.ma == MA else KIEU_CU_KE
        self.loai = [k for k in LOP if self.ma == MA or k not in LOP_GA]
        for ten, v in C.get("vai", {}).items() if self.ma == KHUON_CU_KE else ():
            if re.search(r"\b(cú|owl)\b", f"{ten.replace('_', ' ')} {v.get('mo_ta', '')} {v.get('ve', '')}", re.I):
                raise LoiCanh(f"vai {ten!r} là một con cú: khuôn {self.ma} chỉ có một con cú là cú luật sư, vai phụ phải là con vật hay đồ vật khác")
        if self.dan["ket"] == "coc_dau":
            self.nap("do:long")

    # ---- ảnh
    def nap(self, n: str) -> str:
        """đăng ký một ảnh vào bảng "hinh" của props"""
        if n in self.hinh:
            return n
        loai, ten = n.split(":", 1)
        if loai == "ga":
            z = self.K["ga"].get(ten)
            if not z:
                raise LoiCanh(f"gà không có dáng {ten!r}; có: {', '.join(self.K['ga'])}")
            h = dict(src=f"cu_ga/ga/{ten}.webp", w=z["w"], h=z["h"])
        elif loai == "cu":
            z = self.cu_kho.get(ten)
            if not z:
                raise LoiCanh(f"cú không có dáng {ten!r} (hoặc đã ẩn); xem python scripts/khuon_cu_ga.py bang --khuon {self.ma}")
            w, cao = _hop_cu(file_cu(z))[:2]
            h = dict(src=z["src"], ext=z.get("ext", ".png"), w=w, h=cao, fx=z["fx"], fy=z["fy"], fig=z["fig"], mo=file_cu(z, True).exists())
            self.cu[ten] = z
        elif loai == "do" and ten in self.K["do"]:
            z = self.K["do"][ten]
            h = dict(src=f"{z.get('khuon', MA)}/do/{ten}.webp", w=z["w"], h=z["h"])
        elif loai in ("do", "vai"):
            z = self.C.get("vai", {}).get(ten)
            if not z:
                raise LoiCanh(f"không có {'đồ vật' if loai == 'do' else 'vai phụ'} {ten!r}: khai ở \"vai\" của canh.json" + (f", hoặc dùng đồ trong kho: {', '.join(self.K['do'])}" if loai == "do" else ""))
            if not z.get("src") or not z.get("mo_ta"):
                raise LoiCanh(f"vai {ten!r}: cần \"src\" và \"mo_ta\"")
            w, cao = _co_anh(PUB / z["src"])
            h = dict(src=z["src"], w=w, h=cao)
        else:
            h = dict(src=ten, w=0, h=0)
        self.hinh[n] = h
        return n

    def co_anh(self, ten: str) -> tuple[int, int]:
        """cỡ thật của ảnh; ảnh chưa tải về thì theo tỉ lệ đã khai"""
        if (PUB / ten).is_file():
            return _co_anh(PUB / ten)
        a, b = map(float, str((self.C.get("anh", {}).get(ten) or {}).get("ti_le", "4:3")).split(":"))
        return 1600, round(1600 * b / a)

    def dong_chu(self, ten: str) -> dict | None:
        """chỗ từng dòng chữ trên ảnh chụp trang (scripts/dong_chu.py); tập đã dựng không có thì None"""
        return dong_chu.doc(PUB / ten)

    # ---- tiếng
    def keu(self, ten: str, t: float, n: str, vol: float | None = None, chuoi: str = "") -> None:
        v = self.K["tieng"].get(ten, {})
        self.tieng.append(dict(n=n, hinh=round(t, 3), sfx=_file_tieng(ten), off=v.get("off", 0), vol=v.get("vol", .5) if vol is None else vol, chuoi=chuoi))

    # ---- lớp
    def dong(self, ds, c: dict, tu: float, den: float) -> list[dict]:
        out = []
        for d in ([ds] if isinstance(ds, str) else ds or []):
            d = [d] if isinstance(d, str) else d
            if d[0] not in DONG:
                raise LoiCanh(f"cảnh {c['id']}: không có động tác {d[0]!r}; có: {', '.join(DONG)}")
            t = self.M(d[1], c) if len(d) > 1 and d[1] is not None else c["het"] - 0.36 if d[0].startswith("ra_") else tu
            out.append(dict(k=d[0], tu=round(t, 3), den=round(self.M(d[2], c), 3) if len(d) > 2 and d[2] is not None else den, m=d[3] if len(d) > 3 else 1))
        return out

    def nhan_vat(self, l: dict, loai: str, c: dict, o: dict) -> dict:
        v = l[loai]
        ds = [v] if isinstance(v, (str, dict)) else v
        H0 = l.get("cao", 760 if loai == "ga" else 620 if loai == "cu" else 700)
        buoc = []
        for i, d in enumerate(ds):
            d = dict(dang=d) if isinstance(d, str) else dict(dang=d[0], luc=d[1]) if isinstance(d, list) else dict(d)
            if i and d.get("luc") is None:
                raise LoiCanh(f"cảnh {c['id']}: dáng thứ {i + 1} của {loai} thiếu mốc đổi, viết [\"{d['dang']}\", \"câu:chữ\"]")
            n = self.nap(f"{loai}:{d['dang']}")
            ti = self.K["ga"][d["dang"]].get("ti", 1) if loai == "ga" else 1
            b = dict(n=n, t=o["tu"] if d.get("luc") is None else round(self.M(d["luc"], c), 3), H=round(d.get("cao", H0 * ti), 1))
            b.update({k: d[k] for k in ("dx", "dy", "r", "clip", "lat") if k in d})
            buoc.append(b)
        if [b["t"] for b in buoc] != sorted(b["t"] for b in buoc):
            raise LoiCanh(f"cảnh {c['id']}: mốc đổi dáng của {loai} không theo thứ tự thời gian")
        return dict(k="con", vai=loai, buoc=buoc, H=H0, lat=bool(l.get("lat")), dong=self.dong(l.get("dong"), c, o["tu"], o["den"]), no=o["no"])

    def chu_vua(self, t: str, co: float, w: float, san: float, c: dict, gian: float = 0) -> int:
        r = rong_chu(t, 1) + (gian * len(t) / co if gian else 0)
        co = min(co, int(w / max(.1, r)))
        if co < san:
            raise LoiCanh(f"cảnh {c['id']}: chữ «{t}» quá dài, tối đa khoảng {int(len(t) * co / san)} chữ cái trên một dòng")
        return co

    def lop(self, l: dict, c: dict) -> dict:
        loai = next((k for k in self.loai if k in l), None)
        if loai is None:
            raise LoiCanh(f"cảnh {c['id']}: lớp {json.dumps(l, ensure_ascii=False)[:80]} không có tên lớp; có: {', '.join(self.loai)}")
        la = set(l) - {loai} - CHUNG - set(LOP[loai][1].split()) - {"_"}
        if la:
            raise LoiCanh(f"cảnh {c['id']}, lớp {loai}: không hiểu trường {', '.join(sorted(la))}; được dùng: {', '.join(sorted(CHUNG | set(LOP[loai][1].split())))}")
        tu = self.M(l["luc"], c) if l.get("luc") is not None else c["t"]
        den = self.M(l["tat"], c) if l.get("tat") is not None else c["het"]
        o = dict(k=loai, tu=round(tu, 3), den=round(den, 3), no=l.get("luc") is not None, x=l.get("x", 540), y=l.get("y", 900))
        if not c["t"] - 0.01 <= tu < den:
            raise LoiCanh(f"cảnh {c['id']}, lớp {loai}: hiện lúc {tu:.2f} s, ngoài cảnh {c['t']:.2f}–{c['het']:.2f} s")
        v, vd = l[loai], bool(c.get("viDu"))
        mau = l.get("mau", {"so": "cam", "the": "den", "bang": "den", "hoi": "cam"}.get(loai))
        if mau is not None and mau not in MAU:
            raise LoiCanh(f"cảnh {c['id']}, lớp {loai}: không có màu {mau!r}; có: {', '.join(MAU)}")
        mau = MA_MAU.get(mau)
        if loai in NHAN_VAT:
            o.update(self.nhan_vat(l, loai, c, o), y=l.get("y", SAN + (6 if loai == "cu" else 0)))
        elif loai == "do":
            n = self.nap(f"do:{v}")
            o.update(n=n, w=l.get("rong", 240), r=l.get("r", 0), lat=bool(l.get("lat")), dong=self.dong(l.get("dong"), c, o["tu"], o["den"]))
        elif loai == "anh":
            o.update(n=self.nap(f"anh:{v}"), w=l.get("rong", 640), h=l.get("cao", 480), r=l.get("r", 0), y=l.get("y", 640))
            if MH.la_trang(self, v):
                o["trang"] = [o["x"] - o["w"] / 2, o["y"] - o["h"] / 2, o["x"] + o["w"] / 2, o["y"] + o["h"] / 2]
                if (d := self.dong_chu(v)) and d.get("mep"):  # ảnh chụp từ 27/12/2026 tối: mép thẻ rơi vào khe giữa hai dòng chữ
                    o["cam"], o["troi"] = dong_chu.vua_the(d, *self.co_anh(v), o["w"] - 20, o["h"] - 20)
                    o["anh"] = list(self.co_anh(v))
        elif loai == "doan":
            w, h = (l.get(a, b) for a, b in zip(("rong", "cao"), doan_phim.HOP_KE.get((self.C.get("doan", {}).get(v) or {}).get("khung", "trinh_duyet"), (984, 880))))
            hop = [o["x"] - w / 2, l["y"] - h / 2 if "y" in l else doan_phim.TREN_KE, w, h]
            phim = doan_phim.dat(self.ep, self.C, v, self.M, c, tu, hop)
            if phim.get("ghi") and any(q.get("cu") and q.get("x", 540) < 450 for q in c.get("lop") or []):  # cú đứng góc trái thì che mất nhãn nguồn
                phim["ghiPhai"] = True
            o.update(phim=phim, y=round(hop[1] + h / 2, 1))
            if (self.C["doan"][v].get("quay")) and phim["khung"] == "trinh_duyet":
                o["trang"] = [hop[0], hop[1], hop[0] + w, hop[1] + h]
        elif loai == "so":
            co = self.chu_vua(v, l.get("co", 176), 930, 64, c, -2)
            o.update(chu=v, co=co, mau=mau, w=1080, y=l.get("y", 342 if vd else 296), hop=[rong_chu(v, co, -2) + 8, co * 1.2])
        elif loai == "the":
            co = self.chu_vua(v, l.get("co", 56), 860, 40, c)
            o.update(chu=v, co=co, mau=mau, r=l.get("r", 0), hop=[rong_chu(v, co) + 1.1 * co, co * 1.6])
        elif loai == "bang":
            ds = [v] if isinstance(v, str) else v
            if not 1 <= len(ds) <= 3:
                raise LoiCanh(f"cảnh {c['id']}: bảng có {len(ds)} dòng, tối đa 3")
            co = min(self.chu_vua(x, l.get("co", 92), 820, 44, c) for x in ds)
            w = max(rong_chu(x, co) for x in ds) + 100
            o.update(chu=ds, co=co, mau=mau, r=l.get("r", 0), w=round(w), h=round(len(ds) * co * 1.18 + 52), y=l.get("y", 354 if vd else 296))
            o["hop"] = [o["w"], o["h"]]
        elif loai == "tru":
            co = l.get("co", 62)
            dong = [dict(so=a, ten=b, t=round(self.M(t, c), 3)) for a, b, t in v]
            con = dict(zip(("so", "ten", "t"), l["con"])) if l.get("con") else None
            if con:
                con["t"] = round(self.M(con["t"], c), 3)
            if not 1 <= len(dong) <= 5:
                raise LoiCanh(f"cảnh {c['id']}: phép trừ {len(dong)} dòng, tối đa 5")
            for d in dong + ([con] if con else []):
                if rong_chu(d["so"], co * 1.06) > co * 4.7 or co * 4.7 + 26 + rong_chu(d["ten"], co * .84) > 880:
                    raise LoiCanh(f"cảnh {c['id']}: dòng «{d['so']} {d['ten']}» của phép trừ quá dài, rút ngắn")
            o.update(dong=dong, con=con, co=co, y=l.get("y", 354 if vd else 296), hop=[960, 48 + (len(dong) + (1.25 if con else 0)) * co * 1.36])
        elif loai == "tien":
            self.nap("do:coc")
            o.update(n=min(6, int(v)), w=l.get("rong", 230), y=l.get("y", SAN))
        elif loai == "to_bay":
            o.update(n=int(v), to=self.nap(f"do:{l.get('to', 'to_100')}"), y=l.get("y", 1000))
        elif loai == "long_bay":
            o.update(n=int(v), w=l.get("rong", 74), y=l.get("y", 1000))
        elif loai == "hoi":
            o.update(chu=str(v)[:2], co=l.get("co", 160), mau=mau, y=l.get("y", 560))
        elif loai == "mui":
            o.update(w=l.get("rong", 130), r=l.get("r", 0), **({"chi": str(l["chi"])} if l.get("chi") else {}))
        elif loai in ("tim", "phao"):
            o.update(n=int(v))
        elif loai == "den":
            self.nap("do:den")
            o.update(w=l.get("rong", 190), dai=l.get("dai", 900), rong=l.get("toa", 300), y=l.get("y", 290))
        elif loai == "ban":
            o.update(w=l.get("rong", 454), y=l.get("y", 1165))
        if l.get("di"):
            o["di"] = [[round(self.M(a, c), 3), x, y] for a, x, y in l["di"]]
        if l.get("luc") is not None:
            t = {"so": "pop", "the": "pop", "bang": "pop", "to_bay": "tien_giay", "tien": "coc_tien"}.get(loai)
            if t:
                self.keu(t, o["tu"], f"{c['id']}: {LOP[loai][0].split(':')[0]}")
        return o

    # ---- cảnh mẫu: khai gọn, máy bung thành lớp
    def vat_long(self, c: dict) -> list[dict]:
        cach = c.get("cach")
        if cach not in VAT:
            raise LoiCanh(f"cảnh {c['id']} (vat_long): \"cach\" phải là một trong {', '.join(VAT)}")
        if c.get("vat") is None:
            raise LoiCanh(f"cảnh {c['id']} (vat_long): thiếu mốc \"vat\" (lúc nhổ)")
        T, V, E = c["t"], round(self.M(c["vat"], c), 3), c["het"]
        kep = round(max(T + 0.3, V - 0.5), 3)
        if V - T < 0.55 or E - V < 0.8:
            raise LoiCanh(f"cảnh {c['id']} (vat_long): mốc nhổ {V:.2f} s phải sau đầu cảnh ít nhất 0,55 s và trước cuối cảnh ít nhất 0,8 s (cảnh {T:.2f}–{E:.2f} s)")
        c["may"] = {**{"tu": 1, "den": 1.02, "giay": 2.6, "rung": [V]}, **c.get("may", {})}
        for n in ("do:tay", "do:nam_long"):
            self.nap(n)
        k = self.K["ga"]
        hut = round(min(V + 1.5, E - 0.35), 3)
        if cach == "duoi":
            x, H = c.get("x", 440), 720
            wb = H * k["bi_vat"]["w"] / k["bi_vat"]["h"]
            bx, dx, dy = x + 150, x + 150 - wb / 2 + 34, SAN - H * 0.34
            ga = [dict(dang=c.get("truoc", "lo"), cao=780), dict(dang="bi_vat", luc=kep, cao=H, dx=150), dict(dang="bi_vat", luc=V, cao=H, dx=205, r=5, clip="polygon(38% 0,100% 0,100% 100%,0 100%,0 84%,38% 84%)"),
                  dict(dang="nga", luc=round(V + 0.26, 3), cao=640, dx=90)] + ([dict(dang=c.get("sau", "lo_1"), luc=hut, cao=760, dx=60)] if hut - V > 0.9 else [])
            tay = dict(x=-380, y=dy, di=[[kep, dx, dy], [V, dx - 10, dy], [V + 0.1, dx - 10, dy], [V + 0.46, -560, dy]], phai=False)
            no, huong, lx = [dx + 30, dy], [120, 160, 200, 240, 300], bx - 200
            for t, h, v in (("giay", T + 0.16, None), ("phut", V - 0.03, None), ("bung", V + 0.03, None), ("quac2", V + 0.1, None)):
                self.keu(t, h, f"{c['id']}: vặt lông, {t}", v, c["id"])
        elif cach == "nguc":
            x, H = c.get("x", 560), 740
            wk = H * k["kep_1"]["w"] / k["kep_1"]["h"]
            dx, dy = x + wk * 0.42, SAN - H * 0.2
            ga = [dict(dang=c.get("truoc", "lo_1"), cao=760), dict(dang="kep_1", luc=kep, cao=H), dict(dang="hoang_2", luc=V, cao=790, dx=-70)] + ([dict(dang=c.get("sau", "om_2"), luc=hut, cao=760, dx=-70)] if hut - V > 0.9 else [])
            tay = dict(x=1460, y=dy, di=[[kep, dx, dy], [V, dx + 10, dy], [V + 0.1, dx + 10, dy], [V + 0.46, 1640, dy]], phai=True)
            no, huong, lx = [dx - 20, dy], [240, 290, 330, 0, 40], x + 40
            for t, h, v in (("vut", kep - 0.05, None), ("phut", V - 0.03, .7), ("quac1", V + 0.08, None)):
                self.keu(t, h, f"{c['id']}: vặt lông, {t}", v, c["id"])
        else:
            x = c.get("x", 540)
            ga = [dict(dang=c.get("truoc", "ke_2"), cao=760), dict(dang="hoang_2", luc=kep, cao=780), dict(dang=c.get("sau", "nhun_3"), luc=round(V + 0.14, 3), cao=770)]
            tay, no, huong, lx, dy = None, [x, 1010], [20, 60, 120, 160, 200, 250, 290, 340], x, 1010
            for t, h, v in (("giay", kep, None), ("bung", V, None), ("quac2", V + 0.12, None)):
                self.keu(t, h, f"{c['id']}: rụng lông, {t}", v, c["id"])
        dong = [["run", T, kep], ["giang", kep, V, 1 if cach == "duoi" else 1.3], ["giat", V + (0 if cach != "rung" else 0.14), None, .6]]
        out = [self.lop(dict(ga=ga, x=x, dong=dong), c)]
        out.append(dict(k="long_bay", tu=V, den=E, x=lx, y=dy, n=22 if cach == "rung" else 14, w=74))
        if tay:
            t = self.lop(dict(mui=True, x=tay["x"], y=tay["y"], di=tay["di"]), c)
            t.update(k="tay", phai=tay["phai"], giat=V, den=round(min(E, V + 0.5), 3), no=False)
            out.append(t)
        out.append(dict(k="no", tu=V, den=E, x=no[0], y=no[1], huong=huong))
        c["vatLuc"] = V
        return out

    def can_mat(self, c: dict) -> list[dict]:
        T = c["t"]
        c["nen"] = {**NEN["cang"], "san": 0, "dac": "#EFA988"}
        c["may"] = dict(tu=1.12, den=1, giay=0.2, x=540, y=900, lac=7)
        self.keu("bao", T + 0.05, f"{c['id']}: gà kêu ở cảnh cận mặt")
        ga = self.lop(dict(ga="can_soc", cao=1290, y=1382, dong="run"), c)
        ga["bong"] = False
        return [ga, dict(k="long_bay", tu=T, den=c["het"], x=540, y=420, n=5, w=110) if c.get("_muc") else None, dict(k="mep", tu=T, den=c["het"], x=0, y=1366)]

    def moi_nhom(self, c: dict, muc: int) -> list[dict]:
        T = c["t"]
        self.keu("vut", T + 0.02, f"{c['id']}: biển mời rơi xuống")
        self.keu("cham", T + 0.22, f"{c['id']}: biển mời dừng", chuoi=c["id"])
        chu = "Vào nhóm ở bình luận"
        bien = dict(k="bien", tu=T, den=c["het"], x=540, y=284, w=940, h=154, co=self.chu_vua(chu, 82, 860, 60, c), mau=MA_MAU["cam"], chu=[chu], no=False, hop=[940, 154])
        chinh = self.dan["chinh"]
        if not chinh:  # chỉ có cú: cú đứng giữa bên trái, mũi tên bên phải; vật của câu chuyện khai ở "lop"
            return [self.lop(dict(cu=c.get("cu") or "chi", x=c.get("x", 330), cao=c.get("cao", 800), dong="gat"), c), self.lop(dict(mui=True, x=c.get("muiX", 800), y=1130, rong=170), c), bien]
        ban = {"ga": c.get("ga") or ["vui", "xin_1", "vui_2", "nhun_3"][muc]} if chinh == "ga" else {"vai": c.get("vai") or chinh}
        return [*([self.lop(dict(**ban, x=790, cao=740, dong="nhun"), c)] if chinh else []), self.lop(dict(cu="chi", x=275, cao=690, dong="gat"), c),
                self.lop(dict(mui=True, x=530, y=1130), c), bien]


def _co_anh(f: Path) -> tuple[int, int]:
    from PIL import Image
    if f.exists():
        with Image.open(f) as im:
            return im.size
    return (600, 900)  # chưa vẽ xong: loi_vai() báo


def _nen(c: dict) -> dict:
    n = c.get("nen", "am")
    if isinstance(n, str) and n not in NEN:
        raise LoiCanh(f"cảnh {c['id']}: không có nền {n!r}; có: {', '.join(NEN)}")
    return dict(NEN[n]) if isinstance(n, str) else {**NEN["am"], **n}


def _bang_ky(text: str) -> str:
    """chữ trên bảng ở cảnh kết: vế đầu của câu chữ ký"""
    return re.split(r"[,!?.…]", text)[0].strip() + "!"


def ghep(ep: dict, C: dict, caps: list, dang_ao: dict | None = None) -> tuple[dict, dict]:
    """-> (k6 props, mix), cùng dạng với khuon6.ghep. Ném LoiCanh kèm lý do dễ hiểu."""
    G = _Ghep(ep, C, caps, dang_ao)
    M, n, het = G.M, len(caps), caps[-1]["end"]
    if caps[0]["start"] < RA:
        raise LoiCanh(f"giọng bắt đầu lúc {caps[0]['start']:.2f} s, chưa chừa chỗ cho búa mở màn (hết lúc {RA} s): chạy lại bước giọng")
    ds, tu_ket = C.get("canh") or [], int(G.dan["ket"] != "canh")
    if len(ds) < 2 or ds[0].get("kieu") != "bua_mo":
        raise LoiCanh("cảnh đầu phải là \"kieu\": \"bua_mo\" (cú gõ búa mở màn)")
    if any(c.get("kieu") == "chu_ky" for c in ds):
        raise LoiCanh("đừng khai cảnh \"chu_ky\": máy tự đặt cho câu cuối của lời")
    out: list[dict] = []
    for i, c0 in enumerate(ds):
        c = dict(c0)
        c.setdefault("id", f"c{i}")
        if c.get("kieu", "dien") not in G.kieu:
            raise LoiCanh(f"cảnh {c['id']}: không có kiểu {c.get('kieu')!r}; có: {', '.join(G.kieu)}")
        c["kieu"] = c.get("kieu", "dien")
        if i and c["kieu"] == "bua_mo":
            raise LoiCanh(f"cảnh {c['id']}: búa mở màn chỉ có một lần, ở đầu video")
        cau = c.get("cau", [] if i == 0 else None)
        if cau is None:
            raise LoiCanh(f"cảnh {c['id']}: thiếu \"cau\"")
        c["cau"] = cau if isinstance(cau, list) else [cau]
        if any(not 1 <= x <= n - tu_ket for x in c["cau"]):
            raise LoiCanh(f"cảnh {c['id']}: câu {c['cau']} ngoài khoảng 1–{n - tu_ket}" + (" (câu cuối là câu chữ ký, máy tự dựng)" if tu_ket else ""))
        c["t"] = -1.0 if i == 0 else round(M(c["vao"]) if c.get("vao") else M(f"S{c['cau'][0]}") - DAU, 3)
        c.update(m0=c.get("m", {}), m={})
        out.append(c)
        M.canh[c["id"]] = c
    if not any(n - tu_ket in c["cau"] for c in out[1:]):
        raise LoiCanh(f"câu {n - tu_ket}" + (" (ngay trước câu chữ ký)" if tu_ket else " (câu cuối)") + " chưa có cảnh")
    if tu_ket:
        out.append(dict(id="chu_ky", kieu="chu_ky", ket=G.dan["ket"], cau=[n], t=round(max(caps[-1]["start"] - 0.3, caps[-2]["end"] + 0.02), 3), m0={}, m={}))
    dur = round((het + C.get("duoi", DUOI)) * FPS) / FPS
    for a, b in zip(out, out[1:] + [None]):
        a["het"] = b["t"] if b else dur
        if a["het"] - max(0, a["t"]) < 0.3:
            raise LoiCanh(f"cảnh {a['id']} chỉ dài {a['het'] - a['t']:.2f} s, hoặc các cảnh không theo thứ tự thời gian")
    muc = 0
    for c in out:
        c["m"] = {k: M(v, c) for k, v in c.pop("m0").items()}
        c["nen"] = _nen(c) if c["kieu"] != "chu_ky" else {}
        them = [G.lop(l, c) for l in c.get("lop", [])] if c["kieu"] not in ("bua_mo", "chu_ky") else []
        if c["kieu"] == "vat_long":
            them = G.vat_long(c) + them
        elif c["kieu"] == "can_mat":
            c["_muc"] = muc
            them = [x for x in G.can_mat(c) if x] + them
            c.pop("_muc")
        elif c["kieu"] == "moi_nhom" and G.doi == 2:
            if them:
                raise LoiCanh(f"cảnh {c['id']} (moi_nhom): bỏ \"lop\", cảnh này đã đủ hình")
            chinh = G.dan["chinh"]
            them = MH.moi_nhom(G, c, {"ga": c.get("ga") or ["vui", "xin_1", "vui_2", "nhun_3"][muc]} if chinh == "ga" else {"vai": c.get("vai") or chinh} if chinh else None)
        elif c["kieu"] == "moi_nhom":
            them = G.moi_nhom(c, muc) + them
        elif c["kieu"] in MH.MAY:
            MH.soat_truong(c)
            them = MH.MAY[c["kieu"]](G, c) + them
            for bo in ("ga", *MH.KIEU_MOI[c["kieu"]][1].split()):
                c.pop(bo, None)
        elif c["kieu"] == "dien" and not them:
            raise LoiCanh(f"cảnh {c['id']}: chưa có lớp nào trong \"lop\"")
        elif c["kieu"] == "rieng" and not (c.get("ve") and isinstance(c.get("chu"), list) and isinstance(c.get("dang"), list)):
            raise LoiCanh(f"cảnh {c['id']} (rieng): phải khai \"ve\" (tên cảnh trong canh_rieng.tsx), \"chu\" (mọi chữ vẽ ra, [] nếu không có) và \"dang\" (dáng dùng, vd [\"ga:lo\"])")
        if c["kieu"] == "rieng":
            for d in c["dang"] + [f"anh:{a}" for a in c.get("anh", [])]:
                G.nap(d)
        if c["nen"].get("sanKhau"):
            G.nap("do:san_khau")
            them = [dict(k="san_khau", tu=c["t"], den=c["het"], x=0, y=0)] + them
        if isinstance(c.get("may"), dict) and c["may"].get("rung"):
            c["may"] = {**c["may"], "rung": [M(t, c) for t in c["may"]["rung"]]}
        for ten, moc, *vol in c.get("tieng", []):
            G.keu(ten, M(moc, c), f"{c['id']}: {ten}", vol[0] if vol else None)
        c["lop"] = MH.nham_mui(G, c, them) if G.doi == 2 else them
        muc = max([muc] + [G.K["ga"][d]["long"] for d in _dang_ga(c)])
        for bo in ("vao", "chu_ky", "tieng", "vat", "truoc", "sau"):
            if not (bo == "vat" and c["kieu"] == "bua_mo" and G.doi == 2):
                c.pop(bo, None)
    # ---- mở màn
    mo = out[0]
    chinh = G.dan["chinh"]
    if chinh == "ga":
        ga = mo.get("ga", "dung")
        mo.update(ban=G.nap(f"ga:{ga}"), banCao=round(810 * G.K["ga"][ga].get("ti", 1)), giat=G.nap("ga:hoang"), giatCao=850)
    elif chinh:  # vai của tập: "vai" = dáng đầu, "giat" = dáng lúc giật mình (không khai thì giữ dáng)
        dau = mo.get("vai") or chinh
        mo.update(ban=G.nap(f"vai:{dau}"), banCao=760, giat=G.nap(f"vai:{mo.get('giat') or dau}"), giatCao=760)
    for d in ("bua_nghi", "bua_giua", "bua_cao", "bua_go"):
        G.nap(f"cu:{d}")
    if G.doi == 2:
        _khung_dau(G, mo)
    elif mo.get("chu_de") or mo.get("vat"):
        raise LoiCanh("cảnh mở màn: \"chu_de\", \"vat\" cần khai \"doi\": 2 ở đầu canh.json")
    if not mo.get("vat"):
        mo.update(roi=_roi(G, mo))
    B = dict(dau=True, cau=0, s=0.0, nang=NANG, gio=GIO, go=round(GO * FPS) / FPS, roi=ROI, ra=RA, ban="ngan")
    for ten, t, vol in (("vut", .02, .5), ("vut_manh", GO - .13, .6), ("bup", GO, .8), *([("quac1", GO + .1, None)] if chinh == "ga" else []), *([("vut", ROI - .2, .5), ("bup", ROI, .9)] if mo.get("roi") else [("cham", ROI, .6)])):
        G.keu(ten, t, f"mở màn: {ten}", vol, "mo")
    G.tieng.append(dict(n="GÕ BÚA", hinh=B["go"], sfx=_file_tieng("bua"), off=.001, vol=1.0, chuoi="mo"))
    # ---- kết
    if tu_ket:
        _ket(G, out[-1], muc, het)
    # ---- trò của cú (để đếm, chống lặp) + tiếng
    tro = [dict(ten=f"cu:{b['n'][3:]}", dang=b["n"][3:], luc=b["t"], canh=c["id"]) for c in out if c["kieu"] not in CO_DINH for l in c["lop"] if l.get("vai") == "cu" for b in l["buoc"]]
    tro += [dict(ten=d, dang=d[3:], luc=c["t"], canh=c["id"]) for c in out if c["kieu"] == "rieng" for d in c["dang"] if d.startswith("cu:")]
    for t in C.get("tieng_them", []):
        G.keu(t["ten"], M(t["luc"]), t.get("n", t["ten"]), t.get("vol"))
    bo = set(C.get("tieng_bo", []))
    tieng = sorted((t for t in G.tieng if t["n"] not in bo), key=lambda z: z["hinh"])
    for t in tieng:
        t["t"] = round(max(0, t["hinh"] - t["off"]), 3)
    lang = [[round(M(a), 3), round(M(b), 3)] for a, b in C.get("lang_nhac", [])] + [[0.0, round(RA + .22, 3)]]
    kh = ngoai_le.khoang(ep)
    k6 = dict(khuon=G.ma, caps=[{k: c[k] for k in ("text", "hl", "start", "end", "noi") if k in c} | {"words": [{k: w[k] for k in ("w", "start", "end")} for w in c["words"]]} for c in caps],
              dur=dur, canh=out, hinh=G.hinh, tro=sorted(tro, key=lambda e: e["luc"]), dang=[], bua=B, het=het, glue=C.get("dinh", []), cu=G.cu, vai=C.get("vai", {}))
    if kh.khai:
        k6["dai"] = list(kh.dai)
    if G.doi == 2:
        k6["doi"] = 2
        for c in k6["caps"]:
            c.update(phu_de(c, k6["glue"]))
    if G.bo_mui:
        k6["boMui"] = G.bo_mui
    return k6, dict(dur=dur, music_cut=lang, speech_end=het, cues=tieng, hit=B["go"], bua_dau=True)


def phu_de(cap: dict, dinh: list) -> dict:
    """phụ đề 3 dòng thì dòng đầu chạm bàn chân cú. Vị trí giữ nguyên, nên đổi cách xuống dòng: thu chữ một chút, vẫn 3 dòng thì cho ngắt giữa cụm từ khoá.
    -> {} khi 2 dòng sẵn; {"co": cỡ chữ, "tachHl": True nếu cho ngắt giữa cụm}"""
    if dong_phu_de(cap, dinh, 50, 968) <= 2:
        return {}
    for them, z in (({}, cap), ({"tachHl": True}, {**cap, "hl": []})):
        for co in (50, 48, 46, 44):
            dong, nhom = dong_phu_de(z, dinh, co, 968, True)
            if dong <= 2 and nhom <= 968:
                return {"co": co, **them}
    return {"co": 44, "tachHl": True, "dai": True}


def _ket(G: _Ghep, ky: dict, muc: int, het: float) -> None:
    """cảnh kết máy tự dựng cho câu chữ ký, theo ky["ket"]. coc_dau: cú cốc búa lên đầu gà đúng chữ cuối"""
    caps, W = G.caps, G.caps[-1]["words"]
    bang = _bang_ky(caps[-1]["text"])
    co = min(146, int(840 / rong_chu(bang, 1)))
    if co < 80:
        raise LoiCanh(f"câu chữ ký: vế đầu «{bang}» dài quá, bảng cuối chỉ đủ chỗ khoảng {int(len(bang) * co / 80)} chữ cái trước dấu phẩy")
    ky.update(bang=bang, co=co, trui=muc == 3, mucCuoi=muc)
    for ten, t, vol in (("vut", W[0]["start"] - .05, .5), ("vut", W[-1]["start"] - .35, .45), ("coc", W[-1]["start"], None), ("cuc", het + .3, None)):
        G.keu(ten, t, f"chữ ký: {ten}", vol, "ky")


def _khung_dau(G: _Ghep, mo: dict) -> None:
    """đời 2: khung 0 phải nói được video về gì, bằng bảng chữ chủ đề hoặc vật chính nằm sẵn trên bàn"""
    if not mo.get("chu_de") and not mo.get("vat"):
        raise LoiCanh("cảnh mở màn: khung đầu phải cho biết video nói gì, khai \"chu_de\": \"3–5 tiếng\" hoặc \"vat\" (vật chính nằm sẵn trên bàn)")
    if mo.get("chu_de"):
        if "bang" in (mo.get("roi") or {}):
            raise LoiCanh("cảnh mở màn: đã có bảng chữ chủ đề thì vật rơi dùng {\"tien\": 3} hoặc {\"do\": \"…\"}, không thêm bảng thứ hai")
        for k in ("banCao", "giatCao"):  # nhân vật thấp xuống một chút cho khỏi chạm bảng
            if k in mo:
                mo[k] = round(mo[k] * 0.92)
        mo["chuDe"] = {**MH.bang_chu_de(G, mo.pop("chu_de"), mo), "mau": MA_MAU["cam"]}
    v = mo.get("vat")
    if v:
        if mo.get("roi") or not isinstance(v, dict) or len(set(v) & {"do", "anh"}) != 1:
            raise LoiCanh("cảnh mở màn: \"vat\" là {\"do\": \"…\"} hoặc {\"anh\": \"…\"}, và khi có \"vat\" thì bỏ \"roi\"")
        n = G.nap(f"do:{v['do']}" if "do" in v else f"anh:{v['anh']}")
        iw, ih = (G.hinh[n]["w"], G.hinh[n]["h"]) if "do" in v else G.co_anh(v["anh"])
        rong, cao = (330, 420) if not mo.get("ban") else (250, 330)  # nép sang phải, chừa chỗ cho đầu búa; có gà đứng sau bàn thì nhỏ nữa
        w = min(v.get("rong", rong), rong, round(cao * iw / ih))
        mo["vat"] = dict(k="do" if "do" in v else "anh", n=n, w=w, h=round(w * ih / iw))


def _roi(G: _Ghep, mo: dict) -> dict:
    r = mo.get("roi")
    if not isinstance(r, dict) or len(set(r) & {"bang", "tien", "do"}) != 1:
        raise LoiCanh("cảnh mở màn: \"roi\" phải là một trong {\"bang\": \"…\"}, {\"tien\": 3}, {\"do\": \"…\"}")
    if "bang" in r:
        return dict(k="bang", chu=r["bang"], co=G.chu_vua(r["bang"], 132, 800, 70, mo), mau=MA_MAU[r.get("mau", "xanh_la")])
    if "tien" in r:
        G.nap("do:coc")
        return dict(k="tien", n=max(1, min(5, int(r["tien"]))))
    n = G.nap(f"do:{r['do']}")
    w = r.get("rong", 230)
    return dict(k="do", n=n, w=w, h=round(w * G.hinh[n]["h"] / G.hinh[n]["w"]))


def _dang_ga(c: dict) -> list[str]:
    """dáng gà theo thứ tự xuất hiện trong cảnh"""
    return [b["n"][3:] for l in c.get("lop", []) if l.get("vai") == "ga" for b in l["buoc"]] + [d[3:] for d in (c.get("dang") or []) if d.startswith("ga:")]


# ---------------------------------------------------------------- luật của khuôn
def _hop_chu(c: dict) -> list[tuple]:
    """(x0, y0, x1, y1, chữ, từ, đến) của mọi chữ trong cảnh"""
    o = [tuple(h) for l in c.get("lop", []) for h in l.get("hops") or []]
    for l in c.get("lop", []):
        if l.get("hop"):
            w, h = l["hop"]
            y = l["y"]
            chu = l["chu"] if isinstance(l.get("chu"), str) else " / ".join(l["chu"]) if l.get("chu") else l["dong"][0]["ten"]
            o.append((l["x"] - w / 2, y, l["x"] + w / 2, y + h, chu, l["tu"], l["den"]))
    if c.get("viDu") and c["kieu"] != "bua_mo":
        o.append((455, 280, 625, 340, "VÍ DỤ", max(0, c["t"]), c["het"]))
    return o


def _hop_nhan_vat(k6: dict, c: dict) -> list[tuple]:
    o = []
    for l in c.get("lop", []):
        if l["k"] != "con":
            continue
        for b, sau in zip(l["buoc"], l["buoc"][1:] + [None]):
            h, x = k6["hinh"][b["n"]], l["x"] + b.get("dx", 0)
            k = b["H"] / h.get("fig", h["h"])
            if l["vai"] == "cu":
                _, _, a0, b0, a1, b1 = _hop_cu(file_cu(k6["cu"][b["n"][3:]]))
                if k6.get("doi") == 2 and (b["lat"] if b.get("lat") is not None else l.get("lat")):  # lật ngang quanh chỗ đứng
                    a0, a1 = 2 * h["fx"] - a1, 2 * h["fx"] - a0
                x0, y0, x1, y1 = x + (a0 - h["fx"]) * k, l["y"] + (b0 - h["fy"]) * k, x + (a1 - h["fx"]) * k, l["y"] + (b1 - h["fy"]) * k
            else:
                x0, y0, x1, y1 = x - h["w"] * k / 2, l["y"] - h["h"] * k, x + h["w"] * k / 2, l["y"]
            o.append((x0, y0, x1, y1, b["n"], b["t"], sau["t"] if sau else l["den"]))
    return o


def _de(a: tuple, b: tuple, cho: float = 10) -> bool:
    """hai hộp đè nhau quá `cho` px, cùng lúc"""
    return min(a[2], b[2]) - max(a[0], b[0]) > cho and min(a[3], b[3]) - max(a[1], b[1]) > cho and min(a[6], b[6]) - max(a[5], b[5]) > 0.1


def che_trang(k6: dict, c: dict, nguoi: list[tuple], chu: list[tuple]) -> list[str]:
    """cú hay nhãn đè lên chữ của trang web đặt tự do trong "lop". Nhãn bay đi chỗ khác (di) thì tính chỗ hiện ra"""
    loi = []
    for l in c.get("lop", []):
        if l["k"] not in ("anh", "doan") or not l.get("trang"):
            continue
        x0, y0, x1, y1 = l["trang"]
        f = PUB / k6["hinh"][l["n"]]["src"] if l["k"] == "anh" else None
        for ten, ds in (("cú (dáng {})", [(*g[:4], g[4][3:], *g[5:]) for g in nguoi]), ("nhãn «{}»", chu)):
            for h in ds:
                if not _de((x0, y0, x1, y1, "", l["tu"], l["den"]), h, 20) or (f and not (f.is_file() and khuon6.co_chu_duoi(f, l["trang"], h))) or (not f and not _de((x0, y0, x1, y1, "", l["tu"], l["den"]), h, MH.DE_TRANG)):
                    continue
                loi.append(f"cảnh {c['id']}: {ten.format(h[4])} đè lên chữ của trang web: " + (f"để cú cao tối đa {int(SAN + 6 - y1 + MH.DE_TRANG)}" + (", hoặc thu \"cao\" của ảnh, hoặc dùng kiểu \"trang_web\"" if f else "") if ds is not chu else f"đặt nhãn dưới khung (y từ {int(y1 + 16)}) hoặc vào chỗ trống của trang"))
    return list(dict.fromkeys(loi))


def chu_canh(c: dict) -> list[str]:
    """mọi chữ vẽ trên cảnh (không kể phụ đề)"""
    o = list(c.get("chu") or []) if c["kieu"] == "rieng" else []
    if c["kieu"] == "bua_mo" and (c.get("roi") or {}).get("k") == "bang":
        o.append(c["roi"]["chu"])
    if c.get("chuDe"):
        o.append(" ".join(c["chuDe"]["dong"]))
    if c["kieu"] == "chu_ky":
        o.append(c["bang"])
    for l in c.get("lop", []):
        if l.get("hops"):  # cảnh màn hình (canh_man_hinh.py) tự khai mọi chữ vẽ ra
            o += l["chus"]
            continue
        if isinstance(l.get("chu"), str):
            o.append(l["chu"])
        elif l.get("chu"):
            o += l["chu"]
        for d in (l.get("dong") or []) + ([l["con"]] if l.get("con") else []):
            if "so" in d:
                o += [d["so"], d["ten"]]
    return o + (["VÍ DỤ"] if c.get("viDu") else [])


def soat(k6: dict, mix: dict) -> list[str]:
    """luật Sếp chốt cho khuôn (docs/KHUON_CU_GA.md): mỗi dòng = 1 lỗi, "(nhắc)" = không chặn"""
    loi, caps, B, K = [], k6["caps"], k6["bua"], kho()["ga"]
    dau = caps[0]["start"]
    if dau > khuon6.BD["cau_1_toi_da"]:
        loi.append(khuon6.loi_vao_muon(dau))
    if not B["go"] < B["roi"] < B["ra"] < dau:
        loi.append("búa mở màn: phải gõ xong, vật rơi xong rồi mới đọc câu 1")
    go = [c for c in mix["cues"] if c["sfx"] == _file_tieng("bua")]
    if len(go) != 1:
        loi.append(f"tiếng búa vang {len(go)} lần, chỉ được đúng 1")
    dung = {i for c in k6["canh"] for i in c["cau"]}
    thieu = [i for i in range(1, len(caps) + 1) if i not in dung]
    if thieu:
        loi.append(f"câu chưa có cảnh: {', '.join(map(str, thieu))}")
    loi += [f"(nhắc) phụ đề câu {i} dài quá 2 dòng, chạm chân cú: tách câu đó làm hai phrases" for i, c in enumerate(caps, 1) if c.get("dai")]
    loi += [f"(nhắc) cảnh {x}: mũi tên trên trang web không chỉ dòng câu đang đọc nên máy đã bỏ; muốn giữ thì khai \"chi\": chữ y như trên trang" for x in k6.get("boMui", [])]
    muc, cach = 0, []
    for c in k6["canh"]:
        dai = c["het"] - max(0, c["t"])
        if dai > CANH_DAI:
            loi.append(f"cảnh {c['id']} dài {dai:.1f} s, tối đa {CANH_DAI} s: tách làm hai cảnh")
        for d in _dang_ga(c):
            z = K[d]
            if max(z["long"], z.get("long_den", 0)) < muc:
                loi.append(f"cảnh {c['id']}: gà mọc lại lông, dáng {d} ở mức {z['long']} trong khi trước đó đã xuống mức {muc}")
            muc = max(muc, z["long"])
        if c["kieu"] == "vat_long":
            cach.append(c["cach"])
        cu = [h for h in _hop_nhan_vat(k6, c) if h[4].startswith("cu:")]
        lop_cu = [l for l in c.get("lop", []) if l.get("vai") == "cu"]
        if any(min(a["den"], b["den"]) - max(a["tu"], b["tu"]) > 0 for i, a in enumerate(lop_cu) for b in lop_cu[i + 1:]):
            loi.append(f"cảnh {c['id']}: hai con cú cùng lúc, cú luật sư là con cú duy nhất")
        chu = _hop_chu(c)
        for l in (l for l in c.get("lop", []) if l["k"] == "doan"):
            loi += doan_phim.soat(l["phim"], c["id"], l["den"], doan_phim.DAY_KE)
            x, y, w, h = l["phim"]["long"]
            che = {g[4]: (min(g[2], x + w) - max(g[0], x)) * (min(g[3], y + h) - max(g[1], y)) / (w * h) for g in _hop_nhan_vat(k6, c) if _de((x, y, x + w, y + h, "", l["tu"], l["den"]), g)}
            loi += [f"(nhắc) cảnh {c['id']}: {n} che khoảng {t:.0%} đoạn phim, dời ra góc hoặc giảm \"cao\"" for n, t in che.items() if t > 0.2]
        for h in chu:
            if h[0] < MEP - 0.5 or h[2] > 1080 - MEP + 0.5 or h[1] < TREN - 0.5 or h[3] > DUOI_CHU:
                loi.append(f"cảnh {c['id']}: chữ «{h[4]}» ra ngoài vùng chữ (x {h[0]:.0f}–{h[2]:.0f}, y {h[1]:.0f}–{h[3]:.0f}; được phép x {MEP}–{1080 - MEP}, y {TREN}–{DUOI_CHU})")
            for g in cu:
                if _de(h, g):
                    loi.append(f"cảnh {c['id']}: cú (dáng {g[4][3:]}) đè lên chữ «{h[4]}»: dời cú, hoặc giảm \"cao\"")
            for g in _hop_nhan_vat(k6, c):
                if not g[4].startswith("cu:") and _de(h, g, 40):
                    loi.append(f"(nhắc) cảnh {c['id']}: {g[4]} có thể che chữ «{h[4]}»")
        loi += MH.vung_khong_che(k6, c, cu)
        if k6.get("doi") == 2:
            loi += che_trang(k6, c, cu, chu)
        for i, a in enumerate(chu):
            for b in chu[i + 1:]:
                if _de(a, b, 6):
                    loi.append(f"cảnh {c['id']}: chữ «{a[4]}» và «{b[4]}» đè nhau")
        so = [x for x in chu_canh(c) if re.search(r"\d", x)]
        if so and not c.get("viDu") and not c.get("nguon") and c["kieu"] != "chu_ky":
            loi.append(f"cảnh {c['id']}: có số «{so[0]}» mà chưa khai \"viDu\": true (số minh hoạ, máy tự in nhãn VÍ DỤ) hoặc \"nguon\": \"<mã nguồn trong research.json>\"")
    lap = {x for x in cach if cach.count(x) > 1}
    if lap:
        loi.append(f"vặt lông lặp một cách: {', '.join(sorted(lap))}; mỗi lần phải khác nhau")
    coc = k6["canh"][-1].get("ket") == "coc_dau"
    if coc and muc in (1, 2):
        loi.append(f"cuối bài gà ở mức lông {muc}: cảnh cốc đầu chỉ có bản đủ lông (0) và gần trụi (3). Không vặt cái nào, hoặc vặt cho tới mức 3")
    if not k6["tro"]:
        loi.append("cú chưa ra mặt ở cảnh nào giữa bài: cú là người chốt, cho cú vào ít nhất một cảnh")
    if [c["kieu"] for c in k6["canh"]].count("moi_nhom") != 1:
        loi.append("phải có đúng một cảnh \"moi_nhom\" cho lời mời vào nhóm")
    if k6["khuon"] == KHUON_CU_KE:
        if k6["canh"][-1]["kieu"] != "moi_nhom":
            loi.append("cảnh cuối phải là \"moi_nhom\": khuôn này kết bằng câu chốt rồi lời mời vào nhóm")
        if any("đúng là gà" in c["text"].lower() for c in caps):
            loi.append("lời có «Đúng là gà»: câu chữ ký đó chỉ của khuôn cu_ga")
        thay = {d: k for k, v in kho(KHUON_CU_KE)["cam_xuc"].items() for d in v}
        cam = {thay[e["dang"]] for e in k6["tro"] if e["dang"] in thay}
        if len(cam) < 3:
            loi.append(f"(nhắc) cú mới có {len(cam)} cảm xúc ({', '.join(sorted(cam)) or 'chưa có'}): người xem theo chuyện qua mặt cú, nên có ít nhất 3")
    if coc and caps[-1]["words"][-1]["start"] - caps[-1]["start"] < 0.8:
        loi.append("câu chữ ký ngắn quá: cú chưa kịp giơ búa trước chữ cuối (cần ít nhất 0,8 giây)")
    g = mix["cues"]
    for p, q in zip(g, g[1:]):
        if not (p["chuoi"] and p["chuoi"] == q["chuoi"]) and q["hinh"] - p["hinh"] < 0.4:
            loi.append(f"(nhắc) hai tiếng sát nhau {q['hinh'] - p['hinh']:.2f} s: {p['n']} | {q['n']}")
    return loi + ngoai_le.soat_dai(k6)


# ---------------------------------------------------------------- dữ liệu cảnh cho các cổng máy + dấu vân tay
def _ta_canh(c: dict) -> str:
    """một dòng tả cảnh để so lặp giữa các tập: kiểu + dáng + vật chính (cảnh cố định không tính)"""
    if c["kieu"] == "vat_long":
        return f"vat_long:{c['cach']}"
    if c["kieu"] == "rieng":
        return f"rieng:{c['ve']}"
    vat = sorted({(l["n"].split("/")[-1] if "n" in l and isinstance(l["n"], str) else l["k"]) for l in c["lop"] if l["k"] in ("do", "tru", "tien", "to_bay", "bang", "ban", "san_khau", "den", "anh", "khung", "doan")}
                 | {b["n"] for l in c["lop"] if l.get("vai") == "vai" for b in l["buoc"]})
    ben = [f"ben_{l['ben']}" for l in c["lop"] if l["k"] == "ghim"]  # cảnh mời: đổi bên cú đứng là khung kết khác
    return "+".join([c["kieu"], *ben, *dict.fromkeys(_dang_ga(c)[:2] or [b["n"] for l in c["lop"] if l.get("vai") == "cu" for b in l["buoc"]][:2]), *vat[:3]])


def _anh(c: dict, k6: dict) -> list[dict]:
    o = [dict(src=k6["hinh"][l["n"]]["src"], t=l["tu"], het=l["den"], **({"phan": l["phan"]} if "phan" in l else {})) for l in c.get("lop", []) if l["k"] in ("anh", "khung")]
    o += [dict(src=k6["hinh"][q["n"]]["src"], t=l["tu"], het=l["den"]) for l in c.get("lop", []) if l["k"] == "hai_cot" for q in l["cot"] if q.get("n")]
    if (c.get("vat") or {}).get("k") == "anh":
        o.append(dict(src=k6["hinh"][c["vat"]["n"]]["src"], t=0, het=c["het"]))
    o += [doan_phim.muc_canh(l["phim"], l["den"]) for l in c.get("lop", []) if l["k"] == "doan"]
    return o + [dict(src=a, t=max(0, c["t"]), het=c["het"]) for a in (c.get("anh") or [])]


def ban_do(ep: dict, k6: dict, mix: dict) -> dict:
    """k6 -> scene.json cùng dạng với v6, để anti_repeat, qa_safe, qa_v6 có cái mà kiểm"""
    muc = [(s["id"], i) for s in ep["segments"] for i, _ in enumerate(s["phrases"])]
    beats = []
    for i, c in enumerate(k6["caps"], 1):
        cs = [x for x in k6["canh"] if i in x["cau"]] or [next(x for x in reversed(k6["canh"]) if x["t"] <= c["end"])]
        cards = [dict(key=x["id"], type=k6["khuon"], kieu=_ta_canh(x) if x["kieu"] not in CO_DINH else x["kieu"], t=max(0, x["t"]), items=_anh(x, k6), chu=chu_canh(x),
                      nhanVat=[b["n"] for l in x["lop"] if l["k"] == "con" for b in l["buoc"]] + (x.get("dang") or [])) for x in cs]
        nv = [n for x in cards for n in x["nhanVat"]]
        pose = next((n for n in nv if n.startswith("cu:")), next((n for n in nv if n.startswith("ga:")), cs[0]["kieu"]))
        beats.append(dict(id=f"b{i:02d}_{muc[i - 1][0]}_{muc[i - 1][1]}", segment=muc[i - 1][0], start=c["start"], end=c["end"], caption={**c, "pose": pose}, cards=cards))
    B = k6["bua"]
    return dict(id=ep["id"], khuon=k6["khuon"], durationSec=k6["dur"], beats=beats, sfx=[dict(file=Path(c["sfx"]).name, t=c["t"]) for c in mix["cues"]],
                v6=dict(mo_dau="bua_mo", ket="chu_ky" if k6["canh"][-1]["kieu"] == "chu_ky" else _ta_canh(k6["canh"][-1]), tro=[e["ten"] for e in k6["tro"]] + [f"vat:{c['cach']}" for c in k6["canh"] if c["kieu"] == "vat_long"],
                        than=[_ta_canh(x) for x in k6["canh"] if x["kieu"] not in CO_DINH], bua=[B["s"], B["go"], B["ra"]], ban="ngan", loi=soat(k6, mix), bua_dau=k6["caps"][0]["start"],
                        vung=dict(the=[269, 1400], phu_de=[1400, 1574], so_tro=len(k6["tro"]), **({"cu_dan": True} if k6["khuon"] == KHUON_CU_KE else {}))))


def so_la(ep: dict, k6: dict) -> list[str]:
    """số vẽ trên cảnh mà episode.json "validNumbers" không có"""
    co = {re.sub(r"\D", "", str(v)) for v in ep.get("validNumbers", [])}
    return sorted({f"{n} («{s}»)" for c in k6["canh"] for s in chu_canh(c) for n in re.findall(r"\d[\d.,]*", s) if re.sub(r"\D", "", n) not in co})


# ---------------------------------------------------------------- bảng asset, vai phụ, cảnh riêng
def lap(ep: dict, C: dict) -> dict:
    """bảng asset theo câu, cùng dạng với asset_tap.lap"""
    k6, mix = ghep(ep, C, khuon6._caps_gia(ep, C))
    loi = [p["text"] for s in ep["segments"] for p in s["phrases"]]
    cau = [dict(cau=i + 1, loi=t, the=[], anh=[], logo=[]) for i, t in enumerate(loi)]
    for c in k6["canh"]:
        for i in c["cau"]:
            cau[i - 1]["the"].append(_ta_canh(c) if c["kieu"] not in CO_DINH else c["kieu"])
        for a in _anh(c, k6):
            cau[(c["cau"] or [1])[0] - 1].setdefault("doan" if a.get("doan") else "anh", []).append(a["src"])
    kc = kho_cu(k6["khuon"])
    tro = [dict(ten=e["ten"], mo_ta=f"cú {kc[e['dang']]['mo_ta']} (cảnh {e['canh']})", dang=[e["dang"]], tieng=[]) for e in k6["tro"]]
    tro += [dict(ten=f"vat:{c['cach']}", mo_ta=f"gà mất lông: {VAT[c['cach']][0]} (cảnh {c['id']})", dang=[], tieng=["phut", "quac"]) for c in k6["canh"] if c["kieu"] == "vat_long"]
    return dict(id=ep["id"], chu_de=C.get("chu_de", ""), cau=cau, tro=tro, dang=[dict(ten=d, trang_thai="có trong kho") for d in sorted(k6["cu"])], vai=sorted(C.get("vai", {})),
                bua="gõ búa mở màn" + ("; cuối bài cú cốc búa lên đầu gà (giữ y mọi tập)" if k6["canh"][-1].get("ket") == "coc_dau" else ""), nhac=None, chi_phi_usd=0.0)


def loi_vai(C: dict, credits: dict) -> list[str]:
    """vai phụ, đồ vật riêng của tập: phải có file nền trong suốt và ghi nguồn (credits.json)"""
    from PIL import Image
    loi = []
    for ten, v in C.get("vai", {}).items():
        f = PUB / v.get("src", "")
        if not v.get("src") or not f.is_file():
            loi.append(f"vai {ten}: chưa có ảnh {v.get('src') or '(thiếu src)'}. Cần vẽ: {v.get('ve') or v.get('mo_ta') or '?'}")
            continue
        im = Image.open(f)
        if im.mode not in ("RGBA", "LA", "PA") and "transparency" not in im.info:
            loi.append(f"vai {ten}: ảnh {v['src']} không có nền trong suốt")
        cr = credits.get(v["src"])
        if not cr or not (cr.get("license") or cr.get("kind") == "ai"):
            loi.append(f"vai {ten}: ảnh {v['src']} chưa rõ nguồn / giấy phép (credits.json)")
    return loi


def cong_nguon_hinh(k6: dict, credits: dict) -> dict:
    """cổng nguồn hình của khuôn: mọi ảnh vẽ trong phim phải nằm trong kho repo, hoặc là ảnh của tập có ghi nguồn"""
    loi = []
    for n, h in k6["hinh"].items():
        f = file_cu(k6["cu"][n[3:]]) if n.startswith("cu:") else PUB / h["src"]
        if not f.is_file():
            loi.append(f"thiếu file {h['src']}")
        elif not h["src"].startswith(("cu_ga/", "cu_ke/", "mascot")):
            c = credits.get(h["src"])
            if not c or not (c.get("license") or c.get("kind") == "ai"):
                loi.append(f"{h['src']} chưa rõ nguồn")
    return {"pass": not loi, "loi": loi, "so_hinh": len(k6["hinh"])}


def loi_vao(ep_path: Path, chep: bool = True) -> str:
    """file Remotion để render. Tập có canh_rieng.tsx (cạnh episode.json, ngoài git): chép sang src/rieng/<id>/ và sinh lối vào riêng của tập"""
    ep_id, app = ep_path.parent.name, PUB.parent
    f = ep_path.parent / "canh_rieng.tsx"
    if not f.exists():
        return "src/cu_ga/index.tsx"
    d = app / "src" / "rieng" / ep_id
    if chep:
        d.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, d / "canh_rieng.tsx")
        (d / "vao.tsx").write_text("// máy sinh (scripts/khuon_cu_ga.py), ngoài git\nimport { registerRoot } from 'remotion';\nimport { goc } from '../../cu_ga/vao';\nimport { CANH } from './canh_rieng';\n\nregisterRoot(goc(CANH));\n", encoding="utf-8")
    return f"src/rieng/{ep_id}/vao.tsx"


def bang_kieu(ma: str = MA) -> str:
    """bảng tra cho người viết file cảnh (make_episode.py nhét vào lời nhắc)"""
    K, kieu, ga = kho(ma), KIEU if ma == MA else KIEU_CU_KE, ma == MA
    o = [f"# BẢNG TRA KHUÔN {ma} (máy sinh từ mã và kho)", "", "| Kiểu cảnh | Dùng làm gì |", "|---|---|"] + [f"| `{k}` | {v} |" for k, v in kieu.items()]
    o += ["", "Mọi lớp nhận thêm: `luc` (mốc hiện, bỏ trống = có sẵn từ đầu cảnh), `tat` (mốc tắt), `x` `y` (giữa; nhân vật thì y là chỗ bàn chân, mặc định 1376), `di` [[mốc, x, y], …].",
          "", "| Lớp | Là gì | Trường riêng |", "|---|---|---|"] + [f"| `{k}` | {v[0]} | {', '.join(v[1].split()) or '—'} |" for k, v in LOP.items() if ga or k not in LOP_GA]
    o += ["", "Động tác (`dong`: \"run\" hoặc [[\"giat\", \"3:vỡ\"], [\"run\", \"3:vỡ+0.5\", \"E3\"]]): " + "; ".join(f"`{k}` {v}" for k, v in DONG.items()),
          "Màu: " + "; ".join(f"`{k}` {v}" for k, v in MAU.items()) + ". Nền (`nen`): " + ", ".join(f"`{k}`" for k in NEN)]
    for m, t in enumerate(("0, đủ lông", "1, mất một ít", "2, còn nửa", "3, gần trụi") if ga else ()):
        o += ["", f"Dáng gà mức {t}: " + "; ".join(f"`{k}` {v['mo_ta']} (mào {v['mao']})" for k, v in K["ga"].items() if v["long"] == m)]
    o += ["", doan_phim.huong_dan("lớp `doan`: {\"doan\": \"<tên>\"}")]
    o += ["", "Dáng cú: " + "; ".join(f"`{k}` {v['mo_ta']}" for k, v in kho_cu(ma).items() if not v.get("danh_rieng"))]
    if K.get("cam_xuc"):
        o += ["", "Cảm xúc của dáng cú (đổi cảm xúc theo chuyện): " + "; ".join(f"{k}: " + ", ".join(f"`{x}`" for x in v) for k, v in K["cam_xuc"].items())]
    o += ["", "Đồ vật có sẵn (lớp `do`): " + "; ".join(f"`{k}` {v['mo_ta']}" for k, v in K["do"].items())]
    o += ["", "Tiếng (`tieng`: [[tên, mốc, âm lượng nếu cần], …]; chữ hiện, tiền, mở màn, vặt lông, chữ ký đã có tiếng sẵn): " + "; ".join(f"`{k}` {v['mo_ta']}" for k, v in K["tieng"].items() if k not in ("bua", "coc"))]
    N = doc_kho("nhac")
    o += ["", "Không khí nhạc: " + ", ".join(N["khong_khi"]), "", "| Bài nhạc (\"nhac\": {\"bai\", \"doan\"}, bỏ trống thì máy chọn) | Không khí | Đoạn |", "|---|---|---|"]
    o += [f"| {b['file']} ({b['ten']}) | {b['khong_khi']} | " + "; ".join(f"{i}: {d['den'] - d['tu']:.0f} s, {d['mo_ta']}" for i, d in enumerate(b["doan"], 1)) + " |" for b in N["bai"]]
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("viec", choices=["bang", "tieng"])
    ap.add_argument("--tu", type=Path, help="tieng: thư mục có các file tiếng đã tải")
    ap.add_argument("--khuon", choices=[KHUON_CU_GA, KHUON_CU_KE], default=MA, help="bang: bảng tra của khuôn nào")
    a = ap.parse_args()
    if a.viec == "bang":
        return print(bang_kieu(a.khuon))
    loi = (nap_tieng(a.tu) if a.tu else []) + thieu_tieng()
    for x in loi:
        print("[TIẾNG]", x)
    print(f"[TIẾNG] kho {tieng_dir()}: {'đủ' if not loi else f'{len(loi)} mục cần xử lý'}")
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""khuon6.py — khuôn v6 dùng chung (docs/KHUON_V6.md). Bật bằng "khuon": "v6" trong episode.json.

Mỗi tập chỉ còn: episode.json (lời) + episodes/<id>/canh.json (cảnh, trò, dáng) + episodes/<id>/asset.json (bảng asset, scripts/asset_tap.py).
Ở đây: đổi mọi mốc "câu:chữ" thành giây theo giọng thật, ghép kho trò / kho dáng, tính tiếng động, viết props cho Remotion.

  python scripts/khuon6.py kiem  episodes/<id>/episode.json                   # soát canh.json (không cần giọng)
  python scripts/khuon6.py bang                                               # bảng kiểu thẻ, trò, dáng
  python scripts/khuon6.py ghep  episodes/<id>/episode.json                   # giọng đã có -> outputs/<id>/_active/k6_props.json + k6_mix.json
Mốc viết được:  "5:tám-0.5" (chữ "tám" trong câu 5, sớm 0,5 s) · "S8" / "E8+0.2" (đầu / cuối câu 8) · "@s8.sap" (mốc của cảnh khác) · 12.3
"""
import argparse
import json
import math
import re
import subprocess
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import active  # noqa: E402
import doan_phim  # noqa: E402
import dong_chu  # noqa: E402
import kenh  # noqa: E402
import ne_chu  # noqa: E402
import ngoai_le  # noqa: E402
import vh_paths  # noqa: E402
from bang_so import BS, KE_CHUYEN, KHUON_THE_KE  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "remotion-app" / "public"
KHO = ROOT / "assets" / "kho"
BD = BS["cu"]["bua_dau"]
TK, ND, BL = BS["tran_khung"], BS["nhip_dau"], BS["bo_cuc_lon"]
LUC = BS["luc"]  # chuyển động có lực: mọi số nằm ở config/bang_so.json, remotion-app/src/khuon6/luc.ts đọc cùng chỗ
SFX = "sfx/v6/"
LEAD = 0.26
FPS = 30


class LoiCanh(Exception):
    pass


class LoiCongCu(RuntimeError):
    """máy đo, trình duyệt hỏng hoặc quá giờ: người viết cảnh không sửa được, luồng dừng báo Sếp, không giao đề sửa"""


def doc_kho(ten: str) -> dict:
    return json.loads((KHO / f"{ten}.json").read_text(encoding="utf-8"))


def _cu_ga():
    """khuôn cu_ga, cu_ke (docs/KHUON_CU_GA.md, docs/KHUON_CU_KE.md) dùng chung mốc, luồng và cổng với v6, chỉ khác phần ghép cảnh"""
    import khuon_cu_ga
    return khuon_cu_ga


def _rieng(khuon: str | None):
    """bộ dựng riêng của khuôn cùng họ (kể chuyện, thẻ thông tin); None = khuôn v6"""
    if khuon in KE_CHUYEN:
        return _cu_ga()
    if khuon == KHUON_THE_KE:  # docs/KHUON_THE_KE.md: không cú, không búa
        import khuon_the_ke
        return khuon_the_ke
    return None


def _nm(x: str) -> str:
    return re.sub(r"[^\w%]", "", x.lower())


# ---------------------------------------------------------------- mốc
class Moc:
    """caps = [{text, start, end, words:[{w,start,end}]}] theo giọng thật; giải mốc chữ -> giây"""

    def __init__(self, caps: list):
        self.caps, self.canh = caps, {}

    def chu(self, cau: int, cum: str) -> float:
        if not 1 <= cau <= len(self.caps):
            raise LoiCanh(f"không có câu {cau}")
        lan = 1
        if "#" in cum:
            cum, n = cum.split("#")
            lan = int(n)
        w, p = self.caps[cau - 1]["words"], [_nm(x) for x in cum.split()]
        for a in range(len(w) - len(p) + 1):
            if [_nm(z["w"]) for z in w[a:a + len(p)]] == p:
                lan -= 1
                if not lan:
                    return w[a]["start"]
        raise LoiCanh(f'câu {cau} không có chữ "{cum}": {self.caps[cau - 1]["text"]}')

    def __call__(self, x, sc: dict | None = None):
        if isinstance(x, (int, float)):
            return float(x)
        if isinstance(x, list):
            return [self(y, sc) for y in x]
        m = re.fullmatch(r"\s*(.+?)\s*([+-]\s*\d*\.?\d+)?\s*", x)
        goc, lech = m.group(1), float((m.group(2) or "0").replace(" ", ""))
        if re.fullmatch(r"\d+(\.\d+)?", goc):
            return float(goc) + lech
        if re.fullmatch(r"[SE]\d+", goc):
            n = int(goc[1:])
            if not 1 <= n <= len(self.caps):
                raise LoiCanh(f"không có câu {n}")
            return self.caps[n - 1]["start" if goc[0] == "S" else "end"] + lech
        if goc.startswith("@"):
            c, _, k = goc[1:].partition(".")
            s = sc if c == "" else self.canh.get(c)
            if s is None:
                raise LoiCanh(f"không có cảnh {c!r} (mốc {x})")
            if k in ("t", "het"):
                return s[k] + lech
            if k not in s["m"]:
                raise LoiCanh(f"cảnh {c or s['id']} chưa có mốc {k!r}")
            return s["m"][k] + lech
        if ":" in goc:
            c, cum = goc.split(":", 1)
            return self.chu(int(c), cum.strip()) + lech
        raise LoiCanh(f"không hiểu mốc {x!r}")


# ---------------------------------------------------------------- các kiểu thẻ: trường bắt buộc · mốc phải khai · mốc có sẵn · tiếng [tên, mốc, file, lệch file, âm lượng, chuỗi]
def _k(can, moc, san=None, tieng=(), mo=False, ket=None):
    return dict(can=can, moc=moc, san=san or {}, tieng=tieng, mo=mo, ket=ket)


KIEU = {
    # mở đầu
    "xe_giay": _k(["truoc", "logo", "tem", "so", "donVi", "anh", "sau"], ["xe", "logo", "so"], {"nam": "@.xe-0.98"}, mo=True),
    "keo_rem": _k(["de", "so", "donVi", "tem", "anh", "sau"], ["keo", "so", "them"], {"nam": "@.keo-0.42"}, [["dòng trên rèm hiện", "them", "pop-small-out", 0, .3]], mo=True),
    "lat_mo": _k(["de", "so", "donVi", "tem", "anh", "sau"], ["lat", "so", "them"], {}, [["dòng mặt sau hiện", "them", "pop-small-out", 0, .3]], mo=True),
    "dan_mo": _k(["de", "so", "donVi", "tem", "anh", "sau"], ["dan", "so", "them"], {}, [["dòng trên biển hiện", "them", "pop-small-out", 0, .3]], mo=True),
    # thân
    "ba_o": _k(["tieuDe", "o"], ["o"], {"t0": "@.t", "tieuDe": "@.t0+0.1"}, [["đồng tiền rơi vào ô", "o*+0.40", "money-coin-drop", 0, .95, "xu rơi"]]),
    "anh_the": _k(["anh", "nhan", "phu", "thanh"], ["nhan", "logo", "cat", "tra"], {}, [["mẩu bị cắt rời", "cat+0.12", "props-scissors", .15, 1.0]]),
    "bang_lat": _k(["anh", "nhan", "pct", "nguon", "tu", "den", "donVi", "nhanSo", "tru"], ["logo", "truoc", "so", "sau", "nguon", "nhan", "mo", "go"], {},
                   [["số phần trăm lăn vào", "so+0.1", "data-number-land", 0, .2]] + [[f"lật số {k + 1}", f"go+{.06 + k * .08:.2f}", "data-tick", 0, 1.25, "lật số"] for k in range(5)]),
    "hoa_don": _k(["anh", "dauDe", "dong", "may"], ["mo", "dong"], {}, [["mở máy in", "mo", "mechanical-ratchet-light", 0, .8, "in"], ["in dòng", "dong*", "mechanical-ratchet-light", 0, .8, "in"]]),
    "lich": _k(["tieuDe", "nhan"], ["dem", "chot", "tra"], {}, [["đồng tiền hiện ở ngày trả", "tra", "money-coin-drop", 0, .9]]),
    "giu_lai": _k(["chu", "ngan", "anh", "nhan"], ["giu", "anh", "nhan"], {"sap": "@.giu+0.38"}, [["ổ khoá sập", "sap", "mechanical-lock-light", 0, 1.7]]),
    "dong_tien": _k(["nut", "gan", "nhan", "tru"], ["leg", "node", "gan", "rut", "hut", "phi", "to", "logo2", "nhay", "bung", "nhan"],
                    {"den": ["@.to-0.25", "@.to-0.1", "@.het-0.08"]},
                    [["ô 2 nở ra", "node*", "foley-card-slide", .04, 1.1], ["nhãn trừ", "phi", "pop-small-out", 0, .25]]),
    "phieu": _k(["tieuDe", "dong", "muc2", "xem", "nut"], ["muc", "sang", "xem", "nut", "bam"]),
    "the_lat": _k(["anh", "hinh", "nhan", "truoc", "sau"], ["ro", "nhan", "the", "chu", "lat"]),
    "lech": _k(["anh", "tiLe", "thanh", "lech", "phong", "de", "tinh", "kq"], ["lech", "ro", "tinh", "kq", "de", "so", "a", "b"], {"dua": "@.kq+0.1"},
               [["ô phóng to nở ra", "lech", "transform-stretch", .04, .6], ["kết quả rõ nét", "ro+0.2", "data-number-land", 0, .3]]),
    "so_hai": _k(["nhan", "hai"], ["hai", "dau", "ten", "nhan", "dong"], {}, [["ô thứ hai nở ra", "hai", "foley-card-slide", .04, 1.0]]),
    # kiểu thêm cho kho đa dạng
    "soi_hoa_don": _k(["anh", "tieuDe", "dong", "thieu"], ["dong", "thieu"], {}, [["dòng hiện", "dong*", "pop-small-in", 0, .22, "dòng"], ["chỗ thiếu lộ ra", "thieu", "transform-stretch", .04, .6]]),
    "nhan_dan": _k(["anh", "nhan"], ["dan"], {}, []),
    "chong_anh": _k(["anhs"], ["anh"], {}, [["ảnh đặt xuống", "anh*", "foley-card-touch", 0, 1.0, "ảnh"]]),
    "cong_tac": _k(["hai", "ket"], ["hai", "gat", "ket"], {}, [["ô thứ hai nở ra", "hai", "foley-card-slide", .04, 1.0]]),
    "chia_xu": _k(["tieuDe", "pct", "tong", "tach"], ["pct", "tong", "tach"], {}, [["tờ tiền trải ra", "tong", "money-notes", 0, .7]]),
    "anh_so": _k(["anh", "so", "nhan"], ["so"], {}, [["con số lăn vào", "so+0.1", "data-number-land", 0, .3]]),
    "cong_don": _k(["anh", "tieuDe", "cot"], ["cot"], {}, [["cột tiền mọc", "cot*", "money-coin-stack", 0, .7, "cột"]]),
    "anh_lon": _k(["anh", "chu"], ["chu"], {}, [["chữ dán lên ảnh", "chu", "foley-card-touch", 0, .8]]),
    "doan_phim": _k(["doan"], []),
    # kết
    "ba_the_lat": _k(["o"], ["o"], {}, [["thẻ lật", "o*", "appear-flip-quick", 0, .8, "lật"]]),
    "nhom": _k(["anh", "ten", "nut", "link", "hoi", "tra"], ["nut", "link", "hoi", "tra", "nhay", "hop"], {},
               [["nút tham gia", "nut+0.06", "pop-small-out", 0, .25], ["gửi câu hỏi", "hoi", "notification-message-out-soft", .05, .42], ["cao thủ trả lời", "tra", "notification-message-in-soft", .05, .36]], ket="nhom"),
    "ghim_nhom": _k([], ["bam"], {"ghim": "@.t+0.2"}, [["bình luận được ghim", "ghim", "pop-small-out", 0, .3], ["bấm vào link nhóm", "bam", "click-button-medium", 0, .8]], ket="ghim_nhom"),
    "dien_thoai": _k(["anh", "ten", "nut", "link", "hoi", "tra"], ["nut", "link", "gui", "tra"], {},
                     [["nút tham gia", "nut+0.06", "pop-small-out", 0, .25], ["gửi câu hỏi", "gui", "notification-message-out-soft", .05, .42], ["cao thủ trả lời", "tra", "notification-message-in-soft", .05, .36]], ket="dien_thoai"),
    "binh_luan": _k(["anh", "ten", "nut", "link", "hoi", "tra"], ["nut", "link", "gui", "tra"], {}, [["nút tham gia", "nut+0.06", "pop-small-out", 0, .25], ["gửi câu hỏi", "gui", "notification-message-out-soft", .05, .42], ["cao thủ trả lời", "tra", "notification-message-in-soft", .05, .36]], ket="binh_luan"),
    "thiep_moi": _k(["ten", "nut", "link", "hoi", "tra"], ["nut", "link", "gui", "tra"], {"mo": "@.t+0.3"}, [["mở phong bì", "mo", "foley-paper-touch", 0, .8]] + [["nút tham gia", "nut+0.06", "pop-small-out", 0, .25], ["gửi câu hỏi", "gui", "notification-message-out-soft", .05, .42], ["cao thủ trả lời", "tra", "notification-message-in-soft", .05, .36]], ket="thiep_moi"),
}
MO_DAU = [k for k, v in KIEU.items() if v["mo"]]
KET = [k for k, v in KIEU.items() if v["ket"]]


# chỗ dễ dùng sai của từng thẻ (máy chấm hay bắt): hình có sẵn trong thẻ phải đúng ý câu đang nói
LUU_Y = {
    "anh_lon": f"ảnh thật phủ kín phần trên màn hình, cú đứng to đè góc ảnh, phụ đề cạnh cú. Không khai trò ở cảnh này; dáng xoè cánh (celebrate, moi_vao) thì cú tự nhỏ lại cho vừa góc. Dùng {TK['so_canh'][0]}–{TK['so_canh'][1]} cảnh mỗi tập, cho câu nói tới một vật hay một trang nhìn thấy được. "
               "chu ngắn, tối đa 2 dòng (\\n), đặt vào chỗ trống của ảnh bằng cho: tren_trai, tren_phai, duoi_trai (duoi_phai khi ben là trai). Ảnh màn hình thật: khai \"loai\": \"man_hinh\" ở mục anh, thẻ tự thành cửa sổ trình duyệt có tên trang (nguon để ghi tên khác). Phóng vào chỗ đang nói: soi {x, y, to} (% của ảnh) và mốc soi; khoanh: khung [x, y, rộng, cao] (%) và mốc khung. Tập khai ne_chu: ảnh chụp trang thì KHỎI khai soi, khung; máy tự đi tới và khoanh dòng trùng chữ với câu, muốn chỉ đích dòng thì nhin: [{luc, chu trên trang}]; chu đè chữ của trang thì máy dời hoặc bỏ",
    "ghim_nhom": "cảnh mời vào nhóm: bình luận có link được ghim và tên nhóm, máy tự cho cú chỉ đúng ô link; bam neo vào chữ mời bấm. Không khai trò ở cảnh này. Tên nhóm và link máy tự lấy ở config/kenh.json, đừng khai, đừng bịa. Khung kết phải khác 3 tập gần nhất: đổi dang (nguoc_nhin, hat_the, dan) hoặc ben (phai, trai); bỏ trống thì máy tự chọn biến thể chưa dùng",
    "ba_o": "luôn có đồng xu rơi vào từng ô: chỉ dùng khi câu nói tới tiền bị thu hoặc chia ra ba khoản",
    "giu_lai": "có đồng tiền bị khoá lại: chỉ dùng khi tiền bị giữ",
    "dong_tien": "đồng tiền chạy qua các chặng: chỉ dùng khi nói đường đi của tiền",
    "chia_xu": "các cọc tiền: chỉ dùng khi nói một phần trăm của số tiền",
    "cong_don": "cột cao đúng tỉ lệ số: chỉ dùng cho các số tiền so được với nhau",
    "bang_lat": "thẻ đã in sẵn chữ VÍ DỤ, đừng viết lại trong nhanSo",
    "hoa_don": "tối đa 5 dòng; mỗi dòng một mốc",
    "chong_anh": "ảnh sau đè mép ảnh trước: nhãn mọi ảnh trừ ảnh cuối phải ngắn (2 ảnh: tối đa khoảng 22 chữ cái, 3 ảnh: khoảng 14)",
    "the_lat": "truoc.chu và sau.chu: tối đa 2 dòng, xuống dòng bằng \\n, mỗi dòng khoảng 10 chữ cái",
    "dien_thoai": "câu hỏi hiện đúng mốc gui, kể cả khi gui sớm hơn link; đặt gui vào câu nêu câu hỏi",
    "binh_luan": "trước mốc link chỉ có ảnh (đầy thẻ) và câu hỏi; khung nhóm, nút và dòng link hiện từ mốc link nên nut không sớm hơn link; ảnh mờ đi khi bình luận hiện lên",
    "thiep_moi": "thẻ không có chỗ cho ảnh, đừng khai anh",
    "doan_phim": "khung chiếm cả vùng thẻ nên không khai muc, cú không lên thẻ này; xem mục đoạn phim ở dưới",
}


# ---------------------------------------------------------------- chuyển động có lực: cú va, ý chốt, cảnh nghiêm túc
VA_THE = {"nhan_dan": "dan", "dan_mo": "dan", "bang_lat": "go", "giu_lai": "sap", "keo_rem": "keo"}  # thẻ có sẵn cú va: "chot": true nâng cú va đó lên đủ mức
VA_RIENG = {"bang_lat": "go", "giu_lai": "sap", "phieu": "bam", "lech": "dua", "dong_tien": "bung", "the_lat": "lat", "lat_mo": "lat", "chia_xu": "tach"}  # thẻ tự vẽ phản ứng cho phần bị chạm; còn lại cả tấm thẻ lún
# chỗ đóng dấu theo thẻ: [tâm x, tâm y, bề ngang tối đa, số dòng tối đa, mốc phải qua trước], toạ độ gốc 1080x1920. Chỉ nhận thẻ có mảng ảnh trống, dấu không bao giờ đè số hay chữ
CHO_DAU = {"anh_so": (700, 690, 560, 1, "so"), "hoa_don": (236, 745, 350, 2, "mo"), "soi_hoa_don": (248, 745, 360, 2, "dong"), "bang_lat": (224, 745, 326, 2, "mo")}
DAU_CO = (84, 42)  # cỡ chữ trên dấu: to nhất, sàn
DAU_LE = 70  # viền và lề hai bên chữ trong dấu
DAU_TRUOC = (LUC["da_khung"] + LUC["lao_khung"]) / FPS + 0.3  # thẻ phải vào trước khung va ít nhất bấy nhiêu
YEN = LUC["yen_khung"] / FPS


def _tron_khung(t: float) -> float:
    return round(round(t * FPS) / FPS, 6)


def cao_dau(dong: int, co: float) -> int:
    """dòng cách nhau 1.34 cỡ chữ (dau.tsx): dấu nặng dòng trên không dính dấu mũ dòng dưới"""
    return round((1.12 + (dong - 1) * 1.34) * co) + (48 if dong == 1 else 72)


def dat_dau(c: dict, luc: float) -> dict:
    """con dấu của ý chốt: chỗ đóng theo kiểu thẻ, cỡ chữ đo bằng phông thật; không vừa thì báo lỗi chứ không ép méo chữ"""
    d, k = c["chot"], c["kieu"]
    if k not in CHO_DAU:
        raise LoiCanh(f"cảnh {c['id']} ({k}): thẻ này không có chỗ trống để đóng dấu; dùng \"chot\" có \"chu\" ở {', '.join(CHO_DAU)}, hoặc \"chot\": true ở {', '.join(VA_THE)}")
    if d.get("mau", "A") not in MAU_MUC:
        raise LoiCanh(f"cảnh {c['id']}: \"chot\".\"mau\" phải thuộc {', '.join(MAU_MUC)}")
    x, y, w, dong, sau = CHO_DAU[k]
    if not c.get("muc"):
        y -= 60 if k != "anh_so" else 40
    ds = d["chu"].split("\n")
    dai = max(rong_chu(z, 1) for z in ds)
    co = min(DAU_CO[0], int((w - DAU_LE) / max(dai, 0.1)))
    if len(ds) > dong or co < DAU_CO[1]:
        raise LoiCanh(f"cảnh {c['id']}: chữ trên dấu «{d['chu']}» không vừa chỗ trống của thẻ {k}: tối đa {dong} dòng, mỗi dòng khoảng {int(max(len(z) for z in ds) * co / DAU_CO[1])} chữ cái")
    moc = c["m"][sau]
    moc = (moc[0] if isinstance(moc, list) else moc) + (0.55 if k == "bang_lat" else 0.4)  # ảnh thu xong về mảng trống sau mốc này
    if luc < max(c["t"] + DAU_TRUOC, moc) - 0.001:
        raise LoiCanh(f"cảnh {c['id']}: đóng dấu lúc {luc:.2f} s quá sớm, sớm nhất {max(c['t'] + DAU_TRUOC, moc):.2f} s (thẻ và mốc \"{sau}\" phải hiện xong): neo \"luc\" vào từ đọc sau đó")
    if luc + YEN > c["het"] + 0.001:
        raise LoiCanh(f"cảnh {c['id']}: đóng dấu lúc {luc:.2f} s quá sát lúc đổi thẻ ({c['het']:.2f} s), phải còn ít nhất {YEN:.1f} s để hình đứng yên")
    return dict(chu=d["chu"], mau=d.get("mau", "A"), luc=luc, x=x, y=y, co=co, w=round(dai * co) + DAU_LE, h=cao_dau(len(ds), co))


def cu_va(canh: list, tro: list, M: "Moc") -> list[dict]:
    """mọi cú va lên thẻ, để máy vẽ cho vật bị chạm phản ứng đúng khung: trò của cú = nhẹ, ý chốt ("chot") = mạnh. Cảnh "nghiem" không có cú va nào.
    huong = hướng lực trên màn hình; rieng = thẻ tự vẽ phần bị chạm, không dời cả tấm. Gắn con dấu đã đặt chỗ vào c["chot"]"""
    o = []
    for e in tro:
        c = e["the"]
        if not e.get("va") or c.get("nghiem"):
            continue
        tien, xuong = e["va"]
        nga = (1 if (e.get("dx") or 0) > 0 else -1) if e["dong"] in ("gat", "day") and e.get("dx") else -1 if e.get("flip") else 1
        rieng = VA_RIENG.get(c["kieu"])
        o.append(dict(canh=c["id"], t=e["luc"], manh=False, huong=[tien * nga, xuong], rieng=bool(rieng) and abs(c["m"][rieng] - e["luc"]) < 0.25, tro=e["ten"]))
    for c in canh:
        d = c.get("chot")
        if not d:
            c.pop("chot", None)
            continue
        if c.get("nghiem"):
            raise LoiCanh(f"cảnh {c['id']}: khai cả \"chot\" lẫn \"nghiem\"; chuyện buồn, cảnh báo nghiêm túc thì không có cú va mạnh, bỏ một trong hai")
        if d is True or (isinstance(d, dict) and not d.get("chu")):
            if d is not True or c["kieu"] not in VA_THE:
                raise LoiCanh(f"cảnh {c['id']} ({c['kieu']}): \"chot\" phải là {{\"luc\": <mốc>, \"chu\": <chữ trên dấu>}}, hoặc true ở thẻ có sẵn cú va ({', '.join(VA_THE)})")
            t = c["m"][VA_THE[c["kieu"]]]
            cung = next((v for v in o if v["canh"] == c["id"] and abs(v["t"] - t) < 0.25), None)
            if cung:
                cung["manh"] = True
            else:
                o.append(dict(canh=c["id"], t=t, manh=True, huong=[0, 1], rieng=c["kieu"] in VA_RIENG))
            continue
        if not isinstance(d, dict) or d.get("luc") is None:
            raise LoiCanh(f"cảnh {c['id']}: \"chot\" thiếu \"luc\" (mốc neo vào từ khoá trong giọng)")
        c["chot"] = dat_dau(c, _tron_khung(M(d["luc"], c)))
        o.append(dict(canh=c["id"], t=c["chot"]["luc"], manh=True, huong=[0, 1], rieng=False, dau=True))
    return sorted(o, key=lambda v: v["t"])


def loi_va(k6: dict) -> list[str]:
    """tối đa 2 ý chốt mỗi video (không tính búa); quanh cú va mạnh chỉ một thứ động và hình yên một nhịp"""
    manh, loi = [v for v in k6.get("va", []) if v["manh"]], []
    if len(manh) > LUC["va_manh_toi_da"]:
        loi.append(f"{len(manh)} ý chốt (\"chot\") trong một video, tối đa {LUC['va_manh_toi_da']} (không tính cú gõ búa): giữ ý quan trọng nhất")
    canh = {c["id"]: c for c in k6["canh"]}
    for v in manh:
        for e in k6["tro"]:
            if e["ten"] != v.get("tro") and e["luc"] + e["truoc"] < v["t"] + YEN and e["luc"] + e["giu"] + e["ve"] > v["t"] - DAU_TRUOC:
                loi.append(f"trò {e['ten']} diễn cùng lúc với cú va mạnh ở cảnh {v['canh']} ({v['t']:.2f} s): mỗi lúc chỉ một thứ động mạnh, dời trò sang câu khác")
        for ten, x in canh[v["canh"]]["m"].items():
            if any(v["t"] + 0.04 < y < v["t"] + YEN for y in (x if isinstance(x, list) else [x])):
                loi.append(f"(nhắc) cảnh {v['canh']}: mốc {ten} hiện ngay sau cú va mạnh, nên để hình yên {YEN:.1f} s")
    return loi


# ---------------------------------------------------------------- cảnh tràn khung: hình phủ kín phần trên, cú to đè góc hình, phụ đề cạnh cú
TRAN_KHUNG = ("anh_lon", "ghim_nhom")
CHO_CHU = {"phai": ("tren_trai", "tren_phai", "duoi_trai"), "trai": ("tren_trai", "tren_phai", "duoi_phai")}  # chỗ còn lại là chỗ cú đứng
LINK_CHUNG, LOI_GHIM = "Link vào nhóm", "Nhóm hỏi đáp ở link này nhé"
DANG_GHIM = ("nguoc_nhin", *TK["ghim_dang"])
DOI_CU = 0.12  # giây trước câu đầu của cảnh: phụ đề đổi chỗ thì cú cũng đổi cỡ, cùng một khung


def tran_khung(c: dict, ep: dict) -> None:
    """chỗ của cú và phụ đề ở cảnh anh_lon, ghim_nhom; điền chữ chung khi cấu hình chưa có link hay lời ghim"""
    ghim, dang = c["kieu"] == "ghim_nhom", c.get("dang", "nguoc_nhin")
    ben = c.get("ben", "phai")
    if ben not in CHO_CHU:
        raise LoiCanh(f"cảnh {c['id']}: \"ben\" là phai hoặc trai (cú đứng bên nào)")
    if ghim and dang not in DANG_GHIM:
        raise LoiCanh(f"cảnh {c['id']} (ghim_nhom): \"dang\" là một trong {', '.join(DANG_GHIM)} (dáng tay với tới ô link)")
    rieng = TK["ghim_dang"].get(dang) if ghim else None
    cu, pd = rieng or TK["cu_ghim" if ghim else "cu"], TK["phu_de"]
    lat = ben == "trai"
    c["lon"] = dict(ben=ben, cx=1080 - cu["cx"] if lat else cu["cx"], cao=cu["cao"], x=1080 - pd["x"] - pd["w"] if lat else pd["x"], y=rieng["phu_de_y"] if rieng else pd["y"], w=pd["w"], co=pd["co"], **({"dang": dang, "chan": rieng["chan"]} if rieng else {}))
    if c["kieu"] == "anh_lon":
        c.setdefault("cho", "tren_phai" if lat else "tren_trai")
        if c["cho"] not in CHO_CHU[ben]:
            raise LoiCanh(f"cảnh {c['id']} (anh_lon): \"cho\" phải thuộc {', '.join(CHO_CHU[ben])} khi cú đứng bên {ben}")
        if len(c["chu"].split("\n")) > 2:
            raise LoiCanh(f"cảnh {c['id']} (anh_lon): chữ trên ảnh tối đa 2 dòng")
        for x in ("soi", "khung"):
            if c.get(x) and x not in c["m"]:
                raise LoiCanh(f"cảnh {c['id']} (anh_lon): khai \"{x}\" thì phải có mốc \"{x}\" trong \"m\"")
        if c.get("man_hinh"):
            c["anMuc"] = True
        return
    c["lienKet"] = c.get("lienKet") or kenh.nhom()["link"] or LINK_CHUNG
    c["ten"] = c.get("ten") or kenh.hai_dong()
    c.setdefault("loiGhim", LOI_GHIM)
    c["kenh"] = " ".join(w.capitalize() for w in ep.get("channelName", "Kiến thức Ecom").split())
    if len(c["ten"]) != 2:
        raise LoiCanh(f"cảnh {c['id']} (ghim_nhom): \"ten\" là tên nhóm viết thành 2 dòng")
    c["sheet"] = 430
    w, y = 520, rieng["o_y"] if rieng else 740
    c["o_link"] = dict(x=1080 - 48 - w if lat else 48, y=y, w=w, h=228, cham=[1080 - 532 if lat else 532, 948])  # cham = chỗ ngón tay cú chạm tới


MH_PHONG_SAU = 0.6  # giây sau lúc vào cảnh thì máy tự phóng vào đoạn đang nói
DAI_NGUON = (80, 134)  # dải đặc ghi nguồn ở đáy cửa sổ trang web: cao từ, tới (px); cao thêm vừa đủ để mép dưới của trang rơi vào khe giữa hai dòng chữ


def canh_trang(c: dict) -> None:
    """cảnh anh_lon chiếu trang web có kèm chỗ từng dòng chữ (scripts/dong_chu.py): tính sẵn đường máy quay để mép khung và khung tô không cắt ngang chữ,
    phóng thêm khi chữ của đoạn đang nói còn nhỏ. Ảnh của tập đã dựng không có file kèm: cảnh giữ y như trước"""
    from PIL import Image
    d = dong_chu.doc(PUB / c["anh"])
    if not d:
        return
    with Image.open(PUB / c["anh"]) as im:
        iw, ih = im.size
    fw, fh = 1080, TK["day_hinh"] - TK["man_hinh_tu"]
    k = max(fw / iw, fh / ih)
    dau = [k, (fw - iw * k) / 2, 0.0]
    if c.get("khung") and not c.get("soi"):  # ảnh cao hơn khung: dời vừa đủ cho chỗ khoanh nằm trong khung và không bị nhãn chữ đè
        q, nhan = c["khung"], 150 * len(str(c.get("chu") or "").split("\n")) + (70 if c.get("tem") else 0)
        duoi_chu = str(c.get("cho") or "tren_trai").startswith("duoi")
        lo, hi = (30 if duoi_chu else 84 + nhan), fh - DAI_NGUON[0] - 30 - (nhan if duoi_chu else 0)
        (_, y0, _, y1), _ = dong_chu.khit(d, iw, ih, [q[0] / 100 * iw, q[1] / 100 * ih, (q[0] + q[2]) / 100 * iw, (q[1] + q[3]) / 100 * ih], k)
        y0, y1 = y0 * k, y1 * k
        oy = hi - y1 if y1 > hi else max(0.0, lo - y0)
        dau[2] = min(0.0, max(fh - ih * k, oy))
    kq = next(((x, r) for x in range(*DAI_NGUON, 2) if (r := dong_chu.may_quay(d, iw, ih, fw, fh, dau, day=x)) and abs(r[0][2] - dau[2]) < 60), None)
    dai, (cam, troi) = kq if kq else (DAI_NGUON[0], (dau, dong_chu.TROI[-1]))
    duong, v = [[round(c["t"], 3), *cam]], d.get("vung")
    soi, m = c.get("soi"), c["m"].get("soi")
    if soi:
        to = soi.get("to", 1)
        gan = [k * to, fw / 2 - soi["x"] / 100 * iw * k * to, (fh - dai) / 2 - soi["y"] / 100 * ih * k * to]
    elif v and v[3] <= 0.6 and c["het"] - c["t"] > 2 and (dong_chu.co_chu(d, v, fw) or 99) < BS["chu"]["trang_doc_duoc_px_390"]:
        m = round(c["t"] + MH_PHONG_SAU, 3)
        to = max(1.0, min(1.6, 0.985 / v[2]))
        gan = [k * to, fw / 2 - (v[0] + v[2] / 2) * iw * k * to, (fh - dai) / 2 - (v[1] + v[3] / 2) * ih * k * to] if to > 1.04 else None
    else:
        gan = None
    if gan:
        k1 = gan[0]
        gan = [k1, min(0, max(fw - iw * k1, gan[1])), min(0, max(fh - ih * k1, gan[2]))]
        r = dong_chu.may_quay(d, iw, ih, fw, fh, gan, day=dai, rong_k=(0.92, 1.0))
        duong.append([m, *(r[0] if r else gan)])
        troi = min(troi, r[1] if r else dong_chu.TROI[-1])
    c.update(cam=duong, iw=iw, ih=ih, troi=troi, dai=dai)
    if c.get("khung"):
        q = c["khung"]
        k2 = duong[-1][1]
        (x0, y0, x1, y1), net = dong_chu.khit(d, iw, ih, [q[0] / 100 * iw, q[1] / 100 * ih, (q[0] + q[2]) / 100 * iw, (q[1] + q[3]) / 100 * ih], k2)
        _, _, ox, oy = duong[-1]
        x0, x1 = max(x0, (4 - ox) / k2), min(x1, (fw - 4 - ox) / k2)
        c["khungTrang"] = [round(z, 1) for z in (x0, y0, x1 - x0, y1 - y0)] + [net]


def canh_trang_theo_cau(c: dict, caps: list, khai: list | None = None, dau_cau: bool = False) -> None:
    """tập mới (canh.json "ne_chu"): trang giữ trọn bề ngang, không phóng nên thanh đầu trang và câu chữ không bị cắt; máy quay đi dọc trang tới dòng câu đang nói
    và khoanh dòng đó, câu đổi ý thì đổi chỗ (diem_nhin.py). Lâu không có gì mới thì máy quay đi tiếp xuống. Ảnh chưa chụp hoặc không kèm chữ: giữ cách cũ"""
    from PIL import Image

    import diem_nhin
    d = dong_chu.doc(PUB / c["anh"])
    if not d or not any(len(x) > 5 for x in d["dong"]):
        return canh_trang(c)
    with Image.open(PUB / c["anh"]) as im:
        iw, ih = im.size
    fw, fh, SN = 1080, TK["day_hinh"] - TK["man_hinh_tu"], BS["diem_nhin"]
    k = max(fw / iw, fh / ih)
    c.pop("soi", None)
    nhin = diem_nhin.theo_cau(d["dong"], caps, d.get("vung"), khai, dau_cau)
    if c.get("khung") and isinstance(c["m"].get("khung"), (int, float)):  # người viết tự khoanh một chỗ
        q = c["khung"]
        nhin = sorted([x for x in nhin if abs(x["t"] - c["m"]["khung"]) > 0.6] + [dict(t=c["m"]["khung"], hop=[q[0] / 100, q[1] / 100, (q[0] + q[2]) / 100, (q[1] + q[3]) / 100])], key=lambda x: x["t"])
    c.pop("khung", None)
    nhin = [x for i, x in enumerate(nhin) if i + 1 == len(nhin) or nhin[i + 1]["t"] - x["t"] > 0.5]
    ox, di = (fw - iw * k) / 2, SN["di_giay"]

    def thu(dai: int) -> tuple[int, list]:
        """đường máy quay khi dải ghi nguồn cao `dai`; kèm số chỗ đứng còn cắt ngang chữ"""
        hong, thap = 0, min(0.0, fh - dai - ih * k)
        dat = lambda oy: min(0.0, max(thap, oy))  # noqa: E731

        def cam(oy: float, vung: list | None = None) -> list:
            """chỗ đứng gần `oy` nhất mà mép khung rơi vào khe giữa hai dòng chữ"""
            nonlocal hong
            r = dong_chu.may_quay(d, iw, ih, fw, fh, [k, ox, dat(oy)], vung, day=dai) or (vung and dong_chu.may_quay(d, iw, ih, fw, fh, [k, ox, dat(oy)], day=dai))
            hong += not r
            return r[0] if r else [k, ox, round(dat(oy), 1)]
        toi = []  # (giây tới nơi, chỗ đứng)
        for x in nhin:
            y0, y1 = x["hop"][1] * ih, x["hop"][3] * ih
            toi.append((x["t"], cam(SN["cho_nhin"] * (fh - dai) - (y0 + y1) / 2 * k, [0, max(0, y0 - 14 / k), iw, min(ih, y1 + 14 / k)])))
        duong = [[round(c["t"], 3), *cam((toi[0][1][2] if toi else 0.0) + 0.3 * fh)]]
        for t, q in toi:
            if abs(q[2] - duong[-1][3]) > 24:
                duong.append([round(max(c["t"] + 0.25, t - di + 0.1), 3), *q])
        # đứng yên lâu (không khoanh mới, không đi) thì máy quay đi tiếp một đoạn ngắn; dòng đang khoanh vẫn nằm trong khung
        moc = sorted({c["t"], *(x[0] for x in duong), *(x["t"] for x in nhin), c["het"]})
        for a, b in zip(moc, moc[1:]):
            t = a + SN["yen_giay"]
            while b - t > 0.7:
                cu, giu = [x for x in duong if x[0] <= t][-1], [x for x in nhin if x["t"] <= t][-1:]
                tran = min(0.16 * fh, giu[0]["hop"][1] * ih * k + cu[3] - 30) if giu else 0.22 * fh
                q = cam(cu[3] - tran) if tran > 20 else cu[1:]
                if abs(q[2] - cu[3]) <= 12:  # sát đáy trang hoặc sát mép: nhích ngược lên
                    q = cam(cu[3] + min(0.16 * fh, (fh - dai - 30 - giu[0]["hop"][3] * ih * k - cu[3]) if giu else 1e9))
                if abs(q[2] - cu[3]) > 12:
                    duong.append([round(t, 3), *q])
                    duong.sort(key=lambda x: x[0])
                t += SN["yen_giay"]
        return hong, duong
    tot = None
    for dai in range(*DAI_NGUON, 6):
        r = (*thu(dai), dai)
        tot = r if tot is None or r[0] < tot[0] else tot
        if not tot[0]:
            break
    _, duong, dai = tot
    c.update(cam=duong, iw=iw, ih=ih, troi=dong_chu.TROI[-1], dai=dai, di=di)
    tam = lambda t: next(q for q in reversed(duong) if q[0] <= t + di + 0.05)[3]  # noqa: E731  chỗ đứng của máy quay khi đã tới nơi
    nhin = [x for x in nhin if x["hop"][1] * ih * k + tam(x["t"]) >= 0 and x["hop"][3] * ih * k + tam(x["t"]) <= fh - dai]  # dòng không đưa trọn vào khung được thì không khoanh
    if nhin:
        ds = []
        for x in nhin:
            h = x["hop"]
            (x0, y0, x1, y1), net = dong_chu.khit(d, iw, ih, [h[0] * iw, h[1] * ih, h[2] * iw, h[3] * ih], k)
            if dau_cau:  # khít theo đúng phần câu được nói, không nới ra hết hàng
                x0, x1 = max(x0, h[0] * iw - (dong_chu.HO + net) / k), min(x1, h[2] * iw + (dong_chu.HO + net) / k)
            x0, x1 = max(x0, 6 / k), min(x1, (fw - 6) / k)
            ds.append([round(max(x["t"], c["t"] + 0.3), 3), *(round(z, 1) for z in (x0, y0, x1 - x0, y1 - y0)), net])
        c["nhinTrang"] = ds


def nhan_ne_trang(c: dict) -> None:
    """tập mới: nhãn chữ to không đè chữ của trang ở bất kỳ chỗ máy quay nào; tự đổi góc, hết chỗ thì bỏ nhãn (phụ đề đã có lời)"""
    for cho in dict.fromkeys([c["cho"], *CHO_CHU[c["lon"]["ben"]]]):
        if not any(nhan_de_trang({**c, "cho": cho, "cam": [q]}) for q in c.get("cam") or [None]):
            c["cho"] = cho
            return
    c["boNhan"] = True


def phu_de_lon(cap: dict, dinh: list) -> tuple[int, int] | None:
    """(cỡ chữ, số dòng) của phụ đề đứng cạnh cú; None = tới cỡ sàn vẫn không vừa"""
    pd = TK["phu_de"]
    for co in range(pd["co"], pd["co_san"] - 1, -2):
        dong, nhom = dong_phu_de(cap, dinh, co, pd["w"], True)
        if dong <= pd["dong"] and nhom <= pd["w"]:
            return co, dong
    return None


def co_chu_duoi(anh: Path, khung: list, hop: tuple) -> bool:
    """phần ảnh trang web nằm dưới `hop` có chữ, hình hay không: đếm điểm khác hẳn màu nền của chính phần đó. khung, hop: [x0, y0, x1, y1] màn hình; ảnh phủ kín khung, cắt đều hai phía"""
    from PIL import Image
    x0, y0, x1, y1 = khung
    with Image.open(anh) as im:
        k = max((x1 - x0) / im.width, (y1 - y0) / im.height)
        lx, ly = (im.width * k - (x1 - x0)) / 2 - x0, (im.height * k - (y1 - y0)) / 2 - y0
        v = im.convert("L").crop([round(z / k) for z in (max(hop[0], x0) + lx, max(hop[1], y0) + ly, min(hop[2], x1) + lx, min(hop[3], y1) + ly)])
    if min(v.size) < 4:
        return False
    h = v.histogram()
    nen = max(range(256), key=h.__getitem__)
    return sum(n for i, n in enumerate(h) if abs(i - nen) > 60) / (v.width * v.height) > 0.012


def nhan_de_trang(c: dict) -> bool:
    """cảnh anh_lon chiếu trang web: băng chữ có nằm trên chữ của trang không (cùng cách đặt với Bang trong anh_lon.tsx)"""
    f = PUB / c["anh"]
    if not c.get("man_hinh") or not f.is_file() or c.get("boNhan"):
        return False
    tren, day = TK["man_hinh_tu"], TK["day_hinh"]
    doc, ngang = c["cho"].split("_")
    dong = c["chu"].split("\n")
    co = min([108, *(int(((520 if doc == "duoi" else 920) - 60) / max(.1, rong_chu(x, 1))) for x in dong)])
    w, h = max(rong_chu(x, co) for x in dong) + 70, len(dong) * co * 1.46 + 12 * (len(dong) - 1)
    y = day - (88 if c.get("nguon") else 44) - h if doc == "duoi" else (424 if c.get("muc") and not c.get("anMuc") else tren + 84)
    x = 1080 - 48 - w if ngang == "phai" else 48
    if c.get("tem"):  # thẻ tem đứng trên nhãn, cả khối cao thêm
        h += 74
        y -= 74 if doc == "duoi" else 0
        w = max(w, rong_chu(c["tem"], 38) + 60)
        x = 1080 - 48 - w if ngang == "phai" else 48
    if c.get("cam") and c["cam"][0]:
        y -= c["dai"] - DAI_NGUON[0] if doc == "duoi" else 0
        _, k, ox, oy = c["cam"][0]
        return any(ox + a * c["iw"] * k < x + w and ox + p * c["iw"] * k > x and tren + oy + b * c["ih"] * k < y + h and tren + oy + q * c["ih"] * k > y for a, b, p, q, *_ in dong_chu.doc(f)["dong"])
    return co_chu_duoi(f, [0, tren, 1080, day], (x, y, x + w, y + h))


def loi_tran_khung(k6: dict) -> list[str]:
    that = [c for c in k6["canh"] if c["kieu"] != "lap"]
    n, (it, nhieu), loi = sum(c["kieu"] == "anh_lon" for c in that), TK["so_canh"], []
    if not it <= n <= nhieu:
        loi.append(f"(nhắc) {n} cảnh ảnh lớn (anh_lon), nên có {it}–{nhieu} cảnh mỗi tập")
    for c in that:
        if not c.get("lon"):
            continue
        loi += [f"cảnh {c['id']} ({c['kieu']}): phụ đề câu {i} dài quá chỗ cạnh cú (tối đa {TK['phu_de']['dong']} dòng), dùng thẻ khác cho câu này" for i in c["cau"] if not phu_de_lon(k6["caps"][i - 1], k6["glue"])]
        if c["kieu"] == "anh_lon":
            if nhan_de_trang(c):
                loi.append(f"{'' if k6.get('neChu') else '(nhắc) '}cảnh {c['id']} (anh_lon): chữ «{c['chu']}» đè lên chữ của trang web: đổi \"cho\" sang chỗ trống, hoặc đổi \"den\" để đoạn cần đọc nằm phía trên và phía dưới trống")
            for x in c["chu"].split("\n"):
                rong = 432 if c["cho"].startswith("duoi") else 832
                if rong_chu(x, 54) > rong:
                    loi.append(f"cảnh {c['id']} (anh_lon): chữ «{x}» dài quá chỗ {c['cho']}, rút còn khoảng {int(len(x) * rong / rong_chu(x, 54))} chữ cái")
            if c.get("anMuc") and c.get("mucMoi"):
                loi.append(f"(nhắc) cảnh {c['id']}: ảnh màn hình không hiện thanh đề mục, nên mở mục mới bằng thẻ khác rồi mới tới ảnh này")
    return loi


@lru_cache(maxsize=64)
def _nua_ngang(src: str, w: float, fx: float, fig: float) -> tuple[float, float]:
    """phần thân cú bên trái và bên phải chân, tính theo chiều cao cú = 1 (đo trên ảnh thật, bỏ viền trong suốt)"""
    from PIL import Image
    with Image.open(PUB / f"{src}_closed.png") as im:
        a = im.convert("RGBA").getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        k = w / im.width
    return (fx - a[0] * k) / fig, (a[2] * k - fx) / fig


def vua_goc(ten: str, L: dict, kho: dict) -> tuple[int, int]:
    """(x, chiều cao) để cú đứng to ở góc mà cánh không ra ngoài màn và không chạm phụ đề cạnh đó"""
    z = kho.get(ten)
    if not z or not (PUB / f"{z['src']}_closed.png").exists():  # dáng mới chưa vẽ: chỗ khác báo thiếu
        return L["cx"], L["cao"]
    trai, phai = _nua_ngang(z["src"], z["w"], z["fx"], z["fig"])
    phu, mep = phai, trai  # đứng bên phải thì ảnh cú được lật, bên trái thì không: phía phụ đề luôn là nửa phải của ảnh gốc
    le = 22  # chừa chỗ cho cú đung đưa
    cho = 1080 - le - 12 - (TK["phu_de"]["x"] + TK["phu_de"]["w"])
    cao = min(L["cao"], int(cho / (phu + mep)))
    lui = min(L["cx"] if L["ben"] == "phai" else 1080 - L["cx"], 1080 - le - mep * cao)  # tính như đứng bên phải
    x = round(max(lui, 1080 - le - cho + phu * cao))
    return (x if L["ben"] == "phai" else 1080 - x), cao


def dang_tran_khung(dang: list, doan: list, kho: dict) -> list:
    """cú đứng chờ ở cảnh tràn khung: to hơn, về góc của cảnh. Đổi cỡ đúng lúc phụ đề đổi chỗ, không lệch khung nào"""
    for a, b, c in doan:
        L = c["lon"]
        truoc, trong, sau = [d for d in dang if d["t"] < a - 0.1], [d for d in dang if a - 0.1 <= d["t"] < b - 0.1], [d for d in dang if d["t"] >= b - 0.1]
        dau = trong.pop(0) if trong and trong[0]["t"] <= a + 0.1 else truoc[-1]
        ds = [{**dau, "t": a}, *(dict(d) for d in trong)]
        cuoi = ds[-1]
        if c["kieu"] == "ghim_nhom":  # một dáng chỉ tay từ đầu tới cuối cảnh
            ds = [{**dau, "t": a, "p": c.get("dang", "nguoc_nhin"), "bam": c["m"]["bam"], **({"chan": L["chan"]} if "chan" in L else {})}]
        for d in ds:
            d["x"], d["cao"] = (L["cx"], L["cao"]) if c["kieu"] == "ghim_nhom" else vua_goc(d["p"], L, kho)
            d["flip"] = L["ben"] == "phai"
        if sau and sau[0]["t"] <= b + 0.1:
            sau[0] = {**sau[0], "t": b}
        else:
            sau.insert(0, {**{k: v for k, v in cuoi.items() if k not in ("cao", "bam", "chan")}, "t": b})
        dang = truoc + ds + sau
    return dang


# ---------------------------------------------------------------- 10 giây đầu không để hình đứng yên
CO_ANH = ("anh_the", "bang_lat", "hoa_don", "the_lat", "lech", "soi_hoa_don", "nhan_dan", "chong_anh", "cong_tac", "anh_so", "cong_don", "anh_lon", "xe_giay", "keo_rem", "lat_mo", "dan_mo")  # thẻ luôn có ảnh trên màn


def doi_hinh(k6: dict) -> list[float]:
    """những lúc hình đổi thấy rõ trong ND["den_giay"] giây đầu: đổi cảnh, phần tử hiện, trò, dáng cú, búa"""
    B, o = k6["bua"], [0.0]
    o += [B["go"], B["ra"], B["ra"] + 0.3] if B.get("dau") else []
    for c in k6["canh"]:
        o += [c["t"], c["t"] + 0.36] + [t for x, v in c["m"].items() for t in (v if isinstance(v, list) else [v]) if x not in ("ro", "nhay") and c["t"] <= t < c["het"]]
    for e in k6["tro"]:
        o += [e["luc"] + e["truoc"], e["luc"], e["luc"] + e["giu"], e["luc"] + e["giu"] + e["ve"]]
    o += [d["t"] for a, d in zip(k6["dang"], k6["dang"][1:]) if d["p"] != a["p"]]
    return sorted({round(t, 3) for t in o if 0 <= t <= ND["den_giay"] + ND["dung_yen_toi_da"]} | {ND["den_giay"]})


def lo_dung_yen(k6: dict) -> list[tuple[float, float]]:
    """các đoạn hình đứng yên quá lâu trong 10 giây đầu, đã tính các nhịp máy thêm"""
    t = sorted({*doi_hinh(k6), *(x["t"] for x in k6.get("nhip", []))})
    return [(a, b) for a, b in zip(t, t[1:]) if a < ND["den_giay"] and b - a > ND["dung_yen_toi_da"] + 1e-6]


def nhip_dau(k6: dict) -> list[dict]:
    """chia đều các đoạn đứng yên bằng nhịp phóng: ảnh phóng nhẹ (chữ đứng nguyên), thẻ không có ảnh thì cả khối thẻ phóng rất nhẹ"""
    o = []
    for a, b in lo_dung_yen(k6):
        n = math.ceil((b - a) / (ND["dung_yen_toi_da"] - 0.1)) - 1
        for i in range(1, n + 1):
            t = _tron_khung(a + (b - a) * i / (n + 1))
            c = next((x for x in reversed(k6["canh"]) if x["t"] <= t), k6["canh"][0])
            sau = next((c["m"][x] for x in ("lat", "dan", "keo", "xe") if c is k6["canh"][0] and x in c["m"]), 1e9)  # mặt sau của thẻ mở đầu chỉ còn ảnh nhỏ
            o.append(dict(t=t, may=c["kieu"] not in CO_ANH or t > sau))
    return o


def bang_kieu() -> str:
    """bảng kiểu thẻ, trò, dáng, không khí nhạc cho người viết file cảnh (make_episode.py nhét vào lời nhắc)"""
    o = ["# BẢNG TRA KHUÔN v6 (máy sinh từ mã và kho)", "", "| Kiểu thẻ | Vai | Trường bắt buộc | Mốc khai trong \"m\" | Lưu ý |", "|---|---|---|---|---|"]
    for k, v in KIEU.items():
        o.append(f"| `{k}` | {'mở đầu' if v['mo'] else 'kết' if v['ket'] else 'thân'} | {', '.join(v['can'])} | {', '.join(v['moc'])} | {LUU_Y.get(k, '')} |")
    o += ["", "| Trò của cú | Cú làm gì | Hợp thẻ |", "|---|---|---|"]
    dang = {k: v for k, v in doc_kho("dang")["dang"].items() if not v.get("an")}
    o += [f"| `{k}` | {v['mo_ta']} | {', '.join(v['the'])} |" for k, v in doc_kho("tro")["tro"].items() if v["dang"] in dang]
    o += ["", "Ý chốt, tối đa " + str(LUC["va_manh_toi_da"]) + " cảnh mỗi video, không tính cú gõ búa (khai trong cảnh; không cần thì đừng khai):",
          "- `\"chot\": {\"luc\": \"8:phí\", \"chu\": \"PHÍ 15%\", \"mau\": \"A\"}`: con dấu đóng xuống đúng từ khoá. Thẻ nhận dấu: " + ", ".join(f"`{k}` ({v[3]} dòng, sau mốc `{v[4]}`)" for k, v in CHO_DAU.items()),
          "- `\"chot\": true`: nâng cú va có sẵn của thẻ lên đủ mức. Thẻ: " + ", ".join(f"`{k}` (mốc `{v}`)" for k, v in VA_THE.items()),
          "- `\"nghiem\": true`: cảnh buồn hoặc cảnh báo nghiêm túc, máy bỏ hết nảy, nhún, lún; không khai cùng `chot`"]
    o += ["", "Dáng có sẵn: " + "; ".join(f"`{k}` {v['mo_ta']}" for k, v in dang.items() if not k.startswith(("bua_", "dat_de")))]
    o += ["", doan_phim.huong_dan("thẻ `doan_phim`: {\"kieu\": \"doan_phim\", \"doan\": \"<tên>\", \"cau\": 4}")]
    o += ["", "Không khí nhạc: " + ", ".join(doc_kho("nhac")["khong_khi"]), "", "| Bài nhạc (\"nhac\": {\"bai\", \"doan\"}, bỏ trống thì máy chọn) | Không khí | Đoạn |", "|---|---|---|"]
    o += [f"| {b['file']} ({b['ten']}) | {b['khong_khi']} | " + "; ".join(f"{i}: {d['den'] - d['tu']:.0f} s, {d['mo_ta']}" for i, d in enumerate(b["doan"], 1)) + " |" for b in doc_kho("nhac")["bai"]]
    return "\n".join(o)


def dang_an(C: dict) -> list[str]:
    """dáng đã ẩn ("an" trong kho dáng, Sếp chốt 23/12/2026): file ảnh giữ nguyên, tập MỚI khuôn v6 không được dùng; tập đã viết trước đó vẫn dựng được"""
    kho, tro = doc_kho("dang")["dang"], doc_kho("tro")["tro"]
    dung = {d["p"] for d in C["dang"]} | {x for t in C["tro"] for x in (t.get("dang") or tro[t["ten"]].get("dang"), tro[t["ten"]].get("dang2")) if x}
    return [f"dáng {d} đã ẩn ở khuôn v6, chọn dáng (hoặc trò) khác trong bảng tra" for d in sorted(dung) if kho.get(d, {}).get("an")]


NUT_SAU_LINK = 0.3  # giây: khung nhóm nở xong rồi nút mới bật
KHONG_VE_ANH = ("thiep_moi",)  # thẻ không vẽ "anh": tập cũ còn khai thì bỏ, khỏi tìm và trả tiền cho ảnh không ai thấy
SO_MUC = {"hoa_don": ("dong", "dong"), "soi_hoa_don": ("dong", "dong"), "ba_o": ("o", "o"), "ba_the_lat": ("o", "o"), "chong_anh": ("anhs", "anh"), "cong_don": ("cot", "cot")}  # trường danh sách -> mốc: mỗi mục một mốc
HOA_DON_TOI_DA = 5


def bo_anh_thua(c: dict) -> dict:
    return {k: v for k, v in c.items() if k != "anh"} if c.get("kieu") in KHONG_VE_ANH else c


def soat_so_muc(c: dict) -> None:
    """thiếu mốc thì mục cuối mất lặng lẽ trên màn hình, nên bắt ngay ở đây"""
    if c["kieu"] not in SO_MUC:
        return
    ds, moc = SO_MUC[c["kieu"]]
    a, b = len(c[ds]), len(c["m"][moc]) if isinstance(c["m"][moc], list) else 1
    if a != b:
        raise LoiCanh(f"cảnh {c['id']} ({c['kieu']}): {a} mục trong \"{ds}\" nhưng {b} mốc trong \"m\".\"{moc}\", phải bằng nhau")
    if c["kieu"] == "hoa_don" and a > HOA_DON_TOI_DA:
        raise LoiCanh(f"cảnh {c['id']} (hoa_don): {a} dòng, tờ hoá đơn chỉ đủ chỗ cho {HOA_DON_TOI_DA} dòng")


# ---------------------------------------------------------------- chữ tràn khung: đo bằng phông thật, tràn mới thu nhỏ, thu tới sàn vẫn tràn thì báo lỗi
CO_SAN = 34


@lru_cache(maxsize=1)
def _phong():
    from PIL import ImageFont
    return ImageFont.truetype(str(PUB / "fonts" / "BeVietnamPro-Black.ttf"), 200)


def rong_chu(text: str, co: float, gian: float = 0) -> float:
    """bề rộng thật (px) của một dòng chữ đậm 900; gian = letterSpacing"""
    t = text.replace("*", "")
    return _phong().getlength(t) / 200 * co + gian * len(t)


def dinh_chu(text: str) -> float:
    """chữ cao bao nhiêu trên đường chân, tính theo cỡ chữ: số ~0,75; chữ hoa không dấu 0,74; chữ hoa hai dấu (Ế, Ỗ, Ẳ) tới 1,18"""
    return -_phong().getbbox(text.replace("*", ""), anchor="ls")[1] / 200


def be_ngang(t: str) -> float:
    """= ngang() trong khuon/kit.tsx: thẻ dùng số ước lượng này để chọn cỡ chữ ban đầu"""
    return sum(.28 if c == " " else .36 if c in "ijlI.,!:;'|" else .92 if c in "MWmw%≈@" else .745 if c != c.lower() else .62 for c in t)


def vua_co(base: float, text: str, w: float, san: float = 32) -> float:
    """= vuaCo() trong khuon6/nen.tsx"""
    return max(san, min(base, int(w / max(.6, be_ngang(text)))))


def _khe_chu(c: dict) -> list[tuple]:
    """các dòng chữ cần đo: (khoá trong c["co"], các mảnh cùng dòng [(chữ, cỡ, giãn)], bề rộng được phép, cỡ sàn)"""
    k, o = c["kieu"], []
    if k == "phieu":
        o = [("tieuDe", [(c["tieuDe"], 58, 0)], 880 - (410 if c.get("logo") else 92), CO_SAN),
             ("dong", [(c["dong"][0], 52, 0), (c["dong"][1], 60, 0)], 800, CO_SAN), ("muc2", [(c["muc2"][0], 58, 0), (c["muc2"][1], 52, 0)], 704, CO_SAN),
             ("xem", [(c["xem"], 54, 0)], 806, CO_SAN), ("nut", [(c["nut"], 60, 0)], 852, CO_SAN)]
    elif k == "anh_so":
        so, ds = vua_co(168, c["so"], 480, 80), c["nhan"].split("\n")
        o = [("so", [(c["so"], so, -5)], 560, 60), ("nhan", [(max(ds, key=lambda x: rong_chu(x, 1)), 52, 0)], 890 - min(560, rong_chu(c["so"], so, -5)), CO_SAN)]
        if c.get("tag"):
            o.append(("tag", [(c["tag"], 48, 0)], 852, CO_SAN))
    elif k in ("dan_mo", "lat_mo", "keo_rem"):
        so = _co_so(c)
        o = [("de", [(c["de"], vua_co(52, c["de"], 540 if k == "keo_rem" else 600, 36), 0)], 834 - rong_chu(c["tem"], 40), CO_SAN),
             ("donVi", [(c["donVi"], 100, 0)], 888 - rong_chu(c["so"], so, -7), 56)]
        if k == "dan_mo":
            o += [("sau0", [(c["sau"][0], vua_co(96, c["sau"][0], 640, 54), 0)], 672, 44), ("sau1", [(c["sau"][1], vua_co(138, c["sau"][1], 640, 70), 0)], 672, 50)]
    elif k == "the_lat":  # rộng 510 px bên phải ô biểu tượng, chừa 24 px
        tr, sa = c["truoc"]["chu"].split("\n"), c["sau"]["chu"].split("\n")
        dai = lambda ds: max(ds, key=lambda x: rong_chu(x, 1))  # noqa: E731
        o = [("truocDe", [(c["truoc"]["de"], 50, 0)], 486, CO_SAN), ("truoc", [(dai(tr), min(vua_co(98 if len(tr) == 1 else 74, x, 470, 54) for x in tr), -4)], 486, 44),
             ("sau", [(dai(sa), min(vua_co(88, x, 470, 50) for x in sa), -2)], 486, 44)]
    return o


def _co_so(c: dict) -> float:
    """cỡ chữ của "so" ở mặt trước thẻ mở đầu"""
    return vua_co(196 if c["kieu"] == "keo_rem" or re.search(r"\d", c["so"]) else 150, c["so"], 620, 90)


def cho_dau(c: dict, don_vi: float) -> dict:
    """mở đầu có dấu cao (chữ hoa Ế, Ỗ…) thì dấu đâm lên dòng trên. Số và chữ hoa không dấu không bị, nên không đổi gì.
    lenDong: dời dòng nhãn + "de" ở mặt trước lên bấy nhiêu px · xuongSo: hạ dòng "so" trong ô nhắc lại · tren, duoi: cỡ hai dòng "sau" (rèm, thẻ lật)"""
    so, o = _co_so(c), {}
    chan = max(0.8475 * so, don_vi)  # đường chân của hàng "so" + "donVi", tính từ mép trên hàng (AnhSoLon, mo_ket.tsx)
    x = math.ceil(8 - chan + max(dinh_chu(c["so"]) * so, dinh_chu(c["donVi"]) * don_vi))
    if x > 0:
        o["lenDong"] = x
    if c["kieu"] == "dan_mo":
        return o
    w = 850 if c["kieu"] == "keo_rem" else 984
    hai = f"{c['so']} {c['donVi']}"
    x = round((dinh_chu(hai) - 0.9175) * vua_co(96, hai, w - 400, 54))
    if x > 8:
        o["xuongSo"] = x
    for khoa, t, goc, tren in (("tren", c["sau"][0], vua_co(150, c["sau"][0], w - 90, 70), 103), ("duoi", c["sau"][1], vua_co(196, c["sau"][1], w - 140, 80), 110)):
        cao = dinh_chu(t) - 0.3675  # phần chữ nằm trên tâm dòng
        if cao * goc > tren:
            o[khoa] = int(tren / cao)
    return o


def _goc_anh(x: float, y: float, w: float, h: float, do: float) -> list[tuple]:
    """bốn góc của tấm ảnh in w×h đặt ở (x, y), xoay do độ quanh tâm"""
    r, cx, cy = math.radians(do), x + w / 2, y + h / 2
    return [(cx + a * math.cos(r) - b * math.sin(r), cy + a * math.sin(r) + b * math.cos(r)) for a, b in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def _mep_trai(da_giac: list[tuple], y0: float, y1: float) -> float | None:
    """x nhỏ nhất của phần đa giác lồi nằm trong dải y0..y1; None = không chạm dải"""
    xs = [x for x, y in da_giac if y0 <= y <= y1]
    for (a, b), (c, d) in zip(da_giac, da_giac[1:] + da_giac[:1]):
        xs += [a + (c - a) * (y - b) / (d - b) for y in (y0, y1) if min(b, d) < y < max(b, d)]
    return min(xs) if xs else None


NHAN_HO = 10  # px chừa giữa chữ và mép ảnh đè lên


def nhan_chong_anh(c: dict) -> tuple[dict, list[str]]:
    """chong_anh: nhãn mỗi ảnh phải nằm trọn trong phần KHÔNG bị ảnh sau che. Hình học = ChongAnh trong khuon6/the_moi.tsx.
    Vừa thì không đổi gì; bị che thì dời nhãn sang phần còn thấy, chưa đủ thì thu nhỏ; tới cỡ sàn vẫn mất chữ thì báo lỗi."""
    n, H = len(c["anhs"]), 600 if c.get("muc") else 760
    w = 318 if n > 2 else 466
    h = min(H - 60, 470 if n > 2 else w * 1.04)
    dat = [(78 + i * ((924 - w) / max(1, n - 1)), 26 + (i % 2) * (H - h - 52), (4.5 if i % 2 else -4) + (-3 if i == 2 else 0)) for i in range(n)]
    co, dx, loi = [], [], []
    for i, a in enumerate(c["anhs"]):
        goc = vua_co(46 if n > 2 else 54, a["nhan"], w - 60, CO_SAN)
        x, y, do = dat[i]
        r, cx, cy, giua = math.radians(-do), x + w / 2, y + h / 2, h - 62  # giua = tâm dòng nhãn, tính từ mép trên tấm ảnh
        trai, phai = 16.0, w - 16.0
        for q in dat[i + 1:]:  # đưa ảnh sau về hệ toạ độ của ảnh này
            g = [((u - cx) * math.cos(r) - (v - cy) * math.sin(r) + w / 2, (u - cx) * math.sin(r) + (v - cy) * math.cos(r) + h / 2) for u, v in _goc_anh(q[0], q[1], w, h, q[2])]
            m = _mep_trai(g, giua - 0.62 * goc, giua + 0.62 * goc)
            if m is not None:
                phai = min(phai, m - NHAN_HO)
        rong = rong_chu(a["nhan"], goc)
        if w / 2 + rong / 2 <= phai and rong <= phai - trai:
            co.append(goc), dx.append(0)
            continue
        moi = min(goc, int(goc * (phai - trai) / rong))
        if moi < CO_SAN:
            loi.append(f"cảnh {c['id']} (chong_anh): nhãn ảnh {i + 1} mất chữ, «{a['nhan']}» {'bị ảnh sau che' if i + 1 < n else 'tràn khung'}: rút ngắn còn khoảng {int(len(a['nhan']) * moi / CO_SAN)} chữ cái")
            moi = CO_SAN
        co.append(moi), dx.append(round((trai + phai) / 2 - w / 2, 1))
    return ({"anhs": co, "anhsDx": dx} if any(dx) else {}), loi


def khe_de_muc(muc: dict, so_cham: int) -> float:
    """bề rộng còn lại cho tên đề mục, bên trái dãy chấm tiến độ"""
    trai = 276 if muc.get("so") else 162
    if not muc.get("cham") or not so_cham:
        return 940 - trai - 12
    return 940 - (54 + 36 * (so_cham - 1)) - trai - (28 if so_cham > 3 else 12)


def khop_chu(c: dict, so_cham: int = 0) -> tuple[dict, float | None, list[str]]:
    """-> (cỡ chữ phải thay trên thẻ, cỡ chữ đề mục phải thay, lỗi). Chữ vừa chỗ thì không thay gì, thẻ giữ nguyên từng điểm ảnh."""
    co, co_muc, loi = {}, None, []

    def thu(ten, manh, w, san):
        r = sum(rong_chu(t, s, g) for t, s, g in manh)
        if r <= w:
            return None
        gian = sum(g * len(t.replace("*", "")) for t, _, g in manh)
        he = (w - gian) / (r - gian)
        moi = [int(s * he) for _, s, _ in manh]
        if min(moi) < san:
            loi.append(f"cảnh {c['id']} ({c['kieu']}): chữ {ten} tràn khung, «{' | '.join(t for t, _, _ in manh)}» quá dài: rút ngắn còn khoảng {int(sum(len(t) for t, _, _ in manh) * min(moi) / san)} chữ cái" + (", hoặc xuống dòng bằng \\n (tối đa 2 dòng)" if c["kieu"] == "the_lat" and ten in ("truoc", "sau") else ""))
            moi = [max(san, x) for x in moi]
        return moi if len(moi) > 1 else moi[0]

    for khoa, manh, w, san in _khe_chu(c):
        x = thu(khoa, manh, w, san)
        if x is not None:
            co[khoa] = x
    if c["kieu"] in ("dan_mo", "lat_mo", "keo_rem"):
        co.update(cho_dau(c, co["donVi"][0] if isinstance(co.get("donVi"), list) else co.get("donVi", 100)))
    if c["kieu"] == "the_lat":
        for ten in ("truoc", "sau"):
            if len(c[ten]["chu"].split("\n")) > 2:
                loi.append(f"cảnh {c['id']} (the_lat): chữ {ten} xuống hơn 2 dòng, thẻ chỉ đủ chỗ cho 2 dòng")
    if c["kieu"] == "chong_anh":
        nhan, mat = nhan_chong_anh(c)
        co.update(nhan)
        loi += mat
    if c.get("mucMoi") and c.get("muc"):
        m = c["muc"]
        co_muc = thu("đề mục", [(m["ten"], vua_co(56, m["ten"], 520 if m.get("so") else 640, 40), 0)], khe_de_muc(m, so_cham) - 12, CO_SAN)
    return co, co_muc, loi


def dem_cham(canh: list) -> int:
    return sum(1 for c in canh if c.get("mucMoi") and c["muc"].get("so"))


def bo_vi_du(x: str) -> str:
    """thẻ bang_lat đã in huy hiệu VÍ DỤ; người viết ghi thêm chữ đó thì màn hình đọc thành "VÍ DỤ VÍ DỤ bán" """
    y = re.sub(r"^\s*ví dụ\s*[:,]?\s*", "", x, flags=re.I)
    return y[:1].upper() + y[1:] if y and y != x else x


# ---------------------------------------------------------------- mở đầu: số chốt phải đứng yên đủ lâu
MO_CHOT = {"keo_rem": "them", "lat_mo": "them", "dan_mo": "them"}  # mốc hiện số / câu chốt của từng kiểu mở đầu
CHOT_NO = 0.2  # giây để số nở xong
CHOT_YEN = 1.2  # Sếp chê "phần tử hiện quá nhanh"


def chot_mo_dau(c: dict, sau: float) -> float:
    """số chốt của cảnh mở đầu đứng yên bao lâu trước khi biến mất. xe_giay: số nằm trên tờ giấy, mất lúc tờ giấy bị xé;
    nếu mặt sau cũng có số thì số đó phải đứng đủ tới khi thẻ sau trượt vào."""
    if c["kieu"] == "xe_giay":
        y = c["m"]["xe"] - c["m"]["so"] - CHOT_NO
        return round(min(y, sau - c["m"]["xe"] - CHOT_NO) if re.search(r"\d", " ".join(c.get("sau") or [])) else y, 2)
    return round(sau - c["m"][MO_CHOT[c["kieu"]]] - CHOT_NO, 2)


def cot_theo_ti_le(c: dict) -> dict:
    """cong_don: chiều cao cột tính từ SỐ (100 và 20 thì cao đúng 5:1), không khai tay. Cột không có số (vd "+ thêm") vẽ nét đứt.
    Cột cao nhất đứng đầu, các cột sau thấp -> ảnh nằm trên đầu các cột thấp; không thì ảnh đứng bên trái."""
    gt, dv = [], set()
    for b in c["cot"]:
        n = re.search(r"\d[\d.,]*", str(b["so"]))
        if n and b.get("gt") is None:
            dv.add("%" in b["so"])
        gt.append(float(b["gt"]) if b.get("gt") is not None else float(re.sub(r"[.,](?=\d{3}(\D|$))", "", n.group(0)).replace(",", ".").rstrip(".")) if n else None)
    if len(dv) > 1:
        raise LoiCanh(f"cảnh {c['id']} (cong_don): cột trộn số % với số thường, không so được chiều cao; khai \"gt\" cùng đơn vị cho từng cột")
    co = [g for g in gt if g]
    if not co:
        raise LoiCanh(f"cảnh {c['id']} (cong_don): không cột nào có số để vẽ chiều cao")
    n, day, cao = len(gt), 868, 310
    h = [round(cao * g / max(co), 1) if g else 0 for g in gt]
    tren = n > 1 and h[0] == cao and max(h[1:]) <= 0.36 * cao
    x0, W = (84, 912) if tren else (400, 596)
    w = (W - (n - 1) * 30) / n
    cot = [dict(x=round(x0 + i * (w + 30), 1), w=round(w, 1), h=h[i] or 44, ro=not gt[i]) for i in range(n)]
    dinh = day - max(k["h"] for k in cot[1:]) - 28 if tren else 0
    return dict(tren=tren, day=day, cot=cot, anh=[cot[1]["x"], 552, W + x0 - cot[1]["x"], dinh - 552] if tren else [76, 552, 296, 460])


def tim_canh(ep_json: Path) -> Path:
    return ep_json.parent / "canh.json"


NE_CHU = 4  # bản "ne_chu" của tập mới


def huong_an_toan(canh: list) -> None:
    """tập mới: máy chọn hướng đổi cảnh, người viết không phải lo. Cảnh cũ trượt lên thì chữ của nó đi qua 14 % đầu khung, trừ khi cả hai cảnh cùng có thanh đề mục
    (Khuon6.tsx cắt cảnh cũ ở mép dưới thanh đó). Còn lại trượt ngang, chữ giữ nguyên độ cao; xen trái phải cho khỏi lặp một kiểu"""
    co = lambda c: bool(c.get("muc")) and not c.get("anMuc")  # noqa: E731  = coMuc trong anh_lon.tsx
    for tr, c in zip(canh, canh[1:]):
        if c["huong"] == "U" and co(c) and co(tr) and not tr.get("lon"):
            continue
        c["huong"] = "R" if tr["huong"] == "L" else "L"


def dat_ne_chu(ep_json: Path, cu: int = 0) -> int:
    """tập Cú Diễn mới: máy ghi "ne_chu": 4 vào canh.json (true, 2, 3: các bản trước trong ngày 27/12/2026, tập đã khoá thì giữ; 3 = bản 2 kèm cổng tiêu đề lộ đáp án; 4 = bản 3 kèm đổi cảnh, thanh trình duyệt và bóng cú không phạm 14 % đầu, 18 % đáy) (cú né chữ của thẻ, nhãn né chữ của trang, máy quay theo câu). Tập đã khoá asset, đã có FINAL
    hoặc gõ búa cuối thì để nguyên, dựng lại y như trước. cu: trước lượt sửa đã có, người viết lỡ bỏ thì trả lại"""
    f = tim_canh(ep_json)
    try:
        ep, C = (json.loads(p.read_text(encoding="utf-8-sig")) for p in (ep_json, f))
    except (OSError, ValueError):
        return False
    co = int(C.get("ne_chu") or 0)
    if ep.get("khuon") != "v6" or co == (cu or NE_CHU):
        return co
    if not cu and ((ep_json.parent / "asset.lock.json").exists() or any((vh_paths.out_root() / str(ep.get("id"))).glob("*-FINAL*.mp4")) or bua_cuoi(ep, C)):
        return co
    moi = cu if cu > 1 else True if cu else NE_CHU
    f.write_text(json.dumps({"ne_chu": moi, **{k: v for k, v in C.items() if k != "ne_chu"}}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return int(moi)


def dat_bo_cuc(ep_json: Path, cu: str | None = None) -> str | None:
    """bố cục to là mặc định của tập Cú Diễn mới (Sếp chốt 27/12/2026): máy ghi thẳng "bo_cuc": "lon" vào canh.json. Không khai = bố cục cũ, nên tập
    đã khoá asset, tập đã có FINAL và tập gõ búa cuối để nguyên, dựng lại y như trước. cu: giá trị trước lượt sửa, người viết lỡ bỏ thì trả lại."""
    f = tim_canh(ep_json)
    try:
        ep, C = (json.loads(p.read_text(encoding="utf-8-sig")) for p in (ep_json, f))
    except (OSError, ValueError):
        return None  # chưa có hoặc hỏng JSON: --validate báo
    if ep.get("khuon") != "v6" or C.get("bo_cuc"):
        return C.get("bo_cuc")
    if not cu:
        da_xong = (ep_json.parent / "asset.lock.json").exists() or any((vh_paths.out_root() / str(ep.get("id"))).glob("*-FINAL*.mp4"))
        if da_xong or bua_cuoi(ep, C):
            return None
    C = {"bo_cuc": cu or "lon", **{k: v for k, v in C.items() if k != "bo_cuc"}}
    f.write_text(json.dumps(C, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return C["bo_cuc"]


# ---------------------------------------------------------------- soát canh.json không cần giọng
def bua_cuoi(ep: dict, C: dict | None = None) -> bool:
    """tập cũ: dữ liệu ghi búa ở cuối (một câu có "goBua", hoặc canh.json có "bua" kèm "cau"). Không ghi gì = búa mở màn, mặc định từ 24/12/2026"""
    return bool(((C or {}).get("bua") or {}).get("cau")) or any(p.get("goBua") for sg in ep.get("segments", []) for p in sg.get("phrases", []))


def anh_ngan(scene: dict, them: float = 0) -> tuple[dict, dict]:
    """ảnh hiện chưa đủ lâu trong scene.json: ({tên ảnh: số giây}, {ảnh: [từ, tới]}). them: chừa thêm khi mốc giọng còn là ước lượng. Cổng S4 và --validate dùng chung"""
    span: dict[str, list] = {}

    def di(o, b, t0):
        if isinstance(o, dict):
            t = o.get("t", t0)
            if isinstance(o.get("src"), str) and re.search(r"\.(jpe?g|png|webp|mp4)$", o["src"]) and "logo" not in o["src"]:
                s = span.setdefault(o["src"], [t, b["end"]])
                s[0], s[1] = min(s[0], t), max(s[1], o.get("het") or b["end"])
            for v in o.values():
                di(v, b, t)
        elif isinstance(o, list):
            for v in o:
                di(v, b, t0)
    for b in scene["beats"]:
        di(b["cards"], b, b["start"])
    phu = {x["src"] for b in scene["beats"] for c in b["cards"] for x in c.get("items") or [] if isinstance(x, dict) and x.get("phu")}  # v6: ảnh phụ hiện thêm giữa thẻ
    can = lambda k: BS["doan_phim"]["hien_toi_thieu_giay"] - 0.02 if k.endswith(".mp4") else BS["anh"]["hien_phu_toi_thieu_giay" if k in phu else "hien_toi_thieu_giay"] + them - 0.02  # noqa: E731
    return {Path(k).name: round(v[1] - v[0], 2) for k, v in span.items() if v[1] - v[0] < can(k)}, span


def _caps_gia(ep: dict, C: dict | None = None) -> list:
    """chưa có giọng: trải chữ đều 4,46 tiếng/s để soát mốc và thứ tự"""
    t, out = 0.18 if bua_cuoi(ep, C) or ep.get("khuon") == KHUON_THE_KE else BD["cau_1"], []
    for sg in ep["segments"]:
        for p in sg["phrases"]:
            if p.get("noi") and out:
                t -= 0.24  # cụm nối tiếp trong cùng câu: đọc liền
            ws, a = [], t
            for w in p["text"].split():
                ws.append({"w": w, "start": round(t, 3), "end": round(t + 0.224, 3)})
                t += 0.224
            out.append({"text": p["text"], "hl": p.get("hl") or [], "start": round(a, 3), "end": round(t, 3), "words": ws, **({"noi": True} if p.get("noi") else {})})
            t += 1.25 if p.get("goBua") else 0.24  # câu gõ búa có khoảng lặng cho nhát búa
        t += 0.3
    return out


COT_MOC = 0.42  # giây một cột tiền mọc xong (CongDon trong khuon6/the_moi.tsx)
CHO_BA_THE = {"khen": dict(x=940, y=962, H=185), "chan_lai": dict(x=945, y=962, H=185)}
HAT_MO = dict(loi="edgeR", flip=True, x=800, y=500, H=330, truoc=-0.5, giu=0.12, ve=0.3)
HINH_MUC = ("store", "wallet", "swap", "check", "cal", "chat", "doc", "user", "pct", "warn", "card", "globe")  # = POLY trong khuon6/Khuon6.tsx
MAU_MUC = ("A", "B", "G", "Y")


def _bua_cuoi(C: dict, caps: list, M: "Moc", n: int) -> dict:
    """tập cũ: bàn trượt lên ở câu tóm ý, đặt đế, lấy búa, giơ cao, gõ sau lời"""
    b0 = C["bua"]
    s = b0["cau"]
    if s >= n:
        raise LoiCanh("câu gõ búa phải đứng trước câu mời nhóm")
    B = dict(cau=s, s=M(f"S{s}"), ban=b0.get("ban", "lien"), ra=M(f"S{s + 1}") - 0.3)
    for x in ("dat", "lay", "nang", "gio"):
        B[x] = M(b0[x])
    B["dat"] = max(B["dat"], round(B["s"] + 0.35, 3))  # bàn trượt lên xong mới đặt đế; đặt sớm hơn thì đế trôi theo bàn qua vùng đáy
    tach = tach_cau_bua(caps[s - 1])
    if tach:  # phụ đề 2 dòng: vế đầu đọc xong thì nhường chỗ, búa chỉ giơ lên khi phụ đề còn 1 dòng
        B["tach"] = tach
        B["gio"] = max(B["gio"], round(tach["t"] + 0.12, 3))
    B["phu"] = phu_de_bua(caps[s - 1], C.get("dinh", []), tach)
    B["go"] = M(b0["go"]) if b0.get("go") else max(B["gio"] + 0.42, caps[s - 1]["end"] + 0.3)
    B["go"] = round(B["go"] * FPS) / FPS
    if not (B["dat"] < B["lay"] < B["nang"] < B["gio"] < B["go"] < B["ra"] - 0.25):
        raise LoiCanh(f"cảnh búa: các nhịp phải đi theo thứ tự đặt < lấy < nâng < giơ < gõ < rời bàn: { {k: round(v, 2) for k, v in B.items() if k not in ('ban', 'tach', 'phu')} }")
    return B


def _bua_dau(C: dict, caps: list) -> dict:
    """búa mở màn: giây 0 đã có bàn, đế, cú cầm búa; nhấc, giơ cao, gõ, bàn rút rồi mới đọc câu 1. Nhịp ở config/bang_so.json, cu.bua_dau"""
    B = dict(dau=True, cau=0, s=-3.0, dat=-2.0, lay=-1.4, nang=BD["nang"], gio=BD["gio"], go=round(BD["go"] * FPS) / FPS, ra=BD["ra"], ban=(C.get("bua") or {}).get("ban", "lien"))
    if caps[0]["start"] < B["ra"]:
        raise LoiCanh(f"giọng bắt đầu lúc {caps[0]['start']:.2f} s, chưa chừa chỗ cho búa mở màn (bàn rút lúc {B['ra']} s): chạy lại bước giọng")
    return B


def loi_vao_muon(dau: float) -> str:
    return f"búa mở màn: câu 1 bắt đầu lúc {dau:.2f} s, tối đa {BD['cau_1_toi_da']} s kể từ giây 0 (giọng đọc từ trước 26/12/2026 thì chạy lại bước giọng)"


def loi_bua_dau(k6: dict, mix: dict) -> list[str]:
    """luật Sếp chốt 24/12/2026, sửa 26/12/2026: đúng 1 phát ở đầu, gõ xong mới đọc, từ giây 0 tới câu 1 không quá 1 giây (bang_so.json)"""
    B, dau, loi = k6["bua"], k6["caps"][0]["start"], []
    if dau > BD["cau_1_toi_da"]:
        loi.append(loi_vao_muon(dau))
    if not 0 < B["nang"] < B["gio"] < B["go"] < B["ra"] < dau:
        loi.append("búa mở màn: phải nhấc, giơ, gõ, bàn rút rồi mới đọc câu 1")
    go = [c["hinh"] for c in mix["cues"] if c["sfx"] == f"{SFX}bua.wav"]
    if len(go) != 1:
        loi.append(f"tiếng búa vang {len(go)} lần, chỉ được đúng 1")
    if k6["tro"] and k6["tro"][0]["luc"] + k6["tro"][0]["truoc"] < B["ra"] + 0.1:
        loi.append(f"trò {k6['tro'][0]['ten']} bắt đầu khi cú chưa gõ búa xong")
    return loi


def lay_da(tro: list, B: dict) -> None:
    """cú lên sớm thêm "da" giây để kịp lấy đà; khung va ("luc") đứng nguyên. Vướng lúc thẻ vào, trò trước hay cú gõ búa mở màn thì bớt lại, nên canh.json cũ vẫn dựng được"""
    xong = B["ra"] + 0.1 if B.get("dau") else -9.0
    for e in tro:
        bot = max(0.0, min(e["da"], e["luc"] + e["truoc"] - xong, e["luc"] + e["toi"] + 0.05 - max(e["the"]["t"], -9.0)))
        e["truoc"], e["toi"] = round(e["truoc"] - bot, 3), round(e["toi"] - bot, 3)
        xong = e["luc"] + e["giu"] + e["ve"]


def _nhin_khai(c: dict, M: "Moc") -> list:
    """người viết tự chỉ dòng trên trang: "nhin": [{"luc": "4:chữ trong lời", "chu": "chữ trên trang"}]"""
    if not isinstance(c.get("nhin", []), list) or not all(isinstance(x, dict) and x.get("luc") and x.get("chu") for x in c.get("nhin", [])):
        raise LoiCanh(f"cảnh {c['id']}: \"nhin\" là danh sách {{\"luc\": \"4:chữ trong lời\", \"chu\": \"chữ có trên trang\"}}")
    return [dict(t=M(x["luc"], c), chu=x["chu"]) for x in c.get("nhin", [])]


SO_CHU = {"một": "1", "hai": "2", "ba": "3", "bốn": "4", "năm": "5", "sáu": "6", "bảy": "7", "tám": "8", "chín": "9", "mười": "10"}


def _tieng_so(x: str) -> list[str]:
    return [SO_CHU.get(z, z) for z in re.findall(r"\w+", unicodedata.normalize("NFC", x).lower())]


def _tieu_de(k6: dict) -> list[tuple]:
    """(cảnh, tiêu đề, giây hiện, giây tắt) của mọi tiêu đề trên hình, trừ cảnh mở màn (chữ chủ đề treo sẵn là cố ý)"""
    o = []
    for c in k6["canh"][1:]:
        if k6.get("khuon") == KHUON_THE_KE:
            o += [(c["id"], c[k] if isinstance(c[k], str) else " ".join(c[k]), c["t"], c["het"]) for k in ("tieu_de", "tren") if c.get(k)]
            continue
        if k6.get("khuon"):
            o += [(c["id"], " ".join([l["chu"]] if isinstance(l["chu"], str) else l["chu"]), l["tu"], l["den"]) for l in c.get("lop", []) if l["k"] == "bang"]
            continue
        if c.get("mucMoi"):
            o.append((c["id"], c["muc"].get("ten") or "", c["t"], c["het"]))
        o += [(c["id"], c[k], c["m"].get(k, c["t"]), c["het"]) for k in ("tieuDe", "dauDe") if isinstance(c.get(k), str) and not isinstance(c.get("m", {}).get(k), list)]
    return o


def loi_lo_dap_an(k6: dict) -> list[str]:
    """tiêu đề nói ra điều mà tới câu sau lời mới đọc: người xem biết đáp án trước khi nghe câu hỏi (lỗi chặn X11 của người chấm). So theo mốc từng từ của giọng.
    Chỉ bắt khi quá nửa số tiếng của tiêu đề là một cụm liền có trong lời, và lần đầu lời đọc cụm đó nằm ở câu sau, hoặc trễ quá BS["chu"]["tieu_de_som_toi_da_giay"].
    Tiêu đề là câu hỏi thì không tính"""
    from diem_nhin import BO
    ws, cau = [], 0
    for c in k6["caps"]:
        for w in c["words"]:
            ws += [(t, w["start"], cau, c["text"]) for t in _tieng_so(w["w"])]
        cau += bool(re.search(r"[.!?…][\"”»)]*$", c["text"].strip()))
    o, tran = [], BS["chu"]["tieu_de_som_toi_da_giay"]
    for canh, chu, tu, _ in _tieu_de(k6):
        t = _tieng_so(chu)
        if not t or chu.strip().endswith("?"):
            continue
        tu = max(0.0, tu)
        gap = next(((n, i) for n in range(len(t), max(1, len(t) // 2), -1) for a in range(len(t) - n + 1) if len({z for z in t[a:a + n] if z not in BO and not z.isdigit()}) > 1 for i in range(len(ws) - n + 1) if [z[0] for z in ws[i:i + n]] == t[a:a + n]), None)
        if not gap:
            continue
        n, i = gap  # lần đọc đầu tiên trong cả bài
        doc, dang = ws[i][1], max((z[2] for z in ws if z[1] <= tu + 0.7), default=0)  # cảnh vào trước câu của nó khoảng nửa giây
        som = doc - tu
        if som > tran or (ws[i][2] > dang and som > 0.3):
            cum = " ".join(z[0] for z in ws[i:i + n])
            o.append(f"cảnh {canh}: tiêu đề «{chu}» hiện lúc {tu:.1f} s nhưng lời tới {doc:.1f} s mới đọc «{cum}» (sớm {som:.1f} s): lộ đáp án. Đổi thành tiêu đề trung tính hoặc câu hỏi, "
                     f"hoặc cho tiêu đề đó vào ở cảnh của câu «{ws[i][3]}»")
    return o


def loi_trang_trong_the(C: dict) -> list[str]:
    """tập mới: ảnh chụp trang web chỉ dùng ở anh_lon; thẻ khác cắt ngang câu chữ của trang rồi để nhãn, số đè lên"""
    if not C.get("ne_chu"):
        return []
    trang, o = {k for k, v in (C.get("anh") or {}).items() if v.get("loai") == "man_hinh" and (v.get("web") or {}).get("page") and not v["web"].get("url")}, []
    for i, c in enumerate(C.get("canh") or [], 1):
        dung = sorted(t for t in trang if c.get("kieu") != "anh_lon" and json.dumps(t, ensure_ascii=False) in json.dumps(c, ensure_ascii=False))
        o += [f"cảnh {c.get('id', i)} ({c.get('kieu')}): ảnh chụp trang {Path(t).name} chỉ dùng ở thẻ \"anh_lon\" (hoặc quay thành đoạn phim); thẻ này cắt ngang chữ của trang và để nhãn đè lên" for t in dung]
    return o


def ghep(ep: dict, C: dict, caps: list, dang_ao: dict | None = None) -> tuple[dict, dict]:
    """-> (k6 props, mix). Ném LoiCanh kèm lý do dễ hiểu."""
    if R := _rieng(ep.get("khuon")):  # cùng họ, bộ dựng riêng
        return R.ghep(ep, C, caps, dang_ao)
    if C.get("bo_cuc") not in (None, "lon", "goc"):
        raise LoiCanh('"bo_cuc" chỉ nhận "lon" (bố cục to, mặc định của tập mới) hoặc "goc" (bố cục trước 27/12/2026)')
    lon, ne = C.get("bo_cuc") == "lon", int(C.get("ne_chu") or 0)
    kh = ngoai_le.khoang(ep)
    M, kho_tro, kho_dang = Moc(caps), doc_kho("tro")["tro"], doc_kho("dang")["dang"]
    kho_dang = {**{d: {"tip": v.get("tip", [0, 0]), "src": ""} for d, v in (dang_ao or {}).items()}, **kho_dang}  # dang_ao: dáng sẽ vẽ ở bước asset (chỉ để soát)
    n = len(caps)
    het = caps[-1]["end"]
    out, tieng, cu = [], [], None
    for i, c0 in enumerate(C["canh"]):
        c = dict(bo_anh_thua(c0))
        k = KIEU.get(c["kieu"])
        if not k:
            raise LoiCanh(f"cảnh {c.get('id')}: không có kiểu thẻ {c['kieu']!r}; có: {', '.join(KIEU)}")
        c.setdefault("id", f"c{i + 1}")
        thieu = [x for x in k["can"] if x not in c]
        if thieu:
            raise LoiCanh(f"cảnh {c['id']} ({c['kieu']}): thiếu {', '.join(thieu)}")
        if i == 0 and not k["mo"]:
            raise LoiCanh(f"cảnh đầu phải là một kiểu mở đầu: {', '.join(MO_DAU)}")
        cau = c["cau"] = c["cau"] if isinstance(c["cau"], list) else [c["cau"]]
        c["huong"] = c.get("huong") or ("U" if i % 2 else "L")
        moi = bool(c.get("muc")) and c.get("muc") != "nhu_truoc"
        if c.get("muc") == "nhu_truoc":
            c["muc"] = next(x["muc"] for x in reversed(out) if x.get("muc"))
        c["mucMoi"] = moi
        if moi and (c["muc"].get("hinh") not in HINH_MUC or c["muc"].get("mau") not in MAU_MUC):  # không bắt ở đây thì tới lúc render mới hỏng
            raise LoiCanh(f"cảnh {c.get('id')}: đề mục phải có \"hinh\" thuộc {', '.join(HINH_MUC)} và \"mau\" thuộc {', '.join(MAU_MUC)}; "
                          f"đang ghi {c['muc'].get('hinh')!r}, {c['muc'].get('mau')!r}")
        c["t"] = -1.0 if i == 0 else M(c["vao"]) if c.get("vao") else M(f"S{cau[0]}") - DOI_CU if c["kieu"] in TRAN_KHUNG else M(f"S{cau[0]}") - LEAD - (0.1 if moi and c["muc"].get("so") else 0)
        m0, c["m"] = {**k["san"], **c0.get("m", {})}, {}
        c["het"] = M(c["ra"]) if c.get("ra") else None
        out.append(c)
        M.canh[c["id"]] = c
        c["_m0"] = m0
    for i, c in enumerate(out):  # het = lúc cảnh sau vào (hoặc hết lời)
        c["_sau"] = out[i + 1]["t"] if i + 1 < len(out) else het
        if c["het"] is None:
            c["het"] = c["_sau"]
    for c in out:
        m0, cho = c.pop("_m0"), 0
        c.pop("_sau")
        need = [x for x in KIEU[c["kieu"]]["moc"] if x not in m0]
        if need:
            raise LoiCanh(f"cảnh {c['id']} ({c['kieu']}): thiếu mốc {', '.join(need)}")
        while m0 and cho < 12:  # mốc có thể trỏ sang nhau
            cho += 1
            for x in list(m0):
                try:
                    c["m"][x] = M(m0[x], c)
                    del m0[x]
                except LoiCanh as e:
                    if "chưa có mốc" not in str(e) or cho == 11:
                        raise LoiCanh(f"cảnh {c['id']}, mốc {x}: {e}") from None
        soat_so_muc(c)
        if c["kieu"] == "doan_phim":
            if c.get("muc"):
                raise LoiCanh(f"cảnh {c['id']} (doan_phim): khung phim chiếm cả vùng thẻ, bỏ \"muc\"")
            c["phim"] = doan_phim.dat(ep, C, c["doan"], M, c, c["t"], doan_phim.HOP_V6, BL["thu"] if lon else doan_phim.THU_V6)
            if lon:
                c["phim"]["y1"] = BL["tu_y"]
        if c["kieu"] == "cong_don":
            moc = c["m"]["cot"]
            c["bo"] = {**cot_theo_ti_le(c), "moc": list(moc) if isinstance(moc, list) else [moc]}  # lúc từng cột mọc; cú sắp đáp lên cột nào thì cột đó mọc sớm hơn
        if c["kieu"] == "anh_lon":
            khai = C.get("anh", {}).get(c["anh"]) or {}
            if c.pop("man_hinh", None) and khai.get("loai") != "man_hinh":
                raise LoiCanh(f"cảnh {c['id']} (anh_lon): ảnh màn hình khai một chỗ, ở mục \"anh\" của {c['anh']}: \"loai\": \"man_hinh\"")
            if khai.get("loai") == "man_hinh":
                c["man_hinh"] = True
                if not c.get("nguon") and (khai.get("web") or {}).get("page"):
                    c["nguon"] = re.sub(r"^www\.", "", urlsplit(khai["web"]["page"]).hostname or "")
        if c["kieu"] in TRAN_KHUNG:
            tran_khung(c, ep)
        if c["kieu"] == "anh_lon" and c.get("man_hinh"):
            if ne:
                canh_trang_theo_cau(c, [caps[j - 1] for j in c["cau"]], _nhin_khai(c, M), dau_cau=ne > 1)
                nhan_ne_trang(c)
            else:
                canh_trang(c)
        if ne and c["kieu"] == "doan_phim":
            doan_phim.nhin_theo_cau(c["phim"], [caps[j - 1] for j in c["cau"]], C["doan"][c["doan"]], c["het"], _nhin_khai(c, M), dau_cau=ne > 1)
        c.pop("nhin", None)
        c.pop("khong_co_man_hinh", None)  # chỉ để máy soát hình từng bước (asset_tap.loi_hinh_buoc)
        if c["kieu"] == "bang_lat":
            c["nhanSo"] = [bo_vi_du(x) for x in c["nhanSo"]]
    for c in out:
        co, co_muc, _ = khop_chu(c, dem_cham(out))  # chữ vẫn tràn ở cỡ sàn: soat() báo lỗi
        if co:
            c["co"] = co
        if co_muc:
            c["muc"] = {**c["muc"], "co": co_muc}
    for c in out:
        if c["kieu"] == "binh_luan":  # nút nằm trong khung nhóm, mà khung chỉ hiện từ mốc link: nút (và tiếng của nút) không được sớm hơn khung
            c["m"]["nut"] = max(c["m"]["nut"], round(c["m"]["link"] + NUT_SAU_LINK, 3))
    if ne > 3:
        huong_an_toan(out)
    mo = out[0]
    if MO_CHOT.get(mo["kieu"]) == "them" and len(out) > 1:  # số chốt hiện sớm hơn chữ đọc một chút để đứng yên đủ lâu, nhưng không trước khi rèm / thẻ / biển tới nơi
        mo["m"]["them"] = round(max(min(mo["m"]["them"], out[1]["t"] - CHOT_YEN - CHOT_NO), mo["m"][{"keo_rem": "keo", "lat_mo": "lat", "dan_mo": "dan"}[mo["kieu"]]] + 0.3), 3)
    # ---- trò
    tro = []
    for e0 in C["tro"]:
        if e0["ten"] not in kho_tro:
            raise LoiCanh(f"không có trò {e0['ten']!r} trong assets/kho/tro.json; có: {', '.join(kho_tro)}")
        e = {**kho_tro[e0["ten"]], **e0}
        e["luc"] = _tron_khung(M(e["luc"]))  # khung va: hình, tiếng và phản ứng của vật cùng một khung
        e["the"] = next((c for c in reversed(out) if c["t"] <= e["luc"] + e["toi"] + 0.05), out[0])
        if isinstance(e.get("di"), list):
            e["di"] = [[M(a), x, y] for a, x, y in e["di"]]
        if e["the"]["kieu"] == "cong_don" and e.get("dong") == "ngoi" and "x" not in e0:  # ngồi đúng lên đầu cột vừa mọc, thân nằm trước ảnh, số ở dưới chân cột nên không bị che
            bo_, mc = e["the"]["bo"], e["the"]["m"]["cot"]
            i = min(range(len(mc)), key=lambda j: abs(mc[j] - e["luc"]))
            k = bo_["cot"][i]
            e.update(x=round(k["x"] + k["w"] / 2), y=round(bo_["day"] - k["h"]), H=min(e0.get("H", 262), 262))
            bo_["moc"][i] = round(max(e["the"]["t"] + 0.1, min(mc[i], e["luc"] - COT_MOC)), 3)  # cột mọc xong rồi cú mới đáp lên; số dưới chân cột vẫn hiện đúng từ đang đọc
        if e["ten"] == "nhin_xa" and e["the"]["kieu"] == "nhan_dan" and "x" not in e0:  # đứng sát mép trái, không che nhãn vừa dán
            e.update(x=215, H=min(e["H"], 380))
        if e["ten"] == "khen" and e["the"]["kieu"] == "phieu" and "x" not in e0:  # cột số nằm bên phải phiếu: cú thò vào ở góc dưới, không che giá
            e.update(x=880, y=905, H=min(e["H"], 230))
        if e["ten"] == "khen" and e["the"]["kieu"] == "so_hai" and "x" not in e0:  # đứng ở góc trên bên phải ô thứ hai, cạnh biểu tượng, trên dòng tên
            e.update(x=940, y=547, H=min(e["H"], 230))
        if e["the"]["kieu"] == "ba_the_lat" and e["ten"] in CHO_BA_THE and "x" not in e0:  # đứng ở góc dưới thẻ thứ ba, dưới dòng chữ
            e.update(CHO_BA_THE[e["ten"]])
        if e["ten"] == "hat_the" and e["the"]["kieu"] == "lat_mo" and "x" not in e0:  # hất từ mép phải, trên mảng ảnh: không đứng đè hàng số lúc giọng đang đọc số, hất xong ra ngay
            e.update(HAT_MO)
        if e["ten"] == "keo_rem" and "x" not in e0:  # cú đu ở phía ngoài sợi dây: chữ trên rèm nằm trọn bên trái dây
            e.update(flip=True, H=min(e["H"], 255))
        sau = min((c["t"] for c in out if e["luc"] + e["toi"] < c["t"]), default=1e9)
        if e["luc"] + e["giu"] > sau >= e["luc"] + 0.5 - 0.5 / FPS:  # giọng thật đọc nhanh hơn dự tính: cú rời đi sớm hơn một chút để không vắt qua lúc đổi thẻ
            e["giu"] = int((sau - e["luc"]) * 1000) / 1000  # làm tròn xuống: không bao giờ vắt qua lúc đổi thẻ
        e["da"] = e.get("da", 0)
        for d in filter(None, (e["dang"], e.get("dang2"))):
            if d not in kho_dang:
                raise LoiCanh(f"trò {e['ten']}: chưa có dáng {d!r} trong kho dáng — tạo ở bước asset (scripts/asset_tap.py)")
        ts = e.pop("tieng", [])
        for f, lech, off, vol in ts:
            tieng.append(dict(n=f"trò {e['ten']}", hinh=e["luc"] + lech, sfx=f, off=off, vol=vol, chuoi=e.get("chuoi", "")))
        e.pop("mo_ta", None)
        tro.append(e)
    tro.sort(key=lambda e: e["luc"])
    # ---- búa SIGNATURE: mở màn (mặc định), hoặc ở cuối với tập cũ đã ghi như vậy
    if bua_cuoi(ep, C):
        if not (C.get("bua") or {}).get("cau"):
            raise LoiCanh("episode.json có câu \"goBua\" nhưng canh.json không ghi nhịp búa. Tập mới: bỏ \"goBua\", máy tự đặt búa mở màn ở đầu video")
        B = _bua_cuoi(C, caps, M, n)
        tieng += [dict(n="đặt đế gỗ xuống bàn", hinh=B["dat"], sfx="foley-wood-touch", off=0, vol=1.7, chuoi="")]
    else:
        B = _bua_dau(C, caps)
    lay_da(tro, B)
    va = cu_va(out, tro, M)
    tieng += [dict(n=f"{v['canh']}: đóng dấu", hinh=v["t"], sfx="sfx/stamp_1", off=0.005, vol=0.8, chuoi="") for v in va if v.get("dau")]
    tieng += [dict(n="GÕ BÚA", hinh=B["go"], sfx="bua", off=.001, vol=1.0, chuoi="")]
    # ---- dáng đứng ở dưới
    dang = [dict(t=-9.0, p=C["dang"][0]["p"], x=C["dang"][0].get("x", 640), flip=C["dang"][0].get("flip"))]
    dau_muc = {c["cau"][0] for c in out if c["mucMoi"] and c["muc"].get("so")}
    for d in C["dang"][1:]:
        t = M(d["t"]) if d.get("t") is not None else M(f"S{d['cau']}") - (0.14 if d["cau"] in dau_muc else 0.08)
        dang.append(dict(t=t, p=d["p"], x=d.get("x", 430), flip=d.get("flip")))
    doan = []
    for i, c in enumerate(out):
        if c.get("lon"):
            sau = out[i + 1]["cau"][0] if i + 1 < len(out) else None
            doan.append((round(caps[c["cau"][0] - 1]["start"] - DOI_CU, 3), round(caps[sau - 1]["start"] - DOI_CU if sau else het + 0.27, 3), c))
            co = [x[0] for x in (phu_de_lon(caps[j - 1], C.get("dinh", [])) for j in c["cau"]) if x]
            c["lon"]["co"] = min(co, default=TK["phu_de"]["co_san"])
    dang = dang_tran_khung(dang, doan, kho_dang)
    dung = {d["p"] for d in dang} | {e["dang"] for e in tro} | {e["dang2"] for e in tro if e.get("dang2")} | {"nguoc_nhin", "dat_de", "bua_ha", "bua_nghi", "bua_giua", "bua_cao", "bua_xuong", "bua_go"}
    la = sorted(x for x in dung if x not in kho_dang)
    if la:
        raise LoiCanh(f"chưa có dáng trong kho: {', '.join(la)}")
    # ---- khung lặp cuối + tiếng của thẻ
    loop = het + 0.27
    out.append(dict(id="loop", kieu="lap", t=loop, het=loop + 1, huong="L", m={}, cau=[]))
    dur = round((loop + C.get("duoi", 0.443)) * FPS) / FPS
    for c in out:
        for ten, moc, f, off, vol, *ch in KIEU.get(c["kieu"], {}).get("tieng", []):
            a, _, l = moc.partition("+")
            l = float(l or 0)
            v = c["bo"]["moc"] if c["kieu"] == "cong_don" and a == "cot*" else c["m"][a.rstrip("*")]
            for q, t in enumerate(v if isinstance(v, list) else [v]):
                tieng.append(dict(n=f"{c['id']}: {ten}{f' {q + 1}' if isinstance(v, list) else ''}", hinh=t + l, sfx=f, off=off, vol=vol, chuoi=ch[0] if ch else ""))
    truoc = None
    for c in out:  # biểu tượng đề mục hoá hình
        if c.get("mucMoi"):
            if truoc is not None and c["muc"].get("so"):
                tieng.append(dict(n=f"đề mục {c['muc']['so']}", hinh=c["t"] + .35, sfx="transform-morph", off=.39, vol=.5, chuoi=""))
            truoc = c
    tieng.append(dict(n="tấm mở đầu trượt vào lại", hinh=loop + .22, sfx="swish-soft", off=.07, vol=.4, chuoi=""))
    for t in C.get("tieng_them", []):
        tieng.append(dict(n=t["n"], hinh=M(t["luc"]), sfx=t["sfx"], off=t.get("off", 0), vol=t.get("vol", .6), chuoi=t.get("chuoi", "")))
    bo = set(C.get("tieng_bo", []))
    tieng = sorted((t for t in tieng if t["n"] not in bo), key=lambda z: z["hinh"])
    for t in tieng:
        t["hinh"] = round(t["hinh"], 3)
        t["t"] = round(max(0, t["hinh"] - t["off"]), 3)
        t["sfx"] = f"{'' if '/' in t['sfx'] else SFX}{t['sfx']}.wav"
        if not (PUB / t["sfx"]).exists():
            raise LoiCanh(f"không có tiếng {t['sfx']}")
    lang = [[round(M(a), 3), round(M(b), 3)] for a, b in C.get("lang_nhac", [])] + [[0.0 if B.get("dau") else round(B["gio"] - .02, 3), round(B["ra"] + .22, 3)]]
    k6 = dict(caps=[{k: c[k] for k in ("text", "hl", "start", "end", "noi") if k in c} | {"words": [{k: w[k] for k in ("w", "start", "end")} for w in c["words"]]} for c in caps],
              dur=dur, canh=out, tro=tro, dang=dang, bua=B, het=het, nenLoop=dur, glue=C.get("dinh", []), cu={p: kho_dang[p] for p in sorted(dung)}, va=va)
    if ne:
        k6["neChu"] = True
        if ne > 3:
            k6["anToan"] = True
        try:
            ne_chu.dat(k6, goc=ne > 1)
        except (ne_chu.LoiDo, OSError, subprocess.TimeoutExpired) as e:
            raise LoiCongCu(f"chưa đo được chữ trên thẻ để cú né: {e}") from None
    if lon:
        if not B.get("dau"):
            raise LoiCanh('"bo_cuc": "lon" chỉ dùng cho tập gõ búa mở màn')
        k6["boCuc"] = "lon"
    if C.get("nhip_dau"):
        k6["nhip"] = nhip_dau(k6)
    if kh.khai:
        k6["dai"] = list(kh.dai)
    mix = dict(dur=dur, music_cut=lang, speech_end=het, cues=tieng, hit=B["go"])
    if B.get("dau"):
        mix["bua_dau"] = True
    return k6, mix


def tach_cau_bua(cap: dict, mot_dong: int = 42) -> dict | None:
    """câu gõ búa dài quá 1 dòng thì đầu búa giơ cao chạm dòng phụ đề thứ hai: tách làm 2 vế gần bằng nhau, trả về từ mở đầu vế sau"""
    ws = cap["text"].split(" ")
    if len(cap["text"]) <= mot_dong or len(ws) < 4 or len(ws) != len(cap["words"]):
        return None
    thap, moc, khoa = cap["text"].lower(), [], set()
    for i in range(len(ws)):
        moc.append(len(" ".join(ws[:i])) + (1 if i else 0))
    for g in cap.get("hl") or []:  # không cắt giữa từ khoá
        p = thap.find(g.lower())
        if p >= 0:
            khoa |= {i for i, a in enumerate(moc) if p < a < p + len(g)}
    chon = [i for i in range(2, len(ws) - 1) if i not in khoa] or list(range(2, len(ws) - 1))
    # vế sau phải vừa 1 dòng; ưu tiên cắt sau dấu câu, rồi tới hai vế cân nhau
    k = min(chon, key=lambda i: (len(" ".join(ws[i:])) > mot_dong, ws[i - 1][-1] not in ",;:.?!", abs(2 * moc[i] - len(cap["text"]))))
    return dict(tu=k, t=round(cap["words"][k]["start"] - 0.06, 3), chu=" ".join(ws[k:]))


CO_PHU_DE, RONG_PHU_DE = 48, 972  # = F.cap (khuon6/nen.tsx) và bề ngang khối phụ đề (Caption trong Khuon6.tsx)
GIUA_PHU_DE, CAO_DONG = 1028, CO_PHU_DE * 1.26  # tâm khối phụ đề, bề cao một dòng
DAY_CHU_BUA = 1045  # búa giơ cao: đáy dòng cuối phải dừng ở đây (viền chữ dày thêm ~8 px, đầu búa ở y 1060)
THE_TREN, THE_DUOI, HO_THE = 269, 953, 8  # mép trên, mép dưới khối đề mục + thẻ; khe tối thiểu tới dòng phụ đề đầu
THE_LON_DUOI = round(BL["tu_y"] + (THE_DUOI - THE_TREN) / 0.9 * BL["thu"])  # mép dưới khối thẻ ở bố cục lớn
DONG_BUA_TOI_DA = 3


def dong_phu_de(cap: dict, dinh: list, co: float = CO_PHU_DE, rong: float = RONG_PHU_DE, ca_nhom: bool = False):
    """phụ đề này xuống mấy dòng trên màn hình: cùng cách gộp cụm dính (không cắt giữa từ khoá) như Caption trong Khuon6.tsx.
    ca_nhom: trả thêm bề ngang của cụm dính dài nhất"""
    text, thap = cap["text"], cap["text"].lower()
    cum = [(m.start(), m.end()) for g in [*dinh, *(cap.get("hl") or [])] for m in re.finditer(re.escape(g.lower()), thap)]
    ws, dong, x, nhom, p, dai = text.split(" "), 1, 0.0, 0.0, 0, 0.0
    for j, k in enumerate(ws):
        het = p + len(k)
        nhom += rong_chu(k, co, -0.3) + (0.27 * co if j < len(ws) - 1 else 0)
        p = het + 1
        if any(a < het < b for a, b in cum):
            continue
        dai = max(dai, nhom - 0.27 * co if j < len(ws) - 1 else nhom)
        if x and x + nhom > rong:
            dong, x = dong + 1, 0.0
        x, nhom = x + nhom, 0.0
    return (dong, dai) if ca_nhom else dong


def phu_de_bua(cap: dict, dinh: list, tach: dict | None = None) -> dict:
    """cảnh gõ búa giữ nguyên cú, búa, bàn, nhịp; chỉ phụ đề dời lên cho đầu búa giơ cao không chạm chữ, thiếu chỗ thì thu thẻ vừa đủ.
    -> {dong, nang: [trước, sau khi tách vế] (không tách thì hai số như nhau), the: tỉ lệ thu thẻ (chỉ có khi cần)}"""
    d1 = dong_phu_de(cap, dinh)
    d2 = dong_phu_de({**cap, "text": tach["chu"]}, dinh) if tach else d1
    n2 = max(0, math.ceil(GIUA_PHU_DE + d2 * CAO_DONG / 2 - DAY_CHU_BUA))
    n1 = min(n2, 14) if d1 > 2 else n2  # 3 dòng chỉ có lúc búa chưa giơ: dời nhiều thì chạm thẻ
    day = min(GIUA_PHU_DE - d * CAO_DONG / 2 - n for d, n in ((d1, n1), (d2, n2))) - HO_THE
    return dict(dong=[d1, d2], nang=[n1, n2], **({"the": round((day - THE_TREN) / (THE_DUOI - THE_TREN), 4)} if day < THE_DUOI else {}))


# ---------------------------------------------------------------- luật của khuôn
def soat(k6: dict, mix: dict) -> list[str]:
    """luật Sếp chốt 22/12/2026 cho cú và nhịp: mỗi dòng = 1 lỗi"""
    if R := _rieng(k6.get("khuon")):
        return R.soat(k6, mix)
    loi, tro, caps = [], k6["tro"], k6["caps"]
    cau = lambda t: max((i for i, c in enumerate(caps, 1) if c["start"] - 0.3 <= t), default=1)
    ds = [("gõ búa", -1)] * bool(k6["bua"].get("dau")) + [(e["ten"], cau(e["luc"])) for e in tro] + [("gõ búa", k6["bua"]["cau"])] * (not k6["bua"].get("dau"))
    if not 6 <= len(ds) <= 8:
        loi.append(f"cú lên thẻ {len(ds)} lần (kể cả gõ búa), phải 6–8")
    lap = {t for t, _ in ds if sum(x == t for x, _ in ds) > 1}
    if lap:
        loi.append(f"trò lặp trong một tập: {', '.join(sorted(lap))}")
    for (a, i), (b, j) in zip(ds, ds[1:]):
        if j - i < 2:
            loi.append(f"hai trò ở hai câu liền nhau: {a} (câu {i}) và {b} (câu {j})")
    for a, b in zip(tro, tro[1:]):
        if a["luc"] + a["giu"] + a["ve"] > b["luc"] + b["truoc"]:
            loi.append(f"trò {b['ten']} bắt đầu khi {a['ten']} chưa về chỗ")
    that = [c for c in k6["canh"] if c["kieu"] != "lap"]
    for c in that:
        loi += khop_chu(c, dem_cham(that))[2]
        loi += doan_phim.soat(c["phim"], c["id"], c["het"], THE_LON_DUOI if k6.get("boCuc") else THE_DUOI) if c["kieu"] == "doan_phim" else []
    if that[0]["kieu"] in (*MO_CHOT, "xe_giay") and len(that) > 1:
        y = chot_mo_dau(that[0], that[1]["t"])
        if y < CHOT_YEN - 0.01:
            loi.append(f"số chốt của câu mở đầu chỉ đứng yên {y:.2f} s, phải ít nhất {CHOT_YEN} s: cho hiện sớm hơn, hoặc cho cảnh sau vào muộn hơn (\"vao\")")
    loi += loi_va(k6) + loi_tran_khung(k6) + ne_chu.loi(k6)
    dy = lo_dung_yen(k6)
    if dy:
        loi.append(f"(nhắc) 10 giây đầu có {len(dy)} đoạn hình đứng yên quá {ND['dung_yen_toi_da']:g} s: " + ", ".join(f"{a:.1f}–{b:.1f} s" for a, b in dy) + "; khai \"nhip_dau\": true trong canh.json để máy tự thêm nhịp")
    loi += loi_bua_dau(k6, mix) if k6["bua"].get("dau") else []
    d1, d2 = k6["bua"].get("phu", {}).get("dong", (0, 0))
    if d1 > DONG_BUA_TOI_DA or d2 > 2:
        loi.append(f"phụ đề câu gõ búa dài {d1} dòng, lúc búa giơ còn {d2} dòng (tối đa {DONG_BUA_TOI_DA} và 2): rút ngắn câu {k6['bua']['cau']}")
    vao = max(0.0, caps[0]["start"] - 0.18) if k6["bua"].get("dau") else 0.0  # búa mở màn: 3 giây tính từ lúc bắt đầu đọc
    if tro and tro[0]["luc"] - vao > 3.0:
        loi.append(f"cú phá thẻ lúc {tro[0]['luc'] - vao:.1f} s, phải trong 3 s đầu")
    for e in tro:
        hop = e.get("the_hop") or doc_kho("tro")["tro"][e["ten"]]["the"]
        if e["the"]["kieu"] not in hop:
            loi.append(f"trò {e['ten']} không hợp thẻ {e['the']['kieu']} (hợp: {', '.join(hop)})")
        if len([c for c in k6["canh"] if e["luc"] + e["toi"] < c["t"] < e["luc"] + e["giu"]]):
            loi.append(f"trò {e['ten']}: thẻ đổi trong lúc cú đang làm")
    g = [c for c in mix["cues"]]
    for p, q in zip(g, g[1:]):
        if not (p["chuoi"] and p["chuoi"] == q["chuoi"]) and q["hinh"] - p["hinh"] < 0.4:
            loi.append(f"(nhắc) hai tiếng sát nhau {q['hinh'] - p['hinh']:.2f} s: {p['n']} | {q['n']}")
    return loi + ngoai_le.soat_dai(k6)

# ---------------------------------------------------------------- bản đồ cảnh cho máy kiểm + dấu vân tay
_ANH = re.compile(r"\.(jpe?g|png|webp|svg)$", re.I)


def _nhat(o, t: float, anh: list, chu: list):
    """gom ảnh (kèm lúc hiện) và chữ vẽ trên thẻ"""
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in ("m", "id", "kieu", "huong", "hinh", "mau", "pos", "fl", "nen", "tagMau", "cau", "mucMoi", "ky", "t", "het", "vao", "ra", "bo", "gt", "co", "luc", "nghiem", "cho", "ben", "lon", "o_link", "kenh", "doan", "phim"):
                _nhat(v, t, anh, chu)
    elif isinstance(o, list):
        for v in o:
            _nhat(v, t, anh, chu)
    elif isinstance(o, str):
        (anh if _ANH.search(o) else chu).append((o, t))


def _ma_ket(c: dict) -> str:
    """tên khung kết để so lặp: ghim_nhom đổi dáng hoặc đổi bên là một khung kết khác (như cảnh mời của hai khuôn kể chuyện)"""
    khac = [c.get("dang", "nguoc_nhin"), f"ben_{c.get('ben', 'phai')}"]
    return "+".join(["ghim_nhom", *khac]) if c["kieu"] == "ghim_nhom" and khac != ["nguoc_nhin", "ben_phai"] else c["kieu"]


def ban_do(ep: dict, k6: dict, mix: dict) -> dict:
    """k6 -> scene.json kiểu cũ (beats, cards, sfx): anti_repeat, qa_safe đọc chung một dạng"""
    if R := _rieng(k6.get("khuon")):
        return R.ban_do(ep, k6, mix)
    muc = [(s["id"], i) for s in ep["segments"] for i, _ in enumerate(s["phrases"])]
    beats = []
    dau = {}
    for i, c in enumerate(k6["caps"], 1):
        cs = [x for x in k6["canh"] if i in x["cau"]] or [next(x for x in reversed(k6["canh"]) if x["t"] <= c["end"])]
        cards = []
        for x in cs:
            anh, chu = [], []
            _nhat({k: v for k, v in x.items() if k != "muc"}, x["t"], anh, chu)
            ts = x["m"].get("anh")
            if isinstance(ts, list):  # ảnh xếp lần lượt: mỗi ảnh có mốc riêng
                anh = [(a, ts[j] if j < len(ts) else t) for j, (a, t) in enumerate(anh)]
            hai = x["m"].get("hai")
            if x["kieu"] == "cong_tac" and len(anh) == 2 and isinstance(hai, (int, float)):
                anh = [anh[0], (anh[1][0], hai)]
            phu = isinstance(ts, (int, float)) and x["kieu"] == "giu_lai"  # ảnh hiện thêm giữa thẻ
            if phu:
                anh = [(a, ts) for a, _ in anh]
            ra = x["m"]["tong"] if x.get("bo", {}).get("tren") and x.get("tong") else x["het"] + 0.3  # ảnh còn trên màn tới khi thẻ sau trượt vào hết
            cards.append(dict(key=x["id"], type="v6", kieu=x["kieu"], t=x["t"], items=[dict(src=a, t=t, het=ra, **({"phu": True} if phu or (j and x["kieu"] in ("chong_anh", "cong_tac")) else {})) for j, (a, t) in enumerate(anh)] + ([doan_phim.muc_canh(x["phim"], x["het"])] if x.get("phim") else []), chu=[a for a, _ in chu]))
        pose = next((d["p"] for d in reversed(k6["dang"]) if d["t"] <= (c["start"] + c["end"]) / 2), "nguoc_nhin")
        b = dict(id=f"b{i:02d}_{muc[i - 1][0]}_{muc[i - 1][1]}", segment=muc[i - 1][0], start=c["start"], end=c["end"], caption={**c, "pose": pose, **({"tach": k6["bua"]["tach"]} if k6["bua"].get("tach") and i == k6["bua"]["cau"] else {})}, cards=cards)
        moi = [x for x in cs if x["id"] not in dau]
        if moi and i > 1:
            b["enter"] = dict(anim={"U": "slide_up", "R": "slide_right"}.get(moi[0]["huong"], "slide_left"), t=moi[0]["t"])
        for x in cs:
            dau[x["id"]] = 1
        beats.append(b)
    that = [x for x in k6["canh"] if x["kieu"] != "lap"]
    return dict(id=ep["id"], khuon="v6", durationSec=k6["dur"], beats=beats, sfx=[dict(file=c["sfx"], t=c["t"]) for c in mix["cues"]],
                v6=dict(mo_dau=that[0]["kieu"], ket=_ma_ket(that[-1]), tro=[e["ten"] for e in k6["tro"]], than=[x["kieu"] for x in that[1:-1]],
                        bua=[k6["bua"]["s"], k6["bua"]["go"], k6["bua"]["ra"]], ban=k6["bua"]["ban"], loi=soat(k6, mix), **({"bua_dau": k6["caps"][0]["start"]} if k6["bua"].get("dau") else {}), **({"vung": dict(the=[BL["tu_y"], THE_LON_DUOI], phu_de=[THE_LON_DUOI, BL["phu_de_y"] + 160])} if k6.get("boCuc") else {})))


def so_la(ep: dict, k6: dict) -> list[str]:
    """số vẽ trên thẻ mà episode.json "validNumbers" không có"""
    if R := _rieng(k6.get("khuon")):
        return R.so_la(ep, k6)
    co = {re.sub(r"\D", "", str(v)) for v in ep.get("validNumbers", [])}
    chu: list = []
    _nhat([{k: v for k, v in c.items() if k != "muc"} for c in k6["canh"]], 0, [], chu)
    return sorted({f"{n} («{s}»)" for s, _ in chu for n in re.findall(r"\d[\d.,]*", s) if re.sub(r"\D", "", n) not in co})



def ghi(ep_json: Path, caps: list | None = None, voice: str | None = None) -> tuple[dict, dict]:
    ep = json.loads(ep_json.read_text(encoding="utf-8-sig"))
    C = json.loads(tim_canh(ep_json).read_text(encoding="utf-8"))
    active.use(ep["id"])
    src = active.src_dir(ep["id"])
    if caps is None:
        T = json.loads((src / "timings.json").read_text(encoding="utf-8"))
        caps = [c for sg in T["segments"] for c in sg["captions"]]
    k6, mix = ghep(ep, C, caps)
    lip = json.loads((src / "lipsync.json").read_text(encoding="utf-8")) if (src / "lipsync.json").exists() else {}
    src.mkdir(parents=True, exist_ok=True)
    (src / "k6_props.json").write_text(json.dumps(dict(k6=k6, lipsync=lip, voiceSrc=voice or active.voice_static(ep["id"]), activeEp=ep["id"]), ensure_ascii=False), encoding="utf-8")
    (src / "k6_mix.json").write_text(json.dumps(mix, ensure_ascii=False, indent=1), encoding="utf-8")
    (src / "scene.json").write_text(json.dumps(ban_do(ep, k6, mix), ensure_ascii=False, indent=1), encoding="utf-8")
    return k6, mix


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("viec", choices=["kiem", "ghep", "bang"])
    ap.add_argument("episode_json", nargs="?")
    a = ap.parse_args()
    if a.viec == "bang":
        return print(bang_kieu())
    p = Path(a.episode_json).resolve()
    try:
        if a.viec == "kiem":
            ep, C = json.loads(p.read_text(encoding="utf-8-sig")), json.loads(tim_canh(p).read_text(encoding="utf-8"))
            k6, mix = ghep(ep, C, _caps_gia(ep, C))
        else:
            k6, mix = ghi(p)
    except LoiCanh as e:
        sys.exit(f"[KHUON6] LỖI: {e}")
    loi = soat(k6, mix)
    for x in loi:
        print("[KHUON6]", x)
    nang = [x for x in loi if not x.startswith("(nhắc)")]
    print(f"[KHUON6] {k6['dur']:.2f} s · {len(k6['canh'])} cảnh · {len(k6['tro'])} {'lượt cú' if k6.get('khuon') else 'trò'}{f" + búa {k6['bua']['go']:.2f} s" if k6['bua'].get('go') else ''} · {len(mix['cues'])} tiếng · {len(nang)} lỗi")
    sys.exit(3 if nang else 0)


if __name__ == "__main__":
    main()

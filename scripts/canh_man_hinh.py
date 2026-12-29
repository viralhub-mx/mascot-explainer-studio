"""canh_man_hinh.py — các cảnh "màn hình" dùng chung của khuôn cu_ga, cu_ke (docs/KHUON_CU_GA.md mục 3b): ảnh lớn, trang web, khung chat, cửa sổ lệnh,
so sánh hai cột, danh sách công cụ, bình luận ghim mời vào nhóm. Người viết cảnh khai vài dòng, file này tính hết toạ độ, cỡ chữ, đường máy quay;
remotion-app/src/cu_ga/man_hinh.tsx chỉ vẽ theo. Mỗi lớp mới có "hops": [[x0, y0, x1, y1, chữ, từ, đến], …] để cổng soát chữ đè, chữ bị cú che.
"""
from __future__ import annotations

from pathlib import Path

import doan_phim
import dong_chu
import kenh as KE
from khuon6 import LoiCanh, rong_chu

ROOT = Path(__file__).resolve().parent.parent
W, H = 1080, 1920
ANH_LON = 0.35                    # phần màn hình tối thiểu của ảnh trong cảnh ảnh lớn (Sếp duyệt 27/12/2026)
VIEN, THANH = 10, 74              # viền khung ảnh, thanh địa chỉ của trang web
MONO = 0.602                      # bề rộng một chữ của phông đều nét, theo cỡ chữ
PHONG_MAX = 2.0                   # ảnh không phóng quá hai lần cỡ gốc (vỡ hạt)
CU_CHAN = 1382
CU_TRANG = 300                    # cú đứng cạnh ảnh trang web: chỉ chóp mũ chạm mép dưới khung, không che chữ của trang
PHONG_SAU = 0.7                   # giây sau lúc vào cảnh thì máy tự phóng vào đoạn đang nói
CHAM_KHUNG = 20                   # chóp mũ cú chỉ chạm viền dưới khung, không đè dòng chữ cuối
DE_TRANG = 60                     # cú, nhãn lấn vào khung trang web tối đa bấy nhiêu px
MAU_COT = {"xanh_la": "#3E5F2B", "do": "#93330F", "xanh": "#2F5478", "cam": "#CC6B49", "den": "#1F1F1F"}

# kiểu cảnh -> (tả cho người viết cảnh, trường riêng)
KIEU_MOI = {
    "anh_lon": ("MỘT ẢNH THẬT THẬT TO (từ 35 % màn hình), cú đứng chồng góc dưới. \"anh\": đường dẫn đã khai ở \"anh\" của tập; \"phong\": [[mốc, x, y, rộng, cao], …] phóng máy vào "
                "đúng chỗ đang nói và khoanh lại, bốn số là phần của ảnh từ 0 tới 1; ảnh màn hình bỏ trống thì máy tự phóng vào đoạn có chữ \"den\", [] là không phóng; \"xem\": [x, y, rộng] vùng thấy lúc đầu; \"nhan\": [[chữ ngắn, mốc, màu], …] tối đa 3, nằm cạnh cú; "
                "\"cu\": dáng, hoặc [[dáng, mốc], …]; \"ben\": \"trai\" | \"phai\" là bên cú đứng. Dùng khi câu nhắc một thứ có thật nhìn thấy được",
                "anh phong xem nhan cu ben cao cuCao"),
    "trang_web": ("như anh_lon, thêm thanh địa chỉ của trình duyệt: ảnh chụp trang web, tài liệu, văn bản có thật. \"dia_chi\": tên miền thật của trang; ở mục \"anh\" khai thêm \"loai\": \"man_hinh\". Câu nhắc tới công cụ, sàn, "
                  "ứng dụng, cơ quan thì ưu tiên kiểu này, chụp MÀN HÌNH của chính công cụ đó trước, trang trợ giúp toàn chữ đứng sau", "anh phong xem nhan cu ben cao cuCao dia_chi"),
    "chat": ("khung trò chuyện: hỏi đáp với khách, với công cụ AI. \"ten\": tên bên kia; \"tin\": [[\"ban\" hoặc \"kia\", chữ, mốc], …] 1–5 tin, mỗi tin tối đa 3 dòng; gửi file thì thay chữ "
             "bằng {\"tep\": \"bao-gia.pdf\"}; \"logo\": logos/… nếu có. Máy tự vẽ dấu đang gõ trước tin của bên kia", "ten logo tin cu ben cuCao"),
    "lenh": ("cửa sổ gõ lệnh: \"dong\": [[chữ, mốc], …] 1–7 dòng, dòng bắt đầu bằng \"$ \" được gõ từng chữ, dòng khác là máy trả lời; mỗi dòng tối đa 44 chữ. \"tieu_de\": tên cửa sổ. "
             "Lệnh phải chép đúng từ hướng dẫn chính thức", "tieu_de dong cu ben cuCao"),
    "hai_cot": ("so sánh hai cột: \"trai\", \"phai\": {\"ten\", \"mau\": xanh_la (dấu đúng) | do (dấu sai) | xanh | cam, \"anh\": nếu có, \"dong\": [[chữ, mốc], …] tối đa 4}; "
                "\"chon\": [\"trai\" | \"phai\", mốc] nổi bật cột nên chọn", "trai phai chon cu ben cuCao"),
    "cong_cu": ("danh sách 2–4 công cụ, mỗi cái một ảnh kết quả thật to: \"ds\": [{\"ten\", \"anh\", \"luc\": mốc}, …]. Mỗi ảnh phải hiện hơn 2,5 giây nên thường kéo qua nhiều câu", "ds cu ben cuCao"),
}
CHUNG_CANH = {"id", "kieu", "cau", "vao", "nen", "may", "viDu", "nguon", "lop", "tieng", "m", "m0", "t", "het", "_"}
# cảnh mời: đầu ngón tay cú so với chỗ bàn chân, theo chiều cao con cú (đo trên ảnh)
TRO_TAY = {"go_bang": (0.457, 0.486), "bung": (0.424, 0.479), "choc": (0.426, 0.333)}


def ngat(chu: str, co: float, rong: float, toi_da: int, c: dict) -> list[str]:
    """ngắt chữ thành dòng vừa bề rộng"""
    out: list[str] = []
    for w in str(chu).split():
        if out and rong_chu(f"{out[-1]} {w}", co) <= rong:
            out[-1] += " " + w
        else:
            out.append(w)
    if not out or len(out) > toi_da or any(rong_chu(d, co) > rong for d in out):
        raise LoiCanh(f"cảnh {c['id']}: chữ «{chu}» dài quá {toi_da} dòng, rút ngắn")
    return out


def _tren(c: dict) -> int:
    return 354 if c.get("viDu") else 288


def soat_truong(c: dict) -> None:
    la = set(c) - CHUNG_CANH - {"ga"} - set(KIEU_MOI[c["kieu"]][1].split())
    if la:
        raise LoiCanh(f"cảnh {c['id']} ({c['kieu']}): không hiểu trường {', '.join(sorted(la))}; được dùng: {', '.join(KIEU_MOI[c['kieu']][1].split())}")


def la_trang(G, anh: str) -> bool:
    """ảnh chụp trang web, tài liệu: có chữ để người xem đọc"""
    return (G.C.get("anh", {}).get(anh) or {}).get("loai") == "man_hinh"


def _cu(G, c: dict, mac_dinh: str, cao: int = 470) -> dict:
    """cú đứng góc dưới, đè lên góc khung"""
    ben = c.get("ben", "trai")
    if ben not in ("trai", "phai"):
        raise LoiCanh(f"cảnh {c['id']}: \"ben\" là \"trai\" hoặc \"phai\"")
    if c.get("ga"):  # khuôn cu_ga: gà đứng cạnh khung thay cú
        if G.ma != "cu_ga":
            raise LoiCanh(f"cảnh {c['id']}: \"ga\" chỉ có ở khuôn cu_ga")
        if c.get("cu"):
            raise LoiCanh(f"cảnh {c['id']}: chọn một, \"cu\" hoặc \"ga\" đứng cạnh khung")
        return G.lop(dict(ga=c["ga"], x=235 if ben == "trai" else 845, cao=min(c.get("cuCao", cao), 560), lat=ben == "phai", dong="nhun"), c)
    return G.lop(dict(cu=c.get("cu") or mac_dinh, x=235 if ben == "trai" else 845, cao=c.get("cuCao", cao), lat=ben == "phai", dong="gat"), c)


def _cao_cu(day: float, toi_da: int = 640) -> int:
    """khung thấp thì cú cao lên cho khỏi trống: đầu cú luôn chồng lên mép dưới khung khoảng 60 px"""
    return int(max(430, min(toi_da, CU_CHAN - day + 60)))


def _nhan(G, c: dict, y: float) -> list[dict]:
    """nhãn ngắn xếp dọc cạnh cú, dưới khung"""
    ds, x = c.get("nhan") or [], 745 if c.get("ben", "trai") == "trai" else 335
    out = []
    for i, d in enumerate(ds):
        chu, luc, mau = (*d, None)[:3] if len(d) == 2 else d
        co = min(58, int(550 / (rong_chu(chu, 1) + 1.1)))
        if co < 40:
            raise LoiCanh(f"cảnh {c['id']}: nhãn «{chu}» dài quá, tối đa khoảng {int(len(chu) * co / 40)} chữ cái")
        yi = round(y + 26 + i * 100)
        if yi + co * 1.6 > 1396:
            raise LoiCanh(f"cảnh {c['id']}: không đủ chỗ cho {len(ds)} nhãn dưới ảnh, bỏ bớt nhãn hoặc giảm \"cao\"")
        out.append(G.lop(dict(the=chu, luc=luc, mau=mau or "xanh", x=x, y=yi, co=co), c))
    return out


# ---------------------------------------------------------------- ảnh lớn: khung + máy quay
def _khung_nhin(iw: int, ih: int, fw: float, fh: float, vung: list | None, che: float, xem: list | None = None, sat: float = 0.86) -> list[float]:
    """-> [k, ox, oy]: ảnh phóng k lần, dời (ox, oy) trong khung fw × fh, luôn phủ kín khung. che: phần đáy khung bị cú đè, chỗ cần đọc phải nằm trên phần đó"""
    kin = max(fw / iw, fh / ih)
    if vung:
        x, y, w, h = vung[0] * iw, vung[1] * ih, vung[2] * iw, vung[3] * ih
        k = max(kin, min(sat * fw / w, 0.8 * (fh - che) / h, max(PHONG_MAX, kin)))
        ox, oy = fw / 2 - (x + w / 2) * k, (fh - che) / 2 - (y + h / 2) * k
    elif xem:
        k = max(kin, fw / (xem[2] * iw))
        ox, oy = -xem[0] * iw * k, -xem[1] * ih * k
    else:
        k, ox, oy = kin, (fw - iw * kin) / 2, 0.0
    return [round(k, 5), round(min(0, max(fw - iw * k, ox)), 1), round(min(0, max(fh - ih * k, oy)), 1)]


def _so_phan(c: dict, v, n: int, ten: str) -> None:
    if not (isinstance(v, list) and len(v) == n and all(isinstance(q, (int, float)) and 0 <= q <= 1 for q in v)):
        raise LoiCanh(f"cảnh {c['id']}: {ten} phải là {n} số từ 0 tới 1, tính theo phần của ảnh")


def khung(G, c: dict, anh: str, y: float, h: float, tu: float, den: float, dia_chi: str | None = None, phong=(), xem=None, giua: bool = False, **them) -> dict:
    """một khung ảnh rộng 1000 px"""
    n, x, w = G.nap(f"anh:{anh}"), 540, 1000
    iw, ih = G.co_anh(anh)
    thanh = THANH if dia_chi else 0
    fw, fh = w - 2 * VIEN, h - 2 * VIEN - thanh
    trang = la_trang(G, anh)
    che = max(0, y + h - VIEN - (CU_CHAN - c.get("cuCao", CU_TRANG if trang else 470)))
    if xem is not None:
        _so_phan(c, xem, 3, "\"xem\"")
    dau = _khung_nhin(iw, ih, fw, fh, None, che, xem)
    dc = G.dong_chu(anh) if trang else None  # ảnh chụp có kèm chỗ từng dòng chữ: hai mép khung và nét tô rơi vào khe giữa hai dòng
    troi = []
    if dc:
        r = dong_chu.may_quay(dc, iw, ih, fw, fh, dau, rong_k=(1.0, 1.05))
        if r:
            dau = r[0]
        troi.append(r[1] if r else dong_chu.TROI[-1])
    elif giua and not xem:  # ảnh chụp: thấy giữa ảnh; trang web: thấy đầu trang
        dau[2] = round((fh - ih * dau[0]) / 2, 1)
    cam, vung = [[round(tu, 3), *dau]], []
    for i, p in enumerate(phong):
        if len(p) != 5:
            raise LoiCanh(f"cảnh {c['id']}: mỗi chỗ phóng là [mốc, x, y, rộng, cao]")
        _so_phan(c, p[1:], 4, "chỗ phóng")
        if p[1] + p[3] > 1.001 or p[2] + p[4] > 1.001 or min(p[3:]) <= 0:
            raise LoiCanh(f"cảnh {c['id']}: chỗ phóng {p[1:]} ra ngoài ảnh")
        t = round(G.M(p[0], c), 3)
        if not tu <= t < den or (vung and t <= vung[-1][0]):
            raise LoiCanh(f"cảnh {c['id']}: chỗ phóng thứ {i + 1} hiện lúc {t:.2f} s, phải nằm trong cảnh {tu:.2f}–{den:.2f} s và theo thứ tự")
        k, ox, oy = _khung_nhin(iw, ih, fw, fh, p[1:], che)
        if dc:
            v = [p[1] * iw, p[2] * ih, (p[1] + p[3]) * iw, (p[2] + p[4]) * ih]
            v, _ = dong_chu.khit(dc, iw, ih, v, k)
            k, ox, oy = _khung_nhin(iw, ih, fw, fh, [v[0] / iw, v[1] / ih, (v[2] - v[0]) / iw, (v[3] - v[1]) / ih], che, sat=0.985)
            r = dong_chu.may_quay(dc, iw, ih, fw, fh, [k, ox, oy], v, che=che, rong_k=(0.9, 1.0)) or dong_chu.may_quay(dc, iw, ih, fw, fh, [k, ox, oy], v, rong_k=(0.8, 1.0))
            if r:
                k, ox, oy = r[0]
            troi.append(r[1] if r else dong_chu.TROI[-1])
            v, net = dong_chu.khit(dc, iw, ih, v, k)
        cam.append([t, k, ox, oy])
        if vung:
            vung[-1][1] = t
        if dc:
            x0, y0, x1, y1 = max(v[0], (3 - ox) / k), max(v[1], (3 - oy) / k), min(v[2], (fw - 3 - ox) / k), min(v[3], (fh - 3 - oy) / k)
            vung.append([t, round(den, 3), *(round(q, 1) for q in (x0, y0, x1 - x0, y1 - y0)), net])
            continue
        x0, y0 = max(p[1] * iw, (14 - ox) / k), max(p[2] * ih, (14 - oy) / k)  # nét khoanh luôn nằm trọn trong khung
        x1, y1 = min((p[1] + p[3]) * iw, (fw - 14 - ox) / k), min((p[2] + p[4]) * ih, (fh - 14 - oy) / k)
        vung.append([t, round(den, 3), *(round(v, 1) for v in (x0, y0, x1 - x0, y1 - y0))])
    # chỗ cần đọc trên màn hình: cú không được che (soat)
    can = [[round(a, 1) for a in (x - w / 2 + VIEN + ox + vx * k, y + VIEN + thanh + oy + vy * k, x - w / 2 + VIEN + ox + (vx + vw) * k, y + VIEN + thanh + oy + (vy + vh) * k)] + [a0 + 0.4, a1]
           for (_, k, ox, oy), (a0, a1, vx, vy, vw, vh, *_n) in zip(cam[1:], vung)]
    o = dict(k="khung", n=n, tu=round(tu, 3), den=round(den, 3), no=False, x=x, y=y, w=w, h=h, iw=iw, ih=ih, cam=cam, vung=vung, can=can, phan=round(fw * fh / (W * H), 3), **them)
    if troi and min(troi) < dong_chu.TROI[0]:
        o["troi"] = min(troi)
    if trang:
        o["trang"] = [x - w / 2, y, x + w / 2, y + h]
    if dia_chi:
        co = min(40, int(700 / max(.1, rong_chu(dia_chi, 1))))
        if co < 34:
            raise LoiCanh(f"cảnh {c['id']}: \"dia_chi\" dài quá, chỉ ghi tên miền")
        o.update(diaChi=dia_chi, coDiaChi=co, chus=[dia_chi], hops=[[230, y + 14, 230 + rong_chu(dia_chi, co), y + 14 + co * 1.3, dia_chi, o["tu"], o["den"]]])
    return o


def phong_vao(c: dict, dc: dict) -> list:
    """người viết không khai "phong": máy tự phóng vào đoạn chứa chữ họ đã chọn lúc chụp ("den") và khoanh lại. Khai "phong": [] là không cần"""
    v = dc.get("vung")
    if not v or v[3] > 0.6 or c["het"] - c["t"] < PHONG_SAU + 1.4:
        return []
    return [[round(c["t"] + PHONG_SAU, 3), *(round(min(1, max(0, q)), 5) for q in v)]]


def _cao_vua(G, c: dict, dc: dict, y: int, h: int, web: bool) -> tuple[int, int]:
    """(chiều cao khung, chiều cao cú) gần cỡ thường nhất để khung nhìn đầu tiên không cắt ngang dòng chữ nào"""
    iw, ih = G.co_anh(c["anh"])
    fw, thanh = 1000 - 2 * VIEN, THANH if c.get("dia_chi") else 0
    for them in sorted(range(-6, 31, 2), key=abs):
        fh = h + them - 2 * VIEN - thanh
        cam = _khung_nhin(iw, ih, fw, fh, None, 0, c.get("xem"))
        if fw * fh / (W * H) >= ANH_LON and dong_chu.may_quay(dc, iw, ih, fw, fh, cam):
            r = dong_chu.may_quay(dc, iw, ih, fw, fh, cam)
            if abs(r[0][2] - cam[2]) < 40:
                return h + them, min(CU_TRANG, CU_CHAN - (y + h + them) + CHAM_KHUNG)
    return h, min(CU_TRANG, CU_CHAN - (y + h) + CHAM_KHUNG)


def anh_lon(G, c: dict) -> list[dict]:
    if not isinstance(c.get("anh"), str):
        raise LoiCanh(f"cảnh {c['id']} ({c['kieu']}): thiếu \"anh\"")
    web = c["kieu"] == "trang_web"
    if web and not c.get("dia_chi"):
        raise LoiCanh(f"cảnh {c['id']} (trang_web): thiếu \"dia_chi\", tên miền thật của trang")
    if web and (G.C.get("anh", {}).get(c["anh"]) or {}).get("loai") != "man_hinh":  # để máy tìm ảnh không lấy ảnh kho thế vào
        raise LoiCanh(f"cảnh {c['id']} (trang_web): ở mục \"anh\" của tập, ảnh này phải khai \"loai\": \"man_hinh\" (ảnh chụp màn hình trang thật, đã đặt sẵn file và ghi credits.json)")
    y, h = _tren(c), c.get("cao", 844 if web else 770)
    dc = G.dong_chu(c["anh"]) if la_trang(G, c["anh"]) else None
    phong, cu_cao = c.get("phong") or (), CU_TRANG
    if dc:
        if "cao" not in c and "cuCao" not in c:  # khung cao thêm một chút cho mép dưới rơi đúng khe giữa hai dòng, cú lùi xuống bấy nhiêu
            h, cu_cao = _cao_vua(G, c, dc, y, h, web)
        if "phong" not in c:
            phong = phong_vao(c, dc)
    if dc and cu_cao != CU_TRANG:
        c["cuCao"] = cu_cao
    a = khung(G, c, c["anh"], y, h, c["t"], c["het"], c.get("dia_chi"), phong, c.get("xem"), giua=not web)
    if a["phan"] < ANH_LON:
        raise LoiCanh(f"cảnh {c['id']}: ảnh chỉ chiếm {a['phan']:.0%} màn hình, cần từ {ANH_LON:.0%}: tăng \"cao\"")
    if y + h > 1330:
        raise LoiCanh(f"cảnh {c['id']}: \"cao\" {h} quá lớn, khung lấn xuống phụ đề")
    G.keu("vut", c["t"] + 0.04, f"{c['id']}: ảnh trượt vào", 0.4)
    for p in a["vung"]:
        G.keu("cham", p[0] + 0.3, f"{c['id']}: khoanh chỗ cần xem", 0.4)
    return [a, *_nhan(G, c, y + h), _cu(G, c, "go_bang" if web else "moi_vao", CU_TRANG if la_trang(G, c["anh"]) else 470)]


# ---------------------------------------------------------------- khung chat
def chat(G, c: dict) -> list[dict]:
    tin, y0, co = c.get("tin") or [], _tren(c), 48
    if not 1 <= len(tin) <= 5 or not c.get("ten"):
        raise LoiCanh(f"cảnh {c['id']} (chat): cần \"ten\" và 1–5 tin trong \"tin\"")
    x, w = 40, 1000
    ds, hops, chus, y, truoc = [], [], [c["ten"]], 104 + 26, c["t"]
    for i, d in enumerate(tin):
        if len(d) != 3 or d[0] not in ("ban", "kia"):
            raise LoiCanh(f"cảnh {c['id']} (chat): tin thứ {i + 1} phải là [\"ban\" hoặc \"kia\", chữ, mốc]")
        ai, chu, t = d[0], d[1], c["t"] if d[2] is None else round(G.M(d[2], c), 3)
        if t < truoc or t >= c["het"]:
            raise LoiCanh(f"cảnh {c['id']} (chat): tin thứ {i + 1} hiện lúc {t:.2f} s, không theo thứ tự hoặc ngoài cảnh")
        tep = chu.get("tep") if isinstance(chu, dict) else None
        dong = [tep] if tep else ngat(chu, co, 660, 3, c)
        loai = tep.rsplit(".", 1)[-1].upper()[:4] if tep else None
        rong = max(rong_chu(q, co) for q in dong) + 64 + (rong_chu(loai, 40) + 60 if tep else 0)
        cao = len(dong) * 60 + 34
        if rong > 900:
            raise LoiCanh(f"cảnh {c['id']} (chat): tên file «{tep}» dài quá")
        bx = w - 18 - 30 - rong if ai == "ban" else 30
        ds.append(dict(ai=ai, dong=dong, t=t, x=round(bx, 1), y=y, w=round(rong, 1), h=cao, **({"loai": loai} if tep else {}),
                       **({"go": round(max(truoc + 0.25, t - 0.8), 3)} if ai == "kia" and t - truoc > 0.5 else {})))
        hops.append([x + 9 + bx, y0 + 9 + y, x + 9 + bx + rong, y0 + 9 + y + cao, " ".join(dong), t, c["het"]])
        chus += dong
        G.keu("dien_thoai" if ai == "kia" else "pop", t, f"{c['id']}: tin nhắn {i + 1}")
        y, truoc = y + cao + 22, t
    h = max(560, y + 110)
    if y0 + h > 1190:
        raise LoiCanh(f"cảnh {c['id']} (chat): nhiều chữ quá, bớt tin hoặc rút ngắn")
    coten = G.chu_vua(c["ten"], 54, 700, 40, c)
    hops.insert(0, [x + 130, y0 + 20, x + 130 + rong_chu(c["ten"], coten), y0 + 20 + coten * 1.3, c["ten"], c["t"], c["het"]])
    if c.get("logo") and not (G.pub / c["logo"]).is_file():
        raise LoiCanh(f"cảnh {c['id']} (chat): không có {c['logo']} (scripts/fetch_logo.py)")
    return [dict(k="chat", tu=c["t"], den=c["het"], no=False, x=x, y=y0, w=w, h=h, ten=c["ten"], coTen=coten, co=co, tin=ds, hops=hops, chus=chus, **({"logo": c["logo"]} if c.get("logo") else {})),
            _cu(G, {"ben": "phai" if ds[-1]["ai"] == "kia" else "trai", **c}, "nheo_mat", _cao_cu(y0 + h))]  # đứng bên không có tin cuối


# ---------------------------------------------------------------- cửa sổ lệnh
def lenh(G, c: dict) -> list[dict]:
    dong, y0, x, w = c.get("dong") or [], _tren(c), 40, 1000
    if not 1 <= len(dong) <= 7:
        raise LoiCanh(f"cảnh {c['id']} (lenh): cần 1–7 dòng trong \"dong\"")
    dai = max(len(d[0]) for d in dong)
    co = min(60, int((w - 80) / MONO / dai))
    if co < 34:
        raise LoiCanh(f"cảnh {c['id']} (lenh): dòng dài {dai} chữ, tối đa {int((w - 80) / MONO / 34)}")
    td, buoc = c.get("tieu_de", "Cửa sổ lệnh"), round(co * 1.62)
    ds, hops, truoc = [], [[x + 170, y0 + 18, x + 170 + rong_chu(td, 42), y0 + 74, td, c["t"], c["het"]]], c["t"]
    for i, (chu, luc) in enumerate(dong):
        t = c["t"] if luc is None else round(G.M(luc, c), 3)
        if t < truoc or t >= c["het"]:
            raise LoiCanh(f"cảnh {c['id']} (lenh): dòng {i + 1} hiện lúc {t:.2f} s, không theo thứ tự hoặc ngoài cảnh")
        go = chu.startswith("$ ")
        y = 118 + i * buoc
        ds.append(dict(chu=chu, t=t, y=y, go=round(min(1.1, 0.035 * len(chu)), 3) if go else 0))
        hops.append([x + 40, y0 + y, x + 40 + len(chu) * co * MONO, y0 + y + co * 1.3, chu, t, c["het"]])
        G.keu("giay" if go else "pop", t, f"{c['id']}: dòng lệnh {i + 1}", 0.3 if go else None)
        truoc = t
    h = max(400, 118 + len(dong) * buoc + 40)
    return [dict(k="lenh", tu=c["t"], den=c["het"], no=False, x=x, y=y0, w=w, h=h, co=co, tieuDe=td, dong=ds, hops=hops, chus=[td, *(d[0] for d in dong)]), _cu(G, c, "may_tinh_vui", _cao_cu(y0 + h, 700))]


# ---------------------------------------------------------------- hai cột
def hai_cot(G, c: dict) -> list[dict]:
    y0, w, cot, hops, chus = _tren(c), 490, [], [], []
    chon = c.get("chon")
    if chon and (len(chon) != 2 or chon[0] not in ("trai", "phai")):
        raise LoiCanh(f"cảnh {c['id']} (hai_cot): \"chon\" là [\"trai\" hoặc \"phai\", mốc]")
    co_anh = any((c.get(b) or {}).get("anh") for b in ("trai", "phai"))
    co = 44 if co_anh or max(len((c.get(b) or {}).get("dong") or []) for b in ("trai", "phai")) > 3 else 54  # ít chữ thì chữ to lên
    cd = round(co * 1.23)
    for ben, x in (("trai", 40), ("phai", 550)):
        d = c.get(ben) or {}
        la = set(d) - {"ten", "mau", "anh", "dong"}
        if not d.get("ten") or la or d.get("mau", "xanh") not in MAU_COT:
            raise LoiCanh(f"cảnh {c['id']} (hai_cot): \"{ben}\" cần \"ten\", và chỉ nhận \"mau\" ({', '.join(MAU_COT)}), \"anh\", \"dong\"")
        coten = G.chu_vua(d["ten"], 58, w - 60, 36, c)
        y = 108 + (296 if co_anh else 0) + 22
        ds = []
        for chu, luc in d.get("dong") or []:
            t = c["t"] if luc is None else round(G.M(luc, c), 3)
            if not c["t"] - 0.01 <= t < c["het"]:
                raise LoiCanh(f"cảnh {c['id']} (hai_cot): dòng «{chu}» hiện ngoài cảnh")
            ls = ngat(chu, co, w - 120, 2 if co < 50 else 3, c)
            ds.append(dict(dong=ls, t=t, y=y, h=len(ls) * cd))
            hops.append([x + 92, y0 + y, x + 92 + max(rong_chu(q, co) for q in ls), y0 + y + len(ls) * cd, " ".join(ls), t, c["het"]])
            G.keu("pop", t, f"{c['id']}: dòng {ben} {len(ds)}")
            y += len(ls) * cd + 28
        if len(ds) > 4:
            raise LoiCanh(f"cảnh {c['id']} (hai_cot): mỗi cột tối đa 4 dòng")
        hops.append([x + w / 2 - rong_chu(d["ten"], coten) / 2, y0 + 16, x + w / 2 + rong_chu(d["ten"], coten) / 2, y0 + 16 + coten * 1.3, d["ten"], c["t"], c["het"]])
        chus += [d["ten"], *(" ".join(q["dong"]) for q in ds)]
        cot.append(dict(ben=ben, x=x, ten=d["ten"], co=coten, mau=MAU_COT[d.get("mau", "xanh")], dau={"xanh_la": "dung", "do": "sai"}.get(d.get("mau"), "cham"), dong=ds, day=y,
                        **({"n": G.nap(f"anh:{d['anh']}")} if d.get("anh") else {})))
    h = max(q.pop("day") for q in cot) + 16
    if y0 + h > 1190:
        raise LoiCanh(f"cảnh {c['id']} (hai_cot): nhiều dòng quá, bớt dòng hoặc bỏ ảnh")
    o = dict(k="hai_cot", tu=c["t"], den=c["het"], no=False, x=40, y=y0, w=w, h=h, cot=cot, co=co, hops=hops, chus=chus)
    if chon:
        o.update(chon=chon[0], chonLuc=round(G.M(chon[1], c), 3))
        G.keu("cham", o["chonLuc"], f"{c['id']}: chọn cột")
    return [o, _cu(G, c, "nhin", _cao_cu(y0 + h))]


# ---------------------------------------------------------------- danh sách công cụ, mỗi cái một ảnh kết quả
def cong_cu(G, c: dict) -> list[dict]:
    ds, y0, h = c.get("ds") or [], _tren(c), 770
    if not 2 <= len(ds) <= 4 or any(not (isinstance(d, dict) and d.get("ten") and d.get("anh")) for d in ds):
        raise LoiCanh(f"cảnh {c['id']} (cong_cu): \"ds\" cần 2–4 mục, mỗi mục có \"ten\", \"anh\", \"luc\"")
    ts = [c["t"] if i == 0 and d.get("luc") is None else round(G.M(d["luc"], c), 3) if d.get("luc") is not None else None for i, d in enumerate(ds)]
    if None in ts or ts != sorted(ts) or ts[0] < c["t"] - 0.01 or ts[-1] >= c["het"]:
        raise LoiCanh(f"cảnh {c['id']} (cong_cu): mỗi mục cần mốc \"luc\" nằm trong cảnh, theo thứ tự")
    ts[0] = c["t"]  # ảnh đầu có sẵn từ đầu cảnh, khung không bao giờ trống
    out = [dict(k="vien", tu=c["t"], den=c["het"], no=False, x=540, y=y0, w=1000, h=h)]  # viền đứng yên, ảnh thay nhau bên trong
    for i, d in enumerate(ds):
        het = ts[i + 1] + 0.3 if i + 1 < len(ds) else c["het"]  # ảnh sau trượt vào đè lên ảnh trước rồi ảnh trước mới tắt
        out.append(khung(G, c, d["anh"], y0, h, ts[i], het, None, d.get("phong") or (), d.get("xem"), giua=True, long=True, truot=bool(i)))
        G.keu("vut" if i else "pop", ts[i] + (0.02 if i else 0.1), f"{c['id']}: công cụ {i + 1}", 0.4)
    x, w = (470, 550) if c.get("ben", "trai") == "trai" else (60, 550)
    buoc = min(88, int((1396 - y0 - h - 14) / len(ds)))
    co = min([46, int(buoc * 0.62), *(int((w - 110) / rong_chu(d["ten"], 1)) for d in ds)])
    if co < 34:
        raise LoiCanh(f"cảnh {c['id']} (cong_cu): tên công cụ dài quá, rút ngắn")
    muc = [dict(ten=d["ten"], t=ts[i], y=round(y0 + h + 14 + i * buoc)) for i, d in enumerate(ds)]
    out.append(dict(k="muc", tu=c["t"], den=c["het"], no=False, x=x, y=muc[0]["y"], w=w, h=buoc - 12, co=co, ds=muc, chus=[d["ten"] for d in ds],
                    hops=[[x + 80, m["y"], x + 80 + rong_chu(m["ten"], co), m["y"] + buoc - 12, m["ten"], m["t"], c["het"]] for m in muc]))
    cao = 400 if len(ds) > 3 or c.get("viDu") else 440
    return [*out, _cu(G, c, "moi_vao", min(cao, CU_CHAN - y0 - h + DE_TRANG) if any(la_trang(G, d["anh"]) for d in ds) else cao)]


# ---------------------------------------------------------------- mời vào nhóm: bình luận được ghim, cú chỉ đúng chỗ bấm
def moi_nhom(G, c: dict, ga: dict | None = None) -> list[dict]:
    T, E = c["t"], c["het"]
    dang = c.get("cu") or "go_bang"
    if dang not in TRO_TAY:
        raise LoiCanh(f"cảnh {c['id']} (moi_nhom): cú phải chỉ vào chỗ bấm, dùng một dáng trong {', '.join(TRO_TAY)}")
    K, ben = KE.nhom(), c.get("ben", "trai")
    if ben not in ("trai", "phai"):
        raise LoiCanh(f"cảnh {c['id']}: \"ben\" là \"trai\" hoặc \"phai\"")
    ten, link = c.get("nhom") or K["ten"], c.get("link") or K["link"]
    cao, dau = c.get("cao", 570 if ga else 610), 1 if ben == "trai" else -1
    chan = 1250 if ga else CU_CHAN  # có gà đứng cạnh thì cú đứng trên bục, chừa chỗ cho gà dưới nút
    tx, ty = TRO_TAY[dang]
    cx = 224 if ben == "trai" else 1080 - 224
    dx, dy = cx + dau * tx * cao, chan - ty * cao   # đầu ngón tay
    nw, nh = 1000 - (tx * cao + 224 - 40) - 54, 104  # nút: từ ngay cạnh ngón tay tới mép trong của khung
    nx = dx + 12 if ben == "trai" else dx - 12 - nw
    ny = dy - nh / 2
    kenh_ten = G.ep.get("channelName") or "Kênh"
    tieu, moi = "Vào nhóm ở bình luận", "Link vào nhóm đây nhé!"
    for co_nhom in (48, 44, 40, 37, 34):  # tên nhóm dài thì thu chữ, vẫn trên 12 px ở điện thoại
        try:
            ten_dong = ngat(ten or KE.CHUNG, co_nhom, nw - 104, 2, c)
            break
        except LoiCanh:
            if co_nhom == 34:
                raise
    the_h = 16 + max(96, 56 * len(ten_dong)) + (54 if link else 0) + 14 + nh  # tên nhóm, link (nếu đã có), nút
    the = [nx - 14, ny - the_h + nh, nw + 28, the_h + 18]
    colk = min(40, int((nw - 10) / rong_chu(link, 1))) if link else 0
    if link and colk < 30:
        raise LoiCanh(f"cảnh {c['id']} (moi_nhom): link «{link}» dài quá, dùng link rút gọn")
    y0, day = 284, round(the[1] + the[3] + 24)
    bl = min(212, the[1] - 476 - 14, chan - cao - 476 + 16)  # cao của bình luận: không chạm thẻ nhóm, không chạm mũ cú
    comoi = 62 if bl > 180 else 52
    lx = the[0]
    chu = [tieu, "Đã ghim", kenh_ten, moi, "Bấm vào đây"] + ([] if ten else ten_dong)  # tên nhóm, link có thể có số: không phải số liệu của bài
    hops = [[540 - rong_chu(tieu, 74) / 2, y0 + 14, 540 + rong_chu(tieu, 74) / 2, y0 + 104, tieu, T, E], [228, 484, 228 + rong_chu(moi, comoi), 476 + bl, moi, T + 0.3, E],
            [nx + 60, ny, nx + nw, ny + nh, "Bấm vào đây", T + 0.6, E], [lx + 114, the[1] + 16, lx + 114 + max(rong_chu(q, co_nhom) for q in ten_dong), the[1] + 16 + 56 * len(ten_dong), " ".join(ten_dong), T + 0.6, E]]
    cu = G.lop(dict(cu=dang, x=cx, y=chan, cao=cao, lat=ben == "phai"), c)
    o = dict(k="ghim", tu=T, den=E, no=False, x=40, y=y0, w=1000, h=day - y0, tieu=tieu, kenh=kenh_ten, moi=moi, nhom=ten_dong, **({"coNhom": co_nhom} if co_nhom != 48 else {}), link=link, coLink=colk, cao=round(bl), coMoi=comoi, dai=cu["buoc"][0]["n"],
             the=[round(v, 1) for v in the], nut=[round(v, 1) for v in (nx, ny, nw, nh)], ben=ben, hien=round(T + 0.3, 3), hienThe=round(T + 0.6, 3), hops=hops, chus=chu)
    cu.update(bam=round(T + 0.95, 3), bong=not ga)
    G.keu("vut", T + 0.02, f"{c['id']}: khung bình luận trượt lên", chuoi=c["id"])
    G.keu("cham", T + 0.24, f"{c['id']}: khung bình luận dừng", chuoi=c["id"])
    G.keu("dien_thoai", T + 0.62, f"{c['id']}: link được ghim", chuoi=c["id"])
    them = []
    if ga:
        them = [dict(k="buc", tu=T, den=E, no=False, x=cx, y=chan - 6, w=330), G.lop(dict(**ga, x=nx + nw / 2, cao=1376 - day - 14 + 0, dong="nhun"), c)]
    return [o, *them, cu]


MAY = {"anh_lon": anh_lon, "trang_web": anh_lon, "chat": chat, "lenh": lenh, "hai_cot": hai_cot, "cong_cu": cong_cu}


# ---------------------------------------------------------------- khung đầu: bảng chữ chủ đề
def bang_chu_de(G, chu: str, c: dict) -> dict:
    """bảng chữ 3–5 tiếng treo sẵn từ khung 0, một hoặc hai dòng, to nhất có thể mà không che đầu cú (mũ cú ở khoảng y 614)"""
    tu = str(chu).split()
    if not 3 <= len(tu) <= 5:
        raise LoiCanh(f"cảnh mở màn: \"chu_de\" «{chu}» có {len(tu)} tiếng, cần 3–5 tiếng nói đúng video này về gì")
    ung = [[" ".join(tu)]] + [[" ".join(tu[:i]), " ".join(tu[i:])] for i in range(1, len(tu))]
    hai = 96 if c.get("viDu") else 112
    co = lambda ds: min(hai if len(ds) > 1 else 170, int(830 / max(rong_chu(d, 1) for d in ds)))  # noqa: E731
    ds = max(ung, key=lambda q: (co(q), -abs(rong_chu(q[0], 1) - rong_chu(q[-1], 1))))
    z = co(ds)
    return dict(dong=ds, co=z, w=round(max(rong_chu(d, z) for d in ds) + 90), h=round(len(ds) * z * 1.18 + 62), y=338 if c.get("viDu") else 284)


def loi_doi(C: dict, da_dung: bool = False) -> list[str]:
    """tập mới của hai khuôn kể chuyện phải khai "doi": 2 (make_episode.py --validate gọi). Tập đã khoá asset từ trước thì để nguyên"""
    if C.get("doi") == 2 or da_dung:
        return []
    return ["canh.json thiếu \"doi\": 2 (đời khuôn từ 27/12/2026: chữ chủ đề có sẵn ở khung đầu, cảnh mời là bình luận được ghim)"]


def _trang_cua(G, p: dict) -> dict | None:
    """lớp là trang web có kèm chỗ từng dòng chữ (chụp, quay từ 27/12/2026 tối) -> cách đổi chỗ trên trang ra chỗ trên màn; ảnh, phim cũ: None"""
    if p["k"] == "anh" and p.get("cam"):
        k, ox, oy = p["cam"]
        x, y, (iw, ih) = p["x"] - p["w"] / 2 + 10, p["y"] - p["h"] / 2 + 10, p["anh"]
        return dict(dong=G.dong_chu(p["n"][4:])["dong"], x=x, y=y, w=p["w"] - 20, h=p["h"] - 20, X=x + ox, Y=y + oy, W=iw * k, H=ih * k, tu=p["tu"], day=0)
    if p["k"] == "doan" and not p["phim"].get("phong"):
        o, d = p["phim"], G.C["doan"][p["phim"]["ten"]]
        f = doan_phim._phieu(o["src"])
        if not (d.get("quay") and f.get("mep") and f.get("dong")):
            return None
        x, y, w, h = o["long"]
        W = max(w, h * o["w"] / o["h"])
        H = W * o["h"] / o["w"]
        return dict(dong=f["dong"], x=x, y=y, w=w, h=h, X=x - (W - w) / 2, Y=y - (H - h) / 2, W=W, H=H, tu=doan_phim.luc_yen(o, d), day=o.get("dai", 0) if o.get("ghi") else 0)
    return None


def nham_mui(G, c: dict, lop: list[dict]) -> list[dict]:
    """mũi tên đặt trên trang web: người viết cảnh gõ toạ độ khi chưa thấy ảnh chụp nên hay chỉ sai dòng. Máy tự đưa mũi tên về đúng dòng câu đang đọc (diem_nhin.py),
    câu đổi ý thì mũi tên đi theo. Mũi tên ngang nảy theo chiều chỉ, không trôi xuống dòng dưới. Mũi tên đang chỉ vào một dòng mà máy không tìm ra dòng nào chắc chắn
    là dòng đang đọc (trùng từ ba tiếng liền trở lên): bỏ mũi tên. Người viết khai "chi" thì theo "chi\""""
    import diem_nhin
    out, caps = [], [G.caps[i - 1] for i in c["cau"]]
    for m in lop:
        chi = m.pop("chi", None) if m["k"] == "mui" else None
        ngang = m["k"] == "mui" and abs(m["r"]) == 90
        z = None
        for p in lop if m["k"] == "mui" else ():
            if p["k"] in ("anh", "doan") and p["tu"] <= m["tu"] + 0.05 < p["den"]:
                q = _trang_cua(G, p)
                if q and q["y"] - 20 <= m["y"] <= q["y"] + q["h"] + 20 and q["x"] - m["w"] <= m["x"] <= q["x"] + q["w"] + m["w"]:
                    z = q
        if not z:
            out.append(m)
            continue
        tren = lambda v: z["Y"] + v * z["H"]  # noqa: E731
        dinh = m["y"] + (0 if ngang else 0.5 * m["w"])  # đầu mũi tên người viết đặt
        cham = any(tren(h["y0"]) - 6 <= dinh <= tren(h["y1"]) + 6 and (ngang or z["X"] + h["x0"] * z["W"] <= m["x"] <= z["X"] + h["x1"] * z["W"]) for h in diem_nhin.hang_chu(z["dong"]))
        if not (ngang or cham or chi):
            out.append(m)  # chỉ xuống biểu tượng hay chỗ trống của trang: máy không biết đó là gì, để nguyên
            continue
        dich = []
        for x in diem_nhin.theo_cau(z["dong"], [k for k in caps if k["end"] > m["tu"] and k["start"] < m["den"]], None, [dict(t=m["tu"], chu=chi)] if chi else None, True):
            cau = chi or next((k["text"] for k in reversed(caps) if k["start"] - 0.5 <= x["t"]), "")
            h = diem_nhin.hang_trung(z["dong"], x["hop"], cau, 0 if chi else 2)
            if h and z["y"] <= tren(h["y0"]) and tren(h["y1"]) <= z["y"] + z["h"] - z["day"]:
                dich.append((round(max(x["t"], m["tu"], z["tu"]), 3), h))
        dich = [x for i, x in enumerate(dich) if i + 1 == len(dich) or dich[i + 1][0] - x[0] > 0.5]
        if not dich or dich[0][0] > m["den"] - 0.5:
            if cham or chi:
                G.bo_mui.append(c["id"])
            else:
                out.append(m)
            continue
        trai = m["r"] == -90  # đứng bên trái, chỉ sang phải
        m.update(r=-90 if trai else 90, ngang=True, tu=dich[0][0], no=True)
        m.pop("di", None)
        cho = []
        for t, h in dich:
            x0, x1, r = z["X"] + h["x0"] * z["W"], z["X"] + h["x1"] * z["W"], m["w"] / 2
            x = min(m["x"], x0 - r - 14) if trai else max(m["x"], x1 + r + 14)
            cho.append([t, round(max(r + 10, min(1070 - r, x)), 1), round((tren(h["y0"]) + tren(h["y1"])) / 2, 1)])
        m.update(x=cho[0][1], y=cho[0][2])
        if len(cho) > 1:
            m["di"] = cho[1:]
        out.append(m)
    return out


def vung_khong_che(k6: dict, c: dict, cu: list[tuple]) -> list[str]:
    """chỗ đang phóng vào để đọc mà cú che"""
    loi = []
    for l in c.get("lop", []):
        for x0, y0, x1, y1, a, b in l.get("can") or []:
            for g in cu:
                if min(x1, g[2]) - max(x0, g[0]) > 10 and min(y1, g[3]) - max(y0, g[1]) > 10 and min(b, g[6]) - max(a, g[5]) > 0.1:
                    loi.append(f"cảnh {c['id']}: cú (dáng {g[4][3:]}) che chỗ đang phóng to: đổi \"ben\", giảm \"cuCao\", hoặc chọn vùng phóng thấp hơn chiều cao ảnh")
                    break
    for l in c.get("lop", []):
        if l["k"] == "khung" and l.get("trang"):  # ảnh, đoạn quay đặt tự do thì đo theo chữ thật trên ảnh (khuon_cu_ga.che_trang)
            x0, y0, x1, y1 = l["trang"]
            for g in cu:
                if min(x1, g[2]) - max(x0, g[0]) > DE_TRANG and min(y1, g[3]) - max(y0, g[1]) > DE_TRANG and min(l["den"], g[6]) - max(l["tu"], g[5]) > 0.1:
                    loi.append(f"cảnh {c['id']}: cú (dáng {g[4][3:]}) đứng đè lên chữ của trang web: để cú cao tối đa {int(CU_CHAN - y1 + DE_TRANG)} (bỏ \"cuCao\" thì máy tự đặt)")
                    break
    return loi

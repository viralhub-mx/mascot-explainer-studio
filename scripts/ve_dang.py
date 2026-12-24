#!/usr/bin/env python3
"""ve_dang.py — vẽ dáng cú MỚI cho kho dáng khuôn v6 (bước tạo asset theo tập). Mỗi dáng là PNG NGUYÊN CON, không tách bộ phận.

  VH_MODE=edit python scripts/ve_dang.py ve  <yeu_cau.json> --tho <thư mục nháp>     # tốn tiền: 2 ảnh / dáng (mỏ đóng, mỏ mở), vẽ xong máy kiểm luôn
  python scripts/ve_dang.py nap <yeu_cau.json> --tho <thư mục nháp>                  # chuẩn cỡ, vá mỏ, bản nhắm mắt, ghi assets/kho/dang.json

yeu_cau.json = {"<dáng>": {"ve": "mô tả dáng bằng tiếng Anh", "mo_ta": "tiếng Việt", "tip": [ngang, cao], "nhay": true}}
tip = điểm chạm (đầu ngón tay…) theo tỉ lệ chiều cao cú, tính từ giữa hai chân; bỏ trống thì máy lấy điểm xa nhất bên phải.
"""
import argparse
import base64
import hashlib
import io
import json
import math
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import doi_model as DM  # noqa: E402

HET_MAY_VE, MAY_NHIN_LOI = 3, 5  # mã trả của ve(): không máy nào vẽ được dáng đạt, tập phải dùng lại dáng có sẵn · chưa có máy nhìn để kiểm dáng vừa vẽ
PUB = ROOT / "remotion-app" / "public"
OUT = PUB / "mascot_v6"
KHO = ROOT / "assets" / "kho" / "dang.json"
C, FX, FY, H = 1000, 500, 960, 760
GIA_ANH = 0.17  # USD / ảnh, ước tính theo lần vẽ bộ dáng gốc; chỉ để chặn trần chi
REF = ["8_gavel", "7_warning", "11_sad"]
BASE = ("The reference images show ONE existing cartoon mascot: a scholar-judge owl. Draw exactly the SAME character in a NEW pose. "
        "Copy its design precisely: same head shape and ear tufts, same tan-brown feathers with small darker brow marks, same cream face, same thin round dark-brown glasses, "
        "same amber irises with big black pupils and white highlights, same small orange beak, same wide flat black graduation cap with an orange-red tassel hanging on the LEFT side of the picture, "
        "same black robe with orange-red collar and white pleated jabot, same brown feathered hands with short fingers, same small tail, same orange feet, same dark-brown outline thickness, same flat cel shading and colours, "
        "same body proportions (big head, small body). The whole character from cap to feet fits inside the picture with a small margin, pure white #FFFFFF background, no shadow, no ground, no text, no letters, "
        "no symbols floating around, no extra objects except those named. Beak CLOSED. NEW POSE: ")
MO_MO = ("Redraw this picture EXACTLY as it is, pixel for pixel: same pose, same size, same position, same lines, same colours, pure white background. The ONLY change: the beak is now OPEN, talking: "
         "the upper beak stays where it is, the lower beak drops a little and a small dark-brown mouth opening with a hint of pink tongue shows between them. Nothing else changes.")


def _png(im: Image.Image) -> bytes:
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def _nen_trang(p: Path, k: int = 1) -> Image.Image:
    i = Image.open(p).convert("RGBA")
    if k == 1:
        s = Image.new("RGB", i.size, "white")
        s.paste(i, (0, 0), i)
        return s
    i = i.resize((i.width * k, i.height * k), Image.LANCZOS)
    s = Image.new("RGB", (1024, 1100), "white")
    s.paste(i, ((1024 - i.width) // 2, 25), i)
    return s


def _goi(m, prompt: str, imgs: list[bytes]) -> Image.Image:
    """1 ảnh từ 1 máy vẽ của bước "ve_dang" (config/model_buoc.json)"""
    import gen_image as G
    if m.cong_cu == "9router_anh":
        anh = Image.open(io.BytesIO(G.goi_9router(m, {"prompt": prompt, "size": "1024x1024", "quality": DM.muc("ve_dang"), "images": ["data:image/png;base64," + base64.b64encode(b).decode() for b in imgs]})))
    else:
        anh = (DM.ve_anh_agy if m.cong_cu == "agy_anh" else DM.ve_anh_grok)(m, prompt + " Square 1:1 picture.", imgs)
    return anh.convert("RGBA")


def _nhap(tho: Path, may: str, v: dict, n: str) -> Path:
    """thư mục nháp riêng cho từng máy vẽ và từng lời tả: đổi lời tả thì vẽ lại, không lấy nhầm ảnh cũ"""
    return tho / f"{may}_{hashlib.sha1(v['ve'].encode()).hexdigest()[:8]}_{n}"


def ve_mot(n: str, v: dict, tho: Path, refs: list[bytes]) -> str:
    """1 dáng: vẽ mỏ đóng + mỏ mở bằng cùng một máy rồi kiểm; hết hạn mức hoặc trượt kiểm thì sang máy kế -> tên model đã vẽ"""
    def lam(m):
        d = _nhap(tho, m.khoa, v, n)
        d.mkdir(parents=True, exist_ok=True)
        a, b, truot = d / f"{n}_closed.png", d / f"{n}_open.png", d / "truot.txt"
        if truot.exists():  # chính hình này đã trượt ở lượt trước: không vẽ lại, không trả tiền lần nữa
            raise DM.LoiModel(DM.KHONG_DAT, truot.read_text(encoding="utf-8"))
        if not a.exists():
            _goi(m, BASE + v["ve"], refs).save(a)
        if not b.exists():
            _goi(m, MO_MO, [_png(_nen_trang(a))]).save(b)
        loi = kiem_dang(n, d)
        if loi:
            truot.write_text(loi, encoding="utf-8")
            raise DM.LoiModel(DM.KHONG_DAT, loi)
        for f in (b, a):
            shutil.copy2(f, tho / f.name)
        (tho / f"{n}.may.json").write_text(json.dumps({"may": m.khoa, "ten": m["ten"], "id": m["id"]}, ensure_ascii=False), encoding="utf-8")
        return m["id"]
    return DM.chay_buoc("ve_dang", lam, so=DM.so_tap(), ten=n)


def may_ve(n: str, tho: Path) -> dict:
    """máy đã vẽ bản đạt của dáng; nháp đời cũ không ghi thì là máy chính"""
    f = tho / f"{n}.may.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def so_anh_tra_tien(n: str, v: dict, tho: Path) -> int:
    """số ảnh của dáng này do máy vẽ chính (tính tiền theo ảnh) vẽ ra, kể cả bản trượt"""
    return len(list(_nhap(tho, DM.chinh("ve_dang").khoa, v, n).glob("*.png")))


def ve(yc: dict, tho: Path, tran: float = math.inf) -> int:
    """vẽ từng dáng tới khi có bản qua hết các bước kiểm; dáng đã có bản đạt thì bỏ qua (không trả tiền 2 lần)"""
    tho.mkdir(parents=True, exist_ok=True)
    can = [n for n in yc if not (tho / f"{n}_open.png").exists()]
    n_anh = sum(max(0, 2 - so_anh_tra_tien(n, yc[n], tho)) for n in can)
    uoc = n_anh * GIA_ANH
    print(f"[DANG] {len(can)} dáng, {n_anh} ảnh, ước {uoc:.2f} USD" + (f" (trần {tran:.2f})" if math.isfinite(tran) else ""))
    if uoc > tran:
        print("[DANG] vượt trần chi: DỪNG, hỏi Sếp")
        return 4
    if not can:
        return 0
    refs = [_png(_nen_trang(PUB / "mascot" / f"mascot_{r}_closed.png", 3)) for r in REF]
    loi, het, nhin = [], [], []

    def mot(n):
        try:
            print("  xong", n, "bằng", ve_mot(n, yc[n], tho, refs), flush=True)
        except DM.DungModel as e:
            (nhin if e.buoc != "ve_dang" else het if e.cach_khac else loi).append(n)
            print("  CHƯA KIỂM ĐƯỢC" if e.buoc != "ve_dang" else "  KHÔNG MÁY NÀO VẼ ĐẠT" if e.cach_khac else "  LỖI", n, str(e)[:400], flush=True)
        except Exception as e:  # noqa: BLE001 — một dáng hỏng không làm mất dáng khác
            loi.append(n)
            print("  LỖI", n, type(e).__name__, str(e)[:160], flush=True)
    with ThreadPoolExecutor(2) as x:
        list(x.map(mot, can))
    return MAY_NHIN_LOI if nhin else 1 if loi else HET_MAY_VE if het else 0


# ---------------------------------------------------------------- chuẩn cỡ
def _doc(p: Path) -> np.ndarray:
    from prepare_mascot import decontaminate, outer_white_alpha
    a = np.array(Image.open(p).convert("RGBA"))
    if (a[..., 3] > 250).mean() > .97 or a[2, 2, 3] > 250:
        a = decontaminate(a[..., :3], outer_white_alpha(a[..., :3]))
    a[a[..., 3] < 12] = 0
    _, lab, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > 12).astype(np.uint8))
    a[lab != 1 + int(np.argmax(st[1:, 4]))] = 0  # bỏ bụi rời
    return a


def _tren_trang(a):
    k = a[..., 3:].astype(float) / 255
    return (a[..., :3] * k + 255 * (1 - k)).astype(np.uint8)


def _neo(a):
    """giữa hai chân, đáy chân, chóp mũ"""
    al = a[..., 3] > 128
    ys = np.where(al.any(1))[0]
    foot = ys.max()
    hsv = cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2HSV)
    h = foot - ys.min()
    org = al & (hsv[..., 0] > 12) & (hsv[..., 0] < 27) & (hsv[..., 1] > 150) & (hsv[..., 2] > 190)
    org[:foot - int(.075 * h)] = False
    xs = np.where(org.any(0))[0]
    fx = (xs.min() + xs.max()) / 2 if len(xs) else np.where(al.any(0))[0].mean()
    w = int(.12 * h)
    return fx, foot, np.where(al[:, max(0, int(fx) - w):int(fx) + w].any(1))[0].min()


def _ap(z, m):
    p = z.astype(np.float32)
    p[..., :3] *= p[..., 3:] / 255
    k = cv2.warpAffine(p, np.float32(m), (C, C), flags=cv2.INTER_AREA if m[0][0] < 1 else cv2.INTER_CUBIC)
    al = np.clip(k[..., 3:], 0, 255)
    return np.dstack([np.clip(k[..., :3] / np.maximum(al / 255, 1e-3), 0, 255), al]).astype(np.uint8)


def chuan(n: str, tho: Path) -> tuple[np.ndarray, np.ndarray, dict]:
    from mascot_pair_qc import check_pair
    a, b = _doc(tho / f"{n}_closed.png"), _doc(tho / f"{n}_open.png")
    fx, fy, top = _neo(a)
    s = H / (fy - top)
    A = _ap(a, [[s, 0, FX - s * fx], [0, s, FY - s * fy]])
    bx, by, bt = _neo(b)
    t = H / (by - bt)
    B = _ap(b, [[t, 0, FX - t * bx], [0, t, FY - t * by]])
    g = lambda z: cv2.GaussianBlur(cv2.cvtColor(_tren_trang(z), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255, (0, 0), 2)
    _, W = cv2.findTransformECC(g(A), g(B), np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE, (3, 300, 1e-7), None, 1)
    B = cv2.warpAffine(B, W, (C, C), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    d = (np.abs(_tren_trang(A).astype(int) - _tren_trang(B)).max(2) > 60).astype(np.uint8)
    d = cv2.morphologyEx(d, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    z = np.zeros_like(d)
    z[430:660, 380:650] = 1
    _, _, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(d * z, np.ones((9, 9), np.uint8)))
    x, y, w, h = st[1 + int(np.argmax(st[1:, 4])), :4]
    mk = np.zeros((C, C), np.float32)
    cv2.ellipse(mk, (int(x + w / 2), int(y + h / 2)), (int(w / 2 + 7), int(h / 2 + 7)), 0, 0, 360, 1, -1)
    mk = cv2.GaussianBlur(mk, (0, 0), 2.2)[..., None]
    P = A.copy()
    P[..., :3] = (A[..., :3] * (1 - mk) + B[..., :3] * mk).astype(np.uint8)
    r, _ = check_pair(A, P)
    return A, P, r


# ---------------------------------------------------------------- kiểm dáng vừa vẽ: máy vẽ nào cũng qua đúng các bước này
HOI_CU = """Ảnh 1 là 3 hình của MỘT con cú hoạt hình có sẵn (cú gốc). Ảnh 2 là một dáng MỚI vừa vẽ, đặt trên nền xanh. Kiểm ảnh 2:
- "dung_cu_goc": có đúng là cùng nhân vật không: mặt kem, lông nâu, kính tròn, mắt hổ phách, mỏ cam nhỏ, mũ cử nhân đen có tua cam đỏ, áo choàng đen cổ cam đỏ có diềm trắng, chân cam, nét viền và lối tô phẳng, tỉ lệ đầu to thân nhỏ. Khác tư thế, nét mặt hay đồ cầm tay là BÌNH THƯỜNG. Chỉ false khi thiếu hoặc sai hẳn một chi tiết trên, hoặc đổi lối vẽ.
- "nen_sach": quanh cú không còn mảng nền trắng, bóng đổ, viền trắng dày hay vật thừa sót lại. Phần trắng thuộc về cú (tròng mắt, diềm áo) không tính.
- "nguyen_con": đủ đầu, thân, hai tay hoặc cánh, hai chân, dính liền nhau; không thừa tay, không cụt, không bộ phận hay đồ vật nào lơ lửng rời khỏi cú.
Trả JSON: {"dung_cu_goc": true, "nen_sach": true, "nguyen_con": true, "ly_do": "một câu, nêu chỗ sai nếu có"}"""
MUC_CU = {"dung_cu_goc": "không đúng cú gốc", "nen_sach": "nền chưa sạch", "nguyen_con": "cú không nguyên con"}


def _hinh_tho(p: Path) -> str:
    """soi hình thô TRƯỚC khi máy bỏ bụi rời: nền phải trắng tới mép, cú phải là một khối. "" = đạt"""
    from prepare_mascot import outer_white_alpha
    a = np.array(Image.open(p).convert("RGBA"))
    al = a[..., 3] if a[2, 2, 3] < 12 else outer_white_alpha(a[..., :3])
    al = al > 40
    vien = np.concatenate([al[:3].ravel(), al[-3:].ravel(), al[:, :3].ravel(), al[:, -3:].ravel()])
    if not al.any() or vien.mean() > .01:
        return "nền không trắng sạch tới mép, hoặc cú chạm mép ảnh"
    _, _, st, _ = cv2.connectedComponentsWithStats(al.astype(np.uint8))
    s = np.sort(st[1:, 4])[::-1]
    return "cú bị tách làm nhiều mảnh" if len(s) > 1 and s[1] > .03 * s[0] else ""


def _soi_cu(A: np.ndarray, n: str) -> str:
    """máy nhìn (bước 8) so dáng mới với cú gốc. "" = đạt. Không có ai nhìn thì ném DungModel, không tự cho qua"""
    goc = Image.new("RGB", (3 * 512, 550), "white")
    for i, r in enumerate(REF):
        goc.paste(_nen_trang(PUB / "mascot" / f"mascot_{r}_closed.png", 3).resize((512, 550)), (i * 512, 0))
    k = A[..., 3:].astype(float) / 255
    moi = Image.fromarray((A[..., :3] * k + np.array([120, 170, 215]) * (1 - k)).astype(np.uint8))
    for _ in (1, 2):
        kq = DM.nhin(HOI_CU, [goc, moi], canh=(1024, 1000), ten=f"dáng {n}")
        if all(isinstance(kq.get(x), bool) for x in MUC_CU):
            sai = [v for x, v in MUC_CU.items() if not kq[x]]
            return f"{', '.join(sai)}: {str(kq.get('ly_do'))[:200]}" if sai else ""
    raise DM.DungModel("kiem_anh", [("máy nhìn", "không trả đủ 3 mục kiểm dáng cú, đã hỏi 2 lần")], DM.LA)


def _kiem_hinh(n: str, tho: Path) -> tuple[str, tuple | None]:
    """các bước kiểm không cần máy nhìn -> (lỗi, kết quả chuan)"""
    for s in ("closed", "open"):
        e = _hinh_tho(tho / f"{n}_{s}.png")
        if e:
            return f"{e} (mỏ {'đóng' if s == 'closed' else 'mở'})", None
    try:
        A, P, r = chuan(n, tho)
    except (cv2.error, ValueError, IndexError) as e:
        return f"không khớp được bản mỏ đóng với bản mỏ mở ({type(e).__name__})", None
    if not r["ok"]:
        return f"cặp mỏ {r.get('reason', '')}", None
    ys, xs = np.where(A[..., 3] > 40)
    if xs.min() < 4 or xs.max() > C - 5 or ys.min() < 4:
        return "cú bị cắt ở mép ảnh", None
    return "", (A, P, r)


def kiem_dang(n: str, tho: Path) -> str:
    """"" = đạt. Hình thô, cặp mỏ, mép ảnh, rồi mới tới máy nhìn (tốn lượt gọi)"""
    e, kq = _kiem_hinh(n, tho)
    return e or _soi_cu(kq[0], n)


# ---------------------------------------------------------------- bản nhắm mắt (chớp): chỉ khác bên trong 2 tròng kính
_G = np.linspace(0, 2 * np.pi, 120, endpoint=False)


def _kinh(a, dau=((420, 498), (586, 498))):
    g = cv2.GaussianBlur(cv2.cvtColor(_tren_trang(a), cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.5)
    out = []
    for x0, y0 in dau:
        best = (1e9, x0, y0, 62)
        for rng, st, rr in ((45, 3, 12), (3.5, .7, 3), (.8, .25, 1)):
            _, bx, by, br = best
            rs = np.arange(-rr, rr + .01, max(.5, st / 2))
            for dx in np.arange(-rng, rng + .01, st):
                for dy in np.arange(-rng, rng + .01, st):
                    X = (bx + dx + np.outer(rs + br, np.cos(_G))).astype(np.float32)
                    Y = (by + dy + np.outer(rs + br, np.sin(_G))).astype(np.float32)
                    v = np.minimum(cv2.remap(g, X, Y, cv2.INTER_LINEAR), 150).mean(1)
                    k = int(v.argmin())
                    if v[k] < best[0]:
                        best = (float(v[k]), bx + dx, by + dy, br + rs[k])
        out.append(best[1:] + (best[0],))
    return out


def _dia(cx, cy, r):
    yy, xx = np.mgrid[:C, :C]
    return np.clip(r - np.hypot(xx - cx, yy - cy) + .5, 0, 1)[..., None]


def nham(a, L):
    b, v, K = a.astype(np.float32).copy(), [], 4
    for cx, cy, r, _ in L:
        p = a[_dia(cx, cy, r * .8)[..., 0] > .5][:, :3]
        v.append(p[(p.min(1) > 185) & (p[:, 0] > 240) & (p[:, 2] < 235)])
    c = np.median(np.concatenate(v), 0)
    for n, (cx, cy, r, _) in enumerate(L):
        w = _dia(cx, cy, r - 5.2)
        b[..., :3] = b[..., :3] * (1 - w) + c * w
        im = Image.new("L", (C * K, C * K), 0)
        d = ImageDraw.Draw(im)
        t = [((cx + u * r * .60) * K, (cy + r * .10 + (1 - u * u) * r * .26) * K) for u in np.linspace(-1, 1, 60)]
        d.line(t, fill=255, width=int(5.6 * K), joint="curve")
        for e in (t[0], t[-1]):
            d.ellipse([e[0] - 2.8 * K, e[1] - 2.8 * K, e[0] + 2.8 * K, e[1] + 2.8 * K], fill=255)
        g = np.array(im.resize((C, C), Image.LANCZOS)).astype(np.float32)[..., None] / 255
        b[..., :3] = b[..., :3] * (1 - g) + np.array([38, 24, 18]) * g
    return np.clip(b, 0, 255).astype(np.uint8)


def nap(yc: dict, tho: Path, nguon: str) -> int:
    kho = json.loads(KHO.read_text(encoding="utf-8"))
    hong = 0
    for n, v in yc.items():
        loi, kq = _kiem_hinh(n, tho)
        if loi:
            print(f"  LOẠI {n}: {loi}")
            hong += 1
            continue
        A, P, _ = kq
        ys, xs = np.where(A[..., 3] > 40)
        Image.fromarray(A).save(OUT / f"{n}_closed.png", optimize=True)
        Image.fromarray(P).save(OUT / f"{n}_open.png", optimize=True)
        co_nhay = False
        if v.get("nhay", True):
            L = _kinh(A, [tuple(q) for q in v["kinh"]] if v.get("kinh") else ((420, 498), (586, 498)))
            co_nhay = max(q[3] for q in L) < 110 and abs(L[0][2] - L[1][2]) < 14
            if co_nhay:
                for st, im in (("closed", A), ("open", P)):
                    Image.fromarray(nham(im, L)).save(OUT / f"{n}_nhay_{st}.png", optimize=True)
        i = int(np.argmax(np.where(ys < FY - .25 * H, xs, 0)))
        tip = v.get("tip") or [round((int(xs[i]) - FX) / H, 3), round((FY - int(ys[i])) / H, 3)]
        kho["dang"][n] = dict(src=f"mascot_v6/{n}", w=C, h=C, fx=FX, fy=FY, fig=H, mo_ta=v["mo_ta"], tip=tip, mo_mo=True, nguon=nguon + (f" ({may['ten']})" if (may := may_ve(n, tho)) else ""), **({"nhay": f"mascot_v6/{n}_nhay"} if co_nhay else {}))
        print(f"  nạp {n}: chạm {tip}, chớp mắt {'có' if co_nhay else 'KHÔNG (dò kính không chắc)'}")
    KHO.write_text(json.dumps(kho, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if hong else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("viec", choices=["ve", "nap"])
    ap.add_argument("yeu_cau")
    ap.add_argument("--tho", required=True)
    ap.add_argument("--tran", type=float, default=math.inf, help="trần chi USD cho lần vẽ này; không đặt = không trần")
    ap.add_argument("--nguon", default="vẽ AI theo dáng gốc")
    a = ap.parse_args()
    yc = json.loads(Path(a.yeu_cau).read_text(encoding="utf-8"))
    sys.exit(ve(yc, Path(a.tho), a.tran) if a.viec == "ve" else nap(yc, Path(a.tho), a.nguon))


if __name__ == "__main__":
    main()

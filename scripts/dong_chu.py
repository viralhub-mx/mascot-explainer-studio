#!/usr/bin/env python3
"""dong_chu.py — chỗ từng dòng chữ trên ảnh chụp trang web, để mép khung hình và khung tô sáng rơi vào khe giữa hai dòng (27/12/2026).

Lúc chụp, doan_phim.chup ghi cạnh ảnh một file <ảnh>.dong.json: {"sha", "rong": bề ngang trang lúc chụp (px),
"dong": [[x0, y0, x1, y1, cỡ chữ px], …] theo phần của ảnh, "vung": [x, y, rộng, cao] đoạn chứa chữ cần xem}.
Ảnh không có file đó (tập đã dựng, ảnh tự đặt) hoặc ảnh đã đổi: mọi hàm trả None và cảnh dựng y như trước.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

RUT = 0.06      # hộp chữ của trình duyệt cao hơn nét chữ: bớt mỗi đầu chừng này
TROI = (0.03, 0.02, 0.012, 0.005)  # ảnh trôi dần lúc đứng: thử biên độ lớn trước
VIEN = (5, 9)   # nét khung tô sáng: mỏng nhất, dày nhất
HO = 12         # khung tô cách chữ tối đa bấy nhiêu px khi xung quanh trống
GOC_Y = 0.45    # tâm trôi theo chiều cao khung (cùng số với man_hinh.tsx, anh_lon.tsx)


def file_kem(anh: Path) -> Path:
    return anh.with_name(anh.name + ".dong.json")


def _sha(anh: Path) -> str:
    return hashlib.sha1(anh.read_bytes()).hexdigest()[:16]


def ghi(anh: Path, kq: dict, rong: int, mep: int = 0) -> None:
    file_kem(anh).write_text(json.dumps(dict(sha=_sha(anh), rong=rong, dong=kq["dong"], **({"mep": mep} if mep else {}), **({"vung": kq["vung"]} if kq.get("vung") else {})), ensure_ascii=False), encoding="utf-8")


def doc(anh: Path) -> dict | None:
    try:
        d = json.loads(file_kem(anh).read_text(encoding="utf-8"))
        return d if d.get("dong") and d["sha"] == _sha(anh) else None
    except (OSError, ValueError, KeyError):
        return None


def hang(d: dict, ih: float) -> list[list[float]]:
    """các hàng chữ theo chiều cao, px của ảnh; dòng chồng nhau (nhiều cột) gộp làm một"""
    out: list[list[float]] = []
    for a, b in sorted((x[1] * ih + RUT * (x[3] - x[1]) * ih, x[3] * ih - RUT * (x[3] - x[1]) * ih) for x in d["dong"]):
        if out and a < out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def cat(hs: list, a: float, b: float) -> bool:
    """mép đi từ a tới b (lúc ảnh trôi) có chạm hàng chữ nào không"""
    return any(p < b and q > a for p, q in hs)


def mep(oy: float, k: float, fh: float, day: float, troi: float) -> tuple[tuple[float, float], tuple[float, float]]:
    """mép trên, mép dưới của khung nhìn, px của ảnh: mỗi mép một khoảng vì ảnh trôi. day: phần đáy khung bị dải đặc che"""
    g, s = GOC_Y * fh, 1 + troi
    f = lambda y, z: (g + (y - g) / z - oy) / k  # noqa: E731
    return (f(0, 1), f(0, s)), (f(fh - day, s), f(fh - day, 1))


def may_quay(d: dict, iw: float, ih: float, fw: float, fh: float, cam: list, vung: list | None = None, *, day: float = 0, che: float = 0, rong_k: tuple = (1.0, 1.0)) -> tuple[list, float] | None:
    """nhích cam = [k, ox, oy] ít nhất để hai mép khung rơi vào khe giữa hai dòng. vung: [x0, y0, x1, y1] px của ảnh, phải nằm trọn trong khung và trên phần cú đứng (che).
    rong_k: được đổi độ phóng trong khoảng nào. -> ([k, ox, oy], biên độ trôi), None = không có chỗ nào vừa"""
    hs, (k0, ox0, oy0) = hang(d, ih), cam
    kin, giua = max(fw / iw, fh / ih), (fw / 2 - ox0) / k0
    ks = sorted({max(kin, k0 * (rong_k[0] + (rong_k[1] - rong_k[0]) * i / 24)) for i in range(25)} | {k0}, key=lambda k: abs(k - k0))
    for troi in TROI:
        tot = None
        for k in ks:
            thap = min(0.0, fh - ih * k)
            for i in range(0, 161, 2):
                for oy in {oy0 + i, oy0 - i}:
                    oy = min(0.0, max(thap, oy))
                    diem = abs(k / k0 - 1) * fh + abs(oy - oy0)
                    if tot and diem >= tot[0]:
                        continue
                    if vung and (vung[1] * k + oy < 14 or vung[3] * k + oy > fh - max(day, che) - 14):
                        continue
                    tren, duoi = mep(oy, k, fh, day, troi)
                    if (oy < 0 and cat(hs, tren[0] - 1 / k, tren[1] + 1 / k)) or (oy == 0 and cat(hs, 0.5, tren[1] + 1 / k)) or cat(hs, duoi[0] - 1 / k, min(ih - 0.5, duoi[1] + 1 / k)):
                        continue
                    tot = (diem, k, oy)
        if tot:
            _, k, oy = tot
            return [round(k, 5), round(min(0, max(fw - iw * k, fw / 2 - giua * k)), 1), round(oy, 1)], troi
    return None


def vua_the(d: dict, iw: float, ih: float, fw: float, fh: float) -> tuple[list, float]:
    """ảnh trang nằm trong một thẻ nhỏ (fw × fh, phần trong viền): [k, ox, oy] và biên độ trôi sao cho không mép nào cắt ngang dòng chữ.
    Không có chỗ nào vừa thì thu cho thấy trọn ảnh, đứng yên"""
    k = max(fw / iw, fh / ih)
    r = may_quay(d, iw, ih, fw, fh, [k, (fw - iw * k) / 2, (fh - ih * k) / 2], rong_k=(1.0, 1.06))
    if r:
        return r
    k = min(fw / iw, fh / ih)
    return [round(k, 5), round((fw - iw * k) / 2, 1), round((fh - ih * k) / 2, 1)], 0.0


def khit(d: dict, iw: float, ih: float, vung: list[float], k: float) -> tuple[list[float], float]:
    """khung tô sáng [x0, y0, x1, y1] (px của ảnh, mép NGOÀI của nét) nới hoặc co về khe giữa hai dòng gần nhất, và độ dày nét (px màn hình). Dòng nào quá nửa nằm trong thì lấy cả dòng"""
    x0, y0, x1, y1 = vung
    hs = hang(d, ih)
    trong = [h for h in hs if min(h[1], y1) - max(h[0], y0) >= 0.5 * (h[1] - h[0])]
    if not trong:  # vùng chỉ có hình, hoặc chỉ chạm mép chữ: co vào cho khỏi cắt
        for a, b in hs:
            if a < y0 < b:
                y0 = b
            if a < y1 < b:
                y1 = a
        return ([x0, y0, x1, y1], VIEN[1]) if y1 - y0 > 8 else (vung, VIEN[1])
    dau, cuoi = trong[0][0], trong[-1][1]
    tren = max([b for _, b in hs if b <= dau], default=-1e9)
    duoi = min([a for a, _ in hs if a >= cuoi], default=1e9)
    khe = (dau - tren) * k, (duoi - cuoi) * k
    net = max(VIEN[0], min(VIEN[1], *khe))
    mep_ = [min(g / 2 + net / 2, HO + net) / k for g in khe]
    # vùng người viết khai rộng hơn chữ (có cả hình): giữ mép đó nếu nó không chạm dòng nào
    y0n = y0 if tren < y0 < dau - mep_[0] and (dau - y0) * k > HO else dau - mep_[0]
    y1n = y1 if cuoi + mep_[1] < y1 < duoi and (y1 - cuoi) * k > HO else cuoi + mep_[1]
    ds = [x for x in d["dong"] if dau - 1 <= (x[1] + x[3]) / 2 * ih <= cuoi + 1]
    ho = (HO + net) / k
    return [max(0.0, min(x0, min(x[0] for x in ds) * iw - ho)), y0n, min(iw, max(x1, max(x[2] for x in ds) * iw + ho)), y1n], round(net, 1)


def co_chu(d: dict, vung: list[float] | None, rong_man: float) -> float | None:
    """cỡ chữ (px trên điện thoại rộng 390) của dòng nhỏ nhất trong vùng [x, y, rộng, cao] theo phần, khi trang rộng `rong_man` px trên khung 1080"""
    ds = [x[4] for x in d["dong"] if not vung or vung[1] - 0.002 <= (x[1] + x[3]) / 2 <= vung[1] + vung[3] + 0.002]
    return round(min(ds) * rong_man / d["rong"] * 390 / 1080, 1) if ds else None

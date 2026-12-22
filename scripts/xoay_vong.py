#!/usr/bin/env python3
"""xoay_vong.py — MÁY XOAY VÒNG của khuôn v5 (Đợt 2, mục 2.3 + 2.5).

Trong episode.json ghi "kieu": "auto" cho thẻ hienThi / khungCuoi; máy chọn kiểu:
  - chỉ trong các kiểu đủ dữ liệu trên thẻ (ảnh, logo, số, chữ che…), đứng được bố cục đã khai và làm được việc của cú;
  - ưu tiên kiểu ít dùng nhất trong tập này và 2 tập liền trước (kho dấu vân tay chung), không lặp kiểu ngay cảnh trước;
  - khung cuối: tránh khung của 2 tập liền trước.
Kết quả ghi vào _active/<id>/xoay_vong.json và giữ nguyên ở các lần dựng sau (đổi thẻ mới chọn lại), để dựng lại không bị đổi hình.

  VH_MODE=edit python scripts/xoay_vong.py episodes/<id>/episode.json     # xem máy sẽ chọn gì, không ghi
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bang_so import BS  # noqa: E402
from khuon import KHUNG_CUOI, KIEU, KhuonError, VIEC_KIEU  # noqa: E402


def _the_auto(ep: dict):
    for seg in ep["segments"]:
        for i, ph in enumerate(seg["phrases"]):
            for c in (ph.get("cards") or []) + (ph.get("addCards") or []):
                if c.get("type") in ("hienThi", "khungCuoi"):
                    yield f"{seg['id']}#{i}:{c.get('key') or c['type']}", ph, c


def hop(c: dict, ph: dict, ep: dict) -> list[str]:
    """các kiểu dựng được từ dữ liệu của thẻ"""
    bang = KIEU if c["type"] == "hienThi" else KHUNG_CUOI
    bc = ph.get("boCuc") or ep.get("boCuc")
    viec = (ph.get("cuLam") or {}).get("viec")
    viec = None if viec == "auto" else viec
    out = []
    for k, q in bang.items():
        if any(not c.get(f) for f in q["can"]) or (bc and bc not in q["bo_cuc"]) or (viec and viec not in VIEC_KIEU[k]):
            continue
        if k == "chong_anh" and not (len(c["items"]) in (2, 3) and all(i.get("image") and i.get("nhan") for i in c["items"])):
            continue
        if k == "khung_may" and not all(i.get("text") for i in c["items"]):
            continue
        if k == "go_bua" and ph is not ep["segments"][-1]["phrases"][0]:  # búa chỉ gõ ngay trước câu mời, câu đầu của phần cuối
            continue
        out.append(k)
    return out


def chon(ep: dict, truoc: list[dict]) -> dict[str, str]:
    """{chỗ: kiểu}. truoc = dấu vân tay các tập trước, mới nhất trước"""
    gan = truoc[:int(BS["chong_lap"]["so_tap_truoc"])]
    cu = Counter(k for p in gan for k in p.get("displays") or [])
    cuoi = [str(p.get("end_frame") or "") for p in gan]
    dung, kq, lien = Counter(c["kieu"] for _, _, c in _the_auto(ep) if c.get("kieu") not in (None, "auto")), {}, None
    for cho, ph, c in _the_auto(ep):
        k = c.get("kieu")
        if k in (None, "auto"):
            ds = hop(c, ph, ep)
            if not BS["cu"]["bua"].get("tu_chon"):  # Sếp chốt 22/12/2026: búa signature của khuôn v6; kiểu gõ vào khung chữ chỉ còn khi tập ghi rõ "go_bua"
                ds = [x for x in ds if x != "go_bua"] or ds
            if not ds:
                raise KhuonError(f"{cho}: không kiểu nào đủ dữ liệu; xem docs/KHUON_V5.md mục 5 để biết mỗi kiểu cần gì")
            def diem(x):
                bam = hashlib.sha1(f"{ep['id']}|{cho}|{x}".encode()).hexdigest()
                if c["type"] == "khungCuoi":
                    vt = [i for i, e in enumerate(cuoi) if e == f"khungCuoi:{x}"]
                    return (len(vt) > 0, -(vt[0] if vt else 9), bam)
                return (x == lien, 2 * dung[x] + cu[x], bam)
            k = kq[cho] = min(ds, key=diem)
            dung[k] += 1
        if c["type"] == "hienThi":
            lien = k
    return kq


def dien_viec(ep: dict) -> None:
    """"cuLam": {"viec": "auto"} -> động tác hợp kiểu thẻ mà video chưa dùng; hết động tác mới thì thẻ tự chạy, cú đứng dưới"""
    dung = {(ph.get("cuLam") or {}).get("viec") for s in ep["segments"] for ph in s["phrases"]} - {None, "auto"}
    if any(c.get("kieu") == "go_bua" for _, _, c in _the_auto(ep)):
        dung.add("bua")
    for cho, ph, c in _the_auto(ep):
        cl = ph.get("cuLam")
        if not cl or cl.get("viec") != "auto":
            continue
        ds = [v for v in VIEC_KIEU[c["kieu"]] if v not in dung and (v not in ("hat", "xe") or c.get("che"))]
        if ds and len(dung) < BS["cu"]["tuong_tac_toi_da"]:
            cl["viec"] = ds[0]
            dung.add(ds[0])
        else:
            ph["tuLam"] = {k: v for k, v in ph.pop("cuLam").items() if k != "viec"}


def dien(ep: dict, noi_ghi: Path | None = None) -> dict[str, str]:
    """điền kiểu vào ep (sửa tại chỗ); nhớ lựa chọn ở noi_ghi"""
    ds = [(cho, ph, c) for cho, ph, c in _the_auto(ep) if c.get("kieu") in (None, "auto")]
    if not ds:
        dien_viec(ep)
        return {}
    dau = hashlib.sha1(json.dumps([[cho, sorted(k for k, v in c.items() if v), (ph.get("cuLam") or {}).get("viec"), ph.get("boCuc")] for cho, ph, c in ds]).encode()).hexdigest()
    luu = {}
    if noi_ghi and noi_ghi.exists():
        luu = json.loads(noi_ghi.read_text(encoding="utf-8"))
    if luu.get("dau") != dau:
        import anti_repeat as ar
        truoc = ar.previous({"id": ep["id"], "made_at": "9999"})
        luu = {"dau": dau, "chon": chon(ep, truoc), "so_voi": [p["id"] for p in truoc[:int(BS["chong_lap"]["so_tap_truoc"])]]}
        if noi_ghi:
            noi_ghi.parent.mkdir(parents=True, exist_ok=True)
            noi_ghi.write_text(json.dumps(luu, ensure_ascii=False, indent=1), encoding="utf-8")
    for cho, _, c in ds:
        c["kieu"] = luu["chon"][cho]
    dien_viec(ep)
    return luu["chon"]


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    e = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    for a, b in dien(e).items():
        print(f"{a:<40} {b}")

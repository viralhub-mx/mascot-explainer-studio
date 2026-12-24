#!/usr/bin/env python3
"""
so_lieu.py — SỐ LIỆU SAU KHI ĐĂNG (Sếp duyệt 24/12/2026): người đăng ghi tay số 48 giờ của 1 tập, máy đưa bản tóm tắt vào lời dặn người viết
lời và người chấm chủ đề. Script KHÔNG vào Facebook, chỉ nhận số người dùng gõ.

  VH_MODE=run python scripts/so_lieu.py ghi <id> --xem-qua-3s 41.5 --xem-trung-binh 19 --luot-xem 5200 --binh-luan 14 --chia-se 6 --luu 30 --vao-nhom 9
  VH_MODE=run python scripts/so_lieu.py xem

Số nào không có thì bỏ cờ đó: máy ghi trống (null), không ước. Đã ghi rồi mà cần sửa: thêm --sua, chỉ đổi số vừa gõ, bản trước giữ ở "truoc".
Nơi ghi (ngoài git): _so-lieu/<id>.json cạnh kho dấu vân tay _dau-van-tay (scripts/anti_repeat.py). VH_MODE=edit ghi vào _sandbox.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anti_repeat as AR  # noqa: E402

MUC = {"xem_qua_3s": ("xem qua 3 giây", "%"), "xem_trung_binh": ("xem trung bình", " giây"), "luot_xem": ("lượt xem", ""), "binh_luan": ("bình luận", ""),
       "chia_se": ("chia sẻ", ""), "luu": ("lưu", ""), "vao_nhom": ("vào nhóm", "")}
LE = ("xem_qua_3s", "xem_trung_binh")  # được có phần lẻ; còn lại là số đếm


def _kho() -> list[Path]:
    return [d.parent / "_so-lieu" for d in AR.kho_doc()]


def doc_het() -> list[dict]:
    """mọi tập đã có số, mới ghi đứng trước; tập có ở cả hai kho thì lấy kho ghi hiện tại"""
    ra: dict[str, dict] = {}
    for d in _kho():
        for f in sorted(d.glob("*.json")) if d.is_dir() else []:
            try:
                x = json.loads(f.read_text(encoding="utf-8"))
                ra[x["id"]] = x
            except (ValueError, KeyError, TypeError):
                print(f"[SO LIEU] bỏ qua file hỏng {f}", file=sys.stderr)
    return sorted(ra.values(), key=lambda x: str(x.get("luc")), reverse=True)


def ghi(ep_id: str, so: dict, gio: float = 48, sua: bool = False, ghi_chu: str = "") -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", ep_id):
        raise SystemExit(f"[SO LIEU] mã tập lạ: {ep_id!r}")
    so = {k: v for k, v in so.items() if k in MUC and v is not None}
    if not so:
        raise SystemExit("[SO LIEU] chưa có số nào để ghi")
    for k, v in so.items():
        if not math.isfinite(v) or v < 0 or (k == "xem_qua_3s" and v > 100) or (k not in LE and v != int(v)):
            raise SystemExit(f"[SO LIEU] {MUC[k][0]} = {v:g} không hợp lệ")
        so[k] = v if k in LE else int(v)
    f = _kho()[-1] / f"{ep_id}.json"
    cu = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    if cu and not sua:
        raise SystemExit(f"[SO LIEU] {ep_id} đã có số ({cu['luc']}); muốn đổi thì thêm --sua")
    vt = next((x for x in AR.all_fingerprints() if x.get("id") == ep_id), {})
    moi = {"id": ep_id, "luc": datetime.now().isoformat(timespec="seconds"), "gio_sau_dang": gio, "kieu_mo_dau": vt.get("hook_type") or (cu or {}).get("kieu_mo_dau"),
           "so": {k: so.get(k, ((cu or {}).get("so") or {}).get(k)) for k in MUC}, "ghi_chu": ghi_chu or (cu or {}).get("ghi_chu", "")}
    if cu:
        moi["truoc"] = [*cu.pop("truoc", []), cu]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(moi, ensure_ascii=False, indent=1), encoding="utf-8")
    return f


def _dong(x: dict) -> str:
    so = [f"{ten} {x['so'][k]:g}{dv}" for k, (ten, dv) in MUC.items() if (x.get("so") or {}).get(k) is not None]
    return f"- {x['id']} ({x.get('kieu_mo_dau') or 'chưa rõ kiểu mở đầu'}, sau {x.get('gio_sau_dang', 48):g} giờ): " + ", ".join(so) + (f". {x['ghi_chu']}" if x.get("ghi_chu") else "")


def tom_tat(n: int = 10) -> str:
    """đoạn chèn vào lời dặn; chưa có số nào thì trả chuỗi rỗng"""
    ds = [x for x in doc_het() if any(v is not None for v in (x.get("so") or {}).values())]
    if not ds:
        return ""
    theo: dict[str, list[float]] = {}
    for x in ds:
        if x.get("kieu_mo_dau") and x["so"].get("xem_qua_3s") is not None:
            theo.setdefault(x["kieu_mo_dau"], []).append(x["so"]["xem_qua_3s"])
    nhom = [f"{k} {sum(v) / len(v):.0f}% ({len(v)} tập)" for k, v in sorted(theo.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])) if len(v) > 1]
    return ("SỐ LIỆU SAU ĐĂNG CỦA CÁC TẬP TRƯỚC (người đăng ghi tay; ít tập nên chỉ để tham khảo, số trống là không có):\n" + "\n".join(_dong(x) for x in ds[:n])
            + ("\n- Xem qua 3 giây, trung bình theo kiểu mở đầu: " + ", ".join(nhom) if nhom else "")
            + "\nNghiêng về cách mở và loại chủ đề giữ được người xem hơn; không chép lại câu cũ, không nhắc các số này trong lời.")


def main():
    if not os.environ.get("VH_MODE"):
        sys.exit("[SO LIEU] thiếu VH_MODE (run | edit)")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="lenh", required=True)
    g = sub.add_parser("ghi")
    g.add_argument("id")
    for k, (ten, dv) in MUC.items():
        g.add_argument("--" + k.replace("_", "-"), type=float, help=ten + (f" ({dv.strip().replace('%', '%%')})" if dv else ""))
    g.add_argument("--gio", type=float, default=48, help="số lấy sau khi đăng bao nhiêu giờ (mặc định 48)")
    g.add_argument("--ghi-chu", default="")
    g.add_argument("--sua", action="store_true")
    sub.add_parser("xem")
    a = ap.parse_args()
    if a.lenh == "ghi":
        f = ghi(a.id, {k: getattr(a, k) for k in MUC}, a.gio, a.sua, a.ghi_chu)
        print(f"[SO LIEU] đã ghi {f}\n{_dong(json.loads(f.read_text(encoding='utf-8')))}")
        if not any(x.get("id") == a.id for x in AR.all_fingerprints()):
            print("[SO LIEU] lưu ý: tập này chưa có dấu vân tay, nên không biết kiểu mở đầu")
    else:
        print(tom_tat(1000) or "[SO LIEU] chưa có tập nào có số")


if __name__ == "__main__":
    main()

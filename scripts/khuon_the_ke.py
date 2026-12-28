#!/usr/bin/env python3
"""khuon_the_ke.py — khuôn the_ke: thẻ thông tin, không có nhân vật. Đổi canh.json (mốc chữ) + timings.json (mốc giọng) thành props cho remotion-app/src/the_ke.

  VH_MODE=edit python scripts/khuon_the_ke.py <canh.json> <timings.json> <voice trong public/> <props.json>

Mốc viết "câu:chữ", vd "6:bấm chọn" = lúc đọc cụm "bấm chọn" của câu 6; "6" = đầu câu 6. Mọi trường tên "luc" (kể cả trong danh sách) được đổi ra giây.
Cảnh: {"kieu", "cau": số hoặc [đầu, cuối], hoặc "tu": mốc}. Hai cảnh liền nhau không được cùng kiểu.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bang_so import BS  # noqa: E402

SO = BS["the_ke"]
KIEU = {"anh_tran", "luoi_logo", "ten_lon", "man_hinh", "buoc", "hang_khoa", "so_to", "hoa_don", "lenh", "hai_cot", "thanh_muc", "so_do", "moi_nhom"}
DUOI = 0.9  # giây hình còn đứng sau tiếng cuối


class LoiCanh(ValueError):
    pass


def _chu(w: str) -> str:
    return re.sub(r"[^\w%]+", "", w).casefold()


def giay(moc, caps: list[dict]) -> float:
    """"6:bấm chọn" -> giây bắt đầu đọc cụm đó; số thì giữ nguyên"""
    if isinstance(moc, (int, float)):
        return float(moc)
    so, _, cum = str(moc).partition(":")
    if not so.isdigit() or not 1 <= int(so) <= len(caps):
        raise LoiCanh(f"mốc «{moc}»: không có câu {so}")
    c = caps[int(so) - 1]
    if not cum:
        return c["start"]
    tim, ws = [_chu(x) for x in cum.split()], [_chu(w["w"]) for w in c["words"]]
    for i in range(len(ws) - len(tim) + 1):
        if ws[i:i + len(tim)] == tim:
            return c["words"][i]["start"]
    raise LoiCanh(f"mốc «{moc}»: câu {so} không có chữ «{cum}»")


def _doi(o, caps):
    if isinstance(o, dict):
        return {k: giay(v, caps) if k == "luc" else _doi(v, caps) for k, v in o.items()}
    return [_doi(x, caps) for x in o] if isinstance(o, list) else o


def xep_dong(ws: list[str], co: float, rong: float) -> int:
    """số dòng khi xếp chữ đậm vào bề rộng"""
    from khuon6 import rong_chu
    dong, cur = 1, ""
    for w in ws:
        t = f"{cur} {w}".strip()
        if cur and rong_chu(t, co) > rong:
            dong, cur = dong + 1, w
        else:
            cur = t
    return dong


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


def ghep(C: dict, timings: dict, voice: str) -> dict:
    caps = [c for s in timings["segments"] for c in s["captions"]]
    canh = []
    for c in C["canh"]:
        if c["kieu"] not in KIEU:
            raise LoiCanh(f"không có kiểu cảnh «{c['kieu']}»; có: {', '.join(sorted(KIEU))}")
        if canh and canh[-1]["kieu"] == c["kieu"]:
            raise LoiCanh(f"hai cảnh liền nhau cùng kiểu «{c['kieu']}»")
        t = giay(c["tu"], caps) if "tu" in c else giay(str(c["cau"][0] if isinstance(c["cau"], list) else c["cau"]), caps)
        canh.append({**_doi(c, caps), "t": round(max(0, t - 0.1), 3)})
    canh[0]["t"] = 0  # khung đầu tiên đã có đủ hình và chữ của câu 1
    het = round(timings["speechEnd"] + DUOI, 3)
    for a, b in zip(canh, canh[1:] + [dict(t=het)]):
        a["het"] = b["t"]
        if a["het"] <= a["t"]:
            raise LoiCanh(f"cảnh «{a['kieu']}» lúc {a['t']} s không có thời gian")
    phu = [k for c in caps for k in chia_khuc(c)]
    for a, b in zip(phu, phu[1:] + [dict(start=het)]):
        a["het"] = b["start"] - 0.04
    phu[0]["tu"] = 0
    tieng = [dict(f=f, t=round(giay(m, caps), 3), vol=v) for f, m, v in C.get("tieng", [])]
    return dict(the_ke=dict(canh=canh, phu=phu, dur=het, voice=voice, tieng=tieng))


def main():
    if os.environ.get("VH_MODE") not in ("run", "edit"):
        sys.exit("[THẺ KỂ] cần VH_MODE=run hoặc VH_MODE=edit")
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    canh, tim, voice, ra = sys.argv[1:]
    try:
        P = ghep(json.loads(Path(canh).read_text(encoding="utf-8")), json.loads(Path(tim).read_text(encoding="utf-8")), voice)
    except LoiCanh as e:
        sys.exit(f"[THẺ KỂ] LỖI: {e}")
    Path(ra).write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[THẺ KỂ] {len(P['the_ke']['canh'])} cảnh, {len(P['the_ke']['phu'])} khúc phụ đề, {P['the_ke']['dur']} giây")


if __name__ == "__main__":
    main()

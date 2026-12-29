#!/usr/bin/env python3
"""giu_anh.py — lượt sửa chỉ được đổi hình của câu BỊ NÊU; câu khác đổi ảnh thì máy trả lại (27/12/2026).

Trước đây mỗi lượt sửa tiện tay thay luôn ảnh của câu không ai chê: phải tìm, chấm lại ảnh mới, rồi ảnh mới lại lạc câu, tập kéo tới 85 phút.
So canh.json trước và sau lượt sửa theo từng cảnh. Chữ, dáng cú, mốc giờ, máy quay của cảnh không bị nêu vẫn được đổi; chỉ tên ảnh, tên đoạn phim và khai báo của chúng là bị giữ.
Không gọi model nào. Tên câu ở đây là số thứ tự dòng phụ đề, như "cau" trong canh.json.
"""
from __future__ import annotations

import json
import re


def cau_cua(c: dict) -> set[int]:
    x = c.get("cau", [])
    return {i for i in (x if isinstance(x, list) else [x]) if isinstance(i, int)}


def _chuoi(x):
    if isinstance(x, str):
        yield x
    for y in x.values() if isinstance(x, dict) else x if isinstance(x, list) else ():
        yield from _chuoi(y)


def hinh_cua(c: dict, C: dict) -> set[tuple[str, str]]:
    """các hình một cảnh dùng: ("anh", đường dẫn) và ("doan", tên đoạn phim)"""
    anh = {s for s in _chuoi(c) if s in C.get("anh", {}) or re.search(r"\.(jpe?g|png|webp)$", s)}
    doan = {t for t in [c.get("doan"), *(l.get("doan") for l in c.get("lop") or [] if isinstance(l, dict))] if isinstance(t, str)}
    return {("anh", a) for a in anh} | {("doan", d) for d in doan}


def _khai(C: dict, h: tuple[str, str]) -> str:
    return json.dumps({k: v for k, v in (C.get(h[0], {}).get(h[1]) or {}).items() if k != "cau"}, ensure_ascii=False, sort_keys=True)


def bi_neu(dong: list[str], C: dict, caps: list = (), giay: list = ()) -> dict:
    """các dòng lỗi (và mốc giây) -> {"cau": {…}, "hinh": {…}}: câu, cảnh, ảnh, đoạn phim được nhắc tên thì được phép đổi hình"""
    chu, cau, hinh = "\n".join(dong), set(), set()
    cau |= {int(m) for m in re.findall(r"(?i)\bcâu (\d+)", chu)}
    giay = [*giay, *(float(m.replace(",", ".")) for m in re.findall(r"(?i)\b(?:giây|lúc) (\d+(?:[.,]\d+)?)", chu))]
    for a, b in re.findall(r"(?i)\bgiây (\d+(?:[.,]\d+)?)\s*[–-]\s*(\d+(?:[.,]\d+)?)", chu):
        cau |= {i for i, c in enumerate(caps, 1) if c["start"] < float(b.replace(",", ".")) and c["end"] > float(a.replace(",", "."))}
    for t in giay:
        cau |= {i for i, c in enumerate(caps, 1) if c["start"] - 0.3 <= t <= c["end"] + 0.3}
    for c in C.get("canh", []):
        if re.search(rf"(?i)\bcảnh [«\"']?{re.escape(str(c.get('id')))}\b", chu):
            cau |= cau_cua(c)
    for a in C.get("anh", {}):
        if a in chu or re.search(rf"(?<![\w/]){re.escape(a.rsplit('/', 1)[-1])}", chu):
            hinh.add(("anh", a))
    hinh |= {("doan", d) for d in C.get("doan", {}) if re.search(rf"(?i)đoạn(?: phim)? [«\"']?{re.escape(d)}\b", chu)}
    return {"cau": cau, "hinh": hinh}


def gop(a: dict, b: dict) -> dict:
    return {"cau": a["cau"] | b["cau"], "hinh": a["hinh"] | b["hinh"]}


def tra_lai(cu: dict, moi: dict, neu: dict, ep_buoc: bool = False) -> tuple[dict, list[str], list[str]]:
    """-> (file cảnh sau khi trả hình, việc máy đã trả lại, chỗ máy chưa tự trả được). ep_buoc: chỗ chưa tự trả được thì lấy lại nguyên các cảnh cũ của đoạn đó, kể cả câu bị nêu nằm chung"""
    moi, da, con = json.loads(json.dumps(moi, ensure_ascii=False)), [], []
    canh_cu = [c for c in cu.get("canh", []) if cau_cua(c)]
    dung = lambda c: cau_cua(c) & neu["cau"] or hinh_cua(c, cu) & neu["hinh"]  # noqa: E731
    duoc = set(neu["hinh"]).union(*(hinh_cua(c, cu) for c in canh_cu if dung(c)))  # hình của câu bị nêu thì được đổi, kể cả khi cảnh bên cạnh dùng chung
    for c in (x for x in canh_cu if not dung(x)):
        h = hinh_cua(c, cu) - duoc
        for loai, ten in sorted(h):
            if cu.get(loai, {}).get(ten) and ten in moi.get(loai, {}) and _khai(cu, (loai, ten)) != _khai(moi, (loai, ten)):
                moi[loai][ten] = cu[loai][ten]
                da.append(f"khai báo của {ten}")
        phu = [x for x in moi.get("canh", []) if cau_cua(x) & cau_cua(c)]
        nay = set().union(*(hinh_cua(x, moi) for x in phu)) if phu else set()
        rieng = bool(phu) and set().union(*(cau_cua(x) for x in phu)) <= cau_cua(c)
        if h <= nay and not (rieng and nay - h - duoc):
            continue
        a, b = min(cau_cua(c)), max(cau_cua(c))
        while True:  # nới tới khi cả bản cũ lẫn bản mới cùng cắt cảnh ở hai đầu
            chua = [cau_cua(x) for x in [*canh_cu, *moi.get("canh", [])] if cau_cua(x) and min(cau_cua(x)) <= b and max(cau_cua(x)) >= a]
            a2, b2 = min(min(x) for x in chua), max(max(x) for x in chua)
            if (a2, b2) == (a, b):
                break
            a, b = a2, b2
        dan = f"câu {a}" if a == b else f"câu {a}–{b}"
        lay = [x for x in canh_cu if a <= min(cau_cua(x)) and max(cau_cua(x)) <= b]
        if not ep_buoc and any(dung(x) for x in lay):
            con.append(f"cảnh {c.get('id')} ({dan}): câu này không bị nêu nên KHÔNG được đổi hình; đặt lại đúng {', '.join(sorted(t for _, t in h)) or 'như cũ, không thêm ảnh'}, chỉ sửa phần của câu bị nêu")
            continue
        giu = [x for x in moi["canh"] if not (cau_cua(x) and a <= min(cau_cua(x)) and max(cau_cua(x)) <= b)]
        vt = next((i for i, x in enumerate(giu) if cau_cua(x) and min(cau_cua(x)) > b), len(giu))
        ten = {x.get("id") for x in giu}
        moi["canh"] = giu[:vt] + [{**x, "id": f"{x['id']}_cu"} if x.get("id") in ten else x for x in json.loads(json.dumps(lay, ensure_ascii=False))] + giu[vt:]
        for loai, t in set().union(*(hinh_cua(x, cu) for x in lay)):
            if t in cu.get(loai, {}):
                moi.setdefault(loai, {})[t] = cu[loai][t]
        da.append(f"hình của {dan}")
    return moi, list(dict.fromkeys(da)), list(dict.fromkeys(con))

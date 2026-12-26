#!/usr/bin/env python3
"""chia_cau.py — câu dài tự chia thành CỤM CÓ NGHĨA cho phụ đề và nhịp hình (Sếp chốt 26/12/2026: người viết không bị ép số từ mỗi câu).

Lời giữ nguyên từng chữ, từng dấu; máy chỉ chọn chỗ xuống dòng. Trong episode.json mỗi cụm là một phần tử "phrases"; cụm nối tiếp cụm trước trong cùng
một câu có "noi": true. Giọng vẫn đọc nguyên câu (gop_cau), rồi chia mốc từng chữ về các cụm. Nhờ vậy cả 5 khuôn (cũ, v5, v6, cu_ga, cu_ke) dùng chung:
phụ đề, thẻ, cảnh và mốc "3:lấy" đều tính theo cụm. Câu ngắn (vừa khung) thì không chia, nên tập cũ không đổi gì.

  python scripts/chia_cau.py <file lời .txt>     in lời đã chia để xem
"""
from __future__ import annotations

import re
import sys
from functools import lru_cache
from pathlib import Path

TU_NHIEU, TU_DEP = 14, 10     # cụm dài nhất, cụm vừa mắt (số từ)
RONG, CO = 1720, 50           # px: 2 dòng × 972 px của khung phụ đề hẹp nhất, trừ chỗ hở cuối dòng; cỡ chữ lớn nhất trong các khuôn
HET_CAU = re.compile(r"[.!?…]+[\"'”’»)\]]*$")
VIET_TAT = re.compile(r"(?:^|\s)(?:TP|Tp|v\.v|Mr|Mrs|Dr|Co|Inc|No|[A-Z])\.$|^\d+\.$")
NOI_Y = set("mà nhưng nên thì là để vì nếu khi rồi và hoặc hay còn chứ tức xong thế vậy do bởi tuy dù kiểu nghĩa cứ".split())   # xuống dòng trước các chữ này nghe thuận nhất
DOI = {"và", "hoặc", "hay", "là"}   # thường nối hai chữ ngắn ("thuế hay luật"): còn chỗ khác thì đừng xuống dòng ở đây
NHE = set("cho ở trong trên từ đến tới bằng theo về vào ra với của những các mỗi mọi đang đã sẽ không chưa cũng được bị này lúc sau trước tại như".split())
DINH_SAU = set("của là thì mà những các một mỗi mọi cái con chiếc rất không chưa đừng đã đang sẽ và với để cho ở từ trong trên vì nếu khi hay hoặc nên bị được tới đến "
               "vào bằng theo cỡ tầm hơn gần khoảng hai ba bốn năm sáu bảy tám chín mười mươi trăm nghìn ngàn triệu tỷ phần thứ số cả tự bao mấy quá càng cũng còn tức đúng ngay phải có thể cứ".split())


def tach_cau(doan: str) -> list[str]:
    """một đoạn văn -> từng câu, nối lại bằng dấu cách là đúng đoạn cũ"""
    ra, nay = [], []
    for w in doan.split():
        nay.append(w)
        chu = " ".join(nay)
        if HET_CAU.search(w) and not VIET_TAT.search(chu):
            ra.append(chu)
            nay = []
    return ra + ([" ".join(nay)] if nay else [])


def _tron(w: str) -> str:
    return re.sub(r"[^\w]", "", w).lower()


def _gia(a: str, b: str) -> float:
    """xuống dòng giữa hai chữ a | b thì gượng tới mức nào"""
    if re.search(r"[,;:–—]$", a) or b in ("–", "—", "-"):
        return 0 if not re.search(r"\d,$", a) or not b[:1].isdigit() else 40
    ta, tb = _tron(a), _tron(b)
    if any(c.isdigit() for c in a) or (a[:1].isupper() and b[:1].isupper()):
        return 40
    if ta in DINH_SAU:
        return 30
    return 8 if tb in DOI else 4 if tb in NOI_Y else 9 if tb in NHE else 18


def _rong(chu: str) -> float:
    from khuon6 import rong_chu
    return rong_chu(chu, CO)


def vua(chu: str) -> bool:
    """một cụm nằm gọn trong 2 dòng phụ đề ở mọi khuôn"""
    return len(chu.split()) <= TU_NHIEU and _rong(chu) <= RONG


@lru_cache(maxsize=4096)
def _chia(cau: str) -> tuple[str, ...]:
    if vua(cau):
        return (cau,)
    ws = cau.split()
    n = len(ws)
    tot: list[tuple[float, int]] = [(0.0, 0)] + [(float("inf"), 0)] * n
    for j in range(1, n + 1):
        for i in range(max(0, j - TU_NHIEU), j):
            if tot[i][0] == float("inf"):
                continue
            k = j - i
            chu = " ".join(ws[i:j])
            if k > 1 and _rong(chu) > RONG:
                continue
            g = tot[i][0] + 3 + (max(0, k - TU_DEP) ** 2) * 0.8 + (6 - k) ** 2 * (k < 6) * 1.5 + (_gia(ws[j - 1], ws[j]) if j < n else 0)
            g += 25 * (chu.count("“") + chu.count("«") != chu.count("”") + chu.count("»"))  # đừng cắt giữa ngoặc
            if g < tot[j][0]:
                tot[j] = (g, i)
    ra, j = [], n
    while j:
        ra.append(" ".join(ws[tot[j][1]:j]))
        j = tot[j][1]
    return tuple(reversed(ra))


def chia(cau: str) -> list[str]:
    """một câu -> các cụm; nối bằng dấu cách ra đúng câu cũ"""
    return list(_chia(" ".join(cau.split())))


# ---------------------------------------------------------------- episode.json
def _phrases(ep: dict) -> list[dict]:
    return [p for s in ep.get("segments", []) for p in s.get("phrases", [])]


def danh_dau(ep: dict, cau: list[str]) -> bool:
    """đặt "noi": true cho cụm không đứng đầu câu của lời gốc. True = có đổi"""
    gon = lambda s: re.sub(r"\s+", "", s)  # noqa: E731
    dau, vt = set(), 0
    for c in cau:
        dau.add(vt)
        vt += len(gon(c))
    vt, doi = 0, False
    for p in _phrases(ep):
        noi = vt not in dau
        if bool(p.get("noi")) != noi:
            doi = True
            p.pop("noi", None)
            if noi:
                p["noi"] = True
        vt += len(gon(p.get("text", "")))
    return doi


def loi_cum(ep: dict) -> list[str]:
    """cụm tràn khung phụ đề, hoặc một câu bị xé sang phần khác"""
    ra, n = [], 0
    for s in ep.get("segments", []):
        for i, p in enumerate(s.get("phrases", [])):
            n += 1
            if not i and p.get("noi"):
                ra.append(f"dòng {n} nối tiếp câu trước nên phải nằm cùng phần (segment) với dòng {n - 1}")
            if not vua(p.get("text", "")):
                ra.append(f"dòng {n} dài quá khung phụ đề, tách thành: " + " | ".join(chia(p["text"])))
    return ra


def gop_cau(phrases: list[dict]) -> list[tuple[dict, list[int]]]:
    """các cụm của một phần -> từng câu trọn cho máy đọc: (câu gộp, vị trí các cụm). Không có "noi" thì mỗi phần tử là một câu như cũ"""
    ra: list[tuple[dict, list[int]]] = []
    for i, p in enumerate(phrases):
        if p.get("noi") and ra:
            g, vt = ra[-1]
            for k in ("ttsText", "ttsEleven"):
                if g.get(k) or p.get(k):
                    g[k] = (g.get(k) or g["text"]) + " " + (p.get(k) or p["text"])
            g["text"] += " " + p["text"]
            for k in ("keywords", "hl"):
                if p.get(k):
                    g[k] = [*(g.get(k) or []), *p[k]]
            g.update({k: p[k] for k in ("goBua", "pauseAfter", "docAI") if p.get(k) is not None})
            vt.append(i)
        else:
            ra.append((dict(p), [i]))
    return ra


def cau_tron(ep: dict) -> list[str]:
    """các câu trọn của episode.json (cụm nối tiếp đã gộp lại)"""
    return [g["text"] for s in ep.get("segments", []) for g, _ in gop_cau(s.get("phrases", []))]


def gop_moc(caps: list[dict]) -> list[dict]:
    """mốc các cụm -> mốc từng câu, cho cổng nghe lại và cổng đo chỗ nghỉ; "tu_cum": vị trí cụm đầu"""
    ra: list[dict] = []
    for i, c in enumerate(caps):
        if c.get("noi") and ra:
            t = ra[-1]
            t.update(text=t["text"] + " " + c["text"], end=c["end"], words=[*t.get("words", []), *c.get("words", [])], cum=[*t["cum"], i])
        else:
            ra.append({**c, "tu_cum": i, "cum": [i]})
    return ra


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for d in Path(sys.argv[1]).read_text(encoding="utf-8-sig").splitlines():
        for c in tach_cau(d):
            print(" | ".join(chia(c)))


if __name__ == "__main__":
    main()

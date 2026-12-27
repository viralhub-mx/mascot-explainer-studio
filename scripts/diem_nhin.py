"""diem_nhin.py — trang web trên hình: câu đang nói tới dòng nào thì máy quay đi tới và khoanh đúng dòng đó (Sếp giao 27/12/2026).

Lúc chụp, lúc quay, trình duyệt ghi lại hộp và chữ của từng dòng trên trang (dong_chu.py). Ở đây so chữ của từng phụ đề với các dòng đó.
Không dòng nào khớp thì KHÔNG khoanh bừa: máy quay chỉ đi tiếp xuống đoạn kế. Dùng chung cho ảnh trang (anh_lon) và đoạn phim quay trang."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

from bang_so import BS

SO = BS["diem_nhin"]
# tiếng nối, đại từ: trùng nhau không nói lên câu đang nhắc tới dòng nào
BO = set("là và của bạn mình thì mà có một các những cho ở vào ra lên xuống với để khi này đó kia ấy rồi cũng vẫn sẽ đã đang được bị không chưa hay hoặc nếu nên vì do từ tới đến trong ngoài trên dưới "
         "nhé nha à ơi còn lại đây thế nào gì ai mỗi mọi rất quá chỉ như theo về the a an of to in on for and or is are your you with".split())


def tieng(s: str) -> list[str]:
    return re.findall(r"\w+", unicodedata.normalize("NFC", s or "").lower())


def hang_chu(dong: list) -> list[dict]:
    """các mảnh chữ cùng một hàng gộp lại -> [{"x0","y0","x1","y1","chu"}] theo phần của ảnh, từ trên xuống"""
    out: list[dict] = []
    for x0, y0, x1, y1, co, *chu in sorted((d for d in dong if len(d) > 5 and str(d[5]).strip()), key=lambda d: (d[1], d[0])):
        h = next((q for q in reversed(out[-4:]) if min(q["y1"], y1) - max(q["y0"], y0) > 0.6 * min(q["y1"] - q["y0"], y1 - y0)), None)
        if h:
            h["manh"].append((x0, chu[0]))
            h.update(x0=min(h["x0"], x0), x1=max(h["x1"], x1), y0=min(h["y0"], y0), y1=max(h["y1"], y1))
        else:
            out.append(dict(x0=x0, y0=y0, x1=x1, y1=y1, co=co, manh=[(x0, chu[0])]))
    for h in out:
        h["chu"] = " ".join(t for _, t in sorted(h.pop("manh")))
    return out


def khop(cau: str, hang: list[dict]) -> tuple[int, int, set[str]] | None:
    """(hàng đầu, hàng cuối, các tiếng trùng) khớp câu nhất; None = không hàng nào nói đúng điều câu đang nói. Cần trùng ít nhất một cụm hai tiếng có nghĩa"""
    t = tieng(cau)
    cum = {(a, b) for a, b in zip(t, t[1:]) if a not in BO and b not in BO}
    don = {x for x in t if x not in BO}
    if not cum:
        return None
    so = Counter(q for h in hang for q in (lambda x: set(zip(x, x[1:])))(tieng(h["chu"])))  # cụm có ở khắp trang (tên chính của trang) thì không chỉ ra dòng nào
    thuong = sorted(h["co"] for h in hang)[len(hang) // 2] if hang else 0
    tot = None
    for i in range(len(hang)):
        for n in range(1, SO["hang_toi_da"] + 1):
            ds = hang[i:i + n]
            if len(ds) < n or any(b["y0"] - a["y1"] > 1.2 * (a["y1"] - a["y0"]) for a, b in zip(ds, ds[1:])):
                break
            h = tieng(" ".join(x["chu"] for x in ds))
            c = cum & set(zip(h, h[1:]))
            if not c:
                continue
            nang = sum(3 / max(1, so[q] - 1) for q in c) * (3 if ds[0]["co"] > 1.2 * thuong else 1)  # tiêu đề trên trang nói đúng cụm đó thì đáng khoanh
            if nang < SO["khop_toi_thieu"]:
                continue
            diem = nang + 0.5 * len(don & set(h)) - 1.2 * (n - 1) - 0.02 * max(0, len(h) - 3 * len(c))
            if tot is None or diem > tot[0]:
                tot = (diem, i, i + n - 1, {x for q in c for x in q})
    if not tot:
        return None
    _, i, j, q = tot
    while hang[i]["co"] > 1.2 * thuong and j + 1 < len(hang) and j - i < 2 and abs(hang[j + 1]["co"] - hang[i]["co"]) < 0.5 and hang[j + 1]["y0"] - hang[j]["y1"] < hang[j]["y1"] - hang[j]["y0"]:
        j += 1  # tiêu đề xuống dòng: khoanh cả tiêu đề
    return i, j, q


def theo_cau(dong: list, caps: list[dict], vung: list | None, khai: list | None = None) -> list[dict]:
    """điểm nhìn của một cảnh: [{"t": giây, "hop": [x0, y0, x1, y1] theo phần của ảnh}], đổi mỗi khi câu đổi ý.
    vung: đoạn chứa chữ người viết khai cần cuộn tới. khai: [{"t", "chu"}] người viết tự chỉ dòng"""
    hang, out = hang_chu(dong), []
    if not hang:
        return out
    hop = lambda a, b: [min(x["x0"] for x in hang[a:b + 1]), hang[a]["y0"], max(x["x1"] for x in hang[a:b + 1]), hang[b]["y1"]]  # noqa: E731
    tay = []
    for k in khai or []:
        q = khop(k["chu"], hang) or next(((i, i, set()) for i, h in enumerate(hang) if " ".join(tieng(k["chu"])) in " ".join(tieng(h["chu"]))), None)
        if q:
            tay.append(dict(t=k["t"], hop=hop(*q[:2])))
    truoc = None
    for i, c in enumerate(caps):
        if any(c["start"] - 0.3 <= x["t"] < c["end"] for x in tay):
            continue
        q = khop(c["text"], hang)
        if q:
            t = next((w["start"] for w in c.get("words", []) if set(tieng(w["w"])) & q[2]), c["start"]) - SO["som_giay"]
            m = dict(t=min(max(t, c["start"] - 0.05), c["start"] + SO["muon_nhat"]), hop=hop(*q[:2]))
        elif not i and vung:  # câu đầu không trùng chữ nào: vẫn đi tới đoạn người viết đã chỉ, khoanh hàng đầu của đoạn
            trong = [j for j, h in enumerate(hang) if vung[1] - 0.003 <= (h["y0"] + h["y1"]) / 2 <= vung[1] + vung[3] + 0.003]
            if not trong:
                continue
            m = dict(t=c["start"], hop=hop(trong[0], min(trong[-1], trong[0] + SO["hang_toi_da"] - 1)))
        else:
            continue  # trang không có dòng nào nói điều đó: giữ khoanh đang có, không khoanh bừa
        if truoc and truoc["hop"] == m["hop"]:
            continue
        out.append(m)
        truoc = m
    return sorted(out + tay, key=lambda x: x["t"])

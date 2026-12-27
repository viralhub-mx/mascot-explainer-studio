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
            h["manh"].append((x0, x1, chu[0]))
            h.update(x0=min(h["x0"], x0), x1=max(h["x1"], x1), y0=min(h["y0"], y0), y1=max(h["y1"], y1))
        else:
            out.append(dict(x0=x0, y0=y0, x1=x1, y1=y1, co=co, manh=[(x0, x1, chu[0])]))
    for h in out:
        h["manh"].sort()
        h["chu"] = " ".join(t for *_, t in h["manh"])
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


_HET_CAU = re.compile(r"(?<=\w\w)[.!?…](?=\s)")


def _x_tai(h: dict, vt: int) -> float:
    """chỗ của ký tự thứ `vt` của hàng, theo bề ngang ảnh: chia đều trong từng mảnh chữ"""
    for x0, x1, t in h["manh"]:
        if vt <= len(t):
            return x0 + (x1 - x0) * vt / max(1, len(t))
        vt -= len(t) + 1
    return h["x1"]


def hop_theo_dau_cau(hang: list[dict], a: int, b: int, trung: set[str]) -> list[float]:
    """hộp khoanh các hàng a..b, bỏ câu trước nằm ở đầu hàng đầu và câu sau nằm ở cuối hàng cuối: khung dừng ở dấu chấm câu, không ôm chữ của câu khác.
    Phần còn lại phải có đủ các tiếng khớp (trung); không rõ thì giữ trọn hàng"""
    x0, x1 = min(x["x0"] for x in hang[a:b + 1]), max(x["x1"] for x in hang[a:b + 1])
    dau, cuoi = hang[a], hang[b]
    co = lambda s: bool(set(tieng(s)) & trung)  # noqa: E731
    if trung:
        for m in _HET_CAU.finditer(cuoi["chu"]):
            truoc, sau = cuoi["chu"][:m.end()], cuoi["chu"][m.end():]
            if not co(sau) and (co(truoc) or b > a and any(co(h["chu"]) for h in hang[a:b])):
                x1 = max([_x_tai(cuoi, m.end()), *(h["x1"] for h in hang[a:b])])
                break
        for m in reversed(list(_HET_CAU.finditer(dau["chu"]))):
            truoc, sau = dau["chu"][:m.end()], dau["chu"][m.end():]
            if not co(truoc) and co(sau):
                x0 = min([_x_tai(dau, m.end() + 1), *(h["x0"] for h in hang[a + 1:b + 1])])
                break
    return [x0, dau["y0"], x1, cuoi["y1"]]


def hang_trung(dong: list, hop: list, cau: str, it_nhat: int = 0) -> dict | None:
    """it_nhat: hàng phải trùng ít nhất bấy nhiêu cụm hai tiếng, ít hơn thì chưa chắc là dòng đang đọc -> None.
    trong hộp khoanh nhiều hàng, hàng nào trùng câu nhiều nhất: chỗ mũi tên phải chỉ vào"""
    t = tieng(cau)
    cum, don = set(zip(t, t[1:])), {x for x in t if x not in BO}
    ds = [h for h in hang_chu(dong) if hop[1] - 1e-6 <= h["y0"] and h["y1"] <= hop[3] + 1e-6]
    trung = lambda h: len(cum & set(zip(h, h[1:])))  # noqa: E731
    tot = max(ds, key=lambda h: (lambda x: (trung(x), len(don & set(x)), -h["y0"]))(tieng(h["chu"])), default=None)
    return tot if tot and trung(tieng(tot["chu"])) >= it_nhat else None


def theo_cau(dong: list, caps: list[dict], vung: list | None, khai: list | None = None, dau_cau: bool = False) -> list[dict]:
    """điểm nhìn của một cảnh: [{"t": giây, "hop": [x0, y0, x1, y1] theo phần của ảnh}], đổi mỗi khi câu đổi ý.
    vung: đoạn chứa chữ người viết khai cần cuộn tới. khai: [{"t", "chu"}] người viết tự chỉ dòng. dau_cau: khung dừng ở dấu chấm câu (tập mới)"""
    hang, out = hang_chu(dong), []
    if not hang:
        return out
    hop = lambda a, b, q=frozenset(): hop_theo_dau_cau(hang, a, b, set(q)) if dau_cau else [min(x["x0"] for x in hang[a:b + 1]), hang[a]["y0"], max(x["x1"] for x in hang[a:b + 1]), hang[b]["y1"]]  # noqa: E731
    tay = []
    for k in khai or []:
        q = khop(k["chu"], hang) or next(((i, i, set()) for i, h in enumerate(hang) if " ".join(tieng(k["chu"])) in " ".join(tieng(h["chu"]))), None)
        if q:
            tay.append(dict(t=k["t"], hop=hop(*q[:2], q[2] or set(tieng(k["chu"])))))
    truoc = None
    for i, c in enumerate(caps):
        if any(c["start"] - 0.3 <= x["t"] < c["end"] for x in tay):
            continue
        q = khop(c["text"], hang)
        if q:
            t = next((w["start"] for w in c.get("words", []) if set(tieng(w["w"])) & q[2]), c["start"]) - SO["som_giay"]
            m = dict(t=min(max(t, c["start"] - 0.05), c["start"] + SO["muon_nhat"]), hop=hop(*q))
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

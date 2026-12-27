#!/usr/bin/env python3
"""dem_hinh.py — đếm HÌNH THẬT của một tập, mọi khuôn (27/12/2026): bao nhiêu hình, hiện tổng bao nhiêu giây, cái to nhất chiếm mấy phần màn hình.

Hình thật = ảnh chụp thật, ảnh màn hình thật (giao diện, trang web, văn bản chính thức), đoạn phim thật. Ảnh kho miễn phí (Pixabay, Pexels, Wikimedia…),
logo, ảnh AI và hình vẽ đếm riêng, không tính là hình thật. Ảnh màn hình toàn chữ (trang trợ giúp, điều khoản) là "trang chữ": đếm riêng, không tính vào số hình thật
nên có, vì nó không sinh động bằng màn hình công cụ đang được nói tới. Quãng dài nhất không có hình thật nào quá anh.trong_hinh_that_nhac_giay thì cũng nhắc. Dưới anh.hinh_that_nen_co (config/bang_so.json) thì NHẮC, không chặn.

Máy tự xếp loại theo credits.json. Hình nằm ở chỗ máy không tự thấy thì khai:
  canh.json "anh":  {"<file>": {…, "loai": "man_hinh" | "anh_chup"}}
  canh.json "vai":  {"<tên>": {"src", "mo_ta", "loai": "man_hinh" | "anh_chup"}}            ảnh thật dùng làm vai phụ hay đồ vật
  một cảnh bất kỳ (nhất là cảnh "rieng" viết bằng mã): "hinh_that": [{"src": "<file hoặc tên>", "loai": "man_hinh" | "anh_chup" | "doan_phim",
                    "tu": "<mốc>", "den": "<mốc>", "phan": 0.35}]                         bỏ tu, den = cả cảnh; phan = phần màn hình hình chiếm (0–1)
  episode.json (khuôn cũ, v5): "loai" ngay trong "image" của thẻ
Khai không đè được sự thật: credits.json ghi ảnh AI hay ảnh kho thì vẫn là ảnh AI, ảnh kho.

  python scripts/dem_hinh.py episodes/<id>/episode.json [--video <mp4>]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bang_so import BS  # noqa: E402

PUB = Path(__file__).resolve().parent.parent / "remotion-app" / "public"
THAT = {"man_hinh": "ảnh màn hình", "anh_chup": "ảnh chụp", "doan_phim": "đoạn phim"}
CHU = {"trang_chu": "trang chữ"}  # ảnh màn hình thật nhưng chỉ có chữ
KHAC = {"anh_kho": "ảnh kho", "logo": "logo", "ai": "ảnh AI", "ve": "hình vẽ", "khong_ro": "chưa rõ nguồn"}
KHO = ("pixabay", "pexels", "wikimedia", "commons", "unsplash", "library", "mixkit")
DO_NGHE = ("mascot", "cu_ga/", "cu_ke/", "sfx/", "fonts/")  # cú, gà, đồ vật của khuôn: không phải hình minh hoạ
_PHIM, _HINH = re.compile(r"\.(mp4|webm|mov)$", re.I), re.compile(r"\.(jpe?g|png|webp|svg|mp4|webm|mov)$", re.I)
_CHUP_MAN = re.compile(r"chụp màn|màn hình|giao diện|quay web|screenshot|screen ?capture", re.I)


def phan_loai(src: str, cr: dict | None = None, khai: str | None = None, pub: Path = PUB) -> str:
    """-> khoá của THAT hoặc KHAC (ảnh màn hình toàn chữ: tach_chu xếp lại sau). Khai chỉ làm rõ thêm, không biến ảnh AI, ảnh kho, logo thành hình thật"""
    cr, khai = cr or {}, {"phim": "doan_phim"}.get(khai, khai)
    nha, kind = str(cr.get("provider") or "").lower(), cr.get("kind")
    if kind == "ai" or nha in ("9router", "ai-fallback") or (pub / src).with_suffix(".prompt.txt").exists():
        return "ai"
    if kind == "logo" or src.startswith("logos/") or Path(src).name.startswith("logo_"):
        return "logo"
    if kind in ("ui", "law_doc"):
        return "man_hinh"
    if any(k in f"{nha} {cr.get('page_url') or ''}".lower() for k in KHO):
        return "anh_kho"
    if khai in THAT:
        return khai
    loai = {"phim": "doan_phim"}.get(cr.get("loai"), cr.get("loai"))
    if _PHIM.search(src):
        return "doan_phim" if cr else "khong_ro"
    if loai in THAT or loai in KHAC:
        return loai
    if not cr:
        return "khong_ro"
    return "man_hinh" if _CHUP_MAN.search(" ".join(str(cr.get(k) or "") for k in ("license", "provider", "tags", "note"))) else "anh_chup"


def _anh_dau(f: Path):
    """khung đầu của một đoạn phim"""
    import cv2
    from PIL import Image
    c = cv2.VideoCapture(str(f))
    ok, a = c.read()
    c.release()
    return Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGR2RGB)) if ok else None


def mang_hinh(f: Path) -> float | None:
    """phần diện tích ảnh màn hình là ảnh, nút bấm, mảng màu (không phải nền trơn hay nét chữ): xoá nét mảnh rồi đếm chỗ còn khác màu nền"""
    import cv2
    import numpy as np
    from PIL import Image
    try:
        im = _anh_dau(f) if _PHIM.search(f.name) else Image.open(f)
        if im is None:
            return None
        with im:
            a = np.asarray(im.convert("RGB").resize((390, max(1, round(im.height * 390 / im.width))), Image.LANCZOS)).astype(np.int16)
    except OSError:
        return None
    nen = np.bincount((a // 8 * np.array([1024, 32, 1])).sum(2).ravel()).argmax()
    nen = np.array([nen // 1024, nen // 32 % 32, nen % 32]) * 8 + 4
    khac = (np.abs(a - nen).max(2) > 26).astype(np.uint8)
    return round(float(cv2.morphologyEx(khac, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)).mean()), 3)


def tach_chu(loai: str, f: Path) -> str:
    """man_hinh, doan_phim -> trang_chu khi ảnh (khung đầu của phim) chỉ có chữ: quay một trang toàn chữ thành phim thì vẫn là trang chữ. Không mở được file thì giữ nguyên"""
    if loai not in ("man_hinh", "doan_phim") or not f.is_file() or f.suffix.lower() == ".svg":
        return loai
    m = mang_hinh(f)
    return "trang_chu" if m is not None and m < BS["anh"]["trang_chu_mang_duoi"] else loai


def trong_dai(doan: list, dai: float) -> tuple[float, float, float]:
    """(số giây, từ, tới) của quãng dài nhất không có đoạn nào"""
    het, tot = 0.0, (0.0, 0.0, 0.0)
    for a, b in [*sorted(doan), (dai, dai)]:
        if a - het > tot[0]:
            tot = (a - het, het, a)
        het = max(het, b)
    return tuple(round(x, 1) for x in tot)


def _muc_scene(scene: dict) -> list[dict]:
    """mọi hình có đường dẫn trong scene.json -> [{src, tu, den, phan, loai}]. Dạng chung của mọi khuôn: beats[].cards[]"""
    out: list[dict] = []

    def di(o, b, tu, den):
        if isinstance(o, list):
            for v in o:
                di(v, b, tu, den)
        elif isinstance(o, dict):
            tu, den = o["t"] if isinstance(o.get("t"), (int, float)) else tu, o["het"] if isinstance(o.get("het"), (int, float)) else den
            for k, v in o.items():
                if isinstance(v, str) and _HINH.search(v) and "+cu:" not in v and not v.startswith(DO_NGHE):  # "kiểu+cu:dáng+ảnh" là nhãn cảnh của khuôn kể chuyện, không phải file
                    x0, y0, x1, y1 = o["hop"] if isinstance(o.get("hop"), list) and len(o["hop"]) == 4 else (0, 0, 0, 0)
                    out.append(dict(src=v, tu=tu, den=den, phan=o.get("phan") or (x1 - x0) * (y1 - y0) / (1080 * 1920) or None, loai=o.get("loai")))
                elif k != "chu":
                    di(v, b, tu, den)
    for b in scene.get("beats") or []:
        di(b.get("cards") or [], b, b["start"], b["end"])
    return out


def _muc_khai(C: dict, k6: dict) -> list[dict]:
    """hình thật khai ở "vai", ở "anh", và ở "hinh_that" của từng cảnh"""
    import khuon6
    from khuon6 import Moc
    out, vai, M = [], {t: v for t, v in (C.get("vai") or {}).items() if v.get("loai") in THAT}, Moc(k6["caps"])
    M.canh = {c["id"]: c for c in k6["canh"]}
    hinh = k6.get("hinh") or {}
    for c in k6["canh"]:
        for l in c.get("lop") or []:
            buoc = l.get("buoc") or ([dict(n=l["n"], t=l["tu"])] if isinstance(l.get("n"), str) and l["k"] in ("do", "anh") else [])
            for b, sau in zip(buoc, [*(x["t"] for x in buoc[1:]), l["den"]] if buoc else []):
                loai, _, ten = b["n"].partition(":")
                h = hinh.get(b["n"]) or {}
                if loai in ("vai", "do") and ten in vai and h:
                    H = b.get("H") or l["w"] * h["h"] / max(1, h["w"])
                    out.append(dict(src=h["src"], tu=b["t"], den=sau, phan=min(1.0, H * H * h["w"] / max(1, h["h"]) / (1080 * 1920)), loai=vai[ten]["loai"]))
                elif l["k"] == "anh" and h and l.get("w") and l.get("h"):  # khung ảnh của khuôn kể chuyện: cỡ có sẵn trong dữ liệu
                    out.append(dict(src=h["src"], tu=l["tu"], den=l["den"], phan=l["w"] * l["h"] / (1080 * 1920), loai=None))
    dau = {c.get("id") or f"c{i + 1}": c for i, c in enumerate(C.get("canh") or [])}
    for c in k6["canh"]:
        for i, h in enumerate((dau.get(c["id"]) or {}).get("hinh_that") or []):
            if h.get("loai") not in THAT:
                raise khuon6.LoiCanh(f"cảnh {c['id']}: hinh_that thứ {i + 1} cần \"loai\" là một trong {', '.join(THAT)}")
            tu, den = (M(h[k], c) if h.get(k) is not None else md for k, md in (("tu", c["t"]), ("den", c["het"])))
            out.append(dict(src=h.get("src") or f"{c['id']}#{i + 1}", tu=tu, den=den, phan=h.get("phan"), loai=h["loai"]))
    return out


def do_phan(khung, anh) -> float | None:
    """ảnh chiếm mấy phần khung hình, đo trên khung thật: tìm ảnh trong khung bằng điểm đặc trưng rồi so từng chỗ. None = không tìm thấy chắc chắn"""
    import cv2
    import numpy as np
    k, a = (np.asarray(x.convert("RGB")) for x in (khung, anh))
    s = 540 / k.shape[1]
    k = cv2.resize(k, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    s = 700 / max(a.shape[:2])
    a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else a
    o = cv2.ORB_create(3000, fastThreshold=8)
    (kp, dp), (kq, dq) = (o.detectAndCompute(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY), None) for x in (a, k))
    if dp is None or dq is None or len(kp) < 12 or len(kq) < 12:
        return None
    tot = [m[0] for m in cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(dp, dq, k=2) if len(m) == 2 and m[0].distance < 0.8 * m[1].distance]
    if len(tot) < 12:
        return None
    M, trong = cv2.estimateAffinePartial2D(np.float32([kp[m.queryIdx].pt for m in tot]), np.float32([kq[m.trainIdx].pt for m in tot]), ransacReprojThreshold=4)
    if M is None or trong.sum() < 12:
        return None
    cao, rong = k.shape[:2]
    dat = cv2.warpAffine(a, M, (rong, cao))
    phu = cv2.warpAffine(np.full(a.shape[:2], 255, np.uint8), M, (rong, cao)) > 200
    giong = (np.abs(cv2.GaussianBlur(dat, (9, 9), 0).astype(int) - cv2.GaussianBlur(k, (9, 9), 0)).max(2) < 40) & phu
    giong = cv2.morphologyEx(giong.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))  # cú, nhãn đè lên ảnh vẫn tính là trong khung ảnh
    n, _, st, _ = cv2.connectedComponentsWithStats(giong)
    if n < 2:
        return None
    x, y, w, h, s_ = st[1:][st[1:, 4].argmax()]
    return round(float(w * h) / (rong * cao), 3) if s_ > 0.5 * w * h else round(float(s_) / (rong * cao), 3)


def dem(scene: dict, credits: dict, them: list[dict] = (), khung=None, pub: Path = PUB) -> dict:
    """them: _muc_khai(); khung(giây) -> ảnh PIL của video (để đo cỡ hình khi dữ liệu không ghi)"""
    gom: dict[str, dict] = {}
    for m in [*_muc_scene(scene), *them]:
        g = gom.setdefault(m["src"], dict(src=m["src"], doan=[], phan=0.0, khai=None))
        g["doan"].append((max(0.0, float(m["tu"])), min(float(m["den"]), float(scene.get("durationSec") or m["den"]))))
        g["phan"], g["khai"] = max(g["phan"], m.get("phan") or 0.0), g["khai"] or m.get("loai")
    for g in gom.values():
        g["loai"], g["giay"] = tach_chu(phan_loai(g["src"], credits.get(g["src"]), g["khai"], pub), pub / g["src"]), _tong(g["doan"])
    that, chu = ([g for g in gom.values() if g["loai"] in x] for x in (THAT, CHU))
    for g in [*that, *chu]:
        f = pub / g["src"]
        if not g["phan"] and khung and f.is_file() and not _PHIM.search(g["src"]) and f.suffix != ".svg":
            from PIL import Image
            a, b = max(g["doan"], key=lambda d: d[1] - d[0])
            g["phan"] = max([do_phan(khung(t), Image.open(f)) or 0.0 for t in {round(a + (b - a) * q, 2) for q in (0.5, 0.85)}], default=0.0)
    n, can = Counter(g["loai"] for g in gom.values()), BS["anh"]["hinh_that_nen_co"]
    to = max(that, key=lambda g: g["phan"], default=None)
    dai = float(scene.get("durationSec") or max([b for g in gom.values() for _, b in g["doan"]], default=0.0))
    trong = trong_dai([d for g in [*that, *chu] for d in g["doan"]], dai)
    kq = dict(so=len(that), can=can, du=len(that) >= can, giay=_tong([d for g in that for d in g["doan"]]), to_nhat=round(to["phan"], 3) if to and to["phan"] else None, to_nhat_la=Path(to["src"]).name if to and to["phan"] else None,
              so_chu=len(chu), giay_chu=_tong([d for g in chu for d in g["doan"]]), trong=list(trong), trong_qua=trong[0] > BS["anh"]["trong_hinh_that_nhac_giay"],
              dem={k: n[k] for k in (*THAT, *CHU, *KHAC) if n[k]}, hinh=[dict(src=g["src"], loai=g["loai"], giay=g["giay"], phan=round(g["phan"], 3) or None) for g in sorted(gom.values(), key=lambda g: g["doan"][0])])
    kq["chu"] = _chu(kq)
    return kq


def _tong(doan: list) -> float:
    """tổng số giây, chỗ chồng nhau chỉ tính một lần"""
    het, s = -1.0, 0.0
    for a, b in sorted(doan):
        s += max(0.0, b - max(a, het))
        het = max(het, b)
    return round(s, 1)


def _chu(k: dict) -> str:
    vi = lambda x: f"{x:g}".replace(".", ",")  # noqa: E731
    o = f"{k['so']} hình thật"
    if k["so"]:
        o += f" ({', '.join(f'{k['dem'][x]} {t}' for x, t in THAT.items() if x in k['dem'])}), hiện tổng {vi(k['giay'])} giây, " + (f"to nhất chiếm {k['to_nhat']:.0%} màn hình ({k['to_nhat_la']})" if k["to_nhat"] else "chưa đo được cỡ")
    if k["so_chu"]:
        o += f"; {k['so_chu']} trang chữ ({vi(k['giay_chu'])} giây, đếm riêng)"
    khac = ", ".join(f"{k['dem'][x]} {t}" for x, t in KHAC.items() if x in k["dem"])
    return o + (f"; không tính: {khac}" if khac else "") + ("" if k["du"] else f". NHẮC: nên có từ {k['can']} hình thật" + (", ưu tiên màn hình công cụ đang được nói tới; trang toàn chữ không tính" if k["so_chu"] else "")) \
        + (f". NHẮC: {vi(k['trong'][0])} giây liền không có hình thật nào (giây {vi(k['trong'][1])}–{vi(k['trong'][2])}), nên thêm một ảnh hoặc đoạn phim vào quãng đó" if k["trong_qua"] else "")


def cong(ep_path: Path, scene: dict, k6: dict | None, khung_dir: Path) -> dict:
    """mục HINH_THAT trong qa_report.json: chỉ nhắc, không chặn. khung_dir = khung 2 hình/giây mà qa_safe đã tách (k0001.jpg…)"""
    from PIL import Image
    from qa_safe import FPS_OCR
    fs = sorted(khung_dir.glob("k*.jpg"))
    r = cua_tap(ep_path, scene, k6, (lambda t: Image.open(fs[min(len(fs) - 1, max(0, int(t * FPS_OCR)))])) if fs else None)
    return {"pass": r["du"] and not r["trong_qua"], "blocking": False, "ten": "đếm hình thật", "chi_tiet": r["chu"], **{k: r[k] for k in ("so", "can", "giay", "to_nhat", "to_nhat_la", "so_chu", "giay_chu", "trong", "dem", "hinh")}}


def cua_tap(ep_path: Path, scene: dict, k6: dict | None = None, khung=None) -> dict:
    """đếm cho một tập, mọi khuôn"""
    f, cf = ep_path.parent / "credits.json", ep_path.parent / "canh.json"
    j = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    cr = {c.get("src"): c for c in (j.get("images", []) if isinstance(j, dict) else j)}
    C = json.loads(cf.read_text(encoding="utf-8")) if k6 and cf.exists() else {}
    them = _muc_khai(C, k6) if k6 else []
    khai = {k: v.get("loai") for k, v in (C.get("anh") or {}).items() if v.get("loai") in THAT}
    them += [{**m, "loai": khai[m["src"]]} for m in _muc_scene(scene) if m["src"] in khai]
    return dem(scene, cr, them, khung)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--video", help="đo cỡ hình trên video này")
    a = ap.parse_args()
    import active
    p = Path(a.episode_json).resolve()
    src = active.src_dir(json.loads(p.read_text(encoding="utf-8-sig"))["id"])
    k = src / "k6_props.json"
    khung = None
    if a.video:
        from qa_extra import grab
        khung = lambda t: grab(Path(a.video), t, 1080)  # noqa: E731
    r = cua_tap(p, json.loads((src / "scene.json").read_text(encoding="utf-8")), json.loads(k.read_text(encoding="utf-8"))["k6"] if k.exists() else None, khung)
    for h in r["hinh"]:
        print(f"  {h['loai']:<10}{h['giay']:>6} s  {'' if h['phan'] is None else format(h['phan'], '.0%'):>4}  {h['src']}")
    print(f"[HÌNH] {r['chu']}")


if __name__ == "__main__":
    main()

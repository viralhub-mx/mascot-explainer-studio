#!/usr/bin/env python3
"""ne_chu.py — khuôn v6: cú làm trò trên thẻ thì không đè lên chữ của thẻ (Sếp giao 27/12/2026).

Máy vẽ đúng các khung lúc cú đang đứng trên thẻ, đo hộp từng dòng chữ bằng trình duyệt (scripts/do_chu/do.mjs) và bóng cú trên ảnh thật,
rồi tự chọn chỗ đứng gần chỗ cũ nhất mà không che chữ: nhích, lật bên, thu nhỏ. Tay cú vẫn chạm đúng thẻ. Không chỗ nào sạch thì khuon6.soat() chặn.
Chỉ chạy khi canh.json khai "ne_chu": true (máy tự ghi cho tập mới); tập cũ không khai thì dựng y như trước."""
from __future__ import annotations

import json
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from bang_so import BS

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
PUB = APP / "public"
FPS = BS["khung"]["fps"]
SO = BS["ne_chu"]
# cử động có tay chạm đúng một vật (cần gạt, nút, đồng xu, sợi dây…): chỉ nhích quanh vật đó; cử động khác được dời rộng hơn
CHAM_VAT = ("xe", "lay", "bung", "choc", "keo", "soi", "gat", "day", "ngoi", "dua")
DOI_LOI = {"edgeL": "edgeR", "edgeR": "edgeL"}


class LoiDo(RuntimeError):
    pass


def _chrome() -> str:
    ds = [x for x in sorted((APP / "node_modules" / ".remotion").glob("**/chrome-headless-shell")) if x.is_file()]
    if ds:
        return str(ds[0])
    import doan_phim
    return doan_phim.tim_chrome()


def do(k6: dict, viec: list[dict], bo_cu: bool = False) -> list[dict]:
    """hộp chữ, hộp hình của từng khung và trạng thái cú của từng cách đặt. bo_cu: tính cả chữ, biểu tượng đang nằm sau con cú vẽ ở chỗ cũ"""
    for lan in (1, 2):  # trình duyệt đứng máy thoáng qua: đo lại đúng một lần
        with tempfile.TemporaryDirectory(prefix="do_chu_", ignore_cleanup_errors=True) as tam:
            try:
                p = subprocess.run(["node", str(ROOT / "scripts" / "do_chu" / "do.mjs")], input=json.dumps(dict(app=str(APP), chrome=_chrome(), tam=tam, k6=k6, viec=viec, boCu=bo_cu)),
                                   text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=150)
                if not p.returncode:
                    return json.loads(p.stdout)
                vi = p.stderr.strip()[-400:]
            except subprocess.TimeoutExpired:
                vi = "quá 150 giây"
    raise LoiDo(f"không đo được chữ trên thẻ sau hai lần: {vi}")


@lru_cache(maxsize=64)
def _bong(src: str, w: float, h: float, fx: float, fy: float, fig: float):
    """các điểm có hình của dáng cú, gốc ở chân, đơn vị = chiều cao cú; và diện tích một điểm"""
    import numpy as np
    from PIL import Image
    with Image.open(PUB / f"{src}_closed.png") as im:
        a = np.asarray(im.convert("RGBA").getchannel("A"))
    b = max(1, round(a.shape[1] / w * fig / 90))
    ys, xs = np.nonzero(a[::b, ::b] > 60)
    kx, ky = w / a.shape[1], h / a.shape[0]
    return np.stack([(xs * b * kx - fx) / fig, (ys * b * ky - fy) / fig]), (b * kx / fig) * (b * ky / fig)


def bong(k6: dict, o: dict):
    """điểm cú phủ trên màn hình ở một khung: (2, n), và diện tích một điểm (px²)"""
    import numpy as np
    z, st = k6["cu"][o["pose"]], o["st"]
    (u, v), dt = _bong(z["src"], z["w"], z["h"], z["fx"], z["fy"], z["fig"])
    sx, r = st.get("sx", 1) * (-1 if st.get("flip") else 1), np.radians(st["rot"])
    x, y = u * sx * st["H"], v * st["sy"] * st["H"]
    p = np.stack([st["cx"] + x * np.cos(r) - y * np.sin(r), st["foot"] + x * np.sin(r) + y * np.cos(r)])
    return (p[:, p[1] <= o["clip"]] if o.get("clip") else p), dt * st["H"] ** 2


def hop_chu(chu: list) -> list:
    """bỏ phụ đề (đứng dưới khối thẻ), bớt phần trống trên dưới của hộp chữ"""
    return [[x0, y0 + 0.12 * (y1 - y0), x1, y1 - 0.12 * (y1 - y0), t] for x0, y0, x1, y1, t in chu if y1 <= SO["day_the"]]


def che(k6: dict, o: dict, chu: list) -> tuple[float, str]:
    """(phần dòng chữ bị che nhiều nhất, chữ đó)"""
    (x, y), dt = bong(k6, o)
    tot = (0.0, "")
    for x0, y0, x1, y1, t in chu:
        n = int(((x > x0) & (x < x1) & (y > y0) & (y < y1)).sum())
        if n:
            tot = max(tot, (n * dt / ((x1 - x0) * (y1 - y0)), t))
    return tot


def ra_ngoai(k6: dict, o: dict) -> float:
    """phần thân cú nằm ngoài hai mép màn hình"""
    (x, _), _ = bong(k6, o)
    return float(((x < 0) | (x > BS["khung"]["w"])).mean()) if x.size else 1.0


GOC = ((130, 1000), (950, 1000), (130, 820), (950, 820), (130, 420), (950, 420))  # góc và mép thẻ: chỗ thường trống chữ, biểu tượng


def cach_goc(e: dict) -> list[tuple]:
    """bản 2: đáp thẳng vào góc gần nhất từ chính mép đó, hoặc giữ chỗ mà đổi lối vào để không bay ngang chữ. Trò chạm đúng một vật thì không dời"""
    if "x" not in e or e["dong"] in ("xe", "ngoi", "keo") or e["dong"] in CHAM_VAT and (e["dong"] != "soi" or isinstance(e.get("di"), list)) or isinstance(e.get("di"), list):
        return []
    out, gan = [], lambda x: "edgeL" if x < 540 else "edgeR"
    for h in SO["thu"]:
        for x, y in [(e["x"], e["y"]), *GOC]:
            for loi in dict.fromkeys((gan(x), "pop")):
                for lat in (False, True):
                    o = dict(x=x, y=y, loi=loi, ra=loi, **({"H": round(e["H"] * h)} if h != 1 else {}), **({"flip": not e.get("flip")} if lat else {}))
                    out.append((0.4 * (abs(x - e["x"]) + abs(y - e["y"])) + (1 - h) * 500 + 60 + (40 if lat else 0) + (20 if loi == "pop" else 0), 10 ** 6 + len(out), o))
    return out


def cac_cach(e: dict, goc: bool = False) -> list[dict]:
    """các cách đặt cú cho một trò, gần chỗ cũ trước. goc: thêm các cách đáp vào góc, đổi lối vào"""
    if "x" not in e or e["dong"] in ("xe", "ngoi", "keo"):  # chỗ đứng do vật quyết định: chỉ còn cỡ và bên
        nhich = [(0, 0)]
    elif e["dong"] in CHAM_VAT and (e["dong"] != "soi" or isinstance(e.get("di"), list)):
        nhich = [(a, b) for a in (0, -30, 30, -60, 60) for b in (0, 25, 50, 75, -25, -50)]
    else:
        nhich = [(a, b) for a in range(-SO["doi_toi_da"], SO["doi_toi_da"] + 1, 50) for b in range(-150, SO["doi_toi_da"] + 1, 50)]
    out = []
    for lat in (False, True):
        for h in SO["thu"]:
            for a, b in nhich:
                o = {}
                if a or b:
                    x, y = e["x"] + a, e["y"] + b
                    if not (40 <= x <= 1040 and 285 <= y <= 1045):
                        continue
                    o.update(x=x, y=y)
                    if isinstance(e.get("di"), list):
                        o["di"] = [[t, p + a, q + b] for t, p, q in e["di"]]
                if h != 1:
                    o["H"] = round(e["H"] * h)
                if lat:
                    if e["dong"] in ("xe", "keo"):
                        continue
                    o["flip"] = not e.get("flip")
                    o["loi"] = DOI_LOI.get(e["loi"], e["loi"])
                    if e.get("ra"):
                        o["ra"] = DOI_LOI.get(e["ra"], e["ra"])
                out.append((abs(a) + abs(b) + (1 - h) * 500 + (140 if lat else 0), len(out), o))
    return [o for _, _, o in sorted(out + (cach_goc(e) if goc else []), key=lambda q: q[:2])]


def khung_cua(e: dict) -> list[tuple[int, bool]]:
    """[(khung, cú đang đứng trên thẻ hay chỉ lướt lên, lướt về)], cách nhau 2 khung"""
    a, b = round((e["luc"] + e["toi"]) * FPS) + 1, int((e["luc"] + e["giu"]) * FPS - 0.01)
    dung = {*range(a, max(a, b) + 1, 2), max(a, b)}
    luot = {*range(max(0, round((e["luc"] + e["truoc"]) * FPS)), a, 2), *range(max(a, b) + 1, round((e["luc"] + e["giu"] + e["ve"]) * FPS), 2)} - dung
    return sorted([(f, True) for f in dung] + [(f, False) for f in luot])


def _cham(k6: dict, khung: list, cu: list, chu: list) -> tuple[float, str]:
    """điểm che của một cách đặt: 0 = sạch. Đứng trên thẻ thì không che dòng nào; lướt qua chữ thì chỉ được thoáng qua"""
    tot, luot, ten = (0.0, ""), 0, ""
    for (_, dung), o, c in zip(khung, cu, chu):
        p = che(k6, o, c)
        if dung and p[0] > SO["che_toi_da"]:
            tot = max(tot, p)
        elif not dung and p[0] > SO["luot_che"]:
            luot, ten = luot + 2, p[1]
    if tot[0]:
        return tot
    return (min(0.99, luot / FPS), ten) if luot / FPS > SO["luot_giay"] else (0.0, "")


def dat(k6: dict, goc: bool = False) -> None:
    """dời từng trò cho khỏi đè chữ; ghi e["che"] = [phần bị che, chữ] khi không còn chỗ sạch. goc (bản 2): ưu tiên cả chỗ không che biểu tượng và không lướt ngang chữ"""
    if not k6["tro"]:
        return
    khung = [khung_cua(e) for e in k6["tro"]]
    viec = [dict(khung=[f for f, _ in q], tro=i, thu=cac_cach(e, goc)) for i, (e, q) in enumerate(zip(k6["tro"], khung))]
    for e, q, v, kq in zip(k6["tro"], khung, viec, do(k6, viec, goc)):
        chu, tot = [hop_chu(c) for c in kq["chu"]], None
        mep = lambda cu: max(ra_ngoai(k6, o) for o, (_, d) in zip(cu, q) if d)  # noqa: E731
        cho_phep = max(SO["ngoai_mep"], min(map(mep, kq["cu"])))
        for o, cu in zip(v["thu"], kq["cu"]):
            if mep(cu) > cho_phep:
                continue
            c = _cham(k6, q, cu, chu)
            bieu = 0.0 if c[0] else max(che(k6, x, b)[0] for x, b in zip(cu, kq["bieu"]))
            if goc and not c[0]:
                luot = max((che(k6, x, b)[0] for x, b, (_, d) in zip(cu, chu, q) if not d), default=0.0)
                c = (0.0004 if luot > SO["che_toi_da"] else 0.0, c[1])
                bieu = max(bieu, SO["che_bieu_tuong"] if bieu > SO["bieu_tuong_nhe"] else 0.0)
            c = (c[0] if bieu < SO["che_bieu_tuong"] else c[0] + 0.0005 if goc else 0.001, c[1])  # chữ sạch rồi thì ưu tiên chỗ không che biểu tượng, không có thì thôi
            if tot is None or c[0] < tot[0][0]:
                tot = (c, o)
            if not c[0]:
                break
        (phan, t), o = tot
        e.update(o)
        if phan > 0.001:
            e["che"] = [round(phan, 2), t]


def loi(k6: dict) -> list[str]:
    return [f"trò {e['ten']} ở cảnh {e['the']['id']}: cú đè lên chữ «{e['che'][1]}» của thẻ, máy đã thử nhích, lật, thu nhỏ mà không còn chỗ trống: "
            "đổi trò khác hợp thẻ này, hoặc dời \"luc\" sang lúc chữ đó chưa hiện" for e in k6["tro"] if e.get("che")]

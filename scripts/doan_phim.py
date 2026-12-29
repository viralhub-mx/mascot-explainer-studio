#!/usr/bin/env python3
"""doan_phim.py — đoạn quay màn hình hoặc đoạn phim thật 2–5 giây, tắt tiếng, chiếu trong khung điện thoại hoặc cửa sổ trình duyệt (docs/DOAN_PHIM.md).

Khai ở canh.json, mục "doan"; cảnh gọi bằng tên: khuôn v6 dùng thẻ "doan_phim", khuôn cu_ga / cu_ke dùng lớp "doan".

  python scripts/doan_phim.py quay <https://…> <ra.mp4> [--khung trinh_duyet|dien_thoai] [--khuon v6|cu_ga|cu_ke] [--dai 4] [--den "<chữ trên trang>"]
  python scripts/doan_phim.py chup <https://…> <ra.png> [--ti-le 3:2] [--den "<chữ trên trang>"]   # ảnh màn hình; asset_tap.py tự gọi cho ảnh khai "loai": "man_hinh"
  VH_MODE=edit python scripts/doan_phim.py lam  episodes/<id>/episode.json [--khong-nhin]   # cắt, 30 hình/giây, bỏ tiếng, kiểm nét, máy nhìn 3 khung
  python scripts/doan_phim.py kiem episodes/<id>/episode.json                               # chỉ soát lại, không cắt, không gọi máy nhìn
  python scripts/doan_phim.py tim "<từ khoá tiếng Anh>" [--tai <số> --ra <file.mp4>]         # phim Pixabay (phần thêm)

asset_tap.py tự gọi `lam` và `kiem`. File phim nằm ở remotion-app/public/episodes/<id>/doan/ (ngoài git).
Mã thoát: 0 đạt · 3 có lỗi · 6 máy nhìn lỗi hoặc hết hạn mức, chạy lại sau.
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bang_so import BS, KE_CHUYEN  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "remotion-app" / "public"
SO = BS["doan_phim"]
FPS = BS["khung"]["fps"]
MAN = BS["khung"]["w"] * BS["khung"]["h"]
MAY_NHIN_LOI = 6
CUON_XONG = 0.62  # = `cuoi` trong quay_web.mjs
BAN = 1  # đổi cách cắt thì tăng số này: phim cũ tự cắt lại

LOAI = {"man_hinh": "quay màn hình", "phim": "phim quay thật"}
# khung -> viền (trái phải, thanh trên, dưới). Thanh trên không bao giờ có chữ: ở khuôn v6 nó nằm trong 14 % đầu màn hình
KHUNG = {"trinh_duyet": (8, 71, 8), "dien_thoai": (14, 71, 14)}
# chỗ đặt [x, y, rộng, cao]. v6 là toạ độ TRƯỚC khi khối thẻ thu 0,9 lần (khuon6/cu.tsx: K, Y0, Y1): ra màn là x 54–1026, y 205–953
HOP_V6, THU_V6 = [0, 214, 1080, 831], 0.9
HOP_KE = {"trinh_duyet": (984, 880), "dien_thoai": (700, 1106)}
TREN_KE, DAY_KE = 286, 1396
TRUONG = {"file", "quay", "tu", "dai", "cat", "phong", "khung", "nguon", "quyen", "mo_ta", "loai", "ghi", "cam", "_"}


# ---------------------------------------------------------------- khai báo
def _so(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _trong(x) -> bool:
    """bỏ trống, hoặc ghi cho có"""
    return not isinstance(x, str) or not x.strip() or bool(re.fullmatch(r"\W*|(todo|chưa rõ|chưa biết|không rõ|không biết|unknown|n/?a)\b.*", x.strip(), re.I))


def nguon_cua(d: dict) -> str | None:
    return d.get("nguon") or (d.get("quay") or {}).get("url")


def loi_khai(ten: str, d: dict) -> list[str]:
    """mọi lỗi trong một mục "doan" của canh.json, chưa cần có file"""
    w, o = f"đoạn phim {ten}", []
    if not re.fullmatch(r"[a-z0-9_]{1,40}", ten):
        o.append(f"{w}: tên chỉ gồm chữ thường không dấu, số và gạch dưới")
    if not isinstance(d, dict):
        return [f"{w}: phải là một mục {{…}}"]
    la = set(d) - TRUONG
    if la:
        o.append(f"{w}: không hiểu trường {', '.join(sorted(la))}; được dùng: {', '.join(sorted(TRUONG - {'_'}))}")
    if bool(d.get("file")) == bool(d.get("quay")):
        o.append(f"{w}: khai đúng một trong hai: \"file\" (đã có phim) hoặc \"quay\" (máy tự quay trang công khai)")
    if d.get("quay") is not None:
        o += [f"{w}: {x}" for x in ([loi_url(d["quay"].get("url"), mang=False)] if isinstance(d["quay"], dict) else ["\"quay\" phải là {\"url\": \"https://…\"}"]) if x]
    if _trong(nguon_cua(d) if isinstance(d.get("quay") or {}, dict) else None):
        o.append(f"{w}: thiếu \"nguon\" (link trang, link phim, hoặc ai quay, quay ở đâu)")
    if _trong(d.get("quyen")):
        o.append(f"{w}: thiếu \"quyen\" (vì sao được dùng: tên giấy phép, hoặc trang công khai và có ghi nguồn, hoặc kênh tự quay)")
    if _trong(d.get("mo_ta")):
        o.append(f"{w}: thiếu \"mo_ta\" (trong phim thấy gì; máy nhìn chấm theo câu này)")
    a, b = SO["dai"]
    if not _so(d.get("dai")) or not a <= d["dai"] <= b:
        o.append(f"{w}: \"dai\" phải từ {a:g} tới {b:g} giây, đang là {d.get('dai')!r}")
    if not _so(d.get("tu", 0)) or d.get("tu", 0) < 0:
        o.append(f"{w}: \"tu\" là giây bắt đầu trong file gốc, từ 0 trở lên")
    if d.get("khung", "trinh_duyet") not in KHUNG:
        o.append(f"{w}: \"khung\" chỉ có {', '.join(KHUNG)}")
    if d.get("loai", "man_hinh") not in LOAI:
        o.append(f"{w}: \"loai\" chỉ có {', '.join(LOAI)}: phim do AI vẽ không dùng ở đây")
    c = d.get("cat")
    if c is not None and not (isinstance(c, list) and len(c) == 4 and all(map(_so, c)) and min(c[:2]) >= 0 and min(c[2:]) >= 0.05 and c[0] + c[2] <= 1.0001 and c[1] + c[3] <= 1.0001):
        o.append(f"{w}: \"cat\" là [trái, trên, rộng, cao], tính theo phần của khung hình gốc, 0 tới 1")
    p = d.get("phong")
    if p is not None:
        ok = isinstance(p, dict) and set(p) <= {"x", "y", "to", "luc", "ra"} and all(_so(p.get(k)) and 0 <= p[k] <= 1 for k in "xy")
        if not ok:
            o.append(f"{w}: \"phong\" là {{\"x\": 0–1, \"y\": 0–1, \"to\": 1,8, \"luc\": giây trong phim hoặc \"câu:chữ\", \"ra\": như luc}}")
        elif not _so(p.get("to", 1.8)) or not 1.1 <= p.get("to", 1.8) <= SO["phong_toi_da"]:
            o.append(f"{w}: \"phong\".\"to\" phải từ 1,1 tới {SO['phong_toi_da']:g}")
    if d.get("ghi") is not None and (not isinstance(d["ghi"], str) or not 0 < len(d["ghi"]) <= 40):
        o.append(f"{w}: \"ghi\" là dòng ghi nguồn trên hình, tối đa 40 chữ cái")
    return o


def huong_dan(goi: str) -> str:
    """vài dòng cho người viết file cảnh (bang_kieu của các khuôn)"""
    return ("Đoạn phim tắt tiếng 2–5 giây (docs/DOAN_PHIM.md), dùng khi câu nói tới một trang, một công cụ công khai: khai ở \"doan\" của canh.json, vd "
            '{"trang_gia": {"quay": {"url": "https://…", "den": "<chữ có trên trang cần cuộn tới>"}, "dai": 3.5, "khung": "trinh_duyet" hoặc "dien_thoai", "mo_ta": "trong phim thấy gì", '
            '"nguon": "https://…", "quyen": "trang công khai, trích để minh hoạ, có ghi nguồn", "phong": {"x": 0.5, "y": 0.4, "to": 1.6, "luc": "4:chữ"}}}'
            f". Máy tự quay trang; không quay trang phải đăng nhập, không bịa địa chỉ, chỉ dùng link có trong research.json. Gọi trong cảnh bằng {goi}. \"dai\" xấp xỉ độ dài cảnh.")


def ten_dung(C: dict) -> dict[str, list]:
    """đoạn phim được cảnh nào gọi: {tên: [câu, …]}"""
    o: dict[str, list] = {}
    for c in C.get("canh", []):
        cau = c.get("cau", [])
        cau = cau if isinstance(cau, list) else [cau]
        for t in [c.get("doan")] + [l.get("doan") for l in c.get("lop") or []]:
            if isinstance(t, str):
                o.setdefault(t, []).extend(cau)
    return o


# ---------------------------------------------------------------- chỗ đặt trong cảnh
def long_khung(khung: str, hop: list) -> list:
    """phần chiếu phim bên trong khung"""
    b, t, d = KHUNG[khung]
    x, y, w, h = hop
    return [x + b, y + t, w - 2 * b, h - t - d]


def _ti_le(khung: str, khuon: str) -> float:
    _, _, w, h = long_khung(khung, HOP_V6 if khuon not in KE_CHUYEN else [0, 0, *HOP_KE[khung]])
    return w / h


def duong(ep_id: str, ten: str) -> str:
    return f"episodes/{ep_id}/doan/{ten}.mp4"


def _phieu(src: str) -> dict:
    f = (PUB / src).with_suffix(".json")
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def dat(ep: dict, C: dict, ten: str, M, c: dict, tu: float, hop: list | None = None, thu: float = 1.0) -> dict:
    """khai báo -> mọi thứ lớp vẽ cần (remotion-app/src/doan_phim/DoanPhim.tsx). M = bộ giải mốc của khuôn. thu: khuôn còn thu nhỏ khối này mấy lần"""
    from khuon6 import LoiCanh
    ds = C.get("doan") or {}
    if ten not in ds:
        raise LoiCanh(f"cảnh {c['id']}: chưa khai đoạn phim {ten!r} ở \"doan\" của canh.json" + (f"; có: {', '.join(ds)}" if ds else ""))
    loi = loi_khai(ten, ds[ten])
    if loi:
        raise LoiCanh(f"cảnh {c['id']}: " + "; ".join(loi))
    d, src = ds[ten], duong(ep["id"], ten)
    khung = d.get("khung", "trinh_duyet")
    hop = [round(v, 1) for v in (hop or [540 - HOP_KE[khung][0] / 2, TREN_KE, *HOP_KE[khung]])]
    lg, f = [round(v, 1) for v in long_khung(khung, hop)], _phieu(src)
    o = dict(ten=ten, src=src, n=round(d["dai"] * FPS), w=f.get("w") or round(lg[2]), h=f.get("h") or round(lg[3]), khung=khung, hop=hop, long=lg, tu=round(tu, 3), thu=thu)
    if d.get("ghi"):
        o["ghi"] = d["ghi"]
        if f.get("mep") and f.get("dong") and not d.get("phong"):  # phim quay từ 27/12/2026 tối: có kèm chỗ từng dòng chữ lúc đứng yên
            o["dai"] = dai_nguon(o, f["dong"])
    p = d.get("phong")
    if p and f.get("mep", 0) > 1 and f.get("dong"):
        p = phong_vua_chu(p, f["dong"])
    if p:
        giay = lambda x: round(tu + x if _so(x) else M(x, c), 3)  # noqa: E731  số = giây tính từ đầu đoạn phim
        o["phong"] = dict(x=p["x"], y=p["y"], to=p.get("to", 1.8), luc=giay(p.get("luc", 0.8)), **({"ra": giay(p["ra"])} if p.get("ra") is not None else {}))
    return o


def tren_man(o: dict) -> list[float]:
    """hộp khung [x0, y0, x1, y1] trên màn hình thật"""
    x, y, w, h = o["hop"]
    k, y1 = o["thu"], o.get("y1", 269)  # y1: mép trên khối thẻ trên màn (khuon6/cu.tsx: Y1)
    return [540 + (x - 540) * k, y1 + (y - 285) * k, 540 + (x + w - 540) * k, y1 + (y + h - 285) * k] if k != 1 else [x, y, x + w, y + h]


def soat(o: dict, canh: str, den: float, day: float) -> list[str]:
    """luật hiển thị: đủ to, đủ lâu, không ra ngoài, không chạm phụ đề. day = mép dưới được phép"""
    x0, y0, x1, y1 = tren_man(o)
    w, loi = f"cảnh {canh}, đoạn phim {o['ten']}", []
    dt, hien = (x1 - x0) * (y1 - y0) / MAN, den - o["tu"]
    if dt < SO["dien_tich_toi_thieu"] - 1e-6:
        loi.append(f"{w}: khung chiếm {dt:.0%} màn hình, phải từ {SO['dien_tich_toi_thieu']:.0%}: tăng \"rong\", \"cao\"")
    if x0 < -0.5 or x1 > BS["khung"]["w"] + 0.5 or y1 > day + 0.5 or o["long"][1] * o["thu"] + (o.get("y1", 269) - 285 * o["thu"] if o["thu"] != 1 else 0) < BS["khung"]["dau_khong_chu_den_y"] - 0.5:
        loi.append(f"{w}: khung ở x {x0:.0f}–{x1:.0f}, y {y0:.0f}–{y1:.0f}, phải nằm trong màn hình, dưới 14 % đầu và trên phụ đề (y {day:.0f})")
    if hien < SO["hien_toi_thieu_giay"] - 0.02:
        loi.append(f"{w}: chỉ hiện {hien:.1f} giây, phải từ {SO['hien_toi_thieu_giay']:g} giây")
    if hien > o["n"] / FPS + SO["dung_cuoi_toi_da_giay"]:
        loi.append(f"(nhắc) {w}: phim {o['n'] / FPS:.1f} giây mà cảnh dài {hien:.1f} giây, phần cuối đứng im: tăng \"dai\" hoặc đổi cảnh sớm hơn")
    elif hien < o["n"] / FPS - SO["dung_cuoi_toi_da_giay"]:
        loi.append(f"(nhắc) {w}: phim {o['n'] / FPS:.1f} giây mà cảnh chỉ dài {hien:.1f} giây, phần cuối phim không ai thấy: giảm \"dai\" hoặc kéo dài cảnh")
    p = o.get("phong")
    if p and not o["tu"] <= p["luc"] < den - 0.4:
        loi.append(f"(nhắc) {w}: lúc phóng vào ({p['luc']:.2f} s) nằm ngoài cảnh {o['tu']:.2f}–{den:.2f} s nên người xem không thấy")
    return loi


def muc_canh(o: dict, het: float) -> dict:
    """mục ảnh trong scene.json để cổng S4, S5, S11 và chống lặp soát được đoạn phim"""
    return dict(src=o["src"], t=o["tu"], het=het, doan=True, hop=[round(v) for v in tren_man(o)])


# ---------------------------------------------------------------- cắt, đổi 30 hình/giây, bỏ tiếng
def do(f: Path) -> dict:
    """cỡ (đã xoay đúng chiều), độ dài, màu của file phim"""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_format", "-of", "json", str(f)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    j = json.loads(r.stdout or b"{}")
    if r.returncode or not j.get("streams"):
        raise ValueError(f"không đọc được hình trong {f.name}")
    s = j["streams"][0]
    xoay = next((abs(int(x["rotation"])) for x in s.get("side_data_list", []) if "rotation" in x), 0)
    w, h = (s["height"], s["width"]) if xoay % 180 == 90 else (s["width"], s["height"])
    return dict(w=w, h=h, dai=float(s.get("duration") or j["format"].get("duration") or 0), hdr=s.get("color_transfer") in ("smpte2084", "arib-std-b67"), fps=s.get("r_frame_rate"))


def cat(vao: Path, ra: Path, tu: float, dai: float, vung: list | None = None) -> tuple[int, int]:
    """phim gốc -> mp4 đúng `dai` giây, 30 hình/giây đều, không tiếng, mỗi hình tự đứng được (all-intra) nên Remotion lấy hình nào ra đúng hình đó"""
    m, n = do(vao), round(dai * FPS)
    x, y, w, h = vung or [0, 0, 1, 1]
    W, H = m["w"] * w, m["h"] * h
    k = min(1.0, SO["canh_toi_da"] / max(W, H))
    ow, oh = max(2, int(W * k) // 2 * 2), max(2, int(H * k) // 2 * 2)
    # đổi về 30 hình/giây TRƯỚC khi cắt: phim quay màn hình thường chỉ ghi hình khi có thay đổi, cắt trước là lệch giây
    loc = (f"fps={FPS}:start_time=0,trim=start_frame={round(tu * FPS)},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop=2,crop=iw*{w}:ih*{h}:iw*{x}:ih*{y}:exact=1,"
           f"scale={ow}:{oh}:flags=lanczos:out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")
    ra.parent.mkdir(parents=True, exist_ok=True)
    tam = ra.with_suffix(f".{os.getpid()}.tam.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", f"{tu + dai + 1:.3f}", "-i", str(vao), "-map", "0:v:0", "-an", "-sn", "-dn", "-map_metadata", "-1", "-vf", loc, "-frames:v", str(n),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-g", "1", "-bf", "0", "-threads", "4", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-color_range", "tv", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-movflags", "+faststart", str(tam)], check=True, stdin=subprocess.DEVNULL)
    os.replace(tam, ra)
    return ow, oh


def vet_khung(f: Path) -> list[str]:
    """vân tay từng khung hình (đã giải nén): hai file có cùng danh sách này là cùng một phim"""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-map", "0:v:0", "-f", "framemd5", "-"], stdout=subprocess.PIPE, text=True, check=True, stdin=subprocess.DEVNULL)
    return [x.split(",")[-1].strip() for x in r.stdout.splitlines() if x and not x.startswith("#")]


def khung_soat(f: Path, n: int) -> list[Path]:
    """3 khung đại diện (gần đầu, giữa, gần cuối) cho máy nhìn, tờ asset và người xem lại"""
    o = []
    for i, k in enumerate((min(3, n - 1), n // 2, max(0, n - 4)), 1):
        p = f.with_name(f"{f.stem}.k{i}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vf", f"select=eq(n\\,{k})", "-frames:v", "1", "-q:v", "2", str(p)], check=True, stdin=subprocess.DEVNULL)
        o.append(p)
    return o


def do_net(khung: list[Path]) -> dict:
    """net: độ nét của khung kém nhất (phương sai Laplace ở bề rộng 640). trong: có khung gần như một màu. dung: ba khung y như nhau"""
    import cv2
    import numpy as np
    a = [cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in khung]
    a = [cv2.resize(x, (640, max(2, round(640 * x.shape[0] / x.shape[1]))), interpolation=cv2.INTER_AREA) for x in a]
    return dict(net=round(min(float(cv2.Laplacian(x, cv2.CV_64F).var()) for x in a), 1), trong=min(float(x.std()) for x in a) < 4,
                dung=max(float(np.abs(a[0].astype(int) - x).mean()) for x in a[1:]) < 0.4)


def _sha(f: Path) -> str:
    h = hashlib.sha256()
    with open(f, "rb") as r:
        while b := r.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def file_goc(ep_path: Path, ten: str, d: dict) -> Path:
    """file: đường dẫn tuyệt đối, hoặc tính từ thư mục tập (cả hai đều ngoài git)"""
    if d.get("quay"):
        q = hashlib.sha1(json.dumps([d["quay"], d["dai"], d.get("tu", 0), d.get("khung", "trinh_duyet")], sort_keys=True).encode()).hexdigest()[:10]
        return ep_path.parent / "quay" / f"{ten}-{q}.mp4"
    return ep_path.parent / Path(d["file"]).expanduser()


def _cat_cua(d: dict, goc: Path) -> list | None:
    f = goc.with_suffix(".json")
    j = json.loads(f.read_text(encoding="utf-8")) if d.get("quay") and d.get("cat") and f.is_file() else {}
    if not (j.get("mep") and j.get("dong")):
        return d.get("cat")
    return (cat_vua_chu if j["mep"] > 1 else cat_khe)(d["cat"], j["dong"])


def cat_vua_chu(vung: list, dong: list) -> list:
    """phim quay từ 27/12/2026 khuya: vùng cắt tự nới cho trọn bề ngang mọi dòng chữ nằm trong đó, và giữ đúng tỉ lệ cửa sổ (rộng bằng cao, tính theo phần của phim):
    lệch tỉ lệ thì lúc phủ kín cửa sổ hai mép bị xén thêm. Nới ra mà kéo theo dòng phía trên người viết đã cắt bỏ (thường là thanh đầu trang, sẽ lộ nửa chừng) thì lấy cả trang"""
    le, (x, y, w, h) = SO["le_chu_mep"], vung
    for _ in range(8):
        hs = [q for q in dong if q[3] > y + 0.004 and q[1] < y + h - 0.004]
        a, b = min([x, *(q[0] - le for q in hs)]), max([x + w, *(q[2] + le for q in hs)])
        a, b = max(0.0, a), min(1.0, b)
        r = min(1.0, max(b - a, h))
        moi = cat_khe([round(min(max(0.0, a - (r - (b - a)) / 2), 1 - r), 5), round(min(y, 1 - r), 5), round(r, 5), round(r, 5)], dong)
        if moi == [x, y, w, h]:
            return [0, 0, 1, 1] if any(q[3] > y + 0.004 and q[3] <= vung[1] + 0.004 for q in dong) else moi
        x, y, w, h = moi
    return [0, 0, 1, 1]


def phong_vua_chu(p: dict, dong: list) -> dict | None:
    """mức phóng và tâm phóng để mọi dòng chữ còn trong cửa sổ đều trọn bề ngang; None = chữ đã rộng gần kín trang, không phóng"""
    le, to, x = SO["le_chu_mep"], p.get("to", 1.8), p["x"]
    for _ in range(12):
        nua = 0.5 / to
        cy = min(max(p["y"], nua), 1 - nua)
        hs = [q for q in dong if q[3] > cy - nua and q[1] < cy + nua]
        if not hs:
            return {**p, "to": to}
        a, b = max(0.0, min(q[0] for q in hs) - le), min(1.0, max(q[2] for q in hs) + le)
        moi = min(to, 1 / (b - a))
        if moi >= to - 1e-6:
            return {**p, "to": round(to, 4), "x": round(min(max(x, b - nua), a + nua), 4)}
        to = moi
        if to < 1.05:
            return None
    return None


def cat_khe(vung: list, dong: list) -> list:
    """vùng cắt người viết khai, dời lên hoặc xuống ít nhất để mép trên không cắt ngang dòng chữ nào lúc phim đã cuộn tới nơi"""
    import dong_chu
    x, y, w, h = vung
    hs = dong_chu.hang({"dong": dong}, 1)
    if y <= 0 or not any(a < y < b for a, b in hs):
        return vung
    ung = [v for q in hs for v in (q[0] - 0.004, q[1] + 0.004) if 0 <= v <= 1 - h and not any(a < v < b for a, b in hs)] + [0.0]
    return [x, round(min(ung, key=lambda v: abs(v - y)), 5), w, h]


def _dong_goc(d: dict, goc: Path) -> dict:
    """chữ trên màn lúc phim đã cuộn tới nơi (quay ghi cạnh phim); phim người đưa thì không có. Phim khai "cat" thì tính lại chỗ theo vùng cắt (phim quay từ 27/12/2026 tối)"""
    f = goc.with_suffix(".json")
    if not d.get("quay") or not f.is_file():
        return {}
    j = json.loads(f.read_text(encoding="utf-8"))
    if d.get("cat"):
        if not j.get("mep"):
            return {}
        x, y, w, h = _cat_cua(d, goc) or d["cat"]
        gon = lambda v: round(min(1.0, max(0.0, v)), 5)  # noqa: E731
        j["dong"] = [[gon((q[0] - x) / w), (q[1] - y) / h, gon((q[2] - x) / w), (q[3] - y) / h, *q[4:]] for q in j.get("dong") or [] if q[3] > y and q[1] < y + h and q[2] > x and q[0] < x + w]
        if v := j.pop("vung", None):
            a, b, c, e = gon((v[0] - x) / w), gon((v[1] - y) / h), gon((v[0] + v[2] - x) / w), gon((v[1] + v[3] - y) / h)
            j.update({"vung": [a, b, round(c - a, 5), round(e - b, 5)]} if c > a and e > b else {})
    return {k: j[k] for k in ("dong", "vung", "mep") if j.get(k)}


def dai_nguon(o: dict, dong: list) -> int:
    """bề cao dải ghi nguồn ở đáy khung phim: đủ cao để mép trên của dải rơi vào khe giữa hai dòng chữ lúc phim đã cuộn tới nơi, không dòng nào ló nửa thân trên dải"""
    import dong_chu
    goc = 92 if o["khung"] == "dien_thoai" else 78
    w, h = o["long"][2:]
    H = max(w, h * o["w"] / o["h"]) * o["h"] / o["w"]
    hs = [(a * H - (H - h) / 2, b * H - (H - h) / 2) for a, b in dong_chu.hang({"dong": dong}, 1)]
    return next((x for x in range(goc, goc + 91, 2) if not any(a - 3 < h - x < b + 3 for a, b in hs)), goc)


def luc_yen(o: dict, d: dict) -> float:
    """giây trang đã cuộn xong và đứng yên (quay_web.mjs: cuộn xong ở 62 % phim gốc)"""
    return o["tu"] + max(0.0, (d.get("tu", 0) + d["dai"]) * CUON_XONG - d.get("tu", 0)) + 0.1


def nhin_theo_cau(o: dict, caps: list, d: dict, het: float, khai: list | None = None, dau_cau: bool = False) -> None:
    """tập mới: phim quay trang thì giữ trọn bề ngang (không phóng, thanh đầu trang không bị cắt), cuộn tới nơi rồi khoanh đúng dòng câu đang nói"""
    import diem_nhin
    f = _phieu(o["src"])
    if not d.get("quay") or not f.get("dong"):
        return
    o.pop("phong", None)
    toi = luc_yen(o, d)
    ds, day = [], 1 - o.get("dai", 92 if o["khung"] == "dien_thoai" else 78) / o["long"][3] if o.get("ghi") else 1
    for x in diem_nhin.theo_cau(f["dong"], caps, f.get("vung"), khai, dau_cau):
        x0, y0, x1, y1 = x["hop"]
        if y0 > 0.005 and y1 < day - 0.005:
            ds.append([round(max(x["t"], toi), 3), *(round(v, 5) for v in (x0, y0, x1 - x0, y1 - y0))])
    ds = [x for i, x in enumerate(ds) if i + 1 == len(ds) or ds[i + 1][0] - x[0] > 0.3]
    if ds:
        o["nhin"] = []
        for x, sau in zip(ds, [*(y[0] for y in ds[1:]), het]):  # đứng lâu một dòng thì khoanh lại cho mắt có chỗ bám
            while sau - x[0] > 0.7:
                o["nhin"].append(x)
                x = [round(x[0] + BS["diem_nhin"]["yen_giay"], 3), *x[1:]]


def _khoa(d: dict, goc: Path) -> str:
    return hashlib.sha1(json.dumps([BAN, _sha(goc), d.get("tu", 0), d["dai"], d.get("cat"), SO["canh_toi_da"]]).encode()).hexdigest()


def loi_net(d: dict, p: dict, khuon: str) -> list[str]:
    """p = phiếu của đoạn đã cắt"""
    khung, o = d.get("khung", "trinh_duyet"), []
    ke = khuon in KE_CHUYEN
    _, _, w, h = long_khung(khung, [0, 0, *HOP_KE[khung]] if ke else HOP_V6)
    thu, to = 1 if ke else THU_V6, (d.get("phong") or {}).get("to", 1.8) if d.get("phong") else 1
    rong = max(w, h * p["w"] / p["h"]) * thu * to  # bề ngang phim khi phủ kín khung và phóng to nhất
    ti = p["w"] / rong
    if p["trong"]:
        o.append("có khung gần như trống một màu: chọn giây khác")
    if ti < SO["diem_anh_toi_thieu"]:
        o.append(f"phim nhỏ quá, chỉ có {p['w']} điểm ảnh bề ngang cho chỗ cần {rong:.0f}: lấy bản lớn hơn, cắt rộng hơn, hoặc phóng ít hơn")
    if p["net"] < SO["net_toi_thieu"] and not p["trong"]:
        o.append(f"phim mờ (độ nét {p['net']:g}, cần từ {SO['net_toi_thieu']:g})")
    lech = abs(math.log((p["w"] / p["h"]) / (w / h)))
    if lech > math.log(1.35):
        o.append(f"phim {p['w']}×{p['h']} lệch hẳn khung ({w / h:.2f}:1), hai mép sẽ mất nhiều: khai \"cat\" cho gần tỉ lệ này")
    return o


# ---------------------------------------------------------------- cả tập
def _doc(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8-sig"))


def _nap(ep_path: Path) -> tuple[dict, dict]:
    import khuon6
    c = khuon6.tim_canh(ep_path)
    ep = _doc(ep_path)
    return ep, _doc(c) if c.exists() else ep


def _cam(d: dict, them: list[str]) -> list[str]:
    """điều cấm cho máy nhìn: như ảnh. Riêng quay màn hình thì chữ, logo của chính trang đó là thứ cần cho xem"""
    import pixabay_media as PM
    chu = d.get("loai", "man_hinh") == "man_hinh"
    return [*PM.cam_nguoi(d.get("cam", [])), *[x for x in them if not (chu and re.search("logo|chữ|biển hiệu", x))]]


def nhin(ep: dict, d: dict, cau: list, khung: list[Path]) -> tuple[bool, str]:
    """cổng ảnh hiện có (pixabay_media.vision_ok) chấm từng khung; một khung trượt là cả đoạn trượt"""
    import asset_tap
    import pixabay_media as PM
    loi = [q["text"] for s in ep["segments"] for q in s["phrases"]]
    loi = " ".join(loi[i - 1] for i in dict.fromkeys(cau) if 0 < i <= len(loi))
    for i, f in enumerate(khung, 1):
        ok, vi = PM.vision_ok(PM.open_rgb(f), dict(cham="mat_thuong", subject=d["mo_ta"], meaning=d["mo_ta"], forbid=_cam(d, asset_tap.CAM_LUON)), sentence=loi)
        if not ok:
            return False, f"khung {i}: {vi}"
    return True, "đạt"


def lam(ep_path: Path, nhin_anh: bool = True) -> tuple[int, list[str]]:
    """chuẩn bị mọi đoạn phim được dùng. Đã cắt đúng rồi thì giữ nguyên. -> (mã, lỗi)"""
    import asset_tap
    import pixabay_media as PM
    ep, C = _nap(ep_path)
    khuon, loi, cho = ep.get("khuon"), [], []
    ds = C.get("doan") or {}
    for ten, cau in ten_dung(C).items():
        w = f"đoạn phim {ten}"
        if ten not in ds:
            loi.append(f"{w}: chưa khai ở \"doan\"")
            continue
        d, e = ds[ten], loi_khai(ten, ds[ten])
        if not e and (x := asset_tap._cam_anh(d["mo_ta"])):
            e = [f"{w}: {x}"]
        if e:
            loi += e
            continue
        goc = file_goc(ep_path, ten, d)
        try:
            if d.get("quay") and not goc.exists():
                q = d["quay"]
                den_co(lambda den: quay(q["url"], goc, d.get("khung", "trinh_duyet"), khuon or "v6", d.get("tu", 0) + d["dai"], den, q.get("an"), q.get("cho", 1.5)), q.get("den"))
            if not goc.is_file():
                loi.append(f"{w}: không có file {goc}")
                continue
            src = duong(ep["id"], ten)
            ra, p, khoa = PUB / src, _phieu(src), _khoa(d, goc)
            if p.get("khoa") != khoa or not ra.is_file() or p.get("sha") != _sha(ra):
                m = do(goc)
                if m["hdr"]:
                    loi.append(f"{w}: phim quay kiểu HDR, màu sẽ sai: xuất lại bản thường (SDR) rồi chạy lại")
                    continue
                if m["dai"] + 0.1 < d.get("tu", 0) + d["dai"]:
                    loi.append(f"{w}: file gốc dài {m['dai']:.1f} giây, không đủ để lấy {d['dai']:g} giây từ giây {d.get('tu', 0):g}")
                    continue
                rong, cao = cat(goc, ra, d.get("tu", 0), d["dai"], _cat_cua(d, goc))
                p = dict(khoa=khoa, sha=_sha(ra), w=rong, h=cao, n=round(d["dai"] * FPS), goc=f"{m['w']}x{m['h']}", **do_net(khung_soat(ra, round(d["dai"] * FPS))), **_dong_goc(d, goc))
                print(f"[ĐOẠN PHIM] {src}: {rong}×{cao}, {d['dai']:g} giây, {FPS} hình/giây, không tiếng, độ nét {p['net']:g}")
            e = loi_net(d, p, khuon or "v6")
            if p["dung"]:
                print(f"[ĐOẠN PHIM] nhắc: {ten} đứng im từ đầu tới cuối, dùng ảnh chụp thì gọn hơn")
            dau = hashlib.sha1(json.dumps([d["mo_ta"], d.get("cam"), cau, p["sha"]]).encode()).hexdigest()
            if not e and nhin_anh and p.get("nhin") != dau:
                ok, vi = nhin(ep, d, cau, [ra.with_name(f"{ten}.k{i}.jpg") for i in (1, 2, 3)])
                if not ok and PM.CHUA_CHAM in vi:
                    cho.append(ten)
                elif not ok:
                    e = [f"máy nhìn không nhận, {vi}"]
                else:
                    p["nhin"] = dau
            ra.with_suffix(".json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
            asset_tap._ghi_credit(ep_path, dict(src=src, provider="doan_phim", id=f"{_sha(goc)[:16]}@{d.get('tu', 0):g}", kind="video", loai=d.get("loai", "man_hinh"), page_url=nguon_cua(d), license=d["quyen"], tags=d["mo_ta"]))
            loi += [f"{w}: {x}" for x in e]
        except (ValueError, LoiQuay, subprocess.CalledProcessError) as x:
            loi.append(f"{w}: {x if not isinstance(x, subprocess.CalledProcessError) else 'ffmpeg không cắt được file này'}")
    for x in loi:
        print("[ĐOẠN PHIM] LỖI", x)
    if cho:
        print(f"[ĐOẠN PHIM] DỪNG: máy nhìn lỗi hoặc hết hạn mức, chưa chấm được {cho}. Phim đã cắt giữ nguyên, chạy lại lệnh này là chấm tiếp.")
    return (3 if loi else MAY_NHIN_LOI if cho else 0), loi


def kiem(ep_path: Path) -> list[str]:
    """soát mọi đoạn phim được dùng: đủ khai, đúng bản đã cắt, đã qua máy nhìn, có nguồn. Không cắt, không gọi ai"""
    import asset_tap
    ep, C = _nap(ep_path)
    cr, ds, o = asset_tap._credits(ep_path), C.get("doan") or {}, []
    for ten, cau in ten_dung(C).items():
        d, src, w = ds.get(ten), duong(ep["id"], ten), f"đoạn phim {ten}"
        e = [f"{w}: chưa khai ở \"doan\""] if d is None else loi_khai(ten, d)
        if e:
            o += e
            continue
        p, goc = _phieu(src), file_goc(ep_path, ten, d)
        if not (PUB / src).is_file() or not p:
            o.append(f"{w}: chưa chuẩn bị (python scripts/doan_phim.py lam {ep_path})")
            continue
        if p.get("sha") != _sha(PUB / src) or (goc.is_file() and p["khoa"] != _khoa(d, goc)) or p["n"] != round(d["dai"] * FPS):
            o.append(f"{w}: khai báo hoặc file đã đổi sau khi cắt, chạy lại lệnh lam")
        elif p.get("nhin") != hashlib.sha1(json.dumps([d["mo_ta"], d.get("cam"), cau, p["sha"]]).encode()).hexdigest():
            o.append(f"{w}: chưa qua máy nhìn, chạy lại lệnh lam")
        o += [f"{w}: {x}" for x in loi_net(d, p, ep.get("khuon") or "v6")]
        c = cr.get(src) or {}
        if c.get("license") != d["quyen"] or c.get("page_url") != nguon_cua(d):
            o.append(f"{w}: credits.json chưa ghi đúng nguồn và quyền dùng")
    return o


# ---------------------------------------------------------------- quay trang web công khai
class LoiQuay(Exception):
    pass


CAM_URL = re.compile(r"(^|/)((wp|user|member|customer)[-_])?(log[-_]?in|sign[-_]?in|sign[-_]?up|log[-_]?out|dang[-_]?nhap|sso|auth|oauth2?|checkout|accounts?|password|admin)(\.\w+)?(/|$)", re.I)


def loi_url(url, mang: bool = True) -> str | None:
    """chỉ quay trang công khai: http(s), không kèm tên đăng nhập, không phải trang đăng nhập, không phải máy trong mạng nhà"""
    try:
        u = urllib.parse.urlsplit(url if isinstance(url, str) else "")
        host = u.hostname
        cong = u.port
    except ValueError:
        return "địa chỉ trang không đọc được"
    if u.scheme not in ("http", "https") or not host:
        return "địa chỉ trang phải bắt đầu bằng https://"
    if u.username or u.password or re.search(r"(token|key|secret|session|password|sig)=", u.query, re.I):
        return "địa chỉ trang có kèm khoá hoặc tên đăng nhập"
    duong = re.sub(r"^/accounts?/(?=(answer|articles?|topic)/)", "/", u.path) if re.match(r"(support|help)\.", host) else u.path  # bài trợ giúp công khai VỀ tài khoản, không phải trang tài khoản
    if CAM_URL.search(duong):
        return "đây là trang đăng nhập hoặc tài khoản, chỉ quay trang công khai"
    if host == "localhost" or "." not in host and ":" not in host or host.endswith((".local", ".internal", ".lan", ".ts.net")):
        return "máy trong mạng nội bộ, chỉ quay trang công khai"
    ds = [host]
    if mang:
        try:
            ds = [x[4][0] for x in socket.getaddrinfo(host, cong or 443, type=socket.SOCK_STREAM)]
        except OSError:
            return f"không tìm thấy trang {host}"
    for x in ds:
        try:
            if not ipaddress.ip_address(x.split("%")[0]).is_global:
                return "máy trong mạng nội bộ, chỉ quay trang công khai"
        except ValueError:
            pass
    return None


def tim_chrome() -> str:
    ds = [os.environ.get("VH_CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome"), shutil.which("chromium"),
          *map(str, sorted((ROOT / "remotion-app" / "node_modules" / ".remotion").glob("**/chrome-headless-shell")))]
    for x in ds:
        if x and Path(x).is_file():
            return x
    raise LoiQuay("không có trình duyệt: cài Google Chrome, hoặc chạy `npx remotion browser ensure` trong remotion-app")


def quay(url: str, ra: Path, khung: str = "trinh_duyet", khuon: str = "v6", dai: float = 4, den: str | None = None, an: str | None = None, cho: float = 1.5, _thu: bool = False) -> dict:
    """quay một trang công khai thành mp4. Trình duyệt mới tinh, không đăng nhập; mọi lệnh gửi dữ liệu (POST…) và trang theo dõi bị chặn.
    Chụp từng khung rồi ghép nên luôn đủ 30 hình/giây, không giật. den: chữ trên trang cần cuộn tới. an: bộ chọn CSS cần ẩn. _thu: chỉ cho test, mở trang trên máy này"""
    e = None if _thu else loi_url(url)
    if e:
        raise LoiQuay(e)
    rong, dpr = (390, 4) if khung == "dien_thoai" else (540, 3)
    cao = round(rong / _ti_le(khung, khuon) / 2) * 2
    ra.parent.mkdir(parents=True, exist_ok=True)
    tam = ra.with_suffix(f".{os.getpid()}.tam.mp4")
    with tempfile.TemporaryDirectory(prefix="quay_", ignore_cleanup_errors=True) as ho_so:
        cfg = dict(url=url, ra=str(tam), chrome=tim_chrome(), hoSo=ho_so, rong=rong, cao=cao, dpr=dpr, fps=FPS, khung=round(dai * FPS), den=den, an=an, cho=cho, dienThoai=khung == "dien_thoai", thu=_thu)
        kq = _chay_trinh_duyet(cfg)
    os.replace(tam, ra)
    kq = dict(url=url, tieu_de=kq.get("tieu_de", ""), quay_luc=time.strftime("%Y-%m-%d %H:%M"), khung=khung, co=f"{rong * dpr}x{cao * dpr}", chan=kq.get("chan", 0), **{x: kq[x] for x in ("dong", "vung", "mep") if kq.get(x)}, **({"cho_can_xem": kq["cho"]} if kq.get("cho") else {}))
    ra.with_suffix(".json").write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")
    return kq


def den_co(viec, den: str | None):
    """người viết đoán sai chữ cần cuộn tới thì vẫn lấy trang đó (chụp đầu trang, quay cuộn xuống) và báo lại; máy nhìn quyết có hợp câu không"""
    try:
        return viec(den)
    except LoiQuay as e:
        if not den or "không có chữ" not in str(e):
            raise
        print(f"[ĐOẠN PHIM] nhắc: {e}; lấy trang mà không cuộn tới chữ đó")
        return viec(None)


RONG_CHUP = 390  # bề ngang trang lúc chụp (bằng điện thoại), chụp nét gấp 3: chữ thân bài 16 px thành 14,5–16 px trên điện thoại rộng 390, khỏi phải phóng to làm câu chữ bị cắt mép (bản 480 được 12–13 px)
RONG_CHUP_CU = (480,)  # khổ của ảnh đã chụp trước đó, vẫn dùng được


def chup(url: str, ra: Path, ti_le: str = "3:2", den: str | None = None, an: str | None = None, cho: float = 1.5, _thu: bool = False) -> dict:
    """chụp một trang công khai thành ảnh (cùng luật an toàn với `quay`). ti_le: "rộng:cao" của khung ảnh; den: chữ trên trang cần cuộn tới"""
    from PIL import Image
    e = None if _thu else loi_url(url)
    if e:
        raise LoiQuay(e)
    a, b = (float(x) for x in ti_le.split(":"))
    ra.parent.mkdir(parents=True, exist_ok=True)
    tam = ra.with_suffix(f".{os.getpid()}.tam.png")
    with tempfile.TemporaryDirectory(prefix="chup_", ignore_cleanup_errors=True) as ho_so:
        kq = _chay_trinh_duyet(dict(url=url, ra=str(tam), chrome=tim_chrome(), hoSo=ho_so, rong=RONG_CHUP, cao=round(RONG_CHUP * b / a / 2) * 2, dpr=3, den=den, an=an, cho=cho, dienThoai=False, thu=_thu, chup=True))
    with Image.open(tam) as im:
        im.convert("RGB").save(ra, **({"quality": 95} if ra.suffix.lower() in (".jpg", ".jpeg", ".webp") else {}))
    tam.unlink()
    if kq.get("dong"):
        import dong_chu
        dong_chu.ghi(ra, kq, RONG_CHUP, mep=1)
    return dict(url=url, tieu_de=kq.get("tieu_de", ""), chup_luc=time.strftime("%Y-%m-%d %H:%M"), **({"cho_can_xem": kq["cho"]} if kq.get("cho") else {}))


def _chay_trinh_duyet(cfg: dict) -> dict:
    r = subprocess.run(["node", str(ROOT / "scripts" / "quay_web.mjs")], input=json.dumps(cfg), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=240)
    try:
        kq = json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        kq = {"loi": f"trình duyệt dừng giữa chừng: {r.stderr.strip()[-300:]}"}
    if kq.get("loi"):
        raise LoiQuay(kq["loi"])
    return kq


# ---------------------------------------------------------------- Pixabay (phần thêm)
def tim_pixabay(tu_khoa: str) -> list[dict]:
    """phim Pixabay dài đủ, tag không nói thẳng là chụp mặt người"""
    import pixabay_media as PM
    k = PM._key()
    if not k:
        raise LoiQuay("chưa có PIXABAY_API_KEY")
    try:
        hits = json.loads(PM._get("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(dict(key=k, q=tu_khoa[:100], safesearch="true", video_type="film", per_page=30))))["hits"]
    except Exception as e:  # noqa: BLE001  không in địa chỉ: trong đó có khoá
        raise LoiQuay(f"Pixabay không trả lời ({type(e).__name__})") from None
    o = []
    for h in hits:
        v = next((h["videos"][c] for c in ("large", "medium") if (h["videos"].get(c) or {}).get("url") and h["videos"][c]["width"] <= 2600), None)
        if v and h["duration"] >= SO["dai"][0] and not PM.banned({"tags": h.get("tags"), "page_url": h.get("pageURL")}, PM.cam_nguoi([]), "mat_thuong"):
            o.append(dict(id=h["id"], trang=h["pageURL"], tac_gia=h.get("user"), tag=h.get("tags"), dai=h["duration"], co=f"{v['width']}x{v['height']}", tai=v["url"]))
    return o


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="viec", required=True)
    for v in ("lam", "kiem"):
        s = sub.add_parser(v)
        s.add_argument("episode_json", type=Path)
        if v == "lam":
            s.add_argument("--khong-nhin", action="store_true", help="chỉ cắt và đo nét, chưa gọi máy nhìn (đoạn phim chưa được coi là đạt)")
    s = sub.add_parser("quay")
    s.add_argument("url")
    s.add_argument("ra", type=Path)
    s.add_argument("--khung", choices=list(KHUNG), default="trinh_duyet")
    s.add_argument("--khuon", choices=["v6", *KE_CHUYEN], default="v6", help="để quay đúng tỉ lệ khung của khuôn")
    s.add_argument("--dai", type=float, default=4)
    s.add_argument("--den", help="chữ trên trang cần cuộn tới")
    s.add_argument("--an", help="bộ chọn CSS cần ẩn, vd bảng xin cookie")
    s.add_argument("--cho", type=float, default=1.5, help="chờ thêm mấy giây sau khi trang tải xong")
    s = sub.add_parser("chup")
    s.add_argument("url")
    s.add_argument("ra", type=Path)
    s.add_argument("--ti-le", default="3:2")
    s.add_argument("--den", help="chữ trên trang cần cuộn tới")
    s.add_argument("--an", help="bộ chọn CSS cần ẩn")
    s = sub.add_parser("tim")
    s.add_argument("tu_khoa")
    s.add_argument("--tai", type=int)
    s.add_argument("--ra", type=Path)
    a = ap.parse_args()
    try:
        if a.viec == "quay":
            if not 1 <= a.dai <= 12:
                sys.exit("[ĐOẠN PHIM] --dai từ 1 tới 12 giây")
            return print(json.dumps(quay(a.url, a.ra.resolve(), a.khung, a.khuon, a.dai, a.den, a.an, a.cho), ensure_ascii=False, indent=1))
        if a.viec == "chup":
            return print(json.dumps(chup(a.url, a.ra.resolve(), a.ti_le, a.den, a.an), ensure_ascii=False, indent=1))
        if a.viec == "tim":
            ds = tim_pixabay(a.tu_khoa)
            if a.tai is None:
                return print("\n".join(f"{x['id']} · {x['dai']} giây · {x['co']} · {x['tag']} · {x['trang']}" for x in ds) or "không có phim hợp")
            x = next((x for x in ds if x["id"] == a.tai), None)
            if not x or not a.ra:
                sys.exit("[ĐOẠN PHIM] --tai lấy số trong danh sách vừa tìm, kèm --ra <file.mp4>")
            import pixabay_media as PM
            a.ra.parent.mkdir(parents=True, exist_ok=True)
            a.ra.write_bytes(PM._get(x["tai"], timeout=120))
            return print(json.dumps(dict(file=str(a.ra), loai="phim", nguon=x["trang"], quyen=f"Pixabay Content License, tác giả {x['tac_gia']}"), ensure_ascii=False, indent=1))
    except LoiQuay as e:
        sys.exit(f"[ĐOẠN PHIM] LỖI: {e}")
    import mau
    p = mau.ban_lam(a.episode_json)
    if a.viec == "kiem":
        loi = kiem(p)
        print("\n".join(f"[ĐOẠN PHIM] LỖI {x}" for x in loi) or "[ĐOẠN PHIM] ĐẠT")
        sys.exit(3 if loi else 0)
    if not os.environ.get("VH_MODE"):
        sys.exit("[ĐOẠN PHIM] thiếu VH_MODE (run | edit)")
    import active
    active.use(_doc(p)["id"])
    sys.exit(lam(p, not a.khong_nhin)[0])


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""qa_nhac.py — cổng NHẠC và MỨC GIỌNG, chặn FINAL ở mọi khuôn (Sếp chốt 24/12/2026: "nhạc nền chỉ có âm lượng = 20% của voice thôi, voice
thì phải có âm lượng chuẩn của video"). qa_v6.py và run_qa.py cùng gọi. Số nằm ở config/bang_so.json (video, nhac).

Đo trên CHÍNH FILE VIDEO CUỐI, không tin hệ số lúc trộn: có giọng sạch (voice.mp3) và đoạn nhạc của tập, chiếu tiếng của video lên hai lớp đó để
biết mỗi lớp thật sự nằm trong video ở mức nào. Trộn sai, tự hạ nhạc, chuẩn âm lượng bơm nhạc, nhầm đoạn nhạc đều lộ ra.
  1 bài trong kho, đúng sha256, đúng đoạn, đúng không khí, khác 3 tập gần nhất
  2 riêng giọng đạt do_to_lufs ± do_to_sai_so
  3 nhạc dưới giọng nhac_db_duoi_giong ± sai_so_db; từng 5 giây không lệch mức chung quá deu_db; im trong các chỗ lặng của nhát búa
  4 đỉnh thật cả bài ≤ dinh_dbtp

  python scripts/qa_nhac.py <video> --episode episodes/<id>/episode.json
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nhac  # noqa: E402
from bang_so import BS  # noqa: E402

SR = nhac.SR
FF = "ffmpeg"


def _pcm(p: Path, af: str = "anull") -> np.ndarray:
    raw = subprocess.run([FF, "-v", "error", "-i", str(p), "-vn", "-af", f"{af},aresample={SR}", "-ac", "2", "-f", "f32le", "pipe:1"], stdout=subprocess.PIPE,
                         stdin=subprocess.DEVNULL, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def _db(x: np.ndarray) -> float:
    return float(10 * np.log10(np.mean(np.square(x, dtype=np.float64)) + 1e-12))


def _tre(x: np.ndarray, r: np.ndarray, toi_da: int = SR // 10) -> int:
    """r nằm trễ bao nhiêu mẫu trong x (±0,1 s)"""
    n = 1 << int(np.ceil(np.log2(len(x) + len(r))))
    c = np.fft.irfft(np.fft.rfft(x, n) * np.conj(np.fft.rfft(r, n)), n)
    c = np.concatenate([c[-toi_da:], c[:toi_da + 1]])
    return int(np.argmax(c)) - toi_da


def _dich(r: np.ndarray, tre: int, n: int) -> np.ndarray:
    o = np.zeros((n, *r.shape[1:]), np.float32)
    a, b = max(0, tre), max(0, -tre)
    k = min(n - a, len(r) - b)
    o[a:a + k] = r[b:b + k]
    return o


def do(video: Path, giong: Path, nhac_wav: Path, loc: str, cut: list = ()) -> dict:
    """mức thật của giọng và nhạc trong video. nhac_wav + loc: đoạn nhạc và bộ lọc của tập (build_episode.loc_nhac)"""
    from build_episode import lufs
    x2, v2, m2 = _pcm(video), _pcm(giong), _pcm(nhac_wav, loc)
    x, n = x2.mean(1), len(x2)
    v = _dich(v2.mean(1), _tre(x, v2.mean(1)), n)
    gv = float(x @ v / (v @ v))
    tre = _tre(x - gv * v, m2.mean(1))
    m, m2 = _dich(m2.mean(1), tre, n), _dich(m2, tre, n)
    gv, gm = np.linalg.solve([[v @ v, v @ m], [v @ m, m @ m]], [x @ v, x @ m])
    muc_v = _db(v2) + 20 * np.log10(max(gv, 1e-6))  # như bgm_volume: giọng tính cả bài
    # chỗ nhạc chơi bình thường: ngoài chỗ lặng, ngoài lúc nổi lên và nhỏ dần
    N, t = BS["nhac"], np.arange(n) / SR
    noi, w = float(N["noi_len_giay"]), int(N["cua_so_giay"])
    choi = t < n / SR - float(N["nho_dan_giay"]) - 0.1
    for a, b in cut:
        choi &= (t < a - 0.05) | (t > b + noi + 0.05)
    dau = nhac.lang(cut)[0]
    choi &= t > dau + noi
    muc_m = _db(m2[choi]) + 20 * np.log10(max(gm, 1e-6))
    con, cua = x - gv * v, []
    for a in range(0, n - w * SR + 1, SR):  # từng cửa sổ 5 giây, hệ số đo lại riêng: tự hạ nhạc khi có giọng thì lộ ở đây
        c = slice(a, a + w * SR)
        if choi[c].mean() > 0.8:
            k = choi[c]
            g = float(con[c][k] @ m[c][k] / (m[c][k] @ m[c][k] + 1e-9))
            cua.append((_db(m2[c][k]) + 20 * np.log10(max(g, 1e-6)) - muc_v, a / SR))
    lo = 0.0  # phần nhạc còn nghe được trong chỗ lặng, so với nhạc chưa cắt
    if cut:
        tho = _dich(_pcm(nhac_wav, ",".join(p for p in _tach(loc) if not re.match(r"volume=0:enable|afade", p))).mean(1), tre, n)
        for a, b in cut:
            k = slice(int((max(a, 0) + 0.05) * SR), int(max(a, 0) * SR) + int((b - max(a, 0) - 0.05) * SR))
            if b - a > 0.3 and np.abs(tho[k]).sum() > 0:
                lo = max(lo, abs(float(con[k] @ tho[k] / (tho[k] @ tho[k]))) / max(gm, 1e-6))
    dinh = re.findall(r"Peak:\s*(-?[\d.]+)\s*dBFS", subprocess.run([FF, "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                                                                   stderr=subprocess.PIPE, text=True).stderr)
    r = dict(giong_lufs=round(lufs(FF, giong) + 20 * np.log10(max(gv, 1e-6)), 2), nhac_so_giong_db=round(muc_m - muc_v, 2),
                to_nhat_db=round(max(cua)[0], 2) if cua else None, to_nhat_luc=max(cua)[1] if cua else None, nho_nhat_db=round(min(cua)[0], 2) if cua else None,
                nho_nhat_luc=min(cua)[1] if cua else None, con_trong_cho_lang=round(lo, 2), ca_bai_lufs=round(lufs(FF, video), 2), dinh_dbtp=float(dinh[-1]))
    return {k: v if v is None else round(float(v), 2) for k, v in r.items()}


def _tach(loc: str) -> list[str]:
    """tách chuỗi bộ lọc theo dấu phẩy nằm ngoài nháy đơn"""
    return re.findall(r"(?:[^,']|'[^']*')+", loc)


def xet(d: dict) -> list[str]:
    V, N = BS["video"], BS["nhac"]
    dich, loi = V["nhac_db_duoi_giong"], []
    if abs(d["giong_lufs"] - V["do_to_lufs"]) > V["do_to_sai_so"]:
        loi.append(f"riêng giọng {d['giong_lufs']} LUFS, phải {V['do_to_lufs']} ± {V['do_to_sai_so']}")
    if abs(d["nhac_so_giong_db"] - dich) > N["sai_so_db"]:
        loi.append(f"nhạc {d['nhac_so_giong_db']} dB so với giọng, phải {dich} ± {N['sai_so_db']}")
    for k, ten in (("to_nhat", "to"), ("nho_nhat", "nhỏ")):
        if d[f"{k}_db"] is not None and abs(d[f"{k}_db"] - dich) > N["deu_db"]:
            loi.append(f"nhạc không đều: {ten} nhất {d[f'{k}_db']} dB so với giọng ở giây {d[f'{k}_luc']:.0f}, phải {dich} ± {N['deu_db']}")
    if d["con_trong_cho_lang"] > 0.35:  # tiếng búa làm nhiễu phép đo, không cắt thì ra gần 1
        loi.append(f"nhạc còn {d['con_trong_cho_lang']:.0%} trong chỗ phải lặng quanh nhát búa")
    if d["dinh_dbtp"] > N["dinh_dbtp"]:
        loi.append(f"đỉnh {d['dinh_dbtp']} dBTP, tối đa {N['dinh_dbtp']}")
    return loi


def cong(video: Path, ep: dict, giong: Path, dur: float, cut: list = (), khong_khi: str | None = None) -> dict:
    """cổng chặn dùng cho qa_v6 và run_qa"""
    from build_episode import loc_nhac
    loi = nhac.loi(ep) or nhac.loi_bai(ep, khong_khi or ep.get("khongKhi"))
    if nhac.loi(ep):
        return {"pass": False, "loi": loi}
    d = do(video, giong, *loc_nhac(FF, ep, giong, dur, cut), cut)
    loi += xet(d)
    return {"pass": not loi, "loi": loi, "bai": ep["bgmFile"], "tu_giay": ep["bgmBatDau"], **d}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--episode", required=True)
    a = ap.parse_args()
    import active
    import khuon6
    p = Path(a.episode).resolve()
    ep = json.loads(p.read_text(encoding="utf-8-sig"))
    active.use(ep["id"])
    v6 = ep.get("khuon") == "v6"
    k = json.loads((active.src_dir(ep["id"]) / ("k6_mix.json" if v6 else "scene.json")).read_text(encoding="utf-8"))
    kk = json.loads(khuon6.tim_canh(p).read_text(encoding="utf-8")).get("khong_khi") if v6 else None
    r = cong(Path(a.video), ep, active.pub_dir(ep["id"]) / "voice.mp3", k["dur"] if v6 else k["durationSec"], k["music_cut"] if v6 else (), kk)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    main()

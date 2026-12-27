#!/usr/bin/env python3
"""nhac.py — kho nhạc nền: file, đoạn nhạc của từng tập, lệnh tải và kiểm (Sếp giao 24/12/2026).

File mp3 KHÔNG nằm trong git (giấy phép Pixabay cấm phát lại nguyên file). Repo chỉ giữ assets/kho/nhac.json: link, sha256 và các đoạn hợp dùng.
Chỗ để file: VH_NHAC_DIR, không đặt thì $VH_HOME/data/kien-thuc-ecom/_nhac/ (vh_paths.nhac_dir).

Mỗi tập lưu trong episode.json: "bgmFile" (tên file trong kho) và "bgmBatDau" (giây bắt đầu, là đầu một đoạn trong nhac.json). Bài có hai đoạn cùng đầu
(một ngắn, một dài) thì đoạn đứng sau có thêm "bgmDen" (giây cuối đoạn); tập không có trường này dùng đoạn đứng trước, đúng như lúc nó được dựng.
MỌI chỗ cần nhạc (đo mức, san mức, trộn, nghe thử giọng trên nền nhạc, dò nhịp) gọi cat(): cùng một đoạn, cắt từ file đã kiểm sha256.
Không có bài mặc định: thiếu bài, thiếu file, sai sha256 hay sai đoạn thì báo LoiNhac, không dùng bài khác thay.

  python scripts/nhac.py kiem                        # đủ 10 file, đúng sha256? (mã 1 nếu thiếu hoặc sai)
  VH_MODE=run python scripts/nhac.py tai             # tải file còn thiếu theo link trong nhac.json, chỉ nhận khi đúng sha256
  python scripts/nhac.py do <file.mp3> [--dai 64]    # đo một bài, in các đoạn hợp dùng (khi thêm bài vào kho)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import khuon6  # noqa: E402
from bang_so import BS, ho_v6  # noqa: E402
import vh_paths  # noqa: E402

SR = 48000
DU = 6.0      # giây nhạc cắt dư sau cuối video: đường san mức nhìn quá cuối bài vài giây
NOI = 0.03    # giây chồng mờ ở chỗ nối khi buộc phải lặp
SAI_TU = 0.01
TRUONG = ("bgmFile", "bgmBatDau", "bgmDen")


class LoiNhac(RuntimeError):
    pass


# ---------------------------------------------------------------- kho
def bai(ten: str | None) -> dict:
    if not ten:
        raise LoiNhac("tập chưa có bài nhạc (episode.json \"bgmFile\"); không có bài mặc định")
    b = next((b for b in khuon6.doc_kho("nhac")["bai"] if b["file"] == ten), None)
    if not b:
        raise LoiNhac(f"bài nhạc {ten} không có trong kho (assets/kho/nhac.json); chọn lại: asset_tap.py lam, hoặc sửa bgmFile")
    return b


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tep(b: dict) -> Path:
    """đường dẫn file đã kiểm sha256"""
    p = vh_paths.nhac_dir() / b["file"]
    if not p.exists():
        raise LoiNhac(f"thiếu file nhạc {p}; tải: VH_MODE=run python scripts/nhac.py tai")
    if _sha(p) != b["sha256"]:
        raise LoiNhac(f"file nhạc {p} sai sha256 so với assets/kho/nhac.json; không dùng. Dời file đó đi rồi chạy: VH_MODE=run python scripts/nhac.py tai")
    return p


# ---------------------------------------------------------------- chọn bài: đúng không khí, khác các tập gần nhất
def da_dung(ep_id: str) -> list:
    """bài nhạc của các tập trước tập này, gần nhất trước"""
    import anti_repeat as AR
    fp = next((f for f in AR.all_fingerprints() if f.get("id") == ep_id), None)
    return [f.get("bgm") for f in AR.previous(fp or {"id": ep_id})]


def hop(khong_khi: str | None, truoc: list) -> list[dict]:
    """các bài được dùng: khác 3 tập gần nhất VÀ đúng không khí. Cả hai bài của không khí đó vừa dùng thì mới được lấy bài không khí khác"""
    K = khuon6.doc_kho("nhac")
    if khong_khi not in K["khong_khi"]:
        raise LoiNhac(f"không khí nhạc {khong_khi!r} không có, phải là một trong: {', '.join(K['khong_khi'])}")
    con = [b for b in K["bai"] if b["file"] not in truoc[:int(BS["nhac"]["khac_tap_truoc"])]]
    return [b for b in con if b["khong_khi"] == khong_khi] or con


def chon_bai(khong_khi: str | None, truoc: list, dai: float = 0.0) -> dict:
    """trong các bài được dùng, lấy bài có đoạn đủ `dai` giây, rồi tới bài ít dùng nhất"""
    ds = hop(khong_khi, truoc)
    return min(ds, key=lambda b: (max(map(_dai, b["doan"])) < dai, truoc.count(b["file"]), ds.index(b)))


def loi_bai(ep: dict, khong_khi: str | None) -> list[str]:
    """bài của tập có đúng không khí và khác 3 tập gần nhất không"""
    try:
        ds, b = hop(khong_khi, da_dung(ep["id"])), bai(ep.get("bgmFile"))
    except LoiNhac as e:
        return [str(e)]
    return [] if b in ds else [f"bài {b['file']} ({b['khong_khi']}) sai không khí «{khong_khi}» của tập hoặc vừa dùng ở {BS['nhac']['khac_tap_truoc']} tập gần nhất; dùng được: {', '.join(x['file'] for x in ds)}"]


def chuan_bi(ep_path: Path, ep: dict) -> dict:
    """trước khi đọc giọng và trộn. Khuôn v6: bước asset đã chọn, chỉ điền đoạn nếu thiếu. Khuôn khác: máy chọn theo episode.json "khongKhi",
    giữ bài người viết ghi nếu bài đó đúng luật"""
    if not ho_v6(ep):
        kk, truoc = ep.get("khongKhi"), da_dung(ep["id"])
        duoc = hop(kk, truoc)
        if not ep.get("bgmFile") or bai(ep["bgmFile"]) not in duoc:
            b = chon_bai(kk, truoc, uoc_dai(ep, du=False))
            print(f"[NHẠC] máy chọn {b['file']} ({b['khong_khi']}) thay cho {ep.get('bgmFile')}")
            return gan(ep_path, ep, b, chon_doan(b, uoc_dai(ep)))
    return gan(ep_path, ep)


# ---------------------------------------------------------------- lặng quanh nhát búa
def lang(cut: list) -> tuple[float, str]:
    """(giây nhạc bắt đầu, bộ lọc lặng) theo đúng các chỗ lặng của bản dựng, không giả định búa ở cuối video. Chỗ lặng ở ngay đầu (búa mở màn):
    nhạc chỉ bắt đầu khi hết lặng, để vào đúng đầu đoạn chứ không hở ra một mẩu trước nhát búa rồi vào lại giữa ô nhịp. Sau chỗ lặng nhạc nổi lên dần"""
    noi = float(BS["nhac"]["noi_len_giay"])
    dau = max([b for a, b in cut if a <= 1.5], default=0.0)
    con = [(a, b) for a, b in cut if b > dau]
    loc = [f"adelay={round(dau * 1000)}:all=1"] * (dau > 0) + [f"volume=0:enable='between(t,{a},{b})'" for a, b in con]
    return dau, ",".join(loc + [f"afade=t=in:st={b}:d={noi}:enable='between(t,{b},{b + noi:.3f})'" for b in [dau] * (dau > 0) + [b for _, b in con]])


# ---------------------------------------------------------------- đoạn
def _dai(d: dict) -> float:
    return d["den"] - d["tu"]


def chon_doan(b: dict, dai: float, so: int | None = None) -> dict:
    """đoạn dài đủ `dai` giây. so: số thứ tự đoạn người viết cảnh chỉ định (từ 1). Không đoạn nào đủ: lấy đoạn dài nhất, lúc cắt sẽ lặp"""
    ds = b["doan"]
    du = [d for d in ds if _dai(d) >= dai]
    if so is None:
        return du[0] if du else max(ds, key=_dai)
    if not (isinstance(so, int) and 1 <= so <= len(ds)):
        raise LoiNhac(f"bài {b['file']} không có đoạn {so!r}, chỉ có đoạn 1 đến {len(ds)}")
    if du and ds[so - 1] not in du:
        raise LoiNhac(f"đoạn {so} của {b['file']} dài {_dai(ds[so - 1]):.0f} s, video cần {dai:.0f} s; đoạn đủ dài: {[ds.index(d) + 1 for d in du]}")
    return ds[so - 1]


def chi_dinh(C: dict, dai: float) -> tuple[dict, dict] | None:
    """canh.json "nhac": "<file>" hoặc {"bai": "<file>", "doan": 2} -> (bài, đoạn). Bỏ trống: None, máy tự chọn"""
    n = C.get("nhac")
    if not n:
        return None
    n = {"bai": n} if isinstance(n, str) else n
    b = bai(n.get("bai"))
    return b, chon_doan(b, dai, n.get("doan"))


def doan(ep: dict) -> tuple[dict, dict]:
    """(bài, đoạn) tập đang dùng"""
    b, tu, den = bai(ep.get("bgmFile")), ep.get("bgmBatDau"), ep.get("bgmDen")
    if tu is None:
        raise LoiNhac("tập chưa có giây bắt đầu của nhạc (episode.json \"bgmBatDau\")")
    d = next((d for d in b["doan"] if abs(d["tu"] - float(tu)) < SAI_TU and (den is None or abs(d["den"] - float(den)) < SAI_TU)), None)
    if not d:
        raise LoiNhac(f"bgmBatDau {tu}" + (f", bgmDen {den}" if den is not None else "") + f" không phải đoạn nào của {b['file']}: {[(d['tu'], d['den']) for d in b['doan']]}")
    return b, d


def khai(b: dict, d: dict) -> dict:
    """các trường nhạc ghi vào episode.json cho đoạn d của bài b"""
    trung = next(x for x in b["doan"] if abs(x["tu"] - d["tu"]) < SAI_TU)
    return {"bgmFile": b["file"], "bgmBatDau": d["tu"], **({} if trung["den"] == d["den"] else {"bgmDen": d["den"]})}


def dang_khai(ep: dict) -> dict:
    return {k: ep[k] for k in TRUONG if ep.get(k) is not None}


def loi(ep: dict, file: bool = True) -> list[str]:
    """file=False: chỉ soát khai báo, không cần có mp3 trên máy"""
    try:
        b, _ = doan(ep)
        if file:
            tep(b)
    except LoiNhac as e:
        return [str(e)]
    return []


def can_doi(ep: dict, dai: float) -> bool:
    """đoạn đang dùng ngắn hơn video mà bài còn đoạn khác đủ dài"""
    b, d = doan(ep)
    return _dai(d) < dai and any(_dai(x) >= dai for x in b["doan"])


def uoc_dai(ep: dict, du: bool = True) -> float:
    """độ dài video ước lượng khi chưa có giọng; du: cộng phần dư để giọng thật dài hơn một chút vẫn đủ nhạc"""
    het = khuon6._caps_gia(ep)[-1]["end"]
    return het * 1.05 + 3.0 if du else het


def gan(ep_path: Path, ep: dict, b: dict | None = None, d: dict | None = None) -> dict:
    """ghi bài và giây bắt đầu vào episode.json (chỉ khi đổi). Không truyền đoạn: giữ đoạn đang có nếu hợp lệ, không thì máy chọn"""
    b = b or bai(ep.get("bgmFile"))
    if d is None:
        d = chon_doan(b, uoc_dai(ep)) if ep.get("bgmBatDau") is None else doan(ep)[1]
    moi = khai(b, d)
    if dang_khai(ep) != moi:
        tren_dia = json.loads(ep_path.read_text(encoding="utf-8-sig"))  # ep trong tay người gọi có thể đã sửa tạm: chỉ ghi các trường nhạc
        for x in (ep, tren_dia):
            x.update(moi)
            if "bgmDen" not in moi:
                x.pop("bgmDen", None)
        ep_path.write_text(json.dumps(tren_dia, ensure_ascii=False, indent=1), encoding="utf-8")
    return ep


def cat(ffmpeg: str, ep: dict, dai: float) -> Path:
    """wav đúng đoạn nhạc của tập, dài `dai` + DU giây. Đoạn ngắn hơn video thì lặp từ cuối đoạn về đầu đoạn (cả hai ở đầu ô nhịp), có báo"""
    import soundfile as sf
    b, d = doan(ep)
    p = tep(b)
    out = vh_paths.cache_dir() / "nhac" / f"{b['sha256'][:12]}_{d['tu']:.2f}_{d['den']:.2f}_{dai:.2f}.wav"
    if out.exists():
        return out
    if _dai(d) < dai:
        print(f"[NHẠC] cảnh báo: {b['ten']} chỉ có {_dai(d):.0f} s dùng được, video {dai:.0f} s: phải lặp")
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(p), "-af", f"aresample={SR},atrim={d['tu']}:{d['den'] + NOI}", "-ac", "2", "-f", "f32le", "pipe:1"],
                         stdout=subprocess.PIPE, check=True, stdin=subprocess.DEVNULL).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    n, k, can = int(_dai(d) * SR), int(NOI * SR), int((dai + DU) * SR)
    if len(x) < n:
        raise LoiNhac(f"{b['file']} ngắn hơn đoạn khai trong nhac.json ({len(x) / SR + d['tu']:.1f} s < {d['den']} s)")
    x = np.pad(x, ((0, max(0, n + k - len(x))), (0, 0)))
    vao = np.sin(np.linspace(0, np.pi / 2, k, dtype=np.float32))[:, None]
    noi = x[:n].copy()
    noi[:k] = noi[:k] * vao + x[n:n + k] * vao[::-1]
    x[:k] *= vao  # vào nhạc không bị tiếng "tách"
    y = np.concatenate([x[:n]] + [noi] * -(-max(0, can - n) // n))[:can]
    out.parent.mkdir(parents=True, exist_ok=True)
    tam = out.with_name(f"{out.stem}.{os.getpid()}.tmp")
    sf.write(tam, y, SR, format="WAV", subtype="FLOAT")
    os.replace(tam, out)
    return out


# ---------------------------------------------------------------- đo một bài để tìm đoạn (khi thêm bài vào kho)
def do(y: np.ndarray, sr: int, dai: float = 64.0, toi_da: int = 3) -> list[dict]:
    """các đoạn hợp dùng, tốt nhất trước: vào ở đầu ô nhịp có tiếng gõ rõ; mức đều; bỏ phần mở đầu nhỏ, chỗ tụt, phần tắt cuối bài.
    y: bài nhạc mono đã qua bộ lọc nhạc nền (đo đúng cái người xem nghe)"""
    import librosa
    hop, buoc = 512, 0.25
    on = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    nhip, ph = librosa.beat.beat_track(onset_envelope=on, sr=sr, hop_length=hop)
    if len(ph) < 8:
        raise LoiNhac("không dò được nhịp")
    pha = max(range(4), key=lambda i: on[ph[i::4]].mean())
    o = ph[pha::4]
    dau = []  # đầu ô nhịp, kéo về đúng đỉnh tiếng gõ gần nhất
    for f in o:
        a = max(0, f - 3)
        dau.append((a + int(np.argmax(on[a:f + 4]))) * hop / sr)
    dau, manh = np.array(dau), on[o]
    e = np.concatenate([[0.0], np.cumsum(y.astype(np.float64) ** 2)])
    tong = len(y) / sr
    ts = np.arange(0, tong - 3, buoc)  # cửa sổ 3 giây bắt đầu ở ts
    lv = np.array([10 * np.log10((e[int((t + 3) * sr)] - e[int(t * sr)]) / (3 * sr) + 1e-12) for t in ts])
    for nguong in (5, 8, 11):  # bài có đoạn nghỉ giữa chừng: nới dần, thà có chỗ nhỏ đi vài giây còn hơn phải lặp vòng
        tot, ung = lv >= np.median(lv) - nguong, []
        for t, m in zip(dau, manh):
            i = int(np.ceil(t / buoc))
            if i >= len(ts) or not tot[i]:
                continue
            hong = np.flatnonzero(~tot[i:])
            het = ts[i + hong[0] - 1] + 3 if len(hong) else tong
            cuoi = dau[dau <= het - 0.05]
            if not len(cuoi) or cuoi[-1] - t < 20:
                continue
            z = lv[i:max(i + 1, int((min(cuoi[-1], t + dai) - 3) / buoc))]
            cost = z.std() + 0.4 * max(0.0, np.median(z) - z.min() - 2) + 0.3 * abs(z[0] - np.median(z)) + (0.6 if m < np.median(manh) else 0)
            ung.append(dict(tu=round(max(0.0, t - 0.02), 2), den=round(cuoi[-1] - 0.02, 2), cost=round(float(cost), 2), lech=round(float(z.std()), 2),
                            thap=round(float(z.min() - np.median(z)), 1), cao=round(float(z.max() - np.median(z)), 1), muc=round(float(np.median(z)), 1)))
        if any(_dai(u) >= dai for u in ung):
            break
    if not ung:
        raise LoiNhac("không có đoạn nào đều quá 20 giây")
    du = sorted((u for u in ung if _dai(u) >= dai), key=lambda u: u["cost"])
    chon = []
    for u in du:
        if len(chon) < toi_da - 1 and all(abs(u["tu"] - c["tu"]) >= 10 for c in chon):
            chon.append(u)
    dai_nhat = max(ung, key=_dai)  # luôn giữ đoạn dài nhất cho video dài
    if not chon or _dai(dai_nhat) > max(map(_dai, chon)) + 4:
        chon.append(dai_nhat)
    for c in chon:
        a, z = int(c["tu"] * sr / hop), int(min(c["den"], c["tu"] + dai) * sr / hop)
        c["go_moi_giay"] = round(len(librosa.onset.onset_detect(onset_envelope=on[a:z], sr=sr, hop_length=hop)) / ((z - a) * hop / sr), 1)
        c["nhip"] = round(float(np.atleast_1d(nhip)[0]))
    return chon


def do_file(ffmpeg: str, p: Path, dai: float = 64.0) -> list[dict]:
    from build_episode import BGM_CHAIN
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(p), "-af", BGM_CHAIN, "-ac", "1", "-ar", "22050", "-f", "f32le", "pipe:1"],
                         stdout=subprocess.PIPE, check=True, stdin=subprocess.DEVNULL).stdout
    return do(np.frombuffer(raw, np.float32), 22050, dai)


# ---------------------------------------------------------------- tải, kiểm
def tai() -> int:
    if os.environ.get("VH_MODE") != "run" and not os.environ.get("VH_NHAC_DIR"):
        raise LoiNhac("tai ghi vào kho nhạc thật: cần VH_MODE=run (hoặc đặt VH_NHAC_DIR để ghi chỗ khác)")
    g = vh_paths.nhac_dir()
    g.mkdir(parents=True, exist_ok=True)
    hong = 0
    for b in khuon6.doc_kho("nhac")["bai"]:
        p = g / b["file"]
        if p.exists():
            continue
        tam = p.with_name(p.name + ".tai")
        try:
            with urllib.request.urlopen(urllib.request.Request(b["tai"], headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
                tam.write_bytes(r.read())
            if _sha(tam) != b["sha256"]:
                raise LoiNhac(f"file tải về sai sha256, để ở {tam}")
            os.replace(tam, p)
            print(f"[NHẠC] đã tải {b['file']}")
        except (OSError, LoiNhac) as e:
            hong += 1
            print(f"[NHẠC] LỖI {b['file']}: {e}")
    return hong


def kiem() -> int:
    hong = 0
    for b in khuon6.doc_kho("nhac")["bai"]:
        try:
            tep(b)
            print(f"[NHẠC] đủ, đúng sha256: {b['file']}")
        except LoiNhac as e:
            hong += 1
            print(f"[NHẠC] LỖI {e}")
    return hong


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("viec", choices=["kiem", "tai", "do"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--dai", type=float, default=64.0)
    a = ap.parse_args()
    try:
        if a.viec == "do":
            for d in do_file(shutil.which("ffmpeg") or "ffmpeg", Path(a.file), a.dai):
                print(json.dumps(d, ensure_ascii=False))
            return
        if a.viec == "tai":
            tai()
        sys.exit(1 if kiem() else 0)
    except LoiNhac as e:
        sys.exit(f"[NHẠC] {e}")


if __name__ == "__main__":
    main()

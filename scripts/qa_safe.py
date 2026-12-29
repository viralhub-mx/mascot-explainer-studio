#!/usr/bin/env python3
"""
qa_safe.py — MÁY TỰ KIỂM trước khi xuất (Đợt 1.4, Sếp duyệt 22/12/2026). Mỗi cổng ứng với 1 lỗi Sếp đã chê thật.
Đo trên VIDEO THẬT (điểm ảnh + đọc chữ Apple Vision), không tin số khai. Mọi ngưỡng ở config/bang_so.json.

  S1 đáy sạch      18 % đáy (y >= 1574) chỉ có nền giấy
  S2 đầu sạch      không chữ ở 14 % đầu (y < 269)
  S3 tốc độ        không câu nào quá trần tiếng/giây của giọng đang dùng (trần từng giọng: bang_so.tran_toc_do; tắt chặn: bang_so.chan_toc_do)
  S3b nghỉ rõ      nghỉ khi sang mục dài hơn nghỉ giữa câu
  S4 ảnh đủ lâu    ảnh minh hoạ ở trên màn >= 2,5 s
  S4b không dồn    hình trong vùng thẻ không đổi lớn 2 lần trong < 1,5 s
  S5 chữ đủ to     chữ trên thẻ >= 10 px ở màn hình rộng 390 px, không châm chước; từ 10 tới dưới 12 px thì nhắc
  S6 thẻ có ruột   phần mực thật (trừ nền thẻ) đủ, không để thẻ gần trống > 1 s
  S6b khung trống  không khung nào vùng thẻ trống trơn
  S7 không che chữ phụ đề đọc được đủ; chữ trên thẻ không bị che giữa chừng > 0,3 s
  S8 độ dài        từ 45 tới dưới 120 s, quá 60 s chỉ nhắc (scripts/ngoai_le.py)
  S9 không lặp     anti_repeat với 2 tập trước (chỉ cảnh báo tới khi bật chong_lap.chan)
  S10 khung cuối   không còn bảng "Đến lượt bạn!" / khung cuối giống tập trước
  S11 nguồn ảnh    tỉ lệ ảnh thật / ảnh AI; ảnh không rõ nguồn = trượt
  S12 màu          không chỉ 1 màu nhấn suốt video
  S13 cú vừa phải  cú lên thẻ <= 4 lần, không lặp động tác, dáng không lặp 2 câu liền / không dồn 1 dáng (cảnh báo)
  S14 búa          búa đúng 1 phát: khuôn v6 mở màn, từ giây 0 tới câu 1 không quá 1 s, chưa đọc thì chưa có phụ đề (tập cũ ghi búa cuối
                   và khuôn v5 không khai "buaDau": ngay trước câu mời nhóm); không cầm búa ở cảnh khác, không dùng búa hiện chữ

  python scripts/qa_safe.py <video.mp4> [--scene scene.json] [--episode episode.json] [--props remotion_props.json] [--voice voice_report.json]
         [--public <remotion-app/public của workspace dựng video>] [--out thư_mục]
Thoát 0 đạt, 1 có cổng chặn trượt. Ghi qa_safe.json + qa_safe.jpg (khung lỗi) vào --out.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ngoai_le  # noqa: E402
import vh_paths  # noqa: E402
from bang_so import BS, chan_toc_do, so_tieng, tran_toc_do  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FPS_PX, FPS_OCR = 6, 2
W, H = 360, 640                      # khung đo điểm ảnh (1/3 cỡ thật)
GIAY = np.array([245, 241, 232], np.int16)
Y_DAY, Y_DAU = BS["khung"]["day_sach_tu_y"], BS["khung"]["dau_khong_chu_den_y"]
SO_CHU = set("mot hai ba bon nam sau bay tam chin muoi tram nghin ngan trieu ty ruoi phay phan do dong".split())
CANH_BAO = {"S3b", "S9", "S10", "S12", "S13"}  # không chặn


# ------------------------------------------------------------------ đọc video
def khung_px(mp4: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"fps={FPS_PX},scale={W}:{H}:flags=area", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def quy_nen(px: np.ndarray, nen: str) -> np.ndarray:
    """bộ màu kênh có nền khác nền kem: điểm ảnh là nền (kể cả đường lưới mờ, cùng sai số 30 của S1) đổi về GIAY, để các phép đo dùng chung một ngưỡng"""
    mau, ra = np.array([int(nen.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], np.int16), px.copy()
    for f in ra:  # từng khung: cả bài một lúc thì tốn bộ nhớ gấp đôi
        f[np.abs(f.astype(np.int16) - mau).max(axis=2) <= 30] = GIAY
    return ra


def do_dai(mp4: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                                stdout=subprocess.PIPE, text=True, check=True).stdout.strip())


def ocr_bin() -> Path:
    b = vh_paths.cache_dir() / "bin" / "ocr_vision"
    if not b.exists():
        b.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["swiftc", "-O", str(ROOT / "scripts" / "ocr_vision.swift"), "-o", str(b)], check=True)
    return b


def doc_chu(files: list[Path]) -> list[list[dict]]:
    """[{text, conf, x0, y0, x1, y1}] (px 1080x1920) cho từng ảnh, chạy 3 tiến trình"""
    b = ocr_bin()
    lo = [files[i::3] for i in range(3)]

    def one(fs):
        if not fs:
            return {}
        out = subprocess.run([str(b), *map(str, fs)], stdout=subprocess.PIPE, text=True, check=True).stdout
        r = {}
        for ln in out.splitlines():
            d = json.loads(ln)
            r[d["file"]] = [{"text": x["text"], "conf": x["conf"], "x0": x["box"][0] * 1080, "x1": (x["box"][0] + x["box"][2]) * 1080,
                             "y0": (1 - x["box"][1] - x["box"][3]) * 1920, "y1": (1 - x["box"][1]) * 1920} for x in d["lines"]]
        return r
    with ThreadPoolExecutor(3) as ex:
        tat = {k: v for r in ex.map(one, lo) for k, v in r.items()}
    return [tat.get(str(f), []) for f in files]


def tach_khung(mp4: Path, d: Path, fps: float) -> list[Path]:
    d.mkdir(parents=True, exist_ok=True)
    st = mp4.stat()
    sig = d / "nguon.txt"
    key = f"{mp4} {st.st_size} {st.st_mtime_ns} {fps}"
    if not sig.exists() or sig.read_text(encoding="utf-8") != key:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vf", f"fps={fps},scale=1080:1920", "-q:v", "3", str(d / "k%04d.jpg")],
                       stdin=subprocess.DEVNULL, check=True)
        sig.write_text(key, encoding="utf-8")
    n = int(do_dai(mp4) * fps) + 2
    return [f for f in sorted(d.glob("k*.jpg")) if int(f.stem[1:]) <= n]


# ------------------------------------------------------------------ lời
def chuan(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def cau_tu_scene(scene: dict) -> list[dict]:
    return [{**b["caption"], "muc": b.get("segment")} for b in scene["beats"]]


def cau_tu_asr(mp4: Path, texts: list[tuple[str, str]]) -> list[dict]:
    """video cũ không còn file mốc: chép lời cả bài rồi khớp với kịch bản để lấy mốc đầu/cuối từng câu"""
    import asr
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], stdout=subprocess.PIPE,
                         stdin=subprocess.DEVNULL, check=True).stdout
    ws = [w for w in asr.transcribe(np.frombuffer(raw, np.float32))["words"] if chuan(str(w[0])).strip()]
    nghe = [chuan(str(w[0])).strip() for w in ws]
    kb, chu = [], []
    for i, (t, _) in enumerate(texts):
        for w in t.split():
            if chuan(w).strip():
                kb.append(chuan(w).strip())
                chu.append(i)
    moc = defaultdict(list)
    for a, b, n in difflib.SequenceMatcher(None, kb, nghe, autojunk=False).get_matching_blocks():
        for k in range(n):
            moc[chu[a + k]].append(ws[b + k])
    out = []
    for i, (t, muc) in enumerate(texts):
        if len(moc[i]) >= max(2, 0.5 * len(t.split())):
            out.append({"text": t, "start": float(moc[i][0][1]), "end": float(moc[i][-1][2]), "muc": muc, "uoc": True})
    return out


# ------------------------------------------------------------------ tiện ích
def dai_lien(mask, fps: float, toi_thieu: float) -> list[tuple[float, float]]:
    """các đoạn mask=True dài > toi_thieu giây"""
    out, s = [], None
    for i, v in enumerate([*mask, False]):
        if v and s is None:
            s = i
        if not v and s is not None:
            if (i - s) / fps > toi_thieu + 1e-6:
                out.append((round(s / fps, 2), round(i / fps, 2)))
            s = None
    return out


def _hcn_trong(m: np.ndarray) -> float:
    """hình chữ nhật trống (False) lớn nhất, tỉ lệ trên cả lưới"""
    return _o_trong(m)[0]


def _o_trong(m: np.ndarray) -> tuple[float, tuple[float, float, float, float]]:
    """(tỉ lệ, chỗ của nó: trái, trên, phải, dưới theo phần của lưới) của hình chữ nhật trống lớn nhất"""
    h, w = m.shape
    cao, lon, cho = np.zeros(w, int), 0, (0.0, 0.0, 0.0, 0.0)
    for r in range(h):
        cao = np.where(m[r], 0, cao + 1)
        ngan: list[tuple[int, int]] = []
        for i, c in enumerate([*cao.tolist(), 0]):
            dau = i
            while ngan and ngan[-1][1] >= c:
                dau, k = ngan.pop()
                if k * (i - dau) > lon:
                    lon, cho = k * (i - dau), (dau / w, (r + 1 - k) / h, i / w, (r + 1) / h)
            ngan.append((dau, c))
    return lon / (h * w), cho


def khoang_trong(z: np.ndarray, fps: float, giay: float) -> dict:
    """z = vùng thẻ (n, h, w, 3) ở 1/3 cỡ thật. Nội dung = chỗ có góc nét (chữ, hình, ảnh chụp); nền phẳng, viền, sọc, cột màu trơn không tính.
    Trả về khoảng trống lớn nhất không có nội dung nào trong SUỐT `giay` giây, và các đoạn vượt trần."""
    import cv2
    o = cv2.getStructuringElement(cv2.MORPH_RECT, (17, 17))
    M = np.stack([cv2.dilate((cv2.cornerMinEigenVal(cv2.cvtColor(np.ascontiguousarray(f), cv2.COLOR_RGB2GRAY), 5, 3) > 0.0008).astype(np.uint8), o)[::8, ::8] > 0 for f in z])
    k = max(1, int(round(giay * fps)))
    o_ = [_o_trong(M[i:i + k].any(0)) for i in range(max(1, len(M) - k + 1))]
    r = np.array([x[0] for x in o_])

    def doan(tran: float) -> list[tuple[float, float]]:
        out: list[list[float]] = []
        for i in np.nonzero(r > tran)[0]:
            a, b = i / fps, i / fps + giay
            if out and a <= out[-1][1]:
                out[-1][1] = b
            else:
                out.append([a, b])
        return [(round(float(a), 1), round(float(b), 1)) for a, b in out]

    def chi_tiet(tran: float) -> list[dict]:
        """mỗi đoạn vượt trần: từ, đến (giây), trống nhất bao nhiêu, lúc nào, chỗ nào"""
        ra = []
        for a, b in doan(tran):
            i = max((i for i in np.nonzero(r > tran)[0] if a - 0.06 <= i / fps <= b), key=lambda i: r[i])
            ra.append({"tu": a, "den": b, "trong": float(r[i]), "luc": round(float(i) / fps, 1), "cho": o_[i][1]})
        return ra
    return {"max": float(r.max()), "luc": round(float(r.argmax()) / fps, 1), "doan": doan, "chi_tiet": chi_tiet}


def ta_trong(tr: dict, tran: float, giay: float, tren: float, duoi: float) -> str:
    """câu báo của cổng S6: số chưa làm tròn, vượt bao nhiêu, giây nào, chỗ nào trên màn hình 1080x1920. Trần không đổi"""
    pt = lambda x: f"{x * 100:.2f}%"  # noqa: E731
    dau = f"khoảng trống đứng yên {giay:g} s lớn nhất {pt(tr['max'])} vùng thẻ, trần {pt(tran)}"
    ds = tr["chi_tiet"](tran)
    if not ds:
        return f"{dau}, còn cách trần {pt(tran - tr['max'])}"
    mot = lambda d: (f"giây {d['tu']:g}–{d['den']:g}: trống {pt(d['trong'])}, vượt {pt(d['trong'] - tran)}, ô trống x {51 + d['cho'][0] * 978:.0f}–{51 + d['cho'][2] * 978:.0f}, "  # noqa: E731
                     f"y {tren + d['cho'][1] * (duoi - tren):.0f}–{tren + d['cho'][3] * (duoi - tren):.0f}")
    return f"{dau}, VƯỢT {pt(tr['max'] - tran)}; {len(ds)} đoạn: " + " | ".join(mot(d) for d in ds[:5]) + ". Đặt chữ hay hình vào ô trống đó, hoặc cho thứ sắp hiện vào sớm hơn"


def co_chu_px(text: str, h: float) -> float:
    """cỡ chữ (px, khung 1080) suy từ chiều cao hộp OCR: hộp cao ~1,12 em khi có nét lên/xuống hoặc dấu, ~0,95 em khi không"""
    co_net = bool(re.search(r"[bdfhklptgqyjBDFHKLTGQYJ]", text)) or any(unicodedata.category(c) == "Mn" for c in unicodedata.normalize("NFD", text))
    return h / (1.12 if co_net else 0.95)


def la_nhan_kenh(L: dict, nhan: dict | None) -> bool:
    """dòng chữ máy đọc được có phải nhãn tên kênh khai trong config/kenh.json không: nằm gọn trong ô của nhãn VÀ là chữ của nhãn. Chữ khác ở vùng đầu vẫn bị chặn"""
    if not nhan:
        return False
    x0, y0, x1, y1 = nhan["hop"]
    if L["x0"] < x0 - 6 or L["x1"] > x1 + 6 or L["y0"] < y0 - 6 or L["y1"] > y1 + 6:
        return False
    a, b = ("".join(re.findall(r"[a-z0-9]", chuan(x))) for x in (L["text"], nhan["chu"]))
    return len(a) > 2 and (a in b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.7)


def nam_trong_anh(im: np.ndarray, L: dict) -> bool:
    """chữ nằm TRONG ẢNH CHỤP (mặt tờ tiền, vỏ hộp): viền quanh hộp chữ nhiều hoa văn -> không phải chữ mình vẽ"""
    x0, x1, y0, y1 = (int(v) for v in (L["x0"], L["x1"], L["y0"], L["y1"]))
    g = im[max(0, y0 - 14):y1 + 14, max(0, x0 - 14):x1 + 14].astype(np.float32)
    if g.size == 0:
        return True
    ring = np.concatenate([g[:10].ravel(), g[-10:].ravel()])
    return float(ring.std()) > 26


DO_TIN_ROI = 0.35  # máy đọc chữ chỉ cho 0,3 / 0,5 / 1: tới mức này là "không chắc"


def cho_phu_de(v6) -> tuple[int, int]:
    """dải y có phụ đề: khuôn cũ, v6, hoặc theo vùng khuôn tự khai trong dữ liệu cảnh (cu_ga: phụ đề nằm dưới cảnh)"""
    vung = v6.get("vung") if isinstance(v6, dict) else None
    return tuple(vung["phu_de"]) if vung else (940 if v6 else 985, 1300)


def doc_tron(ds: list[dict], cau: list[str], v6: bool | dict = False) -> bool:
    """mọi dòng ở chỗ phụ đề ghép lại đúng NGUYÊN VĂN một phụ đề (đủ dấu, đủ câu, không thừa chữ nào)"""
    a, b = cho_phu_de(v6)
    ds = sorted((L for L in ds if a < L["y0"] < b), key=lambda L: L["y0"] + L["y1"])
    hang: list[list[dict]] = []
    for L in ds:  # các mảnh cùng dòng xếp trái sang phải
        if hang and (L["y0"] + L["y1"] - hang[-1][0]["y0"] - hang[-1][0]["y1"]) / 2 < 0.4 * (L["y1"] - L["y0"]):
            hang[-1].append(L)
        else:
            hang.append([L])
    lien = lambda x: re.sub(r"\s", "", unicodedata.normalize("NFC", x))  # noqa: E731
    return bool(ds) and lien("".join(L["text"] for h in hang for L in sorted(h, key=lambda L: L["x0"]))) in {lien(x) for x in cau}


def chu_de(fs: list[Path], chu_tho: list[list[dict]], caps: list[dict], v6: bool | dict, soi: Path) -> list[tuple[float, list[str]]]:
    """S7: hai lớp chữ đè lên nhau = chỗ phụ đề đọc ra chữ rối (độ tin thấp) ở 2 mẫu liền nhau.
    Độ tin thấp một mình chưa đủ kết luận: có câu sạch mà máy vẫn chấm 0,3. Chỉ tha khi ĐỦ CẢ HAI: đọc ra trọn đúng nguyên văn phụ đề
    đang hiện, và cắt riêng dòng đó phóng to 2 lần đọc lại vẫn đúng chữ với độ tin cao hơn. Chữ đè thật trượt ít nhất một điều."""
    def sach(i: int, t: float, L: dict) -> bool:
        k = max((j for j, c in enumerate(caps) if c["start"] - 0.3 <= t), default=0)
        cau = [x for c in caps[max(0, k - 1):k + 1] for x in (c["text"], (c.get("tach") or {}).get("chu")) if x]  # quanh lúc đổi câu: câu trước hoặc câu này
        if not doc_tron(chu_tho[i], cau, v6):
            return False
        soi.mkdir(parents=True, exist_ok=True)
        im, f = Image.open(fs[i]), soi / f"dong_{i:04d}_{int(L['y0'])}.png"
        o = im.crop((0, int(L["y0"]) - 14, im.width, int(L["y1"]) + 14))
        o.resize((o.width * 2, o.height * 2), Image.LANCZOS).save(f)
        lai, goc = doc_chu([f])[0], re.sub(r"\s", "", L["text"])
        return any(x["conf"] > DO_TIN_ROI and re.sub(r"\s", "", x["text"]) == goc for x in lai)

    (y_a, y_b), de, truoc = cho_phu_de(v6), [], None
    for i, ds in enumerate(chu_tho):
        t = round((i + 0.5) / FPS_OCR, 2)
        roi = [L for L in ds if L["conf"] <= DO_TIN_ROI and len(re.findall(r"[^\W\d_]", L["text"])) >= 12 and y_a < L["y0"] < y_b and L["y1"] - L["y0"] < 110]
        roi = [L for L in roi if not sach(i, t, L)]
        if roi and truoc is not None and i - truoc == 1 and not any(abs(t - x[0]) < 1.1 for x in de):
            de.append((t, ["chữ đè chữ:", roi[0]["text"][:28]]))
        truoc = i if roi else None
    return de


# ------------------------------------------------------------------ các cổng
def khung_dai(ep: dict | None) -> tuple:
    """khoảng độ dài của cổng S8: luật chung, hoặc khoảng được cho phép riêng của tập"""
    return ngoai_le.khoang(ep).dai


def toc_do(caps: list, voice: dict | None = None) -> tuple[list, str, float]:
    """cổng S3 -> (các câu quá trần [(tiếng/giây, đầu câu, giây, số thứ tự)], chi tiết, tốc độ trung bình). Trần theo giọng ghi trong voice_report"""
    # ưu tiên số đo thẳng trên tiếng (voice_report); chỉ có mốc chữ thì bù 0,12 s (mốc máy nghe ngắn hơn tiếng thật chừng đó)
    do_tieng = [p.get("tieng_giay") for p in (voice or {}).get("phrases", []) for _ in range(p.get("so_cum", 1))]  # câu chia cụm: cả câu một tốc độ
    co_do = len(do_tieng) == len(caps) and all(do_tieng)
    giong = ((voice or {}).get("summary") or {}).get("giong") or {}
    tran = tran_toc_do(giong.get("khoa", "vieneu"))
    sp = [(do_tieng[i] if co_do else round(so_tieng(c["text"]) / max(0.3, c["end"] - c["start"] + 0.12), 2), c["text"][:34], round(c["start"], 1), i + 1)
          for i, c in enumerate(caps)]
    nhanh = [x for x in sp if x[0] > tran + (0.02 if co_do else 0.15)]
    tong = sum(so_tieng(c["text"]) for c in caps) / sum(c["end"] - c["start"] + 0.12 for c in caps)
    return nhanh, (f"trung bình {tong:.2f} tiếng/giây, {len(nhanh)}/{len(sp)} câu quá trần {tran:g}" + (f" của giọng {giong['ten']}" if giong.get("ten") else "")
                   + (": " + ", ".join(f"câu {n} ({v:g} tiếng/giây)" for v, _, _, n in nhanh) if nhanh else "")), tong


def kiem(mp4: Path, scene: dict | None = None, ep: dict | None = None, props: dict | None = None, voice: dict | None = None, public: Path | None = None,
         out: Path | None = None) -> dict:
    out = out or mp4.parent / "qa_safe"
    out.mkdir(parents=True, exist_ok=True)
    G: dict[str, dict] = {}
    khung_loi: list[tuple[float, str]] = []

    def dat(ma: str, ten: str, ok: bool | None, chi_tiet: str, **kw):
        G[ma] = {"ten": ten, "dat": ok, "chan": ma not in CANH_BAO or (ma == "S9" and BS["chong_lap"]["chan"]), "chi_tiet": chi_tiet, **kw}

    with ThreadPoolExecutor(3) as ex:
        f_px = ex.submit(khung_px, mp4)
        f_oc = ex.submit(lambda: (lambda fs: (fs, doc_chu(fs)))(tach_khung(mp4, out / "khung", FPS_OCR)))
        px, (fs, chu) = f_px.result(), f_oc.result()
    px_goc, nen = px, ((scene or {}).get("v6") or {}).get("nen")
    if nen:
        px = quy_nen(px, nen)
    dur = do_dai(mp4)
    chu_tho = chu
    chu = [[L for L in ds if L["conf"] >= 0.4 and re.search(r"[^\W_]{2,}", L["text"])] for ds in chu]
    t_oc = lambda i: round((i + 0.5) / FPS_OCR, 2)  # noqa: E731
    khac = (np.abs(px.astype(np.int16) - GIAY).max(axis=3) > 30)
    y = lambda v: int(round(v / 1920 * H))  # noqa: E731

    # lời: scene -> props (cảnh tự viết v2/v3/v4) -> chép lời + kịch bản
    caps = None
    if scene and scene.get("beats"):
        caps = cau_tu_scene(scene)
    elif props:
        v = next((props[k] for k in ("v4", "v3", "v2") if isinstance(props.get(k), dict) and props[k].get("caps")), None)
        caps = v["caps"] if v else None
    if caps and ep and not caps[0].get("muc"):
        muc = [s["id"] for s in ep["segments"] for _ in s["phrases"]]
        if len(muc) == len(caps):
            caps = [{**c, "muc": m} for c, m in zip(caps, muc)]
    if caps is None and ep:
        caps = cau_tu_asr(mp4, [(p["text"], s["id"]) for s in ep["segments"] for p in s["phrases"]])

    # S1 đáy
    day = khac[:, y(Y_DAY) + 1:].mean(axis=(1, 2))
    ban = day > 0.0012
    v6 = (scene or {}).get("v6")
    if v6 and v6.get("ban") == "lien":  # Sếp duyệt 22/12/2026: riêng cảnh gõ búa, mặt bàn gỗ TRƠN được chạy liền xuống đáy
        z0 = px[:, y(Y_DAY) + 1:].astype(np.int16)
        go = (z0[..., 0] > z0[..., 1] + 14) & (z0[..., 1] > z0[..., 2] + 8) & (z0[..., 0] > 70) & (z0[..., 0] < 215)
        tron_ = np.abs(np.diff(z0.sum(3), axis=2)).max(axis=(1, 2)) < 60  # không vật gì đứng trên gỗ
        for i in np.nonzero(ban)[0]:
            if v6["bua"][0] - 0.5 <= i / FPS_PX <= v6["bua"][2] + 0.8 and (go[i] | ~khac[i, y(Y_DAY) + 1:]).mean() > 0.985 and (tron_[i] or i / FPS_PX > v6["bua"][2] or i / FPS_PX < v6["bua"][0] + 0.25):
                ban[i] = False
    chu_day = Counter(L["text"] for ds in chu for L in ds if L["y1"] > Y_DAY + 4)
    dat("S1", "18 % đáy sạch", not ban.any() and not chu_day,
        f"có hình/chữ ở đáy {ban.mean():.0%} thời gian" + (f"; chữ: {[k for k, _ in chu_day.most_common(3)]}" if chu_day else ""),
        phan_tram=round(float(ban.mean()), 3))
    if ban.any():
        khung_loi.append((float(np.argmax(ban)) / FPS_PX, "S1 đáy có vật"))

    # S2 đầu
    dau = [(t_oc(i), L["text"]) for i, ds in enumerate(chu) for L in ds if L["y0"] < Y_DAU - 6 and L["conf"] >= 0.5 and not la_nhan_kenh(L, (v6 or {}).get("nhan_kenh"))
           and not (v6 and nam_trong_anh(np.asarray(Image.open(fs[i]).convert("L")), L))]  # chữ in sẵn trên tờ tiền khi thẻ bị xé bay lên
    dat("S2", "14 % đầu không chữ", len(dau) < 2, f"{len(dau)} lần thấy chữ ở đầu khung {dau[:3]}" if dau else "sạch")

    # S3 tốc độ, S3b nghỉ
    if caps:
        nhanh, chi_tiet, tong = toc_do(caps, voice)
        chan = chan_toc_do((((voice or {}).get("summary") or {}).get("giong") or {}).get("khoa", "vieneu"))
        dat("S3", "tốc độ đọc", not (nhanh and chan), chi_tiet, trung_binh=round(tong, 2), cau_nhanh=nhanh[:6])
        if nhanh and chan:
            khung_loi.append((max(nhanh)[2] + 0.8, f"S3 {max(nhanh)[0]} tiếng/s"))
        if caps[0].get("muc") and not caps[0].get("uoc"):
            trong = [b["start"] - a["end"] for a, b in zip(caps, caps[1:]) if a["muc"] == b["muc"] and not b.get("noi")]
            sang = [b["start"] - a["end"] for a, b in zip(caps, caps[1:]) if a["muc"] != b["muc"]]
            if trong and sang:
                d = float(np.median(sang) - np.median(trong))
                dat("S3b", "nghỉ khi sang mục", d >= 0.15, f"giữa câu {np.median(trong):.2f} s, sang mục {np.median(sang):.2f} s")

    # S4 ảnh đủ lâu (scene) · S4b đổi hình dồn (điểm ảnh)
    if scene and scene.get("beats"):
        from khuon6 import anh_ngan
        ngan, span = anh_ngan(scene)
        dat("S4", "ảnh hiện đủ lâu", (not ngan) if span else None, f"{len(ngan)}/{len(span)} ảnh dưới {BS['anh']['hien_toi_thieu_giay']} s" if span else "không có ảnh", ngan=ngan)
        if ngan:
            khung_loi.append((min(v[0] for k, v in span.items() if Path(k).name in ngan) + 0.6, "S4 ảnh ngắn"))
    vung = px[:, y(285):y(1030), int(48 / 3):int(1032 / 3)]
    # so BẢNG MÀU của vùng thẻ trước/sau nửa giây: đổi ảnh thì bảng màu đổi, cú hay vật chỉ di chuyển thì không
    ma = (vung[..., 0] >> 6).astype(np.int32) * 16 + (vung[..., 1] >> 6) * 4 + (vung[..., 2] >> 6)
    hist = np.stack([np.bincount(m.ravel(), minlength=64) for m in ma]) / ma[0].size
    d2 = FPS_PX // 2
    doi = np.array([np.abs(hist[i] - hist[i - d2]).sum() / 2 if i >= d2 else 0 for i in range(len(hist))])
    # một lần đổi hình = đỉnh cục bộ > 22 % bảng màu vùng thẻ đổi trong nửa giây
    dinh = [i for i in range(1, len(doi) - 1) if doi[i] > 0.22 and doi[i] >= doi[max(0, i - 3):i + 4].max()]
    dinh = [i for k, i in enumerate(dinh) if k == 0 or i - dinh[k - 1] > 3]
    kc = [(round((b - a) / FPS_PX, 2), round(a / FPS_PX, 1)) for a, b in zip(dinh, dinh[1:])]
    don = [x for x in kc if x[0] < 1.5]
    dat("S4b", "không đổi hình dồn dập", len(don) < (3 if v6 else 2), f"{len(dinh)} lần đổi hình lớn, {len(don)} lần cách nhau < 1,5 s", don=don[:6])
    if len(don) >= (3 if v6 else 2):  # v6: trò lật thẻ vốn đổi hình nhanh; mốc = bản gốc khuôn v6 Sếp duyệt (nâng bố cục: 2 chỗ)
        khung_loi.append((don[0][1] + 0.5, "S4b đổi hình dồn"))

    # S5 chữ nhỏ
    k390 = BS["chu"]["dien_thoai_px"] / 1080
    phim = [x for b in (scene or {}).get("beats", []) for c in b.get("cards", []) for x in c.get("items") or [] if isinstance(x, dict) and x.get("doan")]  # chữ của trang web trong đoạn quay màn hình, không phải chữ mình vẽ
    gom, trong_phim = defaultdict(list), 0
    for i, ds in enumerate(chu):
        im = None
        for L in ds:
            if L["conf"] < 0.5 or len(re.findall(r"[^\W\d_]", L["text"])) < 4 or not 285 <= L["y0"] <= Y_DAY:
                continue
            if any(x["t"] - 0.3 <= t_oc(i) <= x["het"] + 0.3 and x["hop"][0] <= L["x0"] and L["x1"] <= x["hop"][2] and x["hop"][1] <= L["y0"] and L["y1"] <= x["hop"][3] for x in phim):
                trong_phim += 1
                continue
            p = co_chu_px(L["text"], L["y1"] - L["y0"]) * k390
            if p < BS["chu"]["nhac_duoi_px_390"] + 1:
                im = im if im is not None else np.asarray(Image.open(fs[i]).convert("L"))
                if nam_trong_anh(im, L):
                    continue
            gom[(chuan(L["text"])[:14], round(L["y0"] / 40))].append((p, t_oc(i), L["text"]))
    do = sorted((float(np.median([x[0] for x in v])), v[0][1], v[0][2]) for v in gom.values() if len(v) >= 2)
    nho = [(round(p, 1), t, s) for p, t, s in do if p < BS["chu"]["nho_nhat_px_390"]]
    nhac = [(round(p, 1), t, s) for p, t, s in do if BS["chu"]["nho_nhat_px_390"] <= p < BS["chu"]["nhac_duoi_px_390"]]
    dat("S5", "chữ đủ to trên điện thoại", (not nho) if do or trong_phim else None, f"nhỏ nhất {do[0][0]:.1f} px («{do[0][2]}»), {len(nho)} dòng dưới {BS['chu']['nho_nhat_px_390']} px"
        + (f"; NHẮC: {len(nhac)} dòng dưới {BS['chu']['nhac_duoi_px_390']} px" if nhac else "") if do else "chỉ có chữ trong đoạn phim" if trong_phim else "không đọc được chữ", nho=nho[:6], nhac=nhac[:6])
    if nho:
        khung_loi.append((nho[0][1], f"S5 chữ {nho[0][0]} px"))

    # S6 mực thật: trừ nền giấy và mọi màu thẻ sáng gần trắng/kem; S6b khung trống
    z = px[:, y(290):y(1025), 17:343]
    muc = (z.min(axis=3) < 205).mean(axis=(1, 2))
    trong_ = dai_lien(muc < BS["the"]["muc_that_toi_thieu"], FPS_PX, BS["the"]["trong_toi_da_giay"])
    tg = sum(b - a for a, b in trong_)
    dat("S6", "thẻ có nội dung thật", tg <= 0.1 * dur, f"mực thật trung vị {np.median(muc):.0%}; thẻ gần trống {tg:.1f} s ({tg / dur:.0%} video)",
        trung_vi=round(float(np.median(muc)), 3), doan=trong_[:8])
    if tg > 0.1 * dur:
        a, b = max(trong_, key=lambda r: r[1] - r[0])
        khung_loi.append(((a + b) / 2, "S6 thẻ gần trống"))
    if v6:  # mảng phẳng một màu không phải nội dung: tìm khoảng trống lớn nhất đứng yên suốt khung_giay giây
        the_a, the_b = (v6.get("vung") or {}).get("the", (269, 953))
        tr = khoang_trong(px_goc[:, y(the_a):y(the_b), 17:343], FPS_PX, BS["the"]["trong_dung_yen_giay"])
        doan = [d for d in tr["doan"](BS["the"]["trong_dung_yen_toi_da"])]
        dat("S6", "thẻ có nội dung thật", tg <= 0.1 * dur and not doan,
            ta_trong(tr, BS["the"]["trong_dung_yen_toi_da"], BS["the"]["trong_dung_yen_giay"], the_a, the_b) + (f"; ngoài ra thẻ gần trống {tg:.1f} s, trần {0.1 * dur:.1f} s: {trong_[:4]}" if tg > 0.1 * dur else ""),
            trong_max=round(tr["max"], 4), luc=tr["luc"], doan=doan[:8])
        if doan:
            khung_loi.append((sum(doan[0]) / 2, "S6 thẻ trống lâu"))
    co_the = (np.abs(px[:, y(290):y(1025), 17:343].astype(np.int16) - GIAY).max(axis=3) > 12).mean(axis=(1, 2))  # kể cả nền thẻ trắng
    rong = dai_lien(co_the < 0.12, FPS_PX, 0.2)
    dat("S6b", "không khung trống", not rong, f"{len(rong)} đoạn vùng thẻ trống {rong[:4]}" if rong else "không có")
    if rong:
        khung_loi.append((sum(rong[0]) / 2, "S6b khung trống"))

    # S7 che chữ: phụ đề thiếu từ / dòng chữ thẻ biến mất giữa chừng
    che, pd = [], (v6 or {}).get("khuc") or caps  # khuc: khuôn chia câu dài thành khúc phụ đề, mỗi lúc chỉ hiện một khúc
    if caps:
        for i, ds in enumerate(chu):
            t = t_oc(i)
            c = next((c for c in pd if c["start"] + 0.35 <= t <= c["end"] - 0.1), None)
            if not c:
                continue
            thay = " ".join(chuan(L["text"]) for L in ds)  # phụ đề có thể nằm trên thẻ mở đầu
            tach = c.get("tach")
            if tach and abs(t - tach["t"]) < 0.15:
                continue
            tu = [w for w in chuan(tach["chu"] if tach and t > tach["t"] else c["text"]).split() if len(w) >= 2 and w not in SO_CHU]  # số thường được vẽ bằng chữ số
            co = thay.split()
            thieu = [w for w in tu if w not in co and not difflib.get_close_matches(w, co, 1, 0.6) and w not in thay.replace(" ", "")]
            if len(thieu) >= max(3, 0.3 * len(tu)):
                che.append((t, thieu))
    # phải thấy ở 2 mẫu liền nhau (> 0,3 s chắc chắn), hoặc soi lại 8 khung/giây quanh 1 mẫu đơn
    lien = [a for a, b in zip(che, che[1:]) if b[0] - a[0] < 0.6]
    don_le = [a for a in che if not any(abs(a[0] - b[0]) < 0.6 and a is not b for b in che)]
    for t, thieu in don_le[:8]:
        d = out / "soi" / f"{t:.2f}"
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t - 0.4):.2f}", "-i", str(mp4), "-t", "0.8", "-vf", "fps=10,scale=1080:1920", "-q:v", "3",
                        str(d / "s%02d.jpg")], stdin=subprocess.DEVNULL, check=True)
        n = 0
        for ds in doc_chu(sorted(d.glob("s*.jpg"))):
            th = " ".join(chuan(L["text"]) for L in ds)
            n += sum(w not in th for w in thieu) >= 0.7 * len(thieu)
        if n / 10 > BS["cu"]["che_chu_toi_da_giay"]:
            lien.append((t, thieu))
    lien.sort()
    # hai lớp chữ đè lên nhau quanh lúc đổi câu
    lien += chu_de(fs, chu_tho, pd, v6 or False, out / "soi") if caps else []
    dat("S7", "không che phụ đề", (not lien) if caps else None, f"{len(lien)} chỗ phụ đề mất chữ > {BS['cu']['che_chu_toi_da_giay']} s {[(t, w[:4]) for t, w in lien[:4]]}" if caps else "không có lời để đối chiếu",
        cho=[t for t, _ in lien])
    if lien:
        khung_loi.append((lien[0][0], "S7 che phụ đề"))

    # S8
    dai = khung_dai(ep)
    dat("S8", "độ dài", ngoai_le.trong(dur, dai), ngoai_le.nhac_dai(dur, dai) or f"{dur:.1f} s (cần {ngoai_le.doan_dai(dai)})")

    # S9 lặp, S10 khung cuối
    het = " ".join(L["text"] for ds in chu[-6:] for L in ds)
    bang = bool(re.search(r"den luot|luot ban", chuan(het)))
    lap_cuoi = None
    if scene and scene.get("beats") and ep:
        import anti_repeat as ar
        old = next((f for f in ar.all_fingerprints() if f.get("id") == ep.get("id")), {})
        r = ar.check(ar.fingerprint_from(ep, scene, made_at=old.get("made_at"), hook_type=ep.get("hookType") or old.get("hook_type")))
        lap_cuoi = not r["rules"]["R8_end_frame"]["pass"]
        ten = {"R1_hook": "thiếu hookType", "R2_bgm": "bài nhạc", "R3_body_overlap": "loại thẻ", "R4_media_reuse": "ảnh dùng lại", "R5_transition_runs": "chuyển cảnh liền nhau",
               "R6_transitions": "kiểu chuyển cảnh", "R7_poses": "dáng cú", "R8_end_frame": "khung cuối", "R9_displays_fx": "kiểu hiển thị / hiệu ứng", "R11_tro": "bộ trò cú"}
        dat("S9", "không lặp tập trước", r["pass"] and bool(r["compared_with"]) if r["compared_with"] else None,
            (f"lặp: {', '.join(ten.get(k, k) for k in r['fails'])}" if r["fails"] else "không lặp") + f" (so với {len(r['compared_with'])} tập)", fails=r["fails"], so_voi=r["compared_with"][:5])
    dat("S10", "khung cuối", not bang and not lap_cuoi, ("bảng 'Đến lượt bạn!' ở khung cuối" if bang else "") + (" · cùng kiểu khung cuối với tập trước" if lap_cuoi else "") or "ổn")
    if bang or lap_cuoi:
        khung_loi.append((max(0, dur - 1.2), "S10 khung cuối lặp"))

    # S11 nguồn ảnh
    if scene and scene.get("beats") and public:
        srcs = sorted({m for m in re.findall(r'"src":\s*"([^"]+\.(?:jpe?g|png|webp|mp4))"', json.dumps(scene)) if not m.startswith(("logos/", "mascot/"))})
        cr = {}
        for f in [*public.glob("episodes/*/credits.json"), *(public.parent.parent / "episodes").glob("*/credits.json")]:
            j = json.loads(f.read_text(encoding="utf-8"))
            for x in (j.get("images", []) if isinstance(j, dict) else j):
                cr[x.get("src")] = x
        loai = {s: ("ai" if (public / s).with_suffix(".prompt.txt").exists() or (cr.get(s) or {}).get("kind") == "ai" else "thật" if s in cr else "không rõ") for s in srcs}
        n = Counter(loai.values())
        ti = n["thật"] / max(1, len(srcs))
        dat("S11", "nguồn ảnh", (not n["không rõ"] and ti >= BS["anh"]["ti_le_that_toi_thieu"]) if srcs else None,
            f"thật {n['thật']}, AI {n['ai']}, không rõ {n['không rõ']} / {len(srcs)}" if srcs else "không có ảnh", loai=loai)

    # S12 đơn sắc: sắc độ của các điểm màu đậm trong vùng thẻ
    zz = z[::3].reshape(-1, 3).astype(np.float32)
    mx, mn = zz.max(1), zz.min(1)
    s = (mx - mn) / np.maximum(mx, 1)
    q = zz[(s > 0.35) & (mx > 90)]
    if len(q) > 500:
        r_, g_, b_ = q[:, 0], q[:, 1], q[:, 2]
        cam = ((r_ > g_) & (g_ >= b_) & ((g_ - b_) < 0.42 * (r_ - b_))).mean()
        dat("S12", "nhiều màu có nghĩa", float(cam) < 0.8, f"cam đất chiếm {cam:.0%} phần có màu", cam=round(float(cam), 2))

    # S13 cú: số lần lên thẻ, động tác và dáng lặp (chỉ đo được khi có file cảnh)
    if (v6 or {}).get("khong_nhan_vat"):
        dat("S13", "cú vừa phải, không lặp", None, "không áp dụng: khuôn này không có nhân vật")
        dat("S14", "búa mở màn", None, "không áp dụng: khuôn này không có búa")
    elif scene and scene.get("beats"):
        import khuon
        C, bs = BS["cu"], scene["beats"]
        if v6:
            C = {**C, "tuong_tac_toi_da": C["tuong_tac_toi_da_v6"]}
        n, lap = ((v6.get("vung") or {}).get("so_tro", len(v6["tro"])) + 1, sorted({t for t in v6["tro"] if v6["tro"].count(t) > 1})) if v6 else khuon.viec_lap(bs)
        ps = [b["caption"].get("pose") or "pointing" for b in bs]
        lien_ = [a for a, b in zip(ps, ps[1:]) if a == b]
        nhieu = Counter(ps).most_common(1)[0]
        don_ = len(ps) >= 6 and nhieu[1] / len(ps) > BS["chong_lap"]["dang_cu_toi_da"]
        dan_ = bool(v6 and (v6.get("vung") or {}).get("cu_dan"))  # khuôn cu_ke: cú là nhân vật chính, cảnh nào cũng có mặt nên không đếm lượt; các ý còn lại vẫn soát
        loi = ([f"lên thẻ {n} lần (> {C['tuong_tac_toi_da']})"] if n > C["tuong_tac_toi_da"] and not dan_ else []) + ([f"lặp động tác {lap}"] if lap else []) + \
            ([f"{len(lien_)} lần hai câu liền cùng dáng {sorted(set(lien_))}"] if lien_ else []) + ([f"dáng {nhieu[0]} chiếm {nhieu[1]}/{len(ps)} câu"] if don_ else [])
        dat("S13", "cú vừa phải, không lặp", not loi, "; ".join(loi) or f"lên thẻ {n} lần, {len(set(ps))} dáng khác nhau", so_lan=n, dang=dict(Counter(ps)))

        # S14 búa: đúng một nhát, đúng chỗ (chặn với khuôn v5; tập khuôn cũ không có cảnh này nên chỉ báo)
        loi = khuon.loi_bua(bs) if not v6 else [x for x in v6["loi"] if "búa" in x and not x.startswith("(nhắc)")]
        dau = (v6 or {}).get("bua_dau") or (scene.get("buaDau") or {}).get("cau_1")
        if dau:  # búa mở màn: chưa đọc thì chưa có phụ đề, đọc trên khung hình thật
            pd_a, pd_b = (v6.get("vung") or {}).get("phu_de", (953, 1120)) if v6 else (1030, Y_DAY)
            som = [L["text"] for i, ds in enumerate(chu) for L in ds if t_oc(i) < dau - 0.05 and L["y0"] > pd_a and L["y1"] < pd_b]
            loi += [f"phụ đề hiện trước khi đọc: {som[0]}"] if som else []
        dat("S14", f"búa gõ 1 phát mở màn, câu 1 bắt đầu trong {BS['cu']['bua_dau']['cau_1_toi_da']:g} s" if dau else "búa chỉ gõ 1 phát trước lời mời", not loi, "; ".join(loi) or ("gõ 1 phát, đúng chỗ" if v6 or dau or any((b.get("cuLam") or {}).get("viec") == "bua" for b in bs) else "không dùng búa"))

    chan = [k for k, g in G.items() if g["chan"] and g["dat"] is False]
    kq = {"video": str(mp4), "dai": round(dur, 2), "dat": not chan, "truot_chan": chan, "canh_bao": [k for k, g in G.items() if not g["chan"] and g["dat"] is False], "cong": G}
    (out / "qa_safe.json").write_text(json.dumps(kq, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    to_khung_loi(mp4, khung_loi, out / "qa_safe.jpg")
    return kq


def to_khung_loi(mp4: Path, ds: list[tuple[float, str]], out: Path):
    if not ds:
        return
    from qa_extra import font, grab
    o = []
    for t, ten in ds[:10]:
        im = grab(mp4, max(0.0, t), 270).convert("RGB").resize((270, 480))
        nen = Image.new("RGB", (270, 516), "#18181B")
        nen.paste(im, (0, 36))
        d = ImageDraw.Draw(nen)
        d.text((8, 7), f"{ten} · {t:.1f}s", fill="#FFF", font=font(16))
        d.line([(0, 36 + int(Y_DAY / 4)), (270, 36 + int(Y_DAY / 4))], fill="#D9412E", width=2)
        o.append(nen)
    sheet = Image.new("RGB", (sum(x.width + 8 for x in o), 516), "#FFF")
    for i, x in enumerate(o):
        sheet.paste(x, (i * 278, 0))
    sheet.save(out, quality=88)


def in_bang(kq: dict):
    for k, g in kq["cong"].items():
        dau = "ĐẠT " if g["dat"] else "—   " if g["dat"] is None else ("CHẶN" if g["chan"] else "BÁO ")
        print(f"  [{dau}] {k:<4}{g['ten']}: {g['chi_tiet']}")
    print(f"[QA_SAFE] {'ĐẠT' if kq['dat'] else 'CHẶN: ' + ', '.join(kq['truot_chan'])}" + (f" · cảnh báo {', '.join(kq['canh_bao'])}" if kq["canh_bao"] else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    for x in ("scene", "episode", "props", "public", "out", "voice"):
        ap.add_argument(f"--{x}")
    a = ap.parse_args()
    if not os.environ.get("VH_MODE"):
        sys.exit("[QA_SAFE] thiếu VH_MODE (run | edit)")
    doc = lambda f: json.loads(Path(f).read_text(encoding="utf-8-sig")) if f else None  # noqa: E731
    props = doc(a.props)
    scene = doc(a.scene) or (props or {}).get("scene")
    kq = kiem(Path(a.mp4).resolve(), scene, doc(a.episode), props, doc(a.voice), Path(a.public) if a.public else None, Path(a.out) if a.out else None)
    in_bang(kq)
    sys.exit(0 if kq["dat"] else 1)


if __name__ == "__main__":
    main()

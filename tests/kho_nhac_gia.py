"""Kho nhạc giả cho test: tự sinh âm thanh, chạy được trên máy không có mp3 thật."""
import hashlib
import sys
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import khuon6 as K  # noqa: E402

SR = 48000
_that = K.doc_kho


def ghi(p: Path, x: np.ndarray) -> Path:
    import soundfile as sf
    sf.write(p, x.astype(np.float32), SR, format="WAV", subtype="FLOAT")
    return p


def bai_nhac(giay: float, hat: int = 1, muc=lambda t: np.ones_like(t), nhip: float = 0.5, f: float = 220.0) -> np.ndarray:
    """tiếng gõ đều mỗi `nhip` giây (ô nhịp 4, phách đầu mạnh hơn) trên nền nhiễu trầm, độ to theo muc(t)"""
    from scipy.signal import butter, sosfilt
    t = np.arange(int(giay * SR)) / SR
    nen = sosfilt(butter(4, 1500, fs=SR, output="sos"), np.random.default_rng(hat).normal(size=len(t))) * 0.12
    k = np.floor(t / nhip + 1e-9)
    go = np.where(k % 4 == 0, 0.5, 0.2) * np.exp(-(t - k * nhip) * 25) * np.sin(2 * np.pi * f * (t - k * nhip))
    return (nen + go) * muc(t)


def giong(giay: float) -> np.ndarray:
    """giả giọng đọc: nhiễu tắt mở theo nhịp nói, có chỗ nghỉ giữa câu"""
    from scipy.signal import butter, sosfilt
    t = np.arange(int(giay * SR)) / SR
    x = sosfilt(butter(2, [150, 3500], "band", fs=SR, output="sos"), np.random.default_rng(99).normal(size=len(t)))
    x *= (0.25 + 0.75 * np.abs(np.sin(2 * np.pi * 2.2 * t))) * (np.mod(t, 3.0) < 2.75)
    return np.clip(0.18 * x / np.sqrt(np.mean(x ** 2)), -0.7, 0.7)


def kho(d: Path, *ds) -> mock._patch:
    """ds: (tên, không khí, âm thanh, [(tu, den), …]) -> patch cho khuon6.doc_kho; file nằm ở d (đặt VH_NHAC_DIR=d)"""
    bai = []
    for ten, kk, x, doan in ds:
        p = ghi(d / f"{ten}.mp3", x)
        bai.append(dict(file=p.name, ten=ten, tac_gia="test", khong_khi=kk, giay_phep="Pixabay Content License", trang="", tai=p.as_uri(), dai=round(len(x) / SR, 1),
                        sha256=hashlib.sha256(p.read_bytes()).hexdigest(), doan=[dict(tu=a, den=b, mo_ta="") for a, b in doan]))
    gia = dict(khong_khi=_that("nhac")["khong_khi"], bai=bai)
    return mock.patch.object(K, "doc_kho", side_effect=lambda ten: gia if ten == "nhac" else _that(ten))

#!/usr/bin/env python3
"""mau.py — bài mẫu trong examples/ chỉ để đọc. Lệnh nào cần ghi (nhạc, nguồn ảnh, khoá asset) thì làm trên một bản chép ở outputs/_mau/<id>/, git không đổi."""
from __future__ import annotations

import shutil
from pathlib import Path

import vh_paths

ROOT = Path(__file__).resolve().parent.parent
MAU = ROOT / "examples"


def la_mau(ep_id: str | None) -> bool:
    """đang làm bài mẫu? Tập thật trùng tên một bài mẫu (có episodes/<tên>/episode.json) thì vẫn là tập thật"""
    return bool(ep_id) and (MAU / ep_id / "episode.json").is_file() and not (ROOT / "episodes" / ep_id / "episode.json").is_file()


def ban_lam(ep_path: Path) -> Path:
    """đường tới episode.json để làm việc: tập thật thì chính nó; bài mẫu thì bản chép. File mẫu sửa sau lần chép trước thì chép đè, file máy tự ghi thêm thì giữ"""
    ep_path = Path(ep_path).resolve()
    if MAU not in ep_path.parents:
        return ep_path
    d = vh_paths.out_root() / "_mau" / ep_path.parent.name
    d.mkdir(parents=True, exist_ok=True)
    for f in ep_path.parent.iterdir():
        q = d / f.name
        if f.is_file() and (not q.exists() or f.stat().st_mtime > q.stat().st_mtime):
            shutil.copyfile(f, q)
    print(f"[MẪU] bài mẫu chỉ để đọc, làm trên bản chép {d}")
    return d / ep_path.name

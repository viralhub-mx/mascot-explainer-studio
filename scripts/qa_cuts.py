#!/usr/bin/env python3
"""
qa_cuts.py — cổng NHỊP CẮT bằng PySceneDetect (lớp MÁY, item 47, Sếp duyệt 21/12/2026). Chạy trong run_qa.py cùng lượt
với G1–G20, kết quả nằm trong CÙNG qa_report.json.

  G21 nhịp cắt (CẢNH BÁO)  PySceneDetect (ContentDetector) tìm mọi lần đổi cảnh trên video thật. Đoạn dài nhất không có
                            lần đổi cảnh nào > HINH_DUNG_TOI_DA (12 s, bang_so.json video.hinh_dung_toi_da_giay) ->
                            cảnh báo, ghi giây. Đây là nhịp HÌNH, khác luật câu giữ người xem mỗi 20–25 giây trong LỜI.
  G22 hướng chuyển (CHẶN)  2 lần chuyển cảnh LIỀN NHAU không được cùng hướng chuyển động (tài liệu Sếp: "không dùng 2 cảnh
                            liên tiếp chuyển cùng hướng"). Hướng lấy từ scene.json (beat.enter.anim — đúng thứ Remotion vẽ);
                            PySceneDetect xác nhận lần chuyển có thật trên video (chỉ ghi chú, không chặn).

Hướng của từng kiểu vào cảnh (MascotExplainer.tsx stageTransform / SceneSwap):
  slide_left ← (vào từ phải) · slide_right → · match_wipe → (dải màu quét trái sang phải) · drop_in ↓ · pop_up ↑ ·
  zoom_slam "thu" (phóng 1,1 -> 1) · flip_card "lật" · morph / reveal "nở" (mở từ 1 điểm)

  python scripts/qa_cuts.py <video.mp4> [--scene outputs/<id>/_active/scene.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bang_so import BS  # noqa: E402

HINH_DUNG_TOI_DA = float(BS["video"]["hinh_dung_toi_da_giay"])
CUT_MATCH_SEC = 0.8  # a detected cut within ± this of a scene entrance confirms it
DIRECTION = {"slide_left": "←", "slide_right": "→", "match_wipe": "→", "drop_in": "↓", "pop_up": "↑",
             "zoom_slam": "thu", "flip_card": "lật", "morph": "nở", "reveal": "nở"}


def direction(anim: str | None) -> str:
    return DIRECTION.get(anim or "pop_up", "↑")


def detect_cuts(mp4: Path, threshold: float = 27.0) -> tuple[list[float], float]:
    """-> (cut times in s, video duration in s) with PySceneDetect's ContentDetector. ([], 0) when it is not installed."""
    try:
        from scenedetect import ContentDetector, detect, open_video
    except Exception:  # noqa: BLE001
        return [], 0.0
    scenes = detect(str(mp4), ContentDetector(threshold=threshold, min_scene_len=8), show_progress=False)
    try:
        dur = float(open_video(str(mp4)).duration.get_seconds())
    except Exception:  # noqa: BLE001
        dur = float(scenes[-1][1].get_seconds()) if scenes else 0.0
    return [round(float(s[0].get_seconds()), 2) for s in scenes[1:]], round(dur, 2)


def g21_rhythm(cuts: list[float], duration: float, max_gap: float = HINH_DUNG_TOI_DA) -> dict:
    marks = [0.0, *cuts, duration] if duration else [0.0, *cuts]
    gaps = [(round(b - a, 2), a, b) for a, b in zip(marks, marks[1:])]
    longest = max(gaps, default=(0.0, 0.0, 0.0))
    return {"pass": longest[0] <= max_gap, "blocking": False, "cuts": len(cuts), "cut_times": cuts,
            "mean_shot_sec": round(duration / (len(cuts) + 1), 2) if duration else None,
            "longest_shot_sec": longest[0], "longest_from_to": [longest[1], longest[2]], "max_sec": max_gap}


def entrances(scene: dict) -> list[dict]:
    return [{"beat": b.get("id"), "t": float(b["enter"]["t"]), "anim": b["enter"].get("anim") or "pop_up"}
            for b in scene.get("beats", []) if b.get("enter")]


def g22_direction(scene: dict, cuts: list[float] | None = None) -> dict:
    ents = entrances(scene)
    same = []
    for a, b in zip(ents, ents[1:]):
        if direction(a["anim"]) == direction(b["anim"]):
            same.append({"truoc": f"{a['beat']} {a['anim']} @{a['t']:.2f}s", "sau": f"{b['beat']} {b['anim']} @{b['t']:.2f}s",
                         "huong": direction(b["anim"])})
    seen = None
    if cuts is not None:
        seen = [e["beat"] for e in ents if any(abs(c - e["t"]) <= CUT_MATCH_SEC for c in cuts)]
    return {"pass": not same, "transitions": [f"{e['anim']}({direction(e['anim'])})@{e['t']:.1f}s" for e in ents],
            "same_direction": same, "confirmed_by_scenedetect": seen}


def fix_directions(beats: list[dict], pool: list[str]) -> list[str]:
    """compose_scene helper: change a scene entrance whose direction equals the previous one to the first anim of `pool`
    with a different direction from its neighbours. Returns notes."""
    notes, prev = [], None
    ents = [b for b in beats if b.get("enter")]
    for k, b in enumerate(ents):
        nxt = ents[k + 1]["enter"].get("anim") if k + 1 < len(ents) else None
        cur = b["enter"].get("anim") or "pop_up"
        if prev is not None and direction(cur) == direction(prev):
            for cand in pool:
                if direction(cand) not in (direction(prev), direction(nxt) if nxt else None):
                    notes.append(f"{b.get('id')}: {cur} -> {cand} (2 cảnh liền cùng hướng {direction(cur)}, G22)")
                    b["enter"]["anim"] = cand
                    b["enter"].pop("from", None)
                    cur = cand
                    break
        prev = cur
    return notes


def run(mp4: Path, scene: dict | None) -> dict[str, dict]:
    cuts, dur = detect_cuts(mp4)
    out = {"G21_cut_rhythm": g21_rhythm(cuts, dur) if dur else {"pass": True, "blocking": False,
                                                                "detail": "PySceneDetect không chạy được (chưa cài?) — bỏ qua"}}
    out["G22_transition_direction"] = g22_direction(scene or {}, cuts if dur else None)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    ap.add_argument("--scene")
    a = ap.parse_args()
    scene = json.loads(Path(a.scene).read_text(encoding="utf-8")) if a.scene else None
    r = run(Path(a.mp4), scene)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["G22_transition_direction"]["pass"] else 1)


if __name__ == "__main__":
    main()

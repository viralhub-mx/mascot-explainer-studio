#!/usr/bin/env python3
"""
dry_check.py — KIỂM TRƯỚC RENDER (luồng make_episode.py, đề xuất E bước 5). Không render video: chỉ đọc scene.json
(đã ghép theo giọng thật) + 3 khung mỗi câu (v4.2: đầu câu sau khi thẻ vào xong 0,65 s, giữa câu, cuối câu −0,12 s;
dry_check tự render composition "Review-Frames3" vào outputs/<id>/_review/dry3/; thiếu Node/Remotion thì dùng
ảnh giữa câu `still_XX.jpg` của `build_episode.py --stills` như trước).

Lớp MÁY (item 47, Sếp duyệt 21/12/2026): bước này là phần TRƯỚC RENDER của lớp máy; kết quả nằm trong cùng
qa_report.json ("pre_render") và lỗi đi chung 1 vòng sửa với cổng run_qa (make_episode.py machine_fix, tối đa 2 lượt).
D4–D7 MẶC ĐỊNH TẮT (trùng G16–G19 của run_qa, vẫn chặn FINAL trên video thật); VH_DRY_LAYOUT=1 bật lại.

Kiểm (trượt bất kỳ mục nào -> thoát 1, KHÔNG render):
  D1 thời lượng thật 45–60 s (scene.durationSec)
  D2 neo chữ: mọi thẻ/mục có "at" đã tìm được mốc trong giọng (compose_scene đã dừng nếu thiếu; ở đây kiểm lại mốc
     rơi trong câu của nó)
  D3 ô ảnh: file ảnh có thật, tỉ lệ khai báo khớp ô (slots.precheck, cache hình học ô)
  D4 nền tối phủ rộng (G16 của qa_v4 trên ảnh tĩnh)        D5 lệch tâm (G18 của qa_v4 trên ảnh tĩnh)
  D6 khung chỉ có chữ (G17)                                 D7 ô chờ trống (G19)
  D8 (chỉ cảnh báo) thẻ kinetic / question — Opus không được chọn (chữ to không hình)
G16–G19 lấy từ scripts/qa_v4.py. D4/D5 xét từng khung (3 khung/câu), không xét "liên tục > 0,5 s" như cổng video.

  python scripts/dry_check.py episodes/<id>/episode.json [--json out.json]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qa_v4  # noqa: E402
from bang_so import BS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
import active  # noqa: E402  thư mục làm việc riêng của tập (chạy nhiều tập cùng lúc)
PUB = ROOT / "remotion-app" / "public"
MIN_SEC, MAX_SEC = float(BS["video"]["dai_min"]), float(BS["video"]["dai_max"])  # khuôn cũ: không có ngoại lệ độ dài (scripts/ngoai_le.py chỉ áp cho khuôn v6)


def zone(img: Path) -> np.ndarray:
    z = qa_v4.TOK["zone"]
    x, y, w, h = z["left"], z["top"], 1080 - z["left"] - z["right"], z["height"]
    im = Image.open(img).convert("RGB").resize((1080, 1920))
    return np.asarray(im)[y:y + h, x:x + w]


def anchors_in_beat(scene: dict) -> list[str]:
    """every timed thing of a beat's NEW cards must fall inside the scene (no anchor at t=0 by fallback, none past the end)"""
    errs = []
    for b in scene["beats"]:
        for c in b["cards"]:
            t = c.get("t")
            if t is not None and (t < 0 or t > scene["durationSec"]):
                errs.append(f"{b['id']}: thẻ {c['key']} mốc {t:.2f}s ngoài video")
            for it in c.get("items", []) or []:
                # an item may be anchored in a LATER sentence (a card that builds up over its part): only an item shown
                # before its own card or after the video ends is wrong
                if isinstance(it, dict) and it.get("t") is not None and t is not None and (it["t"] < t - 0.05 or it["t"] > scene["durationSec"]):
                    errs.append(f"{b['id']}: mục '{it.get('text') or it.get('name') or it.get('label')}' của {c['key']} hiện "
                                f"{it['t']:.2f}s, ngoài khoảng thẻ ({t:.2f}s – hết video)")
    return errs


def render_frames3(ep_id: str, n_beats: int) -> list[list[Path]] | None:
    """3 frames per sentence from the Review-Frames3 composition (one Remotion call, jpeg sequence)"""
    import shutil
    import subprocess
    out = vh_paths.out_root() / ep_id / "_review" / "dry3"
    out.mkdir(parents=True, exist_ok=True)
    npx = shutil.which("npx")
    if not npx:
        return None
    r = subprocess.run([npx, "remotion", "render", "src/index.ts", "Review-Frames3", str(out), "--sequence",
                        "--image-format=jpeg", "--jpeg-quality=85", "--concurrency=6", "--log=error", *active.props_args(ep_id)],
                       cwd=ROOT / "remotion-app",
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    files = sorted([*out.glob("*.jpg"), *out.glob("*.jpeg")])
    if r.returncode != 0 or len(files) < 3 * n_beats:
        print(f"[DRY-CHECK] Review-Frames3 render failed ({r.returncode}, {len(files)} frames): {r.stdout[-400:]}")
        return None
    files = files[:3 * n_beats]  # same names every run; a longer older run may leave extra files after these
    return [files[3 * i:3 * i + 3] for i in range(n_beats)]


NO_OPUS_TYPES = ("kinetic", "question")  # chữ to trên nền trơn, không hình/icon: QC chê "khung chỉ có chữ"


def run(ep_path: Path, frames3: bool = True, layout: bool | None = None) -> dict:
    """layout: also D4–D7 (default: env VH_DRY_LAYOUT=1; item 47 — they repeat run_qa G16–G19)"""
    import os
    layout = os.environ.get("VH_DRY_LAYOUT") == "1" if layout is None else layout
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    scene = json.loads((active.src_dir(ep["id"]) / "scene.json").read_text(encoding="utf-8"))
    if scene.get("id") != ep["id"]:
        return {"pass": False, "errors": [f"scene.json đang là {scene.get('id')}, không phải {ep['id']} (chạy --stills trước)"]}
    rev = vh_paths.out_root() / ep["id"] / "_review"
    stills = sorted(rev.glob("still_*.jpg"))
    res, errs = {}, []
    d = scene["durationSec"]
    res["D1_duration"] = {"pass": MIN_SEC <= d <= MAX_SEC, "sec": round(d, 2), "range": [MIN_SEC, MAX_SEC]}
    if not res["D1_duration"]["pass"]:
        errs.append(f"D1 thời lượng {d:.1f}s ngoài {MIN_SEC:.0f}–{MAX_SEC:.0f}s")
    a = anchors_in_beat(scene)
    res["D2_anchors"] = {"pass": not a, "errors": a}
    errs += [f"D2 {e}" for e in a]
    missing = [p["src"] for p in scene.get("probes", []) if not (PUB / p["src"]).exists()]
    try:
        from slots import precheck
        asp = precheck(ep_path)
    except Exception as e:  # noqa: BLE001
        asp = [f"precheck lỗi: {e}"]
    unseen = [e for e in asp if "not visible" in e]  # probe could not locate the slot (3-image split): a warning only
    asp = [e for e in asp if e not in unseen]
    res["D3_image_slots"] = {"pass": not missing and not asp, "missing": missing, "aspect": asp, "warn_unseen": unseen}
    errs += [f"D3 thiếu ảnh {m}" for m in missing] + [f"D3 {e}" for e in asp]
    # item 47 (lớp MÁY gộp, Sếp duyệt 21/12/2026): D4–D7 đo ĐÚNG các chỉ số G16–G19 của run_qa (cùng hàm qa_v4) — trùng
    # lượt kiểm, nên mặc định bỏ ở đây; G16–G19 vẫn CHẶN FINAL trên video thật. VH_DRY_LAYOUT=1 = bật lại như cũ.
    if not layout:
        res["D4_D7_layout"] = {"pass": True, "skipped": "trùng G16–G19 của run_qa (chặn trên video thật) — VH_DRY_LAYOUT=1 để bật lại"}
        return _finish(res, errs, scene)
    dark, off = [], []
    per_beat = render_frames3(ep["id"], len(scene["beats"])) if frames3 else None
    where = ("đầu", "giữa", "cuối")
    if per_beat is None:
        if len(stills) != len(scene["beats"]):
            errs.append(f"D4/D5 có {len(stills)} ảnh tĩnh nhưng {len(scene['beats'])} câu (chạy lại --stills)")
        per_beat = [[img] for img in stills]
        where = ("giữa",)
    res["frames_per_sentence"] = len(per_beat[0]) if per_beat else 0
    for i, (b, imgs) in enumerate(zip(scene["beats"], per_beat), 1):
        for w, img in zip(where, imgs):
            fr = zone(img)[None]
            g16 = qa_v4.g16_dark(fr)
            if g16["max_frac"] > qa_v4.DARK_MAX_FRAC:
                dark.append(f"câu {i} ({w}): nền tối {g16['max_frac'] * 100:.0f}% vùng thẻ")
            one = {"beats": [{**b, "start": -10.0, "end": 10.0}]}  # 1 khung ở t=0, xa mọi lần đổi cảnh
            g18 = qa_v4.g18_centre(fr, one)
            if g18["max_offset_px"] > qa_v4.CENTRE_MAX_PX:
                off.append(f"câu {i} ({w} câu): nội dung thẻ lệch tâm {g18['max_offset_px']:.0f}px")
    res["D4_dark"] = {"pass": not dark, "errors": dark}
    res["D5_centre"] = {"pass": not off, "errors": off}
    errs += [f"D4 {e}" for e in dark] + [f"D5 {e}" for e in off]
    g17, g19 = qa_v4.g17_text_only(scene), qa_v4.g19_waiting(scene)
    res["D6_text_only"], res["D7_waiting_slot"] = g17, g19
    errs += [f"D6 khung chỉ có chữ {s['from']}–{s['to']}s ({s['beat']}: {s['sentence'][:40]})" for s in g17["spans"]]
    errs += [f"D7 ô chờ trống {s['card']} ({s['what']}) {s['wait_sec']}s" for s in g19["slots"]]
    return _finish(res, errs, scene)


def _finish(res: dict, errs: list[str], scene: dict) -> dict:
    # D8 (cảnh báo): thẻ chỉ có chữ to không hình — Opus không được chọn (spec B2 mục 3); tập cũ vẫn dựng được
    banned = [f"{b['id']}:{c['type']}" for b in scene["beats"] for c in b["cards"] if c.get("type") in NO_OPUS_TYPES]
    res["D8_no_opus_types"] = {"pass": not banned, "warn_only": True, "cards": banned}
    res["warnings"] = [f"D8 thẻ không cho Opus chọn: {', '.join(banned)}"] if banned else []
    res["pass"] = not errs
    res["errors"] = errs
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--json")
    ap.add_argument("--one-frame", action="store_true", help="chỉ dùng ảnh giữa câu (still_XX.jpg) như bản cũ")
    a = ap.parse_args()
    r = run(Path(a.episode_json).resolve(), frames3=not a.one_frame)
    if a.json:
        Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    for w in r.get("warnings", []):
        print("[DRY-CHECK] cảnh báo: " + w)
    if r["pass"]:
        print("[DRY-CHECK] QUA — được render")
    else:
        print("[DRY-CHECK] TRƯỢT — không render:\n  " + "\n  ".join(r["errors"]))
    sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    main()

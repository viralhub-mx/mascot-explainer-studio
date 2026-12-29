#!/usr/bin/env python3
"""soat_khung.py — soát KHUNG TĨNH trước khi dựng cả bài (27/12/2026): thẻ trống, hình đổi dồn, chữ nhỏ, đáy bẩn lộ ra ngay ở đây, khỏi đợi dựng xong mới biết.

Máy dựng thưa 6 khung mỗi giây (đo trên máy M4: khoảng 10 giây cho bài 48 giây), ghép thành một phim câm rồi đưa qua ĐÚNG các phép đo của scripts/qa_safe.py. Vì cùng
một thước nên kết quả ở đây giống kết quả cổng máy sau khi dựng; cổng máy sau khi dựng vẫn là cổng quyết định.

  python scripts/soat_khung.py episodes/<id>/episode.json      (đã có giọng và file cảnh đã ghép, tức là sau build_episode.py --stills)
Thoát 0 qua, 1 có lỗi mà cổng máy chắc chắn sẽ chặn. Kết quả: outputs/<id>/qc/soat_khung/ (qa_safe.json, qa_safe.jpg = khung lỗi).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import active  # noqa: E402
import vh_paths  # noqa: E402
from bang_so import ho_v6  # noqa: E402

APP = Path(__file__).resolve().parent.parent / "remotion-app"
FPS, FPS_VIDEO = 6, 30
TRUOT = 10  # mã thoát của dung_v6.py --soat-khung: khung tĩnh có lỗi, chưa dựng gì
CHAN = ("S1", "S2", "S4", "S4b", "S5", "S6", "S6b")  # các cổng đo bằng hình; giọng, độ dài, chống lặp để cổng máy sau khi dựng lo


def dung_thua(loi_vao: list, props: Path, giay: float, out: Path) -> Path:
    """dựng 6 khung/giây, đủ cỡ, không tiếng -> phim câm cùng độ dài"""
    from proc_slot import slot
    d = out / "thua"
    d.mkdir(parents=True, exist_ok=True)
    so = max(1, int(giay * FPS))
    with slot("render"):
        subprocess.run([*active.remotion("render", *loi_vao, d), "--sequence", "--image-format=jpeg", "--jpeg-quality=92", "--concurrency=6", "--muted", "--log=error",
                        "--frames=" + ",".join(str(i * FPS_VIDEO // FPS) for i in range(so)), f"--props={props}"],
                       cwd=str(APP), env={k: v for k, v in os.environ.items() if k != "NR_KEY"}, check=True, stdin=subprocess.DEVNULL)
    ds, mp4 = out / "thua.txt", out / "thua.mp4"  # ghi rõ từng khung: lượt trước dài hơn thì khung thừa còn nằm lại, không được lẫn vào
    khung = {int(f.stem.split("-")[-1]): f for f in d.glob("element-*.jpeg")}
    ds.write_text("".join(f"file '{khung[i * FPS_VIDEO // FPS]}'\nduration {1 / FPS:.6f}\n" for i in range(so)), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(ds), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", str(mp4)],
                   stdin=subprocess.DEVNULL, check=True)
    return mp4


def soat(ep_path: Path) -> dict:
    """-> {"dat", "loi": [câu báo lỗi], "nhac": [câu nhắc], "gates": các cổng trượt theo dạng của qa_report.json}"""
    import dem_hinh
    import qa_safe
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    src, out = active.src_dir(ep["id"]), vh_paths.out_root() / ep["id"] / "qc" / "soat_khung"
    out.mkdir(parents=True, exist_ok=True)
    scene, k6 = json.loads((src / "scene.json").read_text(encoding="utf-8")), None
    if ho_v6(ep):
        import dung_v6
        props = src / "k6_props.json"
        vao, k6 = dung_v6.loi_vao(props), json.loads(props.read_text(encoding="utf-8"))["k6"]
        giay = k6["dur"]
    else:
        vao, props, giay = ("src/index.ts", "Mascot-Explainer"), active.props_file(ep["id"]), scene["durationSec"]
    kq = qa_safe.kiem(dung_thua(list(vao), props, giay, out), scene, ep, None, None, APP / "public", out)
    return ket(kq, dem_hinh.cong(ep_path, scene, k6, out / "khung"), chan=ho_v6(ep) or ep.get("khuon") == "v5")


def ket(kq: dict, hinh: dict, chan: bool = True) -> dict:
    """chan: khuôn cũ thì các cổng này chỉ nhắc, như trước giờ"""
    sai = {k: g for k, g in kq["cong"].items() if k in CHAN and g["dat"] is False}
    dong = [f"{k} {g['ten']}: {g['chi_tiet']}" for k, g in sai.items()]
    nho = (kq["cong"].get("S5") or {}).get("nhac") or []
    return {"dat": not (sai and chan), "loi": dong if chan else [],
            "nhac": ([] if chan else dong) + ([f"chữ nhỏ, nên to hơn: {', '.join(f'«{s}» {p} px lúc {t:g} s' for p, t, s in nho)}"] if nho else []) + ([] if hinh["pass"] else [hinh["chi_tiet"]]),
            "gates": {f"{k}_safe": {"pass": False, "blocking": chan, "ten": g["ten"], "chi_tiet": g["chi_tiet"]} for k, g in sai.items()}, "HINH_THAT": hinh["chi_tiet"]}


def in_ra(r: dict) -> None:
    for x in r["loi"]:
        print("[SOÁT KHUNG] LỖI", x)
    for x in r["nhac"]:
        print("[SOÁT KHUNG] nhắc:", x)
    print("[SOÁT KHUNG]", "QUA" if r["dat"] else "TRƯỢT: sửa file cảnh trước, đừng dựng cả bài", "·", r["HINH_THAT"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    a = ap.parse_args()
    if not os.environ.get("VH_MODE"):
        sys.exit("[SOÁT KHUNG] thiếu VH_MODE (run | edit)")
    p = Path(a.episode_json).resolve()
    active.use(json.loads(p.read_text(encoding="utf-8-sig"))["id"])
    r = soat(p)
    in_ra(r)
    sys.exit(0 if r["dat"] else 1)


if __name__ == "__main__":
    main()

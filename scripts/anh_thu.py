#!/usr/bin/env python3
"""anh_thu.py — ảnh tĩnh dựng thử cho MỌI khuôn: xem ngay bố cục từng câu, chưa cần giọng, nhạc, ảnh hay lời đã duyệt.

  VH_MODE=edit python scripts/anh_thu.py examples/mau_v5_xep_ke/episode.json          (bài mẫu)
  VH_MODE=edit python scripts/anh_thu.py episodes/<id>/episode.json [--cau 3,7]        (tập đang làm)

Mốc giọng là ước lượng nên lúc chữ hiện có thể lệch bản thật một chút. Ảnh, đoạn phim chưa có thì hiện ô xám ghi "ẢNH CHƯA CÓ".
Kết quả: outputs/_anh_thu/<id>/to.jpg (mỗi câu một khung) và từng khung NN.jpg. Không ghi gì vào thư mục tập, examples/ hay kho chung. Đây không phải bản để đăng.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import active  # noqa: E402
import vh_paths  # noqa: E402
from bang_so import ho_v6  # noqa: E402

APP = Path(__file__).resolve().parent.parent / "remotion-app"
PUB = APP / "public"
CHO_TRONG = "active/_anh_thu/chua_co.jpg"
_HINH = re.compile(r"^(?!https?:)[\w./-]+\.(jpe?g|png|webp|mp4|webm|mov)$", re.I)


def cho_trong() -> str:
    """ô xám thay cho ảnh chưa tải"""
    from PIL import Image, ImageDraw, ImageFont
    f = PUB / CHO_TRONG
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        im = Image.new("RGB", (1200, 1200), "#D8D0C2")
        d = ImageDraw.Draw(im)
        for i in range(-1200, 1200, 80):
            d.line([(i, 1200), (i + 1200, 0)], fill="#CDC4B4", width=26)
        d.text((600, 600), "ẢNH CHƯA CÓ", font=ImageFont.truetype(str(PUB / "fonts" / "BeVietnamPro-Bold.ttf"), 96), fill="#6B6255", anchor="mm")
        im.save(f, quality=88)
    return CHO_TRONG


def thay_thieu(o, thieu: set):
    """mọi đường dẫn hình không có file thì trỏ sang ô xám; ghi tên vào `thieu`"""
    if isinstance(o, dict):
        return {k: thay_thieu(v, thieu) for k, v in o.items()}
    if isinstance(o, list):
        return [thay_thieu(v, thieu) for v in o]
    if isinstance(o, str) and "/" in o and _HINH.match(o) and not (PUB / o).exists():
        thieu.add(o)
        return cho_trong()
    return o


def ghep(ep_path: Path) -> tuple[dict, list[dict], tuple[str, str]]:
    """-> (props, caps, (lối vào, tên phim)) dùng mốc giọng ước lượng"""
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    if ho_v6(ep):
        import khuon6
        C = json.loads(khuon6.tim_canh(ep_path).read_text(encoding="utf-8"))
        k6, _ = khuon6.ghep(ep, C, khuon6._caps_gia(ep, C), dang_ao=C.get("dang_moi"))
        props = dict(k6=k6, lipsync={}, voiceSrc="", activeEp="")
        if ep["khuon"] == "v6":
            return props, k6["caps"], ("src/khuon6/index.tsx", "Khuon6")
        if ep["khuon"] == "the_ke":
            return props, k6["caps"], ("src/the_ke/index.tsx", "TheKe")
        import khuon_cu_ga
        return props, k6["caps"], (khuon_cu_ga.loi_vao(ep_path), "CuGa")
    from slots import compose_estimated
    scene = compose_estimated(ep)
    props = dict(scene=scene, voiceSrc="", activeEp="")
    if scene.get("buaDau"):
        props["k6"] = scene["buaDau"]["k6"]
    return props, [dict(start=b["start"], end=b["end"]) for b in scene["beats"]], ("src/index.ts", "Khung-Giay")


def giay_xem(caps: list[dict]) -> list[float]:
    """một khung mỗi câu, lúc chữ đã hiện gần đủ; thêm khung thứ hai của video (nhát búa mở màn)"""
    return [0.1] + [round(c["start"] * 0.3 + c["end"] * 0.7, 2) for c in caps]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json", type=Path)
    ap.add_argument("--cau", help="chỉ dựng các câu này, vd 3,7 (bỏ trống = mọi câu)")
    ap.add_argument("--ra", type=Path, help="thư mục kết quả (mặc định outputs/_anh_thu/<id>)")
    ap.add_argument("--cot", type=int, default=6)
    a = ap.parse_args()
    if os.environ.get("VH_MODE") not in ("run", "edit"):
        sys.exit("[ẢNH THỬ] cần VH_MODE=run hoặc VH_MODE=edit")
    p = a.episode_json.resolve()
    props, caps, (vao, phim) = ghep(p)
    thieu: set[str] = set()
    props = thay_thieu(props, thieu)
    out = (a.ra or vh_paths.out_root() / "_anh_thu" / p.parent.name).resolve()
    out.mkdir(parents=True, exist_ok=True)
    chon = {int(x) for x in a.cau.split(",")} if a.cau else None
    giay = [(i, t) for i, t in enumerate(giay_xem(caps)) if chon is None or i in chon]
    f = out / "props.json"
    f.write_text(json.dumps({**props, "giay": [t for _, t in giay]}, ensure_ascii=False), encoding="utf-8")
    files = ve(f, vao, phim, giay, out)
    from dung_v6 import to_ghep
    if thieu:
        print(f"[ẢNH THỬ] {len(thieu)} ảnh chưa có, hiện ô xám: {', '.join(sorted(Path(x).name for x in thieu))}")
    print(f"[ẢNH THỬ] {len(files)} khung, mốc giọng ước lượng: {to_ghep(files, out / 'to.jpg', cot=a.cot, rong=300)}")


def ve(props: Path, vao: str, phim: str, giay: list, out: Path) -> list[Path]:
    """đóng gói và mở trình duyệt một lần cho mọi khung"""
    active.tao_mau()
    ra = [out / f"{i:02d}.jpg" for i, _ in giay]
    khung = [[k if phim == "Khung-Giay" else round(t * 30), str(q)] for k, ((_, t), q) in enumerate(zip(giay, ra))]  # Khung-Giay: khung thứ k là giây thứ k trong props
    subprocess.run(["node", str(Path(__file__).resolve().parent / "ve_khung.mjs")], input=json.dumps(dict(app=str(APP), vao=vao, phim=phim, props=str(props), khung=khung)),
                   text=True, cwd=APP, check=True, env={k: v for k, v in os.environ.items() if k != "NR_KEY"})
    return ra


if __name__ == "__main__":
    main()

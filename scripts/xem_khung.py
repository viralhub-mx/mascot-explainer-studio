#!/usr/bin/env python3
"""xem_khung.py — xếp nhanh các khung ở những giây chọn sẵn thành 1 tờ, để soát hình / chuyển động mà không dựng cả video.

  python scripts/xem_khung.py <remotion_props.json> <tờ.png> 1.2 3.4 5.0-6.0/8      (5.0-6.0/8 = 8 khung đều trong đoạn đó)
      [--cot 8] [--rong 270] [--vung y0:y1]
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

import active

APP = Path(__file__).resolve().parent.parent / "remotion-app"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("props")
    ap.add_argument("out")
    ap.add_argument("giay", nargs="+")
    ap.add_argument("--cot", type=int, default=8)
    ap.add_argument("--rong", type=int, default=270)
    ap.add_argument("--vung", default="0:1920")
    ap.add_argument("--bundle", help="gói remotion đã dựng sẵn (nhanh hơn)")
    a = ap.parse_args()
    g = []
    for x in a.giay:
        if "-" in x:
            d, n = x.split("/")
            u, v = (float(q) for q in d.split("-"))
            g += [round(u + (v - u) * k / (int(n) - 1), 3) for k in range(int(n))]
        else:
            g.append(float(x))
    y0, y1 = (int(v) for v in a.vung.split(":"))
    with tempfile.TemporaryDirectory() as d:
        pj = Path(d) / "p.json"
        pj.write_text(json.dumps({**json.loads(Path(a.props).read_text(encoding="utf-8")), "giay": g}), encoding="utf-8")
        subprocess.run([*active.remotion("render", a.bundle or "src/index.ts", "Khung-Giay", f"{d}/f"), "--sequence", "--image-format=jpeg", "--muted",
                        f"--props={pj}",  # file props được chỉ định, thay cho active.props_args
                        "--concurrency=4", "--log=error"], cwd=APP, check=True, stdin=subprocess.DEVNULL)
        ims = [Image.open(f).convert("RGB").crop((0, y0, 1080, y1)) for f in sorted(Path(f"{d}/f").glob("*.jpeg"), key=lambda q: int(q.stem.split("-")[-1]))]
        h = round((y1 - y0) * a.rong / 1080)
        S = Image.new("RGB", (min(a.cot, len(ims)) * (a.rong + 6), -(-len(ims) // a.cot) * (h + 6)), "#888")
        for i, im in enumerate(ims):
            im = im.resize((a.rong, h))
            ImageDraw.Draw(im).text((6, 4), f"{g[i]:.2f}", fill="#D00")
            S.paste(im, (i % a.cot * (a.rong + 6), i // a.cot * (h + 6)))
        S.save(a.out)


if __name__ == "__main__":
    main()

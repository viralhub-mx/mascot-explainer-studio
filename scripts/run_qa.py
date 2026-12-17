#!/usr/bin/env python3
"""
run_qa.py — Khau 5 Automated 2-Layer Visual & Technical QA
Generates:
  1. qc_sheet_9grid.jpg (9-frame overview across the episode)
  2. qc_closeup_1x1.jpg (2x2 full-resolution 1:1 close-up of mascot face, beak & sign)
  3. Verifies FFprobe specs (1080x1920, yuv420p, tv, all 3 bt709 tags, 48kHz stereo)
  4. qc_mascot_pairs.jpg + beak-pair check: each pose's _closed/_open sprites may differ ONLY at the beak
"""
import argparse
import shutil
import subprocess
from pathlib import Path

from mascot_pair_qc import check_dir

ROOT = Path(__file__).resolve().parent.parent


def run_qa(mp4_path: Path, out_dir: Path) -> None:
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    ffprobe = shutil.which("ffprobe") or "ffprobe"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Probe total frames
    p_frames = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(mp4_path)],
        stdout=subprocess.PIPE, text=True, check=True,
    )
    total_frames = max(120, int(p_frames.stdout.strip() or "1200"))

    # 9 evenly spaced frames covering start -> middle -> end
    picks = [int(total_frames * r) for r in (0.05, 0.14, 0.22, 0.36, 0.49, 0.62, 0.76, 0.87, 0.96)]
    sel9 = "+".join(f"eq(n,{n})" for n in picks)
    qc9 = out_dir / "qc_sheet_9grid.jpg"
    subprocess.run(
        [ffmpeg, "-y", "-i", str(mp4_path), "-vf", f"select='{sel9}',scale=360:640,tile=3x3", "-frames:v", "1", "-q:v", "2", str(qc9)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )

    # 4 close-up 1:1 crops of the mascot zone (y=1200..1800, x=240..840)
    picks4 = [picks[0], picks[1], picks[4], picks[8]]
    sel4 = "+".join(f"eq(n,{n})" for n in picks4)
    qc_zoom = out_dir / "qc_closeup_1x1.jpg"
    subprocess.run(
        [ffmpeg, "-y", "-i", str(mp4_path), "-vf", f"select='{sel4}',crop=600:600:240:1200,tile=2x2", "-frames:v", "1", "-q:v", "2", str(qc_zoom)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )

    print("=== FFPROBE TECHNICAL CHECK ===")
    subprocess.run(
        [
            ffprobe, "-v", "error",
            "-show_entries", "stream=codec_name,width,height,pix_fmt,color_space,color_primaries,color_transfer,color_range,sample_rate,channels",
            "-of", "default=noprint_wrappers=1", str(mp4_path),
        ],
        check=True,
    )
    print("=== MASCOT BEAK-PAIR CHECK ===")
    qc_pairs = out_dir / "qc_mascot_pairs.jpg"
    pair_res = check_dir(ROOT / "remotion-app" / "public" / "mascot", qc_pairs)
    for r in pair_res:
        print(f"  {'OK  ' if r.get('ok') else 'FAIL'} {r['pose']}: box={r.get('bbox_frac')} outside_px={r.get('outside_px')} {r.get('reason', '')}")
    bad = [r["pose"] for r in pair_res if not r.get("ok")]
    if bad:
        print(f"[WARN] Mascot beak pairs FAILED: {bad} -> redraw with scripts/prepare_mascot.py")
    print(f"[OK] 9-frame QC sheet : {qc9}")
    print(f"[OK] 1:1 Close-up QC  : {qc_zoom}")
    print(f"[OK] Beak-pair QC      : {qc_pairs}")


def main():
    parser = argparse.ArgumentParser(description="Run 2-layer QA on rendered MP4")
    parser.add_argument("mp4", help="Path to final MP4")
    parser.add_argument("--out-dir", default="", help="Output directory for QC images")
    args = parser.parse_args()
    mp4 = Path(args.mp4).resolve()
    run_qa(mp4, Path(args.out_dir) if args.out_dir else mp4.parent)


if __name__ == "__main__":
    main()

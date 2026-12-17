#!/usr/bin/env python3
"""
build_episode.py — one command from an APPROVED episode.json (schema v2) to a gated FINAL video.

  1. stage episode.json -> remotion-app/src/active_episode/
  2. voice: VieNeu x3 takes/sentence + faster-whisper pick + word timings      (build_audio.py)
  3. compose: anchors -> scene.json; GATE: anchors exist, VS rule, length 45-55 s (compose_scene.py)
  4. images: render slots as-built, separate vision AI checks each one; GATE      (image_check.py)
  5. render Remotion "Mascot-Explainer" -> raw.mp4
  6. mix BGM at 20 % (-14 dB under voice, no ducking), loudnorm -14.5 LUFS, bt709 -> _work/<id>-candidate.mp4
  7. QA gates (run_qa.py): G2-G10 block, G1 coverage warns. All blocking pass -> outputs/<id>/<id>-FINAL.mp4, else BLOCKED.

  0. GATE: episodes/<id>/script_review.json says QUA for this exact script (script_review.py; internal samples warn)
  (7. now also G9 numbers on screen, G10 picture says the sentence, G2b phone-size text — qa_extra.py)

Exit codes: 0 FINAL written · 2 compose/anchor error · 3 length outside 45-55 s · 4 image check failed · 1 QA gate failed
            · 6 script not reviewed (no QUA for this script)
Usage:
  python scripts/build_episode.py episodes/<id>/episode.json [--skip-tts] [--fresh-tts] [--redraw 2] [--qa-only]
"""
import argparse
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_audio import build_audio_pack  # noqa: E402
from run_qa import run_qa  # noqa: E402
from script_review import check as script_review_check  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def ensure_nr_key() -> None:
    """Put the 9router key into this process env WITHOUT printing it (needed by the image check)."""
    if os.environ.get("NR_KEY"):
        return
    db = Path.home() / ".9router" / "db" / "data.sqlite"
    if db.exists():
        row = sqlite3.connect(str(db)).execute("select key from apiKeys where name='Default Key' limit 1").fetchone()
        if row and row[0]:
            os.environ["NR_KEY"] = row[0]


def measure_mean_db(ffmpeg: str, audio_path: Path, limit_sec: float = 48.0) -> float:
    cmd = [ffmpeg, "-i", str(audio_path), "-t", str(limit_sec), "-af", "volumedetect", "-f", "null", "-"]
    p = subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+)\s*dB", p.stderr)
    return float(m.group(1)) if m else -18.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--skip-tts", action="store_true", help="reuse voice/timings already in active_episode (same script only)")
    ap.add_argument("--fresh-tts", action="store_true", help="re-roll every take (ignore take cache)")
    ap.add_argument("--redraw", type=int, default=0, help="let image_check redraw failed images up to N rounds")
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--qa-only", action="store_true",
                    help="re-run the QA gates on the existing _work/<id>-candidate.mp4 (same active episode) and promote it if all pass")
    a = ap.parse_args()

    ep_path = Path(a.episode_json).resolve()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    ep_id = ep["id"]
    if ep.get("schema") != 2:
        sys.exit("[STOP] episode.json is not schema 2 — see docs/QUY_TRINH_CHUAN.md")
    active_src = ROOT / "remotion-app" / "src" / "active_episode"
    active_pub = ROOT / "remotion-app" / "public" / "active_episode"
    out_dir = ROOT / "outputs" / ep_id
    work_dir = out_dir / "_work"
    for d in (active_src, active_pub, work_dir):
        d.mkdir(parents=True, exist_ok=True)
    final_mp4 = out_dir / f"{ep_id}-FINAL.mp4"
    cand = work_dir / f"{ep_id}-candidate.mp4"
    if a.qa_only:
        scene = json.loads((active_src / "scene.json").read_text(encoding="utf-8"))
        if scene["id"] != ep_id or not cand.exists():
            sys.exit("[STOP] --qa-only needs this episode's candidate and scene.json in active_episode")
        ensure_nr_key()  # G10 asks a vision model
        report = run_qa(cand, out_dir, ep_id)
        if not report["passed"]:
            print(f"\n[BLOCKED] QA gates failed — FINAL not written. Candidate: {cand}")
            sys.exit(1)
        shutil.copy2(cand, final_mp4)
        print(f"\n[DONE] gates passed -> {final_mp4}")
        return
    ok, msg = script_review_check(ep_path)  # 0. script reviewed by someone else, for THIS script text
    print(("[SCRIPT-REVIEW] " if ok else "[STOP] script review: ") + msg)
    if not ok:
        sys.exit(6)
    if final_mp4.exists():  # never leave an old FINAL next to a new, possibly blocked build
        final_mp4.rename(out_dir / f"{ep_id}-FINAL.prev.mp4")

    # 1-2
    shutil.copy2(ep_path, active_src / "episode.json")
    if not a.skip_tts:
        build_audio_pack(ep_path, active_src, active_pub, work_dir, fresh=a.fresh_tts)
    # 3
    r = subprocess.run([PY, str(ROOT / "scripts" / "compose_scene.py"), str(ep_path)])
    if r.returncode:
        sys.exit(r.returncode)
    # 4
    ensure_nr_key()
    cmd = [PY, str(ROOT / "scripts" / "image_check.py"), str(ep_path)] + (["--redraw", str(a.redraw)] if a.redraw else [])
    if subprocess.run(cmd).returncode:
        print("[STOP] image check failed — see outputs/<id>/qc/image_check.json and qc_image_slots.jpg")
        sys.exit(4)
    # 5
    raw_mp4 = work_dir / f"{ep_id}_raw.mp4"
    npx = "npx.cmd" if "windows" in platform.system().lower() else "npx"
    env = os.environ.copy()
    env.pop("NR_KEY", None)
    env["TEMP"] = env["TMP"] = str(work_dir)
    print("[RENDER] Mascot-Explainer ...")
    subprocess.run([npx, "remotion", "render", "src/index.ts", "Mascot-Explainer", str(raw_mp4), "--codec=h264",
                    f"--concurrency={a.concurrency}", "--log=error"], cwd=str(ROOT / "remotion-app"), env=env, check=True)
    # 6
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    bgm_mp3 = ROOT / "remotion-app" / "public" / ep.get("bgmFile", "bgm/bgm_pixabay_chill_piano.mp3")
    voice_db = measure_mean_db(ffmpeg, active_pub / "voice.mp3")
    bgm_db = measure_mean_db(ffmpeg, bgm_mp3)
    gain_db = (voice_db - 14.0) - bgm_db  # 20 % amplitude = -14 dB under the voice
    bgm_vol = round(10 ** (gain_db / 20.0), 4)
    print(f"[AUDIO] voice={voice_db:.1f}dB bgm={bgm_db:.1f}dB -> BGM gain {gain_db:.1f}dB (vol={bgm_vol})")
    subprocess.run([
        ffmpeg, "-y", "-i", str(raw_mp4), "-stream_loop", "-1", "-i", str(bgm_mp3),
        "-filter_complex",
        f"[1:a]lowpass=f=2800,equalizer=f=1800:t=q:w=1.2:g=-3.5,volume={bgm_vol}[bgm];"
        f"[0:a][bgm]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14.5:TP=-2.0:LRA=7[aout]",
        "-map", "0:v:0", "-map", "[aout]",
        # Remotion tags its raw render sRGB; setparams makes the MP4 colr atom say bt709 too
        "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-color_range", "tv", "-crf", "18", "-preset", "fast",
        "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(cand),
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    # 7
    report = run_qa(cand, out_dir, ep_id)
    if not report["passed"]:
        print(f"\n[BLOCKED] QA gates failed — FINAL not written. Candidate for inspection only: {cand}")
        sys.exit(1)
    shutil.copy2(cand, final_mp4)
    print(f"\n[DONE] gates passed -> {final_mp4}\n       next: independent checker grades it with docs/RUBRIC_CHECKER.md")


if __name__ == "__main__":
    main()

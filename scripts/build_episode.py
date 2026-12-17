#!/usr/bin/env python3
"""
build_episode.py — 1-Command End-to-End Video Builder
Pipeline:
  1. Copies episode.json into remotion-app/src/active_episode/
  2. Builds VieNeu-TTS voiceover + timings.json + Rhubarb Lip Sync + librosa beats
  3. Renders Remotion composition (Mascot-Explainer) with voice + SFX
  4. Measures exact voice RMS & BGM RMS, mixes steady warm 20% BGM (-14 dB below voice,
     lowpass=2800Hz, -3.5dB @ 1800Hz, NO ducking), locks all 3 bt709 tags & -14.5 LUFS
  5. Runs 2-layer QA (9-frame grid + 1:1 face close-up + FFprobe check)

Usage:
  python scripts/build_episode.py episodes/ep01_ecom_4_pillars/episode.json [--skip-tts]
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path

from build_audio import build_audio_pack
from run_qa import run_qa

ROOT = Path(__file__).resolve().parent.parent


def measure_mean_db(ffmpeg: str, audio_path: Path, limit_sec: float = 48.0) -> float:
    cmd = [ffmpeg, "-i", str(audio_path), "-t", str(limit_sec), "-af", "volumedetect", "-f", "null", "-"]
    p = subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+)\s*dB", p.stderr)
    return float(m.group(1)) if m else -18.0


def main():
    parser = argparse.ArgumentParser(description="1-Command Mascot Explainer Episode Builder")
    parser.add_argument("episode_json", help="Path to episode.json")
    parser.add_argument("--skip-tts", action="store_true", help="Reuse existing voice/timings/lipsync in active_episode")
    parser.add_argument("--concurrency", type=int, default=2, help="Remotion render concurrency (default: 2)")
    args = parser.parse_args()

    ep_path = Path(args.episode_json).resolve()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    ep_id = ep["id"]

    active_src = ROOT / "remotion-app" / "src" / "active_episode"
    active_pub = ROOT / "remotion-app" / "public" / "active_episode"
    out_dir = ROOT / "outputs" / ep_id
    work_dir = out_dir / "_work"
    active_src.mkdir(parents=True, exist_ok=True)
    active_pub.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1. Stage episode.json
    shutil.copy2(ep_path, active_src / "episode.json")

    # 2. Build Audio + Rhubarb Lip Sync + Librosa Beats
    if not args.skip_tts:
        build_audio_pack(ep_path, active_src, active_pub, work_dir)
    else:
        print("[INFO] --skip-tts enabled, reusing existing active_episode audio & lipsync.")

    # 3. Render Remotion MP4 (voice + SFX, steady 20% BGM mixed cleanly in step 4)
    raw_mp4 = work_dir / f"{ep_id}_raw.mp4"
    npx_cmd = "npx.cmd" if "windows" in platform.system().lower() else "npx"
    env = os.environ.copy()
    env["TEMP"] = str(work_dir)
    env["TMP"] = str(work_dir)

    print("[RENDER] Rendering Remotion composition Mascot-Explainer...")
    subprocess.run(
        [npx_cmd, "remotion", "render", "src/index.ts", "Mascot-Explainer", str(raw_mp4), "--codec=h264", f"--concurrency={args.concurrency}"],
        cwd=str(ROOT / "remotion-app"),
        env=env,
        check=True,
    )

    # 4. Exact 20% Steady Warm BGM (-14 dB below voice RMS, NO ducking) + bt709 + -14.5 LUFS
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    voice_mp3 = active_pub / "voice.mp3"
    bgm_rel = ep.get("bgmFile", "bgm/bgm_pixabay_chill_piano.mp3")
    bgm_mp3 = ROOT / "remotion-app" / "public" / bgm_rel

    voice_db = measure_mean_db(ffmpeg, voice_mp3)
    bgm_db = measure_mean_db(ffmpeg, bgm_mp3)
    # 20% linear amplitude = -14.0 dB below voice
    target_bgm_db = voice_db - 14.0
    gain_db = target_bgm_db - bgm_db
    bgm_vol = round(10 ** (gain_db / 20.0), 4)
    print(f"[AUDIO] Voice={voice_db:.1f}dB | Raw BGM={bgm_db:.1f}dB -> Steady 20% BGM gain={gain_db:.1f}dB (vol={bgm_vol})")

    final_mp4 = out_dir / f"{ep_id}-FINAL.mp4"
    subprocess.run(
        [
            ffmpeg, "-y",
            "-i", str(raw_mp4),
            "-stream_loop", "-1", "-i", str(bgm_mp3),
            "-filter_complex",
            f"[1:a]lowpass=f=2800,equalizer=f=1800:t=q:w=1.2:g=-3.5,volume={bgm_vol}[bgm];"
            f"[0:a][bgm]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14.5:TP=-2.0:LRA=7[aout]",
            "-map", "0:v:0", "-map", "[aout]",
            # Remotion tags its raw render as sRGB (iec61966-2-1); without setparams the MP4 'colr'
            # atom keeps that transfer even though the H.264 VUI says bt709.
            "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-crf", "18", "-preset", "fast",
            "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
            str(final_mp4),
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )

    # 5. Run 2-Layer QA
    run_qa(final_mp4, out_dir)
    print(f"\n[DONE] Final mastered video ready: {final_mp4}")


if __name__ == "__main__":
    main()

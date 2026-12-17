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


class Timer:
    """Wall time of every stage -> outputs/<id>/_work/timing.json + a summary table at the end of the build."""

    def __init__(self, path: Path):
        import time
        self.time, self.path, self.rows, self.t0 = time.time, path, [], time.time()

    def __call__(self, name: str):
        timer = self

        class _S:
            def __enter__(s):
                s.a = timer.time()

            def __exit__(s, *exc):
                timer.add(name, timer.time() - s.a)
        return _S()

    def add(self, name: str, sec: float, note: str = ""):
        self.rows.append({"stage": name, "sec": round(sec, 1), **({"note": note} if note else {})})
        self.save()

    def save(self):
        import datetime
        self.path.write_text(json.dumps({"date": datetime.datetime.now().isoformat(timespec="seconds"),
                                         "total_sec": round(self.time() - self.t0, 1), "stages": self.rows},
                                        ensure_ascii=False, indent=2), encoding="utf-8")

    def table(self):
        self.save()
        print("\n=== THỜI GIAN TỪNG KHÂU (" + str(self.path) + ") ===")
        for r in self.rows:
            print(f"  {r['stage']:<34} {r['sec']:7.1f} s  {r.get('note', '')}")
        print(f"  {'TỔNG (wall)':<34} {self.time() - self.t0:7.1f} s")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--skip-tts", action="store_true", help="reuse voice/timings already in active_episode (same script only)")
    ap.add_argument("--fresh-tts", action="store_true", help="re-roll every take (ignore take cache)")
    ap.add_argument("--redraw", type=int, default=0, help="let image_check redraw failed images up to N rounds")
    ap.add_argument("--concurrency", type=int, default=6, help="Remotion render threads (M4: 6 measured fastest)")
    ap.add_argument("--no-cache", action="store_true", help="ignore every content cache (voice takes, ASR, image check, G10)")
    ap.add_argument("--qa-only", action="store_true",
                    help="re-run the QA gates on the existing _work/<id>-candidate.mp4 (same active episode) and promote it if all pass")
    a = ap.parse_args()
    if a.no_cache:
        os.environ["VH_NO_CACHE"] = "1"  # inherited by every sub-step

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
    T = Timer(work_dir / "timing.json")
    cand = work_dir / f"{ep_id}-candidate.mp4"
    if a.qa_only:
        scene = json.loads((active_src / "scene.json").read_text(encoding="utf-8"))
        if scene["id"] != ep_id or not cand.exists():
            sys.exit("[STOP] --qa-only needs this episode's candidate and scene.json in active_episode")
        ensure_nr_key()  # G10 asks a vision model
        with T("7 cổng QA (--qa-only)"):
            report = run_qa(cand, out_dir, ep_id)
        T.table()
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

    # 1-2  voice (main thread)  ||  missing images drawn + early slot-aspect check (side thread)
    import threading
    import time as _time
    from gen_image import iter_images
    from slots import precheck
    shutil.copy2(ep_path, active_src / "episode.json")
    ensure_nr_key()
    side = {"errors": [], "img_sec": 0.0, "pre_sec": 0.0}

    def side_job():
        t0 = _time.time()
        missing = [sp["src"] for _, sp in iter_images(ep) if not (ROOT / "remotion-app" / "public" / sp["src"]).exists()]
        if missing:
            print(f"[IMG] drawing {len(missing)} missing image(s) while the voice is built: {missing}")
            subprocess.run([PY, str(ROOT / "scripts" / "gen_image.py"), str(ep_path), "--missing"], check=False)
        side["img_sec"] = _time.time() - t0
        t1 = _time.time()
        try:
            side["errors"] = precheck(ep_path)
        except Exception as e:  # a compose error shows again (with detail) in step 3
            side["errors"] = [] if "Compose" in type(e).__name__ else [f"precheck crashed: {e}"]
        side["pre_sec"] = _time.time() - t1
        for e in side["errors"]:
            print(f"[ASPECT] {e}", flush=True)
    th = threading.Thread(target=side_job)
    th.start()
    if not a.skip_tts:
        with T("2 giọng (TTS + chép lời, chọn bản)"):
            build_audio_pack(ep_path, active_src, active_pub, work_dir, fresh=a.fresh_tts or a.no_cache)
    t_wait = _time.time()
    th.join()
    T.add("1b ảnh thiếu (song song với giọng)", side["img_sec"])
    T.add("1c kiểm tỉ lệ ô sớm (song song)", side["pre_sec"], f"chờ thêm {_time.time() - t_wait:.1f} s sau giọng")
    if side["errors"]:
        print("[STOP] declared image-slot aspect does not fit the layout — fix \"aspect\" in episode.json (voice is cached, "
              "the rerun skips it):\n  " + "\n  ".join(side["errors"]))
        T.table()
        sys.exit(2)
    # 3
    with T("3 ghép cảnh (compose)"):
        r = subprocess.run([PY, str(ROOT / "scripts" / "compose_scene.py"), str(ep_path)])
    if r.returncode:
        sys.exit(r.returncode)
    # 4
    cmd = [PY, str(ROOT / "scripts" / "image_check.py"), str(ep_path)] + (["--redraw", str(a.redraw)] if a.redraw else [])
    with T("4 kiểm ảnh trong ô (AI, song song)"):
        rc = subprocess.run(cmd).returncode
    if rc:
        print("[STOP] image check failed — see outputs/<id>/qc/image_check.json and qc_image_slots.jpg")
        T.table()
        sys.exit(4)
    # 5
    raw_mp4 = work_dir / f"{ep_id}_raw.mp4"
    npx = "npx.cmd" if "windows" in platform.system().lower() else "npx"
    env = os.environ.copy()
    env.pop("NR_KEY", None)
    env["TEMP"] = env["TMP"] = str(work_dir)
    print("[RENDER] Mascot-Explainer ...")
    t_r = _time.time()
    subprocess.run([npx, "remotion", "render", "src/index.ts", "Mascot-Explainer", str(raw_mp4), "--codec=h264",
                    f"--concurrency={a.concurrency}", "--log=error"], cwd=str(ROOT / "remotion-app"), env=env, check=True)
    T.add("5 render Remotion", _time.time() - t_r, f"concurrency {a.concurrency}")
    # 6
    t_m = _time.time()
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
    T.add("6 trộn nhạc + chuẩn màu", _time.time() - t_m)
    # 7
    with T("7 cổng QA G1–G11"):
        report = run_qa(cand, out_dir, ep_id)
    for k, v in report.get("timing", {}).items():
        T.add(f"   · {k}", v)
    T.table()
    if not report["passed"]:
        print(f"\n[BLOCKED] QA gates failed — FINAL not written. Candidate for inspection only: {cand}")
        sys.exit(1)
    shutil.copy2(cand, final_mp4)
    print(f"\n[DONE] gates passed -> {final_mp4}\n       next: independent checker grades it with docs/RUBRIC_CHECKER.md")


if __name__ == "__main__":
    main()

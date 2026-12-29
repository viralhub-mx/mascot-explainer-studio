#!/usr/bin/env python3
"""
build_episode.py — one command from an APPROVED episode.json (schema v2) to a gated FINAL video.

  1. stage episode.json -> remotion-app/src/active_episode/
  2. voice: Quoc Thinh (ElevenLabs) whole script, or VieNeu takes; Whisper word timings (Hải Đăng: + word check)  (build_audio.py)
  3. compose: anchors -> scene.json; GATE: anchors exist, VS rule, length under 120 s (compose_scene.py; 45-60 s preferred)
  4. images: render slots as-built, separate vision AI checks each one; GATE      (image_check.py)
  5. render Remotion "Mascot-Explainer" -> raw.mp4
  6. mix BGM at 20 % (-14 dB under voice), voice alone at -14.5 LUFS, bt709 -> _work/<id>-candidate.mp4
  7. QA gates (run_qa.py): G2-G10 block, G1 coverage warns. All blocking pass -> outputs/<id>/<id>-FINAL.mp4, else BLOCKED.

  0. GATE: episodes/<id>/script_review.json says QUA for this exact script (script_review.py; internal samples warn)
  (7. now also G9 numbers on screen, G10 picture says the sentence, G2b phone-size text — qa_extra.py)

Exit codes: 0 FINAL written · 2 compose/anchor error · 3 length from 120 s on (always) or under 45 s (VH_STRICT_RULES=1) · 4 image check failed · 1 QA gate failed
            · 6 script not reviewed (no QUA for this script)
  v3.8: --stills (soát ảnh tĩnh: still per sentence + voice/music MP3 + grid, < 60 s) · --preview (half-size draft,
        no gates) · --audio-only (re-mix music on the raw render, gates) · mix = one constant gain, voice as the reference
Usage:
  python scripts/build_episode.py episodes/<id>/episode.json [--skip-tts] [--fresh-tts] [--redraw 2] [--qa-only]
         [--stills | --preview | --audio-only] [--no-cache]
"""
import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from bang_so import BS, ho_v6  # noqa: E402
import mau  # noqa: E402  bài mẫu chạy trên bản chép
import nhac  # noqa: E402  kho nhạc nền, đoạn nhạc của tập
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
import active  # noqa: E402  thư mục riêng của tập (chạy nhiều tập cùng lúc)
from build_audio import build_audio_pack  # noqa: E402
from doi_model import DungModel  # noqa: E402
from proc_slot import slot  # noqa: E402
from run_qa import run_qa  # noqa: E402
from script_review import check as script_review_check  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


HET_GIONG = 9  # mã thoát: giọng hoặc Whisper dừng (lỗi cả 2 lần, hoặc bản đọc hỏng: không có tiếng, thiếu cả câu, không căn được thời gian)


def het_giong(e: DungModel) -> int:
    print(f"[STOP] {e}. Báo Sếp.")
    return HET_GIONG


def ensure_nr_key() -> None:
    """Put the 9router key into this process env WITHOUT printing it (needed by the image check)."""
    if os.environ.get("NR_KEY"):
        return
    db = Path.home() / ".9router" / "db" / "data.sqlite"
    if db.exists():
        row = sqlite3.connect(str(db)).execute("select key from apiKeys where name='Default Key' limit 1").fetchone()
        if row and row[0]:
            os.environ["NR_KEY"] = row[0]


def measure_mean_db(ffmpeg: str, audio_path: Path, dur: float | None = None, af: str = "") -> float:
    """độ to trung bình (dB) của cả file; có dur: của đúng dur giây đầu, file ngắn hơn thì lặp lại như lúc trộn. af: bộ lọc chạy trước khi đo.
    Đo không được thì báo lỗi, không trả số đoán: số đoán làm nhạc sai mức mà không ai biết."""
    loc = ",".join([*([f"atrim=0:{dur:.3f}"] if dur else []), "aresample=48000,aformat=channel_layouts=stereo", *([af] if af else []), "volumedetect"])
    p = subprocess.run([ffmpeg, "-hide_banner", *(["-stream_loop", "-1"] if dur else []), "-i", str(audio_path), "-af", loc, "-f", "null", "-"],
                       stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+)\s*dB", p.stderr)
    if p.returncode or not m:
        raise RuntimeError(f"không đo được độ to của {audio_path}: {p.stderr.strip()[-300:]}")
    return float(m.group(1))


BGM_CHAIN = "lowpass=f=2800,equalizer=f=1800:t=q:w=1.2:g=-3.5"  # Sếp: lowpass 2800 Hz, -3.5 dB @ 1800 Hz
LIMIT = "aresample=192000,alimiter=limit=0.75:level=false:attack=2:release=60:latency=1,aresample=48000"  # chặn đỉnh ở −2,5 dB (đo ở 192 kHz để bắt đỉnh thật), chừa chỗ cho AAC


def bgm_level_curve(ffmpeg: str, bgm_mp3: Path, dur: float) -> str:
    """'Nhạc đều 20 %' over the WHOLE video: a track may swell by itself by several dB,
    which made the end scene ~2.5 dB louder than the quiet gaps mid-video. A slow gain curve (3 s RMS
    windows, smoothed over ~6 s, capped +-6 dB) flattens only that drift; phrasing inside a few seconds stays.
    Not ducking: the curve depends on the music alone, never on the voice. Returns an ffmpeg volume expression."""
    import numpy as np
    sr = 8000
    a = np.frombuffer(subprocess.run([ffmpeg, "-v", "error", "-t", f"{dur + 4:.2f}", "-stream_loop", "-1", "-i", str(bgm_mp3),
                                      "-af", BGM_CHAIN, "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1"],
                                     stdout=subprocess.PIPE, check=True).stdout, np.float32).astype(np.float64)
    ts = np.arange(0.0, dur + 2.0, 2.0)
    lv = np.array([10 * np.log10(np.mean(a[max(0, int((t - 1.5) * sr)):int((t + 1.5) * sr)] ** 2) + 1e-12) for t in ts])
    sm = np.convolve(np.pad(lv, 1, mode="edge"), np.ones(3) / 3, mode="valid")  # ~6 s smoothing
    target = 10 * np.log10(np.mean(a[: int(dur * sr)] ** 2) + 1e-12)
    g = np.clip(target - sm, -6, 6)
    expr = f"{10 ** (g[-1] / 20):.4f}"
    for k in range(len(ts) - 2, -1, -1):  # piecewise linear in dB, built from the end
        g0, g1 = 10 ** (g[k] / 20), 10 ** (g[k + 1] / 20)
        expr = f"if(lt(t,{ts[k + 1]:.1f}),{g0:.4f}+({g1:.4f}-{g0:.4f})*(t-{ts[k]:.1f})/2,{expr})"
    return f"volume='{expr}':eval=frame"


def bgm_volume(ffmpeg: str, ep: dict, voice_mp3: Path, dur: float | None = None) -> tuple[Path, float]:
    """steady BGM at 20 % = video.nhac_db_duoi_giong (bang_so.json) under the voice RMS, no ducking.
    Đo nhạc trên đúng dur giây dùng trong video (bỏ trống: dài bằng giọng), kể cả đoạn lặp lại, sau cùng bộ lọc và đường san mức lúc trộn; đo giọng
    trên cả bài. Trước 23/12/2026 chỉ đo 48 giây đầu file gốc: bài mở đầu nhỏ rồi to dần bị trộn to hơn luật tới 4,4 dB."""
    if dur is None:
        from build_audio import get_duration
        dur = get_duration(ffmpeg, voice_mp3)
    bgm_mp3 = nhac.cat(ffmpeg, ep, dur)  # đúng đoạn nhạc của tập, bắt đầu từ giây 0: mọi chỗ sau đó dùng file trả về này
    voice_db = measure_mean_db(ffmpeg, voice_mp3)
    bgm_db = measure_mean_db(ffmpeg, bgm_mp3, dur, f"{BGM_CHAIN},{bgm_level_curve(ffmpeg, bgm_mp3, dur)}")
    gain_db = voice_db + BS["video"]["nhac_db_duoi_giong"] - bgm_db
    vol = round(10 ** (gain_db / 20.0), 4)
    print(f"[AUDIO] voice={voice_db:.1f}dB bgm={bgm_db:.1f}dB -> BGM gain {gain_db:.1f}dB (vol={vol})")
    return bgm_mp3, vol


def lufs(ffmpeg: str, audio: Path, af: str = "") -> float:
    p = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", str(audio), "-vn", "-af", ",".join([*([af] if af else []), "ebur128"]), "-f", "null", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", p.stderr)
    if p.returncode or not m:
        raise RuntimeError(f"không đo được LUFS của {audio}: {p.stderr.strip()[-300:]}")
    return float(m[-1])


def muc_giong(ffmpeg: str, voice_mp3: Path, dich: float = BS["video"]["do_to_lufs"]) -> str:
    """Giọng là mốc (Sếp chốt 24/12/2026): MỘT hệ số cố định cho cả bản trộn, tính để RIÊNG GIỌNG đạt `dich` LUFS sau khi chặn đỉnh. Trước đây
    chuẩn độ to trên cả bản trộn nên nhạc và tiếng động kéo giọng nhỏ xuống. Hệ số cố định nên không bơm nhạc to lên ở cảnh cuối."""
    g = dich - lufs(ffmpeg, voice_mp3)
    for _ in range(3):  # bù dần phần bộ chặn đỉnh lấy mất
        thieu = dich - lufs(ffmpeg, voice_mp3, f"volume={g:.2f}dB,{LIMIT}")
        if abs(thieu) <= 0.1:
            break
        g += thieu
    return f"volume={g:.2f}dB,{LIMIT}"


def loc_nhac(ffmpeg: str, ep: dict, voice_mp3: Path, dur: float, cut: list = ()) -> tuple[Path, str]:
    """(file đoạn nhạc của tập, toàn bộ bộ lọc nhạc) — MỌI đường trộn và cổng qa_nhac dùng chung hàm này. Nhạc đều 20 % giọng suốt bài, KHÔNG tự hạ
    khi có giọng. cut: các chỗ lặng [đầu, cuối] theo giây của video (nhát búa)"""
    dau, lang = nhac.lang(cut)
    dai = round(dur - dau, 3)
    bgm_mp3, vol = bgm_volume(ffmpeg, ep, voice_mp3, dai)
    nho = float(BS["nhac"]["nho_dan_giay"])
    return bgm_mp3, ",".join([f"atrim=0:{dai}", "aresample=48000,aformat=channel_layouts=stereo", BGM_CHAIN, bgm_level_curve(ffmpeg, bgm_mp3, dai), f"volume={vol}",
                              *([lang] if lang else []), f"afade=t=out:st={max(0.0, dur - nho):.2f}:d={nho}"])


def bgm_graph(bgm_in: str, mix_in: str, chain: str) -> str:
    return f"{bgm_in}{chain}[bgm];{mix_in}aresample=48000,aformat=channel_layouts=stereo[mx];[mx][bgm]amix=inputs=2:duration=first:normalize=0"


def mix_video(ffmpeg: str, raw_mp4: Path, out: Path, ep: dict, voice_mp3: Path, preview: bool = False) -> None:
    scene = json.loads((active.src_dir() / "scene.json").read_text(encoding="utf-8"))
    if scene.get("buaDau"):  # khuôn v5 có búa mở màn: cùng bản trộn với khuôn v6
        import dung_v6
        import khuon
        dung_v6.tron(ffmpeg, raw_mp4, out, ep, voice_mp3, khuon.mix_bua(scene))
        return
    dur = float(scene["durationSec"])
    bgm_mp3, chain = loc_nhac(ffmpeg, ep, voice_mp3, dur)
    inputs = ["-i", str(raw_mp4), "-i", str(bgm_mp3)]
    pre, ln = bgm_graph("[1:a]", "[0:a]", chain), muc_giong(ffmpeg, voice_mp3)
    vcodec = (["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-preset", "veryfast"] if preview else [
        # Remotion tags its raw render sRGB; setparams makes the MP4 colr atom say bt709 too
        "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-color_range", "tv", "-crf", "18", "-preset", "fast",
        "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0"])
    subprocess.run([ffmpeg, "-y", *inputs, "-filter_complex", f"{pre},{ln}[aout]", "-map", "0:v:0", "-map", "[aout]", *vcodec,
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)


def raw_signature(active_src: Path, active_pub: Path) -> str:
    """what a raw render depends on: scene, voice, lipsync, renderer files and every image file it shows"""
    import vh_cache
    from slots import renderer_sig
    scene = json.loads((active_src / "scene.json").read_text(encoding="utf-8"))
    imgs = sorted({m.group(1) for m in re.finditer(r'"src":\s*"([^"]+)"', json.dumps(scene))})
    pub = ROOT / "remotion-app" / "public"
    return vh_cache.key("raw-v1", renderer_sig(), active_src / "scene.json", active_src / "lipsync.json",
                        active_pub / "voice.mp3", *[pub / i for i in imgs if (pub / i).exists()])


def render_stills(env: dict, active_src: Path, active_pub: Path, out_dir: Path, ep: dict, T) -> None:
    """Soát ảnh tĩnh (not an approval gate): one still per sentence (middle of the sentence) + voice-with-music MP3 + one grid.
    Sentences whose picture changed since the last --stills run are marked ĐỔI (per-sentence content hash)."""
    import time as _t
    import vh_cache
    from PIL import Image, ImageDraw, ImageFont
    from slots import layout_sig, renderer_sig
    rev = out_dir / "_review"
    rev.mkdir(parents=True, exist_ok=True)
    scene = json.loads((active_src / "scene.json").read_text(encoding="utf-8"))
    rs = renderer_sig()
    pub = ROOT / "remotion-app" / "public"
    sigs = []
    for b in scene["beats"]:
        imgs = sorted({m.group(1) for m in re.finditer(r'"src":\s*"([^"]+)"', json.dumps(b["cards"]))})
        sigs.append(vh_cache.key("still-v1", layout_sig(b, rs), b["caption"]["text"], b["caption"]["pose"],
                                 *[pub / i for i in imgs if (pub / i).exists()]))
    man = rev / "stills.json"
    old = json.loads(man.read_text(encoding="utf-8")).get("sigs", []) if man.exists() else []
    changed = [i for i, sg in enumerate(sigs) if i >= len(old) or old[i] != sg]
    t0 = _t.time()
    seq = rev / "_frames"
    subprocess.run([*active.remotion("render", "src/index.ts", "Review-Stills", seq), "--sequence", "--image-format=jpeg",
                    "--jpeg-quality=88", "--concurrency=6", "--log=error", *active.props_args()], cwd=str(ROOT / "remotion-app"),
                   env=env, check=True)
    files = sorted([*seq.glob("*.jpg"), *seq.glob("*.jpeg")])
    for i, f in enumerate(files):
        f.replace(rev / f"still_{i + 1:02d}.jpg")
    T.add("B2 ảnh tĩnh từng câu (render)", _t.time() - t0, f"{len(files)} câu, {len(changed)} đổi")
    t1 = _t.time()
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    dur = float(scene["durationSec"])
    import khuon
    bgm_mp3, chain = loc_nhac(ffmpeg, ep, active_pub / "voice.mp3", dur, khuon.cat_nhac(scene))
    inputs = ["-i", str(active_pub / "voice.mp3"), "-i", str(bgm_mp3)]
    pre, ln = bgm_graph("[1:a]", "[0:a]", chain), muc_giong(ffmpeg, active_pub / "voice.mp3")
    subprocess.run([ffmpeg, "-y", *inputs, "-filter_complex", f"{pre},{ln}[a]", "-map", "[a]", "-ar", "48000", "-b:a", "192k",
                    str(rev / "voice_mix.mp3")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    T.add("B2 MP3 giọng + nhạc", _t.time() - t1)
    # grid: 5 columns, 270 px wide tiles, label "câu N · giây" (+ ĐỔI in accent)
    tw, th, cols = 270, 480, 5
    rows = (len(files) + cols - 1) // cols
    grid = Image.new("RGB", (cols * tw, rows * (th + 34)), (255, 255, 255))
    d = ImageDraw.Draw(grid)
    try:
        fnt = ImageFont.truetype(str(pub / "fonts" / "BeVietnamPro-Bold.ttf"), 20)
    except OSError:
        fnt = None
    for i in range(len(files)):
        im = Image.open(rev / f"still_{i + 1:02d}.jpg").resize((tw, th))
        x, y = (i % cols) * tw, (i // cols) * (th + 34)
        grid.paste(im, (x, y + 34))
        b = scene["beats"][i]
        mid = (b["caption"]["start"] + b["caption"]["end"]) / 2
        d.text((x + 6, y + 6), f"câu {i + 1} · {mid:.1f}s" + ("  ĐỔI" if i in changed else ""), font=fnt,
               fill=(204, 107, 73) if i in changed else (31, 31, 31))
        if i in changed:
            d.rectangle([x + 1, y + 34, x + tw - 2, y + 34 + th - 1], outline=(204, 107, 73), width=4)
    grid.save(rev / "stills_grid.jpg", quality=88)
    man.write_text(json.dumps({"sigs": sigs, "changed": [i + 1 for i in changed]}, indent=1), encoding="utf-8")
    print(f"[STILLS] {len(files)} stills -> {rev} · changed sentences: {[i + 1 for i in changed] or 'none'}\n"
          f"         grid: {rev / 'stills_grid.jpg'} · voice+music: {rev / 'voice_mix.mp3'}")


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


def cong_truot(report: dict) -> list[str]:
    return [k for k, v in report.get("gates", {}).items() if isinstance(v, dict) and v.get("pass") is False and v.get("blocking", True)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--skip-tts", action="store_true", help="reuse voice/timings already in active_episode (same script only)")
    ap.add_argument("--fresh-tts", action="store_true", help="đọc giọng mới hoàn toàn, thử lại từ giọng chính (tốn thêm credit ElevenLabs)")
    ap.add_argument("--redraw", type=int, default=0, help="let image_check redraw failed images up to N rounds")
    ap.add_argument("--concurrency", type=int, default=6, help="Remotion render threads (M4: 6 measured fastest)")
    ap.add_argument("--no-cache", action="store_true", help="ignore every content cache (voice takes, ASR, image check, G10); giọng đọc mới nên tốn thêm credit ElevenLabs")
    ap.add_argument("--preview", action="store_true",
                    help="fast draft: half-size render, no image check / gates -> _work/<id>-PREVIEW.mp4 (never FINAL)")
    ap.add_argument("--audio-only", action="store_true",
                    help="re-mix music onto the existing raw render (must match the current scene/voice/images), then gates")
    ap.add_argument("--stills", action="store_true",
                    help="soát ảnh tĩnh: still per sentence + voice-with-music MP3 + grid -> outputs/<id>/_review/ (no video)")
    ap.add_argument("--qa-only", action="store_true",
                    help="re-run the QA gates on the existing _work/<id>-candidate.mp4 (same active episode) and promote it if all pass")
    ap.add_argument("--soat-khung", action="store_true", help="khuôn v6, cu_ga, cu_ke, the_ke: soát khung tĩnh trước, có lỗi hình thì dừng mã 10, chưa dựng cả bài (scripts/soat_khung.py)")
    ap.add_argument("--hop-cau", action="store_true", help="khuôn cu_ke, v6, the_ke: thêm lượt soát hình có đúng ý từng câu trên khung tĩnh, lạc thì dừng mã 10 (scripts/hop_cau.py)")
    ap.add_argument("--thu", action="store_true", help="khuôn v6: dựng để xem khi asset chưa đạt máy tự kiểm (không bao giờ ra FINAL)")
    a = ap.parse_args()
    if a.no_cache:
        os.environ["VH_NO_CACHE"] = "1"  # inherited by every sub-step

    ep_path = mau.ban_lam(a.episode_json)  # bài mẫu trong examples/ không bao giờ bị ghi ngược
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    ep_id = ep["id"]
    if ho_v6(ep):  # khuôn v6 (docs/KHUON_V6.md) và cu_ga (docs/KHUON_CU_GA.md): đường dựng riêng, khuôn cũ không đổi
        import dung_v6
        try:
            sys.exit(dung_v6.dung(ep_path, a))
        except DungModel as e:
            sys.exit(het_giong(e))
    try:
        nhac.tep(nhac.bai(nhac.chuan_bi(ep_path, ep)["bgmFile"]))  # chưa có giây bắt đầu thì máy chọn đoạn, ghi vào episode.json
    except nhac.LoiNhac as e:
        print(f"[NHẠC] DỪNG: {e}")
        sys.exit(2)
    if ep.get("schema") != 2:
        sys.exit("[STOP] episode.json is not schema 2 — see docs/QUY_TRINH_CHUAN.md")
    # thư mục RIÊNG của tập (scripts/active.py): outputs/<id>/_active + public/active/<id>/ — chạy 2–3 tập cùng lúc
    # không ghi đè nhau; mọi tiến trình con (compose, kiểm ảnh, cổng QA) kế thừa VH_ACTIVE_EP
    active.use(ep_id)
    active_src, active_pub = active.src_dir(ep_id), active.pub_dir(ep_id)
    out_dir = vh_paths.out_root() / ep_id
    work_dir = out_dir / "_work"
    for d in (active_src, active_pub, work_dir):
        d.mkdir(parents=True, exist_ok=True)
    if active.adopt_legacy(ep_id):
        print(f"[ACTIVE] chép dữ liệu tập {ep_id} từ thư mục chung cũ active_episode/ sang {active_src}")
    final_mp4 = out_dir / f"{ep_id}-FINAL.mp4"
    T = Timer(work_dir / "timing.json")
    cand = work_dir / f"{ep_id}-candidate.mp4"
    if a.qa_only:
        scene = json.loads((active_src / "scene.json").read_text(encoding="utf-8"))
        if scene["id"] != ep_id or not cand.exists():
            sys.exit("[STOP] --qa-only needs this episode's candidate and scene.json in active_episode")
        ensure_nr_key()  # G10 asks a vision model
        with slot("render"), T("7 cổng QA (--qa-only)"):
            report = run_qa(cand, out_dir, ep_id)
        T.table()
        if not report["passed"]:
            vh_paths.ghi_chu_truot(out_dir, ep_id, cand, cong_truot(report))
            print(f"\n[BLOCKED] QA gates failed — FINAL not written. Candidate: {cand}")
            sys.exit(1)
        shutil.copy2(cand, final_mp4); vh_paths.bo_ghi_chu(out_dir, ep_id)
        print(f"\n[DONE] gates passed -> {final_mp4}")
        return
    raw_mp4 = work_dir / f"{ep_id}_raw.mp4"
    raw_sig_file = work_dir / f"{ep_id}_raw.sig"
    if a.audio_only:
        import time as _t
        scene = json.loads((active_src / "scene.json").read_text(encoding="utf-8"))
        if scene["id"] != ep_id or not raw_mp4.exists() or not raw_sig_file.exists():
            sys.exit("[STOP] --audio-only needs this episode's raw render in _work/ (run a full build first)")
        if raw_sig_file.read_text().strip() != raw_signature(active_src, active_pub):
            sys.exit("[STOP] --audio-only: the raw render is older than the current scene/voice/images — run a full build")
        ensure_nr_key()
        t_m = _t.time()
        mix_video(shutil.which("ffmpeg") or "ffmpeg", raw_mp4, cand, ep, active_pub / "voice.mp3")
        T.add("6 trộn nhạc + chuẩn màu (--audio-only)", _t.time() - t_m)
        with slot("render"), T("7 cổng QA"):
            report = run_qa(cand, out_dir, ep_id)
        for k, v in report.get("timing", {}).items():
            T.add(f"   · {k}", v)
        T.table()
        if not report["passed"]:
            vh_paths.ghi_chu_truot(out_dir, ep_id, cand, cong_truot(report))
            print(f"\n[BLOCKED] QA gates failed — FINAL not written. Candidate: {cand}")
            sys.exit(1)
        shutil.copy2(cand, final_mp4); vh_paths.bo_ghi_chu(out_dir, ep_id)
        print(f"\n[DONE] gates passed -> {final_mp4}")
        return
    ok, msg = script_review_check(ep_path)  # 0. script reviewed by someone else, for THIS script text
    print(("[SCRIPT-REVIEW] " if ok else "[STOP] script review: ") + msg)
    if not ok:
        sys.exit(6)
    if final_mp4.exists() and not (a.preview or a.stills):  # never leave an old FINAL next to a new, possibly blocked build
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
        try:  # real pictures first (library -> Pixabay/Pexels -> official web / Wikimedia); the rest falls to the AI drawing below
            from pixabay_media import resolve as pixabay_resolve
            side["loi_nhin"] = pixabay_resolve(ep_path)["loi_nhin"]
        except Exception as e:
            print(f"[PHOTO] skipped: {type(e).__name__}: {e}")
        side["px_sec"] = _time.time() - t0
        if side.get("loi_nhin"):  # máy nhìn hỏng: chưa biết có ảnh thật hợp hay không, đừng trả tiền vẽ ảnh AI
            return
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
            try:
                build_audio_pack(ep_path, active_src, active_pub, work_dir, fresh=a.fresh_tts or a.no_cache)
            except DungModel as e:
                th.join()
                sys.exit(het_giong(e))
    t_wait = _time.time()
    th.join()
    T.add("1a ảnh thật kho/Pixabay/Pexels/web (song song)", side.get("px_sec", 0.0))
    T.add("1b ảnh thiếu (song song với giọng)", side["img_sec"])
    T.add("1c kiểm tỉ lệ ô sớm (song song)", side["pre_sec"], f"chờ thêm {_time.time() - t_wait:.1f} s sau giọng")
    if side.get("loi_nhin"):
        T.table()
        print(f"[STOP] máy nhìn ảnh lỗi hoặc hết hạn mức, chưa chấm được {len(side['loi_nhin'])} ảnh, không vẽ ảnh AI thay: {side['loi_nhin']}. Đợi máy nhìn chạy lại rồi dựng lại.")
        sys.exit(4)
    if side["errors"]:  # v3.8: a warning (only the 6 run_qa gates block); VH_STRICT_RULES=1 stops as before
        print("[WARN] declared image-slot aspect does not fit the layout — fix \"aspect\" in episode.json:\n  " + "\n  ".join(side["errors"]))
        if os.environ.get("VH_STRICT_RULES") == "1":
            T.table()
            sys.exit(2)
    # 3
    with T("3 ghép cảnh (compose)"):
        r = subprocess.run([PY, str(ROOT / "scripts" / "compose_scene.py"), str(ep_path)])
    if r.returncode:
        sys.exit(r.returncode)
    env = os.environ.copy()
    env.pop("NR_KEY", None)
    env["TEMP"] = env["TMP"] = str(work_dir)
    if a.stills:
        render_stills(env, active_src, active_pub, out_dir, ep, T)
        T.table()
        return
    if a.preview:
        prev_raw, prev = work_dir / f"{ep_id}_preview_raw.mp4", work_dir / f"{ep_id}-PREVIEW.mp4"
        t_r = _time.time()
        with slot("render"):
            subprocess.run([*active.remotion("render", "src/index.ts", "Mascot-Explainer", prev_raw), "--codec=h264", "--scale=0.5",
                            "--crf=28", f"--concurrency={a.concurrency}", "--log=error", *active.props_args()],
                           cwd=str(ROOT / "remotion-app"), env=env, check=True)
        T.add("5 render nháp (nửa cỡ)", _time.time() - t_r)
        t_m = _time.time()
        mix_video(shutil.which("ffmpeg") or "ffmpeg", prev_raw, prev, ep, active_pub / "voice.mp3", preview=True)
        T.add("6 trộn nhạc (nháp)", _time.time() - t_m)
        T.table()
        print(f"\n[PREVIEW] draft (no image check, no gates, never FINAL): {prev}")
        return
    # 4
    cmd = [PY, str(ROOT / "scripts" / "image_check.py"), str(ep_path)] + (["--redraw", str(a.redraw)] if a.redraw else [])
    with T("4 kiểm ảnh trong ô (AI, song song)"):
        rc = subprocess.run(cmd).returncode
    if rc == 4:  # image_check.MAY_NHIN_LOI: hết máy nhìn, chưa ai chấm ảnh; khác với ảnh trượt
        T.table()
        print("[STOP] máy nhìn ảnh lỗi hoặc hết hạn mức, chưa chấm xong ảnh trong ô. Đợi máy nhìn chạy lại rồi dựng lại.")
        sys.exit(4)
    if rc:  # v3.8: image check only WARNS (G8 is a warning too); VH_STRICT_RULES=1 stops as before
        print("[WARN] image check failed — see outputs/<id>/qc/image_check.json and qc_image_slots.jpg")
        if os.environ.get("VH_STRICT_RULES") == "1":
            T.table()
            sys.exit(4)
    # 5–7 render + nhạc + cổng QA: tối đa VH_RENDER_SLOTS (mặc định 1) tập cùng lúc trên máy (proc_slot "render") —
    # nặng nhất về CPU/RAM/GPU; các khâu khác của tập kia (giọng, ảnh, Opus, Neon) vẫn chạy song song
    t_lock = _time.time()
    with slot("render"):
        if _time.time() - t_lock > 1:
            T.add("   · chờ khoá render (tập khác đang render)", _time.time() - t_lock)
        # 5
        print("[RENDER] Mascot-Explainer ...")
        t_r = _time.time()
        subprocess.run([*active.remotion("render", "src/index.ts", "Mascot-Explainer", raw_mp4), "--codec=h264",
                        f"--concurrency={a.concurrency}", "--log=error", *active.props_args()], cwd=str(ROOT / "remotion-app"), env=env,
                       check=True)
        raw_sig_file.write_text(raw_signature(active_src, active_pub))
        T.add("5 render Remotion", _time.time() - t_r, f"concurrency {a.concurrency}")
        # 6
        t_m = _time.time()
        mix_video(shutil.which("ffmpeg") or "ffmpeg", raw_mp4, cand, ep, active_pub / "voice.mp3")
        T.add("6 trộn nhạc + chuẩn màu", _time.time() - t_m)
        # 7
        with T("7 cổng QA G1–G13"):
            report = run_qa(cand, out_dir, ep_id)
        for k, v in report.get("timing", {}).items():
            T.add(f"   · {k}", v)
    T.table()
    if not report["passed"]:
        vh_paths.ghi_chu_truot(out_dir, ep_id, cand, cong_truot(report))
        print(f"\n[BLOCKED] QA gates failed — FINAL not written. Candidate for inspection only: {cand}")
        sys.exit(1)
    shutil.copy2(cand, final_mp4); vh_paths.bo_ghi_chu(out_dir, ep_id)
    print(f"\n[DONE] gates passed -> {final_mp4}\n       next: independent checker grades it with docs/RUBRIC_CHECKER.md")


if __name__ == "__main__":
    main()

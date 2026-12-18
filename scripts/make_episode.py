#!/usr/bin/env python3
"""
make_episode.py — MỘT LỆNH CẢ LUỒNG làm 1 tập (đề xuất tối ưu luồng "Kiến thức Ecom", mục E–F, Sếp duyệt 18/12/2026).

  python scripts/make_episode.py --topic '<chủ đề>' --series tnt --id tnt02_xxx [--resume]
  python scripts/make_episode.py --id tnt01_thue_nha_thau_la_gi --resume        (tập đã có episode.json: chạy lại bằng cache)
  python scripts/make_episode.py --validate episodes/<id>/episode.json          (Opus/agent tự kiểm file cảnh, không dựng)

Các bước (mỗi bước ghi số giây vào outputs/<id>/_make/make_log.json; --resume bỏ qua bước đã xong):
  1 research   scripts/research.py — Neon đọc nguồn chính thống -> research.json + BRIEF.md (bỏ qua nếu đã có)
  2 write      Opus (`claude -p --model opus`, chỉ được sửa episodes/<id>/) viết episode.json theo thẻ nghiên cứu, luật
               docs/QUY_TAC_HIEU_UNG.md, lịch sử 5 tập gần nhất (anti_repetition_log.json + dấu vân tay nếu có);
               tự kiểm bằng --validate. Không gọi được Opus (hoặc --writer manual) -> DỪNG, in hướng dẫn, chạy lại --resume.
  3 c0         Neon soát kịch bản (script_review.py) -> script_review.json; trượt -> Opus sửa -> soát lại (tối đa 2 vòng)
  4 stills     build_episode.py --stills: giọng (1 bản/câu, chỉ đọc lại câu lệch) || ảnh (kho -> Pixabay -> AI) song song,
               ghép cảnh theo giọng, ảnh tĩnh giữa mỗi câu
  5 dry        dry_check.py — kiểm trước render (thời lượng 45–60 s, neo chữ, ô ảnh, nền tối, căn giữa, khung chỉ chữ,
               ô chờ trống); trượt -> Opus sửa file cảnh (tối đa 2 lượt), KHÔNG render
  6 render     build_episode.py --skip-tts: render Full HD + nhạc + cổng máy (run_qa)
  7 qc         Neon K5 chấm video theo docs/RUBRIC_CHECKER.md, tối đa 3 lần (lần 2–3: Opus sửa chỗ bị nêu -> dựng lại
               -> chấm lại, nhắc Neon soi các giây đã sửa); giữ bản điểm cao nhất
  8 report     outputs/<id>/_make/BAO_CAO.md: đường dẫn FINAL, điểm, bảng ảnh 1 khung/giây, điểm còn tồn đọng
Trần tạm (mục F): > 90 phút, > 3 lần QC, > 10 ảnh AI/tập -> DỪNG, báo.
Thoát: 0 xong (QC đạt) · 1 xong nhưng QC chưa đạt sau 3 lần · 2 cần người viết (Opus không chạy được) · 3 C0 trượt 2 vòng
       · 4 kiểm trước render trượt 2 lượt · 5 vượt trần · 6 lỗi Neon (4 = đăng nhập/hạn mức: báo Sếp, không lách) · 7 lỗi dựng
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv" / "bin" / "python") if (ROOT / ".venv" / "bin" / "python").exists() else sys.executable
CAP_MIN, CAP_QC, CAP_AI_IMG = 90, 3, 10
PASS_SCORE = 85
OPUS_TIMEOUT = 1500


# ---------------------------------------------------------------- state / log
class Run:
    def __init__(self, ep_id: str, resume: bool):
        self.id = ep_id
        self.ep_dir = ROOT / "episodes" / ep_id
        self.ep_json = self.ep_dir / "episode.json"
        self.out = ROOT / "outputs" / ep_id
        self.mk = self.out / "_make"
        self.mk.mkdir(parents=True, exist_ok=True)
        self.state_p = self.mk / "state.json"
        if resume and self.state_p.exists():
            self.s = json.loads(self.state_p.read_text(encoding="utf-8"))
            self.s["runs"] = self.s.get("runs", 0) + 1
        else:
            if self.state_p.exists():  # a new full run: keep the old log next to it
                self.state_p.rename(self.mk / f"state.{datetime.now():%Y%m%d-%H%M%S}.json")
            self.s = {"id": ep_id, "started": datetime.now().isoformat(timespec="seconds"), "runs": 1, "done": {},
                      "steps": [], "qc": [], "ai_calls": {"neon": 0, "opus": 0}, "elapsed_sec": 0.0}
        self.t_run = time.time()
        self.base_elapsed = float(self.s.get("elapsed_sec", 0.0))
        self.save()

    def save(self):
        self.s["elapsed_sec"] = round(self.base_elapsed + time.time() - self.t_run, 1) if hasattr(self, "t_run") else 0.0
        self.state_p.write_text(json.dumps(self.s, ensure_ascii=False, indent=1), encoding="utf-8")
        (self.mk / "make_log.json").write_text(json.dumps({"id": self.id, "elapsed_sec": self.s["elapsed_sec"],
                                                           "ai_calls": self.s["ai_calls"], "steps": self.s["steps"],
                                                           "qc": self.s["qc"]}, ensure_ascii=False, indent=1), encoding="utf-8")

    def step(self, name: str, sec: float, note: str = ""):
        self.s["steps"].append({"step": name, "sec": round(sec, 1), "note": note, "at": datetime.now().isoformat(timespec="seconds")})
        print(f"[MAKE] ✓ {name}: {sec:.0f} s {('— ' + note) if note else ''}", flush=True)
        self.save()

    def done(self, key: str, val=True):
        self.s["done"][key] = val
        self.save()

    def is_done(self, key: str):
        return self.s["done"].get(key)

    def elapsed_min(self) -> float:
        return (self.base_elapsed + time.time() - self.t_run) / 60

    def cap_time(self):
        cap = float(os.environ.get("VH_CAP_MIN", CAP_MIN))
        if self.elapsed_min() > cap:
            stop(self, 5, f"vượt trần thời gian {cap:.0f} phút (đã {self.elapsed_min():.0f} phút)")


def stop(r: "Run", code: int, msg: str, extra: str = ""):
    r.s["stopped"] = {"code": code, "msg": msg}
    r.save()
    write_report(r, stopped=msg)
    print(f"\n[MAKE] DỪNG ({code}): {msg}\n{extra}".rstrip())
    sys.exit(code)


def sh(cmd: list, log: Path | None = None, env: dict | None = None) -> int:
    print("[MAKE] $ " + " ".join(str(c) for c in cmd), flush=True)
    if log is None:
        return subprocess.run([str(c) for c in cmd], cwd=ROOT, env=env).returncode
    with log.open("a", encoding="utf-8") as fh:
        p = subprocess.Popen([str(c) for c in cmd], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout:
            fh.write(line)
            sys.stdout.write(line)
        return p.wait()


# ---------------------------------------------------------------- validation (also for the writer)
def validate(ep_path: Path) -> list[str]:
    """errors an agent must fix in episode.json before any voice/image work (compose with estimated timings)."""
    import compose_scene as cs
    from slots import compose_estimated
    from script_lint import lint_script
    errs = []
    try:
        ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    except Exception as e:  # noqa: BLE001
        return [f"episode.json không đọc được JSON: {e}"]
    if ep.get("schema") != 2 or ep.get("id") != ep_path.parent.name:
        errs.append(f"cần \"schema\": 2 và \"id\": \"{ep_path.parent.name}\"")
    scene = None
    try:
        cs.RULE_WARNINGS.clear()
        scene = compose_estimated(json.loads(json.dumps(ep)))
        errs += [f"cảnh báo: luật hình — {w}" for w in cs.RULE_WARNINGS if "tail hold" not in w]
    except Exception as e:  # noqa: BLE001
        errs.append(f"ghép cảnh lỗi: {e}")
    if scene is not None:  # chống lặp so với các tập trước (scripts/anti_repeat.py, dấu vân tay episodes/*/fingerprint.json)
        try:
            from anti_repeat import check as ar_check, fingerprint_from
            ar = ar_check(fingerprint_from(json.loads(json.dumps(ep)), scene))
            n_bgm = len(list((ROOT / "remotion-app" / "public" / "bgm").glob("*.mp3")))
            for f in ar.get("fails", []):
                d = {k: v for k, v in ar["rules"][f].items() if k not in ("pass", "sequence")}
                # R2 with a single music track in the repo and R5 with the "sections" layout (every beat slide_left by
                # the frozen template) cannot be fixed in episode.json -> warning, reported to the tech side
                soft = (f == "R2_bgm" and n_bgm <= 1) or (f == "R5_transition_runs" and ep.get("layout") == "sections")
                errs.append(f"{'cảnh báo: ' if soft else ''}chống lặp {f}: {json.dumps(d, ensure_ascii=False)[:400]}")
        except ImportError:
            pass
        except Exception as e:  # noqa: BLE001
            errs.append(f"cảnh báo: anti_repeat lỗi {type(e).__name__}: {e}")
    lines = [ph["text"] for seg in ep.get("segments", []) for ph in seg.get("phrases", [])]
    lint = lint_script("\n".join(lines))
    est = lint.get("estimated_duration_sec")
    errs += [f"cảnh báo: script_lint — {x}" for x in lint.get("issues", []) if "Qua ngan" not in x and "Qua dai" not in x]
    if est is not None and not (45 <= float(est) <= 60):
        errs.append(f"độ dài ước lượng {float(est):.1f} s ngoài 45–60 s ({len(lines)} câu)")
    long = [i + 1 for i, t in enumerate(lines) if len(t.split()) > 14]
    if long:
        errs.append(f"câu quá dài (> 14 từ, nên 7–12): {long}")
    n_ai = len(ai_images(ep))
    if n_ai > CAP_AI_IMG:
        errs.append(f"{n_ai} ảnh AI > trần {CAP_AI_IMG}/tập — thay bằng thẻ dữ liệu / ảnh kho / Pixabay")
    return errs


def ai_images(ep: dict) -> list[str]:
    """image slots that would be DRAWN by gen_image (no file yet and no Pixabay query)"""
    out = []
    pub = ROOT / "remotion-app" / "public"
    for seg in ep.get("segments", []):
        for ph in seg.get("phrases", []):
            for card in (ph.get("cards") or []) + (ph.get("addCards") or []):
                for spec in [card.get("image")] + [(card.get(sd) or {}).get("image") for sd in ("left", "mid", "right", "before", "after")]:
                    if spec and not spec.get("pixabay") and spec.get("src") and not (pub / spec["src"]).exists():
                        out.append(spec["src"])
    return out


def script_sha(ep_path: Path) -> str:
    from script_review import load_episode, script_sha as sha
    return sha(load_episode(ep_path)[0])


# ---------------------------------------------------------------- Opus writer
WRITER_RULES = """Bạn là NGƯỜI VIẾT kịch bản + file cảnh cho kênh video linh vật "Kiến thức Ecom" (Facebook Reels dọc 9:16,
giọng VieNeu "Hải Đăng" 1,04×, linh vật cú luật sư). Bạn CHỈ được sửa file trong `episodes/{id}/` (chủ yếu `episode.json`).
KHÔNG sửa code, docs, config. Không bịa số liệu: mọi con số/khẳng định phải có mã nguồn trong `episodes/{id}/BRIEF.md` /
`research.json`; điều gì nằm ở mục "KHÔNG được nói" thì không nói. Số minh hoạ -> trên hình ghi "VÍ DỤ".

Đọc trước (theo thứ tự): `episodes/{id}/BRIEF.md`, `episodes/{id}/research.json`, `docs/QUY_TAC_HIEU_UNG.md` (luật hiệu ứng theo
nghĩa câu — BẮT BUỘC), `docs/VIENEU_TU_KHO.md` (từ giọng hay đọc sai — tránh), `docs/VIRAL_HOOKS_AND_HUMANIZER.md` (hook + khử văn
AI, chỉ tham khảo), mẫu file cảnh đạt Neon 90: `episodes/tnt01_thue_nha_thau_la_gi/episode.json` (schema 2, layout "sections").
Lịch sử 5 tập gần nhất (KHÔNG lặp kiểu mở đầu, chuỗi cảnh, dáng cú, CTA): {history}

Luật file cảnh (giữ khung chuẩn, chỉ thay dữ liệu):
- Giữ nguyên các trường kênh như mẫu tnt01: schema 2, layout "sections", channelName, channelTagline, voice "Hải Đăng",
  voiceTempo 1.04, bgmFile, signTextLines, tailHoldSec 1.5. Đặt "id": "{id}", "voiceSession": "{session}",
  "voiceTakes": 1, "voiceRetakes": 2, "validNumbers": [mọi chuỗi số hiện trên màn hình].
- Thời lượng 45–60 s: ~16–22 câu, mỗi câu 7–12 từ (≤ 14), ~4,7 từ/giây. Số đọc bằng chữ trong lời ("mười phần trăm").
- Mỗi phần (segment) mở bằng thẻ "header" có num "01".."04", tiêu đề trung tính KHÔNG lộ đáp án; trong 1 phần chỉ dựng dần.
- Chỉ dùng loại thẻ có sẵn: header, image, split (left/mid/right, compare=true mới có VS), invoice, calc, flow, logos, icons,
  pills, steps, bars, bar_threshold, stat, bigstat, strike, boxes, beforeafter, progress, question, kinetic, emphasis, cta.
  Xem cách khai báo đúng trong mẫu tnt01 và các tập episodes/ep0*/episode.json. Thẻ giữ lại sang câu sau: {{"key": "<key cũ>"}}.
- Mọi "at"/"circleAt"/"highlightAt"/"totalAt" phải là CHỮ NGUYÊN VĂN có trong lời câu đó (số viết bằng chữ như lời đọc).
- Khái niệm trừu tượng (thuế, phí, tỉ lệ, luật) -> thẻ dữ liệu, không ảnh stock. Ảnh chỉ cho đồ vật cụ thể; mỗi ảnh dùng 1 lần.
  Ảnh: ưu tiên "pixabay": "<từ khoá tiếng Anh>" (+ "pixabayAlt"), hoặc ảnh có sẵn trong remotion-app/public/episodes/*/ ;
  ảnh AI chỉ khi không có cách khác: "src": "episodes/{id}/ai_<ten>_<4x5|16x9|1x1>.jpg" + "draw" (mô tả cảnh) — TỐI ĐA {cap_ai} ảnh AI.
  Mọi ô ảnh có "aspect", "meaning", "forbid" (người, bàn tay, khuôn mặt, chữ tiếng Anh, chữ đọc được, logo thương hiệu, watermark).
  Logo thật: "logos/<ten>.svg" có sẵn trong remotion-app/public/logos/.
- Dáng cú ("pose") khớp nghĩa câu: khẳng định -> pointing (CẤM curious); đối lập gây sốc -> shocked; câu hỏi -> curious; soi số ->
  magnifier; giải pháp -> eureka; kêu gọi bình luận -> sign; cảnh báo -> warning; chốt luật -> gavel; trích luật -> book;
  khuyên làm -> thumbsup; lỗ vốn -> sad; thành công -> celebrate. Không lặp 1 dáng quá 3 câu liền.
- Câu cuối: CTA bình luận (thẻ cta / pose sign). Hook 2 giây đầu phải gây tò mò bằng nỗi đau/số liệu thật.
- Xong thì tự kiểm: `.venv/bin/python scripts/make_episode.py --validate episodes/{id}/episode.json` và sửa tới khi không còn lỗi
  (dòng "cảnh báo:" nên sửa nếu hợp lý). Ghi thêm `episodes/{id}/kich_ban.txt` (mỗi dòng 1 câu lời đọc).
Trả lời cuối cùng: 3 dòng tóm tắt (số câu, ước lượng giây, số ảnh AI).
"""


def history_text() -> str:
    parts = [f"`{p.relative_to(ROOT)}`" for p in sorted((ROOT / "episodes").glob("*/fingerprint.json"),
                                                         key=lambda q: q.stat().st_mtime)[-5:]]
    if (ROOT / "anti_repetition_log.json").exists():
        parts.append("`anti_repetition_log.json`")
    txt = ", ".join(parts) + " (đọc các file này)" if parts else "(chưa có file lịch sử)"
    if (ROOT / "scripts" / "anti_repeat.py").exists():
        txt += (". Luật chống lặp ở đầu `scripts/anti_repeat.py` (R1 kiểu mở đầu, R2 nhạc, R3 trùng cảnh thân bài ≤ 50 %, "
                "R4 không dùng lại ảnh 10 tập, R5 không quá 2 lần liền cùng chuyển cảnh): đặt \"hookType\" (cau_hoi | hieu_lam | "
                "con_so | tinh_huong) khác 2 tập liền trước; `--validate` kiểm luôn chống lặp")
    if (ROOT / "assets" / "LIBRARY.json").exists():
        txt += (". Kho ảnh/logo của kênh: tìm bằng `.venv/bin/python scripts/asset_library.py find <thẻ> [--kind photo]` "
                "và dùng \"src\" của mục tìm được TRƯỚC Pixabay/ảnh AI (không dùng ảnh đã dùng 10 tập gần)")
    return txt


def call_opus(r: Run, task: str, name: str) -> tuple[bool, str]:
    """headless Opus, cwd = repo, may only touch episodes/<id>/ (+ run --validate / script_lint). Returns (ok, text)."""
    if os.environ.get("VH_WRITER") == "manual" or not shutil.which("claude"):
        return False, "writer=manual"
    rules = WRITER_RULES.format(id=r.id, session=f"{datetime.now():%Y-%m-%d}-{r.id[:6]}", history=history_text(), cap_ai=CAP_AI_IMG)
    prompt = rules + "\n\n# VIỆC LẦN NÀY\n" + task
    (r.mk / f"opus_{name}.prompt.md").write_text(prompt, encoding="utf-8")
    allowed = ["Read", "Glob", "Grep", f"Write(episodes/{r.id}/**)", f"Edit(episodes/{r.id}/**)",
               f"Write(/{r.ep_dir}/**)", f"Edit(/{r.ep_dir}/**)",  # "//abs/path": absolute form of the same folder
               "Bash(.venv/bin/python scripts/make_episode.py --validate:*)", "Bash(.venv/bin/python scripts/script_lint.py:*)",
               "Bash(.venv/bin/python scripts/asset_library.py find:*)", "Bash(.venv/bin/python scripts/anti_repeat.py check:*)"]
    cmd = ["claude", "-p", "--model", "opus", "--output-format", "json", "--allowedTools", *allowed]
    t0 = time.time()
    r.s["ai_calls"]["opus"] += 1
    try:
        p = subprocess.run(cmd, input=prompt, cwd=ROOT, capture_output=True, text=True, timeout=OPUS_TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, f"Opus quá {OPUS_TIMEOUT} s"
    (r.mk / f"opus_{name}.out.json").write_text(p.stdout or "", encoding="utf-8")
    try:
        res = json.loads(p.stdout)
        text, ok = res.get("result", ""), not res.get("is_error") and p.returncode == 0
        cost = res.get("total_cost_usd")
    except Exception:  # noqa: BLE001
        text, ok, cost = (p.stdout or "")[-2000:] + (p.stderr or "")[-2000:], False, None
    r.s.setdefault("opus_cost_usd", 0.0)
    r.s["opus_cost_usd"] = round(r.s["opus_cost_usd"] + (cost or 0.0), 3)
    print(f"[OPUS] {name}: {'ok' if ok else 'LỖI'} {time.time() - t0:.0f} s{f', ${cost:.2f}' if cost else ''}\n{text[-1200:]}")
    return ok, text


def manual_stop(r: Run, task: str, name: str):
    (r.mk / f"VIEC_CAN_VIET_{name}.md").write_text(WRITER_RULES.format(
        id=r.id, session=f"{datetime.now():%Y-%m-%d}-{r.id[:6]}", history=history_text(), cap_ai=CAP_AI_IMG) + "\n\n# VIỆC\n" + task,
        encoding="utf-8")
    stop(r, 2, f"cần người viết (Opus không chạy được) — bước {name}",
         f"Làm theo {r.mk / f'VIEC_CAN_VIET_{name}.md'}, sửa episodes/{r.id}/episode.json, rồi chạy lại:\n"
         f"  .venv/bin/python scripts/make_episode.py --id {r.id} --resume")


def writer(r: Run, task: str, name: str):
    ok, _ = call_opus(r, task, name)
    if not ok:
        manual_stop(r, task, name)
    errs = [e for e in validate(r.ep_json) if not e.startswith("cảnh báo")]
    if errs:  # one more pass with the exact errors
        ok, _ = call_opus(r, "File episode.json còn lỗi kiểm tự động, sửa hết:\n- " + "\n- ".join(errs), name + "_fix")
        errs = [e for e in validate(r.ep_json) if not e.startswith("cảnh báo")]
        if errs:
            manual_stop(r, "Sửa các lỗi sau trong episode.json:\n- " + "\n- ".join(errs), name + "_fix")


# ---------------------------------------------------------------- Neon
def neon_call(r: Run, name: str, prompt: str, files: list[Path], timeout: int = 1500) -> dict:
    import neon
    r.s["ai_calls"]["neon"] += 1
    code, res = neon.run(r.id, name, prompt, files, timeout=timeout)
    if code != 0:
        msg = res["meta"].get("error_verbatim", "")[-1500:]
        stop(r, 6, f"Neon '{name}' thoát {code}" + (" (đăng nhập/hạn mức agy — báo Sếp, không lách)" if code == 4 else ""), msg)
    return res


C0_FORMAT = """

Trả về JSON:
{"verdict": "QUA" | "KHONG_QUA", "summary": "...",
 "sentences": [{"n": 1, "text": "...", "ok": true, "issues": ["..."], "fix": "câu đề xuất nếu lỗi", "sources": ["mã nguồn"]}],
 "cta_promise_ok": true, "repeated_ideas": [], "vieneu_hard_words": []}
"verdict" là "QUA" chỉ khi mọi câu ok. Lỗi văn phong nhỏ không phải lỗi; lỗi là: số/khẳng định không có nguồn, sai luật,
sai logic ngoài đời, phép tính sai, lời hứa CTA không làm được, lặp ý, từ VieNeu khó."""


def c0(r: Run) -> dict:
    from script_review import make_prompt
    prompt = make_prompt(r.ep_json).split("## Trả kết quả")[0] + C0_FORMAT
    files = [p for p in (r.ep_dir / "BRIEF.md", r.ep_dir / "research.json", ROOT / "docs" / "VIENEU_TU_KHO.md") if p.exists()]
    files += [p for p in r.ep_dir.glob("NGUON_GOC*.md")]
    res = neon_call(r, "c0", prompt, files, timeout=900)
    v = res["parsed"] or {}
    review = {"script_sha": script_sha(r.ep_json), "writer": "claude-opus (make_episode.py)", "reviewer": "neon (gemini-4-neon-high, make_episode.py)",
              "date": datetime.now().strftime("%Y-%m-%d"), "verdict": "QUA" if v.get("verdict") == "QUA" else "KHONG_QUA",
              "neon_file": str(Path(res["stem"] + ".json").relative_to(ROOT)), "summary": v.get("summary", ""),
              "sentences": v.get("sentences", []), "cta_promise_ok": v.get("cta_promise_ok"),
              "repeated_ideas": v.get("repeated_ideas", []), "vieneu_hard_words": v.get("vieneu_hard_words", [])}
    if review["verdict"] == "QUA" and any(not s.get("ok", True) for s in review["sentences"]):
        review["verdict"] = "KHONG_QUA"
    (r.ep_dir / "script_review.json").write_text(json.dumps(review, ensure_ascii=False, indent=1), encoding="utf-8")
    return review


def c0_issues(rv: dict) -> str:
    bad = [s for s in rv.get("sentences", []) if not s.get("ok", True)]
    return "\n".join(f"- câu {s.get('n') or s.get('index')}: «{s.get('text')}» — {'; '.join(s.get('issues', []))}"
                     + (f" → đề xuất: {s['fix']}" if s.get("fix") else "") for s in bad) + \
        (f"\n- lặp ý: {rv['repeated_ideas']}" if rv.get("repeated_ideas") else "") + \
        (f"\n- từ VieNeu khó: {rv['vieneu_hard_words']}" if rv.get("vieneu_hard_words") else "")


K5_PROMPT = """Bạn là NGƯỜI CHẤM ĐỘC LẬP (Checker) video linh vật 9:16 tiếng Việt của kênh "Kiến thức Ecom" — tập {id}. Bạn chỉ chấm, không sửa.

File trong thư mục làm việc:
- FINAL.mp4 — video cần chấm: XEM VÀ NGHE TRỌN video (hình + tiếng).
- RUBRIC_CHECKER.md — rubric chấm (lỗi chặn + thang 100 điểm). Chấm đúng theo rubric này.
- QUY_TAC_HIEU_UNG.md — quy tắc hiệu ứng và âm thanh theo nghĩa câu.
- episode.json — kịch bản (phrases[].text = lời đọc; cards = thẻ hình dự kiến).
- BRIEF.md — nguồn số liệu, luật.
- qc_contact_1s.jpg — mỗi giây 1 khung có ghi giây; qa_report.json — kết quả cổng tự động.
{extra}
Lưu ý: với TỪNG câu, đối chiếu hiệu ứng nhấn trên màn với nghĩa câu (VS chỉ khi so sánh; gạch/X đỏ chỉ khi phủ định; highlight/khoanh
đúng chi tiết đang nói; dòng tiền đúng chiều; nhãn không lộ đáp án trước lời đọc). Âm thanh: SFX theo nghĩa, nhạc tự hạ khi có giọng.
Soi kỹ: mọi con số trên màn hình phải đúng và có nguồn trong BRIEF; ảnh có người/tay/chữ tiếng Anh; chữ bị cắt/tràn; khung gần trống
hoặc ô chờ trống; hình lạc ý câu; nền tối phủ rộng. Ghi GIÂY cho mọi lỗi. Chấm thêm 3 mục phụ (thang 10): nhận ra kênh (khung, màu,
linh vật nhất quán), không lặp (không rập khuôn tập trước / trong tập), âm thanh & chuyển động.

Trả về JSON:
{{"ket_luan": "ĐẠT" | "TRƯỢT", "diem": <0-100>, "loi_chan": [{{"ma": "X?", "giay": <s>, "mo_ta": "..."}}],
 "diem_phan": {{"1": <x/15>, "2": <x/15>, "3": <x/20>, "4": <x/15>, "5": <x/10>, "6": <x/10>, "7": <x/5>, "8": <x/5>, "9": <x/5>}},
 "muc_phu": {{"nhan_ra_kenh": <0-10>, "khong_lap": <0-10>, "am_thanh_chuyen_dong": <0-10>}},
 "loi_so_lieu_ban_quyen": [{{"giay": <s>, "mo_ta": "..."}}],
 "hieu_ung_tung_cau": [{{"cau": <n>, "hop_nghia": true|false, "ghi_chu": "..."}}],
 "loi_can_sua": [{{"giay": <s>, "cau": <n>, "loi": "...", "de_xuat": "..."}}]}}
"""


def qc_pass(v: dict, gates_ok: bool) -> bool:
    m = v.get("muc_phu") or {}
    return (gates_ok and (v.get("diem") or 0) >= PASS_SCORE and not v.get("loi_chan") and not v.get("loi_so_lieu_ban_quyen")
            and m.get("nhan_ra_kenh", 10) >= 8 and m.get("khong_lap", 10) >= 7 and m.get("am_thanh_chuyen_dong", 10) >= 7)


def qc(r: Run, n: int, mp4: Path, gates_ok: bool) -> dict:
    qcd = r.out / "qc"
    tmp = r.mk / f"qc{n}"
    tmp.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mp4, tmp / "FINAL.mp4")
    files = [tmp / "FINAL.mp4", ROOT / "docs" / "RUBRIC_CHECKER.md", ROOT / "docs" / "QUY_TAC_HIEU_UNG.md", r.ep_json,
             r.ep_dir / "BRIEF.md", qcd / "qc_contact_1s.jpg", qcd / "qa_report.json"]
    files += [p for p in (r.ep_dir / "BANG_HIEU_UNG.md",) if p.exists()]
    extra = "- BANG_HIEU_UNG.md — bảng hiệu ứng dự kiến từng câu.\n" if (r.ep_dir / "BANG_HIEU_UNG.md").exists() else ""
    if n > 1 and r.s["qc"]:
        prev = r.s["qc"][-1]
        extra += (f"\nĐây là LẦN CHẤM {n}. Lần trước {prev.get('diem')} điểm với các lỗi dưới đây; người làm đã sửa. Soi KỸ các giây đó "
                  f"(± 2 s) xem đã hết lỗi chưa, rồi chấm lại toàn video:\n" +
                  "\n".join(f"  - {x.get('giay')}s: {x.get('loi') or x.get('mo_ta')}" for x in prev.get("issues", [])) + "\n")
    res = neon_call(r, f"k5_r{n}", K5_PROMPT.format(id=r.id, extra=extra), [f for f in files if f.exists()], timeout=1500)
    v = res["parsed"] or {}
    rounds = r.out / "rounds"
    rounds.mkdir(exist_ok=True)
    keep = rounds / f"r{n}.mp4"
    shutil.copy2(mp4, keep)
    if (qcd / "qc_contact_1s.jpg").exists():
        shutil.copy2(qcd / "qc_contact_1s.jpg", rounds / f"r{n}_contact_1s.jpg")
    issues = [*({"giay": x.get("giay"), "loi": f"[{x.get('ma')}] {x.get('mo_ta')}"} for x in v.get("loi_chan", [])),
              *({"giay": x.get("giay"), "loi": "[số liệu/bản quyền] " + str(x.get("mo_ta"))} for x in v.get("loi_so_lieu_ban_quyen", [])),
              *v.get("loi_can_sua", [])]
    entry = {"round": n, "diem": v.get("diem"), "ket_luan": v.get("ket_luan"), "muc_phu": v.get("muc_phu"), "gates_ok": gates_ok,
             "pass": qc_pass(v, gates_ok), "mp4": str(keep), "neon": res["stem"] + ".json", "issues": issues,
             "sec": res["seconds"]}
    r.s["qc"].append(entry)
    r.save()
    return entry


# ---------------------------------------------------------------- build steps
def build(r: Run, mode: str) -> int:
    log = r.mk / "build.log"
    env = dict(os.environ)
    args = [PY, ROOT / "scripts" / "build_episode.py", r.ep_json]
    args += ["--stills"] if mode == "stills" else ["--skip-tts"]
    rc = sh(args, log, env)
    tj = r.out / "_work" / "timing.json"
    if tj.exists():
        for row in json.loads(tj.read_text(encoding="utf-8"))["stages"]:
            r.s["steps"].append({"step": f"   · {mode}: {row['stage']}", "sec": row["sec"], "note": row.get("note", "")})
        r.save()
    return rc


def stills_and_dry(r: Run, fix_left: list):
    """stills (voice || images) -> dry check; a failure goes back to the writer (scene file only), at most 2 times"""
    while True:
        r.cap_time()
        ai = ai_images(json.loads(r.ep_json.read_text(encoding="utf-8")))
        if len(ai) > CAP_AI_IMG:
            stop(r, 5, f"{len(ai)} ảnh AI > trần {CAP_AI_IMG}/tập")
        t0 = time.time()
        rc = build(r, "stills")
        r.step("4 giọng + ảnh song song + ảnh tĩnh (--stills)", time.time() - t0, f"rc {rc}, {len(ai)} ảnh AI cần vẽ")
        if rc not in (0,):
            if rc == 6:  # script review no longer matches (writer changed words)
                ensure_c0(r)
                continue
            stop(r, 7, f"build_episode --stills thoát {rc} (xem {r.mk / 'build.log'})")
        t0 = time.time()
        import importlib
        import dry_check
        importlib.reload(dry_check)
        res = dry_check.run(r.ep_json)
        (r.mk / "dry_check.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        r.step("5 kiểm trước render", time.time() - t0, "QUA" if res["pass"] else f"TRƯỢT {len(res['errors'])} lỗi")
        if res["pass"]:
            return
        if r.dry_warn:
            print("[DRY-CHECK] TRƯỢT nhưng --dry-warn (chạy lại tập cũ, không sửa nội dung) -> vẫn render:\n  " + "\n  ".join(res["errors"]))
            r.s.setdefault("dry_warn_errors", res["errors"])
            return
        print("[DRY-CHECK] TRƯỢT — không render:\n  " + "\n  ".join(res["errors"]))
        if not fix_left:
            stop(r, 4, "kiểm trước render trượt sau 2 lượt sửa", "\n".join(res["errors"]))
        fix_left.pop()
        t0 = time.time()
        writer(r, "Kiểm trước render (ảnh tĩnh từng câu ở outputs/{0}/_review/still_XX.jpg, lưới stills_grid.jpg) báo lỗi; "
                  "sửa episode.json (bố cục/thẻ/ảnh; đổi lời chỉ khi buộc phải — vd thời lượng):\n- {1}".format(r.id, "\n- ".join(res["errors"])),
               f"dry_fix{2 - len(fix_left)}")
        r.step("5b Opus sửa sau kiểm trước render", time.time() - t0)
        ensure_c0(r)


def ensure_c0(r: Run):
    """script review QUA for the CURRENT words; at most 2 Neon rounds per change of words"""
    from script_review import check
    ok, msg = check(r.ep_json)
    if ok:
        return
    for rnd in (1, 2):
        r.cap_time()
        t0 = time.time()
        rv = c0(r)
        r.step(f"3 C0 soát kịch bản (Neon) vòng {rnd}", time.time() - t0, rv["verdict"])
        if rv["verdict"] == "QUA":
            return
        if rnd == 2:
            stop(r, 3, "C0 vẫn trượt sau 2 vòng — báo Sếp", c0_issues(rv))
        t0 = time.time()
        writer(r, "Người soát độc lập (C0) báo các lỗi dưới đây. Sửa lời câu bị nêu (và thẻ hình theo câu đó) trong episode.json; "
                  "nếu thiếu nguồn thì bỏ/đổi khẳng định cho khớp BRIEF:\n" + c0_issues(rv), f"c0_fix{rnd}")
        r.step(f"3b Opus sửa theo C0 vòng {rnd}", time.time() - t0)


def qc_fix(r: Run, q: dict):
    """Opus fixes exactly what Neon K5 (and the machine gates) reported, then C0 again if the words changed"""
    n = q["round"]
    gate_fail = ""
    if not q["gates_ok"]:
        rp = r.out / "qc" / "qa_report.json"
        if rp.exists():
            rep = json.loads(rp.read_text(encoding="utf-8"))
            gate_fail = "\nCổng máy trượt: " + json.dumps({k: v for k, v in rep.get("gates", rep).items()
                                                           if isinstance(v, dict) and v.get("pass") is False and v.get("blocking", True)},
                                                          ensure_ascii=False)[:3000]
        else:
            gate_fail = "\n(Cổng máy không chạy hết — run_qa lỗi, xem build.log; không phải lỗi file cảnh.)"
    t0 = time.time()
    writer(r, f"Neon chấm lần {n}: {q['diem']}/100. Sửa ĐÚNG các chỗ bị nêu trong episode.json (giữ nguyên phần đã tốt; "
              "đổi lời chỉ khi lỗi nằm ở lời). Chữ tràn/cắt khung -> rút ngắn chữ hoặc đổi sang thẻ khác hợp hơn:\n" +
           "\n".join(f"- {x.get('giay')}s câu {x.get('cau', '?')}: {x.get('loi') or x.get('mo_ta')}"
                     + (f" → {x['de_xuat']}" if x.get("de_xuat") else "") for x in q["issues"]) + gate_fail +
           f"\nNếu lỗi nằm trong code cảnh mẫu (renderer), KHÔNG sửa code: ghi vào episodes/{r.id}/LOI_KY_THUAT.md.",
           f"qc_fix{n}")
    r.s["fixed_after_qc"] = n
    r.step(f"7b Opus sửa sau QC lần {n}", time.time() - t0)
    ensure_c0(r)


# ---------------------------------------------------------------- report
def write_report(r: Run, stopped: str = ""):
    qcs = r.s.get("qc", [])
    best = max(qcs, key=lambda q: (q.get("gates_ok", False), q.get("diem") or 0), default=None)
    L = [f"# BÁO CÁO make_episode — {r.id}", f"- Lúc: {datetime.now():%Y-%m-%d %H:%M} · tổng thời gian luồng: {r.s.get('elapsed_sec', 0) / 60:.1f} phút"
         f" · lượt gọi AI: Neon {r.s['ai_calls']['neon']}, Opus {r.s['ai_calls']['opus']}"
         + (f" (Opus ~${r.s.get('opus_cost_usd', 0):.2f})" if r.s.get("opus_cost_usd") else "")]
    if stopped:
        L.append(f"- **DỪNG:** {stopped}")
    if best:
        verdict = "ĐẠT" if best["pass"] else "CHƯA ĐẠT"
        L += [f"- **Bản tốt nhất:** lần QC {best['round']} — Neon {best['diem']}/100 ({best.get('ket_luan')}), mục phụ {best.get('muc_phu')}, "
              f"cổng máy {'qua' if best['gates_ok'] else 'TRƯỢT'} → **{verdict}**",
              f"- Video: file://{best['mp4']}",
              f"- Bảng ảnh 1 khung/giây: file://{Path(best['mp4']).with_name(f'r{best['round']}_contact_1s.jpg')}",
              (f"- FINAL (qua cổng máy): file://{r.out / f'{r.id}-FINAL.mp4'}" if best["gates_ok"]
               else "- FINAL: KHÔNG có (cổng máy trượt) — video trên là bản ứng viên")]
        if best["issues"]:
            L += ["", "## Điểm còn tồn đọng (Neon, bản tốt nhất)"] + [f"- {x.get('giay')}s: {x.get('loi') or x.get('mo_ta')}"
                                                                      + (f" → {x['de_xuat']}" if x.get("de_xuat") else "") for x in best["issues"]]
        if any("số liệu" in str(x.get("loi")) or "bản quyền" in str(x.get("loi")) for x in best["issues"]):
            L.append("\n**KHÔNG ĐĂNG** — còn lỗi số liệu / bản quyền.")
    L += ["", "## Các lần QC"] + [f"- lần {q['round']}: {q['diem']} điểm, {q.get('ket_luan')}, cổng máy {'qua' if q['gates_ok'] else 'trượt'}, "
                                  f"{q['sec']:.0f} s · file://{q['mp4']}" for q in qcs]
    L += ["", "## Thời gian từng bước", "| Bước | Giây | Ghi chú |", "|---|---:|---|"] + \
         [f"| {s['step']} | {s['sec']:.0f} | {s.get('note', '')} |" for s in r.s["steps"]]
    (r.mk / "BAO_CAO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n" + "\n".join(L))


# ---------------------------------------------------------------- main flow
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--topic")
    ap.add_argument("--series")
    ap.add_argument("--id")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--writer", choices=["claude", "manual"], default="claude")
    ap.add_argument("--max-qc", type=int, default=CAP_QC)
    ap.add_argument("--cap-min", type=float, help="nới trần thời gian luồng (phút) khi Sếp/điều phối cho phép chạy tiếp")
    ap.add_argument("--validate", metavar="EPISODE_JSON")
    ap.add_argument("--no-fix", action="store_true", help="không gọi Opus sửa (chạy lại tập cũ bằng cache): QC 1 lần rồi báo")
    ap.add_argument("--dry-warn", action="store_true", help="kiểm trước render chỉ cảnh báo (chỉ dùng kèm --no-fix cho tập cũ)")
    a = ap.parse_args()
    if a.validate:
        errs = validate(Path(a.validate).resolve())
        print("[VALIDATE] " + ("OK" if not errs else f"{len(errs)} lỗi:\n- " + "\n- ".join(errs)))
        sys.exit(1 if any(not e.startswith("cảnh báo") for e in errs) else 0)
    if not a.id:
        ap.error("--id là bắt buộc")
    if not os.environ.get("VH_MODE"):
        sys.exit("[MAKE] thiếu VH_MODE (run | edit) — xem ~/.claude/CLAUDE.md")
    if a.cap_min:
        os.environ["VH_CAP_MIN"] = str(a.cap_min)
    if a.writer == "manual":
        os.environ["VH_WRITER"] = "manual"
    r = Run(a.id, a.resume)
    r.dry_warn = a.dry_warn
    if a.no_fix:
        os.environ["VH_WRITER"] = "manual"  # any writer step stops with instructions instead of editing
    r.ep_dir.mkdir(parents=True, exist_ok=True)
    print(f"[MAKE] {a.id} · lần chạy {r.s['runs']} · đã dùng {r.elapsed_min():.1f} phút · trần {CAP_MIN} phút / {CAP_QC} QC / {CAP_AI_IMG} ảnh AI")

    # 1 research
    if not r.is_done("research"):
        t0 = time.time()
        if (r.ep_dir / "research.json").exists() or ((r.ep_dir / "BRIEF.md").exists() and r.ep_json.exists()):
            r.step("1 nghiên cứu (Neon)", time.time() - t0, "dùng lại research.json / BRIEF.md có sẵn")
            rj = r.ep_dir / "research.json"
            if rj.exists():  # research.py run on its own earlier: count its time in the episode log
                m = json.loads(rj.read_text(encoding="utf-8")).get("_meta", {})
                if m.get("seconds") and not r.s.get("_research_counted"):
                    r.s["_research_counted"] = True
                    r.step("   · nghiên cứu chạy trước (research.py)", float(m["seconds"]), "Neon, tính vào tổng")
                    r.base_elapsed += float(m["seconds"])
        else:
            if not (a.topic and a.series):
                stop(r, 2, "chưa có research.json/BRIEF.md: cần --topic và --series")
            from research import research
            code, _ = research(a.topic, a.series, a.id)
            r.s["ai_calls"]["neon"] += 1
            if code:
                stop(r, 6, f"research.py thoát {code}")
            r.step("1 nghiên cứu (Neon)", time.time() - t0)
        r.done("research")
    r.cap_time()

    # 2 write
    if not r.is_done("write"):
        t0 = time.time()
        if r.ep_json.exists():
            errs = [e for e in validate(r.ep_json) if not e.startswith("cảnh báo")]
            if errs and a.no_fix:
                print("[VALIDATE] (--no-fix, chỉ báo):\n- " + "\n- ".join(errs))
            elif errs:
                writer(r, "episode.json đã có nhưng còn lỗi kiểm tự động, sửa hết:\n- " + "\n- ".join(errs), "write_fix")
            r.step("2 kịch bản + file cảnh (Opus)", time.time() - t0, "dùng lại episode.json có sẵn")
        else:
            writer(r, f"Viết MỚI `episodes/{a.id}/episode.json` cho chủ đề: {a.topic or '(xem BRIEF.md)'}.\n"
                      "Trước khi viết, chọn 1 trong các góc mở đầu ở research.json (khác kiểu hook 5 tập gần nhất). "
                      "Kiểm lại từng đoạn trích số liệu trong research.json: chỉ dùng số có trích nguyên văn.", "write")
            r.step("2 kịch bản + file cảnh (Opus)", time.time() - t0)
        r.done("write")
    r.cap_time()

    # 3 C0
    ensure_c0(r)
    r.done("c0")

    # 4-7 build + QC rounds
    fix_left = [1, 1]
    n = len(r.s["qc"])
    while n < min(a.max_qc, CAP_QC):
        if r.s["qc"] and r.s["qc"][-1]["pass"]:
            break
        if r.s["qc"] and r.s.get("fixed_after_qc") != len(r.s["qc"]):  # also after a --resume that stopped mid-fix
            if a.no_fix:
                break
            qc_fix(r, r.s["qc"][-1])
        stills_and_dry(r, fix_left)
        r.cap_time()
        t0 = time.time()
        rc = build(r, "render")
        gates_ok = rc == 0
        r.step("6 render + nhạc + cổng máy", time.time() - t0, "cổng qua" if gates_ok else f"cổng TRƯỢT (rc {rc})")
        mp4 = r.out / f"{r.id}-FINAL.mp4" if gates_ok else r.out / "_work" / f"{r.id}-candidate.mp4"
        if not mp4.exists():
            stop(r, 7, f"không có video sau render (rc {rc}, xem {r.mk / 'build.log'})")
        n += 1
        t0 = time.time()
        q = qc(r, n, mp4, gates_ok)
        r.step(f"7 QC Neon K5 lần {n}", time.time() - t0, f"{q['diem']} điểm, {'ĐẠT' if q['pass'] else 'chưa đạt'}")
        if q["pass"] or n >= min(a.max_qc, CAP_QC) or a.no_fix:
            break
        r.cap_time()

    # 8 best version -> FINAL
    qcs = r.s["qc"]
    best = max(qcs, key=lambda q: (q.get("gates_ok", False), q.get("diem") or 0))
    final = r.out / f"{r.id}-FINAL.mp4"
    if best["gates_ok"] and Path(best["mp4"]).exists() and best is not qcs[-1]:
        shutil.copy2(best["mp4"], final)
        print(f"[MAKE] FINAL = bản lần {best['round']} (điểm cao nhất {best['diem']})")
    if best["pass"] and (ROOT / "scripts" / "anti_repeat.py").exists() and not a.no_fix:  # dấu vân tay cho các tập sau
        sh([PY, ROOT / "scripts" / "anti_repeat.py", "write", r.id])
    r.done("finished", True)
    r.save()
    write_report(r)
    sys.exit(0 if best["pass"] else 1)


if __name__ == "__main__":
    main()

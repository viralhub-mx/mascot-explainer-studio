#!/usr/bin/env python3
"""
make_episode.py — MỘT LỆNH CẢ LUỒNG làm 1 tập (đề xuất tối ưu luồng "Kiến thức Ecom", mục E–F, Sếp duyệt 18/12/2026).

  python scripts/make_episode.py --topic '<chủ đề>' --series tnt --id tnt02_xxx [--resume]
  python scripts/make_episode.py --id <id> --resume                              (tập đã có episode.json: chạy lại bằng cache)
  python scripts/make_episode.py --validate examples/tnt04b_ban_etsy_tu_viet_nam/episode.json   (tập mẫu trong repo, xem docs/DNA.md)
  python scripts/make_episode.py --validate episodes/<id>/episode.json          (Opus/agent tự kiểm file cảnh, không dựng)

Các bước (mỗi bước ghi số giây vào outputs/<id>/_make/make_log.json; --resume bỏ qua bước đã xong):
  0 topics     (lệnh riêng, trước luồng) scripts/topics.py — Neon Med tìm ≥ 10 chủ đề tin ecom quốc tế, Opus Med chọn 3
               -> outputs/_topics/<ts>/CHU_DE.md + topics.txt; dừng chờ Sếp duyệt rồi make_batch.py --topics … (tới --until c0)
  1 research   scripts/research.py — Neon đọc nguồn chính thống -> research.json + BRIEF.md (bỏ qua nếu đã có)
  2 write      Opus (`claude -p --model opus --effort medium`, chỉ được sửa episodes/<id>/) viết episode.json theo thẻ nghiên cứu, luật
               docs/QUY_TAC_HIEU_UNG.md, lịch sử 5 tập gần nhất (anti_repetition_log.json + dấu vân tay nếu có);
               tự kiểm bằng --validate. Không gọi được Opus (hoặc --writer manual) -> DỪNG, in hướng dẫn, chạy lại --resume.
  2b style     LỌC VĂN PHONG AI (scripts/ai_style.py, Sếp chốt 20/12/2026) sau mỗi lần Opus viết/sửa lời, TRƯỚC C0 và trước
               khi trình Sếp: lớp máy (mẫu cấm config/ai_style_patterns.json) + Opus 5.5 Med viết lại câu văn AI (giữ ý, số,
               7–12 từ/câu) -> outputs/<id>/_make/LOC_VAN_PHONG.md (trước/sau). Lời chỉ khoá sau bước này.
  3 c0         Neon soát kịch bản (script_review.py + 4 điểm hook/người mới/khán giả/CTA nhóm) -> script_review.json;
               trượt -> Opus sửa -> soát lại (tối đa 3 vòng)
  4 stills     build_episode.py --stills: giọng (1 bản/câu, chỉ đọc lại câu lệch) || ảnh (kho -> Pixabay -> AI) song song,
               ghép cảnh theo giọng, ảnh tĩnh giữa mỗi câu
  5 dry        dry_check.py — kiểm trước render (thời lượng 45–60 s, neo chữ, ô ảnh, nền tối, căn giữa, khung chỉ chữ,
               ô chờ trống); trượt -> Opus sửa file cảnh (tối đa 2 lượt), KHÔNG render
  6 render     build_episode.py --skip-tts: render Full HD + nhạc + cổng máy (run_qa)
  7 qc         Neon K5 chấm video theo docs/RUBRIC_CHECKER.md, tối đa 3 lần (lần 2–3: Opus sửa chỗ bị nêu -> dựng lại
               -> chấm lại, nhắc Neon soi các giây đã sửa); giữ bản điểm cao nhất
  8 report     outputs/<id>/_make/BAO_CAO.md: đường dẫn FINAL, điểm, bảng ảnh 1 khung/giây, điểm còn tồn đọng
Mức model (Đợt 3, Sếp chốt 20/12/2026): Neon Med cho nghiên cứu / C0 / chấm K5 — mỗi bước 1 biến (VH_NEON_MODEL_RESEARCH,
VH_NEON_MODEL_C0, VH_NEON_MODEL_QC; mặc định gemini-4-neon-medium, xem scripts/neon.py STEP_MODELS); Claude luôn --effort medium
(VH_CLAUDE_EFFORT đổi được): MỌI lệnh claude đều là Opus 5.5 (`--model opus`) — viết, sửa sau C0, sửa sau kiểm trước
render / cổng máy / QC (Sếp chốt 20/12/2026 sau tnt04: KHÔNG dùng Sonnet ở bất kỳ khâu nào).
Trần tạm (mục F): > 90 phút, > 3 lần QC, > 10 ảnh AI/tập -> DỪNG, báo.
Thoát: 0 xong (QC đạt) · 1 xong nhưng QC chưa đạt sau 3 lần · 2 cần người viết (Opus không chạy được) · 3 C0 trượt 3 vòng
       · 4 kiểm trước render trượt 2 lượt · 5 vượt trần · 6 lỗi Neon (4 = đăng nhập/hạn mức: báo Sếp, không lách) · 7 lỗi dựng
"""
import argparse
import hashlib
import json
import os
import re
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
BANNED_CARDS = ("kinetic", "question")  # Worker B 19/12/2026 (types.ts, dry_check D8)
CAP_GATE_FIX = 2  # Opus fix + rebuild rounds when machine gates fail (no Neon)
CAP_USD = float(os.environ.get("VH_CAP_USD", "7"))  # spec_A2 việc 6: Claude ≤ 7 USD/tập
CAP_C0 = 3  # Đợt 3: C0 Neon Med tối đa 3 vòng
CLAUDE_EFFORT = os.environ.get("VH_CLAUDE_EFFORT", "medium")  # Đợt 3: Claude --effort medium
CLAUDE_MODEL = "opus"  # Sếp chốt 20/12/2026 (sau tnt04): mọi khâu dùng Opus 5.5 Med, KHÔNG Sonnet


# ---------------------------------------------------------------- state / log
class Run:
    def __init__(self, ep_id: str, resume: bool):
        self.id = ep_id
        import active
        active.use(ep_id)  # thư mục làm việc riêng của tập (chạy 2–3 tập cùng lúc không đè nhau) — tiến trình con kế thừa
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
    try:  # lọc văn phong AI, lớp máy (config/ai_style_patterns.json) — Opus viết lại ở bước 2b trước C0
        from ai_style import scan as style_scan
        errs += [f"cảnh báo: văn phong AI câu {h['cau']}: «{h['match']}» — {h['why']}" for h in style_scan(lines)]
    except Exception as e:  # noqa: BLE001
        errs.append(f"cảnh báo: ai_style lỗi {type(e).__name__}: {e}")
    if est is not None and not (45 <= float(est) <= 60):
        errs.append(f"độ dài ước lượng {float(est):.1f} s ngoài 45–60 s ({len(lines)} câu)")
    banned = sorted({f"{c.get('type')} ({c.get('key')})" for seg in ep.get("segments", []) for ph in seg.get("phrases", [])
                     for c in (ph.get("cards") or []) + (ph.get("addCards") or []) if c.get("type") in BANNED_CARDS})
    # episodes made before these rules: an episode with a fingerprint (finished) keeps its cards; one whose words already
    # passed C0 keeps its words (word lock) — both only warn, so a cache re-run still builds
    old_ep = (ep_path.parent / "fingerprint.json").exists()
    try:
        from script_review import check as c0_check
        c0_ok = c0_check(ep_path)[0]
    except Exception:  # noqa: BLE001
        c0_ok = False
    if banned:
        errs.append(f"{'cảnh báo: ' if old_ep else ''}thẻ không được dùng (chữ to trên nền trơn, không hình): {', '.join(banned)}"
                    " — đổi sang thẻ có hình (docs/BANG_THE_CANH.md)")
    errs += [e if e.startswith("cảnh báo") or not (c0_ok or old_ep) else "cảnh báo: (lời đã qua C0) " + e
             for e in lint_words(ep, lines, lint)]
    errs += lint_numbers(ep, ep_path.parent)
    from subject_rule import subject_issues  # "subject" chỉ 1 vật chính (Sếp duyệt 20/12/2026, tnt04b): cảnh báo, máy tự rút gọn
    errs += subject_issues(ep)
    n_ai = len(ai_images(ep))
    if n_ai > CAP_AI_IMG:
        errs.append(f"{n_ai} ảnh AI > trần {CAP_AI_IMG}/tập — thay bằng thẻ dữ liệu / ảnh kho / Pixabay")
    return errs


# ---------------------------------------------------------------- machine lint before C0 (spec_A2 việc 3)
WORDS_MIN, WORDS_MAX = 7, 12


def lint_words(ep: dict, lines: list[str], lint: dict) -> list[str]:
    """sentence length 7–12 words (the last CTA line may be up to 14), words the voice cannot say
    (config/tts_lexicon.json 'avoid' = error, 'fallback' = warning; config/vieneu_hard_words.json = error)"""
    from vi_text import lexicon_hits
    errs = []
    n = len(lines)
    bad = [f"câu {i + 1} ({len(t.split())} từ)" for i, t in enumerate(lines)
           if not (WORDS_MIN <= len(t.split()) <= (14 if i == n - 1 else WORDS_MAX))]
    if bad:
        errs.append(f"câu ngoài {WORDS_MIN}–{WORDS_MAX} từ: {', '.join(bad)}")
    for i, t in enumerate(lines):
        for e in lexicon_hits(t):
            if e["when"] == "avoid":
                errs.append(f"câu {i + 1}: giọng không đọc được «{e['word']}» (config/tts_lexicon.json) — đổi lời: {' / '.join(e.get('use_instead') or [])}")
            else:
                errs.append(f"cảnh báo: câu {i + 1}: «{e['word']}» hay bị đọc sai — nên dùng {' / '.join(e.get('use_instead') or [])}"
                            f" (nếu giữ, giọng tự đọc lại bằng cách viết «{e.get('tts')}»)")
    for h in lint.get("vieneu_hard_words", []):
        errs.append(f"từ VieNeu hay đọc sai «{h['word']}» (docs/VIENEU_TU_KHO.md) — dùng: {' / '.join(h.get('use_instead') or [])}")
    return errs


_NUM_WORDS = {"không", "một", "mốt", "hai", "ba", "bốn", "tư", "năm", "lăm", "sáu", "bảy", "tám", "chín", "mười", "mươi",
              "trăm", "nghìn", "ngàn", "triệu", "tỷ", "tỉ", "linh", "lẻ", "rưỡi"}
_NUM_BIG = {"mười", "mươi", "trăm", "nghìn", "ngàn", "triệu", "tỷ", "tỉ"}


def _digits(s: str) -> list[str]:
    import re
    return [re.sub(r"[.,](?=\d{3}\b)", "", m).replace(",", ".") for m in re.findall(r"\d[\d.,]*\d|\d", s)]


def _card_texts(card, example=False):
    """(text, is_example) of every string in a card; a card whose label/title says VÍ DỤ is an example"""
    if isinstance(card, dict):
        ex = example or any("VÍ DỤ" in str(card.get(k, "")).upper() for k in ("label", "title", "badge", "eyebrow"))
        for k, v in card.items():
            if k in ("key", "type", "image", "src", "logo", "icon", "tone", "pillTone", "at", "newAt", "afterAt", "amountAt",
                     "totalAt", "typeAt", "heartAt", "followAt", "circleAt", "highlightAt", "noteAt", "num", "heartTarget", "reason"):
                continue
            yield from _card_texts(v, ex)
    elif isinstance(card, list):
        for v in card:
            yield from _card_texts(v, example)
    elif isinstance(card, str):
        yield card, example


def lint_numbers(ep: dict, ep_dir: Path) -> list[str]:
    """every number on screen must occur in research.json (except on cards marked VÍ DỤ, and dates/years of the
    law that research quotes); numbers in the spoken text are compared through their spoken form (warning)"""
    rj = ep_dir / "research.json"
    if not rj.exists():
        return []
    from vi_text import expand_numbers, tokenize
    research = rj.read_text(encoding="utf-8")
    src_digits = set(_digits(research))
    errs, seen = [], set()
    for si, seg in enumerate(ep.get("segments", [])):
        for ph in seg.get("phrases", []):
            for card in (ph.get("cards") or []) + (ph.get("addCards") or []):
                if set(card) == {"key"}:
                    continue
                for txt, example in _card_texts(card):
                    for d in _digits(txt):
                        base = d.split(".")[0] if d.endswith(".0") else d
                        if example or base in src_digits or len(base) <= 1 or (base, txt) in seen:
                            continue
                        seen.add((base, txt))
                        errs.append(f"số trên màn «{txt}» ({card.get('key')}): «{d}» không có trong research.json — "
                                    "dùng số có nguồn, hoặc ghi \"VÍ DỤ\" ở label/title của thẻ nếu là số minh hoạ")
    # spoken numbers: runs of number words with a big unit, compared with the spoken forms of research numbers
    spoken_src = set()
    for d in src_digits:
        for v in expand_numbers([d.replace(".", ",")])[:4]:
            spoken_src.add(" ".join(v))
    lines = [ph["text"] for seg in ep.get("segments", []) for ph in seg.get("phrases", [])]
    for i, t in enumerate(lines):
        toks, run = tokenize(t), []
        for w in toks + [""]:
            if w in _NUM_WORDS:
                run.append(w)
                continue
            if len(run) >= 2 and _NUM_BIG & set(run):
                s = " ".join(run)
                if not any(s in x or x in s for x in spoken_src if len(x.split()) >= 2):
                    errs.append(f"cảnh báo: câu {i + 1}: số đọc «{s}» không khớp số nào trong research.json — nếu là số minh hoạ, "
                                "lời phải nói rõ là ví dụ")
            run = []
    return errs


def ai_images(ep: dict) -> list[str]:
    """image slots that would be DRAWN by gen_image (no file yet, no stock words, no official web picture)"""
    out = []
    pub = ROOT / "remotion-app" / "public"
    for seg in ep.get("segments", []):
        for ph in seg.get("phrases", []):
            for card in (ph.get("cards") or []) + (ph.get("addCards") or []):
                for spec in [card.get("image")] + [(card.get(sd) or {}).get("image") for sd in ("left", "mid", "right", "before", "after")]:
                    if spec and not spec.get("pixabay") and not (spec.get("webSrc") or {}).get("url") and spec.get("src") \
                            and not (pub / spec["src"]).exists():
                        out.append(spec["src"])
    return out


def script_sha(ep_path: Path) -> str:
    from script_review import load_episode, script_sha as sha
    return sha(load_episode(ep_path)[0])


# ---------------------------------------------------------------- Opus writer
WRITER_STATIC = """Bạn là NGƯỜI VIẾT kịch bản + file cảnh cho kênh video linh vật "Kiến thức Ecom" (Facebook Reels dọc 9:16,
giọng VieNeu "Hải Đăng" 1,04×, linh vật cú luật sư). Bạn CHỈ được sửa file trong `episodes/<id>/` của tập được giao (chủ yếu
`episode.json`). KHÔNG sửa code, docs, config. KHÔNG đọc code dựng cảnh (`remotion-app/src/**`, `scripts/compose_scene.py`):
mọi loại thẻ và trường đã có ở BẢNG THẺ CẢNH bên dưới. Không bịa số liệu: mọi con số/khẳng định phải có mã nguồn trong
`episodes/<id>/BRIEF.md` / `research.json`; điều gì nằm ở mục "KHÔNG được nói" thì không nói. Số minh hoạ -> trên thẻ ghi "VÍ DỤ".

Luật file cảnh (giữ khung chuẩn, chỉ thay dữ liệu):
- Giữ nguyên các trường kênh như mẫu `examples/tnt04b_ban_etsy_tu_viet_nam/episode.json` (tập chuẩn Sếp chấm 9/10; chỉ đọc PHẦN ĐẦU file mẫu để lấy các
  trường kênh): schema 2, layout "sections", channelName, channelTagline, voice "Hải Đăng", voiceTempo 1.04, bgmFile,
  signTextLines, tailHoldSec 1.5. Đặt "voiceTakes": 1, "voiceRetakes": 2, "validNumbers": [mọi chuỗi số hiện trên màn hình].
- Thời lượng ~50 s (cổng 45–60 s): 15–17 câu, MỖI CÂU 7–12 TỪ (câu CTA cuối ≤ 14), 1 ý chính/câu, ~4,7 từ/giây, pauseAfter
  0,15–0,25 s. Số đọc bằng chữ ("mười phần trăm").
- Mỗi phần (segment) mở bằng thẻ "header" num "01".."04", tiêu đề trung tính KHÔNG lộ đáp án; trong 1 phần chỉ dựng dần.
- Khái niệm trừu tượng (thuế, phí, tỉ lệ, luật) -> thẻ dữ liệu, không ảnh stock. Ảnh chỉ cho đồ vật cụ thể; mỗi ảnh dùng 1 lần.
  Ảnh phải CHÂN THỰC, RÕ (Sếp chốt 20/12/2026). Thứ tự nguồn: kho kênh (lệnh tìm ở dưới) -> "pixabay": "<từ khoá tiếng Anh>"
  (+ "pixabayAlt"; máy tìm cả Pixabay lẫn Pexels) -> nguồn thật trên mạng: "webSrc": {{"url": "<link ảnh>", "page": "<trang>",
  "author": "...", "license": "<giấy phép / cơ sở dùng, BẮT BUỘC>"}} cho logo thật, ảnh giao diện thật, ảnh trang chính thức;
  Wikimedia Commons máy tự tìm bằng từ khoá (chỉ CC0/PD/CC BY/BY-SA, tự ghi credit) -> ảnh AI chỉ khi không có cách khác:
  "src": "episodes/<id>/ai_<ten>_<4x5|16x9|1x1>.jpg" + "draw" (tả 1 cảnh chụp thật, 1 vật chính) — TỐI ĐA {cap_ai} ảnh AI.
  "subject" = MỘT vật chính đơn giản ảnh kho chụp được (vd "một hộp carton"), KHÔNG ghi bối cảnh / chất liệu / đạo cụ
  ("trên bàn gỗ", "buộc dây gai") và KHÔNG gộp 3–4 món vào 1 ô: người chấm ảnh đòi đủ từng chi tiết trong subject
  (tnt04: 0/8 ô có ảnh thật; chỉ nới subject -> 3/8 qua). Điều cấm để ở "forbid". Từ khoá ngắn 2–3 từ tiếng Anh.
  ĐÚNG: "nến thơm", "một hộp carton", "thẻ ngân hàng". SAI: "nến thơm trên bàn gỗ buộc dây gai", "len đan + gốm + vòng hạt".
  Tối đa 5 từ, không dấu phẩy / "+" / "trên" / "với" / "đặt" / "buộc"...: máy cắt bỏ phần sau các chữ đó khi tìm + chấm ảnh
  (scripts/subject_rule.py) và --validate cảnh báo.
  Logo thật lấy bằng scripts/fetch_logo.py và PHẢI commit vào remotion-app/public/logos/ (+ credits.json), không để
  chỉ trên 1 máy/worktree (tnt04b: lần dựng đầu hỏng vì thiếu logos/etsy.svg).
  Mọi ô ảnh có "aspect", "meaning", "forbid" (người, bàn tay, khuôn mặt, chữ tiếng Anh, chữ đọc được, logo thương hiệu, watermark).
- Dáng cú ("pose") khớp nghĩa câu: khẳng định -> pointing (CẤM curious); đối lập gây sốc -> shocked; câu hỏi -> curious; soi số ->
  magnifier; giải pháp -> eureka; kêu gọi bình luận -> sign; cảnh báo -> warning; chốt luật -> gavel; trích luật -> book;
  khuyên làm -> thumbsup; lỗ vốn -> sad; thành công -> celebrate. Không lặp 1 dáng quá 3 câu liền.

VĂN PHONG (Sếp chốt 20/12/2026): viết như người Việt nói chuyện với bạn (khẩu ngữ: nhé, luôn, cỡ, tầm; xưng "bạn"). KHÔNG mở câu
bằng "Bước một:", "Ví dụ:", "Nhưng", "Thực tế,", "Hãy cùng", "Bạn có biết"; không "Không chỉ… mà còn", "Điều quan trọng là",
"Tóm lại", "X là hệ thống/nền tảng…", liệt kê kiểu thẻ "X: a, b, c"; không "vô cùng", "cực kỳ quan trọng", "hành trình",
"bí quyết", "chìa khoá" (đủ danh sách: config/ai_style_patterns.json). Sau mỗi lần bạn viết/sửa lời, bước 2b lọc văn phong
(máy + Opus) chạy trước C0 và có thể viết lại câu.

LUẬT VIẾT KỊCH BẢN — DNA của kênh (Sếp duyệt 20/12/2026, đủ ở docs/DNA.md; C0 soát các luật này):
1. Hook là câu người mới thắc mắc, viết như câu nói (vd "Ở Việt Nam mà bán hàng cho khách Mỹ được không?"); câu 2 trả lời ngay.
2. Nói như người thật, xưng "bạn", khẩu ngữ (nhé, luôn, cỡ, tầm). Cấm mở câu "Bước một:", "Ví dụ:", "Nhưng", "Thực tế,";
   cấm định nghĩa kiểu sách, liệt kê kiểu thẻ.
3. Giải thích thuật ngữ bằng VIỆC người xem phải làm, không định nghĩa ("LLC là pháp nhân…" -> "Bạn lập 1 công ty nhỏ ở Mỹ…").
4. Mạch theo thứ tự làm thật, nối tự nhiên: "Đầu tiên…", "Xong thì…", "Có đơn thì…", "Nên…".
5. Số trong lời đọc tròn, dễ nhớ, quy ra tiền thật ("tầm 21 đô", "cỡ 15%"); số chi tiết chỉ để trên màn hình / caption.
6. Chỉ nói ý đã kiểm trên nguồn chính thức (BRIEF / research.json), soát cả phí ẩn; KHÔNG bịa số ở đâu, kể cả số trên màn hình.
7. Rủi ro nói nhẹ mà cụ thể, không doạ.
8. Lời mời cuối tối đa 2 câu: lợi ích + "vào nhóm ở bình luận", "có cao thủ chỉ / giải đáp"; mỗi video một câu khác; không đọc
   tên nhóm.
9. 15–17 câu, mỗi câu 7–12 từ, ~50 giây, 1 ý chính.
10. KHÔNG hướng dẫn lách (mượn giấy tờ, tài khoản ảo, shop phụ, IP giả).

KHÁN GIẢ, HOOK, NGƯỜI MỚI, CTA (Đợt 3, Sếp duyệt 20/12/2026 — C0 chấm cả 4 điểm này):
- Khán giả: người Việt làm ecom quốc tế (Amazon, Etsy, Shopify, TikTok Shop US, POD, dropship), doanh nghiệp xuyên biên giới,
  game/app, SaaS, doanh nghiệp kinh doanh quốc tế. Ví dụ, sàn, tiền theo Mỹ (đô la Mỹ, đọc "đô"). KHÔNG lấy ví dụ Shopee /
  TikTok Shop Việt Nam / chợ, shop trong nước.
- Hook: 1–2 câu đầu CỰC MẠNH — nỗi đau cụ thể (mất tiền, bị khoá tài khoản, bị phạt) hoặc con số bất ngờ CÓ NGUỒN — đủ để người
  xem ở lại tới hết. Không chào hỏi, không giới thiệu kênh, không mở bằng câu chung chung.
- Người mới cũng hiểu: thuật ngữ nào (tiếng Anh hay tiếng Việt chuyên ngành) cũng giải thích bằng lời thường ngay trong câu đó
  hoặc câu kế; có ít nhất 1 ví dụ thật (tình huống người bán cụ thể, số tiền minh hoạ ghi "VÍ DỤ" trên thẻ).
- CTA cuối: mời vào nhóm ở bình luận để được hỏi đáp miễn phí về thuế, LLC Mỹ (thẻ cta, pose sign). KHÔNG đọc tên nhóm, không
  hứa điều kênh không làm được. Ví dụ ý: "Hỏi miễn phí về thuế, LLC Mỹ: vào nhóm ở bình luận." Thẻ cta: "promptPill"
  "vào nhóm ở bình luận", "commentSample" 1 câu hỏi mẫu ngắn về thuế/LLC (không phải "1 · 2"), "question" là lời mời;
  typeAt/heartAt/followAt neo vào chữ trong câu CTA.

TỪ GIỌNG KHÔNG ĐỌC ĐƯỢC / HAY ĐỌC SAI (đo thật; `--validate` chặn các từ "CẤM"):
{lexicon}

Tự kiểm: `.venv/bin/python scripts/make_episode.py --validate episodes/<id>/episode.json` — sửa tới khi không còn lỗi (dòng
"cảnh báo:" nên sửa nếu hợp lý). Kiểm này gồm: JSON, ghép cảnh, chống lặp, độ dài, 7–12 từ/câu, từ cấm, số trên màn phải có
trong research.json. Trả lời cuối cùng: 3 dòng tóm tắt (số câu, ước lượng giây, số ảnh AI).

# BẢNG THẺ CẢNH
{cards}
"""

WRITER_EPISODE = """# TẬP: `{id}` — thư mục `episodes/{id}/`, "id": "{id}", "voiceSession": "{session}".
Đọc trước: `episodes/{id}/BRIEF.md`, `episodes/{id}/research.json`; khi cần: `docs/QUY_TAC_HIEU_UNG.md` (luật hiệu ứng theo nghĩa),
`docs/VIRAL_HOOKS_AND_HUMANIZER.md` (hook + khử văn AI). Lịch sử 5 tập gần nhất (KHÔNG lặp kiểu mở đầu, chuỗi cảnh, dáng cú,
CTA): {history}
{plan}"""

LOCKED_NOTE = """
LỜI ĐÃ KHOÁ (C0 đã QUA): KHÔNG đổi chữ nào trong "text" của các câu. Chỉ sửa thẻ/ảnh/mốc/dáng/hiệu ứng. Nếu một từ giọng đọc
sai, thêm "ttsText" cho câu đó (cách viết chỉ đưa vào giọng, theo bảng từ điển ở trên; phụ đề vẫn dùng "text"). Lỗi thuộc LỜI mà
máy nhận ra (độ dài câu/video, từ VieNeu khó, Neon chê lời) đã được LỌC KHỎI việc này và ghi vào báo cáo cho Sếp — đừng tìm cách
sửa chúng. Nếu một lỗi được giao CHỈ sửa được bằng cách đổi lời: KHÔNG sửa lời, ghi lý do vào `episodes/{id}/CAN_DOI_LOI.md`
(câu số mấy, vì sao, lời đề xuất) rồi dừng."""


def lexicon_text() -> str:
    from vi_text import load_lexicon
    out = []
    for e in load_lexicon():
        if e.get("when") == "avoid":
            out.append(f"- CẤM «{e['word']}» (máy nghe ra {', '.join(e.get('heard') or [])}) -> dùng: {' / '.join(e.get('use_instead') or [])}")
        elif e.get("when") == "fallback":
            out.append(f"- Tránh «{e['word']}» (nghe ra {', '.join(e.get('heard') or [])}) -> nên dùng {' / '.join(e.get('use_instead') or [])};"
                       f" nếu bắt buộc giữ, giọng tự thử cách viết {e.get('tts')}")
        elif e.get("when") == "always":
            out.append(f"- «{e['word']}» được tự viết lại «{e.get('tts')}» khi đọc (không cần làm gì)")
        else:
            out.append(f"- «{e['word']}»: đọc được" + (f"; kênh thường nói «{' / '.join(e['use_instead'])}»" if e.get("use_instead") else ""))
    hw = ROOT / "config" / "vieneu_hard_words.json"
    if hw.exists():
        ws = json.loads(hw.read_text(encoding="utf-8")).get("words", [])
        out.append("- CẤM (docs/VIENEU_TU_KHO.md): " + "; ".join(f"«{w['word']}» -> {' / '.join(w.get('use') or [])}" for w in ws))
    return "\n".join(out)


def writer_system_file() -> Path:
    """static part of the writer prompt -> --append-system-prompt-file (identical bytes every call: prompt cache)"""
    cards = (ROOT / "docs" / "BANG_THE_CANH.md").read_text(encoding="utf-8")
    txt = WRITER_STATIC.format(cap_ai=CAP_AI_IMG, lexicon=lexicon_text(), cards=cards)
    f = ROOT / "outputs" / "_cache" / f"writer_system_{hashlib.sha1(txt.encode()).hexdigest()[:10]}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        f.write_text(txt, encoding="utf-8")
    return f


def episode_text(r: "Run") -> str:
    plan = r.s.get("plan")
    ptxt = ("KẾ HOẠCH SERIES cho tập này (make_batch.py, đã chống lặp — làm đúng): " + json.dumps(plan, ensure_ascii=False)) if plan else ""
    return WRITER_EPISODE.format(id=r.id, session=f"{datetime.now():%Y-%m-%d}-{r.id[:6]}", history=history_text(), plan=ptxt) + \
        (LOCKED_NOTE.format(id=r.id) if r.s.get("locked_sha") else "")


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


def call_opus(r: Run, task: str, name: str, model: str = CLAUDE_MODEL) -> tuple[bool, str]:
    """headless Claude Opus 5.5 for every step (writing, C0 fixes, fixes after dry check / gates / QC), cwd = repo,
    may only touch episodes/<id>/ (+ run --validate / script_lint / kho ảnh). Static rules + card sheet go in the
    system prompt (same bytes every call -> prompt cache); the episode part + task go in the message. Returns (ok, text)."""
    if os.environ.get("VH_WRITER") == "manual" or not shutil.which("claude"):
        return False, "writer=manual"
    if "sonnet" in model.lower():  # Sếp chốt 20/12/2026: không Sonnet ở bất kỳ khâu nào
        raise ValueError(f"model {model!r} bị cấm — make_episode chỉ gọi Opus ({CLAUDE_MODEL})")
    sysf = writer_system_file()
    prompt = episode_text(r) + "\n\n# VIỆC LẦN NÀY\n" + task
    (r.mk / f"opus_{name}.prompt.md").write_text(f"<!-- system: {sysf.relative_to(ROOT)} · model {model} · effort {CLAUDE_EFFORT} -->\n"
                                                 + prompt, encoding="utf-8")
    allowed = ["Read", "Glob", "Grep", f"Write(episodes/{r.id}/**)", f"Edit(episodes/{r.id}/**)",
               f"Write(/{r.ep_dir}/**)", f"Edit(/{r.ep_dir}/**)",  # "//abs/path": absolute form of the same folder
               "Bash(.venv/bin/python scripts/make_episode.py --validate:*)", "Bash(.venv/bin/python scripts/script_lint.py:*)",
               "Bash(.venv/bin/python scripts/asset_library.py find:*)", "Bash(.venv/bin/python scripts/anti_repeat.py check:*)"]
    denied = ["Read(remotion-app/src/**)", f"Read(/{ROOT}/remotion-app/src/**)", "Read(scripts/compose_scene.py)",
              f"Read(/{ROOT}/scripts/compose_scene.py)", "Grep(remotion-app/src/**)", "WebFetch", "WebSearch", "Task", "Agent"]
    cmd = ["claude", "-p", "--model", model, "--effort", CLAUDE_EFFORT, "--output-format", "json", "--append-system-prompt-file", str(sysf),
           "--exclude-dynamic-system-prompt-sections", "--allowedTools", *allowed, "--disallowedTools", *denied]
    t0 = time.time()
    r.s["ai_calls"]["opus"] += 1
    try:
        p = subprocess.run(cmd, input=prompt, cwd=ROOT, capture_output=True, text=True, timeout=OPUS_TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, f"{model} quá {OPUS_TIMEOUT} s"
    (r.mk / f"opus_{name}.out.json").write_text(p.stdout or "", encoding="utf-8")
    usage = {}
    try:
        res = json.loads(p.stdout)
        text, ok = res.get("result", ""), not res.get("is_error") and p.returncode == 0
        cost, usage = res.get("total_cost_usd"), res.get("usage") or {}
    except Exception:  # noqa: BLE001
        text, ok, cost = (p.stdout or "")[-2000:] + (p.stderr or "")[-2000:], False, None
    r.s.setdefault("opus_cost_usd", 0.0)
    r.s["opus_cost_usd"] = round(r.s["opus_cost_usd"] + (cost or 0.0), 3)
    r.s.setdefault("claude_calls", []).append({"name": name, "model": model, "effort": CLAUDE_EFFORT, "sec": round(time.time() - t0), "usd": cost,
                                               "turns": (res.get("num_turns") if isinstance(locals().get("res"), dict) else None),
                                               "cache_read": usage.get("cache_read_input_tokens"),
                                               "cache_write": usage.get("cache_creation_input_tokens")})
    r.save()
    print(f"[CLAUDE {model}] {name}: {'ok' if ok else 'LỖI'} {time.time() - t0:.0f} s{f', ${cost:.2f}' if cost else ''}\n{text[-1200:]}")
    if r.s["opus_cost_usd"] > CAP_USD:
        stop(r, 5, f"chi phí Claude ~${r.s['opus_cost_usd']:.2f} > trần ${CAP_USD}/tập")
    return ok, text


def manual_stop(r: Run, task: str, name: str):
    (r.mk / f"VIEC_CAN_VIET_{name}.md").write_text(writer_system_file().read_text(encoding="utf-8") + "\n\n" + episode_text(r)
                                                   + "\n\n# VIỆC\n" + task, encoding="utf-8")
    stop(r, 2, f"cần người viết (Opus không chạy được) — bước {name}",
         f"Làm theo {r.mk / f'VIEC_CAN_VIET_{name}.md'}, sửa episodes/{r.id}/episode.json, rồi chạy lại:\n"
         f"  .venv/bin/python scripts/make_episode.py --id {r.id} --resume")


# ---------------------------------------------------------------- errors that live in the LOCKED WORDS (Sếp duyệt 20/12/2026)
# After the word lock (script_sha approved by C0) nobody may change phrases[].text in a layout pass, so an error that only a word
# change can fix is NOT blocking for dry_fix / gate_fix / qc_fix (nor the writer's own "_fix" pass): it goes to BAO_CAO as
# "lời đã khoá, chỉ báo cho Sếp" and costs no Opus fix pass (tnt04b: 3 wasted fix passes on «đều» + a 13-word approved
# sentence, ~0,5 USD). Pronunciation stays fixable (ttsText is not part of script_sha) -> G4 / "đọc sai" are NOT word errors.
LOCKED_TAG = "lời đã khoá, chỉ báo cho Sếp"
WORD_ERRORS = ("câu ngoài 7–12 từ", "từ VieNeu hay đọc sai", "độ dài ước lượng")  # validate()
_WORD_ERR_RE = re.compile(r"^câu \d+: giọng không đọc được")  # validate(): lexicon word the voice cannot say
DRY_WORD_ERRORS = ("D1 ",)  # dry_check D1 = video length, set by the locked words + voice (no layout fix)
# Neon K5 item about the words: tagged "phan": "loi" by the K5 prompt, or (older answers) asks to rewrite the words
_QC_WORD_RE = re.compile(r"(đổi|sửa|viết lại|rút gọn|rút ngắn|bỏ bớt|cắt bớt|thay)\s+(chữ\s+)?(trong\s+)?(lời|câu thoại|lời thoại|lời đọc|kịch bản)"
                         r"|lời (đọc|thoại) (quá )?(dài|lặp|sai|khó hiểu|chung chung)|kịch bản (dài|lặp|sai)", re.IGNORECASE)
_QC_VOICE_RE = re.compile(r"ttsText|retake|đọc lại|phát âm|ngữ điệu|nhép|phụ đề|thẻ|pill|ảnh|khung", re.IGNORECASE)


def is_word_error(e: str) -> bool:
    return e.startswith(WORD_ERRORS) or bool(_WORD_ERR_RE.match(e))


def is_word_dry(e: str) -> bool:
    return e.startswith(DRY_WORD_ERRORS)


def is_word_gate(name: str, g: dict) -> bool:
    """G3_length out of the 45–60 s range (the tail hold alone is a layout fix) — the only gate set by the words alone"""
    if name != "G3_length":
        return False
    rng, dur = g.get("range") or [], g.get("duration")
    return len(rng) == 2 and dur is not None and not (rng[0] <= dur <= rng[1])


def is_word_qc(x: dict) -> bool:
    if str(x.get("phan", "")).strip().lower() in ("loi", "lời"):
        return True
    if x.get("phan"):  # tagged hinh / am_thanh by Neon
        return False
    t = f"{x.get('loi') or x.get('mo_ta') or ''} {x.get('de_xuat') or ''}"
    return bool(_QC_WORD_RE.search(t)) and not _QC_VOICE_RE.search(t)


def locked_split(r: "Run", step: str, items: list, is_word) -> list:
    """locked words: drop the word items from what a fixer must fix, remember them for BAO_CAO; unlocked: unchanged"""
    if not r.s.get("locked_sha"):
        return list(items)
    word = [x for x in items if is_word(x)]
    if word:
        notes = r.s.setdefault("locked_word_notes", [])
        for x in word:
            txt = x if isinstance(x, str) else (f"{x.get('giay')}s câu {x.get('cau', '?')}: {x.get('loi') or x.get('mo_ta')}"
                                                + (f" → {x['de_xuat']}" if x.get("de_xuat") else ""))
            if not any(n["text"] == txt for n in notes):
                notes.append({"step": step, "text": txt})
        r.save()
        print(f"[MAKE] {step}: {len(word)} lỗi thuộc lời — {LOCKED_TAG} (không tốn lượt sửa)")
    return [x for x in items if not is_word(x)]


def writer(r: Run, task: str, name: str, model: str = CLAUDE_MODEL):
    """one writer call + one fix pass with the exact --validate errors (same model). After the word lock (C0 QUA) a
    change of spoken words is undone and the run stops (spec_A2 việc 4): Opus's version is kept as episode.proposed.json."""
    locked = r.s.get("locked_sha")
    t_start = time.time()
    ok, text = call_opus(r, task, name, model)
    if not ok:
        manual_stop(r, task, name)
    def hard_errs():
        return locked_split(r, name, [e for e in validate(r.ep_json) if not e.startswith("cảnh báo")], is_word_error)
    errs = hard_errs()
    if errs:  # one more pass with the exact errors (after the lock: layout errors only)
        ok, _ = call_opus(r, "File episode.json còn lỗi kiểm tự động, sửa hết:\n- " + "\n- ".join(errs), name + "_fix", model)
        errs = hard_errs()
        if errs and not locked:
            manual_stop(r, "Sửa các lỗi sau trong episode.json:\n- " + "\n- ".join(errs), name + "_fix")
    if locked:
        enforce_lock(r, name, text, t_start)


# ---------------------------------------------------------------- word lock after C0 QUA (spec_A2 việc 4)
def lock_words(r: Run):
    sha = script_sha(r.ep_json)
    if r.s.get("locked_sha") != sha:
        r.s["locked_sha"] = sha
        shutil.copy2(r.ep_json, r.mk / "episode.locked.json")
        r.save()
        print(f"[MAKE] khoá lời sau C0 QUA (script_sha {sha})")


def enforce_lock(r: Run, name: str, text: str, t_start: float):
    """after a fix in the locked phase: spoken words changed -> put the locked words back (keeping the layout edits when
    they still validate, else the whole locked file). The run stops only when the writer declared a word change
    mandatory (episodes/<id>/CAN_DOI_LOI.md written during this fix): reason -> BAO_CAO, no self re-run of C0 + voice."""
    from script_review import spoken
    req = r.ep_dir / "CAN_DOI_LOI.md"
    declared = req.exists() and req.stat().st_mtime >= t_start
    if script_sha(r.ep_json) != r.s["locked_sha"]:
        prop = r.mk / f"episode.proposed_{name}.json"
        shutil.copy2(r.ep_json, prop)
        base = json.loads((r.mk / "episode.locked.json").read_text(encoding="utf-8"))
        new = json.loads(r.ep_json.read_text(encoding="utf-8"))
        old_l, new_l = spoken(base), spoken(new)
        diff = [f"câu {i + 1}: «{a}» -> «{b}»" for i, (a, b) in enumerate(zip(old_l, new_l)) if a != b]
        if len(old_l) != len(new_l):
            diff.append(f"số câu {len(old_l)} -> {len(new_l)}")
        kept = False
        if len(old_l) == len(new_l):
            it = iter(old_l)
            for seg in new.get("segments", []):
                for ph in seg.get("phrases", []):
                    ph["text"] = next(it)
            hard = lambda: {e for e in validate(r.ep_json) if not e.startswith("cảnh báo")}  # noqa: E731
            shutil.copy2(r.mk / "episode.locked.json", r.ep_json)
            before = hard()
            r.ep_json.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
            kept = script_sha(r.ep_json) == r.s["locked_sha"] and hard() <= before  # no error the locked file did not have
        if not kept:
            shutil.copy2(r.mk / "episode.locked.json", r.ep_json)
        r.s.setdefault("lock_reverts", []).append({"step": name, "diff": diff, "proposed": str(prop),
                                                   "kept_layout": kept})
        print(f"[MAKE] KHOÁ LỜI: {name} đã đổi {len(diff)} câu -> trả về lời đã khoá "
              f"({'giữ phần sửa bố cục' if kept else 'trả cả file về bản khoá'}); bản đề xuất: {prop}")
        r.save()
    if declared:
        why = req.read_text(encoding="utf-8")[:2000]
        r.s["word_change_needed"] = {"step": name, "why": why}
        r.save()
        stop(r, 8, f"bước {name}: người sửa báo lỗi chỉ sửa được bằng đổi lời đã khoá — KHÔNG tự chạy lại C0 + thu giọng",
             f"Lý do ({req}):\n{why}\nSếp/điều phối duyệt đổi lời -> sửa episode.json rồi chạy lại với --unlock --resume.")


# ---------------------------------------------------------------- Neon
def neon_call(r: Run, name: str, prompt: str, files: list[Path], timeout: int = 1500, step: str = "qc") -> dict:
    """step: key of neon.STEP_MODELS (c0 | qc) -> model of that step (Đợt 3: mỗi bước 1 biến cấu hình)"""
    import neon
    from proc_slot import slot
    r.s["ai_calls"]["neon"] += 1
    with slot("neon"):  # ≤ VH_NEON_MAX (2) agy calls on the machine at once (make_batch.py runs episodes in parallel)
        code, res = neon.run(r.id, name, prompt, files, timeout=timeout, model=neon.model_for(step))
    if code != 0:
        msg = res["meta"].get("error_verbatim", "")[-1500:]
        stop(r, 6, f"Neon '{name}' thoát {code}" + (" (đăng nhập/hạn mức agy — báo Sếp, không lách)" if code == 4 else ""), msg)
    return res


C0_FORMAT = """

Trả về JSON:
{"verdict": "QUA" | "KHONG_QUA", "summary": "...",
 "sentences": [{"n": 1, "text": "...", "ok": true, "issues": ["..."], "fix": "câu đề xuất nếu lỗi", "sources": ["mã nguồn"]}],
 "cta_promise_ok": true, "repeated_ideas": [], "vieneu_hard_words": []}
"verdict" là "QUA" chỉ khi mọi câu ok VÀ cả 4 mục "bon_diem" đạt. Lỗi văn phong nhỏ không phải lỗi; lỗi là: số/khẳng định
không có nguồn, sai luật, sai logic ngoài đời, phép tính sai, lời hứa CTA không làm được, lặp ý, từ VieNeu khó.
Luật viết DNA của kênh (docs/DNA.md, Sếp duyệt 20/12/2026) — câu vi phạm các mục sau là LỖI ("ok": false):
hướng dẫn lách (mượn giấy tờ, tài khoản ảo, shop phụ, IP giả); số trên màn hình hay trong lời không có nguồn; lời mời cuối quá
2 câu hoặc đọc tên nhóm; câu 1 không phải câu hỏi người mới thắc mắc hoặc câu 2 không trả lời nó. Các mục sau chỉ ghi vào
"issues" (KHÔNG đánh trượt): mở câu "Bước một:", "Ví dụ:", "Nhưng", "Thực tế,"; định nghĩa kiểu sách; số lẻ khó nhớ trong lời
đọc (nên tròn, quy ra tiền thật); rủi ro nói kiểu doạ; mạch không theo thứ tự làm thật.

Chấm thêm 4 điểm (Đợt 3, Sếp duyệt) — mỗi mục {"ok": true|false, "ly_do": "...", "cau": [số câu liên quan]}:
- "hook": 1–2 câu đầu là hook cực mạnh (nỗi đau cụ thể hoặc con số bất ngờ có nguồn), giữ người xem tới hết; không chào hỏi,
  không mở chung chung.
- "nguoi_moi_hieu": người mới cũng hiểu — thuật ngữ nào cũng được giải thích bằng lời thường; có ít nhất 1 ví dụ thật.
- "khan_gia": đúng khán giả người Việt làm ecom quốc tế (Amazon, Etsy, Shopify, TikTok Shop US, POD, dropship), DN xuyên biên
  giới, game/app, SaaS; ví dụ, sàn, tiền theo Mỹ; KHÔNG ví dụ Shopee / TikTok Shop Việt Nam.
- "cta_nhom": câu cuối mời vào nhóm ở bình luận để được hỏi đáp miễn phí về thuế, LLC Mỹ; KHÔNG đọc tên nhóm.
Thêm vào JSON: "bon_diem": {"hook": {...}, "nguoi_moi_hieu": {...}, "khan_gia": {...}, "cta_nhom": {...}}"""
BON_DIEM = ("hook", "nguoi_moi_hieu", "khan_gia", "cta_nhom")


def c0(r: Run) -> dict:
    from script_review import make_prompt
    prompt = make_prompt(r.ep_json).split("## Trả kết quả")[0] + C0_FORMAT
    files = [p for p in (r.ep_dir / "BRIEF.md", r.ep_dir / "research.json", ROOT / "docs" / "VIENEU_TU_KHO.md") if p.exists()]
    files += [p for p in r.ep_dir.glob("NGUON_GOC*.md")]
    import neon
    res = neon_call(r, "c0", prompt, files, timeout=900, step="c0")
    v = res["parsed"] or {}
    bd = v.get("bon_diem") or {}
    review = {"script_sha": script_sha(r.ep_json), "writer": "claude-opus (make_episode.py)",
              "reviewer": f"neon ({neon.model_for('c0')}, make_episode.py)", "bon_diem": bd,
              "date": datetime.now().strftime("%Y-%m-%d"), "verdict": "QUA" if v.get("verdict") == "QUA" else "KHONG_QUA",
              "neon_file": str(Path(res["stem"] + ".json").relative_to(ROOT)), "summary": v.get("summary", ""),
              "sentences": v.get("sentences", []), "cta_promise_ok": v.get("cta_promise_ok"),
              "repeated_ideas": v.get("repeated_ideas", []), "vieneu_hard_words": v.get("vieneu_hard_words", [])}
    if review["verdict"] == "QUA" and any(not s.get("ok", True) for s in review["sentences"]):
        review["verdict"] = "KHONG_QUA"
    if review["verdict"] == "QUA" and any(not (bd.get(k) or {}).get("ok") for k in BON_DIEM):  # missing = not checked = fail
        review["verdict"] = "KHONG_QUA"
    (r.ep_dir / "script_review.json").write_text(json.dumps(review, ensure_ascii=False, indent=1), encoding="utf-8")
    return review


def c0_issues(rv: dict) -> str:
    bad = [s for s in rv.get("sentences", []) if not s.get("ok", True)]
    return "\n".join(f"- câu {s.get('n') or s.get('index')}: «{s.get('text')}» — {'; '.join(s.get('issues', []))}"
                     + (f" → đề xuất: {s['fix']}" if s.get("fix") else "") for s in bad) + \
        (f"\n- lặp ý: {rv['repeated_ideas']}" if rv.get("repeated_ideas") else "") + \
        (f"\n- từ VieNeu khó: {rv['vieneu_hard_words']}" if rv.get("vieneu_hard_words") else "") + \
        "".join(f"\n- {k} chưa đạt: {(rv.get('bon_diem') or {}).get(k, {}).get('ly_do', '(người soát không chấm mục này)')}"
                + (f" (câu {(rv.get('bon_diem') or {}).get(k, {}).get('cau')})" if (rv.get('bon_diem') or {}).get(k, {}).get('cau') else "")
                for k in BON_DIEM if not ((rv.get("bon_diem") or {}).get(k) or {}).get("ok"))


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
{{"ket_luan": "ĐẠT" | "TRƯỢT", "diem": <0-100>, "loi_chan": [{{"ma": "X?", "giay": <s>, "mo_ta": "...", "phan": "hinh|am_thanh|loi"}}],
 "diem_phan": {{"1": <x/15>, "2": <x/15>, "3": <x/20>, "4": <x/15>, "5": <x/10>, "6": <x/10>, "7": <x/5>, "8": <x/5>, "9": <x/5>}},
 "muc_phu": {{"nhan_ra_kenh": <0-10>, "khong_lap": <0-10>, "am_thanh_chuyen_dong": <0-10>}},
 "loi_so_lieu_ban_quyen": [{{"giay": <s>, "mo_ta": "..."}}],
 "hieu_ung_tung_cau": [{{"cau": <n>, "hop_nghia": true|false, "ghi_chu": "..."}}],
 "loi_can_sua": [{{"giay": <s>, "cau": <n>, "loi": "...", "de_xuat": "...", "phan": "hinh|am_thanh|loi"}}]}}
"phan" của mỗi lỗi: "loi" CHỈ khi phải đổi chữ trong lời đọc (phrases[].text) mới hết lỗi; phát âm / ngữ điệu / nhịp đọc là
"am_thanh" (sửa bằng cách viết cho giọng đọc); thẻ, ảnh, chữ trên màn, chuyển động là "hinh".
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
    res = neon_call(r, f"k5_r{n}", K5_PROMPT.format(id=r.id, extra=extra), [f for f in files if f.exists()], timeout=1500, step="qc")
    v = res["parsed"] or {}
    rounds = r.out / "rounds"
    rounds.mkdir(exist_ok=True)
    keep = rounds / f"r{n}.mp4"
    shutil.copy2(mp4, keep)
    if (qcd / "qc_contact_1s.jpg").exists():
        shutil.copy2(qcd / "qc_contact_1s.jpg", rounds / f"r{n}_contact_1s.jpg")
    issues = [*({"giay": x.get("giay"), "loi": f"[{x.get('ma')}] {x.get('mo_ta')}", "phan": x.get("phan")} for x in v.get("loi_chan", [])),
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
        errors = locked_split(r, "dry", res["errors"], is_word_dry)
        if not errors:  # only errors of the locked words left: not blocking (reported to Sếp), render
            print("[DRY-CHECK] chỉ còn lỗi thuộc lời đã khoá -> vẫn render (ghi báo cáo cho Sếp)")
            return
        print("[DRY-CHECK] TRƯỢT — không render:\n  " + "\n  ".join(errors))
        if not fix_left:
            stop(r, 4, "kiểm trước render trượt sau 2 lượt sửa", "\n".join(errors))
        fix_left.pop()
        t0 = time.time()
        writer(r, "Kiểm trước render (ảnh tĩnh từng câu ở outputs/{0}/_review/still_XX.jpg, lưới stills_grid.jpg) báo lỗi; "
                  "sửa episode.json (bố cục/thẻ/ảnh/mốc — lời đã khoá):\n- {1}".format(r.id, "\n- ".join(errors)),
               f"dry_fix{2 - len(fix_left)}")
        r.step("5b Opus sửa sau kiểm trước render", time.time() - t0)
        ensure_c0(r)


def style_filter(r: Run):
    """2b lọc văn phong AI for the CURRENT words (once per script_sha), before C0 / the word lock. Skipped after the lock
    and when no writer may edit (--no-fix / --writer manual)."""
    if r.s.get("locked_sha") or os.environ.get("VH_WRITER") == "manual" or not r.ep_json.exists():
        return
    sha = script_sha(r.ep_json)
    if r.s.get("style_sha") == sha:
        return
    import ai_style
    t0 = time.time()
    runs = r.s.setdefault("style_runs", [])
    hard = lambda: {e for e in validate(r.ep_json) if not e.startswith("cảnh báo")}  # noqa: E731
    rep = ai_style.run(r.ep_json, r.mk, validate_fn=hard, tag=str(len(runs) + 1))
    o = rep.get("opus") or {}
    if o.get("sec") is not None:
        r.s["ai_calls"]["opus"] += 1
        r.s["opus_cost_usd"] = round(r.s.get("opus_cost_usd", 0.0) + (o.get("usd") or 0.0), 3)
        r.s.setdefault("claude_calls", []).append({"name": f"style{len(runs) + 1}", "model": CLAUDE_MODEL, "effort": "medium",
                                                   "sec": o.get("sec"), "usd": o.get("usd"), "turns": o.get("turns"),
                                                   "cache_read": o.get("cache_read"), "cache_write": o.get("cache_write")})
    runs.append({"before": sha, "applied": len(rep["applied"]), "rejected": len(rep["rejected"]),
                 "hits_before": len(rep["hits_before"]), "hits_after": len(rep["hits_after"]), "error": rep.get("error")})
    r.s["style_sha"] = script_sha(r.ep_json)
    r.step("2b lọc văn phong AI (máy + Opus)", time.time() - t0,
           f"{len(rep['hits_before'])} mẫu máy, sửa {len(rep['applied'])} câu, từ chối {len(rep['rejected'])}, còn {len(rep['hits_after'])} mẫu"
           + (f", LỖI Opus: {rep['error'][:80]}" if rep.get("error") else ""))
    if r.s.get("opus_cost_usd", 0) > CAP_USD:
        stop(r, 5, f"chi phí Claude ~${r.s['opus_cost_usd']:.2f} > trần ${CAP_USD}/tập")


def ensure_c0(r: Run):
    """script review QUA for the CURRENT words; at most CAP_C0 (3) Neon rounds per change of words"""
    from script_review import check
    style_filter(r)  # lọc văn phong AI trước C0 / khoá lời (no-op when the words were already filtered or are locked)
    ok, msg = check(r.ep_json)
    if ok:
        lock_words(r)
        return
    if r.s.get("locked_sha"):  # words differ from the locked, reviewed ones and nobody unlocked: back to the lock
        shutil.copy2(r.mk / "episode.locked.json", r.ep_json)
        print("[MAKE] lời khác bản đã khoá mà không có --unlock -> trả về bản khoá")
        return
    for rnd in range(1, CAP_C0 + 1):
        r.cap_time()
        style_filter(r)  # after an Opus C0 fix: filter again before the next C0 round
        t0 = time.time()
        rv = c0(r)
        r.step(f"3 C0 soát kịch bản (Neon) vòng {rnd}", time.time() - t0, rv["verdict"])
        if rv["verdict"] == "QUA":
            lock_words(r)
            return
        if rnd == CAP_C0:
            stop(r, 3, f"C0 vẫn trượt sau {CAP_C0} vòng — báo Sếp", c0_issues(rv))
        t0 = time.time()
        writer(r, "Người soát độc lập (C0) báo các lỗi dưới đây. Sửa lời câu bị nêu (và thẻ hình theo câu đó) trong episode.json; "
                  "nếu thiếu nguồn thì bỏ/đổi khẳng định cho khớp BRIEF:\n" + c0_issues(rv), f"c0_fix{rnd}")
        r.step(f"3b Opus sửa theo C0 vòng {rnd}", time.time() - t0)


def gate_failures(r: Run, fixable_only: bool = False) -> tuple[str, list[str]]:
    """blocking machine gates that failed in outputs/<id>/qc/qa_report.json -> (text for the fixer, gate names).
    fixable_only: after the word lock, drop the gates only a word change can fix (reported to Sếp, see locked_split)"""
    rp = r.out / "qc" / "qa_report.json"
    if not rp.exists():
        return "(Cổng máy không chạy hết — run_qa lỗi, xem build.log; không phải lỗi file cảnh.)", ["run_qa"]
    rep = json.loads(rp.read_text(encoding="utf-8"))
    bad = {k: v for k, v in rep.get("gates", rep).items() if isinstance(v, dict) and v.get("pass") is False and v.get("blocking", True)}
    if fixable_only:
        keep = locked_split(r, "gate", [f"{k}: {json.dumps(v, ensure_ascii=False)[:300]}" for k, v in bad.items()],
                            lambda t: is_word_gate(t.split(":", 1)[0], bad[t.split(":", 1)[0]]))
        bad = {k: bad[k] for k in (t.split(":", 1)[0] for t in keep)}
    return json.dumps(bad, ensure_ascii=False)[:3500], list(bad)


GATE_HINTS = """Gợi ý theo cổng: G4 (cả 2 mô hình nghe sai 1 từ) -> thêm "ttsText" cho câu đó theo bảng từ điển; nếu từ đó nằm trong
mục CẤM thì ghi CAN_DOI_LOI.md. G16 nền tối -> bỏ tone dark. G17 khung chỉ chữ -> thêm thẻ hình hiện ngay đầu câu.
G18 lệch tâm -> mục đầu của thẻ dựng dần hiện ngay, các mục sau cách ≤ 1,5 s (hoặc đổi sang thẻ không dựng dần). G19 ô chờ trống
-> bỏ ô kết quả chờ (calc dùng morphFrom / đổi sang invoice). G15 số sai -> số trên thẻ khớp lời + validNumbers. Mốc giây ở
`outputs/{id}/_work/timing.json` / `outputs/{id}/_active/timings.json`; ảnh 1 khung/giây `outputs/{id}/qc/qc_contact_1s.jpg`."""


def gate_fix(r: Run) -> bool:
    """machine gates failed: Opus fixes the scene file (words locked), no Neon is spent on a blocked render.
    False (no Opus call, no fix pass spent) when every failed gate lives in the locked words."""
    txt, names = gate_failures(r, fixable_only=True)
    if not names:
        r.s["pending_gate_fix"] = False
        r.save()
        return False
    k = r.s.get("gate_fixes", 0) + 1
    t0 = time.time()
    writer(r, f"Video dựng xong nhưng CỔNG MÁY chặn ({', '.join(names)}). Sửa episode.json cho qua cổng, giữ nguyên phần đã tốt:\n"
              f"{txt}\n{GATE_HINTS.format(id=r.id)}\nNếu lỗi nằm trong code cảnh mẫu (renderer), KHÔNG sửa code: ghi vào "
              f"episodes/{r.id}/LOI_KY_THUAT.md.", f"gate_fix{k}")
    r.s["gate_fixes"] = k
    r.s["pending_gate_fix"] = False
    r.step(f"6b Opus sửa theo cổng máy lượt {k} ({', '.join(names)})", time.time() - t0)
    ensure_c0(r)
    return True


def qc_fix(r: Run, q: dict) -> bool:
    """Opus fixes exactly what Neon K5 reported (words locked -> layout/cards only). False (no Opus call, no fix pass spent)
    when every reported issue lives in the locked words: they go to BAO_CAO for Sếp."""
    n = q["round"]
    issues = locked_split(r, f"qc{n}", q["issues"], is_word_qc)
    if not issues:
        r.s["fixed_after_qc"] = n
        r.save()
        return False
    t0 = time.time()
    writer(r, f"Neon chấm lần {n}: {q['diem']}/100. Sửa ĐÚNG các chỗ bị nêu trong episode.json (giữ nguyên phần đã tốt). "
              "Chữ tràn/cắt khung -> rút ngắn chữ trên thẻ hoặc đổi sang thẻ khác hợp hơn. Lỗi nằm ở LỜI -> ghi CAN_DOI_LOI.md, "
              "không sửa lời:\n" +
           "\n".join(f"- {x.get('giay')}s câu {x.get('cau', '?')}: {x.get('loi') or x.get('mo_ta')}"
                     + (f" → {x['de_xuat']}" if x.get("de_xuat") else "") for x in issues) +
           f"\nNếu lỗi nằm trong code cảnh mẫu (renderer), KHÔNG sửa code: ghi vào episodes/{r.id}/LOI_KY_THUAT.md.",
           f"qc_fix{n}")
    r.s["fixed_after_qc"] = n
    r.step(f"7b Opus sửa sau QC lần {n}", time.time() - t0)
    ensure_c0(r)
    return True


# ---------------------------------------------------------------- report
def write_report(r: Run, stopped: str = ""):
    qcs = r.s.get("qc", [])
    best = max(qcs, key=lambda q: (q.get("gates_ok", False), q.get("diem") or 0), default=None)
    L = [f"# BÁO CÁO make_episode — {r.id}", f"- Lúc: {datetime.now():%Y-%m-%d %H:%M} · tổng thời gian luồng: {r.s.get('elapsed_sec', 0) / 60:.1f} phút"
         f" · lượt gọi AI: Neon {r.s['ai_calls']['neon']}, Claude {r.s['ai_calls']['opus']}"
         + (f" (~${r.s.get('opus_cost_usd', 0):.2f})" if r.s.get("opus_cost_usd") else "")]
    if stopped:
        L.append(f"- **DỪNG:** {stopped}")
    if r.s.get("word_change_needed"):
        w = r.s["word_change_needed"]
        L += [f"- **CẦN ĐỔI LỜI (lời đã khoá sau C0, chờ Sếp/điều phối duyệt):** bước {w['step']}", "", "```", w["why"], "```"]
    for lr in r.s.get("lock_reverts", []):
        L.append(f"- Khoá lời: bước {lr['step']} đã đổi {len(lr['diff'])} câu -> trả về lời khoá"
                 f" ({'giữ phần sửa bố cục' if lr['kept_layout'] else 'trả cả file'}); đề xuất: file://{lr['proposed']}")
    if r.s.get("locked_word_notes"):
        L += ["", f"## Lỗi thuộc lời — {LOCKED_TAG} (lời khoá script_sha {r.s.get('locked_sha')}, không tốn lượt sửa)"]
        L += [f"- [{x['step']}] {x['text']}" for x in r.s["locked_word_notes"]]
        L.append("")
    vr = r.out / "_work" / "voice_report.json"
    if vr.exists():
        try:
            v = json.loads(vr.read_text(encoding="utf-8"))
            sm = v.get("summary", v)
            if sm.get("voice_sec") is not None:
                L.append(f"- Giọng: {sm.get('voice_sec')} s, {sm.get('takes_total')} bản đọc / {sm.get('sentences_reread')} câu đọc lại,"
                         f" {sm.get('asr_calls')} lượt chép lời")
            for x in sm.get("need_script_change") or []:
                L.append(f"- **Giọng — cần đổi lời/thêm từ điển:** {x}")
        except Exception:  # noqa: BLE001
            pass
    if (r.mk / "LOC_VAN_PHONG.md").exists():
        sr = (r.s.get("style_runs") or [{}])[-1]
        L.append(f"- Lọc văn phong AI: {len(r.s.get('style_runs', []))} lượt, lượt cuối sửa {sr.get('applied', 0)} câu, "
                 f"còn {sr.get('hits_after', 0)} mẫu máy · file://{r.mk / 'LOC_VAN_PHONG.md'}")
    cc = r.s.get("claude_calls", [])
    if cc:
        L.append("- Claude: " + ", ".join(f"{c['name']} {c['model']} ${c['usd'] or 0:.2f}" for c in cc))
    if not qcs and r.s.get("last_candidate"):
        L.append(f"- Bản ứng viên (cổng máy trượt {r.s.get('gate_fail')}, chưa chấm Neon): file://{r.s['last_candidate']}")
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
    ap.add_argument("--qc-on-gate-fail", action="store_true", help="vẫn gọi Neon khi cổng máy trượt (mặc định: sửa + dựng lại trước)")
    ap.add_argument("--unlock", action="store_true", help="bỏ khoá lời (Sếp/điều phối đã duyệt đổi lời): C0 + thu giọng lại")
    ap.add_argument("--until", choices=["c0", "stills"], help="dừng sau bước này (make_batch.py pha A/B: Cổng Boss 1)")
    ap.add_argument("--plan", help="JSON kế hoạch series cho tập (make_batch.py: hookType, bgm, bộ cảnh)")
    ap.add_argument("--dry-warn", action="store_true", help="kiểm trước render chỉ cảnh báo (chỉ dùng kèm --no-fix cho tập cũ)")
    a = ap.parse_args()
    if a.validate:
        import active
        active.use(Path(a.validate).resolve().parent.name)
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
    if a.unlock and r.s.get("locked_sha"):
        r.s.setdefault("unlocks", []).append(r.s.pop("locked_sha"))
        r.s.pop("word_change_needed", None)
        print("[MAKE] --unlock: bỏ khoá lời — lời mới phải qua C0 lại, giọng thu lại")
    if a.plan:
        r.s["plan"] = json.loads(a.plan)
    r.save()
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
    if a.until == "c0":
        r.save()
        write_report(r, stopped="dừng theo --until c0 (chờ Cổng Boss 1)")
        sys.exit(0)

    # 4-7 build -> machine gates (fix + rebuild, no Neon) -> Neon QC (spec_A2 việc 5)
    fix_left = [1, 1]
    n = len(r.s["qc"])
    while n < min(a.max_qc, CAP_QC):
        if r.s["qc"] and r.s["qc"][-1]["pass"]:
            break
        if r.s.get("pending_gate_fix"):
            if a.no_fix or r.s.get("gate_fixes", 0) >= CAP_GATE_FIX:
                break
            if not gate_fix(r):  # every failed gate lives in the locked words: nothing to rebuild, report to Sếp
                r.s["gate_word_only"] = True
                break
        elif r.s["qc"] and r.s.get("fixed_after_qc") != len(r.s["qc"]):  # also after a --resume that stopped mid-fix
            if a.no_fix:
                break
            if not qc_fix(r, r.s["qc"][-1]):  # only word issues left: same video would be re-rendered -> stop, best stands
                break
        stills_and_dry(r, fix_left)
        r.cap_time()
        t0 = time.time()
        rc = build(r, "render")
        gates_ok = rc == 0
        r.step("6 render + nhạc + cổng máy", time.time() - t0, "cổng qua" if gates_ok else f"cổng TRƯỢT (rc {rc})")
        mp4 = r.out / f"{r.id}-FINAL.mp4" if gates_ok else r.out / "_work" / f"{r.id}-candidate.mp4"
        if not mp4.exists():
            stop(r, 7, f"không có video sau render (rc {rc}, xem {r.mk / 'build.log'})")
        if not gates_ok and not a.qc_on_gate_fail:
            r.s["pending_gate_fix"] = True
            r.s["last_candidate"] = str(mp4)
            r.s["gate_fail"] = gate_failures(r)[1]
            r.save()
            print(f"[MAKE] cổng máy trượt {r.s['gate_fail']} -> sửa + dựng lại, KHÔNG gọi Neon")
            r.cap_time()
            continue
        r.s["pending_gate_fix"] = False
        n += 1
        t0 = time.time()
        q = qc(r, n, mp4, gates_ok)
        r.step(f"7 QC Neon K5 lần {n}", time.time() - t0, f"{q['diem']} điểm, {'ĐẠT' if q['pass'] else 'chưa đạt'}")
        if q["pass"] or n >= min(a.max_qc, CAP_QC) or a.no_fix:
            break
        r.cap_time()
    if not r.s["qc"]:
        r.done("finished", True)
        write_report(r, stopped=(f"cổng máy trượt {r.s.get('gate_fail')} chỉ vì lời đã khoá ({LOCKED_TAG}) — chưa gọi Neon"
                                 if r.s.get("gate_word_only") else
                                 f"cổng máy vẫn trượt {r.s.get('gate_fail')} sau {r.s.get('gate_fixes', 0)} lượt sửa — chưa gọi Neon"))
        sys.exit(1)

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

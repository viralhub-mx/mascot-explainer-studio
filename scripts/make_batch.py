#!/usr/bin/env python3
"""
make_batch.py — LÀM CẢ LÔ TẬP bằng make_episode.py (spec_A2 việc 7, Sếp duyệt đợt 2, 19/12/2026).

  python scripts/make_batch.py --batch lo01 --series tnt --topics topics.txt            pha A/B -> dừng ở Cổng Boss 1
  python scripts/make_batch.py --batch lo01 --approved [--only tnt03,tnt05]               pha C + D (sau khi Sếp duyệt kịch bản)
  python scripts/make_batch.py --batch lo01 --report                                     chỉ dựng lại trang tổng kết (pha D)

topics.txt: mỗi dòng `<episode_id> | <chủ đề>` (dòng trống / bắt đầu bằng # bỏ qua). Đợt 3: file này do scripts/topics.py
  viết (outputs/_topics/<ts>/topics.txt, 3 chủ đề Opus chọn); Sếp duyệt CHU_DE.md, xoá/sửa dòng rồi chạy pha A/B (dừng ở C0).

Pha A/B (song song, tối đa --par tập một lúc; Neon tối đa VH_NEON_MAX=2 lượt agy cùng lúc trên máy — scripts/proc_slot.py):
  kế hoạch series (kiểu mở đầu hookType, nhạc nền, bộ cảnh chính — xoay vòng, không trùng 2 tập liền trước theo
  scripts/anti_repeat.py) -> mỗi tập `make_episode.py --until c0 --plan <kế hoạch>` (nghiên cứu + viết + lint + C0)
  -> tải trước ảnh (kho -> Pixabay -> ảnh AI còn thiếu) -> outputs/_batch/<lô>/CONG_BOSS_1.html: kịch bản cả lô 1 trang.
  Dừng (thoát 10) chờ Sếp duyệt. Sếp sửa lời thì sửa thẳng episodes/<id>/episode.json rồi chạy pha C (lời đổi -> C0 lại).
Pha C (Sếp duyệt 20/12/2026: 2–3 tập cùng lúc): `--build-par N` (mặc định 2, tối đa VH_SLOTS=3) tập chạy
  `make_episode.py --id <k> --resume` cùng lúc; mỗi tập thư mục làm việc riêng (scripts/active.py), tối đa 1 render
  (khoá "render"), giọng 1 tập một lúc trong 1 phiên (khoá "voice"). `--build-par 1` = dây chuyền cũ:
  1 làn dựng chạy `make_episode.py --id <k> --resume` lần lượt từng tập (render, cổng máy, Neon QC);
  song song 1 làn giọng thu trước giọng tập k+1 (`build_audio.py --flow`, cùng thư mục bản đọc outputs/<k+1>/_work, nên
  khi làn dựng tới tập k+1 thì giọng đã có sẵn trong cache). Đọc VieNeu chỉ 1 tiến trình một lúc (proc_slot "tts").
Pha D: outputs/_batch/<lô>/TONG_KET.html — mỗi tập: video, bảng ảnh 1 khung/giây, điểm Neon, lỗi còn lại, chi phí, thời gian.
Mỗi tập chạy tiếp được riêng: `make_episode.py --id <id> --resume` (trạng thái từng tập ở outputs/<id>/_make/state.json);
chạy lại make_batch cũng bỏ qua tập đã xong pha.
Thoát: 0 xong · 10 dừng ở Cổng Boss 1 · 1 có tập lỗi/chưa đạt (xem trang tổng kết)
"""
import argparse
import html
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv" / "bin" / "python") if (ROOT / ".venv" / "bin" / "python").exists() else sys.executable
sys.path.insert(0, str(ROOT / "scripts"))

HOOKS = ["cau_hoi", "hieu_lam", "con_so", "tinh_huong"]
# body scene sets rotated across a batch (R3: ≤ 50 % body scenes shared with the 5 previous episodes)
SCENE_SETS = [
    ["flow", "invoice", "steps", "bigstat"],
    ["split", "calc", "icons", "bars"],
    ["logos", "beforeafter", "boxes", "strike"],
    ["stat", "bar_threshold", "flow", "steps"],
    ["invoice", "split", "boxes", "bigstat"],
]
HOOK_HINT = {"cau_hoi": "mở bằng 1 câu hỏi đúng nỗi đau người bán", "hieu_lam": "mở bằng 1 hiểu lầm phổ biến rồi lật lại",
             "con_so": "mở bằng 1 con số có nguồn gây giật mình", "tinh_huong": "mở bằng 1 tình huống cụ thể của người bán"}


class Batch:
    def __init__(self, name: str):
        self.dir = ROOT / "outputs" / "_batch" / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self.f = self.dir / "batch.json"
        self.s = json.loads(self.f.read_text(encoding="utf-8")) if self.f.exists() else {"name": name, "episodes": [], "log": []}
        self.lock = threading.Lock()

    def save(self):
        with self.lock:
            self.f.write_text(json.dumps(self.s, ensure_ascii=False, indent=1), encoding="utf-8")

    def ep(self, ep_id: str) -> dict:
        return next(e for e in self.s["episodes"] if e["id"] == ep_id)

    def log(self, msg: str):
        line = f"{datetime.now():%H:%M:%S} {msg}"
        print(f"[BATCH] {line}", flush=True)
        with self.lock:
            self.s["log"].append(line)
        self.save()


def read_topics(path: Path) -> list[tuple[str, str]]:
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        if "|" not in ln:
            sys.exit(f"[BATCH] dòng chủ đề thiếu '|': {ln!r} (cần `<episode_id> | <chủ đề>`)")
        i, t = (x.strip() for x in ln.split("|", 1))
        out.append((i, t))
    return out


# ---------------------------------------------------------------- series plan
def series_plan(ids: list[str]) -> dict[str, dict]:
    """hookType / bgm / body scene set per episode, rotating so no two neighbours (incl. the last finished episodes)
    share a hook type or a music track, and the scene sets differ episode to episode"""
    try:
        from anti_repeat import all_fingerprints
        prev = [f for f in all_fingerprints() if f.get("id") not in ids]
    except Exception:  # noqa: BLE001
        prev = []
    recent_hooks = [f.get("hook_type") for f in prev[-2:] if f.get("hook_type")]
    recent_bgm = [f.get("bgm") for f in prev[-2:] if f.get("bgm")]
    recent_sets = [set(f.get("body_scenes_types") or [x.split(":")[0] for x in f.get("body_scenes", [])]) for f in prev[-2:]]
    bgms = sorted(str(p.relative_to(ROOT / "remotion-app" / "public")) for p in (ROOT / "remotion-app" / "public" / "bgm").glob("*.mp3"))
    plan, hooks_seq, bgm_seq = {}, list(recent_hooks), list(recent_bgm)
    set_i = 0
    if recent_sets:  # start from the scene set least like the last episode
        set_i = min(range(len(SCENE_SETS)), key=lambda i: len(set(SCENE_SETS[i]) & recent_sets[-1]))
    for ep_id in ids:
        hook = next((h for h in HOOKS if h not in hooks_seq[-2:]), HOOKS[len(plan) % len(HOOKS)])
        hooks_seq.append(hook)
        bgm = next((b for b in bgms if b not in bgm_seq[-2:]), bgms[len(plan) % len(bgms)] if bgms else None)
        bgm_seq.append(bgm)
        scenes = SCENE_SETS[set_i % len(SCENE_SETS)]
        set_i += 1
        plan[ep_id] = {"hookType": hook, "hook_hint": HOOK_HINT[hook], "bgmFile": bgm, "the_chinh_than_bai": scenes,
                       "ghi_chu": "thân bài ưu tiên các loại thẻ này (không bắt buộc đủ cả 4); giữ \"hookType\" và \"bgmFile\" đúng kế hoạch"
                                  + ("" if len(bgms) >= 3 else f" — kho chỉ có {len(bgms)} bài nhạc, R2 chỉ cảnh báo")}
    return plan


# ---------------------------------------------------------------- phase A/B
def run_logged(cmd: list, log: Path, env: dict | None = None) -> tuple[int, float]:
    t0 = time.time()
    with log.open("a", encoding="utf-8") as fh:
        fh.write(f"\n$ {' '.join(str(c) for c in cmd)}\n")
        fh.flush()
        rc = subprocess.run([str(c) for c in cmd], cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, env=env).returncode
    return rc, time.time() - t0


def prefetch_images(ep_id: str, log: Path) -> str:
    """pictures into the library before the build: real sources (kho -> Pixabay/Pexels -> web/Wikimedia), then AI drawings still missing"""
    ep_json = ROOT / "episodes" / ep_id / "episode.json"
    try:
        from pixabay_media import resolve
        resolve(ep_json)
    except Exception as e:  # noqa: BLE001
        with log.open("a", encoding="utf-8") as fh:
            fh.write(f"[PHOTO] bỏ qua: {type(e).__name__}: {e}\n")
    rc, sec = run_logged([PY, ROOT / "scripts" / "gen_image.py", ep_json, "--missing"], log)
    return f"ảnh: rc {rc}, {sec:.0f} s"


def phase_ab(b: Batch, par: int):
    todo = [e for e in b.s["episodes"] if e.get("phase", "") in ("", "ab_failed")]
    if not todo:
        return

    def one(e: dict):
        log = b.dir / f"{e['id']}.log"
        cmd = [PY, ROOT / "scripts" / "make_episode.py", "--id", e["id"], "--topic", e["topic"], "--series", b.s["series"],
               "--until", "c0", "--plan", json.dumps(e["plan"], ensure_ascii=False), "--resume"]
        b.log(f"{e['id']}: pha A/B bắt đầu")
        rc, sec = run_logged(cmd, log)
        e["ab_rc"], e["ab_sec"] = rc, round(sec)
        if rc == 0:
            e["prefetch"] = prefetch_images(e["id"], log)
            e["phase"] = "gate1"
        else:
            e["phase"] = "ab_failed"
        b.log(f"{e['id']}: pha A/B xong rc {rc} sau {sec / 60:.1f} phút -> {e['phase']}")

    with ThreadPoolExecutor(max_workers=max(1, par)) as pool:
        list(pool.map(one, todo))


def ep_state(ep_id: str) -> dict:
    f = ROOT / "outputs" / ep_id / "_make" / "state.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def gate1_page(b: Batch) -> Path:
    from script_lint import lint_script
    rows = []
    for e in b.s["episodes"]:
        epf = ROOT / "episodes" / e["id"] / "episode.json"
        st = ep_state(e["id"])
        rv = ROOT / "episodes" / e["id"] / "script_review.json"
        verdict = json.loads(rv.read_text(encoding="utf-8")).get("verdict") if rv.exists() else "—"
        if not epf.exists():
            rows.append(f"<section><h2>{html.escape(e['id'])} — CHƯA CÓ KỊCH BẢN</h2><p>{html.escape(e['topic'])}</p>"
                        f"<p>Pha A/B: {html.escape(str(e.get('phase')))} (rc {e.get('ab_rc')}), log: {html.escape(str(b.dir / (e['id'] + '.log')))}</p>"
                        f"<p>{html.escape(str((st.get('stopped') or {}).get('msg', '')))}</p></section>")
            continue
        ep = json.loads(epf.read_text(encoding="utf-8"))
        lines = [ph["text"] for seg in ep.get("segments", []) for ph in seg.get("phrases", [])]
        est = lint_script("\n".join(lines)).get("estimated_duration_sec")
        li = "".join(f"<li>{html.escape(t)} <small>({len(t.split())} từ)</small></li>" for t in lines)
        rows.append(f"<section><h2>{html.escape(e['id'])} — C0: <b class='{'ok' if verdict == 'QUA' else 'bad'}'>{verdict}</b></h2>"
                    f"<p><b>Chủ đề:</b> {html.escape(e['topic'])}<br><b>Kế hoạch:</b> mở đầu {e['plan']['hookType']} · nhạc "
                    f"{html.escape(str(e['plan']['bgmFile']))} · thẻ chính {', '.join(e['plan']['the_chinh_than_bai'])}<br>"
                    f"<b>Ước lượng:</b> {est} s, {len(lines)} câu · Claude ~${st.get('opus_cost_usd', 0):.2f} · "
                    f"{e.get('ab_sec', 0) / 60:.1f} phút · {html.escape(e.get('prefetch', ''))}</p><ol>{li}</ol>"
                    f"<p><small>Sửa lời: episodes/{html.escape(e['id'])}/episode.json (lời đổi sẽ qua C0 lại ở pha C)</small></p></section>")
    page = b.dir / "CONG_BOSS_1.html"
    page.write_text(f"""<!doctype html><meta charset="utf-8"><title>Cổng Boss 1 — lô {html.escape(b.s['name'])}</title>
<style>body{{font:15px/1.5 system-ui;max-width:980px;margin:24px auto;background:#F5F1E8;color:#222}}section{{background:#fff;
padding:12px 18px;margin:14px 0;border-left:5px solid #CC6B49}}.ok{{color:#2a7a2a}}.bad{{color:#b02a2a}}li{{margin:2px 0}}</style>
<h1>Cổng Boss 1 — kịch bản lô {html.escape(b.s['name'])} ({len(b.s['episodes'])} tập)</h1>
<p>Lúc {datetime.now():%d/%m/%Y %H:%M}. Duyệt xong chạy: <code>python scripts/make_batch.py --batch {html.escape(b.s['name'])} --approved</code>
(chỉ một số tập: thêm <code>--only id1,id2</code>).</p>{''.join(rows)}""", encoding="utf-8")
    return page


# ---------------------------------------------------------------- phase C
def voice_warm(b: Batch, e: dict):
    """voice lane: record episode e ahead of its build (same take cache outputs/<id>/_work/audio_parts/takes)"""
    ep_json = ROOT / "episodes" / e["id"] / "episode.json"
    scratch = ROOT / "outputs" / e["id"] / "_make" / "voice_warm"
    log = b.dir / f"{e['id']}.log"
    b.log(f"{e['id']}: làn giọng — thu trước")
    rc, sec = run_logged([PY, "-u", ROOT / "scripts" / "build_audio.py", ep_json, "--flow", "--out-dir", scratch,
                          "--work-dir", ROOT / "outputs" / e["id"] / "_work"], log)
    e["voice_warm"] = {"rc": rc, "sec": round(sec)}
    b.log(f"{e['id']}: làn giọng xong rc {rc} sau {sec:.0f} s")


def build_one(b: Batch, e: dict):
    e["phase"] = "building"
    b.save()
    b.log(f"{e['id']}: làn dựng bắt đầu")
    rc, sec = run_logged([PY, ROOT / "scripts" / "make_episode.py", "--id", e["id"], "--resume"], b.dir / f"{e['id']}.log")
    e["c_rc"], e["c_sec"] = rc, round(sec)
    e["phase"] = "done" if rc in (0, 1) else "c_failed"
    b.log(f"{e['id']}: làn dựng xong rc {rc} sau {sec / 60:.1f} phút")


def build_lanes(requested: int | None) -> int:
    """số tập dựng cùng lúc: --build-par, mặc định VH_BUILD_PAR hoặc 2; không quá VH_SLOTS (máy 3 slot, gồm cả render)"""
    slots = int(os.environ.get("VH_SLOTS", "3"))
    want = requested if requested is not None else int(os.environ.get("VH_BUILD_PAR", "2"))
    return max(1, min(want, slots))


def phase_c(b: Batch, only: set[str] | None, par: int = 1):
    """par > 1: `par` tập chạy make_episode cùng lúc. Mỗi tập có thư mục làm việc riêng (scripts/active.py), nên không
    đè file nhau; máy tự xếp hàng ở 3 khoá: "render" (render + nhạc + cổng QA, tối đa VH_RENDER_SLOTS = 1), "voice"
    (cả khâu giọng của 1 tập trong 1 phiên, 1 tập một lúc) và "neon" (≤ VH_NEON_MAX). par = 1: 1 làn dựng + làn giọng thu
    trước tập kế (như cũ)."""
    eps = [e for e in b.s["episodes"] if e.get("phase") in ("gate1", "c_failed", "building") and (not only or e["id"] in only)]
    if par > 1:
        # 9router giới hạn tốc độ model nhìn ảnh (20/12/2026: 2 tập × 8 lượt cùng lúc -> 429 "rate limit", reset ~4 phút):
        # chia đều số lượt nhìn cho các tập đang chạy, trừ khi đã đặt VH_VISION_PAR
        os.environ.setdefault("VH_VISION_PAR", str(max(2, 8 // par)))
        b.log(f"pha C: {len(eps)} tập, {par} tập cùng lúc (render ≤ {os.environ.get('VH_RENDER_SLOTS', '1')}, giọng 1 tập/lúc)")
        with ThreadPoolExecutor(max_workers=par) as pool:
            list(pool.map(lambda e: build_one(b, e), eps))
        return
    warm: dict[str, threading.Thread] = {}

    def start_warm(e):
        from script_review import check
        if e["id"] in warm or e.get("voice_warm", {}).get("rc") == 0:
            return
        if not check(ROOT / "episodes" / e["id"] / "episode.json")[0]:  # words changed at Boss gate 1: C0 first, no warm-up
            return
        t = threading.Thread(target=voice_warm, args=(b, e), daemon=True)
        warm[e["id"]] = t
        t.start()

    for i, e in enumerate(eps):
        if i == 0:
            start_warm(e)
        if e["id"] in warm:
            warm[e["id"]].join()  # its own voice first (the build would redo it anyway)
        if i + 1 < len(eps):
            start_warm(eps[i + 1])  # k+1 records while k renders + QC
        build_one(b, e)
    for t in warm.values():
        t.join()


# ---------------------------------------------------------------- phase D
def report_page(b: Batch) -> Path:
    rows = []
    for e in b.s["episodes"]:
        st = ep_state(e["id"])
        qcs = st.get("qc", [])
        best = max(qcs, key=lambda q: (q.get("gates_ok", False), q.get("diem") or 0), default=None)
        out = ROOT / "outputs" / e["id"]
        if best:
            mp4 = Path(best["mp4"])
            sheet = mp4.with_name(f"r{best['round']}_contact_1s.jpg")
            head = (f"Neon <b>{best.get('diem')}</b>/100 lần {best['round']} · cổng máy {'qua' if best.get('gates_ok') else 'TRƯỢT'} · "
                    f"<b class='{'ok' if best.get('pass') else 'bad'}'>{'ĐẠT' if best.get('pass') else 'CHƯA ĐẠT'}</b>")
            media = (f"<p><a href='file://{mp4}'>video</a> · <a href='file://{out / '_make' / 'BAO_CAO.md'}'>báo cáo</a></p>"
                     + (f"<a href='file://{sheet}'><img src='file://{sheet}' loading=lazy></a>" if sheet.exists() else ""))
            issues = "".join(f"<li>{html.escape(str(x.get('giay')))}s: {html.escape(str(x.get('loi') or x.get('mo_ta')))}</li>"
                             for x in best.get("issues", []))
        else:
            cand = st.get("last_candidate")
            head = f"chưa chấm Neon — {html.escape(str((st.get('stopped') or {}).get('msg') or e.get('phase')))}"
            media = (f"<p>bản ứng viên: <a href='file://{cand}'>{html.escape(cand)}</a> (cổng trượt {html.escape(str(st.get('gate_fail')))})</p>"
                     if cand else "")
            issues = ""
        need = st.get("word_change_needed")
        rows.append(f"<section><h2>{html.escape(e['id'])}</h2><p>{html.escape(e['topic'])}</p><p>{head} · Claude ~${st.get('opus_cost_usd', 0):.2f}"
                    f" · luồng {st.get('elapsed_sec', 0) / 60:.0f} phút · Neon {st.get('ai_calls', {}).get('neon', 0)} lượt</p>"
                    + (f"<p class='bad'>CẦN ĐỔI LỜI: {html.escape(need['why'][:400])}</p>" if need else "")
                    + media + (f"<ul>{issues}</ul>" if issues else "") + "</section>")
    page = b.dir / "TONG_KET.html"
    page.write_text(f"""<!doctype html><meta charset="utf-8"><title>Tổng kết lô {html.escape(b.s['name'])}</title>
<style>body{{font:15px/1.5 system-ui;max-width:1100px;margin:24px auto;background:#F5F1E8;color:#222}}section{{background:#fff;
padding:12px 18px;margin:14px 0;border-left:5px solid #CC6B49}}img{{max-width:100%;border:1px solid #ddd}}.ok{{color:#2a7a2a}}
.bad{{color:#b02a2a}}</style><h1>Tổng kết lô {html.escape(b.s['name'])} — {datetime.now():%d/%m/%Y %H:%M}</h1>{''.join(rows)}
<h3>Nhật ký</h3><pre>{html.escape(chr(10).join(b.s['log'][-80:]))}</pre>""", encoding="utf-8")
    return page


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch", required=True)
    ap.add_argument("--series")
    ap.add_argument("--topics", type=Path)
    ap.add_argument("--par", type=int, default=3, help="số tập chạy pha A/B cùng lúc (Neon vẫn ≤ VH_NEON_MAX)")
    ap.add_argument("--approved", action="store_true", help="Sếp đã duyệt Cổng Boss 1 -> pha C + D")
    ap.add_argument("--only", help="pha C chỉ cho các tập này (id1,id2)")
    ap.add_argument("--build-par", type=int, help="pha C: số tập dựng cùng lúc (mặc định VH_BUILD_PAR hoặc 2, tối đa VH_SLOTS=3)")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if not os.environ.get("VH_MODE"):
        sys.exit("[BATCH] thiếu VH_MODE (run | edit) — xem ~/.claude/CLAUDE.md")
    b = Batch(a.batch)
    if a.report:
        print(f"[BATCH] {report_page(b)}")
        return
    if a.topics:
        if not a.series and not b.s.get("series"):
            ap.error("--series là bắt buộc khi đưa --topics")
        b.s["series"] = a.series or b.s["series"]
        topics = read_topics(a.topics)
        known = {e["id"] for e in b.s["episodes"]}
        new = [(i, t) for i, t in topics if i not in known]
        plan = series_plan([e["id"] for e in b.s["episodes"]] + [i for i, _ in new])
        for i, t in new:
            b.s["episodes"].append({"id": i, "topic": t, "plan": plan[i], "phase": ""})
        b.save()
        b.log(f"kế hoạch series: " + "; ".join(f"{e['id']}={e['plan']['hookType']}/{','.join(e['plan']['the_chinh_than_bai'])}"
                                                for e in b.s["episodes"]))
    if not b.s["episodes"]:
        ap.error("lô trống: đưa --topics")
    if not a.approved:
        phase_ab(b, a.par)
        page = gate1_page(b)
        b.log(f"CỔNG BOSS 1: {page}")
        sys.exit(10)
    phase_c(b, set(a.only.split(",")) if a.only else None, build_lanes(a.build_par))
    page = report_page(b)
    b.log(f"TỔNG KẾT: {page}")
    sys.exit(0 if all(e.get("c_rc") == 0 for e in b.s["episodes"] if e.get("phase") == "done") else 1)


if __name__ == "__main__":
    main()

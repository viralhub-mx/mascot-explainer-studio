#!/usr/bin/env python3
"""
make_batch.py — LÀM CẢ LÔ TẬP bằng make_episode.py (spec_A2 việc 7, Sếp duyệt đợt 2, 19/12/2026).

  python scripts/make_batch.py --batch lo01 --series bh --khuon v6 --topics topics.txt            pha A -> dừng ở cổng duyệt LỜI
  python scripts/make_batch.py --batch lo01 --approve-narration --approved [--only …]     Sếp duyệt lời: khoá + pha C + D
  python scripts/make_batch.py --batch lo01 --report                                     chỉ dựng lại trang tổng kết (pha D)

topics.txt: mỗi dòng `<episode_id> | <chủ đề>` (dòng trống / bắt đầu bằng # bỏ qua). Đợt 3: file này do scripts/topics.py
  viết (outputs/_topics/<ts>/topics.txt, tối đa 5 chủ đề); Sếp duyệt CHU_DE.md, xoá/sửa dòng rồi chạy pha A/B (dừng ở C0).

Pha A (song song, tối đa --par tập một lúc; Neon tối đa VH_NEON_MAX=2 lượt agy cùng lúc trên máy — scripts/proc_slot.py):
  kế hoạch series (nhạc nền, bộ cảnh chính — xoay vòng, nhạc khác 3 tập gần nhất; kiểu mở đầu do người viết chọn,
  được trùng tập trước — theo scripts/anti_repeat.py) -> mỗi tập `make_episode.py --until narration --plan <kế hoạch>` (nghiên cứu + LỜI THUYẾT MINH +
  lọc văn phong + C0 trên lời; item 37, Sếp chốt 20/12/2026) -> outputs/_batch/<lô>/CONG_BOSS_LOI.html: lời cả lô 1 trang.
  Dừng (thoát 10) chờ Sếp duyệt lời (lần duyệt 1/2; lần 2 là trước khi đăng, ngoài luồng này). Sếp sửa lời: sửa khối lời trong episodes/<id>/narration.md rồi
  chạy lại pha A (lời qua lọc + C0 lại). Duyệt: `--approve-narration` (khoá sha từng tập, `make_episode.py --approve-narration`).
  Sau khi khoá, kịch bản (chia cảnh, thẻ, ảnh) chạy tự động trong pha C, không có cổng duyệt kịch bản.
Pha C (Sếp duyệt 20/12/2026: 2–3 tập cùng lúc): `--build-par N` (mặc định 2, tối đa VH_SLOTS=3) tập chạy
  `make_episode.py --id <k> --resume` cùng lúc; mỗi tập thư mục làm việc riêng (scripts/active.py), tối đa 1 render
  (khoá "render"), giọng 1 tập một lúc trong 1 phiên (khoá "voice"). `--build-par 1` = dây chuyền cũ:
  1 làn dựng chạy `make_episode.py --id <k> --resume` lần lượt từng tập (render, cổng máy, Neon QC);
  song song 1 làn giọng thu trước giọng tập k+1 (`build_audio.py --flow`, cùng thư mục bản đọc outputs/<k+1>/_work, nên
  khi làn dựng tới tập k+1 thì giọng đã có sẵn trong cache). Đọc VieNeu chỉ 1 tiến trình một lúc (proc_slot "tts").
Pha D: outputs/_batch/<lô>/TONG_KET.html — mỗi tập: video, bảng ảnh 1 khung/giây, điểm Neon, lỗi còn lại, chi phí, thời gian.
Mỗi tập chạy tiếp được riêng: `make_episode.py --id <id> --resume` (trạng thái từng tập ở outputs/<id>/_make/state.json);
chạy lại make_batch cũng bỏ qua tập đã xong pha.
Thoát: 0 xong · 10 dừng ở cổng duyệt lời · 1 có tập lỗi/chưa đạt (xem trang tổng kết) · 9 có tập không khoá được lời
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
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv" / "bin" / "python") if (ROOT / ".venv" / "bin" / "python").exists() else sys.executable
sys.path.insert(0, str(ROOT / "scripts"))
from bang_so import BS, HO_V6, ho_v6  # noqa: E402

NHAC_KHAC = int(BS["nhac"]["khac_tap_truoc"])  # bài nhạc khác bấy nhiêu tập gần nhất
# body scene sets rotated across a batch (R3: ≤ 50 % body scenes shared with the 5 previous episodes)
SCENE_SETS = [
    ["flow", "invoice", "steps", "bigstat"],
    ["split", "calc", "icons", "bars"],
    ["logos", "beforeafter", "boxes", "strike"],
    ["stat", "bar_threshold", "flow", "steps"],
    ["invoice", "split", "boxes", "bigstat"],
]


class Batch:
    def __init__(self, name: str):
        self.dir = vh_paths.out_root() / "_batch" / name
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
# item 47 (Sếp chốt 21/12/2026): nhạc nền CHỈ lấy trong tủ nhạc đã duyệt (assets/kho/nhac.json),
# 20 % giọng như luật cũ. File mp3 và đoạn nhạc: scripts/nhac.py.
BGM_APPROVED = [b["file"] for b in json.loads((ROOT / "assets" / "kho" / "nhac.json").read_text(encoding="utf-8"))["bai"]]  # kho nhạc chung


def series_plan(ids: list[str]) -> dict[str, dict]:
    """bgm / body scene set per episode, rotating: a music track differs from the 3 previous episodes (incl. the last finished
    ones) and the scene sets differ episode to episode. No hook type: the writer picks it, repeats are allowed"""
    try:
        from anti_repeat import all_fingerprints
        prev = [f for f in all_fingerprints() if f.get("id") not in ids]
    except Exception:  # noqa: BLE001
        prev = []
    recent_bgm = [f.get("bgm") for f in prev[-NHAC_KHAC:] if f.get("bgm")]
    recent_sets = [set(f.get("body_scenes_types") or [x.split(":")[0] for x in f.get("body_scenes", [])]) for f in prev[-2:]]
    bgms = BGM_APPROVED  # item 47: chỉ tủ nhạc giấy phép rõ
    plan, bgm_seq = {}, list(recent_bgm)
    set_i = 0
    if recent_sets:  # start from the scene set least like the last episode
        set_i = min(range(len(SCENE_SETS)), key=lambda i: len(set(SCENE_SETS[i]) & recent_sets[-1]))
    for ep_id in ids:
        # bài ít dùng nhất trong các bài khác 3 tập gần nhất (trước đây luôn lấy bài đầu còn hợp lệ -> có bài không bao giờ tới lượt)
        bgm = min([b for b in bgms if b not in bgm_seq[-NHAC_KHAC:]] or bgms, key=lambda b: (bgm_seq.count(b), bgms.index(b)), default=None)
        bgm_seq.append(bgm)
        scenes = SCENE_SETS[set_i % len(SCENE_SETS)]
        set_i += 1
        plan[ep_id] = {"bgmFile": bgm, "the_chinh_than_bai": scenes,
                       "ghi_chu": "thân bài ưu tiên các loại thẻ này (không bắt buộc đủ cả 4); giữ \"bgmFile\" đúng kế hoạch"
                                  + "; khai \"khongKhi\" đúng nội dung tập, bài trong kế hoạch sai không khí thì máy tự đổi"}
    return plan


# ---------------------------------------------------------------- phase A/B
def run_logged(cmd: list, log: Path, env: dict | None = None) -> tuple[int, float]:
    t0 = time.time()
    with log.open("a", encoding="utf-8") as fh:
        fh.write(f"\n$ {' '.join(str(c) for c in cmd)}\n")
        fh.flush()
        rc = subprocess.run([str(c) for c in cmd], cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, env=env).returncode
    return rc, time.time() - t0


def phase_ab(b: Batch, par: int):
    """pha A: research + lời thuyết minh + lọc văn phong + C0 trên lời, dừng ở cổng duyệt lời (make_episode thoát 9).
    Tập đã ở cổng lời chạy lại được: lời Sếp sửa trong narration.md qua lọc + C0 lại."""
    todo = [e for e in b.s["episodes"] if e.get("phase", "") in ("", "ab_failed", "gate_loi")]
    if not todo:
        return

    def one(e: dict):
        log = b.dir / f"{e['id']}.log"
        cmd = [PY, ROOT / "scripts" / "make_episode.py", "--id", e["id"], "--topic", e["topic"], "--series", b.s["series"],
               "--until", "narration", "--plan", json.dumps({k: v for k, v in e["plan"].items() if k not in ("hookType", "hook_hint")}, ensure_ascii=False), "--resume", *(["--khuon", b.s["khuon"]] if b.s.get("khuon") else [])]
        b.log(f"{e['id']}: pha A bắt đầu")
        rc, sec = run_logged(cmd, log)
        e["ab_rc"], e["ab_sec"] = rc, round(sec)
        e["phase"] = {9: "gate_loi", 0: "loi_khoa"}.get(rc, "ab_failed")  # 9 = chờ Sếp duyệt lời, 0 = lời đã khoá từ trước
        b.log(f"{e['id']}: pha A xong rc {rc} sau {sec / 60:.1f} phút -> {e['phase']}")

    with ThreadPoolExecutor(max_workers=max(1, par)) as pool:
        list(pool.map(one, todo))


def ep_state(ep_id: str) -> dict:
    f = vh_paths.out_root() / ep_id / "_make" / "state.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def gate_loi_page(b: Batch) -> Path:
    """CỔNG DUYỆT LỜI: lời thuyết minh cả lô 1 trang (lời đọc liền, từng câu, nguồn, ước tính, C0, chi phí)"""
    import narration as nr
    import nguoi_xem as NX
    from script_lint import lint_script
    rows = []
    for e in b.s["episodes"]:
        ep_dir = ROOT / "episodes" / e["id"]
        st = ep_state(e["id"])
        nar = nr.load(ep_dir)
        if not nar:
            rows.append(f"<section><h2>{html.escape(e['id'])} — CHƯA CÓ LỜI</h2><p>{html.escape(e['topic'])}</p>"
                        f"<p>Pha A: {html.escape(str(e.get('phase')))} (rc {e.get('ab_rc')}), log: {html.escape(str(b.dir / (e['id'] + '.log')))}</p>"
                        f"<p>{html.escape(str((st.get('stopped') or {}).get('msg', '')))}</p></section>")
            continue
        lines = nr.sentences(nar)
        rv = nr.review_ok(ep_dir, nar)
        lk = nr.lock_valid(ep_dir)
        est = lint_script("\n".join(lines)).get("estimated_duration_sec")
        acc = st.get("narration") or {}
        state = (f"<b class='ok'>ĐÃ KHOÁ</b> ({html.escape(str(lk.get('approved_by')))})" if lk else
                 "<b class='ok'>C0 QUA — chờ duyệt</b>" if rv else "<b class='bad'>C0 CHƯA QUA</b>")
        doc = "".join(f"<p><b>{nr.PART_NAME.get(p['part'], p['part'])}.</b> {html.escape(' '.join(p['cau']))}</p>" for p in nar["parts"])
        ban = nr.cac_ban(nar)
        if ban:
            kd = nr.khuyen_dung(nar)
            doc = "<p><b>Câu mở đầu, chọn 1:</b></p><ol>" + "".join(
                f"<li>{html.escape(' '.join(x['cau']))} <small>({html.escape(nr.KIEU.get(x.get('hookType'), '?'))}; người xem thử: {html.escape(NX.ket_luan(ep_dir, nar, i))}){' <b>khuyên dùng</b>' if i == kd else ''}"
                f"{' <b class=bad>không chọn được: ' + html.escape(x['truot']) + '</b>' if x.get('truot') else ''}</small></li>" for i, x in enumerate(ban, 1)) + "</ol>" + doc
        hua = "".join(f"<p class='bad'>Cú hứa đầu video, {html.escape(x)}</p>" for x in (rv or {}).get("cu_hua_thieu") or [])
        nguoi_xem = "".join(f"<p style='margin:2px 0'>{html.escape(x.replace('**', '').replace('## ', ''))}</p>" for x in NX.muc_md(ep_dir, nar, nar["mo_dau"]["chon"] if lk and ban else None) if x)
        nguoi_xem = f"<details><summary>Người xem thử: {html.escape(NX.ket_luan(ep_dir, nar, nr.khuyen_dung(nar) if ban else 1))}</summary>{nguoi_xem}</details>" if nguoi_xem else ""
        li = "".join(f"<li>{html.escape(t)} <small>({len(t.split())} từ)</small></li>" for t in lines)
        src = "".join(f"<li>câu {html.escape(str(x.get('cau')))}: {html.escape(str(x.get('so')))} — {html.escape(str(x.get('ma')))}</li>"
                      for x in nar.get("nguon", []))
        rows.append(f"<section><h2>{html.escape(e['id'])} — {state}</h2>"
                    f"<p><b>Chủ đề:</b> {html.escape(e['topic'])}<br>"
                    f"<b>Ước tính:</b> {est} s, {len(lines)} câu · sha {nr.narration_sha(nar)} · bước lời ~${acc.get('usd', 0):.2f}, "
                    f"Neon {acc.get('neon', 0)} lượt · {e.get('ab_sec', 0) / 60:.1f} phút</p>{hua}{doc}{nguoi_xem}<details><summary>Từng câu + nguồn</summary>"
                    f"<ol>{li}</ol><ul>{src}</ul></details>"
                    f"<p><small>Sửa lời: khối lời trong {html.escape(str(ep_dir / 'narration.md'))} rồi chạy lại lệnh pha A</small></p></section>")
    page = b.dir / "CONG_BOSS_LOI.html"
    page.write_text(f"""<!doctype html><meta charset="utf-8"><title>Duyệt lời — lô {html.escape(b.s['name'])}</title>
<style>body{{font:15px/1.5 system-ui;max-width:980px;margin:24px auto;background:#F5F1E8;color:#222}}section{{background:#fff;
padding:12px 18px;margin:14px 0;border-left:5px solid #CC6B49}}.ok{{color:#2a7a2a}}.bad{{color:#b02a2a}}li{{margin:2px 0}}</style>
<h1>Duyệt lời thuyết minh — lô {html.escape(b.s['name'])} ({len(b.s['episodes'])} tập)</h1>
<p>Lúc {datetime.now():%d/%m/%Y %H:%M}. Lần duyệt 1/2 (lần 2: xem video trước khi đăng). Sau khi khoá lời, kịch bản (chia cảnh, thẻ, ảnh) chạy tự động
rồi tới giọng, ảnh, render, chấm. Duyệt xong chạy:
<code>python scripts/make_batch.py --batch {html.escape(b.s['name'])} --approve-narration --by '&lt;tên&gt;' --approved</code>
(chỉ một số tập: thêm <code>--only id1,id2</code>; chọn câu mở đầu: <code>--hook id1=2,id2=3</code>, không ghi thì lấy bản khuyên dùng).</p>{''.join(rows)}""", encoding="utf-8")
    return page


def doc_hook(s: str | None) -> dict[str, str]:
    """"id1=2,id2=3" -> {"id1": "2", "id2": "3"}: bản mở đầu Sếp chọn cho từng tập; tập không ghi thì lấy bản khuyên dùng"""
    ra = dict(x.strip().split("=", 1) for x in (s or "").split(",") if "=" in x)
    if len(ra) != len([x for x in (s or "").split(",") if x.strip()]) or any(v not in map(str, range(1, BS["mo_dau"]["so_ban"] + 1)) for v in ra.values()):
        raise SystemExit(f"[BATCH] --hook viết dạng id1=2,id2=3 (số 1–{BS['mo_dau']['so_ban']}), đang là {s!r}")
    return ra


def approve_all(b: Batch, only: set[str] | None, by: str, hook: dict[str, str] | None = None) -> bool:
    """khoá lời từng tập đang chờ duyệt (make_episode.py --approve-narration); False nếu có tập không khoá được"""
    la = set(hook or {}) - {e["id"] for e in b.s["episodes"]}
    if la:
        raise SystemExit(f"[BATCH] --hook có tập không thuộc lô: {', '.join(sorted(la))}")
    ok_all = True
    for e in b.s["episodes"]:
        if (only and e["id"] not in only) or e.get("phase") not in ("gate_loi", "loi_khoa"):
            continue
        log = b.dir / f"{e['id']}.log"
        rc, _ = run_logged([PY, ROOT / "scripts" / "make_episode.py", "--id", e["id"], "--approve-narration", "--by", by,
                            *(["--hook", hook[e["id"]]] if (hook or {}).get(e["id"]) else [])], log)
        if rc == 0:
            e["phase"] = "loi_khoa"
            b.log(f"{e['id']}: đã khoá lời ({by})")
        else:
            ok_all = False
            b.log(f"{e['id']}: KHÔNG khoá được lời (rc {rc}) — xem {log}")
    b.save()
    return ok_all


# ---------------------------------------------------------------- phase C
def voice_warm(b: Batch, e: dict):
    """voice lane: record episode e ahead of its build (same take cache outputs/<id>/_work/audio_parts/takes)"""
    ep_json = ROOT / "episodes" / e["id"] / "episode.json"
    scratch = vh_paths.out_root() / e["id"] / "_make" / "voice_warm"
    log = b.dir / f"{e['id']}.log"
    b.log(f"{e['id']}: làn giọng — thu trước")
    try:  # khuôn v6 chưa tới bước asset nên chưa có nhạc: chọn trước để nghe thử giọng trên đúng nền nhạc
        import asset_tap
        if ho_v6(json.loads(ep_json.read_text(encoding="utf-8-sig"))):
            asset_tap.gan_nhac(ep_json)
    except (OSError, ValueError, RuntimeError) as x:
        b.log(f"{e['id']}: chưa chọn được nhạc ({x})")
    rc, sec = run_logged([PY, "-u", ROOT / "scripts" / "build_audio.py", ep_json, "--flow", "--out-dir", scratch,
                          "--work-dir", vh_paths.out_root() / e["id"] / "_work"], log)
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
    import narration as nr
    eps = [e for e in b.s["episodes"] if e.get("phase") in ("loi_khoa", "gate1", "c_failed", "building", "cho_asset")  # cho_asset: lô cũ dừng ở mã 12, giờ chạy tiếp luôn
           and (not only or e["id"] in only)]
    for e in [e for e in eps if nr.load(ROOT / "episodes" / e["id"]) is not None and not nr.lock_valid(ROOT / "episodes" / e["id"])]:
        b.log(f"{e['id']}: lời chưa khoá / đã đổi sau khi khoá — bỏ qua pha C (chạy lại pha A rồi duyệt lời)")
        e["phase"] = "gate_loi"
        eps.remove(e)
    skipped = [e["id"] for e in b.s["episodes"] if e.get("phase") == "gate_loi" and (not only or e["id"] in only)]
    if skipped:
        b.log(f"chưa duyệt lời, không dựng: {', '.join(skipped)}")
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
        if not (ROOT / "episodes" / e["id"] / "episode.json").exists():  # luồng lời: kịch bản viết trong làn dựng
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
        out = vh_paths.out_root() / e["id"]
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
    ap.add_argument("--approved", action="store_true", help="dựng: pha C + D (tập đã khoá lời)")
    ap.add_argument("--approve-narration", action="store_true", help="Sếp duyệt lời: khoá lời các tập ở cổng lời (kèm --only)")
    ap.add_argument("--by", default=os.environ.get("VH_NGUOI") or "Sếp", help="tên người duyệt lời")
    ap.add_argument("--hook", help="chọn bản mở đầu cho từng tập, vd id1=2,id2=3 (kèm --approve-narration); không ghi = bản khuyên dùng")
    ap.add_argument("--only", help="pha C chỉ cho các tập này (id1,id2)")
    ap.add_argument("--build-par", type=int, help="pha C: số tập dựng cùng lúc (mặc định VH_BUILD_PAR hoặc 2, tối đa VH_SLOTS=3)")
    ap.add_argument("--khuon", choices=list(HO_V6), help="cả lô dùng khuôn v6 (docs/KHUON_V6.md), cu_ga (docs/KHUON_CU_GA.md) hoặc cu_ke (docs/KHUON_CU_KE.md)")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if not os.environ.get("VH_MODE"):
        sys.exit("[BATCH] thiếu VH_MODE (run | edit) — xem ~/.claude/CLAUDE.md")
    b = Batch(a.batch)
    if a.khuon:
        b.s["khuon"] = a.khuon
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
        b.log(f"kế hoạch series: " + "; ".join(f"{e['id']}={','.join(e['plan']['the_chinh_than_bai'])}"
                                                for e in b.s["episodes"]))
    if not b.s["episodes"]:
        ap.error("lô trống: đưa --topics")
    only = set(a.only.split(",")) if a.only else None
    if a.approve_narration:
        ok = approve_all(b, only, a.by, doc_hook(a.hook))
        gate_loi_page(b)
        if not a.approved:
            sys.exit(0 if ok else 9)
    if not a.approved:
        phase_ab(b, a.par)
        page = gate_loi_page(b)
        b.log(f"CỔNG DUYỆT LỜI: {page}")
        sys.exit(10)
    phase_c(b, only, build_lanes(a.build_par))
    page = report_page(b)
    b.log(f"TỔNG KẾT: {page}")
    sys.exit(0 if all(e.get("c_rc") == 0 for e in b.s["episodes"] if e.get("phase") == "done") else 1)


if __name__ == "__main__":
    main()

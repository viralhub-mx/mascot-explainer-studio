#!/usr/bin/env python3
"""
make_episode.py — MỘT LỆNH CẢ LUỒNG làm 1 tập (đề xuất tối ưu luồng "Kiến thức Ecom", mục E–F, Sếp duyệt 18/12/2026).

  python scripts/make_episode.py --topic '<chủ đề>' --series bh --id bh01_xxx [--resume]
  python scripts/make_episode.py --id <id> --resume                              (chạy tiếp / tập đã có episode.json: cache)
  python scripts/make_episode.py --id <id> --approve-narration --by '<tên>'      (Sếp duyệt lời -> khoá sha; rồi --resume)
  python scripts/make_episode.py --validate examples/mau_v6_dong_goi/episode.json   (ví dụ mẫu trong repo, xem docs/DNA.md)
  python scripts/make_episode.py --validate episodes/<id>/episode.json          (Opus/agent tự kiểm file cảnh, không dựng)

Các bước (mỗi bước ghi số giây vào outputs/<id>/_make/make_log.json; --resume bỏ qua bước đã xong):
  0 topics     (lệnh riêng, trước luồng) scripts/topics.py — gom ~30 chuyện, 7 cửa, chấm 100, trình tối đa 5
               -> outputs/_topics/<ts>/CHU_DE.md + topics.txt; dừng chờ Sếp duyệt rồi make_batch.py --topics … (tới --until c0)
  1 research   scripts/research.py — Neon đọc nguồn chính thống, máy mở từng link tìm đoạn trích (scripts/kiem_nguon.py; hỏng thì tra lại 1 lượt,
               vẫn hỏng là không được dùng) -> research.json + BRIEF.md (bỏ qua nếu đã có)
  1b narration LỜI THUYẾT MINH trước kịch bản (item 37, Sếp chốt 20/12/2026; scripts/narration.py): Opus 5.6 Med viết lời đọc
               liền mạch hook -> thân -> CTA (chưa chia cảnh, chưa thẻ, chưa ảnh; giữ mọi luật viết docs/DNA.md; tham khảo 10 ý docs/THAM_KHAO_VIET_KICH_BAN.md) -> lint máy
               -> lọc văn phong AI (2b) -> Neon Med C0 trên lời SONG SONG với Opus Med tự tra nguồn gốc (scripts/doi_chieu.py), ≤ 3 vòng,
               Opus Med sửa giữa vòng -> CỔNG NGƯỜI XEM (scripts/nguoi_xem.py: phiên mới đóng vai khán giả của tập, từ 7/10, soát từng câu, kể lại; trượt thì
               Opus sửa, lọc + C0 + đối chiếu lại, chấm lại, ≤ 3 vòng, vẫn trượt thì vẫn trình với điểm thật) -> episodes/<id>/narration.md (3 câu mở đầu, lời, nguồn, đối chiếu từng câu,
               thời lượng ước tính) -> DỪNG (mã 9) chờ Sếp duyệt lời.
               Sếp duyệt đúng 2 lần (chốt 23/12/2026): duyệt lời ở đây, và xem video trước khi đăng (ngoài luồng này).
               Duyệt: `make_episode.py --id <id> --approve-narration [--hook 1|2|3] --by '<tên>'` (ghi sha vào narration.lock.json) rồi --resume.
               Sửa lời sau khi khoá (narration.md / narration.json) -> khoá mất hiệu lực, chạy lại bước 1b, duyệt lại.
  2 script     (luồng lời) Opus Med chia câu/cảnh, gắn thẻ, ảnh, hiệu ứng từ LỜI ĐÃ KHOÁ; máy so khớp chữ 100 % với lời khoá
               (bỏ qua khoảng trắng / xuống dòng) — lệch là CHẶN (mã 11), không tự sửa lời; C0 nhẹ bằng máy (số trên thẻ có
               nguồn) thay cho Neon C0 -> khoá lời -> đi thẳng sang giọng, ảnh, render, chấm (không có cổng duyệt kịch bản).
               Tập cũ đã có episode.json mà không có narration.json chạy luồng cũ (2 write -> 2b -> 3 c0).
  2 write      (luồng cũ) Opus (`claude -p --model opus --effort medium`, chỉ được sửa episodes/<id>/) viết episode.json theo thẻ nghiên cứu, luật
               docs/QUY_TAC_HIEU_UNG.md, lịch sử 5 tập gần nhất (dấu vân tay + log ghi tay cục bộ, nếu có);
               tự kiểm bằng --validate. Không gọi được Opus (hoặc --writer manual) -> DỪNG, in hướng dẫn, chạy lại --resume.
  2b style     LỌC VĂN PHONG AI (scripts/ai_style.py, Sếp chốt 20/12/2026) sau mỗi lần Opus viết/sửa lời, TRƯỚC C0 và trước
               khi trình Sếp: lớp máy (mẫu cấm config/ai_style_patterns.json) + Opus 5.6 Med viết lại câu văn AI (giữ ý, số,
               7–12 từ/câu) -> outputs/<id>/_make/LOC_VAN_PHONG.md (trước/sau). Lời chỉ khoá sau bước này.
  3 c0         Neon soát kịch bản (script_review.py + 4 điểm hook/người mới/khán giả/CTA nhóm) -> script_review.json;
               trượt -> Opus sửa -> soát lại (tối đa 3 vòng)
  4 stills     build_episode.py --stills: giọng (1 bản/câu, chỉ đọc lại câu lệch) || ảnh (kho -> Pixabay -> AI) song song,
               ghép cảnh theo giọng, ảnh tĩnh giữa mỗi câu
  5 dry        dry_check.py — kiểm trước render (thời lượng dưới 120 s, neo chữ, ô ảnh, nền tối, căn giữa, khung chỉ chữ,
               ô chờ trống); trượt -> Opus sửa file cảnh (tối đa 2 lượt), KHÔNG render
  6 render     build_episode.py --skip-tts: render Full HD + nhạc + cổng máy (run_qa)
  7 qc         Neon K5 chấm video theo docs/RUBRIC_CHECKER.md, tối đa 3 lần (lần 2–3: Opus sửa chỗ bị nêu -> dựng lại
               -> chấm lại, nhắc Neon soi các giây đã sửa); giữ bản điểm cao nhất
  8 report     outputs/<id>/_make/BAO_CAO.md: đường dẫn FINAL, điểm, bảng ảnh 1 khung/giây, điểm còn tồn đọng
Mức model (Đợt 3, Sếp chốt 20/12/2026): Neon Med cho nghiên cứu / C0 / chấm K5 — mỗi bước 1 biến (VH_NEON_MODEL_RESEARCH,
VH_NEON_MODEL_C0, VH_NEON_MODEL_QC; mặc định gemini-4-neon-medium, xem scripts/neon.py STEP_MODELS); Claude luôn --effort medium
(VH_CLAUDE_EFFORT đổi được): MỌI lệnh claude đều là Opus 5.6 (`--model opus`) — viết, sửa sau C0, sửa sau kiểm trước
render / cổng máy / QC (Sếp chốt 20/12/2026: KHÔNG dùng Sonnet ở bất kỳ khâu nào).
Trần: > 90 phút, > 3 lần QC, > 10 ảnh AI/tập -> DỪNG, báo (config/bang_so.json mục gioi_han). KHÔNG có trần tiền, trừ khi đặt VH_CAP_USD.
Ngay trước khi đăng: `make_episode.py --id <id> --kiem-truoc-dang` (mở lại nguồn + Opus tự tra lại lời đã khoá, chỉ báo).
Thoát: 0 xong (QC đạt) · 1 xong nhưng QC chưa đạt sau 3 lần · 2 cần người viết (hết model viết, hoặc sửa xong vẫn lỗi) · 3 C0 trượt 3 vòng
       · 4 kiểm trước render trượt 2 lượt · 5 vượt trần · 6 lỗi Neon (4 = đăng nhập/hạn mức: báo Sếp, không lách) · 7 lỗi dựng
       · 8 cần đổi lời đã khoá · 9 chờ Sếp duyệt lời thuyết minh · 11 kịch bản lệch lời đã khoá / C0 nhẹ trượt
       · 13 kiểm trước khi đăng thấy có thay đổi
       (mã 12 "chờ duyệt tờ asset" đã bỏ 23/12/2026)

KHUÔN v6 (--khuon v6, Sếp duyệt 22/12/2026, docs/KHUON_V6.md): bước 2 viết episode.json (chỉ lời) + canh.json (cảnh, trò, dáng, ảnh);
sau C0 có thêm bước 3c TẠO ASSET THEO TẬP (scripts/asset_tap.py): kho -> ảnh thật -> vẽ mới, máy tự kiểm, xuất tờ asset để
xem lại. ĐẠT thì tự khoá và chạy tiếp sang dựng, không chờ ai; TRƯỢT thì Opus sửa cảnh 1 lượt rồi kiểm lại, vẫn trượt là dừng (7).
`--approve-asset` là lệnh cũ, còn chạy được nhưng không cần nữa. Bước 4–5 thay bằng soát luật khuôn v6 trong lúc dựng.
KHUÔN cu_ga (--khuon cu_ga, docs/KHUON_CU_GA.md): kể chuyện hai nhân vật, đi cùng đường với v6; --chu-ky đổi câu chữ ký cuối bài của tập.
KHUÔN cu_ke (--khuon cu_ke, docs/KHUON_CU_KE.md): một mình cú luật sư kể chuyện của chính cú, cùng bộ dựng với cu_ga, không có câu chữ ký.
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
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
import so_lieu  # noqa: E402  số 48 giờ sau đăng, người đăng ghi tay
import giong_eleven as GE  # noqa: E402  giọng chính, credit của tập
import doi_model as DM  # noqa: E402  bảng model từng bước, tự sang dự phòng (docs/MODEL_DU_PHONG.md)
import ai_style  # noqa: E402  danh sách từ văn AI, bước lọc văn phong
import doi_chieu_hinh as DCH  # noqa: E402  nhận xét của người chấm có đúng với khung hình không
import doi_chieu  # noqa: E402  Opus tự tra số liệu trong lời (24/12/2026)
import nguoi_xem as NX  # noqa: E402  cổng người xem độc lập trên lời (24/12/2026, đổi 26/12/2026)
import narration as nr  # noqa: E402  lời thuyết minh trước kịch bản (item 37)
from bang_so import BS, giong_cua, giong_doc, nhip_uoc, HO_V6, KHUON_CU_GA, KHUON_CU_KE, KHUON_V6, ho_v6, ke_chuyen  # noqa: E402
import ngoai_le as NL  # noqa: E402  ngoại lệ khai theo tập: thời lượng, số tiếng mỗi câu, số câu

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv" / "bin" / "python") if (ROOT / ".venv" / "bin" / "python").exists() else sys.executable
GH, CHAM, MO = BS["gioi_han"], BS["cham"], BS["mo_dau"]  # config/bang_so.json
CAP_MIN, CAP_QC, CAP_AI_IMG = GH["phut"], GH["qc_lan"], GH["anh_ai"]
PASS_SCORE = CHAM["dat"]
OPUS_TIMEOUT = 1500
BANNED_CARDS = ("kinetic", "question")  # Worker B 19/12/2026 (types.ts, dry_check D8)
CAP_GATE_FIX = GH["sua_cong_may"]  # Opus fix + rebuild rounds when machine gates fail (no Neon)
CAP_USD = float(os.environ.get("VH_CAP_USD") or "inf")  # Sếp bỏ trần tiền 24/12/2026: chỉ dừng vì tiền khi có người đặt VH_CAP_USD
CAP_C0 = GH["c0_vong"]  # Đợt 3: C0 Neon Med tối đa 3 vòng
CLAUDE_EFFORT = os.environ.get("VH_CLAUDE_EFFORT", "medium")  # Đợt 3: Claude --effort medium


# ---------------------------------------------------------------- state / log
class Run:
    def __init__(self, ep_id: str, resume: bool):
        self.id = ep_id
        import active
        active.use(ep_id)  # thư mục làm việc riêng của tập (chạy 2–3 tập cùng lúc không đè nhau) — tiến trình con kế thừa
        self.ep_dir = ROOT / "episodes" / ep_id
        self.ep_json = self.ep_dir / "episode.json"
        self.out = vh_paths.out_root() / ep_id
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
        so_p = self.mk / "model_dung.jsonl"  # model thật của từng lượt gọi; --resume ghi nối tiếp, không mất
        if not resume and so_p.exists():
            so_p.rename(self.mk / f"model_dung.{datetime.now():%Y%m%d-%H%M%S}.jsonl")
        self.so = DM.So(so_p)
        self.t_run = time.time()
        self.base_elapsed = float(self.s.get("elapsed_sec", 0.0))
        self.save()

    @property
    def v6(self) -> bool:
        """cả họ v6 (v6, cu_ga, cu_ke): cùng file, cùng luồng"""
        return self.s.get("khuon") in HO_V6 or la_v6(self.ep_json)

    @property
    def cu_ga(self) -> bool:
        return (khuon_tap(self.ep_json) or self.s.get("khuon")) == KHUON_CU_GA

    @property
    def cu_ke(self) -> bool:
        return (khuon_tap(self.ep_json) or self.s.get("khuon")) == KHUON_CU_KE

    def save(self):
        self.s["elapsed_sec"] = round(self.base_elapsed + time.time() - self.t_run, 1) if hasattr(self, "t_run") else 0.0
        self.state_p.write_text(json.dumps(self.s, ensure_ascii=False, indent=1), encoding="utf-8")
        (self.mk / "make_log.json").write_text(json.dumps({"id": self.id, "elapsed_sec": self.s["elapsed_sec"],
                                                           "ai_calls": self.s["ai_calls"], "model_dung": self.so.tong_hop(), "steps": self.s["steps"],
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
def khuon_tap(ep_path: Path) -> str | None:
    try:
        return json.loads(ep_path.read_text(encoding="utf-8-sig")).get("khuon")
    except Exception:  # noqa: BLE001
        return None


def la_v6(ep_path: Path) -> bool:
    return khuon_tap(ep_path) in HO_V6


def thu_tu_cuoi(ep: dict, C: dict | None = None) -> list[str]:
    """thứ tự cuối bài: câu tóm ý -> câu gợi trường hợp riêng -> lời mời nhóm (tối đa 2 câu). Tập cũ ghi búa cuối: cú gõ búa ở câu tóm ý"""
    import khuon6
    if not khuon6.bua_cuoi(ep, C):  # búa mở màn (mặc định 24/12/2026): phần cuối của episode.json là câu gợi + lời mời, câu ngay trước nó là câu tóm ý
        ky = int(ep.get("khuon") == KHUON_CU_GA)  # khuôn cu_ga có thêm câu chữ ký ở cuối cùng
        sg, tran = ep.get("segments", []), 1 + NL.LOI["loi_moi_toi_da_cau"] + ky
        if len(sg) < 2:
            return ["cần ít nhất 2 phần (segments): phần cuối chỉ gồm câu gợi trường hợp riêng + lời mời nhóm, câu ngay trước nó là câu tóm ý"]
        n = len(sg[-1].get("phrases", []))
        if n > tran:
            return [f"phần cuối có {n} câu, tối đa {tran} (1 câu gợi trường hợp riêng + lời mời ≤ {tran - 1 - ky} câu{' + câu chữ ký' if ky else ''}); câu tóm ý để ở phần trước"]
        return ["cảnh báo: phần cuối chỉ có lời mời, thiếu câu gợi trường hợp riêng (câu tóm ý -> câu gợi -> lời mời)"] if n < 2 + ky else []
    ph = [p for s in ep.get("segments", []) for p in s.get("phrases", [])]
    bua = [i for i, p in enumerate(ph) if p.get("goBua")]
    if len(bua) != 1:
        return []  # đã báo ở chỗ gọi
    sau, tran = len(ph) - 1 - bua[0], 1 + NL.LOI["loi_moi_toi_da_cau"]
    if sau > tran:
        return [f"câu gõ búa đặt sớm quá: sau nó còn {sau} câu, tối đa {tran} (1 câu gợi trường hợp riêng + lời mời ≤ {tran - 1} câu)"]
    if sau < 2:  # lời có thể đã khoá: chỉ nhắc
        return ["cảnh báo: sau câu gõ búa chỉ còn lời mời, thiếu câu gợi trường hợp riêng (câu tóm ý -> câu gợi -> lời mời)"]
    return []


def bo_bua_cuoi(r: "Run") -> bool:
    """tập viết mới (r.s["bua_dau"]): búa luôn mở màn, nên người viết lỡ khai búa cuối ("goBua", nhịp "bua") thì máy gỡ. Tập cũ không có dấu này, giữ nguyên"""
    if not r.s.get("bua_dau") or not r.ep_json.exists():
        return False
    import khuon6
    doi, fc = False, khuon6.tim_canh(r.ep_json)
    try:
        ep, C = json.loads(r.ep_json.read_text(encoding="utf-8-sig")), json.loads(fc.read_text(encoding="utf-8")) if fc.exists() else None
    except ValueError:
        return False  # file hỏng: --validate báo
    for p in (p for s in ep.get("segments", []) for p in s.get("phrases", []) if "goBua" in p):
        p.pop("goBua")
        doi = True
    if doi:
        r.ep_json.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    if C and set(C.get("bua") or {}) - {"ban"}:
        ban = C.pop("bua").get("ban")
        C.update({"bua": {"ban": ban}} if ban else {})
        fc.write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8")
        doi = True
    return doi


def kiem_uoc(est: float | None, n: int, dai: tuple = NL.CU.dai) -> list[str]:
    """độ dài ƯỚC của lời, trước khi đọc: ngoài khung thì lỗi, dài hơn mức ưu tiên thì chỉ nhắc"""
    if est is None:
        return []
    est, nen = float(est), NL.DAI["uoc_nen_duoi"]
    if not NL.trong(est, dai):
        return [f"độ dài ước lượng {est:.1f} s ngoài khung {NL.doan_dai(dai)} s ({n} câu)"]
    if dai == NL.CU.dai and est > nen:
        return [f"cảnh báo: lời ước {est:.1f} s ({n} câu), sát trần {NL.TRAN} s: giọng thật có thể vượt rồi bị chặn, nên cắt về dưới {nen} s"]
    nhac = NL.nhac_dai(est, dai)
    return [f"cảnh báo: lời ước {nhac} ({n} câu). Chỉ viết dài khi nội dung cần; ôm nhiều ý thì tách tập"] if nhac else []


def validate_v6(ep_path: Path) -> list[str]:
    """khuôn v6: episode.json chỉ giữ lời, canh.json giữ cảnh; soát bằng mốc giọng ước lượng"""
    import anti_repeat
    import asset_tap
    import khuon6
    from script_lint import lint_script
    ep = NL.theo_loi(json.loads(ep_path.read_text(encoding="utf-8-sig")), ep_path.parent)
    kh, errs = NL.khoang(ep), NL.nhac(ep)
    if ep.get("schema") != 2 or ep.get("id") != ep_path.parent.name:
        errs.append(f"cần \"schema\": 2 và \"id\": \"{ep_path.parent.name}\"")
    lines = [ph["text"] for seg in ep.get("segments", []) for ph in seg.get("phrases", [])]
    fc = khuon6.tim_canh(ep_path)
    try:
        C0 = json.loads(fc.read_text(encoding="utf-8")) if fc.exists() else {}
    except ValueError as e:
        return errs + [f"canh.json không đọc được JSON: {e}"]
    if khuon6.bua_cuoi(ep, C0) and sum(bool(ph.get("goBua")) for seg in ep.get("segments", []) for ph in seg.get("phrases", [])) != 1:
        errs.append("tập ghi búa ở cuối: đúng một câu (câu tóm ý) phải có \"goBua\": true; thứ tự cuối bài: câu tóm ý -> câu gợi trường hợp riêng -> lời mời nhóm")
    errs += thu_tu_cuoi(ep, C0)
    if not khuon6.tim_canh(ep_path).exists():
        errs.append("thiếu canh.json (file cảnh của khuôn v6)")
    else:
        try:
            C = json.loads(khuon6.tim_canh(ep_path).read_text(encoding="utf-8"))
            k6, mix = khuon6.ghep(ep, C, khuon6._caps_gia(ep, C), dang_ao=C.get("dang_moi"))  # dáng sắp vẽ ở bước asset: coi như có
            errs += [("cảnh báo: " if x.startswith("(nhắc)") or x.startswith("video ") else "") + x for x in khuon6.soat(k6, mix)]
            errs += [f"số trên màn hình chưa khai ở validNumbers: {x}" for x in khuon6.so_la(ep, k6)]
            r = anti_repeat.check(asset_tap.van_tay(ep, k6, mix))
            errs += [f"chống lặp: {anti_repeat.mo_ta(k, r['rules'][k])}" for k in r["fails"] if k != "R2_bgm"]  # nhạc: bước asset tự chọn bài khác
            errs += asset_tap.loi_khai_anh(C) + ([] if ke_chuyen(ep) else khuon6.dang_an(C)) + asset_tap.loi_chi_dinh_nhac(ep, C)
            dung = {a for c in asset_tap.lap(ep, C)["cau"] for a in c["anh"]}
            errs += [f"ảnh {a} dùng trong thẻ nhưng chưa khai ở \"anh\"" for a in sorted(dung - set(C.get("anh", {}))) if not (ROOT / "remotion-app" / "public" / a).exists()]
        except khuon6.LoiCanh as e:
            errs.append(f"canh.json: {e}")
    ky = nr.co_dinh_cuoi(nr.load(ep_path.parent) or {})
    if ky and ep.get("khuon") != KHUON_CU_GA:
        errs.append(f"lời của tập viết cho khuôn {KHUON_CU_GA} (có câu chữ ký) nhưng episode.json khai \"khuon\": {ep.get('khuon')!r}")
    lk = nr.load_lock(ep_path.parent)
    if lk:
        mm = nr.mismatch(lk.get("cau") or [], lines)
        if mm:
            errs.append(mm)
    lint = lint_script("\n".join(lines), kh=kh, ep=ep)
    errs += ["cảnh báo: script_lint — " + x for x in lint.get("issues", []) if not x.startswith(("Qua ngan", "Qua dai", "(nhac)"))]
    est = lint.get("estimated_duration_sec")
    errs += kiem_uoc(est, len(lines), kh.dai)
    return errs + lint_words(ep, lines, lint) + lint_numbers(ep, ep_path.parent)


def validate(ep_path: Path) -> list[str]:
    """errors an agent must fix in episode.json before any voice/image work (compose with estimated timings)."""
    if la_v6(ep_path):
        return validate_v6(ep_path)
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
            for f in ar.get("fails", []):
                d = {k: v for k, v in ar["rules"][f].items() if k not in ("pass", "sequence")}
                # R5 with the "sections" layout (every beat slide_left by the frozen template) cannot be fixed in episode.json -> warning, reported to the tech side
                soft = f == "R5_transition_runs" and ep.get("layout") == "sections"
                errs.append(f"{'cảnh báo: ' if soft else ''}chống lặp {f}: {json.dumps(d, ensure_ascii=False)[:400]}")
        except ImportError:
            pass
        except Exception as e:  # noqa: BLE001
            errs.append(f"cảnh báo: anti_repeat lỗi {type(e).__name__}: {e}")
    lines = [ph["text"] for seg in ep.get("segments", []) for ph in seg.get("phrases", [])]
    import nhac
    if ep.get("khongKhi") not in nhac.khuon6.doc_kho("nhac")["khong_khi"]:
        errs.append(f"thiếu hoặc sai \"khongKhi\" (không khí nhạc), phải là một trong: {', '.join(nhac.khuon6.doc_kho('nhac')['khong_khi'])}")
    lk = nr.load_lock(ep_path.parent)  # luồng lời: phrases[].text phải là lời đã khoá, đúng từng chữ
    if lk:
        mm = nr.mismatch(lk.get("cau") or [], lines)
        if mm:
            errs.append(mm)
    lint = lint_script("\n".join(lines), ep=ep)
    est = lint.get("estimated_duration_sec")
    errs += [f"cảnh báo: script_lint — {x}" for x in lint.get("issues", []) if not x.startswith(("Qua ngan", "Qua dai", "(nhac)", "Mui van AI", "Tu hay mang van AI"))]
    try:  # lọc văn phong AI, lớp máy (config/ai_style_patterns.json) — Opus viết lại ở bước 2b trước C0
        errs += [f"cảnh báo: văn phong AI câu {h['cau']}: «{h['match']}» — {h['why']}" for h in ai_style.scan(lines)]
    except Exception as e:  # noqa: BLE001
        errs.append(f"cảnh báo: ai_style lỗi {type(e).__name__}: {e}")
    errs += kiem_uoc(est, len(lines))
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
    from subject_rule import subject_issues  # "subject" chỉ 1 vật chính (Sếp duyệt 20/12/2026): cảnh báo, máy tự rút gọn
    errs += subject_issues(ep)
    n_ai = len(ai_images(ep))
    if n_ai > CAP_AI_IMG:
        errs.append(f"{n_ai} ảnh AI > trần {CAP_AI_IMG}/tập — thay bằng thẻ dữ liệu / ảnh kho / Pixabay")
    return errs


# ---------------------------------------------------------------- machine lint before C0 (spec_A2 việc 3)

def lint_words(ep: dict, lines: list[str], lint: dict) -> list[str]:
    """sentence length 7–12 words (the last CTA line may be up to 14), words the voice cannot say
    (config/tts_lexicon.json 'avoid' = error, 'fallback' = warning; config/vieneu_hard_words.json = error)"""
    from vi_text import lexicon_hits, loi_doc_ai
    errs = loi_doc_ai(ep)
    n, kh = len(lines), NL.khoang(ep)
    lo, hi = kh.tieng
    if giong_cua(ep) != DM.chinh("giong").khoa:
        errs.append(f"cảnh báo: episode.json khai \"voice\": {ep['voice']!r} nên tập đọc bằng giọng dự phòng; giọng chính là {giong_doc('eleven')['ten']} (docs/GIONG_DOC.md)")
    bad = [f"câu {i + 1} ({len(t.split())} từ)" for i, t in enumerate(lines)
           if not (lo <= len(t.split()) <= (kh.cuoi if i == n - 1 else hi))]
    if bad:
        errs.append(f"câu ngoài {lo}–{hi} từ: {', '.join(bad)}")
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


def chu_nghien_cuu(ep_dir: Path) -> str:
    """chữ của research.json dùng để dò số và mã nguồn được phép: bỏ mục không được nói (có cả sự thật máy đã loại) và ghi chú kỹ thuật"""
    txt = (ep_dir / "research.json").read_text(encoding="utf-8")
    try:
        d = json.loads(txt)
        d = {k: v for k, v in d.items() if k not in ("khong_duoc_noi", "thieu", "_meta", "_kiem_nguon")}
    except (ValueError, AttributeError):
        return txt
    d["facts"] = [{k: v for k, v in x.items() if k != "kiem_nguon"} if isinstance(x, dict) else x for x in d.get("facts") or []]
    return json.dumps(d, ensure_ascii=False)


def lint_numbers(ep: dict, ep_dir: Path) -> list[str]:
    """every number on screen must occur in research.json (except on cards marked VÍ DỤ, and dates/years of the
    law that research quotes); numbers in the spoken text are compared through their spoken form (warning)"""
    rj = ep_dir / "research.json"
    if not rj.exists():
        return []
    from vi_text import expand_numbers, tokenize
    src_digits = set(_digits(chu_nghien_cuu(ep_dir)))
    errs, seen = [], set()
    if ke_chuyen(ep) and (ep_dir / "canh.json").exists():
        import khuon6
        import khuon_cu_ga
        C = json.loads((ep_dir / "canh.json").read_text(encoding="utf-8"))
        try:
            canh = khuon6.ghep(ep, C, khuon6._caps_gia(ep, C), dang_ao=C.get("dang_moi"))[0]["canh"]
        except khuon6.LoiCanh:
            canh = []  # validate_v6 đã báo lỗi ghép cảnh
        errs += [f"số trên màn «{s}» (cảnh {c['id']}): «{d}» không có trong research.json — dùng số có nguồn, hoặc khai \"viDu\": true cho cảnh minh hoạ"
                 for c in canh if not c.get("viDu") for s in khuon_cu_ga.chu_canh(c) for d in _digits(s) if len(d) > 1 and d not in src_digits]
    if ep.get("khuon") == "v6" and (ep_dir / "canh.json").exists():  # khuôn v6: chữ trên thẻ nằm ở canh.json; cảnh có "VÍ DỤ" là số minh hoạ
        import khuon6
        for c in json.loads((ep_dir / "canh.json").read_text(encoding="utf-8"))["canh"]:
            chu: list = []
            khuon6._nhat({k: v for k, v in c.items() if k != "muc"}, 0, [], chu)
            vi_du = c.get("viDu") or any("VÍ DỤ" in s.upper() for s, _ in chu)
            errs += [f"số trên màn «{s}» (cảnh {c.get('id')}): «{d}» không có trong research.json — dùng số có nguồn, hoặc khai \"viDu\": true cho cảnh tính tiếp từ ví dụ"
                     for s, _ in chu for d in _digits(s) if not vi_du and len(d) > 1 and d not in src_digits]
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
WRITER_HEAD = NL.dien("""Bạn là NGƯỜI VIẾT kịch bản + file cảnh cho kênh video linh vật "Kiến thức Ecom" (Facebook Reels dọc 9:16,
giọng "Quoc Thinh", linh vật cú luật sư). Bạn CHỈ được sửa file trong `episodes/<id>/` của tập được giao (chủ yếu
`episode.json`). KHÔNG sửa code, docs, config. KHÔNG đọc code dựng cảnh (`remotion-app/src/**`, `scripts/compose_scene.py`):
mọi loại thẻ và trường đã có ở BẢNG THẺ CẢNH bên dưới. Không bịa số liệu: mọi con số/khẳng định phải có mã nguồn trong
`episodes/<id>/BRIEF.md` / `research.json`; điều gì nằm ở mục "KHÔNG được nói" thì không nói. Số minh hoạ -> trên thẻ ghi "VÍ DỤ".

Luật file cảnh (giữ khung chuẩn, chỉ thay dữ liệu):
- Giữ nguyên các trường kênh như mẫu `examples/mau_khuon_cu/episode.json` (ví dụ mẫu khuôn cũ; chỉ đọc PHẦN ĐẦU file mẫu để lấy các
  trường kênh): schema 2, layout "sections", channelName, channelTagline, voice "Quoc Thinh",
  signTextLines, tailHoldSec 1.5. Đặt "voiceTakes": 1, "voiceRetakes": 2, "validNumbers": [mọi chuỗi số hiện trên màn hình].
- Nhạc: khai "khongKhi" đúng nội dung tập, một trong <<khong_khi>>. KHÔNG ghi bgmFile: máy chọn bài và đoạn trong kho.
- Thời lượng nhắm <<dai>> s (dài hơn: luật 9), <<cau>> câu, MỖI CÂU <<tu>> TỪ (câu CTA cuối ≤ <<cuoi>>), 1 ý chính/câu, khoảng 4,4 tiếng/giây; KHÔNG ghi voiceTempo,
  pauseAfter, pause (máy tự chỉnh nhịp). Số đọc bằng chữ ("mười phần trăm").
- Mỗi phần (segment) mở bằng thẻ "header" num "01".."04", tiêu đề trung tính KHÔNG lộ đáp án; trong 1 phần chỉ dựng dần.
- Khái niệm trừu tượng (thuế, phí, tỉ lệ, luật) -> thẻ dữ liệu, không ảnh stock. Ảnh chỉ cho đồ vật cụ thể; mỗi ảnh dùng 1 lần.
  Ảnh phải CHÂN THỰC, RÕ (Sếp chốt 20/12/2026). Thứ tự nguồn: kho kênh (lệnh tìm ở dưới) -> "pixabay": "<từ khoá tiếng Anh>"
  (+ "pixabayAlt"; máy tìm cả Pixabay lẫn Pexels) -> nguồn thật trên mạng: "webSrc": {{"url": "<link ảnh>", "page": "<trang>",
  "author": "...", "license": "<giấy phép / cơ sở dùng, BẮT BUỘC>"}} cho logo thật, ảnh giao diện thật, ảnh trang chính thức;
  Wikimedia Commons máy tự tìm bằng từ khoá (chỉ CC0/PD/CC BY/BY-SA, tự ghi credit) -> ảnh AI chỉ khi không có cách khác:
  "src": "episodes/<id>/ai_<ten>_<4x5|16x9|1x1>.jpg" + "draw" (tả 1 cảnh chụp thật, 1 vật chính) — TỐI ĐA {cap_ai} ảnh AI.
  "subject" = MỘT vật chính đơn giản ảnh kho chụp được (vd "một hộp carton"), KHÔNG ghi bối cảnh / chất liệu / đạo cụ
  ("trên bàn gỗ", "buộc dây gai") và KHÔNG gộp 3–4 món vào 1 ô: người chấm ảnh đòi đủ từng chi tiết trong subject
  (đo thật: 0/8 ô có ảnh thật; chỉ nới subject -> 3/8 qua). Điều cấm để ở "forbid". Từ khoá ngắn 2–3 từ tiếng Anh.
  ĐÚNG: "nến thơm", "một hộp carton", "thẻ ngân hàng". SAI: "nến thơm trên bàn gỗ buộc dây gai", "len đan + gốm + vòng hạt".
  Tối đa 5 từ, không dấu phẩy / "+" / "trên" / "với" / "đặt" / "buộc"...: máy cắt bỏ phần sau các chữ đó khi tìm + chấm ảnh
  (scripts/subject_rule.py) và --validate cảnh báo.
  Logo thật lấy bằng scripts/fetch_logo.py và PHẢI commit vào remotion-app/public/logos/ (+ credits.json), không để
  chỉ trên 1 máy/worktree (thiếu file logo là lần dựng đầu hỏng).
  Mọi ô ảnh có "aspect", "meaning", "forbid" (người, bàn tay, khuôn mặt, chữ tiếng Anh, chữ đọc được, logo thương hiệu, watermark).
- Dáng cú ("pose") của khuôn cũ này khớp nghĩa câu (khuôn v6 KHÔNG dùng 6 dáng curious, pointing, shocked, magnifier, eureka, sign): khẳng định -> pointing (CẤM curious); đối lập gây sốc -> shocked; câu hỏi -> curious; soi số ->
  magnifier; giải pháp -> eureka; kêu gọi bình luận -> sign; cảnh báo -> warning; chốt luật -> gavel; trích luật -> book;
  khuyên làm -> thumbsup; lỗ vốn -> sad; thành công -> celebrate. Không lặp 1 dáng quá 3 câu liền.
""")

# luật viết lời — dùng chung cho bước lời thuyết minh (NARRATION_STATIC) và bước kịch bản (WRITER_STATIC)
WRITING_RULES = NL.dien("""
VĂN PHONG (Sếp chốt 20/12/2026): viết như người Việt nói chuyện với bạn (khẩu ngữ: nhé, luôn, cỡ, tầm; xưng "bạn"). KHÔNG mở câu
bằng "Bước một:", "Ví dụ:", "Thực tế,", "Hãy cùng", "Bạn có biết"; không "Không chỉ… mà còn", "Điều quan trọng là",
"Tóm lại", "X là hệ thống/nền tảng…", liệt kê kiểu thẻ "X: a, b, c"; không "vô cùng", "cực kỳ quan trọng", "hành trình",
"bí quyết", "chìa khoá".
[[VAN_AI]]
Sau mỗi lần bạn viết/sửa lời, bước 2b lọc văn phong
(máy + Opus) chạy trước C0 và có thể viết lại câu.

LUẬT VIẾT KỊCH BẢN — DNA của kênh (Sếp duyệt 20/12/2026, sửa 23/12/2026, đủ ở docs/DNA.md; C0 soát các luật này):
1. Câu 1 nghe riêng là hiểu ngay chuyện gì, viết như câu nói (vd "Bán hàng cả năm chưa tới một tỷ, khỏi nộp thuế?"). Câu 2 trả lời ngay
   hoặc lật điều người xem tưởng. Kiểu mở ("hookType") chọn trong:
<<kieu_mo_ta>>
2. Nói như người thật, xưng "bạn", khẩu ngữ (nhé, luôn, cỡ, tầm). Cấm mở câu "Bước một:", "Ví dụ:", "Thực tế,"; cấm định nghĩa kiểu
   sách, liệt kê kiểu thẻ. Được dùng "nhưng" ở chỗ lật ý, kể cả đầu câu; không lặp nhiều.
3. Giải thích thuật ngữ bằng VIỆC người xem phải làm, không định nghĩa ("LLC là pháp nhân…" -> "Bạn lập 1 công ty nhỏ ở Mỹ…").
4. Mạch theo thứ tự làm thật, nối tự nhiên: "Đầu tiên…", "Xong thì…", "Có đơn thì…", "Nên…".
5. Tiền ví dụ, phí, tỉ lệ thì nói tròn, dễ nhớ, quy ra tiền thật ("tầm 21 đô", "cỡ 15%"); số chi tiết để trên màn hình / caption.
   RIÊNG hạn chót và ngưỡng của luật thì đọc đúng như nguồn, KHÔNG làm tròn.
6. Chỉ nói ý đã kiểm trên nguồn chính thức (BRIEF / research.json), soát cả phí ẩn; KHÔNG bịa số ở đâu, kể cả số trên màn hình.
7. Rủi ro nói nhẹ mà cụ thể, không doạ.
8. Lời mời cuối tối đa <<moi>> câu, ý là: <<loi_moi>>. Mỗi tập một câu khác, không chép câu của tập trước.
9. Nhắm <<dai>> giây, <<cau>> câu, mỗi câu <<tu>> từ, trung bình <<tb>> từ, câu cuối ≤ <<cuoi>>; 1 ý chính.
   Chỉ viết dài hơn <<dai_max>> giây khi nội dung cần: cắt đi thì người xem hiểu sai hoặc không làm theo được. Video thật phải DƯỚI <<tran>> giây nên
   giữ lời ước dưới <<uoc>> giây (<<c90>> câu cho 90 giây, <<c120>> câu cho sát trần); số từ mỗi câu giữ nguyên, cứ <<giu>> giây có một câu giữ
   người xem. Không phải khai gì. Ôm nhiều ý thì tách tập, đừng viết dài.
10. KHÔNG hướng dẫn lách (mượn giấy tờ, tài khoản ảo, shop phụ, IP giả).
12. Tin, luật, chính sách: nói rõ đang là đề xuất hay đã áp dụng, và từ ngày nào. Cấm nói đề xuất như thể đã áp dụng.
13. Thứ tự cuối bài: câu tóm ý của cả bài -> câu gợi một trường hợp riêng của ĐÚNG chuyện vừa nói để người xem muốn hỏi (vd "Vừa bán Shopee vừa nhận tiền nước ngoài
    thì tính thế nào?") -> lời mời vào nhóm. KHÔNG kết bằng gõ số hay gõ từ khoá.
14. Giữ người xem: quanh giây <<giu>> phải có một câu mang TIN MỚI hoặc LẬT Ý khiến người ta muốn nghe tiếp (vd "Nhưng phí hoàn hàng mới là chỗ
    nhiều người mất tiền."), không úp mở giả. Bài trên <<dai_max>> giây thì cứ <<giu>> giây một câu nữa. Không phải câu đệm kiểu "xem tiếp nhé".
15. Điều câu mở đầu hứa, hỏi hay úp mở thì thân bài phải trả lời rõ. Không trả lời được thì đừng hứa.
(Luật 11 là luật caption, làm ở khâu bàn giao.)

KHÁN GIẢ, HOOK, NGƯỜI MỚI, CTA (Sếp duyệt 20/12/2026, sửa 23/12/2026 — C0 chấm các điểm này):
- Khán giả: <<khan_gia>>. Người xem của RIÊNG tập này: mục "khan_gia" trong research.json / BRIEF.md; <<vi_du>>.
- Hook: 1–2 câu đầu CỰC MẠNH — nỗi đau cụ thể (mất tiền, bị khoá tài khoản, bị phạt) hoặc con số bất ngờ CÓ NGUỒN — đủ để người
  xem ở lại tới hết. Không chào hỏi, không giới thiệu kênh, không mở bằng câu chung chung.
- Người mới cũng hiểu: thuật ngữ nào (tiếng Anh hay tiếng Việt chuyên ngành) cũng giải thích bằng lời thường ngay trong câu đó
  hoặc câu kế; có ít nhất 1 ví dụ thật (tình huống người bán cụ thể, số tiền minh hoạ ghi "VÍ DỤ" trên thẻ).
- CTA cuối (khuôn cũ: thẻ cta, pose sign; khuôn v6: thẻ kết và dáng trong BẢNG TRA) theo luật 8; không hứa điều kênh không làm được. Thẻ cta: "promptPill" "vào nhóm ở bình luận",
  "commentSample" 1 câu hỏi mẫu ngắn về trường hợp riêng, đúng chủ đề của tập (không phải "1 · 2"), "question" là lời mời;
  typeAt/heartAt/followAt neo vào chữ trong câu CTA.

TỪ GIỌNG KHÔNG ĐỌC ĐƯỢC / HAY ĐỌC SAI (đo thật; `--validate` chặn các từ "CẤM"):
{lexicon}
""").replace("[[VAN_AI]]", ai_style.luat_viet(loi=True))

WRITER_TAIL = NL.dien("""
Tự kiểm: `.venv/bin/python scripts/make_episode.py --validate episodes/<id>/episode.json` — sửa tới khi không còn lỗi (dòng
"cảnh báo:" nên sửa nếu hợp lý). Kiểm này gồm: JSON, ghép cảnh, chống lặp, độ dài, <<tu>> từ/câu, từ cấm, số trên màn phải có
trong research.json. Trả lời cuối cùng: 3 dòng tóm tắt (số câu, ước lượng giây, số ảnh AI).

# BẢNG THẺ CẢNH
{cards}
""")
WRITER_STATIC = WRITER_HEAD + WRITING_RULES + WRITER_TAIL

WRITER_HEAD_V6 = """Bạn là NGƯỜI VIẾT file cảnh cho kênh video linh vật "Kiến thức Ecom" (Facebook Reels dọc 9:16, giọng "Quoc Thinh",
linh vật cú luật sư), dùng KHUÔN v6. Bạn CHỈ được sửa file trong `episodes/<id>/` của tập được giao: `episode.json` (lời, tên kênh,
validNumbers, "khuon": "v6") và `canh.json` (cảnh, trò, dáng, ảnh). KHÔNG sửa code, docs, config, assets/kho. KHÔNG đọc code dựng cảnh.
Không bịa số liệu: số trên màn hình phải khớp lời và nguồn trong BRIEF.md / research.json; số minh hoạ -> thẻ ghi "VÍ DỤ".
Đọc 2 ví dụ mẫu trước khi viết: `examples/mau_v6_chup_anh/` và `examples/mau_v6_dong_goi/` (episode.json + canh.json).
Thẻ mở đầu: đọc liền `tem` + `de` + `so` + `donVi` phải ra ĐÚNG ý câu 1 (vd câu 1 nêu hiểu lầm thì mặt trước là hiểu lầm đó, không ghép thành câu nghĩa
ngược kiểu "Phải ở Mỹ mới bán? ĐƯỢC"); câu trả lời chỉ hiện ở mặt sau (`sau`), khi giọng đọc tới. `so` là con số hoặc tối đa 3 chữ.
BÚA MỞ MÀN: máy tự đặt nhát búa ở đầu video (gói trong 1 giây đầu) rồi mới đọc câu 1. KHÔNG khai "goBua" hay "bua", KHÔNG dùng dáng cầm búa ở câu nào. Trong lúc gõ búa, thẻ mở đầu
đã đứng sẵn phía trên: ảnh và dòng `de` phải hợp chuyện ngay từ khung đầu. CÂU TÓM Ý (câu cuối của phần đứng ngay trước phần cuối) phải có một trò khác của cú.
Phần cuối cùng của `segments` chỉ gồm câu gợi trường hợp riêng + lời mời nhóm.
Mỗi tập phải KHÁC 3 tập gần nhất: bộ trò, ảnh, khung kết. Kiểu mở đầu được trùng. Chọn trò và kiểu thẻ HỢP NGHĨA câu, không chép nguyên thứ tự mẫu.
ẢNH CẤM XIN (mọi tập, kể cả ảnh AI): bản đồ, quả địa cầu, lá cờ, đường biên giới; lịch hoặc giấy tờ thấy năm; màn hình đầy biểu tượng app, logo mạng xã hội.
Muốn nói "nước ngoài" thì dùng vật khác: hộ chiếu, máy bay, cây cầu hay toà nhà nổi tiếng. Muốn nói "trễ hạn" thì dùng đồng hồ, đồng hồ cát.
CHỈ dùng dáng cú và trò có trong BẢNG TRA bên dưới; dáng thấy trong ví dụ mẫu mà bảng không có thì KHÔNG dùng.
6 dáng curious, pointing, shocked, magnifier, eureka, sign đã ẩn: `--validate` chặn, kể cả khi tài liệu khuôn cũ có nhắc.
Phần luật viết lời bên dưới giữ nguyên; mọi chỉ dẫn về thẻ "header" / "cta" / "kinetic" của khuôn cũ thì bỏ qua."""

WRITER_HEAD_CU_GA = """Bạn là NGƯỜI VIẾT file cảnh cho kênh video linh vật "Kiến thức Ecom" (Facebook Reels dọc 9:16, giọng "Quoc Thinh"), dùng KHUÔN
cu_ga: gà là "Bạn", gặp chuyện; cú luật sư là người chốt. Bạn CHỈ được sửa file trong `episodes/<id>/` của tập được giao: `episode.json` (lời, tên kênh,
validNumbers, "khuon": "cu_ga") và `canh.json` (cảnh). KHÔNG sửa code, docs, config, assets/kho. KHÔNG đọc code dựng cảnh.
Không bịa số liệu: số trên màn hình phải khớp lời và nguồn trong BRIEF.md / research.json; số minh hoạ -> cảnh khai "viDu": true.
Đọc ví dụ mẫu trước khi viết: `examples/mau_cu_ga_gio_qua/` (episode.json + canh.json). Chọn cảnh HỢP NGHĨA câu, không chép nguyên thứ tự mẫu.
Cảnh đầu là "bua_mo". Cảnh chữ ký máy tự đặt cho câu cuối, đừng khai. CHỈ dùng dáng, đồ vật, tiếng có trong BẢNG TRA bên dưới.
Cần nhân vật phụ hay đồ vật chưa có: khai ở "vai" kèm "ve" (tả cần vẽ gì); máy sẽ dừng để người bổ sung ảnh, nên chỉ khai khi thật cần.
KHÔNG dùng kiểu cảnh "rieng": cảnh viết riêng bằng mã do người làm, không phải việc của bạn.
Mỗi tập phải KHÁC 3 tập gần nhất về ảnh và dáng cú. Kiểu mở đầu được trùng.
Phần luật viết lời bên dưới giữ nguyên; mọi chỉ dẫn về thẻ "header" / "cta" / "kinetic" và dáng cú của khuôn cũ, khuôn v6 thì bỏ qua."""

WRITER_HEAD_CU_KE = "\n".join(x for x in WRITER_HEAD_CU_GA.replace("cu_ga: gà là \"Bạn\", gặp chuyện; cú luật sư là người chốt.", "cu_ke: hoạt hình một mình cú luật sư; cú tự gặp chuyện, tự kể, tự chốt.")
                              .replace('"khuon": "cu_ga"', '"khuon": "cu_ke"').replace("mau_cu_ga_gio_qua", "mau_cu_ke_quay_banh").split("\n") if "Cảnh chữ ký" not in x) + """
Cảnh đầu là "bua_mo", cảnh cuối là "moi_nhom". Cú là con cú DUY NHẤT, không có gà. CHỈ dùng dáng, đồ vật, tiếng có trong BẢNG TRA bên dưới.
Cú có mặt ở hầu hết cảnh và đổi cảm xúc theo chuyện. Số và đồ vật nằm trong cảnh, không làm thẻ thông tin."""

WRITER_EPISODE = """# TẬP: `{id}` — thư mục `episodes/{id}/`, "id": "{id}", "voiceSession": "{session}".
Đọc trước: `episodes/{id}/BRIEF.md`, `episodes/{id}/research.json`; khi cần: `docs/QUY_TAC_HIEU_UNG.md` (luật hiệu ứng theo nghĩa),
`docs/VIRAL_HOOKS_AND_HUMANIZER.md` (hook + khử văn AI). Lịch sử 5 tập gần nhất (KHÔNG lặp chuỗi cảnh, dáng cú, CTA;
kiểu mở đầu được trùng): {history}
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


def writer_system_file(v6: bool = False, kh: NL.Khoang = NL.CU, cu_ga: bool = False, cu_ke: bool = False) -> Path:
    """static part of the writer prompt -> --append-system-prompt-file (identical bytes every call: prompt cache)"""
    if cu_ke:
        import khuon_cu_ga
        txt = WRITER_HEAD_CU_KE + WRITING_RULES.format(lexicon=lexicon_text()) + "\n" + (ROOT / "docs" / "KHUON_CU_KE.md").read_text(encoding="utf-8") + "\n" + khuon_cu_ga.bang_kieu(KHUON_CU_KE)
    elif cu_ga:
        import khuon_cu_ga
        txt = WRITER_HEAD_CU_GA + WRITING_RULES.format(lexicon=lexicon_text()) + "\n" + (ROOT / "docs" / "KHUON_CU_GA.md").read_text(encoding="utf-8") + "\n" + khuon_cu_ga.bang_kieu()
    elif v6:
        import khuon6
        txt = WRITER_HEAD_V6 + WRITING_RULES.format(lexicon=lexicon_text()) + "\n" + (ROOT / "docs" / "KHUON_V6.md").read_text(encoding="utf-8") + "\n" + khuon6.bang_kieu()
    else:
        cards = (ROOT / "docs" / "BANG_THE_CANH.md").read_text(encoding="utf-8")
        txt = WRITER_STATIC.format(cap_ai=CAP_AI_IMG, lexicon=lexicon_text(), cards=cards)
    txt = NL.theo(txt, kh)
    f = vh_paths.cache_dir() / f"writer_system_{hashlib.sha1(txt.encode()).hexdigest()[:10]}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        f.write_text(txt, encoding="utf-8")
    return f


def episode_text(r: "Run") -> str:
    plan = r.s.get("plan")
    ptxt = ("KẾ HOẠCH SERIES cho tập này (make_batch.py, đã chống lặp — làm đúng): " + json.dumps(plan, ensure_ascii=False)) if plan else ""
    return WRITER_EPISODE.format(id=r.id, session=f"{datetime.now():%Y-%m-%d}-{r.id[:6]}", history=history_text(r.id), plan=ptxt) + \
        (LOCKED_NOTE.format(id=r.id) if r.s.get("locked_sha") else "")


def history_text(ep_id: str | None = None) -> str:
    from anti_repeat import lich_su_gon
    ls = lich_su_gon(ep_id)
    txt = json.dumps(ls, ensure_ascii=False)[:6000] if ls else "(chưa có tập nào)"
    if (ROOT / "scripts" / "anti_repeat.py").exists():
        txt += (". Luật chống lặp ở đầu `scripts/anti_repeat.py` (R2 nhạc, R3 trùng cảnh thân bài ≤ 50 %, "
                "R4 không dùng lại ảnh 10 tập, R5 không quá 2 lần liền cùng chuyển cảnh): đặt \"hookType\" ("
                + " | ".join(MO["kieu"]) + "), được trùng tập trước; `--validate` kiểm luôn chống lặp")
    if (ROOT / "assets" / "LIBRARY.json").exists():
        txt += (". Kho ảnh/logo của kênh: tìm bằng `.venv/bin/python scripts/asset_library.py find <thẻ> [--kind photo]` "
                "và dùng \"src\" của mục tìm được TRƯỚC Pixabay/ảnh AI (không dùng ảnh đã dùng 10 tập gần)")
    return txt


def khuon_ho(r: "Run") -> str:
    """khuôn (họ v6) của tập đang chạy: theo episode.json, chưa có thì theo --khuon đã ghi ở state. Bản lời giả đưa vào các bước soát phải mang đúng khuôn này"""
    return next((k for k in (khuon_tap(r.ep_json) if getattr(r, "ep_json", None) else None, (getattr(r, "s", None) or {}).get("khuon")) if k in HO_V6), KHUON_V6)


def khoang_tap(r: "Run") -> NL.Khoang:
    """ngưỡng của tập đang chạy: theo narration.json (bản gốc), tập không có thì theo episode.json"""
    d = nr.load(r.ep_dir)
    if d is None and r.ep_json.exists():
        d = json.loads(r.ep_json.read_text(encoding="utf-8-sig"))
    return NL.khoang(d, bool(getattr(r, "v6", False)))


def buoc_viet(name: str, no_tools: bool = False) -> str:
    """tên lượt viết -> bước trong config/model_buoc.json"""
    return "viet_loi" if no_tools else "viet_kich_ban" if name.startswith(("script", "write", "c0_fix")) else "sua_dung"


def call_opus(r: Run, task: str, name: str, model: str | None = None, system_file: Path | None = None,
              no_tools: bool = False, prefix: str | None = None) -> tuple[bool, str]:
    """người viết (writing, C0 fixes, fixes after dry check / gates / QC): model chính là Claude Opus 5.6, cwd = repo,
    may only touch episodes/<id>/ (+ run --validate / script_lint / kho ảnh). Static rules + card sheet go in the
    system prompt (same bytes every call -> prompt cache); the episode part + task go in the message. Returns (ok, text).
    Hết hạn mức thì doi_model.chay_buoc chuyển sang model dự phòng của bước (config/model_buoc.json); (False, lý do) = phải dừng.
    Narration step: system_file = narration rules, no_tools (everything is in the message), prefix replaces the episode part."""
    if os.environ.get("VH_WRITER") == "manual":
        return False, "người viết là tay (--writer manual / --no-fix)"
    if "sonnet" in (model or "").lower():  # Sếp chốt 20/12/2026: không Sonnet ở bất kỳ khâu nào
        raise ValueError(f"model {model!r} bị cấm, model lấy ở {DM.CFG.name}")
    sysf = system_file or writer_system_file(r.v6, khoang_tap(r), r.cu_ga, r.cu_ke)
    prompt = (episode_text(r) if prefix is None else prefix) + "\n\n# VIỆC LẦN NÀY\n" + task
    buoc = buoc_viet(name, no_tools)
    (r.mk / f"opus_{name}.prompt.md").write_text(f"<!-- system: {sysf} · bước {buoc} · effort {CLAUDE_EFFORT} -->\n" + prompt, encoding="utf-8")

    def lam(m):
        if m.cong_cu == "claude":
            return _claude_viet(r, m, prompt, sysf, name, no_tools)
        sys_txt = sysf.read_text(encoding="utf-8")
        return DM.hoi(m, sys_txt + "\n\n" + prompt, name, r.id, timeout=OPUS_TIMEOUT) if no_tools else viet_ho(r, m, sys_txt, prompt, name)
    try:
        kq = DM.chay_buoc(buoc, lam, so=r.so, ten=name)
    except DM.DungModel as e:
        print(f"[MAKE] {e}")
        return False, str(e)
    m_that = kq.get("id_that") or "?"
    text, cost = kq["text"], kq.get("usd")
    _account_claude(r, name, {**kq, **{k: (kq.get("usage") or {}).get(v) for k, v in (("cache_read", "cache_read_input_tokens"), ("cache_write", "cache_creation_input_tokens"))}})
    r.save()
    print(f"[VIẾT {m_that}] {name}: xong {kq['sec']:.0f} s{f', ${cost:.2f}' if cost else ''}\n{text[-1200:]}")
    if r.s["opus_cost_usd"] > CAP_USD:
        stop(r, 5, f"chi phí Claude ~${r.s['opus_cost_usd']:.2f} > trần ${CAP_USD:g}/tập (VH_CAP_USD)")
    return kq.get("ok", True), text


def _claude_viet(r: Run, m, prompt: str, sysf: Path, name: str, no_tools: bool) -> dict:
    """1 lượt `claude -p` cho người viết; ném LoiModel khi công cụ báo lỗi"""
    DM._cam_goi()
    allowed = ["Read", "Glob", "Grep", f"Write(episodes/{r.id}/**)", f"Edit(episodes/{r.id}/**)",
               f"Write(/{r.ep_dir}/**)", f"Edit(/{r.ep_dir}/**)",  # "//abs/path": absolute form of the same folder
               "Bash(.venv/bin/python scripts/make_episode.py --validate:*)", "Bash(.venv/bin/python scripts/khuon6.py bang:*)", "Bash(.venv/bin/python scripts/khuon_cu_ga.py bang:*)", "Bash(.venv/bin/python scripts/script_lint.py:*)",
               "Bash(.venv/bin/python scripts/asset_library.py find:*)", "Bash(.venv/bin/python scripts/anti_repeat.py check:*)"]
    denied = ["Read(remotion-app/src/**)", f"Read(/{ROOT}/remotion-app/src/**)", "Read(scripts/compose_scene.py)",
              f"Read(/{ROOT}/scripts/compose_scene.py)", "Grep(remotion-app/src/**)", "WebFetch", "WebSearch", "Task", "Agent"]
    cmd = ["claude", "-p", "--model", m["id"], "--effort", CLAUDE_EFFORT, "--output-format", "json", "--append-system-prompt-file", str(sysf),
           "--exclude-dynamic-system-prompt-sections"]
    cmd += ["--tools", "", "--no-session-persistence"] if no_tools else ["--allowedTools", *allowed, "--disallowedTools", *denied]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, input=prompt, cwd=ROOT, capture_output=True, text=True, timeout=OPUS_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise DM.LoiModel(DM.QUA_GIO, f"claude quá {OPUS_TIMEOUT} s") from None
    except OSError as e:
        raise DM.LoiModel(DM.LA, f"không chạy được claude: {e}") from None
    (r.mk / f"opus_{name}.out.json").write_text(p.stdout or "", encoding="utf-8")
    e = DM.loi_claude(p)
    if e:
        raise e
    res = json.loads(p.stdout)
    return {"text": res.get("result") or "", "sec": round(time.time() - t0, 1), "usd": res.get("total_cost_usd"), "usage": res.get("usage"), "turns": res.get("num_turns"), "id_that": DM.id_that(res)}


FILE_VIET = ("episode.json", "canh.json", "CAN_DOI_LOI.md", "LOI_KY_THUAT.md")  # model dự phòng chỉ ghi được đúng các file này
VIET_HO = """

# CÁCH TRẢ KẾT QUẢ (bạn không có công cụ và không ghi được file; máy ghi thay)
Mọi file cần đọc đã dán ở dưới. Chỗ nào ở trên bảo chạy lệnh hay mở file thì bỏ qua, máy tự kiểm rồi gửi lại lỗi cho bạn.
Trả về DUY NHẤT một khối JSON: {"files": {"<tên file>": <nội dung>}, "tom_tat": "3 dòng"}. Chỉ được dùng các tên: """ + ", ".join(FILE_VIET) + """.
File .json: đưa TOÀN BỘ nội dung dưới dạng đối tượng JSON, không phải phần thay đổi. File .md: chuỗi chữ. Không đổi file nào thì không đưa file đó."""


def viet_ho(r: Run, m, sys_txt: str, prompt: str, name: str) -> dict:
    """model dự phòng viết file cảnh: không cho công cụ, nhận file qua JSON, máy ghi vào episodes/<id>/ rồi --validate, tối đa 3 vòng"""
    mau = [ROOT / "examples" / d / f for d in (("mau_cu_ga_gio_qua",) if r.cu_ga else ("mau_cu_ke_quay_banh",) if r.cu_ke else ("mau_v6_dong_goi", "mau_v6_chup_anh") if r.v6 else ("mau_khuon_cu",)) for f in ("episode.json", "canh.json")]
    tra_cuu = [r.ep_dir / "BRIEF.md", r.ep_dir / "research.json", ROOT / "docs" / "QUY_TAC_HIEU_UNG.md", *mau]
    dan = lambda ds: "".join(f"\n\n===== {f.relative_to(ROOT) if f.is_relative_to(ROOT) else f.name} =====\n{f.read_text(encoding='utf-8')}" for f in ds if f.exists())  # noqa: E731
    tong, loi, ghi_duoc = {"sec": 0.0, "usd": None}, [], False
    for vong in range(1, 4):
        hoi = sys_txt + "\n\n" + prompt + VIET_HO + dan(tra_cuu) + "\n\n# BẢN ĐANG CÓ CỦA TẬP" + (dan([r.ep_json, r.ep_dir / "canh.json"]) or "\n(chưa có, viết mới)")
        hoi += ("\n\n# MÁY KIỂM BẢN BẠN VỪA TRẢ CÒN LỖI, sửa hết:\n- " + "\n- ".join(loi)) if loi else ""
        kq = DM.hoi(m, hoi, f"{name}_v{vong}", r.id, timeout=OPUS_TIMEOUT)
        tong = {**kq, "sec": tong["sec"] + kq["sec"], "usd": (tong["usd"] or 0) + kq["usd"] if kq.get("usd") else tong["usd"]}
        files = kq["parsed"].get("files") if isinstance(kq["parsed"], dict) else None
        if not isinstance(files, dict):
            loi = ["câu trả lời không phải JSON đúng mẫu {\"files\": {…}}"]
            continue
        for ten, nd in files.items():
            if ten not in FILE_VIET:
                print(f"[MAKE] bỏ file ngoài danh sách do {m['ten']} trả về: {str(ten)[:80]}")
                continue
            f = r.ep_dir / ten
            if ten.endswith(".json"):
                nd = DM.tach_json(nd) if isinstance(nd, str) else nd
                if not isinstance(nd, dict):
                    loi = [f"{ten} không phải đối tượng JSON"]
                    continue
                nd = json.dumps(nd, ensure_ascii=False, indent=1)
            if f.exists():
                shutil.copy2(f, r.mk / f"truoc_{name}_v{vong}_{ten}")
            f.write_text(str(nd), encoding="utf-8")
            ghi_duoc = True
        if r.ep_json.exists():
            NL.dong_bo(r.ep_json)
            loi = [e for e in validate(r.ep_json) if not e.startswith("cảnh báo") and not (r.s.get("locked_sha") and is_word_error(e))]
        else:
            loi = ["chưa có episode.json"]
        if not loi:
            break
    return {**tong, "ok": ghi_duoc, "text": f"{tong['text'][-800:] if ghi_duoc else m['ten'] + ' không trả file đúng mẫu sau 3 vòng'}"}


def manual_stop(r: Run, task: str, name: str, why: str = "sửa xong vẫn còn lỗi"):
    (r.mk / f"VIEC_CAN_VIET_{name}.md").write_text((writer_system_file(True, khoang_tap(r), r.cu_ga, r.cu_ke) if r.cu_ga or r.cu_ke else writer_system_file()).read_text(encoding="utf-8") + "\n\n" + episode_text(r)
                                                   + "\n\n# VIỆC\n" + task, encoding="utf-8")
    stop(r, 2, f"cần người viết ({why}) — bước {name}",
         f"Làm theo {r.mk / f'VIEC_CAN_VIET_{name}.md'}, sửa episodes/{r.id}/episode.json, rồi chạy lại:\n"
         f"  .venv/bin/python scripts/make_episode.py --id {r.id} --resume")


# ---------------------------------------------------------------- errors that live in the LOCKED WORDS (Sếp duyệt 20/12/2026)
# After the word lock (script_sha approved by C0) nobody may change phrases[].text in a layout pass, so an error that only a word
# change can fix is NOT blocking for dry_fix / gate_fix / qc_fix (nor the writer's own "_fix" pass): it goes to BAO_CAO as
# "lời đã khoá, chỉ báo cho Sếp" and costs no Opus fix pass (seen: 3 wasted fix passes on «đều» + a 13-word approved
# sentence, ~0,5 USD). Pronunciation stays fixable (ttsText is not part of script_sha) -> G4 / "đọc sai" are NOT word errors.
LOCKED_TAG = "lời đã khoá, chỉ báo cho Sếp"
WORD_ERRORS = ("câu ngoài ", "từ VieNeu hay đọc sai", "độ dài ước lượng", nr.MISMATCH_TAG)  # validate()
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
    """G3_length out of the allowed range (scripts/ngoai_le.py; the tail hold alone is a layout fix) — the only gate set by the words alone"""
    if name != "G3_length":
        return False
    rng, dur = g.get("range") or [], g.get("duration")
    return len(rng) == 2 and dur is not None and not NL.trong(dur, tuple(rng))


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


def writer(r: Run, task: str, name: str, model: str | None = None):
    """one writer call + one fix pass with the exact --validate errors (same model). After the word lock (C0 QUA) a
    change of spoken words is undone and the run stops (spec_A2 việc 4): Opus's version is kept as episode.proposed.json."""
    locked = r.s.get("locked_sha")
    t_start = time.time()
    ok, text = call_opus(r, task, name, model)
    if not ok:
        manual_stop(r, task, name, text)
    def hard_errs():
        NL.dong_bo(r.ep_json)
        bo_bua_cuoi(r)
        return locked_split(r, name, [e for e in validate(r.ep_json) if not e.startswith("cảnh báo")], is_word_error)
    errs = hard_errs()
    if errs:  # one more pass with the exact errors (after the lock: layout errors only)
        viec = "File episode.json còn lỗi kiểm tự động, sửa hết:\n- " + "\n- ".join(errs)
        ok, vi = call_opus(r, viec, name + "_fix", model)
        if not ok:
            manual_stop(r, viec, name + "_fix", vi)
        errs = hard_errs()
        mm = [e for e in errs if e.startswith(nr.MISMATCH_TAG)]
        if mm and not locked:  # luồng lời: kịch bản lệch lời đã khoá -> chặn, không ai tự sửa lời
            stop(r, 11, f"bước {name}: episode.json lệch lời thuyết minh đã khoá — CHẶN, không tự sửa lời", "\n".join(mm))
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
        how = (f"Sếp duyệt đổi lời -> sửa khối lời trong episodes/{r.id}/narration.md rồi chạy lại --resume (bước lời: lọc văn "
               "phong + C0 lại, Sếp duyệt lại; kịch bản tự cập nhật theo lời khoá mới)." if nr.load(r.ep_dir) is not None else
               "Sếp/điều phối duyệt đổi lời -> sửa episode.json rồi chạy lại với --unlock --resume.")
        stop(r, 8, f"bước {name}: người sửa báo lỗi chỉ sửa được bằng đổi lời đã khoá — KHÔNG tự chạy lại C0 + thu giọng",
             f"Lý do ({req}):\n{why}\n{how}")


# ---------------------------------------------------------------- Neon
def neon_call(r: Run, name: str, prompt: str, files: list[Path], timeout: int = 1500, step: str = "qc", mu=None) -> dict:
    """người soát / người chấm. step: c0 | qc -> bước soat_loi | cham_video của config/model_buoc.json; hết hạn mức thì sang model kế.
    mu() -> (prompt, files) cho model KHÔNG xem được video (chấm mù: không điểm, không nhận xét của bên nào)"""
    import neon

    def dem(m, kq):
        if m.khoa == "neon":
            r.s["ai_calls"]["neon"] += 1
        else:
            _account_claude(r, name, kq)
        r.save()
    try:
        return neon.hoi_buoc(step, r.id, name, prompt, files, timeout=timeout, so=r.so, rieng=(lambda m: (prompt, files) if m.xem_video else mu()) if mu else None, khi_xong=dem)
    except DM.DungModel as e:
        stop(r, 6, f"không có ai soát/chấm được «{name}»: {e}", "Không đổi người chấm vì điểm; đây là lỗi hoặc hết hạn mức. Báo Sếp, đợi hạn mức rồi chạy lại với --resume.")


C0_FORMAT = NL.dien("""

Trả về JSON:
{"verdict": "QUA" | "KHONG_QUA", "summary": "...",
 "sentences": [{"n": 1, "text": "...", "ok": true, "issues": ["..."], "fix": "câu đề xuất nếu lỗi", "sources": ["mã nguồn"]}],
 "cta_promise_ok": true, "repeated_ideas": [], "vieneu_hard_words": []}
Lỗi văn phong nhỏ không phải lỗi; lỗi là: số/khẳng định
không có nguồn, sai luật, sai logic ngoài đời, phép tính sai, lời hứa CTA không làm được, lặp ý, từ VieNeu khó.
Luật viết DNA của kênh (docs/DNA.md, Sếp duyệt 20/12/2026, sửa 23/12/2026) — câu vi phạm các mục sau là LỖI ("ok": false):
hướng dẫn lách (mượn giấy tờ, tài khoản ảo, shop phụ, IP giả); số trên màn hình hay trong lời không có nguồn; lời mời cuối quá
<<moi>> câu hoặc đọc tên nhóm; câu 1 nghe riêng không hiểu chuyện gì, hoặc câu 2 không trả lời / không lật ý câu 1; nói đề xuất, dự thảo
hay điều chưa tới ngày hiệu lực như thể ĐÃ áp dụng; hạn chót hoặc ngưỡng của luật bị làm tròn hay nói lệch nguồn. Các mục sau chỉ
ghi vào "issues" (KHÔNG đánh trượt): mở câu "Bước một:", "Ví dụ:", "Thực tế,"; chữ "nhưng" lặp nhiều (dùng ở chỗ lật ý, kể cả đầu
câu, là ĐÚNG); định nghĩa kiểu sách; tiền ví dụ là số lẻ khó nhớ (nên tròn, quy ra tiền thật); nói về luật, chính sách mà thiếu ngày
áp dụng; rủi ro nói kiểu doạ; mạch không theo thứ tự làm thật; cuối bài chưa đúng thứ tự câu tóm ý -> câu gợi một trường hợp riêng để
người xem muốn hỏi -> lời mời; kết bằng gõ số hay gõ từ khoá.
Chuyện minh hoạ của một nhân vật là được, miễn lời không nói hay ám chỉ là chuyện có thật.
Độ dài: ưu tiên <<dai>> giây (<<cau>> câu), được dài hơn miễn video dưới <<tran>> giây. KHÔNG đánh trượt vì bài dài hơn <<dai_max>> giây. Bài dài như vậy
thì báo LỖI ở câu lạc sang chủ đề khác (phải tách tập); câu cắt đi mà người xem vẫn hiểu đúng và làm theo được thì ghi vào "issues", không đánh trượt.
Câu được ghi là SẾP ĐÃ DUYỆT: không đề nghị viết lại cho hay hơn, để trống "fix"; vẫn báo "ok": false khi phạm lỗi chặn.

LỚP LỜI (item 47, Sếp duyệt 21/12/2026, thêm G7 và G8 ngày 24/12/2026): C0 + 8 cổng nhị phân trong CÙNG lượt chấm này. Mỗi cổng chỉ bắt ĐÚNG 1 lỗi, trả
{"dat": true|false, "ly_do": "<1 câu>", "cau": [số câu liên quan]} — KHÔNG chấm thang điểm:
- "G1" tắt tiếng / đọc riêng CÂU 1 vẫn hiểu ngay chuyện gì: viết như câu nói, có nỗi đau cụ thể, tình huống thật hoặc con số có
  nguồn; KHÔNG bắt buộc là câu hỏi; không chào hỏi, không mở chung chung.
- "G2" có cú bẻ (Break) trong 2 câu đầu: câu 2 trả lời ngay / lật điều người xem tưởng; câu ăn tiền không trôi xuống sau câu 3.
- "G3" nối ý: KHÔNG có chỗ nối kiểu "và rồi…", "tiếp theo là…" liệt kê phẳng; mạch theo thứ tự làm thật (NHƯNG / BỞI VẬY / Xong thì…).
- "G4" chống rác: đối thủ đổi mỗi logo rồi đăng y chang được không? Được (chung chung, không số có nguồn, không ví dụ thật) -> TRƯỢT.
- "G5" mỗi câu thêm 1 tin mới hoặc đổi cảm xúc (luật cắt Walter Murch); có câu lặp ý / câu đệm -> TRƯỢT (ghi số câu).
- "G6" dựng hình được theo nghĩa đen: mỗi câu có 1 vật / con số / hành động cụ thể để minh hoạ đúng nghĩa (không ẩn dụ phải
  vẽ người, không khái niệm trống); câu không minh hoạ được -> TRƯỢT (ghi số câu).
- "G7" giữ người xem: quanh giây <<giu>> có một câu mang TIN MỚI hoặc LẬT Ý làm người ta muốn nghe tiếp (bài trên <<dai_max>> giây: cứ <<giu>>
  giây một câu). Không có, hoặc câu đó chỉ là câu đệm -> TRƯỢT.
- "G8" trả lời điều đã hứa: điều câu 1–2 hỏi, hứa hay úp mở được thân bài trả lời rõ. Còn bỏ lửng -> TRƯỢT (ghi điều chưa trả lời).
Thêm vào JSON: "cong": {"G1": {...}, "G2": {...}, "G3": {...}, "G4": {...}, "G5": {...}, "G6": {...}, "G7": {...}, "G8": {...}}

Chấm thêm 3 điểm (Đợt 3, Sếp duyệt; mục "hook" cũ đã gộp vào G1+G2) — mỗi mục {"ok": true|false, "ly_do": "...", "cau": [..]}:
- "nguoi_moi_hieu": người mới cũng hiểu — thuật ngữ nào cũng được giải thích bằng lời thường; có ít nhất 1 ví dụ thật.
- "khan_gia": đúng khán giả của RIÊNG chủ đề này (mục "khan_gia" trong research.json, hoặc dòng người xem trong BRIEF.md; không có thì
  suy từ chủ đề): <<vi_du>>. Không trượt chỉ vì dùng sàn hay tiền trong nước cho chuyện trong nước.
- "cta_nhom": lời mời cuối mời vào nhóm ở bình luận, nơi có nhiều cao thủ giải đáp; KHÔNG đọc tên nhóm; KHÔNG đòi phải nhắc thuế hay LLC.
Thêm vào JSON: "bon_diem": {"nguoi_moi_hieu": {...}, "khan_gia": {...}, "cta_nhom": {...}}
"verdict" là "QUA" chỉ khi mọi câu ok VÀ G1–G8 đều "dat": true VÀ cả 3 mục "bon_diem" đạt.

ĐỌC NHƯ NGƯỜI MỚI (Sếp duyệt 24/12/2026), làm sau cùng, tách riêng: đọc từng câu theo thứ tự, mỗi câu ĐÚNG MỘT LẦN như đang nghe, chỉ biết những câu
đã nghe trước đó, chưa biết gì về chuyện này. Câu nào phải quay lại đọc lần hai mới hiểu thì ghi vào "doc_lai". Hay gặp: "nó", "cái đó", "bên kia" không rõ
chỉ ai; không rõ ai làm việc đó; nhảy bước; nhồi hai ba ý vào một câu; phủ định chồng nhau; so sánh thiếu một vế; một chữ hiểu được hai nghĩa; chữ nghề.
Chỉ ghi câu làm người nghe khựng lại, không ghi câu mà bạn thấy viết khác thì hay hơn. Đọc kỹ rồi mà không có câu nào thì trả danh sách rỗng.
Mục này KHÔNG tính vào "verdict", cũng không đánh trượt "nguoi_moi_hieu" vì nó.
Thêm vào JSON: "doc_lai": [{"cau": <số câu>, "ban": <số bản mở đầu nếu là câu mở đầu, không thì bỏ>, "chu": "<nguyên văn câu>", "vuong": "<cụm chữ làm khựng>",
"ly_do": "<người mới hiểu nhầm hay hỏi lại điều gì>", "de_xuat": "<câu viết lại, giữ ý, giữ số>"}]""")
BON_DIEM = ("nguoi_moi_hieu", "khan_gia", "cta_nhom")  # "hook" cũ gộp vào cổng G1 + G2 (item 47)
LOI_GATES = nr.CONG  # lớp LỜI: 8 cổng nhị phân ĐẠT/TRƯỢT + 1 câu lý do, cùng lượt Neon với C0


def cau_da_duyet(cau: list[int]) -> str:
    """ghi chú cho C0: câu Sếp đã duyệt thì không đề nghị viết lại, chỉ báo lỗi chặn"""
    return f"\n\nSẾP ĐÃ DUYỆT: câu {', '.join(map(str, cau))}. Không đề nghị viết lại các câu này; chỉ báo khi phạm lỗi chặn.\n" if cau else ""


def c0_loi_o_cau_duyet(rv: dict, duyet: list[int]) -> bool:
    """True khi MỌI chỗ C0 chặn đều nằm ở câu Sếp đã duyệt: báo Sếp, máy không tự viết lại. Lỗi không chỉ rõ câu nào thì vẫn sửa như thường."""
    cau = [x.get("n") or x.get("index") for x in rv.get("sentences", []) if not x.get("ok", True)]
    for x in [(rv.get("cong") or {}).get(g) or {} for g in LOI_GATES if not gate_ok(rv, g)] + [(rv.get("bon_diem") or {}).get(k) or {} for k in BON_DIEM if not ((rv.get("bon_diem") or {}).get(k) or {}).get("ok")]:
        c = x.get("cau")
        cau += (c if isinstance(c, list) else [c]) or [None]
    cau += [None] * len(ban_truot(rv))  # bản mở đầu trượt thì máy viết lại bản đó, không phải báo Sếp
    return bool(cau) and all(c in duyet for c in cau)


def ban_truot(rv: dict) -> dict[int, str]:
    """bản mở đầu C0 đánh trượt -> lý do"""
    return {int(k): v for k, v in (rv.get("ban_loi") or {}).items()}


def _chu_tron(s) -> str:
    return " ".join(re.findall(r"\w+", str(s or "").lower()))


def xet_doc_lai(rv: dict, v: dict, lines: list[str], cua_sep: set[str], ban: list[dict] = ()) -> dict:
    """lượt đọc như người mới trong cùng phiếu C0: câu máy viết mà phải đọc lại mới hiểu thì phiếu KHÔNG QUA để người viết viết lại;
    câu Sếp đã duyệt hoặc tự viết (và câu không tìm thấy trong lời) thì chỉ cảnh báo. Người soát bỏ sót mục này = chưa đọc = chưa qua"""
    rv = {**rv, "qua_tru_doc_lai": rv["verdict"] == "QUA", "doc_lai": [], "canh_bao_doc_lai": []}
    if not isinstance(v.get("doc_lai"), list):
        return {**rv, "verdict": "KHONG_QUA", "doc_lai_thieu": True}
    cho = [(c, i, None) for i, c in enumerate(lines, 1)] + [(c, i, k) for k, b in enumerate(ban, 1) for i, c in enumerate(b["cau"], 1)]
    sep = {_chu_tron(c) for c in cua_sep}
    for x in v["doc_lai"]:
        if not isinstance(x, dict) or not str(x.get("ly_do") or x.get("vuong") or "").strip():
            continue
        trung = [y for y in cho if _chu_tron(y[0]) == _chu_tron(x.get("chu"))] or [y for y in cho if not x.get("chu") and y[1] == x.get("cau") and y[2] == (x.get("ban") if y[1] <= nr.CAU_MO and ban else None)]
        y = {k: x.get(k) for k in ("vuong", "ly_do", "de_xuat")}
        if trung:
            c, i, k = next((t for t in trung if t[2]), trung[0])
            y.update(cau=i, chu=c, **({"ban": k} if k else {}))
        else:
            y.update(cau=x.get("cau"), chu=x.get("chu"))
        rv["doc_lai" if trung and _chu_tron(y["chu"]) not in sep else "canh_bao_doc_lai"].append(y)
    if rv["doc_lai"]:
        rv["verdict"] = "KHONG_QUA"
    return rv


def thoi_doc_lai(rv: dict) -> dict:
    """hết số vòng C0 mà chỉ còn câu khó nghe: không giữ lời lại, chuyển thành cảnh báo để Sếp quyết"""
    if not rv.get("doc_lai"):
        return rv
    return {**rv, "verdict": "QUA" if rv["qua_tru_doc_lai"] else rv["verdict"], "canh_bao_doc_lai": [*rv.get("canh_bao_doc_lai", []), *rv["doc_lai"]], "doc_lai": [],
            "ghi_chu_doc_lai": f"hết {CAP_C0} vòng soát vẫn còn {len(rv['doc_lai'])} câu người mới phải đọc lại"}


CU_HUA_TEN = {"hua": "thiếu SỰ VIỆC CÒN BỎ NGỎ trong 3 câu đầu", "mot_cho": "phải CHỈ MỘT CHỖ BỎ NGỎ, không câu hẹn hay úp mở giả", "nhac": "thiếu câu NHẮC giữa bài",
              "tra_loi": "thiếu câu TRẢ LỜI trước lời mời"}


def xet_cu_hua(rv: dict, v: dict, lines: list[str], cta: int, bat_buoc: bool) -> dict:
    """khuôn cu_ke: cú hứa đầu video trong cùng phiếu C0. Máy chỉ soát thêm vị trí, và câu người soát chỉ ra có phải toàn câu hẹn không. cta = số thứ tự câu đầu của lời mời.
    bat_buoc: lời viết mới thì thiếu là KHÔNG QUA để viết lại; lời có từ trước hoặc có câu Sếp đã duyệt thì chỉ nhắc"""
    ch, ra, thieu = v.get("cu_hua") if isinstance(v.get("cu_hua"), dict) else {}, {}, []
    for k, ten in CU_HUA_TEN.items():
        x = ch.get(k) if isinstance(ch.get(k), dict) else {}
        cau = x.get("cau") if isinstance(x.get("cau"), list) else [x.get("cau")]
        cau = [i for i in cau if isinstance(i, int) and not isinstance(i, bool)]
        dat, ly_do = x.get("dat") is True, str(x.get("ly_do") or ("-" if x else "người soát không chấm mục này"))
        if dat and k == "hua" and cau and min(cau) > 3:
            dat, ly_do = False, f"sự việc tới câu {min(cau)} mới có"
        if dat and k == "hua" and cau and all(ai_style.la_cau_hen(lines[i - 1]) for i in cau if 0 < i <= len(lines)):
            dat, ly_do = False, f"câu {', '.join(map(str, cau))} chỉ hẹn kể sau, chưa kể việc gì đã xảy ra"
        if dat and k == "tra_loi" and cau and min(cau) >= cta:
            dat, ly_do = False, f"câu trả lời ở câu {min(cau)}, đã sang phần lời mời"
        ra[k] = {"dat": dat, "cau": cau, "ly_do": ly_do}
        if not dat:
            thieu.append(f"{ten}: {ly_do}")
    rv = {**rv, "cu_hua": ra, "cu_hua_thieu": thieu, "cu_hua_bat_buoc": bat_buoc}
    if thieu and bat_buoc:
        rv.update(qua_tru_cu_hua=rv["verdict"], verdict="KHONG_QUA")
    return rv


def thoi_cu_hua(rv: dict) -> dict:
    """hết số vòng C0 mà vẫn thiếu cú hứa: không giữ lời lại, trình kèm cảnh báo để Sếp quyết"""
    return {**rv, "verdict": rv["qua_tru_cu_hua"], "cu_hua_bat_buoc": False} if rv.get("cu_hua_thieu") and rv.get("cu_hua_bat_buoc") else rv


def c0(r: Run) -> dict:
    from script_review import make_prompt
    prompt = make_prompt(r.ep_json).split("## Trả kết quả")[0] + C0_FORMAT
    files = [p for p in (r.ep_dir / "BRIEF.md", r.ep_dir / "research.json", ROOT / "docs" / "VIENEU_TU_KHO.md") if p.exists()]
    files += [p for p in r.ep_dir.glob("NGUON_GOC*.md")]
    res = neon_call(r, "c0", prompt, files, timeout=900, step="c0")
    review = {"script_sha": script_sha(r.ep_json), **_c0_review(res["parsed"] or {}, res, f"{ten_viet(r)} (make_episode.py)")}
    review = xet_doc_lai(review, res["parsed"] or {}, ep_lines(r.ep_json), set())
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
                for k in BON_DIEM if not ((rv.get("bon_diem") or {}).get(k) or {}).get("ok")) + \
        "".join(f"\n- cổng {g} TRƯỢT: {((rv.get('cong') or {}).get(g) or {}).get('ly_do', '(người soát không chấm cổng này)')}"
                + (f" (câu {((rv.get('cong') or {}).get(g) or {}).get('cau')})" if ((rv.get('cong') or {}).get(g) or {}).get('cau') else "")
                for g in LOI_GATES if not gate_ok(rv, g)) + \
        "".join(f"\n- bản mở đầu {k} TRƯỢT: {v}" for k, v in ban_truot(rv).items()) + \
        "".join(f"\n- {'bản mở đầu ' + str(x['ban']) + ' ' if x.get('ban') else ''}câu {x['cau']} người mới phải đọc lại mới hiểu: «{x['chu']}» — vướng ở «{x.get('vuong') or '-'}»: {x.get('ly_do') or '-'}. "
                f"Viết lại cho nghe một lần là hiểu, giữ ý, giữ số" + (f" → đề xuất: {x['de_xuat']}" if x.get("de_xuat") else "") for x in rv.get("doc_lai") or []) + \
        ("\n- người soát bỏ sót lượt đọc như người mới" if rv.get("doc_lai_thieu") else "") + \
        ("".join(f"\n- cú hứa đầu video, {x}" for x in rv.get("cu_hua_thieu") or []) if rv.get("cu_hua_bat_buoc") else "")


def gate_ok(rv: dict, g: str) -> bool:
    """cổng lời đạt? (thiếu = chưa chấm = trượt; nhận cả "dat" lẫn "ok")"""
    x = (rv.get("cong") or {}).get(g) or {}
    return bool(x.get("dat", x.get("ok", False)))


K5_PROMPT = NL.dien("""Bạn là NGƯỜI CHẤM ĐỘC LẬP (Checker) video linh vật 9:16 tiếng Việt của kênh "Kiến thức Ecom" — tập {id}. Bạn chỉ chấm, không sửa.

File trong thư mục làm việc:
- FINAL.mp4 — video cần chấm: XEM VÀ NGHE TRỌN video (hình + tiếng).
- RUBRIC_CHECKER.md — rubric chấm (lỗi chặn + thang 100 điểm). Chấm đúng theo rubric này.
- QUY_TAC_HIEU_UNG.md — quy tắc hiệu ứng và âm thanh theo nghĩa câu.
- episode.json — kịch bản (phrases[].text = lời đọc; cards = thẻ hình dự kiến).
- BRIEF.md — nguồn số liệu, luật.
- qc_contact_1s.jpg — mỗi giây 1 khung có ghi giây; qa_report.json — kết quả cổng tự động.
{extra}
Lưu ý: với TỪNG câu, đối chiếu hiệu ứng nhấn trên màn với nghĩa câu (VS chỉ khi so sánh; gạch/X đỏ chỉ khi phủ định; highlight/khoanh
đúng chi tiết đang nói; dòng tiền đúng chiều; nhãn không lộ đáp án trước lời đọc). Âm thanh: SFX theo nghĩa, nhạc giữ đều dưới giọng.
Soi kỹ: mọi con số trên màn hình phải đúng và có nguồn trong BRIEF; ảnh có người/tay/chữ tiếng Anh; chữ bị cắt/tràn; khung gần trống
hoặc ô chờ trống; hình lạc ý câu; nền tối phủ rộng. MỌI nhận xét về hình, khen cũng như chê, phải kèm "giay" và chỉ tả
thứ THẬT SỰ thấy trên khung ở đúng giây đó (tên vật, chữ, số đúng như trên màn): máy sẽ cắt khung ở giây ấy cho người khác đối chiếu, tả sai nhiều thì
phiếu bị bỏ. Không chắc thì mở lại video ở giây đó rồi mới ghi. Chấm thêm 3 mục phụ (thang 10): nhận ra kênh (khung, màu,
linh vật nhất quán), không lặp (không rập khuôn tập trước / trong tập; trùng kiểu mở đầu với tập trước thì KHÔNG trừ điểm), âm thanh & chuyển động.

Phần 9, 10, 11 (mở đầu 3 giây, nhịp giữa bài, lời mời): chấm ĐÚNG theo mốc điểm trong rubric, bắt đầu từ mốc giữa rồi cộng trừ. Mỗi phần phải
có bằng chứng: giây nào, trên màn hình và trong lời có gì. Điểm tối đa chỉ khi bằng chứng khớp mốc cao nhất; không nêu được bằng chứng thì
không được cho quá nửa số điểm. Tổng điểm do máy cộng từ các phần.

Trả về JSON:
{{"ket_luan": "ĐẠT" | "TRƯỢT", "diem": <0-100>, "loi_chan": [{{"ma": "X?", "giay": <s>, "mo_ta": "...", "phan": "hinh|am_thanh|loi"}}],
 "diem_phan": {{{{PHAN}}}},
 "bang_chung": {{"9": [{{"giay": <0–3>, "thay": "hình và lời lúc đó"}}, …], "10": [{{"giay": <s>, "thay": "..."}}, …], "11": [{{"giay": <s>, "thay": "..."}}]}},
 "sua_mo_dau": {{"phan": "hinh|loi", "de_xuat": "<phần 9 dưới MOC_MO điểm thì ghi cách sửa cụ thể, không thì để trống>"}},
 "muc_phu": {{"nhan_ra_kenh": <0-10>, "khong_lap": <0-10>, "am_thanh_chuyen_dong": <0-10>}},
 "loi_so_lieu_ban_quyen": [{{"giay": <s>, "mo_ta": "..."}}],
 "hieu_ung_tung_cau": [{{"cau": <n>, "giay": <s>, "hop_nghia": true|false, "ghi_chu": "..."}}],
 "loi_can_sua": [{{"giay": <s>, "cau": <n>, "loi": "...", "de_xuat": "...", "phan": "hinh|am_thanh|loi"}}]}}
"phan" của mỗi lỗi: "loi" CHỈ khi phải đổi chữ trong lời đọc (phrases[].text) mới hết lỗi; phát âm / ngữ điệu / nhịp đọc là
"am_thanh" (sửa bằng cách viết cho giọng đọc); thẻ, ảnh, chữ trên màn, chuyển động là "hinh". Mở đầu yếu thì tìm cách sửa HÌNH trước
(hình vào sớm hơn, con số to hơn, vật rõ hơn); "sua_mo_dau" ghi "loi" chỉ khi không hình nào cứu được hai câu đó.
""").replace("{{PHAN}}", ", ".join(f'"{k}": <x/{v}>' for k, v in CHAM["phan"].items())).replace("MOC_MO", str(CHAM["mo_dau_toi_thieu"]))


def diem_mo_dau(v: dict) -> float:
    x = (v.get("diem_phan") or {}).get(CHAM["mo_dau"])
    return x if _la_so(x) else 0


def _la_so(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def k5_thieu(v: dict) -> list[str]:
    """phiếu chấm còn thiếu gì thì chưa dùng được: đủ điểm từng phần trong thang, phần 9–11 có bằng chứng kèm giây"""
    p, bc = v.get("diem_phan") or {}, v.get("bang_chung") or {}
    ra = [f"điểm phần {k} (0–{m})" for k, m in CHAM["phan"].items() if not (_la_so(p.get(k)) and 0 <= p[k] <= m)]
    for k in CHAM["can_bang_chung"]:
        co = [x for x in (bc.get(k) if isinstance(bc.get(k), list) else []) if isinstance(x, dict) and _la_so(x.get("giay")) and str(x.get("thay") or "").strip()]
        if k == CHAM["mo_dau"]:
            co = [x for x in co if x["giay"] <= 3.5]
        if not co:
            ra.append(f"bằng chứng kèm giây cho phần {k}" + (" (trong 3 giây đầu)" if k == CHAM["mo_dau"] else ""))
    return ra


def qc_pass(v: dict, gates_ok: bool) -> bool:
    m = v.get("muc_phu") or {}
    return (gates_ok and not k5_thieu(v) and diem_mo_dau(v) >= CHAM["mo_dau_toi_thieu"] and (v.get("diem") or 0) >= PASS_SCORE and not v.get("loi_chan") and not v.get("loi_so_lieu_ban_quyen")
            and m.get("nhan_ra_kenh", 10) >= 8 and m.get("khong_lap", 10) >= 7 and m.get("am_thanh_chuyen_dong", 10) >= 7)


def ghi_chu_bua(r: Run) -> str:
    """dặn người chấm: tập có búa mở màn thì khoảng đầu chưa có lời, chưa có phụ đề là đúng khuôn"""
    if not la_v6(r.ep_json):
        return ""
    import khuon6
    fc = khuon6.tim_canh(r.ep_json)
    if khuon6.bua_cuoi(json.loads(r.ep_json.read_text(encoding="utf-8-sig")), json.loads(fc.read_text(encoding="utf-8")) if fc.exists() else None):
        return "\nTập này gõ búa ở câu tóm ý, trước câu gợi và lời mời: đúng khuôn của tập, không trừ điểm vì vị trí búa.\n"
    return (f"\nTập này MỞ MÀN bằng một nhát búa: cú giơ búa, gõ đúng 1 phát, bàn rút đi rồi mới đọc câu 1 (khoảng giây {khuon6.BD['cau_1']}, tối đa {khuon6.BD['cau_1_toi_da']}). Trong khoảng đó chưa có lời và "
            "chưa có phụ đề là ĐÚNG KHUÔN, không trừ điểm. Phần 9 chấm theo dòng \"Búa mở màn\" ở mục B1 của rubric. "
            + ("Đây là khuôn cu_ga (mục \"Khuôn cu_ga\" của rubric): cuối bài cú cốc đầu gà đúng chữ cuối, đó là cảnh chữ ký cố định của khuôn, KHÔNG phải nhát búa thứ hai.\n" if khuon_tap(r.ep_json) == KHUON_CU_GA
               else "Cuối bài KHÔNG có búa; thấy búa lần thứ hai thì ghi là lỗi.\n")
            + ("Đây là khuôn cu_ke (mục \"Khuôn cu_ke\" của rubric): cú luật sư tự kể chuyện của cú, xưng \"mình\", có mặt ở hầu hết cảnh, không có thẻ đề mục.\n" if khuon_tap(r.ep_json) == KHUON_CU_KE else ""))


def goi_cham_mu(r: Run, n: int, mp4: Path, files: list[Path], them: str = "") -> tuple[str, list[Path]]:
    """gói cho người chấm không xem được video: khung hình + bản chép tiếng thay MP4. Chấm mù: bỏ điểm và lỗi lần trước, bỏ bảng ý đồ hiệu ứng,
    episode.json chỉ còn lời đọc và số hợp lệ (không còn ghi chú của người viết)"""
    d = r.mk / f"qc{n}" / "goi"
    d.mkdir(parents=True, exist_ok=True)
    ep = json.loads(r.ep_json.read_text(encoding="utf-8"))
    gon = {k: ep.get(k) for k in ("id", "khuon", NL.KHOA, "validNumbers") if ep.get(k) is not None}
    gon["segments"] = [{"id": s.get("id"), "phrases": [{"text": p["text"]} for p in s["phrases"]]} for s in ep["segments"]]
    (d / "episode.json").write_text(json.dumps(gon, ensure_ascii=False, indent=1), encoding="utf-8")
    khung, dan = DM.goi_xem(mp4, d / "khung")
    kh = khoang_tap(r)
    extra = (NL.ghi_chu(kh) + f"Lỗi chặn X7 của rubric: phần độ dài tính theo {NL.doan_dai(kh.dai)} s (cảnh cuối đứng yên > 3 s vẫn là lỗi).\n") if kh.khai else ""
    extra += ghi_chu_bua(r)
    giu = [f for f in files if f.exists() and f.name not in ("FINAL.mp4", "episode.json", "BANG_HIEU_UNG.md")]
    return K5_PROMPT.format(id=r.id, extra=extra + them) + dan, [*giu, d / "episode.json", *khung]


def qc(r: Run, n: int, mp4: Path, gates_ok: bool, tran: int = 0) -> dict:
    """tran = số lần chấm tối đa: còn lượt thì phiếu tả sai quá nhiều bị bỏ (entry["bo"]) để chấm lại; hết lượt thì giữ và ghi rõ"""
    qcd = r.out / "qc"
    tmp = r.mk / f"qc{n}"
    tmp.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mp4, tmp / "FINAL.mp4")
    files = [tmp / "FINAL.mp4", ROOT / "docs" / "RUBRIC_CHECKER.md", ROOT / "docs" / "QUY_TAC_HIEU_UNG.md", r.ep_json,
             r.ep_dir / "BRIEF.md", qcd / "qc_contact_1s.jpg", qcd / "qa_report.json"]
    files += [p for p in (r.ep_dir / "BANG_HIEU_UNG.md",) if p.exists()]
    extra = "- BANG_HIEU_UNG.md — bảng hiệu ứng dự kiến từng câu.\n" if (r.ep_dir / "BANG_HIEU_UNG.md").exists() else ""
    kh = khoang_tap(r)
    if kh.khai:
        extra += NL.ghi_chu(kh) + f"Lỗi chặn X7 của rubric: phần độ dài tính theo {NL.doan_dai(kh.dai)} s (cảnh cuối đứng yên > 3 s vẫn là lỗi).\n"
    extra += ghi_chu_bua(r)
    if r.s["qc"] and r.s["qc"][-1].get("bo"):
        extra += ("\nPhiếu chấm trước của ĐÚNG video này đã bị bỏ vì tả nhiều thứ không có trên khung hình. Chấm lại từ đầu, "
                  "mở từng giây ra xem rồi mới tả.\n")
    prev = next((q for q in reversed(r.s["qc"]) if not q.get("bo")), None)
    if n > 1 and prev:
        extra += (f"\nĐây là LẦN CHẤM {n}. Lần trước {prev.get('diem')} điểm với các lỗi dưới đây; người làm đã sửa. Soi KỸ các giây đó "
                  f"(± 2 s) xem đã hết lỗi chưa, rồi chấm lại toàn video:\n" +
                  "\n".join(f"  - {x.get('giay')}s: {x.get('loi') or x.get('mo_ta')}" for x in prev.get("issues", [])) + "\n")
    mu = lambda them="": lambda: goi_cham_mu(r, n, mp4, files, them)  # noqa: E731
    res = neon_call(r, f"k5_r{n}", K5_PROMPT.format(id=r.id, extra=extra), [f for f in files if f.exists()], timeout=1500, step="qc", mu=mu())
    v, sec = res["parsed"] or {}, res["seconds"]
    thieu = k5_thieu(v)
    if thieu + DCH.thieu_giay(v):  # phiếu chấm thiếu điểm phần, bằng chứng hoặc giây của nhận xét về hình: hỏi lại đúng 1 lần
        nhac = "\nPhiếu vừa rồi THIẾU: " + "; ".join(thieu + DCH.thieu_giay(v)) + ". Chấm lại, trả đủ JSON.\n"
        res = neon_call(r, f"k5_r{n}_lai", K5_PROMPT.format(id=r.id, extra=extra + nhac), [f for f in files if f.exists()], timeout=1500, step="qc", mu=mu(nhac))
        v, sec = res["parsed"] or v, sec + res["seconds"]
        thieu = k5_thieu(v)
    if all(_la_so((v.get("diem_phan") or {}).get(k)) for k in CHAM["phan"]):  # tổng do máy cộng, không lấy số người chấm tự cộng
        v["diem_nguoi_cham_ghi"], v["diem"] = v.get("diem"), round(sum(min(m, max(0, v["diem_phan"][k])) for k, m in CHAM["phan"].items()), 1)
    dc = DCH.doi_chieu(v, mp4, tmp / "doi_chieu_hinh", nguoi_cham=DM.model(res.get("model") or DM.chinh("cham_video").khoa).khoa)
    v = DCH.bo_ta_sai(v, dc)
    mo, sua = diem_mo_dau(v), v.get("sua_mo_dau") if isinstance(v.get("sua_mo_dau"), dict) else {}
    yeu, can_loi = mo < CHAM["mo_dau_toi_thieu"], str(sua.get("phan", "")).strip().lower() in ("loi", "lời")
    rounds = r.out / "rounds"
    rounds.mkdir(exist_ok=True)
    keep = rounds / f"r{n}.mp4"
    shutil.copy2(mp4, keep)
    if (qcd / "qc_contact_1s.jpg").exists():
        shutil.copy2(qcd / "qc_contact_1s.jpg", rounds / f"r{n}_contact_1s.jpg")
    issues = [*({"giay": x.get("giay"), "loi": f"[{x.get('ma')}] {x.get('mo_ta')}", "phan": x.get("phan")} for x in v.get("loi_chan", [])),
              *({"giay": x.get("giay"), "loi": "[số liệu/bản quyền] " + str(x.get("mo_ta"))} for x in v.get("loi_so_lieu_ban_quyen", [])),
              *v.get("loi_can_sua", [])]
    if yeu and not thieu:  # luôn thử sửa HÌNH trước; lần chấm sau vẫn yếu mà chỉ lời mới cứu được thì main() dừng báo Sếp
        issues.insert(0, {"giay": 0, "cau": 1, "loi": f"[mở đầu] 3 giây đầu {mo:g}/{CHAM['phan'][CHAM['mo_dau']]}, cần ít nhất {CHAM['mo_dau_toi_thieu']}", "phan": "hinh",
                          "de_xuat": (str(sua.get("de_xuat") or "") + " Sửa bằng hình: hình đúng chuyện hiện ngay giây đầu, con số hoặc vật chính thật to, có chuyển động khi câu 1 đang đọc.").strip()})
    entry = {"round": n, "diem": v.get("diem"), "ket_luan": v.get("ket_luan"), "muc_phu": v.get("muc_phu"), "gates_ok": gates_ok,
             "mo_dau": mo, "mo_dau_can_doi_loi": bool(yeu and can_loi and not thieu), "locked_sha": r.s.get("locked_sha"), "diem_phan": v.get("diem_phan"),
             "bang_chung": v.get("bang_chung"), "thieu": thieu, "sua_mo_dau": sua,
             "pass": qc_pass(v, gates_ok), "mp4": str(keep), "neon": res["stem"] + ".json", "nguoi_cham": DM.model(res.get("model") or DM.chinh("cham_video").khoa)["ten"], "khong_xem_duoc": v.get("khong_xem_duoc"), "issues": issues,
             "doi_chieu_hinh": {k: dc[k] for k in ("sai", "da_xem", "qua_nguong", "nguoi_xem", "loi")}, "ta_sai": [x for x in dc["dong"] if x["ket_qua"] == "sai"],
             "sec": sec}
    if dc["qua_nguong"] and n < tran:  # còn lượt chấm: bỏ phiếu này, chấm lại đúng video này
        entry.update({"bo": f"tả sai {dc['sai']}/{dc['da_xem']} nhận xét về hình", "pass": False, "mo_dau_can_doi_loi": False})
    r.s["qc"].append(entry)
    r.save()
    return entry


def mo_dau_het_cach(r: Run, het_luot: bool = False):
    """mở đầu vẫn yếu sau khi đã sửa hình (hoặc hết lượt chấm) mà người chấm nói chỉ đổi lời mới được: lời đã khoá nên dừng báo Sếp"""
    q = r.s["qc"][-1] if r.s["qc"] else {}
    if q.get("mo_dau_can_doi_loi") and not q.get("pass") and (sum(not x.get("bo") for x in r.s["qc"]) > 1 or het_luot) and q.get("locked_sha") == r.s.get("locked_sha"):
        why = f"mở đầu {q['mo_dau']:g}/{CHAM['phan'][CHAM['mo_dau']]}: {(q.get('sua_mo_dau') or {}).get('de_xuat') or 'cần đổi hai câu đầu'}"
        r.s["word_change_needed"] = {"step": f"qc{q['round']}", "why": why}
        stop(r, 8, "mở đầu chưa đạt, sửa hình không đủ, chỉ còn cách đổi lời đã khoá: báo Sếp",
             f"{why}\nBản tốt nhất vẫn nằm trong báo cáo. Sếp đồng ý đổi: sửa 2 câu đầu trong episodes/{r.id}/narration.md (hoặc duyệt lại bằng --hook <số> để lấy bản "
             "mở đầu khác) rồi chạy --resume.")


def cham(r: Run, n: int, mp4: Path, gates_ok: bool, tran: int) -> tuple[int, dict]:
    """chấm lần n; phiếu bị bỏ vì tả sai quá nhiều thì chấm lại ngay đúng video đó, mỗi lần đều tính vào trần -> (số lần đã chấm, phiếu dùng được)"""
    while True:
        t0 = time.time()
        q = qc(r, n, mp4, gates_ok, tran)
        r.step(f"7 QC K5 lần {n}", time.time() - t0, f"{q['diem']} điểm, {'BỎ PHIẾU: ' + q['bo'] if q.get('bo') else 'ĐẠT' if q['pass'] else 'chưa đạt'}")
        if not q.get("bo"):
            return n, q
        print(f"[MAKE] lần chấm {n} {q['bo']} -> bỏ phiếu, chấm lại (lần {n + 1}/{tran}, tính vào số lần chấm)")
        r.cap_time()
        n += 1


# ---------------------------------------------------------------- build steps
QUA_DAI = f"video ngoài khung độ dài ({NL.doan_dai()} s): lời đã khoá quá dài, phải cắt bớt hoặc tách tập rồi duyệt lại lời"
DUNG_BUILD = {4: "bước 8 (Kiểm ảnh): hết máy nhìn ảnh, chưa chấm xong ảnh; đợi hạn mức rồi chạy lại với --resume",
              9: "bước 11 hoặc 12 (Giọng, Nghe lại giọng) dừng: công cụ lỗi, hoặc đã đọc đủ trần số lượt mà máy vẫn nghe sai chữ; lý do ở dòng [STOP] cuối build.log, báo Sếp"}


def build(r: Run, mode: str) -> int:
    log = r.mk / "build.log"
    env = dict(os.environ)
    args = [PY, ROOT / "scripts" / "build_episode.py", r.ep_json]
    args += ["--stills"] if mode == "stills" else [] if r.v6 else ["--skip-tts"]  # v6: giọng đọc sau bước asset, câu đã đọc lấy từ bộ đệm
    rc = sh(args, log, env)
    tj = r.out / "_work" / "timing.json"
    if tj.exists():
        for row in json.loads(tj.read_text(encoding="utf-8"))["stages"]:
            r.s["steps"].append({"step": f"   · {mode}: {row['stage']}", "sec": row["sec"], "note": row.get("note", "")})
        r.save()
    return rc


def thu_nghiem(r: Run) -> bool:
    """khuôn v6: tập chỉ được ra bản xem (duyệt thử nghiệm, hoặc lời chưa được Sếp khoá)"""
    import asset_tap
    return bool(r.v6) and bool(asset_tap.khong_final(r.ep_json))


def asset_step(r: Run):
    """khuôn v6, bước 3c: tạo asset theo tập. Máy tự kiểm đạt -> khoá, chạy tiếp sang dựng, không chờ ai duyệt (Sếp chốt 23/12/2026). Đã khoá và
    không đổi gì -> qua ngay. Tập cũ dừng ở mã 12: chạy lại bước này trên asset có sẵn (không tốn thêm) rồi đi tiếp."""
    import asset_tap
    for lan in (1, 2):
        ok, vi = asset_tap.da_khoa(r.ep_json)
        if ok:
            r.step("3c tờ asset", 0.0, vi)
            return
        r.cap_time()
        t0 = time.time()
        rc = sh([PY, ROOT / "scripts" / "asset_tap.py", "lam", r.ep_json], r.mk / "asset.log")
        r.step(f"3c tạo asset theo tập (lần {lan})", time.time() - t0, f"rc {rc}")
        if rc == 0:
            print(f"[MAKE] asset đạt máy tự kiểm, chạy tiếp sang dựng. Tờ asset để xem lại: {r.out / 'asset' / 'to-asset.jpg'}")
            return
        if rc == 5:
            stop(r, 5, "bước asset cần vẽ thêm quá trần tiền đã đặt (VH_CAP_USD) — hỏi Sếp")
        if rc == asset_tap.MAY_NHIN_LOI:
            stop(r, 7, f"máy nhìn ảnh lỗi hoặc hết hạn mức, chưa chấm hết ảnh, không vẽ ảnh AI thay. Đợi máy nhìn chạy lại rồi chạy lại với --resume. Xem {r.mk / 'asset.log'}")
        if rc == 3 and lan == 1 and not r.no_fix:
            writer(r, "Bước tạo asset: máy tự kiểm chưa đạt. Sửa canh.json (đổi trò / thẻ / từ khoá ảnh, KHÔNG đổi lời):\n- " + "\n- ".join([*het_may_ve(r), *asset_tap.kiem(r.ep_json)]), "asset_fix")
            continue
        if rc:
            stop(r, 7, f"bước tạo asset chưa xong hoặc máy tự kiểm trượt (rc {rc}), xem {r.mk / 'asset.log'}")


def het_may_ve(r: Run) -> list[str]:
    """lượt vừa rồi hết máy vẽ thì nói rõ cho người viết biết phải đổi sang cách nào"""
    ra = []
    if r.so.cach_khac("ve_anh"):
        ra.append("MÁY VẼ ẢNH AI ĐANG HẾT HẠN MỨC: ảnh nào còn thiếu thì đổi \"vat\" và \"tu_khoa\" sang vật cụ thể dễ có ảnh thật trên kho ảnh; không khai \"loai\": \"ai\"")
    dang = r.so.het_cach("ve_dang")
    if dang:
        ra.append(f"KHÔNG MÁY NÀO VẼ ĐƯỢC DÁNG CÚ {', '.join(dang)}: bỏ các dáng này khỏi \"dang_moi\", thay bằng dáng có sẵn trong `python scripts/khuon6.py bang`")
    return ra


def stills_and_dry(r: Run, fix_left: list):
    if r.v6:
        return asset_step(r)
    return _stills_and_dry(r, fix_left)


def _stills_and_dry(r: Run, fix_left: list):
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
            stop(r, 7, DUNG_BUILD.get(rc) or (f"{QUA_DAI} (xem {r.mk / 'build.log'})" if rc == 3 else "") or f"build_episode --stills thoát {rc} (xem {r.mk / 'build.log'})")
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
        # item 47: lớp MÁY = 1 vòng sửa chung cho kiểm trước render + cổng run_qa (CAP_GATE_FIX lượt Opus cả hai)
        if r.s.get("gate_fixes", 0) >= CAP_GATE_FIX:
            stop(r, 4, f"lớp máy (kiểm trước render) trượt sau {CAP_GATE_FIX} lượt sửa", "\n".join(errors))
        k = r.s.get("gate_fixes", 0) + 1
        t0 = time.time()
        writer(r, "LỚP MÁY — kiểm trước render (ảnh tĩnh từng câu ở {0}/_review/still_XX.jpg, lưới stills_grid.jpg) báo lỗi; "
                  "sửa episode.json (bố cục/thẻ/ảnh/mốc — lời đã khoá):\n- {1}".format(r.out, "\n- ".join(errors)),
               f"machine_fix{k}")
        r.s["gate_fixes"] = k
        r.step(f"5b Opus sửa theo lớp máy lượt {k} (trước render)", time.time() - t0)
        ensure_c0(r)


def dung_neu_het_model(r: Run, rep: dict):
    """bước lọc văn phong hết model: dừng, không trình lời chưa lọc"""
    if (rep.get("opus") or {}).get("dung"):
        stop(r, 2, f"lọc văn phong chưa chạy được: {rep['opus']['error']}", "Đợi hạn mức rồi chạy lại với --resume.")


def style_filter(r: Run):
    """2b lọc văn phong AI for the CURRENT words (once per script_sha), before C0 / the word lock. Skipped after the lock
    and when no writer may edit (--no-fix / --writer manual)."""
    if r.s.get("locked_sha") or os.environ.get("VH_WRITER") == "manual" or not r.ep_json.exists():
        return
    sha = script_sha(r.ep_json)
    if r.s.get("style_sha") == sha:
        return
    t0 = time.time()
    runs = r.s.setdefault("style_runs", [])
    hard = lambda: {e for e in validate(r.ep_json) if not e.startswith("cảnh báo")}  # noqa: E731
    rep = ai_style.run(r.ep_json, r.mk, validate_fn=hard, tag=str(len(runs) + 1), ghi_chu=CU_KE_VAN_PHONG if r.cu_ke else "")
    _account_claude(r, f"style{len(runs) + 1}", rep.get("opus") or {})
    dung_neu_het_model(r, rep)
    runs.append({"before": sha, "applied": len(rep["applied"]), "rejected": len(rep["rejected"]),
                 "hits_before": len(rep["hits_before"]), "hits_after": len(rep["hits_after"]), "error": rep.get("error")})
    r.s["style_sha"] = script_sha(r.ep_json)
    r.step("2b lọc văn phong AI (máy + Opus)", time.time() - t0,
           f"{len(rep['hits_before'])} mẫu máy, sửa {len(rep['applied'])} câu, từ chối {len(rep['rejected'])}, còn {len(rep['hits_after'])} mẫu"
           + (f", LỖI Opus: {rep['error'][:80]}" if rep.get("error") else ""))
    if r.s.get("opus_cost_usd", 0) > CAP_USD:
        stop(r, 5, f"chi phí Claude ~${r.s['opus_cost_usd']:.2f} > trần ${CAP_USD:g}/tập (VH_CAP_USD)")


def ensure_c0(r: Run):
    """script review QUA for the CURRENT words; at most CAP_C0 (3) Neon rounds per change of words"""
    from script_review import check
    if nr.load(r.ep_dir) is not None and r.ep_json.exists():  # luồng lời: lời đã qua lọc + Neon C0 ở bước 1b -> C0 nhẹ bằng máy
        if check(r.ep_json)[0]:
            lock_words(r)
            return
        if r.s.get("locked_sha"):
            shutil.copy2(r.mk / "episode.locked.json", r.ep_json)
            print("[MAKE] lời khác bản đã khoá -> trả về bản khoá")
            return
        errs = script_c0(r)
        if errs:
            stop(r, 11, "C0 nhẹ (kịch bản từ lời đã khoá) trượt — không tự sửa lời", "\n".join(errs))
        write_script_review(r)
        lock_words(r)
        return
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
`{out}/_work/timing.json` / `{out}/_active/timings.json`; ảnh 1 khung/giây `{out}/qc/qc_contact_1s.jpg`.
G22 2 lần chuyển cảnh liền cùng hướng -> đặt "enter" khác hướng cho câu mở cảnh sau (slide_left ← / slide_right → / drop_in ↓ /
pop_up ↑ / zoom_slam / flip_card). FX (hiệu ứng đặc biệt) quá 3 hoặc mã bị loại -> bỏ bớt "fx"."""


def dau_canh(r: Run) -> str:
    return hashlib.sha1(b"".join(f.read_bytes() for f in (r.ep_json, r.ep_dir / "canh.json") if f.exists())).hexdigest()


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
    r.s["gate_fix_from"] = dau_canh(r)
    r.save()
    writer(r, f"LỚP MÁY (1 báo cáo qa_report.json): video dựng xong nhưng CỔNG MÁY chặn ({', '.join(names)}). Sửa episode.json cho qua cổng, giữ nguyên phần đã tốt:\n"
              f"{txt}\n{GATE_HINTS.format(out=r.out)}\nNếu lỗi nằm trong code cảnh mẫu (renderer), KHÔNG sửa code: ghi vào "
              f"episodes/{r.id}/LOI_KY_THUAT.md.", f"machine_fix{k}")
    r.s["gate_fixes"] = k
    r.s["pending_gate_fix"] = False
    r.s.pop("gate_fix_from", None)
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
    writer(r, f"{q.get('nguoi_cham', 'Neon')} chấm lần {n}: {q['diem']}/100. Sửa ĐÚNG các chỗ bị nêu trong episode.json (giữ nguyên phần đã tốt). "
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


# ---------------------------------------------------------------- 1b LỜI THUYẾT MINH trước kịch bản (item 37, Sếp chốt 20/12/2026)
NARRATION_HEAD = NL.dien("""Bạn là NGƯỜI VIẾT LỜI THUYẾT MINH cho kênh video linh vật "Kiến thức Ecom" (Facebook Reels dọc 9:16, <<dai>> giây,
giọng "Quoc Thinh", linh vật cú luật sư). Bước này CHỈ viết LỜI ĐỌC liền mạch: hook -> thân -> lời mời (CTA).
CHƯA chia cảnh, CHƯA thẻ, CHƯA ảnh, CHƯA hiệu ứng: bước sau làm từ lời Sếp đã duyệt và KHÔNG được đổi chữ nào, nên lời phải
đứng được một mình — người xem chỉ nghe cũng hiểu. Bỏ qua mọi chỉ dẫn về thẻ / ảnh / dáng cú trong luật bên dưới.
Không bịa số liệu: mọi con số / khẳng định phải có mã nguồn trong research.json / BRIEF.md (gửi kèm trong tin nhắn); điều gì
nằm ở mục "khong_duoc_noi" thì không nói. Số minh hoạ phải nói rõ là ví dụ trong lời ("ví dụ bạn bán áo hai lăm đô…").
Số đọc bằng chữ ("mười lăm phần trăm", "hai mốt đô").
""")

NARRATION_TAIL = NL.dien("""
ĐẦU RA — trả về DUY NHẤT một khối JSON (không markdown, không lời dẫn). Lời MỚI gồm 1 thân bài dùng chung và <<so_ban>> bản mở đầu để Sếp chọn:
{"mo_dau": {"khuyen_dung": <1–<<so_ban>>>, "ban": [
   {"hookType": "<<kieu>>", "cau": ["câu 1", "câu 2"], "vi_sao": "<1 câu: vì sao người xem dừng lại>",
    "nguon": [{"cau": <1 hoặc 2>, "so": "…", "ma": "…", "ghi_chu": "…"}]}]},
 "parts": [{"part": "than", "cau": ["…"]}, {"part": "cta", "cau": ["…"]}],
 "nguon": [{"cau": <số thứ tự câu tính trên cả bài: 2 câu mở đầu là 1–2, thân bắt đầu từ câu 3>, "so": "<con số / khẳng định của câu, viết bằng chữ số>",
            "ma": "<mã nguồn trong research.json, vd R3>", "ghi_chu": "<trích ngắn / phép tính nếu là số quy tròn>"}],
 "giu": [<số thứ tự câu giữ người xem, luật 14>],
 "ghi_chu": "<1 câu: các góc mở đầu đã chọn và vì sao>"}
- <<so_ban>> bản mở đầu: <<so_ban>> "hookType" KHÁC NHAU, mỗi bản đúng <<cau_mo>> câu, khác nhau thật về cách vào chuyện chứ không phải đổi vài chữ. Bản nào ghép
  với thân cũng phải xuôi: câu 3 nối được sau cả <<so_ban>> bản, thân trả lời được điều cả <<so_ban>> bản hứa, và câu 3 không nhắc lại y câu 2 của bản nào.
- "ke_chuyen": một nhân vật, một khoảnh khắc; nói rõ là ví dụ hoặc "thử tưởng tượng", KHÔNG nói hay ám chỉ là chuyện có thật.
- Mỗi phần tử "cau" là MỘT câu đọc, <<tu>> từ (câu cuối ≤ <<cuoi>>), có dấu câu cuối. Tổng <<cau>> câu, <<dai>> giây. "cta" tối đa <<moi>> câu.
- KHÔNG thêm khoá "ngoaiLe": bài dài hơn <<dai_max>> giây (luật 9) không phải khai gì.
- Mọi câu có số liệu / khẳng định sự thật đều có dòng trong "nguon" (một câu nhiều số -> nhiều dòng).
- Khi được giao SỬA: trả lại TOÀN BỘ JSON (cả câu không đổi), chỉ sửa chỗ được nêu. Lời hiện tại KHÔNG có "mo_dau" (Sếp tự viết hoặc tự sửa câu mở
  đầu) thì trả dạng 1 bản: "hookType" ở ngoài cùng, "parts" đủ hook, than, cta, không thêm bản mở đầu nào.
""")
NARRATION_WRITE = NL.dien("Viết LỜI THUYẾT MINH MỚI cho chủ đề trên: 1 thân bài và <<so_ban>> bản mở đầu. Các góc mở đầu ở research.json là gợi ý; kiểu mở đầu chỉ lấy "
                          "trong mục KIỂU ĐƯỢC DÙNG. Câu 1 của mỗi bản nghe riêng là hiểu ngay chuyện gì (luật 1, C0 đánh trượt nếu không); câu 2 trả lời ngay "
                          "hoặc lật ý. Chỉ dùng số có trích nguyên văn trong research.json.")
NARRATION_C0_NOTE = """
## Đây là LỜI THUYẾT MINH (bước 1 — chưa chia cảnh, chưa có thẻ / ảnh)
Soát LỜI như các mục trên; chỗ nào nói "số trên màn hình" thì áp vào số trong lời. Phần: hook = câu {hook}, thân = câu {than},
lời mời = câu {cta}. Câu người viết chọn để giữ người xem (G7): {giu}. Bảng nguồn người viết khai cho từng số liệu — đối chiếu với research.json / BRIEF.md (số không có
trong nguồn, hoặc mã nguồn không nói điều đó, là LỖI):
{nguon}
"""
NARRATION_C0_BAN = """
## {n} BẢN MỞ ĐẦU (câu 1–2 thay nhau, câu 3 trở đi dùng chung)
Lời ở trên đang ghép với bản {k}. Đủ {n} bản:
{ban}
Với TỪNG bản, đọc liền 2 câu đó với cả thân bài rồi chấm. Thêm vào JSON:
"mo_dau": [{{"ban": 1, "G1": true|false, "G2": true|false, "xuoi": true|false, "hua_tra_loi": true|false, "so_co_nguon": true|false, "ly_do": "<1 câu, nêu chỗ hỏng nếu có>"}}, …],
"ban_nen_dung": <số bản làm người xem dừng lại nhất trong các bản đạt hết>
"xuoi": ghép với câu 3 trở đi có liền mạch, không lặp ý. "hua_tra_loi": thân bài trả lời đúng điều bản đó hứa (như G8). "so_co_nguon": mọi số, khẳng định
trong 2 câu đó có nguồn và đúng nguồn, chuyện minh hoạ không bị nói như chuyện có thật.
"""


NARRATION_CU_GA = """
KHUÔN KỂ CHUYỆN cu_ga (thắng khi khác các luật ở trên):
- Cả bài là MỘT câu chuyện liền mạch. Gà là "bạn": bạn làm một việc, gặp chuyện, mất dần từng khoản hay vấp từng chỗ, rồi cú luật sư chỉ ra điều cần nhớ.
  Trong lời KHÔNG gọi người xem là gà (chỉ câu chữ ký mới nói); nhân vật gà luôn được gọi là "bạn".
- Mỗi câu là một việc NHÌN THẤY ĐƯỢC: cầm tiền, bị lấy mất, giật lại, đếm lại, mở hộp, ký giấy. Tránh câu chỉ có khái niệm.
- Mạch: bạn đang vui hay tự tin -> chuyện thứ nhất -> chuyện thứ hai nặng hơn -> tưởng xong mà vẫn còn (câu giữ người xem) -> bạn gần như trắng tay hoặc kẹt cứng
  -> cú luật sư chốt cách làm đúng, có số hay bước cụ thể -> câu tóm ý -> câu gợi trường hợp riêng -> lời mời vào nhóm.
- Chuyện và số tiền của "bạn" là minh hoạ: lời phải cho thấy đó là ví dụ, không nói hay ám chỉ là chuyện có thật. Luật, phí, hạn chót vẫn phải có nguồn như thường.
- Các bản mở đầu khác kiểu nhau như luật chung, nhưng bản nào cũng thả "bạn" vào chuyện ngay ở câu 1 hoặc câu 2.
- Câu cuối cùng của bài là CÂU CHỮ KÝ: «{ky}». Máy tự thêm sau lời mời. KHÔNG viết câu này vào "parts", không viết câu nào na ná, và chừa {giay} giây cho nó.
"""
NARRATION_CU_KE = """
KHUÔN KỂ CHUYỆN cu_ke (thắng khi khác các luật ở trên):
- Cả bài là MỘT câu chuyện liền mạch do cú luật sư kể về CHÍNH CÚ: cú xưng "mình", tự làm một việc, tự gặp chuyện, tự chốt. Không có nhân vật chính nào khác.
  Người xem là "bạn", chỉ gọi ở câu tóm ý, câu gợi và lời mời. Luật xưng "bạn" ở trên áp cho những câu đó; phần kể thì xưng "mình".
- Người xem phải thấy MÌNH trong đó: chọn việc, cái sai và ý nghĩ mà người mới bán hàng nào cũng từng có ("mình tưởng…", "mình quên…"). Cú sai như người thường,
  không khoe giỏi, không lên lớp, không chê ai.
- Mỗi câu là một việc NHÌN THẤY ĐƯỢC cú đang làm hay đang gặp: bưng khay, đếm tiền, mở hộp, ngồi thừ ra. Tránh câu chỉ có khái niệm.
- Mạch cảm xúc phải đổi rõ: đang vui hay đắc ý -> thấy lạ -> hoảng hoặc buồn (câu giữ người xem nằm quanh đây) -> vỡ lẽ vì sao -> làm lại cho đúng, có bước cụ thể
  -> câu tóm ý (câu chốt) -> câu gợi trường hợp riêng của "bạn" -> lời mời vào nhóm.
- Chuyện của cú là chuyện hoạt hình để minh hoạ: không nói hay ám chỉ là chuyện có thật của một người, một shop có thật; số tiền trong chuyện phải nghe ra là ví dụ.
  Luật, phí, hạn chót vẫn phải có nguồn như thường.
- Các bản mở đầu khác kiểu nhau như luật chung, nhưng bản nào cũng thả cú vào chuyện ngay ở câu 1 hoặc câu 2.
- Câu cuối cùng là lời mời vào nhóm. KHÔNG có câu chữ ký, KHÔNG viết «Đúng là gà» hay câu trêu chọc nào thay vào đó.
"""
CU_KE_C0 = """
## Khuôn kể chuyện một mình cú
Cú luật sư (nhân vật hoạt hình) kể một chuyện minh hoạ của chính cú, xưng "mình"; "bạn" là người xem. Xưng "mình" ở phần kể là ĐÚNG KHUÔN, không đòi đổi.
Vẫn là lỗi nếu chuyện bị nói như chuyện có thật của một người hay một shop có thật, hoặc số minh hoạ nghe như số liệu thật.
"""
CU_HUA = """
CÚ HỨA ĐẦU VIDEO, bắt buộc với khuôn cu_ke (Sếp chốt 26/12/2026), để người xem có lý do ở lại tới cuối. Lời hứa nằm trong CHÍNH CHUYỆN KỂ:
- BỎ NGỎ, trong 3 câu đầu: kể thẳng một sự việc hay hậu quả CỤ THỂ cú đã gặp mà chưa nói vì sao; người nghe tự muốn biết, cú không cần hẹn. KHÔNG viết câu hẹn
  ("lát nữa mình kể", "chuyện đó nói sau", "xem đến cuối nhé"), cũng không nói trống "thiếu một thứ", "vấp một lần". Bản mở đầu nào cũng bỏ ngỏ CÙNG một chuyện;
  câu 3 (dùng chung) kể tiếp vào chuyện đó, không phải chỗ để hẹn. Người chưa biết gì, đọc riêng từng câu mở đầu, phải hiểu cú đang nói về việc gì.
- Cả bài chỉ MỘT chỗ bỏ ngỏ, và nguyên do của nó cũng là điều bài muốn dạy: không mở thêm chuyện treo thứ hai, không rẽ sang chủ đề khác. Chuyện phải đáng để thắc mắc:
  hậu quả xứng với nguyên do.
- NHẮC, quanh giây <<giu>>: một câu kể việc MỚI xảy ra hoặc lật ý, cho thấy chuyện ở đầu bài vẫn chưa gỡ được. Đây CHÍNH LÀ câu giữ người xem của luật 14 (khai ở
  "giu"), không viết thêm câu thứ hai, và cũng không được úp mở giả.
- TRẢ LỜI, ở cuối thân bài, trước câu gợi và lời mời: một câu nói thẳng vì sao ra chuyện đã kể ở đầu, đáp đúng chuyện đó, không nói sang điều khác, không để người xem tự
  suy ra. Trước đó đừng để lộ câu trả lời rồi lại tỏ ra bất ngờ.
- Giữa bài vẫn phải có ý hay, người xem dùng được ngay; không dồn hết xuống cuối.
- Ba chỗ này KHÔNG làm bài dài thêm: bớt câu khác ở thân bài để vẫn trong <<dai>> giây, <<cau>> câu.
- Mỗi tập vào chuyện một kiểu; có mục CHUYỆN BỎ NGỎ CỦA CÁC TẬP TRƯỚC thì đừng lặp cách nói ở đó.
- Sự việc và câu trả lời phải đúng nguồn, không thổi phồng hậu quả.
"""
CU_HUA_C0 = """
## Cú hứa đầu video (khuôn cu_ke)
Lời hứa của khuôn này nằm trong chính chuyện kể, không phải một câu hẹn. Đọc theo NGHĨA, không dò từ, chấm đủ bốn mục:
- "hua": trong câu 1–3 có một sự việc hay hậu quả CỤ THỂ cú đã gặp, còn bỏ ngỏ vì sao. Có là ĐẠT, KHÔNG đòi câu hẹn "lát nữa mình kể". Chỉ có câu hẹn, câu giục xem, hay
  câu nói trống ("vấp một lần", "thiếu một thứ") mà không kể việc gì đã xảy ra thì KHÔNG đạt. Có nhiều bản mở đầu thì bản nào ghép với câu 3 cũng phải có, và cùng một
  chuyện; bản nào thiếu thì ghi số bản vào "ly_do".
- "mot_cho": cả bài chỉ một chuyện bỏ ngỏ, và không có câu úp mở giả nào: hẹn kể sau, hay nói thiếu, quên, vấp mà không nói là gì. Có thì KHÔNG đạt, "cau" ghi các câu đó.
  Câu hỏi gợi ở cuối bài không tính là chỗ bỏ ngỏ.
- "nhac": quanh giây <<giu>> có một câu kể việc mới hoặc lật ý, cho thấy chuyện ở đầu vẫn chưa gỡ được (cùng là câu của G7). Câu đó úp mở giả thì KHÔNG đạt.
- "tra_loi": trước câu gợi và lời mời, có câu nói THẲNG vì sao ra chuyện đã kể ở đầu, nghe riêng câu đó là biết nguyên do. Cú chỉ làm lại cho đúng, hay câu tóm ý khuyên
  cách làm, để người xem tự suy ra, thì CHƯA phải trả lời: KHÔNG đạt. Trả lời sang chuyện khác cũng KHÔNG đạt. "ly_do" chép nguyên văn câu trả lời.
"cau" là số các câu làm việc đó, đếm như danh sách câu ở trên; không có thì []. Để dành câu trả lời tới cuối là ĐÚNG khuôn: không vì thế mà đánh trượt G2, G5 hay G8, cũng không ghi vào "doc_lai"
chỉ vì chưa nói nguyên do.
Mục này KHÔNG tính vào "verdict". Thêm vào JSON: "cu_hua": {"hua": {"dat": true|false, "cau": [..], "ly_do": "<1 câu>"}, "mot_cho": {…}, "nhac": {…}, "tra_loi": {…}}
"""
CU_KE_VAN_PHONG = """

LƯU Ý KHUÔN: đây là lời cú luật sư tự kể chuyện của cú. Phần kể xưng "mình" là đúng, KHÔNG đổi "mình" thành "bạn"; "bạn" chỉ là người xem ở mấy câu cuối.
Đầu bài kể một sự việc còn bỏ ngỏ, cuối thân bài mới nói vì sao: đừng trả lời sớm, đừng thêm câu hẹn kể sau, đừng làm mất câu trả lời.
"""
CHU_KY_C0 = """
## Khuôn kể chuyện
Bài kể một chuyện minh hoạ, "bạn" là nhân vật. Câu cuối (câu {n}) «{ky}» là CÂU CHỮ KÝ cố định của khuôn, Sếp đã duyệt: không tính vào số câu lời mời,
không chấm là chê người xem, không đòi đổi. Lời mời vào nhóm là phần đứng ngay trước nó.
"""


def cau_hua_cu(ep_id: str) -> list[str]:
    """câu kể chuyện bỏ ngỏ đầu bài của các tập cu_ke khác trên máy, tập mới trước: lấy theo số câu người soát ghi trong phiếu"""
    ra = []
    for p in sorted((ROOT / "episodes").glob("*/narration_review.json"), key=lambda q: q.stat().st_mtime, reverse=True):
        try:
            hua, cau = (json.loads(p.read_text(encoding="utf-8")).get("cu_hua") or {}).get("hua") or {}, nr.sentences(nr.load(p.parent) or {})
            if p.parent.name != ep_id and hua.get("dat"):
                ra.append(" ".join(cau[i - 1] for i in hua["cau"] if 0 < i <= len(cau)))
        except Exception:  # noqa: BLE001
            pass
    return ra[:5]


def chu_ky_tap(r: "Run", nar: dict | None = None) -> str:
    """câu chữ ký của tập cu_ga: --chu-ky, không có thì câu đang nằm trong lời, không có nữa thì câu mặc định; khuôn khác: rỗng"""
    if not getattr(r, "cu_ga", False):
        return ""
    import khuon_cu_ga
    return nr.norm(r.s.get("chu_ky") or nr.co_dinh_cuoi(nar or nr.load(r.ep_dir) or {}) or khuon_cu_ga.chu_ky_mac_dinh())


def dat_chu_ky(r: "Run", nar: dict) -> dict:
    """khuôn cu_ga: câu chữ ký luôn là câu cuối. Sếp sửa tay chính câu đó trong narration.md thì lấy câu Sếp viết"""
    if not getattr(r, "cu_ga", False) or not nar.get("parts"):
        return nar
    ky, cu, cuoi = chu_ky_tap(r, nar), nr.co_dinh_cuoi(nar), nr.sentences(nar)[-1:]
    if cu and cu not in nr.sentences(nar) and cuoi and cuoi[0] in (nar.get("sep_viet") or []):
        ky = cuoi[0]
        nar = {**nar, "chuKy": ky}
        r.s["chu_ky"] = ky
        r.save()
    return nr.gan_chu_ky(nar, ky)


def hooks_excerpt() -> str:
    """item 47 (cắt skill): CHỈ trích phần chọn hook của viral-hooks-skill (config/skills/hooks_excerpt.md) vào prompt viết lời.
    Không nạp skill nào khác (humanizer chỉ ở bước lọc văn phong, scripts/ai_style.py)."""
    f = ROOT / "config" / "skills" / "hooks_excerpt.md"
    return ("\n## CHỌN HOOK (trích skill viral-hooks)\n" + f.read_text(encoding="utf-8") + "\n") if f.exists() else ""


THAM_KHAO = ROOT / "docs" / "THAM_KHAO_VIET_KICH_BAN.md"
THAM_KHAO_MUC = ("## Trước khi viết", "## Khi viết", "## Viết xong, soát lại")
THAM_KHAO_DAU = """
## THAM KHẢO KHI VIẾT (không phải luật, không ai chấm theo mục này)
Chọn ý hợp bài, không cần dùng hết, không cố nhét cho đủ. Luật của kênh, luật khuôn, lời Sếp và nguồn trong BRIEF / research.json luôn đứng trên: ý nào
khác luật thì bỏ ý đó. Câu trong ngoặc kép ở mục này chỉ minh hoạ cách nghĩ, KHÔNG chép vào lời.
"""


def y_tham_khao() -> list[str]:
    """các ý trong docs/THAM_KHAO_VIET_KICH_BAN.md: đúng 3 mục, mỗi ý 1 dòng, đánh số liền từ 1. Bỏ lời dẫn, ví dụ minh hoạ và nguồn. Sai cấu trúc -> ValueError"""
    dong = [x.strip() for x in THAM_KHAO.read_text(encoding="utf-8").splitlines() if x.strip()]
    dau = [i for i, x in enumerate(dong) if x.startswith("## ")]
    if tuple(dong[i] for i in dau[:len(THAM_KHAO_MUC)]) != THAM_KHAO_MUC:
        raise ValueError("3 mục đầu phải là " + ", ".join(THAM_KHAO_MUC))
    het = dau[len(THAM_KHAO_MUC)] if len(dau) > len(THAM_KHAO_MUC) else len(dong)
    y = [x for x in dong[dau[0]:het] if x not in THAM_KHAO_MUC]
    if not y or [re.match(r"(\d+)\. \S", x) and int(x.split(".")[0]) for x in y] != list(range(1, len(y) + 1)):
        raise ValueError("mỗi ý phải là 1 dòng, đánh số liền từ 1")
    return y


def tham_khao_viet() -> str:
    """khối tham khảo cho prompt viết lời (Sếp chốt 26/12/2026). File thiếu hoặc đổi cấu trúc: in cảnh báo, viết tiếp không có trang"""
    try:
        return THAM_KHAO_DAU + "\n".join(y_tham_khao()) + "\n"
    except (OSError, ValueError) as e:
        print(f"[MAKE] cảnh báo: không đọc được {THAM_KHAO.name}, viết lời không có trang tham khảo ({e})")
        return ""


def narration_system_file(kh: NL.Khoang = NL.CU, chu_ky: str = "", cu_ke: bool = False, tham_khao: bool = False, cu_hua: bool = False) -> Path:
    from bang_so import so_tieng
    rieng = NARRATION_CU_GA.format(ky=chu_ky, giay=round(so_tieng(chu_ky) / nhip_uoc()[0] + 0.5)) if chu_ky else NARRATION_CU_KE + (NL.dien(CU_HUA) if cu_hua else "") if cu_ke else ""
    txt = NL.theo(NARRATION_HEAD + WRITING_RULES.replace("{lexicon}", lexicon_text()) + hooks_excerpt() + (tham_khao_viet() if tham_khao else "") + rieng + NARRATION_TAIL, kh)
    f = vh_paths.cache_dir() / f"narration_system_{hashlib.sha1(txt.encode()).hexdigest()[:10]}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        f.write_text(txt, encoding="utf-8")
    return f


def narration_context(r: "Run") -> str:
    """everything the narration writer needs, in the message (no tools: 1 turn): topic, plan, CTA history, BRIEF, research"""
    from anti_repeat import lich_su_gon
    hist = [{k: e[k] for k in ("id", "cta_type")} for e in lich_su_gon(r.id) if e.get("cta_type")]
    moi = {i: c for i, c in list(_loi_moi_cu(r.id).items())[:5] if c}
    plan = r.s.get("plan")
    out = [f"# TẬP `{r.id}` — chủ đề: {r.s.get('topic') or '(xem BRIEF.md)'}"]
    if plan and plan.get("hookType"):
        out.append("KẾ HOẠCH SERIES (kiểu mở đầu này là 1 trong các bản): " + json.dumps(
            {k: plan.get(k) for k in ("hookType", "hook_hint")}, ensure_ascii=False))
    if hist:
        out.append("LỊCH SỬ (KHÔNG lặp lời mời của các tập này): " + json.dumps(hist, ensure_ascii=False)[:3000])
    out.append("KIỂU ĐƯỢC DÙNG (hookType, trùng tập trước cũng được): " + ", ".join(MO["kieu"]))
    so = so_lieu.tom_tat()
    if so:
        out.append(so)
    if moi:
        out.append("LỜI MỜI CỦA CÁC TẬP TRƯỚC (viết câu khác hẳn): " + json.dumps(moi, ensure_ascii=False))
    hua = cau_hua_cu(r.id) if getattr(r, "cu_ke", False) and r.s.get("cu_hua") else []
    if hua:
        out.append("CHUYỆN BỎ NGỎ CỦA CÁC TẬP TRƯỚC (vào chuyện kiểu khác hẳn): " + json.dumps(hua, ensure_ascii=False))
    for name in ("BRIEF.md", "research.json"):
        p = r.ep_dir / name
        if p.exists():
            out.append(f"\n## {name}\n" + p.read_text(encoding="utf-8")[:40000])
    return "\n".join(out)


def narration_manual_stop(r: "Run", task: str, name: str, why: str):
    f = r.mk / f"VIEC_CAN_VIET_{name}.md"
    f.write_text(narration_system_file(khoang_tap(r), chu_ky_tap(r), getattr(r, "cu_ke", False), bool(r.s.get("tham_khao_loi")), bool(r.s.get("cu_hua"))).read_text(encoding="utf-8") + "\n\n" + narration_context(r) + "\n\n# VIỆC\n" + task
                 + f"\n\nGhi kết quả (đúng mẫu JSON ở trên) vào episodes/{r.id}/narration.json rồi chạy lại --resume.", encoding="utf-8")
    stop(r, 2, f"cần người viết lời ({why}) — bước {name}",
         f"Làm theo {f}, rồi chạy lại:\n  .venv/bin/python scripts/make_episode.py --id {r.id} --resume")


def _de_sua(nar: dict) -> dict:
    """lời đưa cho Opus sửa: lời 3 bản thì phần hook nằm ở "mo_dau", không lặp lại ở "parts" """
    if not nr.cac_ban(nar):
        return nar
    m = nar["mo_dau"]
    return {**{k: v for k, v in nar.items() if k != "hookType"}, "parts": [p for p in nar["parts"] if p["part"] != "hook"],
            "nguon": [x for x in nar.get("nguon", []) if not (isinstance(x.get("cau"), int) and x["cau"] <= nr.CAU_MO)],
            "mo_dau": {"khuyen_dung": m.get("khuyen_dung"), "ban": [{k: v for k, v in b.items() if k != "truot"} for b in m["ban"]]}}


def ghep_tra_loi(d: dict, current: dict | None) -> dict:
    """câu trả lời của Opus -> narration.json: chuẩn hoá các bản mở đầu và ghép sẵn 1 bản vào "parts". Lời đang chỉ có 1 bản thì giữ 1 bản"""
    m = d.pop("mo_dau", None)
    ban = [{"hookType": str(b.get("hookType") or "").strip(), "cau": [nr.norm(c) for c in b.get("cau") or [] if nr.norm(c)], "vi_sao": nr.norm(str(b.get("vi_sao") or "")),
            "nguon": [x for x in b.get("nguon") or [] if isinstance(x, dict)]} for b in (m.get("ban") if isinstance(m, dict) else None) or [] if isinstance(b, dict)]
    cu = nr.cac_ban(current) if current else []
    ban = ban or [dict(b) for b in cu]  # sửa mà quên trả các bản mở đầu: giữ các bản đang có
    if not ban:
        return d
    kd = m.get("khuyen_dung") if isinstance(m, dict) else None
    d["mo_dau"] = {"khuyen_dung": kd if kd in range(1, len(ban) + 1) else 1, "chon": 1, "ban": ban}
    if cu and current["mo_dau"].get("sep_chon"):
        d["mo_dau"]["sep_chon"] = current["mo_dau"]["sep_chon"]
    d = nr.ghep(d, nr.khuyen_dung(d))
    if current and not cu:
        d.pop("mo_dau")
    return d


def opus_narration(r: "Run", task: str, name: str, current: dict | None = None) -> dict:
    """Opus 5.6 Med writes / fixes the narration; returns the cleaned narration dict (stops 2 when no usable JSON)"""
    if current:
        task += "\n\nLỜI HIỆN TẠI (JSON, sửa trên bản này):\n" + json.dumps(
            {k: v for k, v in _de_sua(nr.bo_chu_ky(current)).items() if k in ("mo_dau", "hookType", "parts", "nguon", "giu", "ghi_chu")}, ensure_ascii=False, indent=1)
        duyet = nr.da_duyet(r.ep_dir, current)
        if duyet:
            task += f"\n\nCÂU SẾP ĐÃ DUYỆT (giữ y từng chữ, không viết lại cho hay hơn): câu {', '.join(map(str, duyet))}."
    ok, text = call_opus(r, task, name, system_file=narration_system_file(khoang_tap(r), chu_ky_tap(r), getattr(r, "cu_ke", False), bool(r.s.get("tham_khao_loi")), bool(r.s.get("cu_hua"))), no_tools=True, prefix=narration_context(r))
    if not ok:
        narration_manual_stop(r, task, name, text)
    from neon import extract_json
    d = extract_json(text)
    if not isinstance(d, dict) or not d.get("parts"):
        narration_manual_stop(r, task, name, "người viết không trả JSON lời đúng mẫu")
    d = ghep_tra_loi(nr.clean(d), current)
    d.update({"id": r.id, "topic": r.s.get("topic") or (current or {}).get("topic"),
              "writer": f"{ten_viet(r)} (make_episode.py {name})", "model_viet": sorted(nguoi_viet(r, "viet_loi") | set((current or {}).get("model_viet") or []))})
    d.pop(NL.KHOA, None)  # lời cho phép riêng không bao giờ lấy từ câu trả lời của người viết
    d.pop(nr.GIU, None)
    if (current or {}).get(NL.KHOA):
        d[NL.KHOA] = current[NL.KHOA]
    d.update({k: current[k] for k in ("edits", "sep_viet", "mo_dau_cu", "chuKy", nr.GIU) if (current or {}).get(k)})
    return dat_chu_ky(r, d)


def loi_mo_dau(nar: dict) -> list[str]:
    """máy kiểm cấu trúc các bản mở đầu"""
    ban = nr.cac_ban(nar)
    errs, kieu = [], [b.get("hookType") for b in ban]
    if len(ban) != MO["so_ban"]:
        errs.append(f"cần đúng {MO['so_ban']} bản mở đầu trong \"mo_dau\", đang có {len(ban)}")
    if len(set(kieu)) != len(kieu):
        errs.append(f"các bản mở đầu phải khác kiểu (hookType) với nhau, đang là {', '.join(map(str, kieu))}")
    for i, b in enumerate(ban, 1):
        if b.get("hookType") not in MO["kieu"]:
            errs.append(f"bản {i}: hookType «{b.get('hookType')}» lạ, chọn trong {', '.join(MO['kieu'])}")
        if len(b.get("cau") or []) != nr.CAU_MO:
            errs.append(f"bản {i}: mở đầu phải đúng {nr.CAU_MO} câu, đang có {len(b.get('cau') or [])}")
    return errs


def loi_giu(nar: dict, lines: list[str], kh: NL.Khoang) -> list[str]:
    """luật 14: có câu giữ người xem quanh giây 20–25; bài trên 60 giây thì cứ 20–25 giây một câu. Lời 1 bản (Sếp viết, sửa tay) chỉ nhắc"""
    from script_lint import moc_cau
    lo, hi = NL.LOI["dai"]["giu_nguoi_xem_giay"]
    moc, dau = moc_cau(lines), "" if nr.cac_ban(nar) else "cảnh báo: "
    if not moc or moc[-1][1] <= hi:
        return []
    giu = sorted({g for g in nar.get("giu") or [] if isinstance(g, int) and not isinstance(g, bool) and nr.CAU_MO < g <= len(lines)})
    trong = [i for i, (a, b) in enumerate(moc, 1) if a <= hi and b >= lo]
    ngan = f"câu {trong[0]}–{trong[-1]}" if len(trong) > 1 else f"câu {trong[0]}" if trong else "?"
    if not giu:
        return [f"{dau}chưa khai câu giữ người xem ở \"giu\" (luật 14): câu quanh giây {lo}–{hi} là {ngan}"]
    if not set(giu) & set(trong):
        return [f"{dau}câu giữ người xem đang khai (câu {', '.join(map(str, giu))}) không rơi vào giây {lo}–{hi}: đặt ở {ngan}"]
    if moc[-1][1] <= NL.UU_TIEN[1]:
        return []
    cho = [moc[g - 1][0] for g in giu]
    xa = [f"{a:.0f}–{b:.0f}" for a, b in zip(cho, [*cho[1:], moc[-1][1] - hi]) if b - a > hi + 5]  # 5 giây: mốc chỉ là ước; đoạn kết không cần thêm câu nữa
    return [f"{dau}bài dài phải cứ {lo}–{hi} giây một câu giữ người xem, còn trống ở giây {', '.join(xa)}"] if xa else []


def _loi_moi_cu(ep_id: str) -> dict[str, list[str]]:
    """lời mời cuối của các tập khác trên máy (episodes/*/narration.json), tập mới trước"""
    ra = {}
    for p in sorted((ROOT / "episodes").glob("*/narration.json"), key=lambda q: q.stat().st_mtime, reverse=True):
        try:
            if p.parent.name != ep_id:
                ra[p.parent.name] = [nr.norm(c) for x in json.loads(p.read_text(encoding="utf-8")).get("parts", []) if x.get("part") == "cta" for c in x["cau"]]
        except Exception:  # noqa: BLE001
            pass
    return ra


def trung_loi_moi(r: "Run", nar: dict) -> list[str]:
    """luật 8: mỗi tập một câu mời khác. Lời đã khoá thì chỉ nhắc, không bắt đổi lời Sếp đã duyệt"""
    gon = lambda s: " ".join(re.findall(r"\w+", s.lower()))  # noqa: E731
    cua_tap = {gon(c) for p in nar.get("parts", []) if p.get("part") == "cta" for c in p["cau"]} - {gon(chu_ky_tap(r, nar))}  # câu chữ ký của khuôn cu_ga: tập nào cũng giống là đúng
    dau = "cảnh báo: " if nr.lock_valid(r.ep_dir) else ""
    return [f"{dau}lời mời cuối trùng tập {i}: «{c}» — viết câu khác (luật 8 docs/DNA.md)" for i, cs in _loi_moi_cu(r.id).items() for c in cs if gon(c) in cua_tap]


def narration_lint(r: "Run", nar: dict) -> list[str]:
    """kiểm máy trên lời; lời 3 bản mở đầu thì kiểm từng bản ghép với thân, lỗi chung chỉ báo 1 lần"""
    ban = nr.cac_ban(nar)
    if not ban:
        return _lint_mot_loi(r, nar)
    tung, errs = [_lint_mot_loi(r, nr.ghep(nar, k)) for k in range(1, len(ban) + 1)], loi_mo_dau(nar)
    for e in dict.fromkeys(x for t in tung for x in t):
        co = [str(k) for k, t in enumerate(tung, 1) if e in t]
        nhac = "cảnh báo: " if e.startswith("cảnh báo: ") else ""
        errs.append(e if len(co) == len(ban) else f"{nhac}bản mở đầu {', '.join(co)}: {e.removeprefix(nhac)}")
    return errs


def loi_rieng_ban(errs: list[str]) -> dict[int, list[str]]:
    """lỗi máy chỉ thuộc vài bản mở đầu («bản mở đầu 1, 3: …») -> {bản: [lỗi]}"""
    ra: dict[int, list[str]] = {}
    for e in errs:
        m = re.match(r"bản mở đầu ([\d, ]+): (.+)", e, re.S)
        for k in re.findall(r"\d+", m[1]) if m else []:
            ra.setdefault(int(k), []).append(m[2])
    return ra


def _lint_mot_loi(r: "Run", nar: dict) -> list[str]:
    """machine lint of the narration (same rules as --validate on the words) + parts, CTA ≤ 2 sentences, sources"""
    from script_lint import lint_script
    lines = nr.sentences(nar)
    kh = NL.khoang(nar, bool(getattr(r, "v6", False)))
    pseudo = {"segments": [{"phrases": [{"text": t} for t in lines]}], **({"khuon": khuon_ho(r), NL.KHOA: nar[NL.KHOA]} if kh.khai else {})}
    lint = lint_script("\n".join(lines), kh=kh)
    errs = NL.nhac(nar, bool(getattr(r, "v6", False))) + lint_words(pseudo, lines, lint)
    est = lint.get("estimated_duration_sec")
    errs += kiem_uoc(est, len(lines), kh.dai)
    cau = kh.cau or NL.so_cau(est)
    if not cau[0] <= len(lines) <= cau[1]:
        errs.append(f"cảnh báo: {len(lines)} câu (chuẩn {NL.doan(cau)})")
    tb, (tb_lo, tb_hi) = sum(len(t.split()) for t in lines) / max(1, len(lines)), NL.LOI["tu_trung_binh"]
    if kh.tieng == NL.CU.tieng and lines and not tb_lo <= round(tb, 1) <= tb_hi:
        errs.append(f"cảnh báo: trung bình {tb:.1f} từ mỗi câu (nhắm {tb_lo}–{tb_hi})")
    nhung = [i for i, t in enumerate(lines, 1) if re.search(r"(?<!\w)nhưng(?!\w)", t.lower())]
    if len(nhung) > 2:
        errs.append(f"cảnh báo: chữ «nhưng» lặp nhiều (câu {', '.join(map(str, nhung))}): chỉ giữ ở chỗ lật ý")
    errs += trung_loi_moi(r, nar)
    names = [p["part"] for p in nar.get("parts", [])]
    if names != list(nr.PARTS):
        errs.append(f"lời cần đủ 3 phần theo thứ tự hook -> than -> cta (đang có: {', '.join(names) or 'không có'})")
    cta = next((p for p in nar.get("parts", []) if p["part"] == "cta"), None)
    so_moi = len([c for c in cta["cau"] if nr.norm(c) != nr.co_dinh_cuoi(nar)]) if cta else 0  # câu chữ ký không phải lời mời
    if so_moi > NL.LOI["loi_moi_toi_da_cau"]:
        errs.append(f"lời mời cuối {so_moi} câu > {NL.LOI['loi_moi_toi_da_cau']} (luật 8 docs/DNA.md)")
    errs += loi_giu(nar, lines, kh)
    errs += lint_numbers(pseudo, r.ep_dir)  # no cards yet: only the spoken-number warnings
    # item 47: các mẫu văn AI khác để bước lọc văn phong (narration_style) lo; ở đây chỉ giữ mức "chan". Câu Sếp đã duyệt hay tự viết thì chỉ nhắc
    duyet = nr.da_duyet(r.ep_dir, nar)
    errs += [f"{'cảnh báo: ' if h['cau'] in duyet else ''}câu {h['cau']}: «{h['match']}» nghe văn AI ({h['why']}), viết lại" for h in ai_style.scan(lines) if h["muc"] == "chan"]
    rj = r.ep_dir / "research.json"
    if rj.exists():
        research = chu_nghien_cuu(r.ep_dir)
        src_digits, codes = set(_digits(research)), set(re.findall(r'"ma"\s*:\s*"([^"]+)"', research))
        for x in nar.get("nguon", []):
            n = x.get("cau")
            if not isinstance(n, int) or not 1 <= n <= len(lines):
                errs.append(f"nguồn «{x.get('so')}»: số câu {n!r} ngoài lời (1–{len(lines)})")
            if x.get("ma") and codes and not all(m.strip() in codes for m in re.split(r"[,;/ ]+", str(x["ma"])) if m.strip()):
                errs.append(f"nguồn câu {n}: mã «{x['ma']}» không có trong research.json")
            for d in _digits(str(x.get("so", ""))):
                base = d.split(".")[0] if d.endswith(".0") else d
                if len(base) > 1 and base not in src_digits:
                    errs.append(f"nguồn câu {n}: số «{d}» («{x.get('so')}») không có trong research.json — dùng số có nguồn")
    return errs


def nguoi_viet(r: "Run", *buoc: str) -> set[str]:
    """model đã viết các bước này của tập: theo sổ, cộng model ghi trong narration.json (sổ mất hoặc tập chạy từ đầu lại thì vẫn biết ai viết)"""
    so = getattr(r, "so", None)
    ra = so.da_viet(*buoc) if so else set()
    if "viet_loi" in buoc:
        ra |= {k for k in (nr.load(r.ep_dir) or {}).get("model_viet") or [] if k in DM.cfg()["model"]}
    return ra


def ten_viet(r: "Run") -> str:
    ds = [DM.model(k)["ten"] for k in sorted(nguoi_viet(r, "viet_loi", "viet_kich_ban", "sua_dung"))]
    return " + ".join(ds) or DM.chinh("viet_loi")["ten"]


def _account_claude(r: "Run", name: str, o: dict):
    """cost of a Claude call made outside call_opus (ai_style, doi_chieu) -> state, like call_opus does"""
    if o.get("sec") is None:
        return
    ten = o.get("id_that") or o.get("model") or "opus"
    r.s["ai_calls"]["opus"] += "opus-5-6" in ten or ten == "opus"  # model khác nằm ở bảng «Model đã dùng»
    r.s["opus_cost_usd"] = round(r.s.get("opus_cost_usd", 0.0) + (o.get("usd") or 0.0), 3)
    r.s.setdefault("claude_calls", []).append({"name": name, "model": ten, "effort": CLAUDE_EFFORT, "sec": o.get("sec"),
                                               "usd": o.get("usd"), "turns": o.get("turns"), "cache_read": o.get("cache_read"),
                                               "cache_write": o.get("cache_write")})


def narration_style(r: "Run", nar: dict) -> dict:
    """2b lọc văn phong AI on the narration (once per narration sha), through a scratch episode file (1 segment = 1 part)"""
    sha, ban = nr.sha_tat_ca(nar), nr.cac_ban(nar)
    if r.s.get("narration_style_sha") == sha or nar.get(nr.GIU) or os.environ.get("VH_WRITER") == "manual":
        return nar
    t0 = time.time()
    runs = r.s.setdefault("narration_style_runs", [])
    tag = f"_loi{len(runs) + 1}"
    pf = r.mk / "narration_ep.json"
    nl = {"khuon": khuon_ho(r), NL.KHOA: nar[NL.KHOA]} if khoang_tap(r).khai else {}
    phan = [{"part": f"mo_dau_{i}", "cau": b["cau"]} for i, b in enumerate(ban, 1)] + [p for p in nar["parts"] if not ban or p["part"] != "hook"]
    pf.write_text(json.dumps({"id": r.id, **nl, "segments": [{"part": p["part"], "phrases": [{"text": c} for c in p["cau"]]} for p in phan]}, ensure_ascii=False, indent=1), encoding="utf-8")
    ghi_chu = (f"\n\nLƯU Ý: câu 1–{len(ban) * nr.CAU_MO} là {len(ban)} bản mở đầu THAY NHAU, mỗi bản {nr.CAU_MO} câu ("
               + "; ".join(f"bản {i}: câu {(i - 1) * nr.CAU_MO + 1}–{i * nr.CAU_MO}" for i in range(1, len(ban) + 1))
               + "). Khi đăng chỉ dùng 1 bản rồi vào thẳng thân bài. Sửa bản nào thì bản đó vẫn phải nối xuôi vào thân, giữ kiểu mở của nó và khác các bản kia.\n") if ban else ""
    ghi_chu += CU_KE_VAN_PHONG if getattr(r, "cu_ke", False) else ""
    rep = ai_style.run(pf, r.mk, validate_fn=None, tag=tag, ghi_chu=ghi_chu)
    new = json.loads(pf.read_text(encoding="utf-8"))
    nar = dict(nar)
    duyet = {nr.sentences(nar)[i - 1] for i in nr.da_duyet(r.ep_dir, nar)} | {nr.co_dinh_cuoi(nar)}  # câu Sếp đã duyệt, câu chữ ký: lọc văn phong không được đổi
    moi = [[nr.norm(cu) if nr.norm(cu) in duyet else nr.norm(ph["text"]) for cu, ph in zip(p["cau"], seg["phrases"])] for p, seg in zip(phan, new["segments"])]
    nar["parts"] = [{"part": p["part"], "cau": c} for p, c in zip(phan[len(ban):], moi[len(ban):])]
    if ban:
        nar["mo_dau"] = {**nar["mo_dau"], "ban": [{**b, "cau": c} for b, c in zip(ban, moi)]}
        nar = nr.ghep(nar, nar["mo_dau"]["chon"])
    _account_claude(r, f"style{tag}", rep.get("opus") or {})
    dung_neu_het_model(r, rep)
    runs.append({"before": sha, "applied": len(rep["applied"]), "rejected": len(rep["rejected"]),
                 "hits_before": len(rep["hits_before"]), "hits_after": len(rep["hits_after"]), "error": rep.get("error")})
    r.s["narration_style_sha"] = nr.sha_tat_ca(nar)
    r.step("1b lọc văn phong AI trên lời (máy + Opus)", time.time() - t0,
           f"{len(rep['hits_before'])} mẫu máy, sửa {len(rep['applied'])} câu, từ chối {len(rep['rejected'])}, còn {len(rep['hits_after'])} mẫu"
           + (f", LỖI Opus: {rep['error'][:80]}" if rep.get("error") else ""))
    if r.s.get("opus_cost_usd", 0) > CAP_USD:
        stop(r, 5, f"chi phí Claude ~${r.s['opus_cost_usd']:.2f} > trần ${CAP_USD:g}/tập (VH_CAP_USD)")
    return nar


def _c0_review(v: dict, res: dict, writer_name: str) -> dict:
    """Neon C0 answer -> phiếu (verdict QUA only when every sentence ok and the 4 bon_diem items pass)"""
    m = DM.model(res.get("model") or DM.chinh("soat_loi").khoa)
    ghi = "" if m.khoa == DM.chinh("soat_loi").khoa else ", DỰ PHÒNG" + (", phiên mới, soát mù; model này cũng là người viết" if m["ten"] in writer_name else "")
    bd = v.get("bon_diem") or {}
    review = {"writer": writer_name, "reviewer": f"người soát: {m['ten']} ({(res.get('meta') or {}).get('model') or m['id']}, make_episode.py{ghi})", "bon_diem": bd,
              "cong": v.get("cong") or {},
              "date": datetime.now().strftime("%Y-%m-%d"), "verdict": "QUA" if v.get("verdict") == "QUA" else "KHONG_QUA",
              "neon_file": os.path.relpath(res["stem"] + ".json", ROOT), "summary": v.get("summary", ""),
              "sentences": v.get("sentences", []), "cta_promise_ok": v.get("cta_promise_ok"),
              "repeated_ideas": v.get("repeated_ideas", []), "vieneu_hard_words": v.get("vieneu_hard_words", [])}
    if review["verdict"] == "QUA" and any(not s.get("ok", True) for s in review["sentences"]):
        review["verdict"] = "KHONG_QUA"
    if review["verdict"] == "QUA" and any(not (bd.get(k) or {}).get("ok") for k in BON_DIEM):  # missing = not checked = fail
        review["verdict"] = "KHONG_QUA"
    if review["verdict"] == "QUA" and any(not gate_ok(review, g) for g in LOI_GATES):  # lớp LỜI: G1–G8 nhị phân, thiếu = trượt
        review["verdict"] = "KHONG_QUA"
    return review


def _ba_ban(nar: dict) -> str:
    ban = nr.cac_ban(nar)
    return NARRATION_C0_BAN.format(n=len(ban), k=nar["mo_dau"]["chon"], ban="\n".join(
        f"- Bản {i} ({b['hookType']}): " + " ".join(b["cau"]) + (" [nguồn: " + "; ".join(f"câu {x.get('cau')} «{x.get('so')}» {x.get('ma')}" for x in b["nguon"]) + "]" if b.get("nguon") else "")
        for i, b in enumerate(ban, 1))) if ban else ""


CHAM_BAN = {"G1": "câu 1 nghe riêng không hiểu", "G2": "câu 2 không trả lời hay lật ý", "xuoi": "ghép với thân không xuôi", "hua_tra_loi": "thân không trả lời điều đã hứa",
            "so_co_nguon": "số hoặc khẳng định không đúng nguồn"}


def xet_ban(nar: dict, rv: dict, v: dict) -> dict:
    """phiếu C0 của lời 3 bản: tách lỗi của thân (chặn cả bài) với lỗi riêng từng bản mở đầu. Người soát không chấm bản nào thì bản đó trượt"""
    k0 = nar["mo_dau"]["chon"]
    cham = {x.get("ban"): x for x in v.get("mo_dau") or [] if isinstance(x, dict)}
    loi: dict[int, list[str]] = {}
    for i in range(1, len(nr.cac_ban(nar)) + 1):
        x = cham.get(i) or {}
        sai = [ten for k, ten in CHAM_BAN.items() if x.get(k) is not True]
        loi[i] = [("; ".join(sai) + f" ({x.get('ly_do') or '-'})") if x else "người soát không chấm bản này"] if sai else []
    cua_hook = [s for s in rv["sentences"] if not s.get("ok", True) and (s.get("n") or s.get("index")) in range(1, nr.CAU_MO + 1)]
    loi[k0] += [f"câu {s.get('n') or s.get('index')}: {'; '.join(map(str, s.get('issues') or []))}" for s in cua_hook]
    cong_hook = [g for g in ("G1", "G2", "G8") if not gate_ok(rv, g)]
    loi[k0] += [f"{g}: {((rv.get('cong') or {}).get(g) or {}).get('ly_do', 'không chấm')}" for g in cong_hook]
    than_hong = [s for s in rv["sentences"] if not s.get("ok", True) and s not in cua_hook] or [g for g in LOI_GATES if g not in ("G1", "G2", "G8") and not gate_ok(rv, g)] \
        or [k for k in BON_DIEM if not ((rv.get("bon_diem") or {}).get(k) or {}).get("ok")]
    bao_trong = v.get("verdict") != "QUA" and not than_hong and not any(loi.values())  # bảo trượt mà không chỉ ra chỗ nào: không tự coi là đạt
    dat = [i for i in loi if not loi[i]]
    nen = v.get("ban_nen_dung")
    return {**rv, "verdict": "QUA" if not than_hong and not bao_trong and len(dat) == len(loi) else "KHONG_QUA", "than_dat": not than_hong and not bao_trong,
            "ban_dat": dat, "ban_loi": {str(i): " | ".join(x) for i, x in loi.items() if x}, "ban_nen_dung": nen if nen in dat else None,
            "ban_sha": {str(i): nr.narration_sha(nr.ghep(nar, i)) for i in loi}, "tat_ca_sha": nr.sha_tat_ca(nar)}


def narration_c0(r: "Run", nar: dict, rnd: int | str) -> dict:
    """Neon Med C0 on the narration (one sentence per line, episodes/<id>/scripts/narration.txt) -> narration_review.json"""
    from script_review import make_prompt
    nr.save(r.ep_dir, nar)
    idx, n, cu_ke = {}, 0, bool(getattr(r, "cu_ke", False))
    for p in nar["parts"]:
        idx[p["part"]] = f"{n + 1}–{n + len(p['cau'])}" if len(p["cau"]) > 1 else str(n + 1)
        n += len(p["cau"])
    nguon = "\n".join(f"- câu {x.get('cau')}: «{x.get('so')}» — {x.get('ma')}" + (f" ({x['ghi_chu']})" if x.get("ghi_chu") else "")
                      for x in nar.get("nguon", [])) or "- (người viết không khai số liệu nào)"
    prompt = (make_prompt(nr.paths(r.ep_dir)["txt"]).split("## Trả kết quả")[0]
              + NARRATION_C0_NOTE.format(hook=idx.get("hook", "-"), than=idx.get("than", "-"), cta=idx.get("cta", "-"), nguon=nguon, giu=", ".join(f"câu {g}" for g in nar.get("giu") or []) or "chưa khai")
              + _ba_ban(nar) + NL.ghi_chu(khoang_tap(r)) + (CHU_KY_C0.format(n=n, ky=nr.co_dinh_cuoi(nar)) if nr.co_dinh_cuoi(nar) else "") + (CU_KE_C0 + NL.dien(CU_HUA_C0) if cu_ke else "") + cau_da_duyet(nr.da_duyet(r.ep_dir, nar)) + C0_FORMAT)
    files = [p for p in (r.ep_dir / "BRIEF.md", r.ep_dir / "research.json", ROOT / "docs" / "VIENEU_TU_KHO.md") if p.exists()]
    files += [p for p in r.ep_dir.glob("NGUON_GOC*.md")]
    res = neon_call(r, f"c0_loi{rnd}", prompt, files, timeout=900, step="c0")
    sha = nr.narration_sha(nar)
    for s in (res["parsed"] or {}).get("sentences") or []:  # câu chữ ký Sếp đã duyệt cho khuôn: góp ý thì ghi lại, không chặn
        if nr.co_dinh_cuoi(nar) and isinstance(s, dict) and (s.get("n") or s.get("index")) == n and not s.get("ok", True):
            s.update(ok=True, ghi_chu="câu chữ ký cố định của khuôn, chỉ ghi nhận")
    review = {"narration_sha": sha, "script_sha": sha, **_c0_review(res["parsed"] or {}, res, f"{ten_viet(r)} (make_episode.py narration)")}
    v, cua_sep = res["parsed"] or {}, {nr.sentences(nar)[i - 1] for i in nr.da_duyet(r.ep_dir, nar)} | {nr.co_dinh_cuoi(nar)}
    if nr.cac_ban(nar):
        review = xet_ban(nar, review, v)
    thieu = [k for k, kieu in (("doc_lai", list), *((("cu_hua", dict),) if cu_ke else ())) if not isinstance(v.get(k), kieu) or k == "cu_hua" and not all(isinstance(v[k].get(x), dict) for x in CU_HUA_TEN)]
    if thieu:  # thiếu lượt đọc như người mới hay mục cú hứa: hỏi lại đúng 1 lần, vẫn trong vòng này, chỉ lấy phần còn thiếu
        ten = ", ".join(f'"{k}"' for k in thieu)
        lai = neon_call(r, f"c0_loi{rnd}_doc_lai", prompt + f"\n\nPhiếu vừa rồi THIẾU mục {ten}. Trả đủ JSON.", files, timeout=900, step="c0")["parsed"] or {}
        v = {**v, **{k: lai.get(k) for k in thieu}}
    review = xet_doc_lai(review, v, nr.sentences(nar), cua_sep, nr.cac_ban(nar))
    if cu_ke:
        cta = n - sum(len(p["cau"]) for p in nar["parts"] if p["part"] == "cta") + 1
        review = xet_cu_hua(review, v, nr.sentences(nar), cta, bool(r.s.get("cu_hua")) and not nr.da_duyet(r.ep_dir, nar))
    nr.paths(r.ep_dir)["review"].write_text(json.dumps(review, ensure_ascii=False, indent=1), encoding="utf-8")
    return review


def _nar_account(r: "Run", base: dict):
    """add this run's narration cost / time since `base` to state["narration"] (shown in narration.md and BAO_CAO)"""
    acc = r.s.setdefault("narration", {"usd": 0.0, "opus": 0, "neon": 0, "sec": 0.0})
    acc["usd"] = round(acc["usd"] + r.s.get("opus_cost_usd", 0.0) - base["usd"], 3)
    acc["opus"] += r.s["ai_calls"]["opus"] - base["opus"]
    acc["neon"] += r.s["ai_calls"]["neon"] - base["neon"]
    acc["sec"] = round(acc["sec"] + time.time() - base["t"], 1)
    base.update({"usd": r.s.get("opus_cost_usd", 0.0), "opus": r.s["ai_calls"]["opus"], "neon": r.s["ai_calls"]["neon"], "t": time.time()})
    r.save()


def narration_cmds(ep_id: str) -> dict:
    return {"cmd_approve": f"VH_MODE=run .venv/bin/python scripts/make_episode.py --id {ep_id} --approve-narration --by '<tên người duyệt>'",
            "cmd_resume": f"VH_MODE=run .venv/bin/python scripts/make_episode.py --id {ep_id} --resume"}


def narration_export(r: "Run", nar: dict, base: dict, status: str, errors: list | None = None) -> Path:
    from script_lint import lint_script
    _nar_account(r, base)
    nr.save(r.ep_dir, nar)
    lines = nr.sentences(nar)
    rvp = nr.paths(r.ep_dir)["review"]
    rv = json.loads(rvp.read_text(encoding="utf-8")) if rvp.exists() else None
    if rv and nr.narration_sha(nar) not in {rv.get("narration_sha"), *(rv.get("ban_sha") or {}).values()}:
        rv = None
    sr = (r.s.get("narration_style_runs") or [None])[-1]
    acc = r.s.get("narration", {})
    van_ai = [(ten, h) for ten, cau in nr.tach_phan(nar).items() for h in ai_style.scan(cau)]
    info = {"status": status, "van_ai": [f"{'câu ' + str(h['cau'] + (nr.CAU_MO if nr.cac_ban(nar) else 0)) if ten == 'C' else f'bản mở đầu {ten[1:]}, câu ' + str(h['cau'])} «{h['match']}»" for ten, h in van_ai], "est_sec": lint_script("\n".join(lines)).get("estimated_duration_sec"),
            "words": sum(len(t.split()) for t in lines), "review": rv, "errors": errors, "lock": nr.lock_valid(r.ep_dir),
            "style": (f"{len(r.s.get('narration_style_runs', []))} lượt, lượt cuối sửa {sr['applied']} câu, còn {sr['hits_after']} mẫu máy "
                      f"({r.mk}/LOC_VAN_PHONG.md)") if sr else "",
            "v6": bool(getattr(r, "v6", False)),
            "doi_chieu": {"dong": doi_chieu.bang(r.ep_dir, nar), "chua_dat": doi_chieu.chua_dat(r.ep_dir, nar), "ten": doi_chieu.TEN} if (r.ep_dir / "doi_chieu.json").exists() else None,
            "nguoi_xem": {"diem": {k: NX.ket_luan(r.ep_dir, nar, k) for k in NX.tra_cuu(r.ep_dir, nar)}, "muc": NX.muc_md(r.ep_dir, nar)} if NX.doc(r.ep_dir)["ket_qua"] else None,
            "cost": (f"{ten_viet(r)} viết · Claude ~${acc.get('usd', 0):.2f} ({acc.get('opus', 0)} lượt) · Neon {acc.get('neon', 0)} lượt · "
                     f"{acc.get('sec', 0) / 60:.1f} phút"), **narration_cmds(r.id)}
    md = nr.paths(r.ep_dir)["md"]
    md.write_text(nr.to_md(nar, info), encoding="utf-8")
    return md


def _viec_doi_chieu(sai: list[dict]) -> str:
    return "\n".join(f"- đối chiếu nguồn gốc, {'bản mở đầu ' + x['ma'][1:].replace('.', ' câu ') if x['ma'][0] == 'B' else 'câu ' + x['ma'][1:]}: «{x['chu']}»: {x['vi']}. "
                     "Sai thì sửa theo nguồn gốc (số mới vẫn phải có trong research.json), không xác nhận được thì bỏ khẳng định đó" for x in sai)


def soat_loi(r: "Run", nar: dict, rnd: str) -> tuple[dict, dict, list[dict]]:
    """1 vòng soát: Neon C0 và Opus tự tra nguồn chạy SONG SONG, không bên nào thấy kết luận của bên kia -> (lời, phiếu C0, câu đối chiếu chưa đạt).
    Phần đã đạt đúng chữ này từ lượt trước thì không chạy lại"""
    from concurrent.futures import ThreadPoolExecutor
    t0, rvp = time.time(), nr.paths(r.ep_dir)["review"]
    rv = json.loads(rvp.read_text(encoding="utf-8")) if rvp.exists() else {}
    con = rv.get("verdict") == "QUA" and rv.get("tat_ca_sha", rv.get("narration_sha")) == nr.sha_tat_ca(nar)
    with ThreadPoolExecutor(1) as ex:
        f = ex.submit(doi_chieu.chay, r.ep_dir, nar, r.s.get("topic") or nar.get("topic") or "", r.mk, f"doi_chieu{rnd}")
        if not con:
            rv = narration_c0(r, nar, rnd)
            r.step(f"1b C0 soát lời (Neon) vòng {rnd}", time.time() - t0, rv["verdict"])
        info = f.result()
    _account_claude(r, f"doi_chieu{rnd}", info)
    bo = tuple(f"B{i}." for i, b in enumerate(nr.cac_ban(nar), 1) if b.get("truot"))  # bản đã loại từ lượt trước: không đòi sửa nữa
    sai = [x for x in doi_chieu.loi(r.ep_dir, nar) if not (bo and x["ma"].startswith(bo))]
    if info.get("error"):
        stop(r, 6, "bước 6b (Đối chiếu nguồn) chưa chạy được — không trình lời chưa đối chiếu", f"{info['error']}\nChạy lại với --resume.")
    if info:
        r.step(f"1b đối chiếu độc lập (Opus tự tra web) vòng {rnd}", info.get("sec") or 0, f"{info['so_cau']} câu, {len(sai)} câu chưa đạt")
    if r.s.get("opus_cost_usd", 0) > CAP_USD:
        stop(r, 5, f"chi phí Claude ~${r.s['opus_cost_usd']:.2f} > trần ${CAP_USD:g}/tập (VH_CAP_USD)")
    if nr.cac_ban(nar) and rv.get("ban_nen_dung"):
        nar = {**nar, "mo_dau": {**nar["mo_dau"], "khuyen_dung": rv["ban_nen_dung"]}}
        nar = nr.ghep(nar, nr.khuyen_dung(nar))
        nr.save(r.ep_dir, nar)
    return nar, rv, sai


def giu_ban_dat(r: "Run", nar: dict, rv: dict, sai: list[dict], may: dict[int, list[str]] | None = None) -> tuple[dict, bool]:
    """hết số vòng: thân đạt và còn ít nhất 1 bản mở đầu đạt cả kiểm máy, C0 lẫn đối chiếu thì vẫn trình, bản trượt ghi rõ là không chọn được"""
    ban = nr.cac_ban(nar)
    than_dat = rv.get("than_dat", rv.get("verdict") == "QUA") and not any(x["ma"][0] == "C" for x in sai)
    truot = {**{i: "C0: " + v for i, v in ban_truot(rv).items()}}
    for i, e in (may or {}).items():
        truot[i] = "; ".join(y for y in (truot.get(i), "kiểm máy: " + "; ".join(e)) if y)
    for x in sai:
        if x["ma"][0] == "B":
            i = int(x["ma"][1:].split(".")[0])
            truot[i] = "; ".join(y for y in (truot.get(i), "đối chiếu: " + x["vi"]) if y)
    if not ban or not than_dat or len(truot) >= len(ban):
        return nar, False
    nar = {**nar, "mo_dau": {**nar["mo_dau"], "ban": [{**b, "truot": truot[i]} if i in truot else b for i, b in enumerate(ban, 1)]}}
    nar = nr.ghep(nar, nr.khuyen_dung(nar))
    nr.save(r.ep_dir, nar)
    rv = {**rv, "verdict": "QUA", "ghi_chu": f"hết {CAP_C0} vòng: thân đạt, bản mở đầu {', '.join(map(str, truot))} trượt nên không chọn được"}
    nr.paths(r.ep_dir)["review"].write_text(json.dumps(rv, ensure_ascii=False, indent=1), encoding="utf-8")
    return nar, True


def goi_nguoi_xem(r: "Run", lam):
    """chạy lam(goi) của cổng người xem; goi(tên, đề bài) mở 1 phiên mới, chỉ gửi đúng đề bài đó. Tiền và lượt cộng vào sổ của tập"""
    import neon
    t0, xong = time.time(), []  # nhiều luồng cùng chạy: gom lại, cộng sổ ở luồng chính

    def goi(ten, prompt):
        kq = neon.hoi_buoc("nguoi_xem", r.id, ten, prompt, [], timeout=600, so=getattr(r, "so", None), khi_xong=lambda m, k: xong.append((m, ten, k)))
        return kq["parsed"], kq["model"]
    try:
        return lam(goi)
    finally:
        for m, ten, kq in xong:
            if m.khoa == "neon":
                r.s["ai_calls"]["neon"] += 1
            else:
                _account_claude(r, ten, kq)
        if xong:
            r.step("1b cổng người xem", time.time() - t0, f"{len(xong)} phiên")


def nguoi_xem_loi_khoa(r: "Run", nar: dict):
    """lời Sếp đã khoá: chỉ ghi nhận xét. Không sửa, không chặn, chấm lỗi cũng đi tiếp"""
    k = nar["mo_dau"]["chon"] if nr.cac_ban(nar) else 1
    try:
        goi_nguoi_xem(r, lambda goi: NX.cham(r.ep_dir, nar, [k], goi))
        print(f"[MAKE] người xem thử, lời đã khoá, chỉ ghi nhận xét: {NX.ket_luan(r.ep_dir, nar, k)}")
    except NX.LoiCham as e:
        print(f"[MAKE] người xem thử chưa chấm được lời đã khoá, vẫn đi tiếp: {e}")


NGUOI_XEM_SUA = """Lời đã đúng nguồn, nhưng người xem thử (đọc lần đầu, không biết ai viết) thấy chưa ổn. Cần ít nhất một bản mở đầu mà khán giả của tập cho từ {muc}/10,
không còn câu nào bị chê mà chưa xử lý, và người xem kể lại đúng chuyện. Sửa theo khán giả của tập; nhận xét của người lướt giải trí chỉ để tham khảo.

CÂU BỊ CHÊ, phải xử lý TỪNG câu:
{cau}

NHẬN XÉT CHUNG:
{nhan_xet}

Cách sửa:
- Viết lại câu bị chê bằng lời của bạn, KHÔNG chép câu người xem gợi ý (câu đó cũng có thể là văn AI). Được đổi cả câu mở đầu lẫn thân bài, bỏ câu thừa, đổi thứ tự.
- Thấy gắn nhãn oan thì được giữ y câu đó, kèm lý do nói đúng về chính câu đó: người xem hiểu nhầm chỗ nào, hoặc đổi chữ thì sai sự thật gì. Lý do chung chung bị trọng tài bác. Giữ tối
  đa 1/{giu} số câu bị chê; câu bị từ hai người xem trở lên chê thì phải viết lại. Điểm khán giả dưới {muc} thì giữ nguyên lời không qua được.
- Vẫn theo mọi luật viết và luật khuôn ở trên: không thêm câu hẹn hay úp mở để níu người xem, không giật gân, chỉ dùng số có trong research.json, giữ lời mời vào nhóm (đổi cách nói
  thì được). Gợi ý nào trái luật hay sai sự thật thì bỏ qua gợi ý đó.
- Cập nhật "nguon" và "giu" theo số câu mới.
{da_che}
Trong JSON trả về, thêm khoá "xu_ly", đủ mọi mã câu ở trên:
"xu_ly": [{{"ma": "<mã>", "cach": "viet_lai" | "giu", "thanh": "<viet_lai: câu mới; bỏ hẳn câu thì để trống>", "ly_do": "<giu: lý do cụ thể về câu này>"}}]"""


def _da_che(r: "Run", nar: dict) -> str:
    cu = NX.cau_da_che(r.ep_dir, nar)
    return "Người xem thử đã chê các câu sau, ĐỪNG viết lại như vậy:\n" + "\n".join(f"- «{c}»" for c in cu) + "\n" if cu else ""


def sua_theo_nguoi_xem(r: "Run", nar: dict, vong: int, phieu: dict[int, dict]) -> tuple[dict, str]:
    """1 lượt người viết xử lý nhận xét -> (lời mới, lý do phải thôi; rỗng = được). Câu xin giữ mà bị bác, hay bỏ sót, thì giao viết lại thêm đúng 1 lượt"""
    can, sep = NX.chua_xu_ly(r.ep_dir, nar), {nr.sentences(nar)[i - 1] for i in nr.da_duyet(r.ep_dir, nar)}

    def viet(viec, ten, tu):
        moi = opus_narration(r, viec, ten, current=tu)
        khai = moi.pop("xu_ly", None)
        return moi, khai, sep <= set(NX.cac_cau(moi).values())
    moi, khai, giu_sep = viet(NGUOI_XEM_SUA.format(muc=f"{NX.MUC:g}", giu=NX.CFG["giu_mot_tren"], cau=NX.viec_tung_cau(can), nhan_xet=NX.nhan_xet(r.ep_dir, nar, phieu), da_che=_da_che(r, nar)),
                              f"loi_nguoi_xem_sua{vong}", nar)
    if not giu_sep:
        return nar, "sửa tiếp thì phải đổi câu Sếp đã duyệt"
    rows = goi_nguoi_xem(r, lambda goi: NX.xet_xu_ly(r.ep_dir, nar, moi, can, khai, goi))
    con = [x for x in rows if x["cach"] == "chua"]
    if con:
        lai, khai2, giu_sep = viet("Các câu dưới đây bị người xem thử chê và KHÔNG được giữ. Viết lại từng câu cho tự nhiên, giữ ý, giữ số, vẫn theo mọi luật viết và luật khuôn; không đổi câu khác "
                                   "(trừ khi phải sửa cho liền mạch):\n" + "\n".join(f"- «{x['chu']}» · {', '.join(x['nhan'])}: {'; '.join(x['vi'])}" + (f" · không được giữ vì: {x['trong_tai']}" if x["trong_tai"] else "")
                                                                                          for x in con), f"loi_nguoi_xem_sua{vong}_lai", moi)
        if giu_sep:
            truoc = {x["ma"]: x for x in rows if x["cach"] == "giu"}
            moi, rows = lai, [truoc[x["ma"]] if x["ma"] in truoc and NX.tron(x["chu"]) in {NX.tron(c) for c in NX.cac_cau(lai).values()} else x
                              for x in NX.xet_xu_ly(r.ep_dir, nar, lai, can, [y for y in khai if not NX.xin_giu(y)] if isinstance(khai, list) else None, None)]
    nr.save(r.ep_dir, moi)
    NX.ghi_xu_ly(r.ep_dir, vong, rows)
    return moi, ""


class LoiMoiHong(Exception):
    """lời viết lại theo người xem không qua được kiểm máy, C0 hay đối chiếu: lui về lời trước, vẫn trình"""


def _ban_luu(r: "Run", vong: int) -> Path:
    return r.mk / f"loi_nguoi_xem_dot{NX.doc(r.ep_dir)['dot']}_vong{vong}.json"


def luu_vong(r: "Run", nar: dict, vong: int):
    """giữ lời và phiếu C0 của vòng này: lời sửa sau mà hỏng, hay kém hơn, thì lui về đây"""
    p = nr.paths(r.ep_dir)["review"]
    _ban_luu(r, vong).write_text(json.dumps({"loi": nar, "phieu_c0": json.loads(p.read_text(encoding="utf-8")) if p.exists() else None}, ensure_ascii=False, indent=1), encoding="utf-8")


def lui_ve(r: "Run", vong: int) -> dict:
    d = json.loads(_ban_luu(r, vong).read_text(encoding="utf-8"))
    nr.save(r.ep_dir, d["loi"])
    if d["phieu_c0"]:
        nr.paths(r.ep_dir)["review"].write_text(json.dumps(d["phieu_c0"], ensure_ascii=False, indent=1), encoding="utf-8")
    r.s["narration_style_sha"] = nr.sha_tat_ca(d["loi"])
    r.save()
    return d["loi"]


def vong_tot_nhat(r: "Run") -> int:
    """vòng có lời tốt nhất của đợt này: điểm khán giả cao nhất, rồi ít câu yếu nhất, rồi mới nhất"""
    def hang(v):
        nar = json.loads(_ban_luu(r, v).read_text(encoding="utf-8"))["loi"]
        p = [x for k, x in NX.tra_cuu(r.ep_dir, nar).items() if x and k in (nr.chon_duoc(nar) or [1])]
        return max((x["vai"][NX.CHAN]["diem"] for x in p), default=0), -len(NX.chua_xu_ly(r.ep_dir, nar)), v
    return max((v["vong"] for v in NX.vong_nay(NX.doc(r.ep_dir)) if _ban_luu(r, v["vong"]).exists()), key=hang)


def cong_nguoi_xem(r: "Run", nar: dict, base: dict, soat_lai) -> tuple[dict, str]:
    """cổng người xem, tối đa NX.SO_VONG vòng -> (lời, trạng thái cho narration.md). KHÔNG dừng cứng vì trượt: hết vòng thì trình lời tốt nhất với điểm thật và câu yếu.
    Chỉ dừng (mã 6) khi chưa chấm được. soat_lai(lời, vòng): kiểm máy, lọc văn AI, C0, đối chiếu lời vừa sửa; hỏng thì ném LoiMoiHong"""
    def khuyen(n, ban):
        """khuyên dùng bản tốt nhất trong các bản này; Sếp từng chọn bản nào thì vẫn bản đó"""
        ph = NX.tra_cuu(r.ep_dir, n)
        if nr.cac_ban(n) and nr.khuyen_dung(n) not in ban:
            n = {**n, "mo_dau": {**n["mo_dau"], "khuyen_dung": max(ban, key=lambda k: ph[k]["vai"][NX.CHAN]["diem"])}}
            n = nr.ghep(n, nr.khuyen_dung(n))
            nr.save(r.ep_dir, n)
        return n

    def cao_nhat(n):
        ph = {k: p for k, p in NX.tra_cuu(r.ep_dir, n).items() if p and k in (nr.chon_duoc(n) or [1])}
        cao = max((p["vai"][NX.CHAN]["diem"] for p in ph.values()), default=0)
        return khuyen(n, [k for k, p in ph.items() if p["vai"][NX.CHAN]["diem"] == cao]) if ph else n

    def chot(n, ly_do):
        """không qua: trình lời tốt nhất trong các vòng"""
        tot = vong_tot_nhat(r)
        if NX.ghi_vong(r.ep_dir, n, nr.chon_duoc(n) or [1]) != tot:
            n, ly_do = lui_ve(r, tot), f"{ly_do}; trình lời của vòng {tot} vì khán giả chấm cao nhất"
        NX.ket(r.ep_dir, n, ly_do)
        return cao_nhat(n), f"CHỜ SẾP DUYỆT — CHƯA QUA cổng người xem ({ly_do}); xem điểm thật và câu yếu ở mục Người xem thử"

    while True:
        ban, giu = nr.chon_duoc(nar) or [1], len(nr.da_duyet(r.ep_dir, nar)) == len(nr.sentences(nar))
        try:
            phieu = goi_nguoi_xem(r, lambda goi: NX.cham(r.ep_dir, nar, ban, goi))
            vong = NX.ghi_vong(r.ep_dir, nar, ban)
            if not _ban_luu(r, vong).exists():
                luu_vong(r, nar, vong)
            print(f"[MAKE] người xem thử, vòng {vong}: " + " · ".join(f"bản {k} {NX.ket_luan(r.ep_dir, nar, k)}" for k in ban))
            qua = [k for k in ban if not NX.con_thieu(r.ep_dir, nar, k, phieu[k])]
            if qua:
                return khuyen(nar, qua), "CHỜ SẾP DUYỆT"
            if giu:
                return nar, "CHỜ SẾP DUYỆT — chưa qua cổng người xem, giữ nguyên lời Sếp, chỉ ghi nhận xét"
            da_ket = NX.ket(r.ep_dir, nar)
            if da_ket:
                return cao_nhat(nar), f"CHỜ SẾP DUYỆT — CHƯA QUA cổng người xem ({da_ket}); xem điểm thật và câu yếu ở mục Người xem thử"
            if vong >= NX.SO_VONG:
                return chot(nar, f"đủ {vong} vòng")
            t0 = time.time()
            moi, thoi = sua_theo_nguoi_xem(r, nar, vong, phieu)
        except NX.LoiCham as e:
            if giu:
                return nar, f"CHỜ SẾP DUYỆT — người xem thử chưa chấm được: {'; '.join(str(e).splitlines())}"
            md = narration_export(r, nar, base, "NGƯỜI XEM THỬ CHƯA CHẤM ĐƯỢC — chưa trình Sếp")
            stop(r, 6, f"bước 6c (Người xem thử) chưa chấm được, không tính là qua ({md})", f"{e}\nChạy lại với --resume.")
        r.step(f"1b Opus sửa lời theo người xem, vòng {vong}", time.time() - t0)
        if thoi:
            return chot(nar, thoi)
        if nr.sha_tat_ca(moi) == nr.sha_tat_ca(nar):  # chỉ xin giữ, chữ không đổi: không chấm lại, chỉ tính lại với các câu được giữ
            nar = moi
            qua = [k for k in ban if not NX.con_thieu(r.ep_dir, nar, k, phieu[k])]
            return (khuyen(nar, qua), "CHỜ SẾP DUYỆT") if qua else chot(nar, "người viết không đổi được lời")
        try:
            nar = soat_lai(moi, vong)
        except LoiMoiHong as e:
            print(f"[MAKE] lời sửa theo người xem không qua soát, lui về lời vòng {vong}: {e}")
            return chot(lui_ve(r, vong), f"lời sửa ở vòng {vong} hỏng: {e}")


def narration_step(r: "Run"):
    """1b: write -> lint -> style filter -> Neon C0 (≤ 3 rounds) -> cổng người xem (≤ 3 vòng) -> narration.md -> STOP (9) until Sếp locks the narration.
    Returns only when the current narration is locked (narration.lock.json sha == narration sha)."""
    base = {"usd": r.s.get("opus_cost_usd", 0.0), "opus": r.s["ai_calls"]["opus"], "neon": r.s["ai_calls"]["neon"], "t": time.time()}
    nar = nr.load(r.ep_dir)
    if nar:
        nar, changed = nr.adopt_md(r.ep_dir, nar)
        if changed:
            nr.save(r.ep_dir, nar)
            NX.dot_moi(r.ep_dir)
            print("[MAKE] lấy lời đã sửa tay trong narration.md -> lọc văn phong + C0 lại")
        ky = dat_chu_ky(r, nar)
        if ky != nar:  # khuôn cu_ga: thiếu câu chữ ký hoặc vừa đổi bằng --chu-ky
            nar = ky
            nr.save(r.ep_dir, nar)
    lk = nr.load_lock(r.ep_dir)
    if lk and nar and lk.get("sha") != nr.narration_sha(nar):
        dst = nr.void_lock(r.ep_dir)
        NX.dot_moi(r.ep_dir)
        r.s.setdefault("narration_voids", []).append({"at": datetime.now().isoformat(timespec="seconds"), "old_sha": lk.get("sha"),
                                                      "kept": str(dst)})
        print(f"[MAKE] lời đã đổi sau khi khoá (sha {lk.get('sha')} -> {nr.narration_sha(nar)}): khoá cũ mất hiệu lực "
              f"({dst.name}) -> quay lại bước lời, Sếp duyệt lại")
    if nar and nr.lock_valid(r.ep_dir):
        nguoi_xem_loi_khoa(r, nar)
        narration_export(r, nar, base, "ĐÃ KHOÁ — kịch bản chạy tự động")
        return
    def hard(n):
        bo = {i for i, b in enumerate(nr.cac_ban(n), 1) if b.get("truot")}  # bản đã loại từ lượt trước: không đòi sửa nữa
        return [e for e in narration_lint(r, n) if not e.startswith("cảnh báo") and not (set(loi_rieng_ban([e])) and set(loi_rieng_ban([e])) <= bo)]
    if nar is None:
        r.cap_time()
        t0 = time.time()
        r.s["tham_khao_loi"] = True  # chỉ lời viết mới đọc trang tham khảo; các lượt sửa của chính lời đó cũng đọc, tập có lời từ trước thì không
        r.s["cu_hua"] = bool(getattr(r, "cu_ke", False))  # cú hứa đầu video cũng vậy: chỉ bắt buộc với lời cu_ke viết mới
        nar = opus_narration(r, NARRATION_WRITE, "loi_viet")
        nr.save(r.ep_dir, nar)
        r.step("1b lời thuyết minh (Opus)", time.time() - t0, f"{len(nr.sentences(nar))} câu, {len(nr.cac_ban(nar)) or 1} bản mở đầu")

    def fix_lint(nar, name, dung):
        errs = hard(nar)
        if errs and nar.get(nr.GIU):
            dung(2, "LỖI MÁY — lời Sếp dặn giữ nguyên văn, máy không sửa", "lời Sếp dặn giữ nguyên văn còn lỗi kiểm máy — báo Sếp", "\n".join(errs), errs, nar)
        if errs:
            t0 = time.time()
            nar = opus_narration(r, "Lời còn lỗi kiểm máy, sửa hết (giữ ý, giữ số có nguồn):\n- " + "\n- ".join(errs) + "\n" + _da_che(r, nar), name, current=nar)
            nr.save(r.ep_dir, nar)
            r.step(f"1b Opus sửa lỗi máy trên lời ({name})", time.time() - t0)
            errs = hard(nar)
            rieng = loi_rieng_ban(errs)
            if errs and not (all(loi_rieng_ban([e]) for e in errs) and len(rieng) < len(nr.cac_ban(nar))):  # còn bản mở đầu sạch: lỗi riêng từng bản sửa tiếp trong các vòng soát
                dung(2, "LỖI MÁY — cần người sửa lời", "lời thuyết minh còn lỗi kiểm máy sau 1 lượt Opus sửa, sửa tay rồi chạy lại --resume", "\n".join(errs), errs, nar)
        return nar

    def dung_that(ma, trang_thai, bao, loi, errs, nar):
        md = narration_export(r, nar, base, trang_thai, errs)
        stop(r, ma, f"{bao} ({md})", loi)

    def dung_lui(ma, trang_thai, bao, loi, errs, nar):
        raise LoiMoiHong(bao)

    def qua_soat(nar, ten, duoi="", dung=dung_that):
        """kiểm máy, rồi các vòng lọc văn AI + C0 + đối chiếu tới khi đạt. duoi: phân biệt tên file khi soát lại sau người xem; dung(): dừng hẳn, hay lui về lời trước"""
        nar = fix_lint(nar, ten, dung)
        for rnd in range(1, CAP_C0 + 1):
            nar = narration_style(r, nar)
            nr.save(r.ep_dir, nar)
            r.cap_time()
            nar, rv, sai = soat_loi(r, nar, f"{rnd}{duoi}")
            may = loi_rieng_ban(hard(nar))
            if not sai and not may and rv["verdict"] == "QUA":
                return nar
            loi = "\n".join(x for x in ("\n".join(f"- kiểm máy, bản mở đầu {i}: {'; '.join(e)}" for i, e in may.items()), c0_issues(rv).strip() if rv["verdict"] != "QUA" else "", _viec_doi_chieu(sai)) if x)
            duyet = nr.da_duyet(r.ep_dir, nar)
            cua_sep = {nr.sentences(nar)[i - 1] for i in duyet}
            if nar.get(nr.GIU) or not may and (rv["verdict"] == "QUA" or c0_loi_o_cau_duyet(rv, duyet)) and all(x["chu"] in cua_sep for x in sai):
                dung(3, "CHẶN Ở CÂU SẾP ĐÃ DUYỆT — báo Sếp, máy không tự viết lại", "C0 hoặc đối chiếu chặn ở câu Sếp đã duyệt — báo Sếp, không tự viết lại", loi, None, nar)
            if rnd == CAP_C0:
                rv = thoi_doc_lai(thoi_cu_hua(rv))
                nr.paths(r.ep_dir)["review"].write_text(json.dumps(rv, ensure_ascii=False, indent=1), encoding="utf-8")
                if not sai and not may and rv["verdict"] == "QUA":
                    return nar
                nar, con = giu_ban_dat(r, nar, rv, sai, may)
                if con:
                    return nar
                dung(3, f"C0 HOẶC ĐỐI CHIẾU TRƯỢT {CAP_C0} VÒNG — báo Sếp", f"C0 và đối chiếu trên lời vẫn trượt sau {CAP_C0} vòng — báo Sếp", loi, None, nar)
            t0 = time.time()
            nar = opus_narration(r, "Người soát độc lập (C0) và người đối chiếu nguồn báo các lỗi dưới đây. Sửa đúng câu bị nêu (giữ nguyên câu ok, giữ nguyên bản mở đầu không bị nêu); "
                                    "thiếu nguồn thì bỏ / đổi khẳng định cho khớp research.json, cập nhật \"nguon\":\n" + loi + "\n" + _da_che(r, nar), f"loi_c0_sua{rnd}{duoi}", current=nar)
            nr.save(r.ep_dir, nar)
            r.step(f"1b Opus sửa lời theo C0 và đối chiếu, vòng {rnd}", time.time() - t0)
            nar = fix_lint(nar, f"loi_c0_sua{rnd}{duoi}_may", dung)

    truoc = NX.vong_nay(NX.doc(r.ep_dir))  # chạy lại giữa chừng lúc đang sửa theo người xem: lời dở dang mà hỏng thì lui về lời đã chấm
    dang_do = truoc[-1]["vong"] if truoc and _ban_luu(r, truoc[-1]["vong"]).exists() and None in NX.tra_cuu(r.ep_dir, nar).values() else 0
    try:
        nar = qua_soat(nar, "loi_sua_may", f"_nx{dang_do}" if dang_do else "", dung_lui if dang_do else dung_that)
    except LoiMoiHong as e:
        nar = lui_ve(r, dang_do)
        NX.ket(r.ep_dir, nar, f"lời sửa ở vòng {dang_do} hỏng: {e}")
    nar, trang_thai = cong_nguoi_xem(r, nar, base, lambda n, vong: qua_soat(n, f"loi_nguoi_xem_sua{vong}_may", f"_nx{vong}", dung_lui))
    md = narration_export(r, nar, base, trang_thai)
    c = narration_cmds(r.id)
    if nr.cac_ban(nar):
        c["cmd_approve"] += f"\n  (thêm --hook {'|'.join(map(str, nr.chon_duoc(nar)))} để chọn câu mở đầu; không ghi thì lấy bản {nr.khuyen_dung(nar)})"
    stop(r, 9, f"chờ Sếp duyệt lời thuyết minh — {md}",
         "\n".join(f"Người xem thử, {'bản ' + str(k) if nr.cac_ban(nar) else 'lời'}: {NX.ket_luan(r.ep_dir, nar, k)}" for k in nr.chon_duoc(nar) or [1]) + f"\nSếp đồng ý:\n  {c['cmd_approve']}\n  {c['cmd_resume']}\nMuốn sửa: sửa khối lời trong {md.name} rồi chạy lại --resume "
         "(lọc văn phong + C0 + đối chiếu lại, rồi duyệt lại).")


def kiem_truoc_dang(ep_id: str) -> int:
    """KIỂM LẠI TRƯỚC KHI ĐĂNG: mở lại nguồn của các sự thật dùng trong lời đã khoá + Opus tự tra lại từ đầu. Chỉ báo, không sửa file nào của tập.
    0 = ĐẠT · 13 = CÓ THAY ĐỔI · 9 = lời chưa khoá · 6 = chưa kiểm được"""
    import kiem_nguon as KN
    ep_dir, mk = ROOT / "episodes" / ep_id, vh_paths.out_root() / ep_id / "_make"
    nar = nr.load(ep_dir)
    if not nar or not nr.lock_valid(ep_dir):
        print("[MAKE] KIỂM TRƯỚC KHI ĐĂNG: lời chưa khoá, chưa có gì để kiểm lại")
        return 9
    mk.mkdir(parents=True, exist_ok=True)
    nar = {k: v for k, v in nar.items() if k != "mo_dau"}  # chỉ bản đã chọn
    rj = ep_dir / "research.json"
    ma = {m for x in nar.get("nguon", []) for m in re.split(r"[,;/ ]+", str(x.get("ma") or "")) if m}
    facts = [dict(f) for f in (json.loads(rj.read_text(encoding="utf-8")) if rj.exists() else {}).get("facts") or [] if isinstance(f, dict) and f.get("ma") in ma]
    truoc = {f["ma"]: (f.get("kiem_nguon") or {}).get("kq") for f in facts}
    KN.kiem_facts(facts)
    can = doi_chieu.muc(nar)
    kq, info = doi_chieu.tra(nar, can, nar.get("topic") or "", mk, "truoc_dang")
    doi = [f"nguồn {f['ma']} trước đây khớp, nay không còn đoạn trích: {f.get('link')}" for f in facts if truoc[f["ma"]] == "khop" and f["kiem_nguon"]["kq"] == "khong_khop"]
    doi += [f"câu {m['ma'][1:]} «{m['chu']}»: {doi_chieu.TEN[x['ket_qua']]}. {x['khang_dinh']}. Nguồn gốc: {x['thuc_te'] or '-'} {x['link']}" for m in can for x in (kq or {}).get(m["khoa"], [])
            if x["ket_qua"] not in doi_chieu.DAT]
    ket = "CÓ THAY ĐỔI" if doi else "CHƯA KIỂM ĐƯỢC (Opus lỗi)" if kq is None else "ĐẠT"
    L = [f"# KIỂM TRƯỚC KHI ĐĂNG — {ep_id}: {ket}", f"- Lúc {datetime.now():%Y-%m-%d %H:%M} · lời sha {nr.narration_sha(nar)} · Opus {info.get('sec', 0)} s, ~${info.get('usd') or 0:.2f}",
         f"- Mở lại nguồn: {KN.dem(facts) if facts else 'lời không ghi mã nguồn nào'}"] + ([f"- Opus: {info['error']}"] if kq is None else [])
    L += ["", "## Thay đổi"] + ([f"- {x}" for x in doi] or ["- (không có)"]) + ["", "## Nguồn máy không tự xác nhận được (dựa vào lượt Opus tự tra)"]
    L += [f"- {f['ma']}: {KN.TEN[f['kiem_nguon']['kq']]} ({f['kiem_nguon']['ly_do']}) {f.get('link')}" for f in facts if f["kiem_nguon"]["kq"] != "khop"] or ["- (không có)"]
    L += ["", "## Opus tra từng câu"] + [f"- câu {m['ma'][1:]}: {doi_chieu.TEN[x['ket_qua']]} · {x['khang_dinh']} · {x['link']}" for m in can for x in (kq or {}).get(m["khoa"], []) if x["ket_qua"] != "khong_can"]
    (mk / "KIEM_TRUOC_DANG.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L) + f"\n[MAKE] KIỂM TRƯỚC KHI ĐĂNG: {ket} · {mk / 'KIEM_TRUOC_DANG.md'}" + ("\nMáy không tự sửa lời. Báo Sếp." if doi else ""))
    return 13 if doi else 6 if kq is None else 0


# ---------------------------------------------------------------- 2 KỊCH BẢN từ lời đã khoá (chia cảnh, thẻ, ảnh, hiệu ứng)
SCRIPT_TASK = """{head}
LỜI THUYẾT MINH ĐÃ KHOÁ (Sếp duyệt, sha {sha}; `episodes/{id}/narration.json`):
{loi}

- phrases[].text: chép NGUYÊN VĂN từng câu trên, đúng thứ tự, mỗi câu = 1 phrase. KHÔNG thêm, bớt, đổi chữ hay dấu nào. Máy so khớp
  chữ 100 % với lời khoá (bỏ qua khoảng trắng / xuống dòng) và CHẶN nếu lệch — `--validate` báo «lời lệch bản khoá».
  Giọng đọc sai 1 từ -> thêm "ttsText" cho câu đó, không đổi "text". Thấy câu nào không dựng được nếu không đổi lời: KHÔNG đổi,
  ghi `episodes/{id}/CAN_DOI_LOI.md` (câu số mấy, vì sao, lời đề xuất).
- Việc của bước này: chia phần (segment mở bằng thẻ "header" 01..04), gắn thẻ màn hình, ảnh, mốc "at", dáng cú, hiệu ứng;
  "hookType": "{hook}".
- Số trên thẻ phải khớp lời và nguồn: chỉ dùng số trong bảng nguồn / research.json; số minh hoạ -> thẻ ghi "VÍ DỤ".
BẢNG NGUỒN của lời:
{nguon}"""


SCRIPT_TASK_V6 = SCRIPT_TASK[:SCRIPT_TASK.index("- Việc của bước này")] + """- Viết HAI file: `episode.json` (schema 2, "khuon": "v6", segments/phrases chỉ có "text" (+ "hl" từ khoá tô vệt bút, "ttsText" khi cần),
  phần cuối của segments chỉ gồm câu gợi trường hợp riêng + lời mời nhóm; câu tóm ý là câu ngay trước phần đó và có một trò của cú; búa máy tự đặt ở đầu video nên không khai, "hookType": "{hook}", validNumbers) và `canh.json` theo tài liệu KHUÔN v6.
- canh.json khai đủ "chu_de", "khong_khi", "anh" (từng ảnh: câu, 1 vật chính, từ khoá tiếng Anh, ý, điều cấm); dáng cú thật sự thiếu mới khai "dang_moi".
- Kiểm bằng `--validate` tới khi hết lỗi. Bước sau máy tự lấy ảnh, vẽ dáng, chọn nhạc, tự kiểm rồi dựng luôn.
BẢNG NGUỒN của lời:
{nguon}"""


SCRIPT_TASK_CU_GA = SCRIPT_TASK[:SCRIPT_TASK.index("- Việc của bước này")] + """- Viết HAI file: `episode.json` (schema 2, "khuon": "cu_ga", segments/phrases chỉ có "text" (+ "hl" từ khoá tô vệt bút, "ttsText" khi cần),
  phần cuối của segments chỉ gồm câu gợi trường hợp riêng + lời mời nhóm + câu chữ ký; câu tóm ý là câu ngay trước phần đó; "hookType": "{hook}", validNumbers) và
  `canh.json` theo tài liệu KHUÔN cu_ga. Búa mở màn là cảnh "bua_mo" đầu tiên; cảnh chữ ký của câu cuối máy tự đặt nên không khai.
- canh.json khai đủ "chu_de", "khong_khi"; ảnh chụp thật (nếu dùng) khai ở "anh" như khuôn v6; vai phụ khai ở "vai".
- Kiểm bằng `--validate` tới khi hết lỗi. Bước sau máy tự kiểm ảnh, chọn nhạc rồi dựng luôn.
BẢNG NGUỒN của lời:
{nguon}"""

SCRIPT_TASK_CU_KE = (SCRIPT_TASK_CU_GA.replace("cu_ga", "cu_ke").replace(" + câu chữ ký; câu tóm ý", "; câu tóm ý")
                     .replace("cảnh chữ ký của câu cuối máy tự đặt nên không khai.", "cảnh cuối là \"moi_nhom\" cho câu mời. Cú đổi cảm xúc theo chuyện, ít nhất 3 cảm xúc."))


def _locked_lines(lk: dict, nar: dict | None) -> str:
    out, n = [], 0
    for p in (nar or {}).get("parts") or [{"part": "than", "cau": lk.get("cau", [])}]:
        out.append(f"[{p['part']}]")
        for c in p["cau"]:
            n += 1
            out.append(f"{n}. {c}")
    return "\n".join(out)


def ep_lines(ep_json: Path) -> list[str]:
    ep = json.loads(ep_json.read_text(encoding="utf-8-sig"))
    return [ph.get("text", "") for seg in ep.get("segments", []) for ph in seg.get("phrases", [])]


def loi_moi_vong_moi(r: "Run"):
    """Sếp duyệt lời khác lời đã dựng: gỡ khoá cũ, cất các lần chấm của lời cũ sang bên (video cũ không được lấy làm bản tốt nhất cho lời mới)"""
    r.s.setdefault("unlocks", []).append(r.s.pop("locked_sha"))
    for k in ("word_change_needed", "fixed_after_qc", "gate_fixes", "pending_gate_fix", "gate_fix_from", "gate_word_only", "locked_word_notes", "last_candidate"):
        r.s.pop(k, None)
    if r.s.get("qc"):
        cu = r.out / "rounds"
        moi = cu.with_name(f"rounds.loi-cu-{datetime.now():%Y%m%d-%H%M%S}")
        if cu.exists():
            cu.rename(moi)
        r.s.setdefault("qc_loi_cu", []).extend({**q, "mp4": str(moi / Path(q["mp4"]).name)} for q in r.s["qc"])
        r.s["qc"] = []
    r.save()


def script_step(r: "Run") -> str:
    """Opus Med turns the LOCKED narration into episode.json; the words must match letter for letter (else stop 11)"""
    lk = nr.lock_valid(r.ep_dir)
    if not lk:  # never reached through main() (narration_step stops first); guard for direct callers
        stop(r, 9, "lời thuyết minh chưa khoá (hoặc đã đổi sau khi khoá) — bước kịch bản không chạy",
             "Duyệt lời: " + narration_cmds(r.id)["cmd_approve"])
    if getattr(r, "v6", False):  # lời đã khoá mà phạm luật chữ thì không cách nào sửa bằng cảnh: báo ngay, chưa tốn lượt Opus nào
        xau = [e for e in narration_lint(r, nr.load(r.ep_dir) or {}) if not e.startswith("cảnh báo")]
        if xau:
            stop(r, 11, "lời đã khoá còn lỗi chỉ sửa được bằng cách đổi lời", "\n".join(xau) + f"\nSửa ở episodes/{r.id}/narration.md (hookType ở narration.json) rồi --resume, duyệt lời lại.")
    if NL.dong_bo(r.ep_json):
        print("[MAKE] ngoại lệ của tập: chép từ narration.json sang episode.json")
    if r.ep_json.exists():
        try:
            khop = not nr.mismatch(lk["cau"], ep_lines(r.ep_json))
        except Exception:  # noqa: BLE001
            khop = False
        if khop:
            if r.s.get("locked_sha") not in (None, script_sha(r.ep_json)):  # Sếp đã duyệt lời mới và file cảnh đã theo lời mới: gỡ khoá cũ, nếu không ensure_c0 trả về LỜI CŨ
                loi_moi_vong_moi(r)
            con = [e for e in validate(r.ep_json) if not e.startswith("cảnh báo")] if getattr(r, "v6", False) else []
            if con:  # lượt trước dừng khi file cảnh còn lỗi: chạy lại KHÔNG được bỏ qua
                writer(r, "File cảnh đã có nhưng còn lỗi kiểm tự động, sửa hết (giữ nguyên lời):\n- " + "\n- ".join(con), "script_sua")
                return "sửa file cảnh có sẵn (khớp lời khoá)"
            return "dùng lại episode.json (khớp lời khoá)"
    nar = nr.load(r.ep_dir) or {}
    nguon = "\n".join(f"- câu {x.get('cau')}: «{x.get('so')}» — {x.get('ma')}" for x in nar.get("nguon", [])) or "- (không có)"
    if r.ep_json.exists():  # Sếp re-approved a changed narration after episode.json was written: that approval also unlocks the words
        if r.s.get("locked_sha"):
            loi_moi_vong_moi(r)
        head, how = (f"Lời thuyết minh đã đổi và Sếp duyệt lại. CẬP NHẬT `episodes/{r.id}/episode.json`: thay lời bằng lời khoá mới, "
                     "sửa thẻ/ảnh/mốc theo lời mới, giữ phần còn hợp."), "cập nhật theo lời khoá mới"
    else:
        head, how = f"Viết MỚI `episodes/{r.id}/episode.json` (file cảnh) từ lời thuyết minh đã khoá.", "viết mới"
    if getattr(r, "v6", False):
        head = head.replace("episode.json` (file cảnh)", "episode.json` + `canh.json`")
    task = (SCRIPT_TASK_CU_GA if getattr(r, "cu_ga", False) else SCRIPT_TASK_CU_KE if getattr(r, "cu_ke", False) else SCRIPT_TASK_V6 if getattr(r, "v6", False) else SCRIPT_TASK).format(head=head, sha=lk["sha"], id=r.id, loi=_locked_lines(lk, nar), hook=nar.get("hookType") or "", nguon=nguon)
    if getattr(r, "v6", False) and how == "viết mới":  # tập có sẵn file cảnh thì giữ kiểu búa đã ghi trong dữ liệu của nó
        r.s["bua_dau"] = True
        r.save()
    writer(r, task, "script")
    mm = nr.mismatch(lk["cau"], ep_lines(r.ep_json))
    if mm:
        stop(r, 11, "kịch bản lệch lời thuyết minh đã khoá — CHẶN, không tự sửa lời", mm)
    return how


def script_c0(r: "Run") -> list[str]:
    """C0 nhẹ (máy) cho kịch bản làm từ lời khoá: chữ khớp 100 % lời khoá + số trên thẻ có nguồn (research.json / VÍ DỤ).
    Lời đã qua Neon C0 ở bước 1b, nên không gọi Neon lại."""
    lk = nr.lock_valid(r.ep_dir)
    if not lk:
        return ["lời thuyết minh chưa khoá hoặc đã đổi sau khi khoá — quay lại bước lời, Sếp duyệt lại"]
    ep = json.loads(r.ep_json.read_text(encoding="utf-8-sig"))
    errs = []
    mm = nr.mismatch(lk["cau"], ep_lines(r.ep_json))
    if mm:
        errs.append(mm)
    errs += [e for e in lint_numbers(ep, r.ep_dir) if not e.startswith("cảnh báo")]
    return errs


def write_script_review(r: "Run"):
    """script_review.json for build_episode.py's C0 check: inherited from the narration review + the machine light C0"""
    lk = nr.lock_valid(r.ep_dir)
    rvp = nr.paths(r.ep_dir)["review"]
    nrv = json.loads(rvp.read_text(encoding="utf-8")) if rvp.exists() else {}
    lines = ep_lines(r.ep_json)
    review = {"script_sha": script_sha(r.ep_json), "narration_sha": lk["sha"], "writer": f"{ten_viet(r)} (make_episode.py script)",
              "reviewer": f"{nrv.get('reviewer', 'neon')} trên lời đã khoá + máy so khớp lời / số trên thẻ (make_episode.py script_c0)",
              "date": datetime.now().strftime("%Y-%m-%d"), "verdict": "QUA", "bon_diem": nrv.get("bon_diem", {}),
              "summary": f"kịch bản làm từ lời thuyết minh đã khoá sha {lk['sha']} ({lk.get('approved_by')}); C0 Neon trên lời: "
                         f"{nrv.get('neon_file', '-')}; C0 nhẹ máy: chữ khớp 100 %, số trên thẻ có nguồn",
              "sentences": [{"n": i, "text": t, "ok": True, "issues": []} for i, t in enumerate(lines, 1)],
              "cta_promise_ok": nrv.get("cta_promise_ok"), "repeated_ideas": [], "vieneu_hard_words": []}
    (r.ep_dir / "script_review.json").write_text(json.dumps(review, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- report
def bao_doi_chieu(q: dict) -> list[str]:
    """phần báo cáo: nhận xét của người chấm đã đối chiếu với khung hình ra sao"""
    d = q.get("doi_chieu_hinh")
    if not d:
        return []
    L = [f"- Đối chiếu nhận xét về hình với khung thật: {d['da_xem']} nhận xét kết luận được, **{d['sai']} tả sai** (đã bỏ, không dùng để sửa)" + (f" · người đối chiếu: {', '.join(d['nguoi_xem'])}" if d["nguoi_xem"] else "")]
    if d["loi"]:
        L.append(f"- **Chưa đối chiếu đủ** (giữ nguyên nhận xét, đọc dè dặt): {d['loi'][:300]}")
    if d["qua_nguong"]:
        L.append("- **Tả sai quá ngưỡng nhưng đã hết lượt chấm:** điểm trên đọc dè dặt")
    return L + [f"  - {x['giay']}s, người chấm tả: {x['ta']} · trên khung: {x.get('thay') or '-'}" for x in q.get("ta_sai") or []]


def nghe_lai_md(r: Run) -> list[str]:
    """câu máy nghe lệch chỉ ở cặp r/d/gi, tr/ch: không chặn, để Sếp nghe thử"""
    f = r.out / "qc" / "qa_report.json"
    G = json.loads(f.read_text(encoding="utf-8")).get("gates", {}) if f.exists() else {}
    ds = (G.get("G4_voice") or {}).get("cung_am_chi_canh_bao") or (G.get("G4_voice_wer") or {}).get("cung_am") or []
    return ["", "## Nghe thử (máy nghe lệch chỉ ở cặp âm đọc giống nhau r/d/gi, tr/ch, không chặn)"] + [f"- câu {x['cau']} «{x['text']}»: {'; '.join(x['lech'])} · file://{x['doan_nghe']}" for x in ds] if ds else []


def write_report(r: Run, stopped: str = ""):
    import asset_tap
    qcs = r.s.get("qc", [])
    best = max(qcs, key=lambda q: (not q.get("bo"), q.get("gates_ok", False), q.get("diem") or 0), default=None)
    L = [f"# BÁO CÁO make_episode — {r.id}", f"- Lúc: {datetime.now():%Y-%m-%d %H:%M} · tổng thời gian luồng: {r.s.get('elapsed_sec', 0) / 60:.1f} phút"
         f" · lượt gọi AI: Neon {r.s['ai_calls']['neon']}, Claude {r.s['ai_calls']['opus']}"
         + (f" (~${r.s.get('opus_cost_usd', 0):.2f})" if r.s.get("opus_cost_usd") else "")]
    if stopped:
        L.append(f"- **DỪNG:** {stopped}")
    nar = nr.load(r.ep_dir)
    if nar is not None:
        lk, acc = nr.lock_valid(r.ep_dir), r.s.get("narration") or {}
        L.append(f"- Lời thuyết minh: file://{nr.paths(r.ep_dir)['md']} · sha {nr.narration_sha(nar)} · "
                 + (f"ĐÃ KHOÁ ({lk.get('approved_by')}, {lk.get('approved_at')})" if lk else "CHƯA KHOÁ — chờ Sếp duyệt")
                 + f" · bước lời ~${acc.get('usd', 0):.2f}, Neon {acc.get('neon', 0)} lượt, {acc.get('sec', 0) / 60:.1f} phút")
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
    so, giong, cau_ai = getattr(r, "so", None), None, None
    if vr.exists():
        try:
            v = json.loads(vr.read_text(encoding="utf-8"))
            sm = v.get("summary", v)
            giong, cau_ai = sm.get("giong"), sm.get("cau_co_AI")
            if sm.get("voice_sec") is not None:
                L.append(f"- Giọng: {sm.get('voice_sec')} s, {sm.get('takes_total')} bản đọc / {sm.get('sentences_reread')} câu đọc lại,"
                         f" {sm.get('asr_calls')} lượt chép lời")
            for x in sm.get("need_script_change") or []:
                L.append(f"- **Giọng — cần đổi lời/thêm từ điển:** {x}")
        except Exception:  # noqa: BLE001
            pass
    L += GE.bao_cao_md(so if isinstance(so, DM.So) else None, giong, cau_ai)
    if (r.mk / "LOC_VAN_PHONG.md").exists():
        sr = (r.s.get("style_runs") or [{}])[-1]
        L.append(f"- Lọc văn phong AI: {len(r.s.get('style_runs', []))} lượt, lượt cuối sửa {sr.get('applied', 0)} câu, "
                 f"còn {sr.get('hits_after', 0)} mẫu máy · file://{r.mk / 'LOC_VAN_PHONG.md'}")
    cc = r.s.get("claude_calls", [])
    if cc:
        L.append("- Claude: " + ", ".join(f"{c['name']} {c['model']} ${c['usd'] or 0:.2f}" for c in cc))
    anh = asset_tap.da_chi(r.ep_json)
    L.append(f"- **Tổng chi ước:** ~${(r.s.get('opus_cost_usd') or 0) + anh:.2f} (Claude ~${r.s.get('opus_cost_usd') or 0:.2f}, ảnh AI ~${anh:.2f}; Neon không báo tiền)"
             + (f" · trần VH_CAP_USD {CAP_USD:g}" if CAP_USD < float("inf") else " · không đặt trần"))
    if not qcs and r.s.get("last_candidate"):
        L.append(f"- Bản ứng viên (cổng máy trượt {r.s.get('gate_fail')}, chưa chấm Neon): file://{r.s['last_candidate']}")
    if best:
        verdict = "ĐẠT" if best["pass"] else "CHƯA ĐẠT"
        L += [f"- **Bản tốt nhất:** lần QC {best['round']} — {best.get('nguoi_cham', 'Neon')} {best['diem']}/100 ({best.get('ket_luan')}), mở đầu {best.get('mo_dau', '?')}/{CHAM['phan'][CHAM['mo_dau']]}, mục phụ {best.get('muc_phu')}, "
              f"cổng máy {'qua' if best['gates_ok'] else 'TRƯỢT'} → **{verdict}**",
              f"- Video: file://{best['mp4']}",
              f"- Bảng ảnh 1 khung/giây: file://{Path(best['mp4']).with_name(f'r{best['round']}_contact_1s.jpg')}",
              (f"- FINAL (qua cổng máy): file://{r.out / f'{r.id}-FINAL.mp4'}" if best["gates_ok"] and not thu_nghiem(r)
               else f"- FINAL: KHÔNG có ({asset_tap.khong_final(r.ep_json)}) — video trên chỉ để xem" if best["gates_ok"]
               else "- FINAL: KHÔNG có (cổng máy trượt) — video trên là bản ứng viên"),
              f"- **Chưa đăng:** chờ Sếp xem và duyệt trước khi đăng (lần duyệt 2/2). Ngay trước khi đăng chạy `make_episode.py --id {r.id} --kiem-truoc-dang`"]
        for k in CHAM["can_bang_chung"]:
            bc = [f"{x.get('giay')}s {x.get('thay')}" for x in ((best.get("bang_chung") or {}).get(k) or []) if isinstance(x, dict)]
            if bc:
                L.append(f"- Phần {k}: {(best.get('diem_phan') or {}).get(k)}/{CHAM['phan'][k]} · " + "; ".join(bc))
        L += bao_doi_chieu(best)
        if best["issues"]:
            L += ["", f"## Điểm còn tồn đọng ({best.get('nguoi_cham', 'Neon')}, bản tốt nhất)"] + [f"- {x.get('giay')}s: {x.get('loi') or x.get('mo_ta')}"
                                                                      + (f" → {x['de_xuat']}" if x.get("de_xuat") else "") for x in best["issues"]]
        if any("số liệu" in str(x.get("loi")) or "bản quyền" in str(x.get("loi")) for x in best["issues"]):
            L.append("\n**KHÔNG ĐĂNG** — còn lỗi số liệu / bản quyền.")
    L += nghe_lai_md(r)
    nx = NX.muc_md(r.ep_dir, nar, (nar["mo_dau"]["chon"] if nr.cac_ban(nar) else 1) if nr.lock_valid(r.ep_dir) else None) if nar is not None else []
    L += ["", *nx] if nx else []
    L += DM.bang_md(r.so) if isinstance(getattr(r, "so", None), DM.So) else []
    L += ["", "## Các lần QC"] + [f"- lần {q['round']} ({q.get('nguoi_cham', 'Neon')}): {q['diem']} điểm, {q.get('ket_luan')}, cổng máy {'qua' if q['gates_ok'] else 'trượt'}{', **BỎ PHIẾU** (' + q['bo'] + '), chấm lại, vẫn tính là 1 lần chấm' if q.get('bo') else ''}, "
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
    ap.add_argument("--until", choices=["narration", "c0", "stills"],
                    help="dừng sau bước này (make_batch.py pha A: narration = tới cổng duyệt lời)")
    ap.add_argument("--approve-narration", action="store_true",
                    help="Sếp duyệt lời thuyết minh: khoá sha vào episodes/<id>/narration.lock.json (rồi chạy --resume)")
    ap.add_argument("--hook", type=int, choices=range(1, MO["so_ban"] + 1), help="kèm --approve-narration: chọn bản mở đầu; không ghi = bản khuyên dùng")
    ap.add_argument("--kiem-truoc-dang", action="store_true", help="kiểm lại nguồn của lời đã khoá ngay trước khi đăng: chỉ báo ĐẠT hay CÓ THAY ĐỔI (mã 13), không sửa gì")
    ap.add_argument("--by", default=os.environ.get("VH_NGUOI") or "Sếp", help="tên người duyệt lời (kèm --approve-narration)")
    ap.add_argument("--khuon", choices=list(HO_V6), help="tập MỚI: v6 (docs/KHUON_V6.md); cu_ga, kể chuyện hai nhân vật (docs/KHUON_CU_GA.md); cu_ke, một mình cú kể chuyện (docs/KHUON_CU_KE.md); không khai = khuôn cũ")
    ap.add_argument("--chu-ky", help="khuôn cu_ga: câu chữ ký cuối bài của riêng tập này; không ghi = câu mặc định của khuôn")
    ap.add_argument("--approve-asset", action="store_true", help="lệnh cũ, không còn cần: luồng tự khoá asset khi máy tự kiểm đạt")
    ap.add_argument("--plan", help="JSON kế hoạch series cho tập (make_batch.py: bgm, bộ cảnh; ghi thêm hookType thì đó là 1 trong các bản mở đầu)")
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
    if a.hook and not a.approve_narration:
        ap.error("--hook đi kèm --approve-narration")
    if a.kiem_truoc_dang:
        sys.exit(kiem_truoc_dang(a.id))
    if a.approve_narration:
        ok, msg = nr.approve(ROOT / "episodes" / a.id, a.by, a.hook)
        print(("[MAKE] DUYỆT LỜI: " if ok else "[MAKE] KHÔNG KHOÁ ĐƯỢC LỜI: ") + msg)
        if ok:
            print(f"[MAKE] chạy tiếp (kịch bản tự động -> giọng, ảnh, render, chấm):\n  {narration_cmds(a.id)['cmd_resume']}")
        sys.exit(0 if ok else 9)
    if a.approve_asset:
        import active
        import asset_tap
        active.use(a.id)
        sys.exit(asset_tap.duyet(ROOT / "episodes" / a.id / "episode.json", a.by))
    if a.cap_min:
        os.environ["VH_CAP_MIN"] = str(a.cap_min)
    if a.writer == "manual":
        os.environ["VH_WRITER"] = "manual"
    r = Run(a.id, a.resume)
    r.dry_warn, r.no_fix = a.dry_warn, a.no_fix
    if a.khuon:
        if r.ep_json.exists() and khuon_tap(r.ep_json) != a.khuon:
            sys.exit(f"[MAKE] {a.id} đã có episode.json khuôn {khuon_tap(r.ep_json) or 'cũ'} — khuôn {a.khuon} chỉ dùng cho tập mới")
        r.s["khuon"] = a.khuon
    if a.chu_ky:
        if not r.cu_ga:
            ap.error("--chu-ky chỉ dùng cho khuôn cu_ga")
        r.s["chu_ky"] = a.chu_ky
    if a.unlock and r.s.get("locked_sha"):
        r.s.setdefault("unlocks", []).append(r.s.pop("locked_sha"))
        r.s.pop("word_change_needed", None)
        print("[MAKE] --unlock: bỏ khoá lời — lời mới phải qua C0 lại, giọng thu lại")
    if a.plan:
        r.s["plan"] = json.loads(a.plan)
    if a.topic:
        r.s["topic"] = a.topic
    r.save()
    if a.no_fix:
        os.environ["VH_WRITER"] = "manual"  # any writer step stops with instructions instead of editing
    r.ep_dir.mkdir(parents=True, exist_ok=True)
    print(f"[MAKE] {a.id} · lần chạy {r.s['runs']} · đã dùng {r.elapsed_min():.1f} phút · trần {CAP_MIN} phút / {CAP_QC} QC / {CAP_AI_IMG} ảnh AI" + (f" / {CAP_USD:g} USD" if CAP_USD < float("inf") else ""))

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
    if not nr.lock_valid(r.ep_dir) and (nr.load(r.ep_dir) is not None or not r.ep_json.exists()):  # thẻ nghiên cứu cũ chưa được máy mở link: kiểm bù trước khi viết
        from research import dam_bao_da_kiem
        t0 = time.time()
        code = dam_bao_da_kiem(r.ep_dir, r.id, r.s.get("topic") or "")
        if code:
            stop(r, 6, f"kiểm nguồn thẻ nghiên cứu cũ thoát {code}" + (" (đăng nhập/hạn mức agy)" if code == 4 else ": không còn sự thật nào có nguồn thật, chạy lại research.py --force"))
        if time.time() - t0 > 1:
            r.step("1 kiểm nguồn thẻ nghiên cứu có sẵn", time.time() - t0)
    r.cap_time()

    # 1b lời thuyết minh -> Sếp duyệt lời -> 2 kịch bản từ lời khoá (item 37). Tập cũ (episode.json, không
    # narration.json) chạy luồng cũ: 2 write -> 2b lọc văn phong -> 3 C0 Neon.
    if nr.load(r.ep_dir) is not None or not r.ep_json.exists():
        narration_step(r)  # DỪNG (9) tới khi Sếp khoá lời
        if a.until == "narration":
            write_report(r, stopped="dừng theo --until narration (lời đã khoá)")
            sys.exit(0)
        r.cap_time()
        t0 = time.time()
        how = script_step(r)
        r.step("2 kịch bản từ lời đã khoá (Opus): chia cảnh, thẻ, ảnh, hiệu ứng", time.time() - t0, how)
        r.done("write")
    else:
        # 2 write (luồng cũ)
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
                          "Trước khi viết, chọn 1 trong các góc mở đầu ở research.json. "
                          "Kiểm lại từng đoạn trích số liệu trong research.json: chỉ dùng số có trích nguyên văn.", "write")
                r.step("2 kịch bản + file cảnh (Opus)", time.time() - t0)
            r.done("write")
        r.cap_time()

    # 3 C0
    ensure_c0(r)
    r.done("c0")
    if a.until == "c0":
        r.save()
        write_report(r, stopped="dừng theo --until c0")
        sys.exit(0)

    # 4-7 build -> machine gates (fix + rebuild, no Neon) -> Neon QC (spec_A2 việc 5)
    fix_left = [1, 1]
    n = len(r.s["qc"])
    while n < min(a.max_qc, CAP_QC):
        if r.s["qc"] and r.s["qc"][-1]["pass"]:
            break
        if r.s["qc"] and r.s["qc"][-1].get("bo"):  # lượt trước dừng ngay sau khi bỏ phiếu: chấm lại đúng video đó, không sửa theo phiếu đã bỏ
            cu = r.s["qc"][-1]
            n, q = cham(r, n + 1, Path(cu["mp4"]), cu["gates_ok"], min(a.max_qc, CAP_QC))
            mo_dau_het_cach(r, het_luot=n >= min(a.max_qc, CAP_QC))
            continue
        if r.s.get("pending_gate_fix") and r.s.get("gate_fix_from") not in (None, dau_canh(r)):
            r.s["gate_fixes"] = r.s.get("gate_fixes", 0) + 1  # lượt sửa trước đã ghi file rồi mới dừng (trần tiền, tắt máy): dựng lại luôn, không trả tiền sửa lần nữa
            r.s["pending_gate_fix"] = False
            r.s.pop("gate_fix_from")
            r.save()
        if r.s.get("pending_gate_fix"):
            if a.no_fix or r.s.get("gate_fixes", 0) >= CAP_GATE_FIX:
                break
            if not gate_fix(r):  # every failed gate lives in the locked words: nothing to rebuild, report to Sếp
                r.s["gate_word_only"] = True
                break
        elif r.s["qc"] and r.s.get("fixed_after_qc") != len(r.s["qc"]):  # also after a --resume that stopped mid-fix
            if a.no_fix:
                break
            mo_dau_het_cach(r)
            if not qc_fix(r, r.s["qc"][-1]):  # only word issues left: same video would be re-rendered -> stop, best stands
                break
        stills_and_dry(r, fix_left)
        r.cap_time()
        t0 = time.time()
        lg = r.mk / "build.log"
        cu = lg.stat().st_size if lg.exists() else 0  # build.log ghi nối: chỉ đọc phần của lượt này
        rc = build(r, "render")
        if rc in DUNG_BUILD and not (r.v6 and rc == 4):  # chưa dựng ra gì: đừng lấy bản ứng viên cũ ra chấm
            stop(r, 7, DUNG_BUILD[rc], f"Xem {lg}")
        if r.v6 and rc in (2, 4):  # có giọng thật rồi mới lộ: mốc cảnh / trò phạm luật khuôn. Chưa có video mới, đừng lấy bản cũ ra chấm
            k6 = [x.split("]", 1)[1].strip() for x in lg.read_bytes()[cu:].decode("utf-8", "replace").splitlines() if x.startswith("[KHUON6]") and "(nhắc)" not in x]
            if any(x.startswith("video ") and NL.QUA_TRAN in x for x in k6):  # sửa cảnh không làm lời ngắn lại
                stop(r, 7, QUA_DAI, "\n".join(k6))
            if a.no_fix or not k6 or r.s.get("gate_fixes", 0) >= CAP_GATE_FIX:
                stop(r, 7, f"file cảnh phạm luật khuôn v6 sau khi có giọng thật (rc {rc})", "\n".join(k6))
            r.s["gate_fixes"] = r.s.get("gate_fixes", 0) + 1
            writer(r, "Đã có giọng thật, file cảnh phạm luật khuôn. Sửa canh.json (mốc hoặc trò, KHÔNG đổi lời):\n- " + "\n- ".join(k6), f"khuon_fix{r.s['gate_fixes']}")
            r.step("6b Opus sửa cảnh theo giọng thật", 0.0, "; ".join(k6)[:200])
            continue
        if not r.v6 and rc == 3:  # compose_scene: từ 120 giây trở lên, chưa dựng gì
            stop(r, 7, QUA_DAI, f"Xem {lg}")
        if r.v6 and rc == 3:  # dung_v6.ASSET_TRUOT: chưa dựng gì, đừng lấy bản ứng viên cũ ra chấm
            stop(r, 7, f"asset không đạt máy tự kiểm lúc dựng, xem {r.mk / 'build.log'}")
        gates_ok = rc == 0
        r.step("6 render + nhạc + cổng máy", time.time() - t0, "cổng qua" if gates_ok else f"cổng TRƯỢT (rc {rc})")
        mp4 = r.out / f"{r.id}-FINAL.mp4" if gates_ok and not thu_nghiem(r) else r.out / "_work" / f"{r.id}-candidate.mp4"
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
        n, q = cham(r, n + 1, mp4, gates_ok, min(a.max_qc, CAP_QC))
        mo_dau_het_cach(r, het_luot=n >= min(a.max_qc, CAP_QC))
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
    best = max(qcs, key=lambda q: (not q.get("bo"), q.get("gates_ok", False), q.get("diem") or 0))
    final = r.out / f"{r.id}-FINAL.mp4"
    if best["gates_ok"] and Path(best["mp4"]).exists() and best is not qcs[-1] and not thu_nghiem(r):
        shutil.copy2(best["mp4"], final)
        print(f"[MAKE] FINAL = bản lần {best['round']} (điểm cao nhất {best['diem']})")
    if best["pass"] and (ROOT / "scripts" / "anti_repeat.py").exists() and not a.no_fix and not r.v6:  # v6: qa_v6.py đã ghi
         # dấu vân tay cho các tập sau
        sh([PY, ROOT / "scripts" / "anti_repeat.py", "write", r.id])
    r.done("finished", True)
    r.save()
    write_report(r)
    sys.exit(0 if best["pass"] else 1)


if __name__ == "__main__":
    main()

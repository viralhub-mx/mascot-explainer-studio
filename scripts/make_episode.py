#!/usr/bin/env python3
"""
make_episode.py — MỘT LỆNH CẢ LUỒNG làm 1 tập (đề xuất tối ưu luồng "Kiến thức Ecom", mục E–F, Sếp duyệt 18/12/2026).

  python scripts/make_episode.py --topic '<chủ đề>' --series bh --id bh01_xxx [--resume]
  python scripts/make_episode.py --id <id> --resume                              (chạy tiếp / tập đã có episode.json: cache)
  python scripts/make_episode.py --id <id> --approve-narration --by '<tên>'      (Sếp duyệt lời -> khoá sha; rồi --resume)
  python scripts/make_episode.py --validate examples/mau_v6_dong_goi/episode.json   (ví dụ mẫu trong repo, xem docs/QUY_TRINH_CHUAN.md)
  python scripts/make_episode.py --validate episodes/<id>/episode.json          (Opus/agent tự kiểm file cảnh, không dựng)

Các bước (mỗi bước ghi số giây vào outputs/<id>/_make/make_log.json; --resume bỏ qua bước đã xong):
  0 topics     (lệnh riêng, trước luồng) scripts/topics.py — gom ~30 chuyện, 7 cửa, chấm 100, trình tối đa 5
               -> outputs/_topics/<ts>/CHU_DE.md + topics.txt; dừng chờ Sếp duyệt rồi make_batch.py --topics … (tới --until c0)
  1 research   scripts/research.py — Neon đọc nguồn chính thống, máy mở từng link tìm đoạn trích (scripts/kiem_nguon.py; hỏng thì tra lại 1 lượt,
               vẫn hỏng là không được dùng) -> research.json + BRIEF.md (bỏ qua nếu đã có)
  1b narration LỜI THUYẾT MINH trước kịch bản (item 37; cách viết: docs/VIET_LOI.md, 26/12/2026): người viết nói liền cả bài -> đọc lại một lượt
               -> máy đo độ dài -> C0 SONG SONG với Opus tự tra nguồn gốc (scripts/doi_chieu.py), ≤ 3 vòng: hỏng cách viết thì viết lại cả bài, sai dữ
               kiện thì chỉ sửa đúng câu -> episodes/<id>/narration.md -> DỪNG (mã 9) chờ Sếp duyệt lời.
               Lời viết sẵn ở ngoài: `--loi <file.txt>`, máy không đổi chữ nào.
               Sếp duyệt đúng 2 lần (chốt 23/12/2026): duyệt lời ở đây, và xem video trước khi đăng (ngoài luồng này).
               Duyệt: `make_episode.py --id <id> --approve-narration --by '<tên>'` (ghi sha vào narration.lock.json) rồi --resume.
               Sửa lời sau khi khoá (narration.md / narration.json) -> khoá mất hiệu lực, chạy lại bước 1b, duyệt lại.
  2 script     (luồng lời) Opus Med chia câu/cảnh, gắn thẻ, ảnh, hiệu ứng từ LỜI ĐÃ KHOÁ; máy so khớp chữ 100 % với lời khoá
               (bỏ qua khoảng trắng / xuống dòng) — lệch là CHẶN (mã 11), không tự sửa lời; C0 nhẹ bằng máy (số trên thẻ có
               nguồn) thay cho Neon C0 -> khoá lời -> đi thẳng sang giọng, ảnh, render, chấm (không có cổng duyệt kịch bản).
               Tập cũ đã có episode.json mà không có narration.json chạy luồng cũ (2 write -> 3 c0).
  2 write      (luồng cũ) Opus (`claude -p --model opus --effort medium`, chỉ được sửa episodes/<id>/) viết episode.json theo thẻ nghiên cứu, luật
               docs/QUY_TAC_HIEU_UNG.md, lịch sử 5 tập gần nhất (dấu vân tay + log ghi tay cục bộ, nếu có);
               tự kiểm bằng --validate. Không gọi được Opus (hoặc --writer manual) -> DỪNG, in hướng dẫn, chạy lại --resume.
  3 c0         (luồng cũ) người soát đọc lời trong episode.json -> script_review.json; trượt -> Opus sửa -> soát lại (tối đa 3 vòng)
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
xem lại. ĐẠT thì tự khoá và chạy tiếp sang dựng, không chờ ai; TRƯỢT thì Opus sửa cảnh tối đa 2 lượt (gioi_han.sua_asset), vẫn trượt là dừng (7).
`--approve-asset` là lệnh cũ, còn chạy được nhưng không cần nữa. Bước 4–5 thay bằng soát luật khuôn v6 trong lúc dựng.
KHUÔN v5 (--khuon v5, Cú Soi Ảnh, docs/KHUON_V5.md, mở cho tập mới 27/12/2026): chỉ một file episode.json; búa mở màn trong 1 giây đầu như mọi khuôn mới.
KHUÔN cu_ga (--khuon cu_ga, docs/KHUON_CU_GA.md): kể chuyện hai nhân vật, đi cùng đường với v6; --chu-ky đổi câu chữ ký cuối bài của tập.
KHUÔN cu_ke (--khuon cu_ke, docs/KHUON_CU_KE.md): một mình cú luật sư kể chuyện của chính cú, cùng bộ dựng với cu_ga, không có câu chữ ký.
KHUÔN the_ke (--khuon the_ke, docs/KHUON_THE_KE.md): thẻ thông tin và ảnh thật, không cú, không búa, cùng luồng với v6. --kenh chọn tên kênh, nhóm và màu ở config/kenh.json.
"""
import argparse
import contextlib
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
import giong_eleven as GE  # noqa: E402  giọng chính, credit của tập
import doi_model as DM  # noqa: E402  bảng model từng bước, tự sang dự phòng (docs/MODEL_DU_PHONG.md)
import doi_chieu_hinh as DCH  # noqa: E402  nhận xét của người chấm có đúng với khung hình không
import doi_chieu  # noqa: E402  Opus tự tra số liệu trong lời (24/12/2026)
import narration as nr  # noqa: E402  lời thuyết minh trước kịch bản (item 37)
import viet_loi as VL  # noqa: E402  đề viết, đề đọc lại, đề soát lời
import chia_cau as CC  # noqa: E402  câu dài -> cụm phụ đề
from bang_so import BS, chan_toc_do, giong_cua, giong_doc, HO_V6, KHUON_CU_GA, KHUON_CU_KE, KHUON_MOI, KHUON_THE_KE, KHUON_V6, bua_dau_v5, ke_chuyen, tran_toc_do  # noqa: E402
import giu_anh  # noqa: E402  lượt sửa không được đổi hình của câu không bị nêu
import hop_cau  # noqa: E402  soát hình có đúng câu không (cu_ke, v6)
import soat_khung  # noqa: E402  soát khung tĩnh trước khi dựng cả bài
import kenh as KE  # noqa: E402
import noi_chinh_thuc as NCT  # noqa: E402  câu nhắc tên sàn, ứng dụng, cơ quan -> ảnh trang chính thức trước
import ngoai_le as NL  # noqa: E402  ngoại lệ thời lượng khai theo tập

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv" / "bin" / "python") if (ROOT / ".venv" / "bin" / "python").exists() else sys.executable
GH, CHAM, MO = BS["gioi_han"], BS["cham"], BS["mo_dau"]  # config/bang_so.json
CAP_MIN, CAP_QC, CAP_AI_IMG = GH["phut"], GH["qc_lan"], GH["anh_ai"]
PASS_SCORE = CHAM["dat"]
RUBRIC = Path(__file__).resolve().parent.parent / "docs" / "RUBRIC_CHECKER.md"
OPUS_TIMEOUT = 1500
BANNED_CARDS = ("kinetic", "question")  # Worker B 19/12/2026 (types.ts, dry_check D8)
CAP_KHUNG = GH["sua_khung"]  # lượt sửa TRƯỚC khi dựng cả bài (khung tĩnh, luật khuôn sau khi có giọng): rẻ, đếm riêng, không ăn vào lượt sửa sau cổng máy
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
        co_cu = self.state_p.exists()
        if resume and co_cu:
            self.s = json.loads(self.state_p.read_text(encoding="utf-8"))
            self.s["runs"] = self.s.get("runs", 0) + 1
        else:
            if co_cu:  # a new full run: keep the old log next to it
                self.state_p.rename(self.mk / f"state.{datetime.now():%Y%m%d-%H%M%S}.json")
            self.s = {"id": ep_id, "started": datetime.now().isoformat(timespec="seconds"), "runs": 1, "done": {},
                      "steps": [], "qc": [], "ai_calls": {"neon": 0, "opus": 0}, "elapsed_sec": 0.0}
        so_p = self.mk / "model_dung.jsonl"  # model thật của từng lượt gọi; --resume ghi nối tiếp, không mất
        if not resume and co_cu and so_p.exists():  # chưa có state = research.py chạy riêng trước đó: giữ sổ để tính cả tiền nghiên cứu
            so_p.rename(self.mk / f"model_dung.{datetime.now():%Y%m%d-%H%M%S}.jsonl")
        self.so = DM.So(so_p)
        self.t_run = time.time()
        self.base_elapsed = float(self.s.get("elapsed_sec", 0.0))
        self.save()

    @property
    def v6(self) -> bool:
        """cả họ v6 (v6, cu_ga, cu_ke, the_ke): cùng file, cùng luồng"""
        return self.s.get("khuon") in HO_V6 or la_v6(self.ep_json)

    @property
    def cu_ga(self) -> bool:
        return (khuon_tap(self.ep_json) or self.s.get("khuon")) == KHUON_CU_GA

    @property
    def cu_ke(self) -> bool:
        return (khuon_tap(self.ep_json) or self.s.get("khuon")) == KHUON_CU_KE

    @property
    def the_ke(self) -> bool:
        """khuôn the_ke: thẻ thông tin, không cú, không búa"""
        return (khuon_tap(self.ep_json) or self.s.get("khuon")) == KHUON_THE_KE

    @property
    def v5(self) -> bool:
        """Cú Soi Ảnh: chỉ một file episode.json, dựng bằng compose_scene.py"""
        return (khuon_tap(self.ep_json) or self.s.get("khuon")) == KHUON_MOI

    def save(self):
        self.s["elapsed_sec"] = round(self.base_elapsed + time.time() - self.t_run, 1) if hasattr(self, "t_run") else 0.0
        self.state_p.write_text(json.dumps(self.s, ensure_ascii=False, indent=1), encoding="utf-8")
        (self.mk / "make_log.json").write_text(json.dumps({"id": self.id, "elapsed_sec": self.s["elapsed_sec"],
                                                           "ai_calls": self.s["ai_calls"], "model_dung": self.so.tong_hop(), "steps": self.s["steps"],
                                                           "qc": self.s["qc"]}, ensure_ascii=False, indent=1), encoding="utf-8")

    def step(self, name: str, sec: float, note: str = ""):
        chi_them(self)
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
    print(ket_luan(r))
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


def bo_kenh(r) -> dict:
    """bộ nhận diện kênh của tập: episode.json "kenh", chưa có file thì --kenh đã ghi ở state, không khai thì mặc định"""
    try:
        ep = json.loads(r.ep_json.read_text(encoding="utf-8-sig")) if r.ep_json.exists() else {}
    except ValueError:
        ep = {}
    ma = (getattr(r, "s", None) or {}).get("kenh")
    return KE.bo({"kenh": ma} if ma else ep)


def ghi_kenh(r) -> bool:
    """khuôn the_ke: máy ghi mã kênh (--kenh) và tên kênh vào episode.json, người viết không phải nhớ. Khuôn khác: không đụng"""
    if khuon_tap(r.ep_json) != KHUON_THE_KE:
        return False
    ep = json.loads(r.ep_json.read_text(encoding="utf-8-sig"))
    ma, b = r.s.get("kenh"), bo_kenh(r)
    moi = {**({"kenh": ma} if ma else {}), "channelName": b["ten"]}
    if all(ep.get(k) == v for k, v in moi.items()):
        return False
    ep.update(moi)
    r.ep_json.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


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
    if r.s.get("khuon") == KHUON_MOI and not (ep.get("khuon") == KHUON_MOI and ep.get("buaDau")):  # khuôn v5 viết mới: máy tự ghi khuôn và búa mở màn
        ep.update(khuon=KHUON_MOI, buaDau=True)
        doi = True
    if doi:
        r.ep_json.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    if C and set(C.get("bua") or {}) - {"ban"}:
        ban = C.pop("bua").get("ban")
        C.update({"bua": {"ban": ban}} if ban else {})
        fc.write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8")
        doi = True
    if C and ep.get("khuon") == "v6" and "nhip_dau" not in C:  # tập viết mới: 10 giây đầu không để hình đứng yên quá 1,5 giây
        C["nhip_dau"] = True
        fc.write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8")
    if C and la_v6(r.ep_json):
        import asset_tap
        if asset_tap.xoay_canh_moi(ep, C):  # cảnh mời trùng khung kết của 3 tập gần nhất: máy đổi dáng hoặc bên
            fc.write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8")
            doi = True
    return doi


def kiem_uoc(est: float | None, dai: tuple = NL.CU.dai) -> list[str]:
    """độ dài ƯỚC của lời, trước khi đọc: ngoài khung thì lỗi, dài hơn mức ưu tiên thì chỉ nhắc"""
    if est is None:
        return []
    est, nen = float(est), NL.LOI["uoc_nen_duoi"]
    if not NL.trong(est, dai):
        return [f"độ dài ước lượng {est:.1f} s ngoài khung {NL.doan_dai(dai)} s"]
    if dai == NL.CU.dai and est > nen:
        return [f"cảnh báo: lời ước {est:.1f} s, sát trần {NL.TRAN} s: giọng thật có thể vượt rồi bị chặn, nên cắt về dưới {nen} s"]
    nhac = NL.nhac_dai(est, dai) or NL.nhac_ngan(est, dai)
    return [f"cảnh báo: lời ước {nhac}"] if nhac else []


def loi_cum(ep: dict) -> list[str]:
    """câu dài đã chia cụm mà cụm còn tràn khung, hoặc câu bị xé sang phần khác; tập không chia cụm (tập cũ) thì chỉ nhắc"""
    co = any(p.get("noi") for s in ep.get("segments", []) for p in s.get("phrases", []))
    return [("" if co else "cảnh báo: ") + e for e in CC.loi_cum(ep)]


def dat_cach_doc(r: "Run") -> None:
    """giọng đã đọc từ sớm: bản gửi giọng của từng câu do máy giữ, khớp bản đọc trong bộ đệm. Người viết cảnh có thêm "ttsEleven" khác cũng bị trả về, không thì phải đọc lại cả bài"""
    s = r.s.get("giong_som") or {}
    if not s.get("dat") or not r.ep_json.exists():
        return
    try:
        ep = json.loads(r.ep_json.read_text(encoding="utf-8-sig"))
    except ValueError:
        return  # --validate báo
    cu = json.dumps(ep, ensure_ascii=False)
    for seg in ep.get("segments", []):
        ph = seg.get("phrases", [])
        for g, vt in CC.gop_cau(ph):
            chia = GE.chia_cach([ph[i].get("text", "") for i in vt], s["cach"][g["text"]]) if g.get("text") in s.get("cach", {}) else None
            for j, i in enumerate(vt):
                if chia and chia[j] != ph[i]["text"]:
                    ph[i]["ttsEleven"] = chia[j]
                else:
                    ph[i].pop("ttsEleven", None)
    if json.dumps(ep, ensure_ascii=False) != cu:
        r.ep_json.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")


def giong_som(r: "Run") -> None:
    """bước 1c: lời vừa khoá là đọc luôn, một lượt. Trước đây giọng đọc sau khi viết cảnh, tìm ảnh: bản đọc hỏng làm mất cả phần tiền đó (27/12/2026).
    Tập đã có file cảnh từ trước khi có bước này thì bỏ qua, đi đường cũ"""
    lk = nr.lock_valid(r.ep_dir)
    s = r.s.get("giong_som") or {}
    if not lk or s.get("sha") == lk["sha"] and s.get("dat"):
        return
    cu = {}
    if r.ep_json.exists():
        with contextlib.suppress(ValueError):
            cu = json.loads(r.ep_json.read_text(encoding="utf-8-sig"))
        if not s and not nr.mismatch(lk["cau"], [p.get("text", "") for q in cu.get("segments", []) for p in q.get("phrases", [])]):
            return
    ep = {"schema": 2, "id": r.id, **{k: cu[k] for k in ("voice",) if cu.get(k)},
          "segments": [{"id": f"s{i}", "phrases": [{"text": c} for c in p["cau"]]} for i, p in enumerate((nr.load(r.ep_dir) or {}).get("parts") or [{"cau": lk["cau"]}])]}
    vao, ra, log = r.mk / "giong_som.episode.json", r.mk / "giong_som.json", r.mk / "giong_som.log"
    vao.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    t0, dau = time.time(), log.stat().st_size if log.exists() else 0
    rc = sh([PY, ROOT / "scripts" / "build_audio.py", vao, "--doc-som", ra], log)
    r.step("1c đọc giọng ngay sau khi khoá lời", time.time() - t0, "đạt" if rc == 0 else f"rc {rc}")
    if rc:
        chu = log.read_bytes()[dau:].decode("utf-8", "replace")
        stop(r, 7, "giọng chưa đọc được bài này; dừng trước khi viết cảnh và tìm ảnh", (chu.rpartition("[STOP]")[2] if "[STOP]" in chu else chu[-600:]).strip()
             + f"\nLỗi ở câu chữ: sửa đúng câu bị nêu ở episodes/{r.id}/narration.md, chạy --resume rồi duyệt lại lời. Bản đọc hỏng: đọc bản mới (tốn credit) bằng "
             + f"{PY} scripts/build_audio.py {vao} --doc-som {ra} --fresh-tts, rồi chạy --resume. Nhật ký: {log}")
    r.s["giong_som"] = {"sha": lk["sha"], "dat": True, "cach": json.loads(ra.read_text(encoding="utf-8")).get("cach") or {}}
    r.save()


def dat_cum(r: "Run") -> list[str]:
    """tập có cảnh làm từ 26/12/2026: máy đánh dấu cụm nối tiếp ("noi") theo lời đã khoá -> lỗi chia cụm còn lại. Tập dựng từ trước: không đụng"""
    lk = nr.lock_valid(r.ep_dir)
    if not lk or not r.s.get("chia_cum") or not r.ep_json.exists():
        return []
    try:
        ep = json.loads(r.ep_json.read_text(encoding="utf-8-sig"))
    except ValueError:
        return []  # --validate báo
    if CC.danh_dau(ep, lk["cau"]):
        r.ep_json.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    return CC.loi_cum(ep)


def validate_v6(ep_path: Path) -> list[str]:
    """khuôn v6: episode.json chỉ giữ lời, canh.json giữ cảnh; soát bằng mốc giọng ước lượng"""
    import anti_repeat
    import asset_tap
    import canh_man_hinh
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
        errs.append("tập ghi búa ở cuối: đúng một câu phải có \"goBua\": true")
    errs += loi_cum(ep)
    if not khuon6.tim_canh(ep_path).exists():
        errs.append("thiếu canh.json (file cảnh của khuôn v6)")
    else:
        try:
            C = json.loads(khuon6.tim_canh(ep_path).read_text(encoding="utf-8"))
            k6, mix = khuon6.ghep(ep, C, khuon6._caps_gia(ep, C), dang_ao=C.get("dang_moi"))  # dáng sắp vẽ ở bước asset: coi như có
            errs += [("cảnh báo: " if x.startswith("(nhắc)") or x.startswith("video ") else "") + x for x in khuon6.soat(k6, mix)]
            errs += [f"số trên màn hình chưa khai ở validNumbers: {x}" for x in khuon6.so_la(ep, k6)]
            if any(ph.get("noi") for seg in ep.get("segments", []) for ph in seg.get("phrases", [])):  # câu dài chia cụm: một cụm thường chưa đủ 2,5 giây cho một ảnh
                errs += [f"ảnh {a} chỉ hiện khoảng {s} giây, cần hơn {BS['anh']['hien_toi_thieu_giay']}: cho cảnh có ảnh kéo qua cả dòng kế, vd \"cau\": [7, 8]"
                         for a, s in khuon6.anh_ngan(khuon6.ban_do(ep, k6, mix), them=0.2)[0].items()]
            r = anti_repeat.check(asset_tap.van_tay(ep, k6, mix))
            errs += [f"chống lặp: {anti_repeat.mo_ta(k, r['rules'][k])}" for k in r["fails"] if k != "R2_bgm"]  # nhạc: bước asset tự chọn bài khác
            caps, that = asset_tap._caps(ep, C)  # đã đọc giọng thì so tiêu đề theo mốc từng từ của giọng thật
            moi = int(C.get("ne_chu") or 0) > 2 or ke_chuyen(ep) and C.get("doi") == 2 and not (ep_path.parent / "asset.lock.json").exists() or ep["khuon"] == KHUON_THE_KE
            errs += [("" if moi else "cảnh báo: ") + x for x in khuon6.loi_lo_dap_an(khuon6.ghep(ep, C, caps, dang_ao=C.get("dang_moi"))[0] if that else k6)]
            errs += canh_man_hinh.loi_doi(C, (ep_path.parent / "asset.lock.json").exists()) if ke_chuyen(ep) else []
            errs += asset_tap.nhac_hinh_that(ep, C) + asset_tap.loi_khai_anh(C) + asset_tap.loi_cat_chu(C) + khuon6.loi_trang_trong_the(C) + asset_tap.loi_hinh_buoc(ep, C) + ([] if ke_chuyen(ep) or ep["khuon"] == KHUON_THE_KE else khuon6.dang_an(C)) + asset_tap.loi_chi_dinh_nhac(ep, C)
            B = asset_tap.lap(ep, C)
            if not (ep_path.parent / "asset.lock.json").exists():
                errs += asset_tap.anh_lap(B)
            dung = {a for c in B["cau"] for a in c["anh"]}
            errs += [f"ảnh {a} dùng trong thẻ nhưng chưa khai ở \"anh\"" for a in sorted(dung - set(C.get("anh", {}))) if not (ROOT / "remotion-app" / "public" / a).exists()]
        except khuon6.LoiCanh as e:
            errs.append(f"canh.json: {e}")
        except khuon6.LoiCongCu as e:  # người viết không chữa được: chỉ báo, lúc dựng máy đo lại
            errs.append(f"cảnh báo: {e}")
    ky = nr.co_dinh_cuoi(nr.load(ep_path.parent) or {})
    if ky and ep.get("khuon") != KHUON_CU_GA:
        errs.append(f"lời của tập viết cho khuôn {KHUON_CU_GA} (có câu chữ ký) nhưng episode.json khai \"khuon\": {ep.get('khuon')!r}")
    lk = nr.load_lock(ep_path.parent)
    if lk:
        mm = nr.mismatch(lk.get("cau") or [], lines)
        if mm:
            errs.append(mm)
    lint = lint_script("\n".join(CC.cau_tron(ep)), kh=kh, ep=ep)
    errs += ["cảnh báo: script_lint — " + x for x in lint.get("issues", []) if not x.startswith(("Qua ngan", "Qua dai", "(nhac)"))]
    est = lint.get("estimated_duration_sec")
    errs += kiem_uoc(est, kh.dai)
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
    errs += loi_cum(ep)
    lint = lint_script("\n".join(CC.cau_tron(ep)), ep=ep)
    est = lint.get("estimated_duration_sec")
    errs += [f"cảnh báo: script_lint — {x}" for x in lint.get("issues", []) if not x.startswith(("Qua ngan", "Qua dai", "(nhac)"))]
    try:  # cụm hay nghe ra văn máy: chỉ nhắc
        from ai_style import scan as style_scan
        errs += [f"cảnh báo: văn phong AI câu {h['cau']}: «{h['match']}» — {h['why']}" for h in style_scan(lines)]
    except Exception as e:  # noqa: BLE001
        errs.append(f"cảnh báo: ai_style lỗi {type(e).__name__}: {e}")
    errs += kiem_uoc(est)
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
    from pixabay_media import iter_specs
    that = {t for sp, t in iter_specs(ep, with_sentence=True) if (sp.get("webSrc") or {}).get("url") or sp.get("loai") in NCT.THAT}
    errs += [f"ảnh {sp.get('src')}: khai \"loai\": \"{sp['loai']}\" (hình thật) thì phải có \"webSrc\" (url, page, license) hoặc file đã đặt sẵn" for sp in iter_specs(ep)
             if sp.get("loai") in NCT.THAT and not (sp.get("webSrc") or {}).get("url") and not (sp.get("src") and (ROOT / "remotion-app" / "public" / sp["src"]).exists())]
    errs += NCT.nhac_nho(lines, {i for i, t in enumerate(lines, 1) if t in that})
    n_ai = len(ai_images(ep))
    if n_ai > CAP_AI_IMG:
        errs.append(f"{n_ai} ảnh AI > trần {CAP_AI_IMG}/tập — thay bằng thẻ dữ liệu / ảnh kho / Pixabay")
    return errs


# ---------------------------------------------------------------- machine lint before C0 (spec_A2 việc 3)

def lint_words(ep: dict, lines: list[str], lint: dict) -> list[str]:
    """words the voice cannot say (config/tts_lexicon.json 'avoid' = error, 'fallback' = warning; config/vieneu_hard_words.json). Both lists were
    measured on the VieNeu voice: they block only an episode read by it, and only warn for the main voice"""
    from vi_text import lexicon_hits, load_lexicon, loi_asr_alias, loi_doc_ai
    errs = loi_doc_ai(ep) + loi_asr_alias(ep) + ([] if giong_cua(ep) == "vieneu" else [f"cảnh báo: câu {n}: {e['word']} hay bị {giong_doc('eleven')['ten']} đọc sai; máy có cách viết đỡ sai hơn nhưng vẫn hay trượt, muốn chắc thì đổi lời trước khi khoá: {' / '.join(e.get('use_instead') or [])}"
             for n, t in enumerate(lines, 1) for e in load_lexicon() if e["when"] == "eleven" and re.search(e["match"], t, re.IGNORECASE)])
    vieneu = giong_cua(ep) == "vieneu"
    dau = "" if vieneu else "cảnh báo: "
    if giong_cua(ep) != DM.chinh("giong").khoa:
        errs.append(f"cảnh báo: episode.json khai \"voice\": {ep['voice']!r} nên tập đọc bằng giọng dự phòng; giọng chính là {giong_doc('eleven')['ten']} (docs/GIONG_DOC.md)")
    for i, t in enumerate(lines):
        for e in lexicon_hits(t):
            if e["when"] == "avoid":
                errs.append(f"{dau}câu {i + 1}: giọng không đọc được «{e['word']}» (config/tts_lexicon.json) — đổi lời: {' / '.join(e.get('use_instead') or [])}")
            else:
                errs.append(f"cảnh báo: câu {i + 1}: «{e['word']}» hay bị đọc sai — nên dùng {' / '.join(e.get('use_instead') or [])}"
                            f" (nếu giữ, giọng tự đọc lại bằng cách viết «{e.get('tts')}»)")
    for h in lint.get("vieneu_hard_words", []):
        errs.append(f"{dau}từ VieNeu hay đọc sai «{h['word']}» (docs/GIONG_DOC.md mục 7) — dùng: {' / '.join(h.get('use_instead') or [])}")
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
        except (khuon6.LoiCanh, khuon6.LoiCongCu):
            canh = []  # validate_v6 đã báo lỗi ghép cảnh
        errs += [f"số trên màn «{s}» (cảnh {c['id']}): «{d}» không có trong research.json — dùng số có nguồn, hoặc khai \"viDu\": true cho cảnh minh hoạ"
                 for c in canh if not c.get("viDu") for s in khuon_cu_ga.chu_canh(c) for d in _digits(s) if len(d) > 1 and d not in src_digits]
    if ep.get("khuon") == KHUON_THE_KE and (ep_dir / "canh.json").exists():
        import khuon6
        import khuon_the_ke
        C = json.loads((ep_dir / "canh.json").read_text(encoding="utf-8"))
        try:
            canh = khuon6.ghep(ep, C, khuon6._caps_gia(ep, C))[0]["canh"]
        except (khuon6.LoiCanh, khuon6.LoiCongCu):
            canh = []  # validate_v6 đã báo lỗi ghép cảnh
        errs += [f"số trên màn «{s}» (cảnh {c['id']}): «{d}» không có trong research.json — dùng số có nguồn, hoặc khai \"viDu\": true cho cảnh minh hoạ (máy tự in nhãn VÍ DỤ)"
                 for c in canh if not c.get("viDu") for s in khuon_the_ke.chu_canh(c) for d in _digits(s) if len(d) > 1 and d not in src_digits]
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
                    if spec and spec.get("loai") not in NCT.THAT and not spec.get("pixabay") and not (spec.get("webSrc") or {}).get("url") and spec.get("src") \
                            and not (pub / spec["src"]).exists():
                        out.append(spec["src"])
    return out


def script_sha(ep_path: Path) -> str:
    from script_review import load_episode, script_sha as sha
    return sha(load_episode(ep_path)[0])


# ---------------------------------------------------------------- Opus writer
DAN_NGUOI = """NGƯỜI TRONG ẢNH THẬT (ảnh kho, ảnh và đoạn phim quay trang): được có bàn tay, được có người không rõ mặt (nhìn từ sau lưng, cắt trên vai). Thấy rõ mặt người thì máy loại.
Câu nói một việc người ta làm (gõ máy, đóng gói, cầm điện thoại) thì cứ xin ảnh có tay đang làm việc đó; từ khoá ghi rõ góc chụp: "hands typing laptop", "hands packing box", "person from behind".
Ảnh AI vẫn không vẽ người, không vẽ bàn tay: cảnh cần tay thì tìm ảnh thật, đừng khai ảnh AI. Không ghi "người", "bàn tay" vào mục điều cấm của ảnh: máy tự cấm rõ mặt."""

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
- KHÔNG ghi voiceTempo, pauseAfter, pause (máy tự chỉnh nhịp).
- Mỗi phần (segment) mở bằng thẻ "header" num "01".."04", tiêu đề trung tính KHÔNG lộ đáp án; trong 1 phần chỉ dựng dần.
- Khái niệm trừu tượng (thuế, phí, tỉ lệ, luật) -> thẻ dữ liệu, không ảnh stock. Ảnh chỉ cho đồ vật cụ thể; mỗi ảnh dùng 1 lần.
  Ảnh phải CHÂN THỰC, RÕ (Sếp chốt 20/12/2026). Câu nhắc tên SÀN, ỨNG DỤNG, CÔNG CỤ, CƠ QUAN: ưu tiên ẢNH MÀN HÌNH hoặc ẢNH TRANG CHÍNH THỨC (màn hình của chính công cụ trước, trang trợ giúp toàn chữ sau) trước
  mọi nguồn khác: khai "webSrc" + "loai": "man_hinh" cho ô đó (máy lấy nó đầu tiên); link lấy ở nguồn trong research.json / BRIEF.md, không bịa link.
  Mỗi tập nên có từ <<hinh_that>> hình thật (ảnh chụp, ảnh màn hình, đoạn phim; ảnh kho không tính). Các ô khác, thứ tự nguồn: kho kênh (lệnh tìm ở dưới) -> "pixabay": "<từ khoá tiếng Anh>"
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
  <<dan_nguoi>>
  Mọi ô ảnh có "aspect", "meaning", "forbid" (chữ tiếng Anh, chữ đọc được, logo thương hiệu, watermark).
- Dáng cú ("pose") của khuôn cũ này khớp nghĩa câu (khuôn v6 KHÔNG dùng 6 dáng curious, pointing, shocked, magnifier, eureka, sign): khẳng định -> pointing (CẤM curious); đối lập gây sốc -> shocked; câu hỏi -> curious; soi số ->
  magnifier; giải pháp -> eureka; kêu gọi bình luận -> sign; cảnh báo -> warning; chốt luật -> gavel; trích luật -> book;
  khuyên làm -> thumbsup; lỗ vốn -> sad; thành công -> celebrate. Không lặp 1 dáng quá 3 câu liền.
- Câu mời cuối: thẻ cta, pose sign; "promptPill" "vào nhóm ở bình luận", "commentSample" 1 câu hỏi mẫu ngắn về trường hợp riêng, đúng chủ đề (không phải "1 · 2"),
  "question" là lời mời; typeAt/heartAt/followAt neo vào chữ trong câu CTA.
""".replace("<<dan_nguoi>>", DAN_NGUOI))

# người làm cảnh không viết lời: chỉ cần luật chia dòng, luật số và cách ghi "ttsText"
LUAT_CANH = """
LỜI: đã viết và khoá trước đó, bạn chỉ chép đúng từng dòng được giao. Câu dài máy đã cắt sẵn thành nhiều dòng để vừa phụ đề; mỗi dòng = 1 phần tử "phrases",
các dòng của cùng một câu phải nằm liền nhau trong cùng một segment. Mỗi dòng là một nhịp hình: thẻ, ảnh, dáng cú đổi theo dòng, nên câu dài hình vẫn đổi giữa câu.
SỐ: tiền ví dụ -> ghi "VÍ DỤ" trên thẻ; tin, luật còn là đề xuất thì trên màn cũng phải ghi là đề xuất.
TỪ GIỌNG HAY ĐỌC SAI (đọc sai thì thêm "ttsText" cho dòng đó, không đổi "text"):
{lexicon}
"""

WRITER_TAIL = NL.dien("""
Tự kiểm: `.venv/bin/python scripts/make_episode.py --validate episodes/<id>/episode.json` — sửa tới khi không còn lỗi (dòng
"cảnh báo:" nên sửa nếu hợp lý). Gõ lệnh đúng nguyên văn, không thêm `cd` hay `VH_MODE=` ở đầu (máy đặt sẵn; thêm vào là bị từ chối). Kiểm này gồm: JSON, ghép cảnh, chống lặp, độ dài, dòng dài quá khung phụ đề, số trên màn phải có
trong research.json. Trả lời cuối cùng: 3 dòng tóm tắt (số câu, ước lượng giây, số ảnh AI).

# BẢNG THẺ CẢNH
{cards}
""")
WRITER_STATIC = WRITER_HEAD + LUAT_CANH + WRITER_TAIL

DAN_GIU_HINH_THAT = (f"Ảnh màn hình hay đoạn phim bị máy nhìn loại thì đọc lý do rồi TRỎ LẠI cho đúng: đổi \"den\" (chữ cần cuộn tới), đổi sang trang khác trong research.json / BRIEF.md, "
                     f"hoặc chuyển nó sang câu khớp nội dung trang hơn. Đừng thay bằng ảnh kho hay bỏ đoạn phim: tập vẫn cần từ {BS['anh']['hinh_that_nen_co']} hình thật, trong đó có một đoạn phim.")

DAN_HINH_THAT = f"""HÌNH THẬT: mỗi tập nên có từ {BS['anh']['hinh_that_nen_co']} hình thật (ảnh chụp thật, ảnh màn hình thật, đoạn phim thật; ảnh kho, logo, ảnh AI không tính).
Câu nhắc tên SÀN, ỨNG DỤNG, CÔNG CỤ, CƠ QUAN: thứ tự nguồn là {NCT.THU_TU}.
ẢNH MÀN HÌNH khai MỘT cách, ở "anh": "loai": "man_hinh" + "web": {{"page": "<link trang công khai>", "license": "trang công khai, trích để minh hoạ, có ghi nguồn", "den": "<chữ có trên trang cần cuộn tới, bỏ trống = đầu trang>"}}.
Máy tự mở trang đó và chụp đúng tỉ lệ "ti_le". Có sẵn link thẳng tới file ảnh thì thêm "url". Link lấy ở nguồn trong research.json / BRIEF.md, không bịa link, không dùng trang phải đăng nhập.
Máy chụp ở khổ điện thoại và tự phóng vào đoạn có chữ "den" khi chữ còn nhỏ, nên chọn "den" đúng đoạn đang nói. Tự khai thì giữ trọn bề ngang ("soi" không quá 1.15 lần, vùng "phong" rộng từ 0.85).
BÀI CHỈ CÁCH LÀM: chọn màn hình cho TỪNG BƯỚC trước, xong mới tính tới ảnh kho. Câu nào bảo bấm gì, vào đâu thì trên hình phải là trang có đúng bước đó. Lượt sửa không được bỏ màn hình của bước nào.
ẢNH KHO YẾU NGHĨA thì đổi hoặc bỏ, không giữ cho đủ số: người xem tắt tiếng phải thấy ngay đó là điều câu đang nói. Mất máy không phải là máy vỡ; dặn người cùng làm không phải là một món đồ trên bàn.
Ảnh màn hình không bao giờ bị thay bằng ảnh kho hay ảnh AI. Mỗi ảnh (mọi loại) chỉ dùng ở MỘT cảnh, cảnh sau cần hình thì khai ảnh khác. Mỗi tập nên có thêm một ĐOẠN PHIM thật (mục đoạn phim trong BẢNG TRA) ở câu nói tới một trang, một công cụ.
{DAN_NGUOI}
{KE.dan_viet()}"""

WRITER_HEAD_V5 = NL.dien("""
# KHUÔN v5 (Cú Soi Ảnh): các dòng dưới đây THẮNG khi khác "Luật file cảnh" ở trên
- `episode.json` khai `"khuon": "v5"`, `"buaDau": true`. Chỉ một file này, không có canh.json. Mẫu: `examples/mau_v5_xep_ke/episode.json`.
- BÚA MỞ MÀN: máy tự đặt nhát búa trong 1 giây đầu (bàn, đế, cú cầm búa có sẵn từ giây 0, gõ xong mới đọc câu 1). Không khai búa ở đâu khác, KHÔNG dùng khung cuối
  "go_bua", không dùng dáng gavel. Thẻ của câu 1 đã đứng sẵn phía trên lúc búa gõ, nên phải hợp chuyện ngay từ khung đầu.
- Khuôn này kể bằng ẢNH LỚN: phần lớn các câu dùng thẻ "hienThi" (một câu một thẻ, mục 5 của tài liệu KHUÔN v5); cú lên thẻ ("cuLam") khoảng 4 lần cả video, mỗi lần một động tác.
- Khung cuối: thẻ "khungCuoi" kiểu "the_nhom" hoặc "binh_luan" ở câu mời, KHÔNG dùng thẻ "cta", không dùng dáng "sign", không cần signTextLines.
- Ảnh trong "hienThi" và "khungCuoi" khai như mọi ô ảnh: "pixabay" / "webSrc" / "src" + "aspect", "subject", "meaning", "forbid"; hình thật thì thêm "loai": "man_hinh" hoặc "anh_chup".
- Khuôn này CHƯA chiếu được đoạn phim và chưa tự chụp trang: ảnh màn hình phải có link thẳng tới file ảnh trong "webSrc".
- Tên nhóm ở thẻ mời lấy ở config/kenh.json; chưa có link thì không ghi link, không bịa.
- Chữ trên thẻ phải to: từ <<chu_nhac>> px trở lên khi xem trên điện thoại, nên viết ngắn. 18 % đáy để trống.
""")

WRITER_HEAD_V6 = """Bạn là NGƯỜI VIẾT file cảnh cho kênh video linh vật "Kiến thức Ecom" (Facebook Reels dọc 9:16, giọng "Quoc Thinh",
linh vật cú luật sư), dùng KHUÔN v6. Bạn CHỈ được sửa file trong `episodes/<id>/` của tập được giao: `episode.json` (lời, tên kênh,
validNumbers, "khuon": "v6") và `canh.json` (cảnh, trò, dáng, ảnh). KHÔNG sửa code, docs, config, assets/kho. KHÔNG đọc code dựng cảnh.
Không bịa số liệu: số trên màn hình phải khớp lời và nguồn trong BRIEF.md / research.json; số minh hoạ -> thẻ ghi "VÍ DỤ".
Đọc 2 ví dụ mẫu trước khi viết: `examples/mau_v6_chup_anh/` và `examples/mau_v6_dong_goi/` (episode.json + canh.json).
Thẻ mở đầu: đọc liền `tem` + `de` + `so` + `donVi` phải ra ĐÚNG ý câu 1 (vd câu 1 nêu hiểu lầm thì mặt trước là hiểu lầm đó, không ghép thành câu nghĩa
ngược kiểu "Phải ở Mỹ mới bán? ĐƯỢC"); câu trả lời chỉ hiện ở mặt sau (`sau`), khi giọng đọc tới. `so` là con số hoặc tối đa 3 chữ.
BÚA MỞ MÀN: máy tự đặt nhát búa ở đầu video (gói trong 1 giây đầu) rồi mới đọc câu 1. KHÔNG khai "goBua" hay "bua", KHÔNG dùng dáng cầm búa ở câu nào. Trong lúc gõ búa, thẻ mở đầu
đã đứng sẵn phía trên: ảnh và dòng `de` phải hợp chuyện ngay từ khung đầu.
Phần cuối cùng của `segments` là phần [cta] của lời.
BỐ CỤC: đầu canh.json khai "bo_cuc": "lon" (khối thẻ to, hạ gần phụ đề) và "ne_chu": 4 (cú né chữ của thẻ, máy quay trang web theo câu, máy tự chọn hướng đổi cảnh nên không khai "huong"). Tập mới nào cũng có hai dòng này.
ẢNH LỚN: 2–5 cảnh dùng thẻ "anh_lon" (ảnh phủ kín phần trên màn hình), chọn câu nói tới một vật hay một trang nhìn thấy được. Hai ảnh chụp đồ vật thì không để liền nhau.
TRANG WEB: ảnh chụp trang chỉ dùng ở thẻ "anh_lon", không đặt trong thẻ khác. Máy tự chụp cao, đưa máy quay tới dòng trùng chữ với câu đang đọc và khoanh dòng đó,
nên một trang ghi nhiều bước thì gộp các câu ấy vào MỘT cảnh ("cau": [7, 8, 9]). Muốn chỉ đích dòng: "nhin": [{"luc": "8:chữ trong lời", "chu": "chữ y như trên trang"}]. Nhãn "chu" đè lên chữ của trang thì máy tự dời hoặc bỏ.
TRÒ: máy đo chữ trên thẻ rồi tự dời, lật, thu nhỏ cú cho khỏi đè chữ; không còn chỗ thì báo lỗi, khi đó đổi trò hoặc đổi lúc.
TIÊU ĐỀ KHÔNG LỘ ĐÁP ÁN: tiêu đề (tên đề mục, tieuDe, bảng chữ) không nói trước điều mà câu sau mới đọc, nhất là ngay sau câu hỏi; ghi chủ đề trung tính hoặc câu hỏi, hoặc cho tiêu đề vào ở đúng cảnh của câu đó. Máy so theo từng từ và chặn.
Câu nói về một trang, một quy định thì ưu tiên ảnh màn hình thật của đúng trang đó (cách khai ở mục HÌNH THẬT bên dưới), không lấy ảnh kho chung chung.
Mỗi tập phải KHÁC 3 tập gần nhất: bộ trò, ảnh, khung kết. Kiểu mở đầu được trùng. Chọn trò và kiểu thẻ HỢP NGHĨA câu, không chép nguyên thứ tự mẫu.
{hinh_that}
ẢNH CẤM XIN (mọi tập, kể cả ảnh AI): bản đồ, quả địa cầu, lá cờ, đường biên giới; lịch hoặc giấy tờ thấy năm; ảnh kho chụp màn hình đầy biểu tượng app, logo mạng xã hội
(ảnh màn hình THẬT của đúng nơi đang nói thì được, khai như mục HÌNH THẬT ở trên).
Muốn nói "nước ngoài" thì dùng vật khác: hộ chiếu, máy bay, cây cầu hay toà nhà nổi tiếng. Muốn nói "trễ hạn" thì dùng đồng hồ, đồng hồ cát.
CHỈ dùng dáng cú và trò có trong BẢNG TRA bên dưới; dáng thấy trong ví dụ mẫu mà bảng không có thì KHÔNG dùng.
6 dáng curious, pointing, shocked, magnifier, eureka, sign đã ẩn: `--validate` chặn, kể cả khi tài liệu khuôn cũ có nhắc.
Mọi chỉ dẫn về thẻ "header" / "cta" / "kinetic" của khuôn cũ thì bỏ qua.""".replace("{hinh_that}", DAN_HINH_THAT)

WRITER_HEAD_CU_GA = """Bạn là NGƯỜI VIẾT file cảnh cho kênh video linh vật "Kiến thức Ecom" (Facebook Reels dọc 9:16, giọng "Quoc Thinh"), dùng KHUÔN
cu_ga: gà là "Bạn", gặp chuyện; cú luật sư là người chốt. Bạn CHỈ được sửa file trong `episodes/<id>/` của tập được giao: `episode.json` (lời, tên kênh,
validNumbers, "khuon": "cu_ga") và `canh.json` (cảnh). KHÔNG sửa code, docs, config, assets/kho. KHÔNG đọc code dựng cảnh.
Không bịa số liệu: số trên màn hình phải khớp lời và nguồn trong BRIEF.md / research.json; số minh hoạ -> cảnh khai "viDu": true.
Đọc ví dụ mẫu trước khi viết: `examples/mau_cu_ga_gio_qua/` (episode.json + canh.json). Chọn cảnh HỢP NGHĨA câu, không chép nguyên thứ tự mẫu.
Cảnh đầu là "bua_mo". Cảnh chữ ký máy tự đặt cho câu cuối, đừng khai. CHỈ dùng dáng, đồ vật, tiếng có trong BẢNG TRA bên dưới.
Đầu canh.json khai "doi": 2. Câu nhắc tới thứ có thật (công cụ, trang web, tài liệu, món hàng) thì cho xem ảnh thật thật to bằng các kiểu cảnh màn hình
(anh_lon, trang_web, chat, lenh, hai_cot, cong_cu) thay cho hình vẽ minh hoạ; ảnh khai ở "anh".
Cần nhân vật phụ hay đồ vật chưa có: khai ở "vai" kèm "ve" (tả cần vẽ gì); máy sẽ dừng để người bổ sung ảnh, nên chỉ khai khi thật cần.
{hinh_that}
TIÊU ĐỀ KHÔNG LỘ ĐÁP ÁN: tiêu đề (tên đề mục, tieuDe, bảng chữ) không nói trước điều mà câu sau mới đọc, nhất là ngay sau câu hỏi; ghi chủ đề trung tính hoặc câu hỏi, hoặc cho tiêu đề vào ở đúng cảnh của câu đó. Máy so theo từng từ và chặn.
KHÔNG dùng kiểu cảnh "rieng": cảnh viết riêng bằng mã do người làm, không phải việc của bạn.
Mỗi tập phải KHÁC 3 tập gần nhất về ảnh và dáng cú. Kiểu mở đầu được trùng.
Mọi chỉ dẫn về thẻ "header" / "cta" / "kinetic" và dáng cú của khuôn cũ, khuôn v6 thì bỏ qua.""".replace("{hinh_that}", DAN_HINH_THAT)

WRITER_HEAD_CU_KE = "\n".join(x for x in WRITER_HEAD_CU_GA.replace("cu_ga: gà là \"Bạn\", gặp chuyện; cú luật sư là người chốt.", "cu_ke: hoạt hình một mình cú luật sư; cú tự gặp chuyện, tự kể, tự chốt.")
                              .replace('"khuon": "cu_ga"', '"khuon": "cu_ke"').replace("`examples/mau_cu_ga_gio_qua/`", "`examples/mau_cu_ke_anh_mien_phi/`, `examples/mau_cu_ke_quay_banh/`").split("\n") if "Cảnh chữ ký" not in x) + """
Cảnh đầu là "bua_mo", cảnh cuối là "moi_nhom". Cú là con cú DUY NHẤT, không có gà. CHỈ dùng dáng, đồ vật, tiếng có trong BẢNG TRA bên dưới.
Cú có mặt ở hầu hết cảnh và đổi cảm xúc theo chuyện. Số và đồ vật nằm trong cảnh, không làm thẻ thông tin.
HÌNH ĐÚNG CÂU (chỉ nói về hình, không phải luật cho lời): người xem tắt tiếng nhìn hình phải đoán đúng câu đang nói gì.
- Câu nói về vật nào thì vật đó có trên hình đúng lúc. Nói về tấm ảnh, món hàng đã hiện thì cho thấy lại ĐÚNG tấm ảnh, món hàng đó (kéo dài cảnh qua các câu, "cau": [1, 2, 3]),
  không thay bằng hộp quà hay đồ kho khác. Câu nói một việc (tải ảnh lên, thêm món vào, tìm ra kết quả) thì thấy trước và sau việc đó.
- Nhãn gọi tên thứ gì ("trang lạ", "kết quả", "ảnh gốc") thì phải thấy thứ đó, không để ô trống. Không có hình thật thì dựng ví dụ và khai "viDu": true.
- Nét mặt và cử chỉ cú theo điều câu nói: tin vui, không tốn tiền, làm được, lời khuyên thì vui hoặc chỉ dẫn; cảnh báo, mất mát mới lo, buồn, giơ tay ngăn.
  Dáng cầm đồ (ví, đồng hồ, máy tính, kính lúp...) chỉ dùng khi câu nói về đúng thứ đó."""

WRITER_HEAD_THE_KE = """Bạn là NGƯỜI VIẾT file cảnh cho video Facebook Reels dọc 9:16 kể bằng THẺ THÔNG TIN và ẢNH THẬT, dùng KHUÔN the_ke. Khuôn này KHÔNG có cú, KHÔNG có linh vật nào,
KHÔNG có búa. Bạn CHỈ được sửa file trong `episodes/<id>/` của tập được giao: `episode.json` (lời, tên kênh, validNumbers, "khuon": "the_ke") và `canh.json` (cảnh, ảnh).
KHÔNG sửa code, docs, config, assets/kho. KHÔNG đọc code dựng cảnh.
Không bịa số liệu: số trên màn hình phải khớp lời và nguồn trong BRIEF.md / research.json; số minh hoạ -> cảnh khai "viDu": true.
Đọc ví dụ mẫu trước khi viết: `examples/mau_the_ke_ten_anh/` (episode.json + canh.json). Chọn cảnh HỢP NGHĨA câu, không chép nguyên thứ tự mẫu.
CẢNH ĐẦU: máy đọc câu 1 ngay từ đầu video, nên khung hình đầu tiên đã phải có hình và chữ của câu 1. Cảnh cuối là "moi_nhom" cho câu mời.
CHỈ dùng kiểu cảnh, hình vẽ, tiếng có trong BẢNG TRA bên dưới. Từ 5 kiểu cảnh trở lên, hai cảnh liền nhau khác kiểu.
ẢNH THẬT: từ nửa số cảnh có ảnh thật hoặc ảnh màn hình thật, đúng thứ câu đang nói. Ảnh khai ở "anh".
KHÔNG BỊA GIAO DIỆN: màn hình của một công cụ, trang web phải là ảnh chụp thật (kiểu "man_hinh"). Chưa chụp được thì dùng thẻ minh hoạ có nhãn, không vẽ thẻ trông như ảnh chụp màn hình thật.
{hinh_that}
KHUÔN NÀY CHƯA CHIẾU ĐƯỢC ĐOẠN PHIM: bỏ qua mọi lời dặn về đoạn phim, chỉ khai ảnh.
TIÊU ĐỀ KHÔNG LỘ ĐÁP ÁN: tiêu đề không nói trước điều mà câu sau mới đọc, nhất là ngay sau câu hỏi; ghi chủ đề trung tính hoặc câu hỏi. Máy so theo từng từ và chặn.
Mỗi tập phải KHÁC 3 tập gần nhất về ảnh và khung kết. Kiểu mở đầu được trùng.
Mọi chỉ dẫn về cú, dáng cú, trò, búa, thẻ "header" / "cta" / "kinetic" của khuôn khác thì bỏ qua.""".replace("{hinh_that}", DAN_HINH_THAT.replace("\n" + KE.dan_viet(), ""))

WRITER_EPISODE = """# TẬP: `{id}` — thư mục `episodes/{id}/`, "id": "{id}", "voiceSession": "{session}".
Đọc trước: `episodes/{id}/BRIEF.md`, `episodes/{id}/research.json`; khi cần: `docs/QUY_TAC_HIEU_UNG.md` (luật hiệu ứng theo nghĩa).
Lịch sử 5 tập gần nhất (KHÔNG lặp chuỗi cảnh, dáng cú, CTA;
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
        out.append("- CẤM (docs/GIONG_DOC.md mục 7): " + "; ".join(f"«{w['word']}» -> {' / '.join(w.get('use') or [])}" for w in ws))
    return "\n".join(out)


def writer_system_file(v6: bool = False, cu_ga: bool = False, cu_ke: bool = False, v5: bool = False, the_ke: bool = False) -> Path:
    """static part of the writer prompt -> --append-system-prompt-file (identical bytes every call: prompt cache)"""
    if the_ke:
        import khuon_the_ke
        txt = WRITER_HEAD_THE_KE + LUAT_CANH.format(lexicon=lexicon_text()) + "\n" + (ROOT / "docs" / "KHUON_THE_KE.md").read_text(encoding="utf-8") + "\n" + khuon_the_ke.bang_kieu()
    elif cu_ke:
        import khuon_cu_ga
        txt = WRITER_HEAD_CU_KE + LUAT_CANH.format(lexicon=lexicon_text()) + "\n" + (ROOT / "docs" / "KHUON_CU_KE.md").read_text(encoding="utf-8") + "\n" + khuon_cu_ga.bang_kieu(KHUON_CU_KE)
    elif cu_ga:
        import khuon_cu_ga
        txt = WRITER_HEAD_CU_GA + LUAT_CANH.format(lexicon=lexicon_text()) + "\n" + (ROOT / "docs" / "KHUON_CU_GA.md").read_text(encoding="utf-8") + "\n" + khuon_cu_ga.bang_kieu()
    elif v6:
        import khuon6
        txt = WRITER_HEAD_V6 + LUAT_CANH.format(lexicon=lexicon_text()) + "\n" + (ROOT / "docs" / "KHUON_V6.md").read_text(encoding="utf-8") + "\n" + khuon6.bang_kieu()
    else:
        cards = (ROOT / "docs" / "BANG_THE_CANH.md").read_text(encoding="utf-8")
        txt = WRITER_STATIC.format(cap_ai=CAP_AI_IMG, lexicon=lexicon_text(), cards=cards)
        txt += (WRITER_HEAD_V5 + "\n" + (ROOT / "docs" / "KHUON_V5.md").read_text(encoding="utf-8")) if v5 else ""
    f = vh_paths.cache_dir() / f"writer_system_{hashlib.sha1(txt.encode()).hexdigest()[:10]}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        f.write_text(txt, encoding="utf-8")
    return f


def episode_text(r: "Run") -> str:
    plan = r.s.get("plan")
    ptxt = ("KẾ HOẠCH SERIES cho tập này (make_batch.py, đã chống lặp — làm đúng): " + json.dumps(plan, ensure_ascii=False)) if plan else ""
    return WRITER_EPISODE.format(id=r.id, session=f"{datetime.now():%Y-%m-%d}-{r.id[:6]}", history=history_text(r.id), plan=ptxt) + \
        (f"\nKÊNH CỦA TẬP: «{bo_kenh(r)['ten']}». Tên kênh, nhóm, link và màu máy tự lấy theo kênh; không ghi tên kênh khác lên hình.\n" if getattr(r, "the_ke", False) else "") + \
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
                "và dùng \"src\" của mục tìm được TRƯỚC Pixabay/ảnh AI, trừ câu nhắc tên sàn, ứng dụng, công cụ, cơ quan: ảnh màn hình hoặc trang chính thức đứng đầu (không dùng ảnh đã dùng 10 tập gần)")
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


def buoc_viet(name: str) -> str:
    """tên lượt viết -> bước trong config/model_buoc.json"""
    return "viet_kich_ban" if name.startswith(("script", "write", "c0_fix")) else "sua_dung"


def call_opus(r: Run, task: str, name: str, model: str | None = None) -> tuple[bool, str]:
    """người làm cảnh (viết file cảnh, fixes after dry check / gates / QC): model chính là Claude Opus 5.6, cwd = repo,
    may only touch episodes/<id>/ (+ run --validate / script_lint / kho ảnh). Static rules + card sheet go in the
    system prompt (same bytes every call -> prompt cache); the episode part + task go in the message. Returns (ok, text).
    Hết hạn mức thì doi_model.chay_buoc chuyển sang model dự phòng của bước (config/model_buoc.json); (False, lý do) = phải dừng.
    Lời thuyết minh KHÔNG đi qua đây: hoi_viet()."""
    if os.environ.get("VH_WRITER") == "manual":
        return False, "người viết là tay (--writer manual / --no-fix)"
    if "sonnet" in (model or "").lower():  # Sếp chốt 20/12/2026: không Sonnet ở bất kỳ khâu nào
        raise ValueError(f"model {model!r} bị cấm, model lấy ở {DM.CFG.name}")
    sysf = writer_system_file(r.v6, r.cu_ga, r.cu_ke, getattr(r, "v5", False), getattr(r, "the_ke", False))
    prompt = episode_text(r) + "\n\n# VIỆC LẦN NÀY\n" + task
    buoc = buoc_viet(name)
    (r.mk / f"opus_{name}.prompt.md").write_text(f"<!-- system: {sysf} · bước {buoc} · effort {CLAUDE_EFFORT} -->\n" + prompt, encoding="utf-8")

    def lam(m):
        if m.cong_cu == "claude":
            return _claude_viet(r, m, prompt, sysf, name)
        return viet_ho(r, m, sysf.read_text(encoding="utf-8"), prompt, name)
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


def _claude_viet(r: Run, m, prompt: str, sysf: Path, name: str) -> dict:
    """1 lượt `claude -p` cho người viết; ném LoiModel khi công cụ báo lỗi"""
    DM._cam_goi()
    allowed = ["Read", "Glob", "Grep", f"Write(episodes/{r.id}/**)", f"Edit(episodes/{r.id}/**)",
               f"Write(/{r.ep_dir}/**)", f"Edit(/{r.ep_dir}/**)",  # "//abs/path": absolute form of the same folder
               "Bash(.venv/bin/python scripts/make_episode.py --validate:*)", "Bash(.venv/bin/python scripts/khuon6.py bang:*)", "Bash(.venv/bin/python scripts/khuon_cu_ga.py bang:*)", "Bash(.venv/bin/python scripts/khuon_the_ke.py bang:*)", "Bash(.venv/bin/python scripts/script_lint.py:*)",
               "Bash(.venv/bin/python scripts/asset_library.py find:*)", "Bash(.venv/bin/python scripts/anti_repeat.py check:*)"]
    denied = ["Read(remotion-app/src/**)", f"Read(/{ROOT}/remotion-app/src/**)", "Read(scripts/compose_scene.py)",
              f"Read(/{ROOT}/scripts/compose_scene.py)", "Grep(remotion-app/src/**)", "WebFetch", "WebSearch", "Task", "Agent"]
    cmd = ["claude", "-p", "--model", m["id"], "--effort", CLAUDE_EFFORT, "--output-format", "json", "--append-system-prompt-file", str(sysf),
           "--exclude-dynamic-system-prompt-sections"]
    cmd += ["--allowedTools", *allowed, "--disallowedTools", *denied]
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
    mau = [ROOT / "examples" / d / f for d in (("mau_cu_ga_gio_qua",) if r.cu_ga else ("mau_cu_ke_anh_mien_phi", "mau_cu_ke_quay_banh") if r.cu_ke else ("mau_the_ke_ten_anh",) if getattr(r, "the_ke", False) else ("mau_v6_dong_goi", "mau_v6_chup_anh") if r.v6 else ("mau_v5_xep_ke",) if getattr(r, "v5", False) else ("mau_khuon_cu",)) for f in ("episode.json", "canh.json")]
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
    (r.mk / f"VIEC_CAN_VIET_{name}.md").write_text(writer_system_file(getattr(r, "v6", False), r.cu_ga, r.cu_ke, getattr(r, "v5", False), getattr(r, "the_ke", False)).read_text(encoding="utf-8") + "\n\n" + episode_text(r)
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
WORD_ERRORS = ("từ VieNeu hay đọc sai", "độ dài ước lượng", nr.MISMATCH_TAG)  # validate()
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


def moc_cau(r) -> list[dict]:
    """mốc giây từng dòng phụ đề của lần dựng gần nhất; chưa có giọng thì rỗng"""
    import active
    f = active.src_dir(r.id) / "k6_props.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))["k6"]["caps"]
    except (OSError, ValueError, KeyError):
        return []


def neu_ten(r, dong: list[str], giay: list = (), cau: list = ()) -> dict | None:
    """câu, ảnh được nêu trong đề sửa -> phạm vi được đổi hình. None = không khoanh được (lỗi chung cả tập, khuôn không có canh.json): không chặn"""
    f = r.ep_dir / "canh.json" if isinstance(getattr(r, "ep_dir", None), Path) else None
    if not getattr(r, "v6", False) or f is None or not f.exists():
        return None
    try:
        neu = giu_anh.bi_neu(dong, json.loads(f.read_text(encoding="utf-8")), moc_cau(r), giay)
    except ValueError:
        return None
    neu["cau"] |= {int(c) for c in cau if str(c).isdigit()}
    return neu if neu["cau"] or neu["hinh"] else None


def writer(r: Run, task: str, name: str, model: str | None = None, neu: dict | None = None):
    """one writer call + one fix pass with the exact --validate errors (same model). After the word lock (C0 QUA) a
    change of spoken words is undone and the run stops (spec_A2 việc 4): Opus's version is kept as episode.proposed.json.
    neu (neu_ten): chỉ câu, ảnh trong đó được đổi hình; câu khác mà đổi thì máy trả lại đúng hình cũ (scripts/giu_anh.py)"""
    f_canh = r.ep_dir / "canh.json" if neu else None
    canh_cu, lan_giu = json.loads(f_canh.read_text(encoding="utf-8")) if neu else None, [0]
    if neu:
        task += "\nCHỈ đổi ảnh, đoạn phim ở các câu bị nêu. Câu khác giữ nguyên ảnh và khai báo ảnh đang có: máy so từng cảnh, đổi thì bị trả lại. Chữ, dáng cú, mốc giờ của cảnh bị nêu thì sửa tự do."
    locked = r.s.get("locked_sha")
    t_start = time.time()
    import khuon6
    bo_cuc, ne = khuon6.dat_bo_cuc(r.ep_json), khuon6.dat_ne_chu(r.ep_json)
    truoc = {e for e in validate(r.ep_json) if not e.startswith("cảnh báo")} if locked else set()  # lỗi có sẵn trước lượt này (tập cũ, luật mới) thì không bắt
    ok, text = call_opus(r, task, name, model)
    if not ok:
        manual_stop(r, task, name, text)
    def giu_hinh() -> list[str]:
        if not neu:
            return []
        try:
            moi, da, con = giu_anh.tra_lai(canh_cu, json.loads(f_canh.read_text(encoding="utf-8")), neu, ep_buoc=lan_giu[0] > 0)
        except (ValueError, KeyError, TypeError):
            return []  # --validate báo file hỏng
        if da:
            f_canh.write_text(json.dumps(moi, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"[MAKE] {name}: câu không bị nêu mà đổi hình, máy trả lại {', '.join(da)}")
            r.s.setdefault("tra_hinh", []).append({"buoc": name, "tra": da})
        lan_giu[0] += bool(con)
        return con

    def hard_errs():
        NL.dong_bo(r.ep_json)
        con = giu_hinh()
        bo_bua_cuoi(r)
        ghi_kenh(r)
        khuon6.dat_bo_cuc(r.ep_json, bo_cuc)
        khuon6.dat_ne_chu(r.ep_json, ne)
        cum = dat_cum(r)
        dat_cach_doc(r)
        return locked_split(r, name, list(dict.fromkeys([*con, *cum, *(e for e in validate(r.ep_json) if not e.startswith("cảnh báo"))])), is_word_error)
    kiem = (f"\n\nSửa xong tự kiểm, gõ đúng nguyên văn, không thêm `cd` hay `VH_MODE=` ở đầu (máy đặt sẵn, thêm vào là bị từ chối): "
            f"`.venv/bin/python scripts/make_episode.py --validate episodes/{r.ep_json.parent.name}/episode.json`. Còn lỗi, kể cả lỗi mới do lượt sửa này, thì sửa tiếp.")
    def mo_rong(loi: list[str]):
        if neu:  # lỗi mới gọi tên ảnh hay cảnh khác (vd trùng ảnh tập trước): phải cho sửa chỗ đó
            neu.update(giu_anh.gop(neu, giu_anh.bi_neu([e for e in loi if "KHÔNG được đổi hình" not in e], json.loads(f_canh.read_text(encoding="utf-8")) if f_canh.exists() else {}, moc_cau(r))))

    errs = hard_errs()
    if errs:  # one more pass with the exact errors (after the lock: layout errors only)
        viec = "File episode.json còn lỗi kiểm tự động, sửa hết:\n- " + "\n- ".join(errs)
        mo_rong(errs)
        ok, vi = call_opus(r, viec + kiem, name + "_fix", model)
        if not ok:
            manual_stop(r, viec, name + "_fix", vi)
        errs = hard_errs()
        if errs and not locked and not any(e.startswith(nr.MISMATCH_TAG) for e in errs):  # sửa lỗi này nảy lỗi khác: thêm đúng một lượt, như sau khi khoá lời
            viec = "File cảnh vẫn còn lỗi kiểm tự động sau lượt sửa, sửa hết, giữ nguyên phần còn lại, KHÔNG đổi lời:\n- " + "\n- ".join(errs)
            ok, vi = call_opus(r, viec + kiem, name + "_fix2", model)
            if not ok:
                manual_stop(r, viec, name + "_fix2", vi)
            errs = hard_errs()
        mm = [e for e in errs if e.startswith(nr.MISMATCH_TAG)]
        if mm and not locked:  # luồng lời: kịch bản lệch lời đã khoá -> chặn, không ai tự sửa lời
            stop(r, 11, f"bước {name}: episode.json lệch lời thuyết minh đã khoá — CHẶN, không tự sửa lời", "\n".join(mm))
        if errs and not locked:
            manual_stop(r, "Sửa các lỗi sau trong episode.json:\n- " + "\n- ".join(errs), name + "_fix")
    if locked:
        enforce_lock(r, name, text, t_start)
        con = [e for e in hard_errs() if e not in truoc]
        if con:  # lượt sửa để lại lỗi mới: trả lại đúng lỗi thêm một lượt, vẫn còn thì dừng, không dựng bằng file hỏng
            t2 = time.time()
            mo_rong(con)
            viec = "File cảnh vẫn còn lỗi kiểm tự động sau lượt sửa, sửa hết, giữ nguyên phần còn lại, KHÔNG đổi lời:\n- " + "\n- ".join(con)
            ok, vi = call_opus(r, viec + kiem, name + "_fix2", model)
            if not ok:
                manual_stop(r, viec, name + "_fix2", vi)
            enforce_lock(r, name + "_fix2", vi, t2)
            con = [e for e in hard_errs() if e not in truoc]
        r.s["loi_canh_con"] = con
        r.save()
        if con:
            stop(r, 7, f"bước {name}: file cảnh vẫn không qua bộ kiểm --validate sau 2 lượt sửa lại", "\n".join(con))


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
        how = (f"Sếp duyệt đổi lời -> sửa khối lời trong episodes/{r.id}/narration.md rồi chạy lại --resume (bước lời: "
               "C0 + đối chiếu lại, Sếp duyệt lại; kịch bản tự cập nhật theo lời khoá mới)." if nr.load(r.ep_dir) is not None else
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


def soat(r: "Run", ten: str, lines: list[str], topic: str, co_tay: set[str], ghi_chu: str = "") -> dict:
    """1 lượt người soát đọc lời (phiên mới, không biết ai viết) -> phiếu. Trả lời hỏng mẫu thì hỏi lại đúng 1 lần"""
    prompt = VL.de_soat(lines, r.ep_dir, topic, datetime.now().strftime("%d/%m/%Y"), ghi_chu)
    for lan in ("", "_lai"):
        res = neon_call(r, ten + lan, prompt, sorted(r.ep_dir.glob("NGUON_GOC*.md")), timeout=900, step="c0")
        rv = VL.phieu(res["parsed"], lines, co_tay)
        if rv:
            break
    else:
        stop(r, 6, f"người soát lời trả lời không đúng mẫu 2 lần ({ten})", "Chạy lại với --resume.")
    m, viet = DM.model(res.get("model") or DM.chinh("soat_loi").khoa), ten_viet(r)
    ghi = "" if m.khoa == DM.chinh("soat_loi").khoa else ", DỰ PHÒNG" + (", phiên mới, soát mù; model này cũng là người viết" if m["ten"] in viet else "")
    return {**rv, "writer": f"{viet} (make_episode.py)", "reviewer": f"người soát: {m['ten']} ({(res.get('meta') or {}).get('model') or m['id']}, make_episode.py{ghi})",
            "date": datetime.now().strftime("%Y-%m-%d"), "neon_file": os.path.relpath(res["stem"] + ".json", ROOT)}


def c0(r: Run) -> dict:
    """tập cũ, chưa có narration.json: soát lời ngay trong episode.json"""
    ep = json.loads(r.ep_json.read_text(encoding="utf-8-sig"))
    review = {"script_sha": script_sha(r.ep_json), **soat(r, "c0", ep_lines(r.ep_json), r.s.get("topic") or ep.get("title") or "(xem lời)", set())}
    (r.ep_dir / "script_review.json").write_text(json.dumps(review, ensure_ascii=False, indent=1), encoding="utf-8")
    return review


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
TIÊU ĐỀ LỘ ĐÁP ÁN (X11, lỗi chặn, hay bị bỏ sót): đi qua TỪNG tiêu đề, tên đề mục, bảng chữ to, ghi vào "tieu_de": hiện ở giây nào, lúc đó lời đang đọc câu gì, và lời đọc tới đúng điều đó ở giây nào
(tra bản chép lời từng từ hoặc nghe lại). Tiêu đề hiện khi lời còn đang hỏi hay đang nói ý trước, mà câu SAU mới đọc tới điều nó nói, là lộ đáp án: "lo": true và ghi X11 vào "loi_chan".
Ví dụ: lời còn đang kể khách trả lại món hàng mà bảng chữ đã ghi "Đổi hộp cứng hơn" là lộ. Tiêu đề nêu chủ đề chung, là câu hỏi, hoặc nói đúng điều của câu đang đọc thì không lộ. Chữ chủ đề có sẵn ở cảnh búa mở màn không tính.
Soi kỹ: mọi con số trên màn hình phải đúng và có nguồn trong BRIEF; ảnh thấy rõ mặt người (bàn tay, người nhìn từ sau lưng hay cắt trên vai thì được, riêng ảnh AI không được có tay), chữ tiếng Anh trong ảnh; chữ bị cắt/tràn; khung gần trống
hoặc ô chờ trống; hình lạc ý câu; nền tối phủ rộng. MỌI nhận xét về hình, khen cũng như chê, phải kèm "giay" và chỉ tả
thứ THẬT SỰ thấy trên khung ở đúng giây đó (tên vật, chữ, số đúng như trên màn): máy sẽ cắt khung ở giây ấy cho người khác đối chiếu, tả sai nhiều thì
phiếu bị bỏ. Không chắc thì mở lại video ở giây đó rồi mới ghi. Chấm thêm 3 mục phụ (thang 10): nhận ra kênh (khung, màu,
linh vật nhất quán), không lặp (không rập khuôn tập trước / trong tập; trùng kiểu mở đầu với tập trước thì KHÔNG trừ điểm), âm thanh & chuyển động.

Phần 9, 10, 11 (mở đầu 3 giây, nhịp giữa bài, lời mời): chấm ĐÚNG theo mốc điểm trong rubric, bắt đầu từ mốc giữa rồi cộng trừ. Mỗi phần phải
có bằng chứng: giây nào, trên màn hình và trong lời có gì. Điểm tối đa chỉ khi bằng chứng khớp mốc cao nhất; không nêu được bằng chứng thì
không được cho quá nửa số điểm. Tổng điểm do máy cộng từ các phần.
Phần 9 về lời chỉ xét hai câu đầu có chạm việc của người xem rồi cho thấy có cách hoặc họ được gì không. KHÔNG trừ điểm vì mở bằng câu hỏi hay "Khoan", lời mời nhẹ, câu dài hay ngắn, số câu, thứ tự ý ở cuối bài;
câu dài hiện thành nhiều cụm phụ đề nối nhau là đúng thiết kế.

Trả về JSON:
{{"ket_luan": "ĐẠT" | "TRƯỢT", "diem": <0-100>, "loi_chan": [{{"ma": "X?", "giay": <s>, "mo_ta": "...", "phan": "hinh|am_thanh|loi"}}],
 "diem_phan": {{{{PHAN}}}},
 "bang_chung": {{"9": [{{"giay": <0–3>, "thay": "hình và lời lúc đó"}}, …], "10": [{{"giay": <s>, "thay": "..."}}, …], "11": [{{"giay": <s>, "thay": "..."}}]}},
 "sua_mo_dau": {{"phan": "hinh|loi", "de_xuat": "<phần 9 dưới MOC_MO điểm thì ghi cách sửa cụ thể, không thì để trống>"}},
 "muc_phu": {{"nhan_ra_kenh": <0-10>, "khong_lap": <0-10>, "am_thanh_chuyen_dong": <0-10>}},
 "tieu_de": [{{"giay": <s hiện>, "chu": "...", "dang_doc": "câu đang đọc lúc đó", "doc_toi": <s lời đọc tới điều đó, hoặc null>, "lo": true|false}}],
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


def chan_tieu_de_lo(v: dict) -> dict:
    """người chấm ghi một tiêu đề là lộ đáp án mà quên đưa vào lỗi chặn: máy đưa vào giúp, vì rubric xếp nó là X11"""
    chan = v.get("loi_chan") if isinstance(v.get("loi_chan"), list) else []
    for t in v.get("tieu_de") if isinstance(v.get("tieu_de"), list) else []:
        if isinstance(t, dict) and t.get("lo") is True and _la_so(t.get("giay")) and not any(str(x.get("ma")) == "X11" and _la_so(x.get("giay")) and abs(x["giay"] - t["giay"]) <= 3 for x in chan):
            chan = [*chan, {"ma": "X11", "giay": t["giay"], "mo_ta": f"tiêu đề «{t.get('chu')}» lộ đáp án khi lời đang đọc «{t.get('dang_doc')}»", "phan": "hinh"}]
    return {**v, "loi_chan": chan} if chan else v


def qc_pass(v: dict, gates_ok: bool) -> bool:
    m = v.get("muc_phu") or {}
    return (gates_ok and not k5_thieu(v) and diem_mo_dau(v) >= CHAM["mo_dau_toi_thieu"] and (v.get("diem") or 0) >= PASS_SCORE and not v.get("loi_chan") and not v.get("loi_so_lieu_ban_quyen")
            and m.get("nhan_ra_kenh", 10) >= 8 and m.get("khong_lap", 10) >= 7 and m.get("am_thanh_chuyen_dong", 10) >= 7)


def de_cham(r, extra: str) -> str:
    """đề chấm của tập; khuôn không linh vật thì đổi đúng tên kênh và bỏ chữ linh vật, phần còn lại giữ nguyên"""
    t = K5_PROMPT
    if khuon_tap(r.ep_json) == KHUON_THE_KE:
        t = t.replace("video linh vật 9:16 tiếng Việt của kênh \"Kiến thức Ecom\"", f"video 9:16 tiếng Việt của kênh \"{bo_kenh(r)['ten']}\"").replace("linh vật nhất quán", "kiểu thẻ nhất quán")
    return t.format(id=r.id, extra=extra)


def ghi_chu_bua(r: Run) -> str:
    """dặn người chấm: tập có búa mở màn thì khoảng đầu chưa có lời, chưa có phụ đề là đúng khuôn"""
    import khuon6
    if khuon_tap(r.ep_json) == KHUON_MOI:
        if not bua_dau_v5(json.loads(r.ep_json.read_text(encoding="utf-8-sig"))):
            return ""
    elif not la_v6(r.ep_json):
        return ""
    if khuon_tap(r.ep_json) == KHUON_THE_KE:
        return ("\nĐây là khuôn the_ke (mục \"Khuôn the_ke\" của rubric): thẻ thông tin và ảnh thật, KHÔNG có cú, KHÔNG có linh vật, KHÔNG có búa, lời đọc ngay từ đầu. Thiếu các thứ đó là ĐÚNG KHUÔN, "
                "không trừ điểm; thấy cú hay búa thì ghi là lỗi. Mục phụ \"nhận ra kênh\" xét khung, màu, kiểu thẻ, tên kênh.\n"
                + (f"Nhãn «{n['chu']}» đứng yên phía trên thẻ, trong 14 % đầu khung, là ĐÚNG KHUÔN của kênh này; chữ khác ở vùng đó vẫn là lỗi.\n" if (n := bo_kenh(r).get("nhan")) else ""))
    fc = khuon6.tim_canh(r.ep_json)
    if khuon6.bua_cuoi(json.loads(r.ep_json.read_text(encoding="utf-8-sig")), json.loads(fc.read_text(encoding="utf-8")) if fc.exists() else None):
        return "\nTập này gõ búa ở câu tóm ý, trước câu gợi và lời mời: đúng khuôn của tập, không trừ điểm vì vị trí búa.\n"
    return (f"\nTập này MỞ MÀN bằng một nhát búa: cú giơ búa, gõ đúng 1 phát, bàn rút đi rồi mới đọc câu 1 (khoảng giây {khuon6.BD['cau_1']}, tối đa {khuon6.BD['cau_1_toi_da']}). Trong khoảng đó chưa có lời và "
            "chưa có phụ đề là ĐÚNG KHUÔN, không trừ điểm. Phần 9 chấm theo dòng \"Búa mở màn\" ở mục B1 của rubric. "
            + ("Đây là khuôn cu_ga (mục \"Khuôn cu_ga\" của rubric): cuối bài cú cốc đầu gà đúng chữ cuối, đó là cảnh chữ ký cố định của khuôn, KHÔNG phải nhát búa thứ hai.\n" if khuon_tap(r.ep_json) == KHUON_CU_GA
               else "Cuối bài KHÔNG có búa; thấy búa lần thứ hai thì ghi là lỗi.\n")
            + ("Đây là khuôn cu_ke (mục \"Khuôn cu_ke\" của rubric): cú luật sư tự kể chuyện của cú, xưng \"mình\", có mặt ở hầu hết cảnh, không có thẻ đề mục.\n" if khuon_tap(r.ep_json) == KHUON_CU_KE else ""))


def ghi_chu_toc_do(r: Run) -> str:
    """dặn người chấm trần tốc độ đọc của đúng giọng tập đang dùng"""
    f = r.out / "_work" / "voice_report.json"
    g = ((json.loads(f.read_text(encoding="utf-8")).get("summary") or {}).get("giong") or {}) if f.exists() else {}
    khoa = g.get("khoa") or giong_cua(json.loads(r.ep_json.read_text(encoding="utf-8-sig")) if r.ep_json.exists() else None)
    if not chan_toc_do(khoa):
        return f"\nGiọng tập này: {g.get('ten') or giong_doc(khoa)['ten']}. Không trừ điểm vì tốc độ đọc của câu nào.\n"
    return f"\nGiọng tập này: {g.get('ten') or giong_doc(khoa)['ten']}, trần tốc độ một câu là {tran_toc_do(khoa):g} tiếng/giây. Không trừ điểm câu nào dưới trần đó.\n"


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
    extra += ghi_chu_bua(r) + ghi_chu_toc_do(r)
    vr = r.out / "_work" / "voice_report.json"
    if vr.exists() and GE.la_giong_chinh(json.loads(vr.read_text(encoding="utf-8"))):  # người chấm này không nghe được, chỉ đọc bản chép
        dan += "Bản chép lời trong TIENG.md là máy nghe, hay chép lệch chữ. KHÔNG ghi lỗi (X2) hay trừ điểm giọng chỉ vì bản chép khác lời.\n"
    giu = [f for f in files if f.exists() and f.name not in ("FINAL.mp4", "episode.json", "BANG_HIEU_UNG.md")]
    return de_cham(r, extra + them) + dan, [*giu, d / "episode.json", *khung]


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
    extra += ghi_chu_bua(r) + ghi_chu_toc_do(r)
    if r.s["qc"] and r.s["qc"][-1].get("bo"):
        extra += ("\nPhiếu chấm trước của ĐÚNG video này đã bị bỏ vì tả nhiều thứ không có trên khung hình. Chấm lại từ đầu, "
                  "mở từng giây ra xem rồi mới tả.\n")
    prev = next((q for q in reversed(r.s["qc"]) if not q.get("bo")), None)
    if n > 1 and prev:
        extra += (f"\nĐây là LẦN CHẤM {n}. Lần trước {prev.get('diem')} điểm với các lỗi dưới đây; người làm đã sửa. Soi KỸ các giây đó "
                  f"(± 2 s) xem đã hết lỗi chưa, rồi chấm lại toàn video:\n" +
                  "\n".join(f"  - {x.get('giay')}s: {x.get('loi') or x.get('mo_ta')}" for x in prev.get("issues", [])) + "\n")
    mu = lambda them="": lambda: goi_cham_mu(r, n, mp4, files, them)  # noqa: E731
    res = neon_call(r, f"k5_r{n}", de_cham(r, extra), [f for f in files if f.exists()], timeout=BS["gioi_han"]["cho_cham_giay"], step="qc", mu=mu())
    v, sec = res["parsed"] or {}, res["seconds"]
    thieu = k5_thieu(v)
    if thieu + DCH.thieu_giay(v):  # phiếu chấm thiếu điểm phần, bằng chứng hoặc giây của nhận xét về hình: hỏi lại đúng 1 lần
        nhac = "\nPhiếu vừa rồi THIẾU: " + "; ".join(thieu + DCH.thieu_giay(v)) + ". Chấm lại, trả đủ JSON.\n"
        res = neon_call(r, f"k5_r{n}_lai", de_cham(r, extra + nhac), [f for f in files if f.exists()], timeout=BS["gioi_han"]["cho_cham_giay"], step="qc", mu=mu(nhac))
        v, sec = res["parsed"] or v, sec + res["seconds"]
        thieu = k5_thieu(v)
    if all(_la_so((v.get("diem_phan") or {}).get(k)) for k in CHAM["phan"]):  # tổng do máy cộng, không lấy số người chấm tự cộng
        v["diem_nguoi_cham_ghi"], v["diem"] = v.get("diem"), round(sum(min(m, max(0, v["diem_phan"][k])) for k, m in CHAM["phan"].items()), 1)
    v = chan_tieu_de_lo(v)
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
             f"{why}\nBản tốt nhất vẫn nằm trong báo cáo. Sếp đồng ý đổi: sửa 2 câu đầu trong episodes/{r.id}/narration.md rồi chạy --resume, duyệt lời lại.")


def cham(r: Run, n: int, mp4: Path, gates_ok: bool, tran: int) -> tuple[int, dict]:
    """chấm lần n; phiếu bị bỏ vì tả sai quá nhiều thì chấm lại ngay đúng video đó, mỗi lần đều tính vào trần -> (số lần đã chấm, phiếu dùng được)"""
    from concurrent.futures import ThreadPoolExecutor
    hop = None
    if getattr(r, "v6", False) and not getattr(r, "no_fix", False) and khuon_tap(r.ep_json) in hop_cau.KHUON and (caps := moc_cau(r)):  # soát hình đúng câu trên chính video này, chạy cùng lúc với người chấm
        may = ThreadPoolExecutor(1)
        hop = may.submit(hop_cau.soat_video, r.ep_json, mp4, r.out, caps, n, r.so)
        may.shutdown(wait=False)
    while True:
        t0 = time.time()
        q = qc(r, n, mp4, gates_ok, tran)
        if hop and not q.get("bo"):
            q["hop"] = hop.result()
            r.save()
            print(f"[MAKE] soát hình đúng câu trên video lần {n}: " + (q["hop"]["hong"] and f"chưa soát được ({q['hop']['hong'][:120]})" or f"{len(q['hop']['lac'])}/{q['hop']['so_cau']} câu lạc"))
        r.step(f"7 QC K5 lần {n}", time.time() - t0, f"{q['diem']} điểm, {'BỎ PHIẾU: ' + q['bo'] if q.get('bo') else 'ĐẠT' if q['pass'] else 'chưa đạt'}")
        if not q.get("bo"):
            return n, q
        print(f"[MAKE] lần chấm {n} {q['bo']} -> bỏ phiếu, chấm lại (lần {n + 1}/{tran}, tính vào số lần chấm)")
        r.cap_time()
        n += 1


# ---------------------------------------------------------------- build steps
QUA_DAI = f"video ngoài khung độ dài ({NL.doan_dai()} s): lời đã khoá quá dài, phải cắt bớt hoặc tách tập rồi duyệt lại lời"
DUNG_BUILD = {4: "bước 8 (Kiểm ảnh): hết máy nhìn ảnh, chưa chấm xong ảnh; đợi hạn mức rồi chạy lại với --resume",
              11: "máy đo chữ trên thẻ (trình duyệt) hỏng hoặc quá giờ, không phải lỗi file cảnh nên không giao người viết sửa; chạy lại với --resume, vẫn lỗi thì báo người giữ máy",
              9: "bước 11 hoặc 12 (Giọng, Nghe lại giọng) dừng: công cụ lỗi, hoặc bản đọc hỏng (không có tiếng, thiếu cả câu, không căn được thời gian, có câu quá trần tốc độ); lý do ở dòng [STOP] cuối build.log, báo Sếp"}


def build(r: Run, mode: str) -> int:
    log = r.mk / "build.log"
    env = dict(os.environ)
    args = [PY, ROOT / "scripts" / "build_episode.py", r.ep_json]
    args += ["--stills"] if mode == "stills" else [] if r.v6 else ["--skip-tts"]  # v6: giọng đọc sau bước asset, câu đã đọc lấy từ bộ đệm
    args += ["--soat-khung"] if mode == "render" and r.v6 and not r.no_fix and r.s.get("khung_fixes", 0) < CAP_KHUNG else []  # hết lượt sửa thì dựng luôn để còn có bản xem
    args += ["--hop-cau"] if mode == "render" and r.v6 and not r.no_fix and khuon_tap(r.ep_json) in hop_cau.KHUON and r.s.get("hop_fixes", 0) < GH["sua_hop_cau"] and hop_cau.con_luot(r.out) else []
    rc = sh(args, log, env)
    tj = r.out / "_work" / "timing.json"
    if tj.exists():
        for row in json.loads(tj.read_text(encoding="utf-8"))["stages"]:
            r.s["steps"].append({"step": f"   · {mode}: {row['stage']}", "sec": row["sec"], "note": row.get("note", "")})
        r.save()
    return rc


def muc_keo(q: dict) -> str:
    """các phần mất điểm nhiều nhất của một phiếu chấm, tên phần lấy ở rubric"""
    ten = dict(re.findall(r"^\| (\d+)\. ([^|]+?) \|", RUBRIC.read_text(encoding="utf-8"), re.M))
    p = q.get("diem_phan") or {}
    mat = sorted(((m - p[k], k, m) for k, m in CHAM["phan"].items() if _la_so(p.get(k)) and p[k] < m), key=lambda x: (-x[0], int(x[1])))
    return "; ".join(f"phần {k}{f' ({ten[k]})' if k in ten else ''} {p[k]:g}/{m}, mất {d:g}" for d, k, m in mat[:4])


def khong_tang(r) -> str:
    """lượt sửa vừa rồi không làm tăng điểm -> lý do dừng sớm, "" = cứ chạy tiếp. Phiếu bị bỏ không tính"""
    qs = [q for q in r.s.get("qc", []) if not q.get("bo")]
    if len(qs) < 2 or qs[-1]["pass"]:
        return ""
    truoc, nay = max(q.get("diem") or 0 for q in qs[:-1]), qs[-1].get("diem") or 0
    return "" if nay > truoc else f"dừng sớm: lượt sửa sau lần chấm {qs[-2]['round']} không tăng điểm ({truoc:g} → {nay:g}). Mục kéo điểm: {muc_keo(qs[-1]) or 'người chấm không ghi điểm từng phần'}"


def ban_tot_nhat(r) -> dict | None:
    return max(r.s.get("qc", []), key=lambda q: (not q.get("bo"), bool(q.get("pass")), q.get("gates_ok", False), q.get("diem") or 0), default=None)


def dat_ten_ban(r) -> Path | None:
    """tên file nói thẳng đạt hay chưa (27/12/2026, từng lấy nhầm bản chưa đủ điểm): chỉ bản chấm ĐẠT mang tên <id>-FINAL.mp4, bản khác là
    <id>-CHUA-DAT-<điểm>.mp4 hoặc <id>-CHUA-CHAM.mp4. Bản của lượt trước cất vào _work/, không xoá. -> file để xem ở outputs/<id>/ (None = chưa có)"""
    best, final, work = ban_tot_nhat(r), r.out / f"{r.id}-FINAL.mp4", r.out / "_work"
    if best is None and not r.s.get("final_moi"):
        return final if final.exists() else None  # FINAL của lần làm trước, lượt này chưa dựng gì: không đụng
    if not (best is None or best.get("gates_ok")) or thu_nghiem(r):
        return None
    ten = final if best and best["pass"] else r.out / (f"{r.id}-CHUA-DAT-{best['diem']}.mp4" if best else f"{r.id}-CHUA-CHAM.mp4")
    nguon = Path(best["mp4"]) if best and Path(best["mp4"]).exists() else final
    if nguon.exists() and nguon != ten and not (ten.exists() and ten.stat().st_size == nguon.stat().st_size and ten.read_bytes() == nguon.read_bytes()):
        shutil.copy2(nguon, ten)
    for f in [final, r.out / f"{r.id}-FINAL.prev.mp4", *r.out.glob(f"{r.id}-CHUA-*.mp4")]:
        if f != ten and f.exists() and ten.exists():
            work.mkdir(parents=True, exist_ok=True)
            f.replace(work / f"{f.stem.replace('-FINAL', '-ban-truoc')}.mp4")
    return ten if ten.exists() else None


def ket_luan(r) -> str:
    """dòng cuối cùng của lệnh: đạt hay chưa, bao nhiêu điểm, xem file nào. "" = tập chưa có video"""
    best, f = ban_tot_nhat(r), dat_ten_ban(r)
    if best is None:
        return f"KẾT LUẬN: CHƯA ĐẠT, video chưa chấm, KHÔNG đăng: {f or r.s.get('last_candidate')}" if r.s.get("final_moi") or r.s.get("last_candidate") else ""
    if best["pass"]:
        return f"KẾT LUẬN: ĐẠT {best['diem']}/100 (mức đạt {CHAM['dat']}), chờ Sếp duyệt trước khi đăng: {f or best['mp4']}"
    return (f"KẾT LUẬN: CHƯA ĐẠT, {best['diem']}/100 (mức đạt {CHAM['dat']}{', cổng máy trượt' if not best.get('gates_ok') else ', còn lỗi chặn hoặc mở đầu yếu' if (best['diem'] or 0) >= CHAM['dat'] else ''}), KHÔNG đăng, không phải bản FINAL: {f or best['mp4']}")


def thu_nghiem(r: Run) -> bool:
    """khuôn v6: tập chỉ được ra bản xem (duyệt thử nghiệm, hoặc lời chưa được Sếp khoá)"""
    import asset_tap
    return bool(r.v6) and bool(asset_tap.khong_final(r.ep_json))


def canh_ghep_duoc(r: Run):
    """file cảnh không ghép nổi (chữ quá dài, mốc sai...) mà lượt sửa trước còn bỏ sót: người viết sửa thêm một lượt, vẫn hỏng thì dừng, nói rõ lý do"""
    hong = lambda: [e for e in validate(r.ep_json) if e.startswith("canh.json: ") or e in (r.s.get("loi_canh_con") or [])]  # noqa: E731
    errs = hong()
    if errs and not r.no_fix:
        t0 = time.time()
        writer(r, "File cảnh chưa ghép được, sửa đúng chỗ bị nêu trong canh.json, giữ nguyên phần còn lại, KHÔNG đổi lời:\n- " + "\n- ".join(errs), "canh_fix")
        r.step("3b Opus sửa file cảnh chưa ghép được", time.time() - t0, "; ".join(errs)[:200])
        errs = hong()
    if errs:
        stop(r, 7, "file cảnh không ghép được sau lượt sửa", "\n".join(errs))


def asset_step(r: Run):
    """khuôn v6, bước 3c: tạo asset theo tập. Máy tự kiểm đạt -> khoá, chạy tiếp sang dựng, không chờ ai duyệt (Sếp chốt 23/12/2026). Đã khoá và
    không đổi gì -> qua ngay. Tập cũ dừng ở mã 12: chạy lại bước này trên asset có sẵn (không tốn thêm) rồi đi tiếp."""
    import asset_tap
    sua = BS["gioi_han"]["sua_asset"]
    for lan in range(1, sua + 2):
        ok, vi = asset_tap.da_khoa(r.ep_json)
        if ok:
            r.step("3c tờ asset", 0.0, vi)
            return
        r.cap_time()
        t0, so = time.time(), r.mk / "asset.log"
        cu = so.stat().st_size if so.exists() else 0
        rc = sh([PY, ROOT / "scripts" / "asset_tap.py", "lam", r.ep_json], so)
        r.step(f"3c tạo asset theo tập (lần {lan})", time.time() - t0, f"rc {rc}")
        if rc == 0:
            print(f"[MAKE] asset đạt máy tự kiểm, chạy tiếp sang dựng. Tờ asset để xem lại: {r.out / 'asset' / 'to-asset.jpg'}")
            return
        if rc == 5:
            stop(r, 5, "bước asset cần vẽ thêm quá trần tiền đã đặt (VH_CAP_USD) — hỏi Sếp")
        if rc == asset_tap.MAY_NHIN_LOI:
            stop(r, 7, f"máy nhìn ảnh lỗi hoặc hết hạn mức, chưa chấm hết ảnh, không vẽ ảnh AI thay. Đợi máy nhìn chạy lại rồi chạy lại với --resume. Xem {r.mk / 'asset.log'}")
        if rc == 3 and lan <= sua and not r.no_fix:
            loi = dict.fromkeys([*het_may_ve(r), *loi_trong_so(so, cu), *asset_tap.kiem(r.ep_json)])
            neu = neu_ten(r, list(loi)) if r.s.get("qc") or r.s.get("last_candidate") or r.s.get("hop_fixes") else None  # lần tìm ảnh đầu tiên chưa có gì để giữ
            writer(r, "Bước tạo asset: máy tự kiểm chưa đạt. Sửa canh.json (đổi trò / thẻ / từ khoá ảnh, KHÔNG đổi lời; ảnh không bị nêu tên thì giữ nguyên). " + DAN_GIU_HINH_THAT + "\n- " + "\n- ".join(loi), "asset_fix" if lan == 1 else f"asset_fix{lan}", neu=neu)
            continue
        if rc:
            stop(r, 7, f"bước tạo asset chưa xong hoặc máy tự kiểm trượt (rc {rc}), xem {r.mk / 'asset.log'}")


def loi_trong_so(so: Path, tu: int) -> list[str]:
    """các dòng LỖI của lượt vừa chạy (sổ ghi nối, `tu` là cỡ sổ lúc bắt đầu): có lý do máy nhìn loại ảnh, thứ mà kiem() không biết"""
    if not so.exists():
        return []
    chu = so.read_bytes()[tu:].decode("utf-8", "replace")
    return [m[1] for m in re.finditer(r"^\[(?:ASSET|ĐOẠN PHIM)\] LỖI (.+)$", chu, re.M)]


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
    import kiem_tieng
    thieu = kiem_tieng.chan(json.loads(r.ep_json.read_text(encoding="utf-8-sig")))
    if thieu:  # trước khi tốn tiền ảnh, giọng: sửa cảnh hay đổi model đều không chữa được
        stop(r, 7, "máy này chưa đủ đồ làm tiếng, cài xong chạy lại với --resume:\n- " + "\n- ".join(thieu))
    if r.v6:
        canh_ghep_duoc(r)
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
        if res["pass"]:  # hình đo trên khung dựng thưa, cùng thước với cổng máy; khuôn cũ chỉ nhắc
            kh = soat_khung.soat(r.ep_json)
            soat_khung.in_ra(kh)
            res.update(khung=kh, errors=[*res["errors"], *kh["loi"]])
            res["pass"] = not res["errors"]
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


def ensure_c0(r: Run):
    """script review QUA for the CURRENT words; at most CAP_C0 (3) Neon rounds per change of words"""
    from script_review import check
    if nr.load(r.ep_dir) is not None and r.ep_json.exists():  # luồng lời: lời đã qua C0 ở bước 1b -> C0 nhẹ bằng máy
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
        t0 = time.time()
        rv = c0(r)
        r.step(f"3 C0 soát kịch bản (Neon) vòng {rnd}", time.time() - t0, rv["verdict"])
        if rv["verdict"] == "QUA":
            lock_words(r)
            return
        if rnd == CAP_C0:
            stop(r, 3, f"C0 vẫn trượt sau {CAP_C0} vòng — báo Sếp", "\n".join(VL.ke_loi(rv)))
        t0 = time.time()
        writer(r, "Người soát độc lập (C0) báo các lỗi dưới đây. Sửa lời câu bị nêu (và thẻ hình theo câu đó) trong episode.json; "
                  "nếu thiếu nguồn thì bỏ/đổi khẳng định cho khớp BRIEF:\n" + "\n".join(VL.ke_loi(rv)), f"c0_fix{rnd}")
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
    return json.dumps(bad, ensure_ascii=False)[:12000 if hop_cau.CONG in bad else 3500], list(bad)


GATE_HINTS = """Gợi ý theo cổng: G4 (chỉ giọng Hải Đăng: cả 2 mô hình nghe sai 1 từ) -> thêm "ttsText" cho câu đó theo bảng từ điển; nếu từ đó nằm trong
mục CẤM thì ghi CAN_DOI_LOI.md. G16 nền tối -> bỏ tone dark. G17 khung chỉ chữ -> thêm thẻ hình hiện ngay đầu câu.
G18 lệch tâm -> mục đầu của thẻ dựng dần hiện ngay, các mục sau cách ≤ 1,5 s (hoặc đổi sang thẻ không dựng dần). G19 ô chờ trống
-> bỏ ô kết quả chờ (calc dùng morphFrom / đổi sang invoice). G15 số sai -> số trên thẻ khớp lời + validNumbers. Mốc giây ở
`{out}/_work/timing.json` / `{out}/_active/timings.json`; ảnh 1 khung/giây `{out}/qc/qc_contact_1s.jpg`.
S4b_safe đổi hình dồn -> giãn mốc hai lần đổi hình cách nhau từ 1,5 s hoặc gộp làm một. S5_safe chữ nhỏ -> rút ngắn chữ trên thẻ cho chữ to lên.
S6_safe, S6b_safe thẻ trống -> thêm hình, chữ vào chỗ trống hoặc cho nó hiện sớm hơn; báo cáo ghi giây nào, vượt bao nhiêu điểm %, ô trống nằm ở x y nào: sửa đúng chỗ đó.
HOP_CAU hình lạc câu -> đổi vật, ảnh hoặc dáng cú của đúng câu bị nêu cho khớp điều câu nói (ảnh kho yếu nghĩa thì bỏ hẳn, thay bằng màn hình của đúng chỗ đang nói hoặc thẻ chữ, đừng giữ cho đủ số); câu không bị nêu thì để nguyên, KHÔNG đổi lời. S1_safe -> không để vật gì ở 18 % đáy. Báo cáo có
"truoc_khi_dung": true nghĩa là lỗi thấy ở khung tĩnh ({out}/qc/soat_khung/qa_safe.jpg), chưa dựng cả bài.
G22 2 lần chuyển cảnh liền cùng hướng -> đặt "enter" khác hướng cho câu mở cảnh sau (slide_left ← / slide_right → / drop_in ↓ /
pop_up ↑ / zoom_slam / flip_card). FX (hiệu ứng đặc biệt) quá 3 hoặc mã bị loại -> bỏ bớt "fx"."""


def dau_canh(r: Run) -> str:
    return hashlib.sha1(b"".join(f.read_bytes() for f in (r.ep_json, r.ep_dir / "canh.json") if f.exists())).hexdigest()


TEN_SUA = {"khung_fixes": ("khung", "khung tĩnh"), "hop_fixes": ("hop", "soát hình đúng câu"), "gate_fixes": ("machine", "cổng máy")}


def so_sua(r) -> tuple[str, int]:
    """(tên ô đếm lượt sửa, trần) của lỗi đang chờ: khung tĩnh trước khi dựng đếm riêng với cổng máy sau khi dựng"""
    if r.s.get("loi_khung") and r.s.get("gate_fail") == [hop_cau.CONG]:
        return "hop_fixes", GH["sua_hop_cau"]  # hình lạc câu đếm riêng, không ăn vào lượt sửa chỗ trống, chữ nhỏ
    return ("khung_fixes", CAP_KHUNG) if r.s.get("loi_khung") else ("gate_fixes", CAP_GATE_FIX)


def gate_fix(r: Run) -> bool:
    """machine gates failed: Opus fixes the scene file (words locked), no Neon is spent on a blocked render.
    False (no Opus call, no fix pass spent) when every failed gate lives in the locked words."""
    txt, names = gate_failures(r, fixable_only=True)
    if not names:
        r.s["pending_gate_fix"] = False
        r.save()
        return False
    o, _ = so_sua(r)
    k = r.s.get(o, 0) + 1
    t0 = time.time()
    r.s["gate_fix_from"] = dau_canh(r)
    r.save()
    writer(r, f"LỚP MÁY (1 báo cáo qa_report.json): video dựng xong nhưng CỔNG MÁY chặn ({', '.join(names)}). Sửa episode.json cho qua cổng, giữ nguyên phần đã tốt:\n"
              f"{txt}\n{GATE_HINTS.format(out=r.out)}\nNếu lỗi nằm trong code cảnh mẫu (renderer), KHÔNG sửa code: ghi vào "
              f"episodes/{r.id}/LOI_KY_THUAT.md.", f"{TEN_SUA[o][0]}_fix{k}", neu=neu_ten(r, [txt]))
    r.s[o] = k
    if hop_cau.CONG in names:
        r.s["hop_fixes"] = max(r.s.get("hop_fixes", 0), 1)
    r.s["pending_gate_fix"] = False
    r.s.pop("gate_fix_from", None)
    r.step(f"6b Opus sửa theo {TEN_SUA[o][1]} lượt {k} ({', '.join(names)})", time.time() - t0)
    ensure_c0(r)
    return True


def qc_fix(r: Run, q: dict) -> bool:
    """Opus fixes exactly what Neon K5 reported (words locked -> layout/cards only). False (no Opus call, no fix pass spent)
    when every reported issue lives in the locked words: they go to BAO_CAO for Sếp."""
    n = q["round"]
    issues = locked_split(r, f"qc{n}", q["issues"], is_word_qc)
    lac = (q.get("hop") or {}).get("loi") or []
    if not issues and not lac:
        r.s["fixed_after_qc"] = n
        r.save()
        return False
    t0 = time.time()
    writer(r, f"{q.get('nguoi_cham', 'Neon')} chấm lần {n}: {q['diem']}/100. Sửa ĐÚNG các chỗ bị nêu trong episode.json (giữ nguyên phần đã tốt). "
              "Chữ tràn/cắt khung -> rút ngắn chữ trên thẻ hoặc đổi sang thẻ khác hợp hơn. Lỗi nằm ở LỜI -> ghi CAN_DOI_LOI.md, "
              "không sửa lời:\n" +
           "\n".join(f"- {x.get('giay')}s câu {x.get('cau', '?')}: {x.get('loi') or x.get('mo_ta')}"
                     + (f" → {x['de_xuat']}" if x.get("de_xuat") else "") for x in issues) +
           ("\nHÌNH LẠC CÂU (người soát khác xem từng câu của chính video này; câu nào cả hai cùng nêu thì sửa một lần): đổi vật, ảnh hoặc dáng cú của đúng câu đó cho khớp điều câu nói:\n- " + "\n- ".join(lac) if lac else "") +
           f"\nNếu lỗi nằm trong code cảnh mẫu (renderer), KHÔNG sửa code: ghi vào episodes/{r.id}/LOI_KY_THUAT.md.",
           f"qc_fix{n}", neu=neu_ten(r, [*(f"{x.get('loi') or x.get('mo_ta')} {x.get('de_xuat') or ''}" for x in issues), *lac], [x["giay"] for x in issues if _la_so(x.get("giay"))], [x.get("cau") for x in issues]))
    r.s["fixed_after_qc"] = n
    r.step(f"7b Opus sửa sau QC lần {n}", time.time() - t0)
    ensure_c0(r)
    return True


# ---------------------------------------------------------------- 1b LỜI THUYẾT MINH trước kịch bản (item 37, Sếp chốt 20/12/2026)
def hoi_viet(r: "Run", de: str, ten: str) -> dict:
    """1 lượt người viết lời: phiên mới, thư mục trống, không công cụ; chỉ nhận đúng đề, không kèm luật hay bản nháp nào. Hết model thì dừng (2)"""
    f = r.mk / f"opus_{ten}.prompt.md"
    f.write_text(de, encoding="utf-8")
    if os.environ.get("VH_WRITER") == "manual":
        ly_do = "người viết là tay (--writer manual / --no-fix)"
    else:
        try:
            kq = DM.chay_buoc("viet_loi", lambda m: DM.hoi(m, de, ten, r.id, timeout=OPUS_TIMEOUT), so=r.so, ten=ten)
            (r.mk / f"opus_{ten}.txt").write_text(kq["text"], encoding="utf-8")
            _account_claude(r, ten, kq)
            r.save()
            if r.s["opus_cost_usd"] > CAP_USD:
                stop(r, 5, f"chi phí Claude ~${r.s['opus_cost_usd']:.2f} > trần ${CAP_USD:g}/tập (VH_CAP_USD)")
            return kq
        except DM.DungModel as e:
            ly_do = str(e)
    stop(r, 2, f"cần người viết lời ({ly_do}) — bước {ten}",
         f"Đề viết: {f}\nViết xong lưu ra file chữ rồi chạy:\n  .venv/bin/python scripts/make_episode.py --id {r.id} --loi <file .txt> --resume")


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


def chu_de(r: "Run", nar: dict | None = None) -> str:
    return r.s.get("topic") or (nar or {}).get("topic") or "(xem sự thật)"


def chon_y(r: "Run", cu: dict | None = None) -> list[str]:
    """chọn chừng 6–8 sự thật chính cho người viết; viết lại thì dùng đúng bộ đã chọn. Không chọn được thì đưa đủ, không dừng luồng"""
    co = VL.bang_y(r.ep_dir)
    if cu and "yChinh" in cu and all(m in co for m in cu["yChinh"]):
        return cu["yChinh"]
    de = "" if os.environ.get("VH_WRITER") == "manual" else VL.de_chon_y(r.ep_dir, chu_de(r, cu))
    if not de:
        return []
    from neon import extract_json
    t0 = time.time()
    v = extract_json(hoi_viet(r, de, "chon_y")["text"])
    chon = VL.y_da_chon(v, r.ep_dir)
    r.step("1b chọn ý chính", time.time() - t0, f"{len(chon)}/{len(co)} sự thật" if chon else f"không chọn được, đưa đủ {len(co)} sự thật")
    return chon


def viet_ca_bai(r: "Run", ten: str, them: list[str] = (), cu: dict | None = None) -> dict:
    """viết liền một mạch cả bài từ đầu, rồi đọc lại đúng một lượt. cu: chỉ giữ các mục của tập (ngoại lệ, câu chữ ký), không đưa lời cũ cho người viết"""
    chon = chon_y(r, cu)
    ten_mau, nghe = VL.giong_mau(chu_de(r, cu))
    print(f"[MAKE] bài mẫu để nghe giọng: {ten_mau or 'không có'}")
    nar = VL.tu_chu(hoi_viet(r, VL.de_viet(r.ep_dir, chu_de(r, cu), khuon_ho(r), chu_ky_tap(r, cu), them, chon, nghe), ten)["text"])
    if len(nr.sentences(nar)) < 4:
        stop(r, 2, f"người viết không trả ra lời đọc — bước {ten}", f"Xem {r.mk / f'opus_{ten}.txt'}, rồi chạy lại --resume.")
    lai = VL.tu_chu(hoi_viet(r, VL.de_doc_lai(nar, nghe), ten + "_doc_lai")["text"])
    a, b = (len(" ".join(nr.sentences(x))) for x in (nar, lai))
    if 0.6 * a <= b <= 1.5 * a:  # ngoài khoảng này là trả lời lạc đề, giữ bản viết
        nar = lai
    nar.update({"id": r.id, "topic": chu_de(r, cu), "nguon": [], "writer": f"{ten_viet(r)} (make_episode.py {ten})", "model_viet": sorted(nguoi_viet(r, "viet_loi")), "yChinh": chon,
                **{k: cu[k] for k in (NL.KHOA, "chuKy", "edits") if (cu or {}).get(k)}})
    return dat_chu_ky(r, nar)


def doc_loi(r: "Run", f: Path) -> tuple[dict, list[str]]:
    """file lời viết sẵn -> (lời đã tách câu, các câu); không đổi chữ nào"""
    txt = f.read_text(encoding="utf-8-sig")
    moi = VL.tu_chu(txt, sach=False)
    cau = nr.sentences(moi)
    if len(cau) < 4 or nr.squash("".join(cau)) != nr.squash(txt):
        stop(r, 2, f"không nạp được lời ở {f}: file chỉ được có lời đọc (đoạn cách nhau một dòng trống), ít nhất 4 câu")
    return moi, cau


def soat_loi_som(r: "Run", f: Path) -> None:
    """lời viết sẵn đo được ngay (độ dài, chữ giọng không đọc được): sai thì dừng trước khi tốn tiền tra nguồn"""
    moi, _ = doc_loi(r, f)
    cu = nr.load(r.ep_dir) or {}
    ds = narration_lint(r, dat_chu_ky(r, {**moi, **{k: cu[k] for k in (NL.KHOA, "chuKy") if cu.get(k)}}))
    loi = [e for e in ds if not e.startswith("cảnh báo")]
    for e in ds:
        if e not in loi:
            print("[MAKE] " + e)
    if loi:
        stop(r, 3, f"lời ở {f} chưa dùng được, chưa tra nguồn. Sửa file rồi chạy lại đúng lệnh này:\n" + "\n".join(f"- {e}" for e in loi))


def nap_loi(r: "Run", f: Path, nar: dict | None) -> dict:
    """--loi: lời viết sẵn ở ngoài. Máy chỉ tách câu, không đổi chữ nào; mọi câu coi như câu người viết tay nên không bước nào được viết lại"""
    moi, cau = doc_loi(r, f)
    sha = nr.sha_of(cau)
    if nar and (r.s.get("loi_ngoai") == sha or nr.bo_chu_ky(nar)["parts"] == moi["parts"]):
        print("[MAKE] lời trong file đã nạp từ trước -> giữ bản đang có")
        return nar
    luc = f"{datetime.now():%Y%m%d-%H%M%S}"
    for k in ("json", "md"):
        p = nr.paths(r.ep_dir)[k]
        if p.exists():
            p.rename(p.with_name(f"narration.truoc-{luc}{p.suffix}"))
    moi.update({"id": r.id, "topic": chu_de(r, nar), "nguon": [], "writer": "lời viết sẵn (--loi)", "model_viet": [], "sep_viet": cau,
                **{k: nar[k] for k in (NL.KHOA, "chuKy") if (nar or {}).get(k)}})
    r.s["loi_ngoai"] = sha
    nr.save(r.ep_dir, moi)
    r.step("1b nạp lời viết sẵn", 0, f"{len(cau)} câu, giữ nguyên từng chữ")
    return moi


def narration_lint(r: "Run", nar: dict) -> list[str]:
    """kiểm máy trên lời: độ dài ước, chữ giọng không đọc được, số lạ (nhắc). Không đếm từ, không đếm câu"""
    from script_lint import lint_script
    lines, v6 = nr.sentences(nar), bool(getattr(r, "v6", False))
    kh = NL.khoang(nar, v6)
    ep = json.loads(r.ep_json.read_text(encoding="utf-8-sig")) if getattr(r, "ep_json", None) and r.ep_json.exists() else {}
    pseudo = {"segments": [{"phrases": [{"text": t} for t in lines]}], **{k: ep[k] for k in ("voice",) if ep.get(k)}}
    lint = lint_script("\n".join(lines), kh=kh, ep=pseudo)
    return NL.nhac(nar, v6) + lint_words(pseudo, lines, lint) + kiem_uoc(lint.get("estimated_duration_sec"), kh.dai) + lint_numbers(pseudo, r.ep_dir)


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
    """cost of a Claude call made outside call_opus (viet_loi, doi_chieu) -> state, like call_opus does"""
    if o.get("sec") is None:
        return
    ten = o.get("id_that") or o.get("model") or "opus"
    r.s["ai_calls"]["opus"] += "opus-5-6" in ten or ten == "opus"  # model khác nằm ở bảng «Model đã dùng»
    r.s["opus_cost_usd"] = round(r.s.get("opus_cost_usd", 0.0) + (o.get("usd") or 0.0), 3)
    r.s.setdefault("claude_calls", []).append({"name": name, "model": ten, "effort": CLAUDE_EFFORT, "sec": o.get("sec"),
                                               "usd": o.get("usd"), "turns": o.get("turns"), "cache_read": o.get("cache_read"),
                                               "cache_write": o.get("cache_write")})


TU_GHI = {"viet_loi", "viet_kich_ban", "sua_dung", "soat_loi", "doi_chieu", "cham_video"}  # các bước đã gọi _account_claude ngay sau lượt


def chi_them(r) -> None:
    """tiền các lượt Claude mà luồng không tự ghi (Opus nghiên cứu, soát nguồn, nhìn ảnh thay Gemini; lượt kiểm trước khi đăng) -> state, lấy từ sổ
    model_dung.jsonl. Mỗi dòng sổ chỉ tính một lần, nên --resume không cộng trùng. r: có .s và .so"""
    ds = r.so.doc()
    for x in ds[r.s.get("chi_den_dong", 0):]:
        if x["viec"] == "goi" and x.get("usd") and (x["buoc"] not in TU_GHI or str(x.get("ten") or "").startswith(("truoc_dang", "doc_som"))):
            _account_claude(r, f"{x['buoc']}:{x.get('ten') or ''}".rstrip(":"), {"sec": x.get("sec") or 0, "usd": x["usd"], "id_that": x.get("id_that") or x.get("id")})
    r.s["chi_den_dong"] = len(ds)


def ghi_chi_ngoai_luong(mk: Path) -> float | None:
    """lượt gọi ngoài một lần chạy (kiểm trước khi đăng): cộng vào state.json của tập -> tổng tiền Claude; None nếu tập không có state"""
    f = mk / "state.json"
    if not f.exists():
        return None
    r = argparse.Namespace(s=json.loads(f.read_text(encoding="utf-8")), so=DM.So(mk / "model_dung.jsonl"))
    chi_them(r)
    f.write_text(json.dumps(r.s, ensure_ascii=False, indent=1), encoding="utf-8")
    return r.s.get("opus_cost_usd", 0.0)


def narration_c0(r: "Run", nar: dict, rnd: int) -> dict:
    """soát lời (C0) -> narration_review.json; nguồn từng câu người soát ghi thì chép vào nar["nguon"]"""
    nr.save(r.ep_dir, nar)
    lines, ky = nr.sentences(nar), nr.co_dinh_cuoi(nar)
    tay = {lines[i - 1] for i in nr.da_duyet(r.ep_dir, nar)}
    ghi = NL.ghi_chu(khoang_tap(r)) + (f"\nCâu {len(lines)} «{ky}» là câu chữ ký cố định của kênh: không soát câu này.\n" if ky else "")
    review = {"narration_sha": nr.narration_sha(nar), "script_sha": nr.narration_sha(nar), **soat(r, f"c0_loi{rnd}", lines, chu_de(r, nar), tay, ghi)}
    ma = {str(f.get("ma")) for f in VL.su_that(r.ep_dir)}
    nar["nguon"] = [x for x in review["nguon"] if not ma or set(re.findall(r"[\w:.-]+", x["ma"])) & ma]
    nr.save(r.ep_dir, nar)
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
    che = f"VH_MODE={os.environ.get('VH_MODE') or 'run'}"  # đúng chế độ đang chạy
    return {"cmd_approve": f"{che} .venv/bin/python scripts/make_episode.py --id {ep_id} --approve-narration --by '<tên người duyệt>'",
            "cmd_resume": f"{che} .venv/bin/python scripts/make_episode.py --id {ep_id} --resume"}


def narration_export(r: "Run", nar: dict, base: dict, status: str, errors: list | None = None) -> Path:
    from script_lint import lint_script
    from ai_style import scan
    _nar_account(r, base)
    nr.save(r.ep_dir, nar)
    lines = nr.sentences(nar)
    rvp = nr.paths(r.ep_dir)["review"]
    rv = json.loads(rvp.read_text(encoding="utf-8")) if rvp.exists() else None
    if rv and nr.narration_sha(nar) != rv.get("narration_sha"):
        rv = None
    acc = r.s.get("narration", {})
    fx = r.ep_dir / "nguoi_xem.json"
    nx = json.loads(fx.read_text(encoding="utf-8")) if fx.exists() else {}
    info = {"status": status, "nguoi_xem": nx if nx.get("sha") == nr.narration_sha(nar) else None, "est_sec": lint_script("\n".join(lines)).get("estimated_duration_sec"),
            "words": sum(len(t.split()) for t in lines), "review": rv, "errors": errors, "lock": nr.lock_valid(r.ep_dir),
            "y_chinh": VL.y_dung_y_de(r.ep_dir, nar), "cum_nhac": [f"câu {h['cau']} «{h['match']}»" for h in scan(lines)], "v6": bool(getattr(r, "v6", False)),
            "doi_chieu": {"dong": doi_chieu.bang(r.ep_dir, nar), "chua_dat": doi_chieu.chua_dat(r.ep_dir, nar), "ten": doi_chieu.TEN} if (r.ep_dir / "doi_chieu.json").exists() else None,
            "cost": (f"{nar.get('writer') or ten_viet(r)} · Claude ~${acc.get('usd', 0):.2f} ({acc.get('opus', 0)} lượt) · Neon {acc.get('neon', 0)} lượt · "
                     f"{acc.get('sec', 0) / 60:.1f} phút"), **narration_cmds(r.id)}
    md = nr.paths(r.ep_dir)["md"]
    md.write_text(nr.to_md(nar, info), encoding="utf-8")
    return md


def soat_loi(r: "Run", nar: dict, rnd: int) -> tuple[dict, list[dict]]:
    """1 vòng soát: C0 và Opus tự tra nguồn chạy SONG SONG, không bên nào thấy kết luận của bên kia -> (phiếu C0, câu đối chiếu chưa đạt).
    Phần đã đạt đúng chữ này từ lượt trước thì không chạy lại"""
    from concurrent.futures import ThreadPoolExecutor
    t0, rv = time.time(), nr.review_ok(r.ep_dir, nar)
    with ThreadPoolExecutor(1) as ex:
        f = ex.submit(doi_chieu.chay, r.ep_dir, nar, chu_de(r, nar), r.mk, f"doi_chieu{rnd}")
        if not rv:
            rv = narration_c0(r, nar, rnd)
            r.step(f"1b C0 soát lời vòng {rnd}", time.time() - t0, rv["verdict"])
        info = f.result()
    _account_claude(r, f"doi_chieu{rnd}", info)
    if info.get("error"):
        stop(r, 6, "bước 6b (Đối chiếu nguồn) chưa chạy được — không trình lời chưa đối chiếu", f"{info['error']}\nChạy lại với --resume.")
    sai = doi_chieu.loi(r.ep_dir, nar)
    if info:
        r.step(f"1b đối chiếu độc lập (Opus tự tra web) vòng {rnd}", info.get("sec") or 0, f"{info['so_cau']} câu, {len(sai)} câu chưa đạt")
    if r.s.get("opus_cost_usd", 0) > CAP_USD:
        stop(r, 5, f"chi phí Claude ~${r.s['opus_cost_usd']:.2f} > trần ${CAP_USD:g}/tập (VH_CAP_USD)")
    return rv, sai


def nguoi_xem(r: "Run", nar: dict) -> dict | None:
    """người xem độc lập: phiên mới, nghe lời đúng một lượt -> nguoi_xem.json, hiện trong narration.md. Chỉ để Sếp biết: không chặn, không vá lời, hỏng thì bỏ qua"""
    f, sha = r.ep_dir / "nguoi_xem.json", nr.narration_sha(nar)
    cu = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if cu.get("sha") == sha:
        return cu
    t0, lines = time.time(), nr.sentences(nar)
    try:
        kq = DM.chay_buoc("soat_loi", lambda m: DM.hoi(m, VL.de_nguoi_xem(lines, r.ep_dir), "nguoi_xem", r.id, timeout=600), so=r.so, ten="nguoi_xem")
    except DM.DungModel as e:
        print(f"[MAKE] người xem thử chưa chạy được, bỏ qua: {e}")
        return None
    _account_claude(r, "nguoi_xem", kq)
    x = VL.phieu_xem(kq.get("parsed") or DM.tach_json(kq["text"]), len(lines))
    r.step("1b người xem thử (chỉ ghi, không chặn)", time.time() - t0, "trả lời hỏng mẫu, bỏ qua" if x is None else f"{len(x['kho_hieu'])} chỗ khó hiểu, {len(x['chu_la'])} chữ lạ tai, {len(x['muon_luot'])} chỗ muốn lướt")
    if x is not None:
        x.update(sha=sha, ai=kq.get("id_that") or "?")
        f.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8")
    return x


def sua_du_kien(r: "Run", nar: dict, loi: list[str], duoc: set[int], ten: str) -> dict:
    """sai dữ kiện: chỉ thay đúng các câu bị nêu, máy bỏ qua mọi câu khác người sửa đụng vào"""
    from neon import extract_json
    d = extract_json(hoi_viet(r, VL.de_sua(nar, loi, r.ep_dir), ten)["text"])
    moi, doi = VL.ap_sua(nar, (d or {}).get("sua") if isinstance(d, dict) else [], duoc)
    print(f"[MAKE] sửa dữ kiện: đổi câu {', '.join(map(str, doi)) or '(không câu nào)'}")
    return dat_chu_ky(r, moi)


def narration_step(r: "Run"):
    """1b: viết (hoặc nạp lời viết sẵn) -> soát ≤ 3 vòng -> narration.md -> STOP (9) until Sếp locks the narration.
    Hỏng cách viết hoặc độ dài: viết lại cả bài. Sai dữ kiện: chỉ sửa đúng câu. Lời người viết tay: máy không sửa, dừng báo (3).
    Returns only when the current narration is locked (narration.lock.json sha == narration sha)."""
    base = {"usd": r.s.get("opus_cost_usd", 0.0), "opus": r.s["ai_calls"]["opus"], "neon": r.s["ai_calls"]["neon"], "t": time.time()}
    nar = nr.load(r.ep_dir)
    if nar:
        nar, changed = nr.adopt_md(r.ep_dir, nar)
        if changed:
            nr.save(r.ep_dir, nar)
            print("[MAKE] lấy lời đã sửa tay trong narration.md -> soát lại")
    if getattr(r, "loi_file", None):
        nar = nap_loi(r, r.loi_file, nar)
    if nar:
        ky = dat_chu_ky(r, nar)
        if ky != nar:  # khuôn cu_ga: thiếu câu chữ ký hoặc vừa đổi bằng --chu-ky
            nar = ky
            nr.save(r.ep_dir, nar)
    lk = nr.load_lock(r.ep_dir)
    if lk and nar and lk.get("sha") != nr.narration_sha(nar):
        dst = nr.void_lock(r.ep_dir)
        r.s.setdefault("narration_voids", []).append({"at": datetime.now().isoformat(timespec="seconds"), "old_sha": lk.get("sha"),
                                                      "kept": str(dst)})
        print(f"[MAKE] lời đã đổi sau khi khoá (sha {lk.get('sha')} -> {nr.narration_sha(nar)}): khoá cũ mất hiệu lực "
              f"({dst.name}) -> quay lại bước lời, Sếp duyệt lại")
    if nar and nr.lock_valid(r.ep_dir):
        narration_export(r, nar, base, "ĐÃ KHOÁ — kịch bản chạy tự động")
        return
    if nar is None:
        r.cap_time()
        t0 = time.time()
        nar = viet_ca_bai(r, "loi_viet")
        nr.save(r.ep_dir, nar)
        r.step("1b lời thuyết minh (viết + đọc lại một lượt)", time.time() - t0, f"{len(nr.sentences(nar))} câu")
    for rnd in range(1, CAP_C0 + 1):
        r.cap_time()
        may = [e for e in narration_lint(r, nar) if not e.startswith("cảnh báo")]
        rv, sai = ({}, []) if may else soat_loi(r, nar, rnd)
        if not may and rv["verdict"] == "QUA" and not sai:
            break
        loi = [*(f"- kiểm máy: {e}" for e in may), *VL.ke_loi(rv), *(f"- câu {x['ma'][1:]} «{x['chu']}», đối chiếu nguồn gốc: {x['vi']}" for x in sai)]
        qua_dai = [e for e in may if e.startswith("độ dài ước lượng")]
        ca_bai = bool(qua_dai) or any(x["loai"] in VL.CACH_VIET for x in rv.get("loi") or [])
        tay = set(nr.da_duyet(r.ep_dir, nar))
        neu = {i for x in rv.get("loi") or [] for i in x["cau"]} | {int(x["ma"][1:]) for x in sai} | {int(m[1]) for m in (re.match(r"câu (\d+)", e) for e in may) if m}
        ho = len([x for x in rv.get("loi") or [] if not x["cau"]]) + len([e for e in may if not re.match(r"câu \d+", e)])  # lỗi không chỉ rõ câu nào
        duoc = (set(range(1, len(nr.sentences(nar)) + 1)) if ho else neu) - tay
        if tay and (ca_bai or not duoc):
            md = narration_export(r, nar, base, "CHẶN Ở LỜI NGƯỜI VIẾT TAY HOẶC ĐÃ DUYỆT — máy không tự viết lại", loi)
            stop(r, 3, f"C0 hoặc đối chiếu chặn ở câu người viết tay hoặc Sếp đã duyệt — báo Sếp, không tự viết lại ({md})", "\n".join(loi))
        if rnd == CAP_C0:
            md = narration_export(r, nar, base, f"CÒN LỖI SAU {CAP_C0} VÒNG — báo Sếp", loi)
            stop(r, 3, f"C0 và đối chiếu trên lời vẫn trượt sau {CAP_C0} vòng — báo Sếp ({md})", "\n".join(loi))
        t0 = time.time()
        if ca_bai:
            nar = viet_ca_bai(r, f"loi_viet_lai{rnd}", [*(f"(Bản viết trước: {e}.)" for e in qua_dai), *(f"Tra lại nguồn gốc: {x['vi']}" for x in sai)], cu=nar)
        else:
            nar = sua_du_kien(r, nar, loi, duoc, f"loi_sua{rnd}")
        nr.save(r.ep_dir, nar)
        r.step(f"1b {'viết lại cả bài' if ca_bai else 'sửa đúng câu sai dữ kiện'}, vòng {rnd}", time.time() - t0)
    nguoi_xem(r, nar)
    md = narration_export(r, nar, base, "CHỜ SẾP DUYỆT")
    c = narration_cmds(r.id)
    stop(r, 9, f"chờ Sếp duyệt lời thuyết minh — {md}",
         f"Sếp đồng ý:\n  {c['cmd_approve']}\n  {c['cmd_resume']}\nMuốn sửa: sửa khối lời trong {md.name} rồi chạy lại --resume "
         "(C0 + đối chiếu lại, rồi duyệt lại).")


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
    rj = ep_dir / "research.json"
    ma = {m for x in nar.get("nguon", []) for m in re.split(r"[,;/ ]+", str(x.get("ma") or "")) if m}
    facts = [dict(f) for f in (json.loads(rj.read_text(encoding="utf-8")) if rj.exists() else {}).get("facts") or [] if isinstance(f, dict) and f.get("ma") in ma]
    truoc = {f["ma"]: (f.get("kiem_nguon") or {}).get("kq") for f in facts}
    KN.kiem_facts(facts)
    can = doi_chieu.muc(nar)
    kq, info = doi_chieu.tra(ep_dir, nar, can, nar.get("topic") or "", mk, "truoc_dang")
    doi = [f"nguồn {f['ma']} trước đây khớp, nay không còn đoạn trích: {f.get('link')}" for f in facts if truoc[f["ma"]] == "khop" and f["kiem_nguon"]["kq"] == "khong_khop"]
    doi += [f"câu {m['ma'][1:]} «{m['chu']}»: {doi_chieu.TEN[x['ket_qua']]}. {x['khang_dinh']}. Nguồn gốc: {x['thuc_te'] or '-'} {x['link']}" for m in can for x in (kq or {}).get(m["khoa"], [])
            if x["ket_qua"] not in doi_chieu.DAT]
    tong = ghi_chi_ngoai_luong(mk)
    ket = "CÓ THAY ĐỔI" if doi else "CHƯA KIỂM ĐƯỢC (Opus lỗi)" if kq is None else "ĐẠT"
    L = [f"# KIỂM TRƯỚC KHI ĐĂNG — {ep_id}: {ket}", f"- Lúc {datetime.now():%Y-%m-%d %H:%M} · lời sha {nr.narration_sha(nar)} · Opus {info.get('sec', 0)} s, ~${info.get('usd') or 0:.2f}" + (f" · tổng Claude của tập ~${tong:.2f}" if tong is not None else ""),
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

- phrases[].text: chép NGUYÊN VĂN từng dòng có số thứ tự ở trên, đúng thứ tự, mỗi dòng = 1 phrase. Dòng có dấu ↳ nối tiếp câu của dòng trước (câu dài máy cắt sẵn
  cho vừa phụ đề): để cùng segment với dòng trước, không chép dấu ↳, không cần khai gì thêm. KHÔNG thêm, bớt, đổi chữ hay dấu nào. Máy so khớp
  chữ 100 % với lời khoá (bỏ qua khoảng trắng / xuống dòng) và CHẶN nếu lệch — `--validate` báo «lời lệch bản khoá».
  Giọng đọc sai 1 từ -> thêm "ttsText" cho câu đó, không đổi "text". Thấy câu nào không dựng được nếu không đổi lời: KHÔNG đổi,
  ghi `episodes/{id}/CAN_DOI_LOI.md` (câu số mấy, vì sao, lời đề xuất).
- Việc của bước này: chia phần (segment mở bằng thẻ "header" 01..04), gắn thẻ màn hình, ảnh, mốc "at", dáng cú, hiệu ứng;
  "hookType": nhãn kiểu mở đầu của 2 câu đầu, chọn một trong {hook}.
- Số trên thẻ phải khớp lời và nguồn: chỉ dùng số trong bảng nguồn / research.json; số minh hoạ -> thẻ ghi "VÍ DỤ".
BẢNG NGUỒN của lời:
{nguon}"""


SCRIPT_TASK_V5 = SCRIPT_TASK.replace("- Việc của bước này:", """- Tập này dùng KHUÔN v5: khai "khuon": "v5", "buaDau": true; làm theo mục "KHUÔN v5" và tài liệu KHUÔN v5 trong luật.
- Việc của bước này:""")

SCRIPT_TASK_V6 = SCRIPT_TASK[:SCRIPT_TASK.index("- Việc của bước này")] + """- Viết HAI file: `episode.json` (schema 2, "khuon": "v6", segments/phrases chỉ có "text" (+ "hl" từ khoá tô vệt bút, "ttsText" khi cần),
  phần cuối của segments là phần [cta]; búa máy tự đặt ở đầu video nên không khai; "hookType": nhãn kiểu mở đầu của 2 câu đầu, chọn một trong {hook}; validNumbers) và `canh.json` theo tài liệu KHUÔN v6.
- canh.json khai đủ "chu_de", "khong_khi", "anh" (từng ảnh: câu, 1 vật chính, từ khoá tiếng Anh, ý, điều cấm); dáng cú thật sự thiếu mới khai "dang_moi".
- Kiểm bằng `--validate` tới khi hết lỗi. Bước sau máy tự lấy ảnh, vẽ dáng, chọn nhạc, tự kiểm rồi dựng luôn.
BẢNG NGUỒN của lời:
{nguon}"""


SCRIPT_TASK_CU_GA = SCRIPT_TASK[:SCRIPT_TASK.index("- Việc của bước này")] + """- Viết HAI file: `episode.json` (schema 2, "khuon": "cu_ga", segments/phrases chỉ có "text" (+ "hl" từ khoá tô vệt bút, "ttsText" khi cần),
  phần cuối của segments là phần [cta]; "hookType": nhãn kiểu mở đầu của 2 câu đầu, chọn một trong {hook}; validNumbers) và
  `canh.json` theo tài liệu KHUÔN cu_ga. Búa mở màn là cảnh "bua_mo" đầu tiên; cảnh chữ ký của câu cuối máy tự đặt nên không khai.
- canh.json khai đủ "doi": 2, "chu_de", "khong_khi"; ảnh chụp thật, ảnh màn hình trang web khai ở "anh" như khuôn v6; vai phụ khai ở "vai".
- Kiểm bằng `--validate` tới khi hết lỗi. Bước sau máy tự kiểm ảnh, chọn nhạc rồi dựng luôn.
BẢNG NGUỒN của lời:
{nguon}"""

SCRIPT_TASK_CU_KE = (SCRIPT_TASK_CU_GA.replace("cu_ga", "cu_ke")
                     .replace("cảnh chữ ký của câu cuối máy tự đặt nên không khai.", "cảnh cuối là \"moi_nhom\" cho câu mời. Cú đổi cảm xúc theo điều đang nói, ít nhất 3 cảm xúc.")
                     .replace("- Kiểm bằng `--validate` tới khi hết lỗi.", "- TỰ SOÁT trước khi nộp: đi từng câu một, tự trả lời ba điều: câu nói về vật hay việc gì, lúc đó trên hình có đúng thứ ấy không, "
                              "nét mặt cú có hợp không. Câu nào lệch thì sửa cảnh, đừng sửa lời.\n- Kiểm bằng `--validate` tới khi hết lỗi."))


SCRIPT_TASK_THE_KE = SCRIPT_TASK[:SCRIPT_TASK.index("- Việc của bước này")] + """- Viết HAI file: `episode.json` (schema 2, "khuon": "the_ke", segments/phrases chỉ có "text" (+ "hl" từ khoá tô màu, "ttsText" khi cần),
  phần cuối của segments là phần [cta]; "hookType": nhãn kiểu mở đầu của 2 câu đầu, chọn một trong {hook}; validNumbers) và `canh.json` theo tài liệu KHUÔN the_ke.
- canh.json khai đủ "chu_de", "khong_khi", "anh" (từng ảnh: câu, 1 vật chính, từ khoá tiếng Anh, ý, điều cấm). Cảnh cuối là "moi_nhom" cho câu mời. Không khai cú, trò, búa.
- TỰ SOÁT trước khi nộp: đi từng câu một, câu nói về vật hay việc gì, lúc đó trên hình có đúng thứ ấy không. Câu nào lệch thì sửa cảnh, đừng sửa lời.
- Kiểm bằng `--validate` tới khi hết lỗi. Bước sau máy tự lấy ảnh, chọn nhạc, tự kiểm rồi dựng luôn.
BẢNG NGUỒN của lời:
{nguon}"""


def _locked_lines(lk: dict, nar: dict | None) -> str:
    """lời đã khoá, câu dài cắt sẵn thành cụm vừa khung phụ đề"""
    out, n = [], 0
    for p in (nar or {}).get("parts") or [{"part": "than", "cau": lk.get("cau", [])}]:
        out.append(f"[{p['part']}]")
        for c in p["cau"]:
            for k, cum in enumerate(CC.chia(c)):
                n += 1
                out.append(f"{n}. {'↳ ' if k else ''}{cum}")
    return "\n".join(out)


def ep_lines(ep_json: Path) -> list[str]:
    ep = json.loads(ep_json.read_text(encoding="utf-8-sig"))
    return [ph.get("text", "") for seg in ep.get("segments", []) for ph in seg.get("phrases", [])]


def loi_moi_vong_moi(r: "Run"):
    """Sếp duyệt lời khác lời đã dựng: gỡ khoá cũ, cất các lần chấm của lời cũ sang bên (video cũ không được lấy làm bản tốt nhất cho lời mới)"""
    r.s.setdefault("unlocks", []).append(r.s.pop("locked_sha"))
    for k in ("word_change_needed", "fixed_after_qc", "gate_fixes", "khung_fixes", "hop_fixes", "final_moi", "dung_som", "loi_canh_con", "luat_fixes", "loi_khung", "pending_gate_fix", "gate_fix_from", "gate_word_only", "locked_word_notes", "last_candidate", "tra_hinh"):
        r.s.pop(k, None)
    if r.s.get("qc"):
        cu = r.out / "rounds"
        moi = cu.with_name(f"rounds.loi-cu-{datetime.now():%Y%m%d-%H%M%S}")
        if cu.exists():
            cu.rename(moi)
        r.s.setdefault("qc_loi_cu", []).extend({**q, "mp4": str(moi / Path(q["mp4"]).name)} for q in r.s["qc"])
        r.s["qc"] = []
    if (f := (getattr(r, "out", None) or Path("/khong_co")) / "qc" / "hop_cau" / "hop_cau.json").exists():  # lời mới thì được soát hình lại từ đầu
        f.replace(f.with_name(f"hop_cau.loi-cu-{datetime.now():%Y%m%d-%H%M%S}.json"))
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
            stop(r, 11, "lời đã khoá còn lỗi chỉ sửa được bằng cách đổi lời", "\n".join(xau) + f"\nSửa ở episodes/{r.id}/narration.md rồi --resume, duyệt lời lại.")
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
    task = (SCRIPT_TASK_CU_GA if getattr(r, "cu_ga", False) else SCRIPT_TASK_CU_KE if getattr(r, "cu_ke", False) else SCRIPT_TASK_THE_KE if getattr(r, "the_ke", False) else SCRIPT_TASK_V6 if getattr(r, "v6", False) else SCRIPT_TASK_V5 if getattr(r, "v5", False) else SCRIPT_TASK).format(head=head, sha=lk["sha"], id=r.id, loi=_locked_lines(lk, nar), hook=" | ".join(MO["kieu"]), nguon=nguon)
    if (getattr(r, "v6", False) or getattr(r, "v5", False)) and how == "viết mới":  # tập có sẵn file cảnh thì giữ kiểu búa đã ghi trong dữ liệu của nó
        r.s["bua_dau"] = True
        r.save()
    r.s["chia_cum"] = True  # file cảnh làm theo cụm: dat_cum() đánh dấu "noi"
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
              "date": datetime.now().strftime("%Y-%m-%d"), "verdict": "QUA",
              "summary": f"kịch bản làm từ lời thuyết minh đã khoá sha {lk['sha']} ({lk.get('approved_by')}); C0 Neon trên lời: "
                         f"{nrv.get('neon_file', '-')}; C0 nhẹ máy: chữ khớp 100 %, số trên thẻ có nguồn",
              "sentences": [{"n": i, "text": t, "ok": True, "issues": []} for i, t in enumerate(lines, 1)]}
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


def hinh_that_md(r: Run) -> list[str]:
    """số hình thật của bản dựng gần nhất (cổng HINH_THAT), mọi khuôn"""
    f = r.out / "qc" / "qa_report.json"
    g = (json.loads(f.read_text(encoding="utf-8")).get("gates") or {}).get("HINH_THAT") if f.exists() else None
    nho = ((json.loads(f.read_text(encoding="utf-8")).get("gates") or {}).get("S5_safe") or {}).get("chi_tiet") or "" if f.exists() else ""
    return ([f"- **Hình thật:** {g['chi_tiet']}"] if g else []) + ([f"- **Chữ nhỏ (nhắc, không chặn):** {nho}"] if "NHẮC" in nho else [])


def write_report(r: Run, stopped: str = ""):
    import asset_tap
    if isinstance(getattr(r, "so", None), DM.So):
        chi_them(r)
    qcs = r.s.get("qc", [])
    best, ban, chot = ban_tot_nhat(r), dat_ten_ban(r), ket_luan(r)
    L = [f"# BÁO CÁO make_episode — {r.id}", f"- Lúc: {datetime.now():%Y-%m-%d %H:%M} · tổng thời gian luồng: {r.s.get('elapsed_sec', 0) / 60:.1f} phút"
         f" · lượt gọi AI: Neon {r.s['ai_calls']['neon']}, Claude {r.s['ai_calls']['opus']}"
         + (f" (~${r.s.get('opus_cost_usd', 0):.2f})" if r.s.get("opus_cost_usd") else "")]
    L += [f"- **{chot}**"] if chot else []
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
    cc = r.s.get("claude_calls", [])
    if cc:
        L.append("- Claude: " + ", ".join(f"{c['name']} {c['model']} ${c['usd'] or 0:.2f}" for c in cc))
    anh = asset_tap.da_chi(r.ep_json)
    L.append(f"- **Tổng chi ước:** ~${(r.s.get('opus_cost_usd') or 0) + anh:.2f} (Claude ~${r.s.get('opus_cost_usd') or 0:.2f}, ảnh AI ~${anh:.2f}; Neon không báo tiền)"
             + (f" · trần VH_CAP_USD {CAP_USD:g}" if CAP_USD < float("inf") else " · không đặt trần"))
    if not qcs and r.s.get("last_candidate"):
        L.append(f"- Bản ứng viên (cổng máy trượt {r.s.get('gate_fail')}, chưa chấm Neon): file://{r.s['last_candidate']}")
    if best and not best["pass"]:
        L += ([f"- **{r.s['dung_som']['vi_sao']}**"] if r.s.get("dung_som") else []) + [f"- Mục kéo điểm của bản tốt nhất: {muc_keo(best) or 'không có điểm từng phần'}"]
    if best:
        verdict = "ĐẠT" if best["pass"] else "CHƯA ĐẠT"
        L += [f"- **Bản tốt nhất:** lần QC {best['round']} — {best.get('nguoi_cham', 'Neon')} {best['diem']}/100 ({best.get('ket_luan')}), mở đầu {best.get('mo_dau', '?')}/{CHAM['phan'][CHAM['mo_dau']]}, mục phụ {best.get('muc_phu')}, "
              f"cổng máy {'qua' if best['gates_ok'] else 'TRƯỢT'} → **{verdict}**",
              f"- Video: file://{best['mp4']}",
              f"- Bảng ảnh 1 khung/giây: file://{Path(best['mp4']).with_name(f'r{best['round']}_contact_1s.jpg')}",
              (f"- FINAL (qua cổng máy, chấm đạt): file://{r.out / f'{r.id}-FINAL.mp4'}" if best["pass"] and best["gates_ok"] and not thu_nghiem(r)
               else f"- FINAL: KHÔNG có (chưa đủ {CHAM['dat']} điểm hoặc còn lỗi chặn) — bản để xem: file://{ban or best['mp4']}" if best["gates_ok"] and not thu_nghiem(r)
               else f"- FINAL: KHÔNG có ({asset_tap.khong_final(r.ep_json)}) — video trên chỉ để xem" if best["gates_ok"]
               else "- FINAL: KHÔNG có (cổng máy trượt) — video trên là bản ứng viên"),
              f"- **Chưa đăng:** chờ Sếp xem và duyệt trước khi đăng (lần duyệt 2/2). Ngay trước khi đăng chạy `make_episode.py --id {r.id} --kiem-truoc-dang`"]
        for k in CHAM["can_bang_chung"]:
            bc = [f"{x.get('giay')}s {x.get('thay')}" for x in ((best.get("bang_chung") or {}).get(k) or []) if isinstance(x, dict)]
            if bc:
                L.append(f"- Phần {k}: {(best.get('diem_phan') or {}).get(k)}/{CHAM['phan'][k]} · " + "; ".join(bc))
        L += bao_doi_chieu(best)
        if h := best.get("hop"):
            L += ["", "## Soát hình đúng câu trên bản này (chỉ báo, không sửa thêm)"] + ([f"- **Chưa soát được:** {h['hong']}"] if h["hong"] else [f"- {x}" for x in h["loi"]] or [f"- cả {h['so_cau']} câu có hình đúng ý"])
        if best["issues"]:
            L += ["", f"## Điểm còn tồn đọng ({best.get('nguoi_cham', 'Neon')}, bản tốt nhất)"] + [f"- {x.get('giay')}s: {x.get('loi') or x.get('mo_ta')}"
                                                                      + (f" → {x['de_xuat']}" if x.get("de_xuat") else "") for x in best["issues"]]
        if any("số liệu" in str(x.get("loi")) or "bản quyền" in str(x.get("loi")) for x in best["issues"]):
            L.append("\n**KHÔNG ĐĂNG** — còn lỗi số liệu / bản quyền.")
    L += [f"- Bước {x['buoc']} đổi hình ở câu không bị nêu, máy đã trả lại: {', '.join(x['tra'])}" for x in r.s.get("tra_hinh", [])]
    L += hinh_that_md(r)
    L += nghe_lai_md(r)
    L += DM.bang_md(r.so) if isinstance(getattr(r, "so", None), DM.So) else []
    L += ["", "## Các lần QC"] + [f"- lần {q['round']} ({q.get('nguoi_cham', 'Neon')}): {q['diem']} điểm, {q.get('ket_luan')}, cổng máy {'qua' if q['gates_ok'] else 'trượt'}{', **BỎ PHIẾU** (' + q['bo'] + '), chấm lại, vẫn tính là 1 lần chấm' if q.get('bo') else ''}, "
                                  f"{q['sec']:.0f} s · file://{q['mp4']}" for q in qcs]
    L += ["", "## Thời gian từng bước", "| Bước | Giây | Ghi chú |", "|---|---:|---|"] + \
         [f"| {s['step']} | {s['sec']:.0f} | {s.get('note', '')} |" for s in r.s["steps"]]
    (r.mk / "BAO_CAO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n" + "\n".join(L))
    if chot:
        print("\n" + chot)


# ---------------------------------------------------------------- main flow
def chon_khuon(r, khuon: str | None) -> None:
    """khuôn của tập: tập đã có episode.json giữ khuôn của nó (kể cả khuôn cũ, để dựng lại); tập mới không khai thì v6 (Sếp duyệt 27/12/2026: khuôn cũ đã ngừng)"""
    if khuon:
        if r.ep_json.exists() and khuon_tap(r.ep_json) != khuon:
            sys.exit(f"[MAKE] {r.id} đã có episode.json khuôn {khuon_tap(r.ep_json) or 'cũ'} — khuôn {khuon} chỉ dùng cho tập mới")
        r.s["khuon"] = khuon
    elif not r.ep_json.exists() and not r.s.get("khuon"):
        r.s["khuon"] = KHUON_V6
        print(f"[MAKE] tập mới không khai --khuon: dùng khuôn {KHUON_V6} (docs/KHUON_V6.md). Khuôn khác: --khuon {' | '.join([*HO_V6[1:], KHUON_MOI])}")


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
    ap.add_argument("--loi", type=Path, metavar="FILE.txt", help="lời viết sẵn ở ngoài (chỉ lời đọc, đoạn cách nhau một dòng trống): nạp nguyên từng chữ, bỏ bước viết, vẫn soát và chờ duyệt")
    ap.add_argument("--kiem-truoc-dang", action="store_true", help="kiểm lại nguồn của lời đã khoá ngay trước khi đăng: chỉ báo ĐẠT hay CÓ THAY ĐỔI (mã 13), không sửa gì")
    ap.add_argument("--by", default=os.environ.get("VH_NGUOI") or "Sếp", help="tên người duyệt lời (kèm --approve-narration)")
    ap.add_argument("--khuon", choices=[*HO_V6, KHUON_MOI], help="tập MỚI: v6 (docs/KHUON_V6.md); v5, Cú Soi Ảnh, kể bằng ảnh lớn (docs/KHUON_V5.md); cu_ga, kể chuyện hai nhân vật (docs/KHUON_CU_GA.md); cu_ke, một mình cú kể chuyện (docs/KHUON_CU_KE.md); the_ke, thẻ thông tin không có cú (docs/KHUON_THE_KE.md); không khai = v6. Khuôn cũ đã ngừng, chỉ còn để dựng lại tập đã có episode.json")
    ap.add_argument("--kenh", choices=KE.cac_bo(), help="khuôn the_ke: bộ nhận diện của tập (tên kênh, nhóm, màu) trong config/kenh.json; không khai = mặc định")
    ap.add_argument("--chu-ky", help="khuôn cu_ga: câu chữ ký cuối bài của riêng tập này; không ghi = câu mặc định của khuôn")
    ap.add_argument("--approve-asset", action="store_true", help="lệnh cũ, không còn cần: luồng tự khoá asset khi máy tự kiểm đạt")
    ap.add_argument("--plan", help="JSON kế hoạch series cho tập (make_batch.py: bgm, bộ cảnh)")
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
        sys.exit("[MAKE] thiếu VH_MODE: đặt VH_MODE=run (chạy thật) hoặc VH_MODE=edit (chạy thử), xem README.md")
    if a.loi and not a.loi.is_file():
        ap.error(f"--loi: không thấy file {a.loi}")
    if a.kiem_truoc_dang:
        sys.exit(kiem_truoc_dang(a.id))
    if a.approve_narration:
        ok, msg = nr.approve(ROOT / "episodes" / a.id, a.by)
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
    if a.resume and not (a.topic or (ROOT / "episodes" / a.id).is_dir() or (vh_paths.out_root() / a.id).is_dir()):  # gõ nhầm mã: báo trước khi tạo thư mục nào
        print(f"[MAKE] DỪNG (2): không có tập {a.id!r} để chạy tiếp. Kiểm lại --id, hoặc làm tập mới bằng --topic và --series")
        sys.exit(2)
    r = Run(a.id, a.resume)
    r.dry_warn, r.no_fix, r.loi_file = a.dry_warn, a.no_fix, a.loi.resolve() if a.loi else None
    chon_khuon(r, a.khuon)
    if a.chu_ky:
        if not r.cu_ga:
            ap.error("--chu-ky chỉ dùng cho khuôn cu_ga")
        r.s["chu_ky"] = a.chu_ky
    if a.kenh:
        if not r.the_ke:
            ap.error("--kenh chỉ dùng cho khuôn the_ke")
        r.s["kenh"] = a.kenh
        if r.ep_json.exists():
            ghi_kenh(r)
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
            if r.loi_file:
                soat_loi_som(r, r.loi_file)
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
    # narration.json) chạy luồng cũ: 2 write -> 3 C0.
    if nr.load(r.ep_dir) is not None or not r.ep_json.exists() or r.loi_file:
        narration_step(r)  # DỪNG (9) tới khi Sếp khoá lời
        if a.until == "narration":
            write_report(r, stopped="dừng theo --until narration (lời đã khoá)")
            sys.exit(0)
        r.cap_time()
        giong_som(r)
        r.cap_time()
        t0 = time.time()
        how = script_step(r)
        dat_cach_doc(r)
        r.step("2 kịch bản từ lời đã khoá (Opus): chia cảnh, thẻ, ảnh, hiệu ứng", time.time() - t0, how)
        r.done("write")
    else:
        # 2 write (luồng cũ)
        if not r.is_done("write"):
            t0 = time.time()
            errs = [e for e in validate(r.ep_json) if not e.startswith("cảnh báo")]
            if errs and a.no_fix:
                print("[VALIDATE] (--no-fix, chỉ báo):\n- " + "\n- ".join(errs))
            elif errs:
                writer(r, "episode.json đã có nhưng còn lỗi kiểm tự động, sửa hết:\n- " + "\n- ".join(errs), "write_fix")
            r.step("2 kịch bản + file cảnh (Opus)", time.time() - t0, "dùng lại episode.json có sẵn")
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
        if r.s.get("dung_som"):
            if r.s["dung_som"]["canh"] == dau_canh(r):
                break
            r.s.pop("dung_som")  # người đã sửa file cảnh: dựng và chấm bản đó, không gọi máy sửa đè lên
            r.s["fixed_after_qc"] = len(r.s["qc"])
        if r.s["qc"] and r.s["qc"][-1].get("bo"):  # lượt trước dừng ngay sau khi bỏ phiếu: chấm lại đúng video đó, không sửa theo phiếu đã bỏ
            cu = r.s["qc"][-1]
            n, q = cham(r, n + 1, Path(cu["mp4"]), cu["gates_ok"], min(a.max_qc, CAP_QC))
            mo_dau_het_cach(r, het_luot=n >= min(a.max_qc, CAP_QC))
            continue
        if r.s.get("pending_gate_fix") and r.s.get("gate_fix_from") not in (None, dau_canh(r)):
            r.s[so_sua(r)[0]] = r.s.get(so_sua(r)[0], 0) + 1  # lượt sửa trước đã ghi file rồi mới dừng (trần tiền, tắt máy): dựng lại luôn, không trả tiền sửa lần nữa
            r.s["pending_gate_fix"] = False
            r.s.pop("gate_fix_from")
            r.save()
        if r.s.get("pending_gate_fix"):
            if a.no_fix or r.s.get(so_sua(r)[0], 0) >= so_sua(r)[1]:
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
            if a.no_fix or not k6 or r.s.get("luat_fixes", 0) >= CAP_KHUNG:
                stop(r, 7, f"file cảnh phạm luật khuôn v6 sau khi có giọng thật (rc {rc})", "\n".join(k6))
            r.s["luat_fixes"] = r.s.get("luat_fixes", 0) + 1
            writer(r, "Đã có giọng thật, file cảnh phạm luật khuôn. Sửa canh.json (mốc hoặc trò, KHÔNG đổi lời):\n- " + "\n- ".join(k6), f"khuon_fix{r.s['luat_fixes']}")
            r.step("6b Opus sửa cảnh theo giọng thật", 0.0, "; ".join(k6)[:200])
            continue
        if not r.v6 and rc == 3:  # compose_scene: từ 120 giây trở lên, chưa dựng gì
            stop(r, 7, QUA_DAI, f"Xem {lg}")
        if r.v6 and rc == 3:  # dung_v6.ASSET_TRUOT: chưa dựng gì, đừng lấy bản ứng viên cũ ra chấm
            stop(r, 7, f"asset không đạt máy tự kiểm lúc dựng, xem {r.mk / 'build.log'}")
        if rc == soat_khung.TRUOT:  # khung tĩnh đã có lỗi hình: chưa dựng cả bài, sửa file cảnh trước
            r.s["pending_gate_fix"], r.s["loi_khung"], r.s["gate_fail"] = True, True, gate_failures(r)[1]
            r.step("6a soát khung tĩnh trước khi dựng", time.time() - t0, "TRƯỢT " + ", ".join(r.s["gate_fail"]))
            print(f"[MAKE] khung tĩnh có lỗi {r.s['gate_fail']} -> sửa file cảnh, chưa dựng cả bài")
            r.cap_time()
            continue
        gates_ok = rc == 0
        r.step("6 render + nhạc + cổng máy", time.time() - t0, "cổng qua" if gates_ok else f"cổng TRƯỢT (rc {rc})")
        mp4 = r.out / f"{r.id}-FINAL.mp4" if gates_ok and not thu_nghiem(r) else r.out / "_work" / f"{r.id}-candidate.mp4"
        if not mp4.exists():
            stop(r, 7, f"không có video sau render (rc {rc}, xem {r.mk / 'build.log'})")
        if not gates_ok and not a.qc_on_gate_fail:
            r.s["pending_gate_fix"], r.s["loi_khung"] = True, False
            r.s["last_candidate"] = str(mp4)
            r.s["gate_fail"] = gate_failures(r)[1]
            r.save()
            print(f"[MAKE] cổng máy trượt {r.s['gate_fail']} -> sửa + dựng lại, KHÔNG gọi Neon")
            r.cap_time()
            continue
        r.s["pending_gate_fix"] = False
        r.s["final_moi"] = r.s.get("final_moi") or mp4.name.endswith("-FINAL.mp4")
        n, q = cham(r, n + 1, mp4, gates_ok, min(a.max_qc, CAP_QC))
        dat_ten_ban(r)  # chưa đạt thì bỏ tên FINAL ngay, kể cả khi lệnh bị tắt giữa chừng
        mo_dau_het_cach(r, het_luot=n >= min(a.max_qc, CAP_QC))
        if q["pass"] or n >= min(a.max_qc, CAP_QC) or a.no_fix:
            break
        if (vi := khong_tang(r)):
            r.s["dung_som"] = {"canh": dau_canh(r), "vi_sao": vi}
            r.save()
            print(f"[MAKE] {vi}")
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
    best = ban_tot_nhat(r)
    if best is not qcs[-1]:
        print(f"[MAKE] lấy bản lần {best['round']} (điểm cao nhất {best['diem']})")
    dat_ten_ban(r)
    if best["pass"] and (ROOT / "scripts" / "anti_repeat.py").exists() and not a.no_fix and not r.v6:  # v6: qa_v6.py đã ghi
         # dấu vân tay cho các tập sau
        sh([PY, ROOT / "scripts" / "anti_repeat.py", "write", r.id])
    r.done("finished", True)
    r.save()
    write_report(r)
    sys.exit(0 if best["pass"] else 1)


if __name__ == "__main__":
    main()

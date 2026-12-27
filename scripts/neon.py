#!/usr/bin/env python3
"""
neon.py — gọi Neon (gemini-4-neon-*, mức theo từng bước — STEP_MODELS — qua `agy --print`) làm NGƯỜI KIỂM, trả JSON.

"Claude làm, Neon kiểm" (docs/QUY_TRINH_CHUAN.md mục 1b). Neon chỉ thấy các file được đưa vào thư mục tạm
(chấm mù: KHÔNG đưa kết quả/điểm của bên kia vào).

  python scripts/neon.py --id <id> --name cham_mu --prompt-file p.txt --file a.txt --file b.txt
  python scripts/neon.py --id <id> --name chu_de --prompt "..." --timeout 1500

- Thư mục tạm: $VH_HOME/tmp/neon/<id>/<name>_<ts>/ (chỉ chứa prompt.txt + file được --file).
- Lưu: outputs/<id>/qc/neon/<name>_<ts>.prompt.txt | .raw.json | .err.txt | .json (JSON đã tách) | .meta.json
- In ra stdout đường dẫn .json + số giây. Thoát:
    0 = có JSON; 3 = Neon trả lời nhưng không tách được JSON (xem .raw.json);
    4 = lỗi đăng nhập / hạn mức / Keychain (in NGUYÊN VĂN, không lách — báo Sếp); 5 = lỗi khác của agy.
- Trong luồng video, bước nào cũng gọi qua hoi_buoc(): hết hạn mức thì tự sang model dự phòng (docs/MODEL_DU_PHONG.md).
- Chỉ chạy trong phiên Orca trên M4 (agy cần Keychain của phiên macOS).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
import doi_model as DM  # noqa: E402  bảng model từng bước + phân loại lỗi
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

ROOT = Path(__file__).resolve().parent.parent
VH_HOME = Path(os.environ.get("VH_HOME", "/Users/ViralHub-Universe"))
MODEL = DM.model("neon")["id"]  # mặc định khi gọi tay (--model đổi được); luồng video chỉ dùng mức Medium (Sếp chốt 20/12/2026)
# Tên model lấy ở config/model_buoc.json; mỗi bước vẫn có 1 biến môi trường để đổi tạm khi chạy thử.
STEP_MODELS = {"topics": ("VH_NEON_MODEL_TOPICS", MODEL), "research": ("VH_NEON_MODEL_RESEARCH", MODEL), "c0": ("VH_NEON_MODEL_C0", MODEL), "qc": ("VH_NEON_MODEL_QC", MODEL)}
BUOC = {"topics": "gom_chu_de", "research": "nghien_cuu", "c0": "soat_loi", "qc": "cham_video"}  # tên bước trong config/model_buoc.json


def model_for(step: str) -> str:
    env, default = STEP_MODELS[step]
    return os.environ.get(env) or default

JSON_TAIL = ("\n\nCHỈ trả về MỘT khối JSON hợp lệ (không markdown, không lời dẫn). "
             "Tất cả các file cần thiết nằm trong thư mục làm việc hiện tại.")


def extract_json(text: str):
    t = (text or "").strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    try:
        return json.loads(t)
    except Exception:
        pass
    for o, c in (("{", "}"), ("[", "]")):
        i, j = t.find(o), t.rfind(c)
        if i != -1 and j > i:
            try:
                return json.loads(t[i:j + 1])
            except Exception:
                continue
    return None


def vo_agy(so: str) -> dict:
    """lớp vỏ JSON mà `agy --output-format json` in ra. Đọc thẳng trước: extract_json đi tìm khung ```json, mà khung đó nằm TRONG câu trả lời nên hỏng cả lớp vỏ"""
    try:
        d = json.loads(so)
    except (ValueError, TypeError):
        d = extract_json(so)
    return d if isinstance(d, dict) else {}


def run(ep_id: str, name: str, prompt: str, files: list[Path], timeout: int = 1500,
        schema: str | None = None, add_json_tail: bool = True, model: str | None = None) -> tuple[int, dict]:
    DM._cam_goi()
    DM._chan_da_tat("agy")
    model = model or MODEL
    ep_id = Path(ep_id).name  # accept episodes/<id> too
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    work = VH_HOME / "tmp" / "neon" / ep_id / f"{name}_{ts}"
    work.mkdir(parents=True, exist_ok=False)
    for f in files:
        shutil.copy2(f, work / f.name)
    full = prompt + (JSON_TAIL if add_json_tail else "")
    (work / "prompt.txt").write_text(full, encoding="utf-8")
    out_dir = vh_paths.out_root() / ep_id / "qc" / "neon"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = out_dir / f"{name}_{ts}"
    Path(f"{stem}.prompt.txt").write_text(full, encoding="utf-8")

    cmd = ["agy", "--model", model, "--add-dir", str(work), "--print-timeout", f"{max(30, timeout - 30)}s",  # agy tự báo quá giờ trước khi bị cắt
           "--output-format", "json"]
    if schema:
        cmd += ["--json-schema", schema]
    cmd += [f"--print={full}"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=timeout)
        rc, so, se = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        rc, so, se = 124, (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT"
    secs = round(time.time() - t0, 1)
    Path(f"{stem}.raw.json").write_text(so or "", encoding="utf-8")
    Path(f"{stem}.err.txt").write_text(se or "", encoding="utf-8")

    raw = vo_agy(so)
    resp_text = raw.get("response", "") if isinstance(raw, dict) else ""
    status = raw.get("status") if isinstance(raw, dict) else None
    meta = {"id": ep_id, "name": name, "model": model, "seconds": secs, "returncode": rc, "status": status,
            "files": [f.name for f in files], "workdir": str(work),
            "usage": raw.get("usage") if isinstance(raw, dict) else None,
            "agy_duration_seconds": raw.get("duration_seconds") if isinstance(raw, dict) else None}
    parsed = extract_json(resp_text) if resp_text else None
    if parsed is not None:
        Path(f"{stem}.json").write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
        code = 0
    elif rc != 0 or status not in (None, "SUCCESS"):
        # chỉ xét phần báo lỗi, không xét câu trả lời (lời video cũng hay có chữ "đăng nhập", "hạn mức")
        chu = f"{se or ''}\n{(raw.get('error') or '') if isinstance(raw, dict) else so or ''}".strip()
        meta["error_verbatim"] = chu[-4000:]
        meta["loai_loi"] = DM.QUA_GIO if rc == 124 else DM.loi_agy(DM.model("neon"), chu).loai
        code = 4 if meta["loai_loi"] in (DM.HET, DM.DANG_NHAP, DM.BI_KHOA) else 5
    else:
        code = 3
    meta["exit"] = code
    Path(f"{stem}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return code, {"stem": str(stem), "seconds": secs, "parsed": parsed, "meta": meta, "text": resp_text}


def hoi_buoc(step: str, ep_id: str, name: str, prompt: str, files: list[Path], timeout: int = 1500, so=None, rieng=None, khi_xong=None) -> dict:
    """1 lượt của bước (khoá STEP_MODELS), tự chuyển model theo bảng (doi_model.py). Trả như run()[1], thêm "model" = khoá model thật đã trả lời.
    Ném DungModel khi phải dừng. rieng(m) -> (prompt, files) riêng cho model đó; khi_xong(m, kq) gọi sau mỗi lượt xong (ghi tiền)."""
    from proc_slot import slot

    def lam(m):
        p, fs = rieng(m) if rieng else (prompt, files)
        if m.khoa == "neon":
            with slot("neon"):  # ≤ VH_NEON_MAX lượt agy cùng lúc trên máy
                code, r = run(ep_id, name, p, fs, timeout=timeout, model=model_for(step))
            if code in (4, 5):
                raise DM.LoiModel(r["meta"].get("loai_loi") or DM.LA, r["meta"].get("error_verbatim") or f"agy thoát {code}")
            r["id_that"] = r["meta"].get("model")
        else:
            kq = DM.hoi(m, p + JSON_TAIL, name, ep_id, fs, web=step in ("topics", "research"), timeout=timeout)
            stem = vh_paths.out_root() / Path(ep_id).name / "qc" / "neon" / f"{name}_{m.khoa}_{datetime.now():%Y%m%d-%H%M%S}"
            stem.parent.mkdir(parents=True, exist_ok=True)
            Path(f"{stem}.raw.json").write_text(kq.get("raw") or kq["text"], encoding="utf-8")
            if kq["parsed"] is not None:
                Path(f"{stem}.json").write_text(json.dumps(kq["parsed"], ensure_ascii=False, indent=2), encoding="utf-8")
            r = {**kq, "stem": str(stem), "seconds": kq["sec"], "meta": {"model": kq["id_that"] or m["id"], "usage": kq["usage"], "workdir": kq["workdir"]}}
        if khi_xong:
            khi_xong(m, r)
        if r["parsed"] is None:
            e = DM.LoiModel(DM.LA, f"trả lời không có JSON, xem {r['stem']}.raw.json")
            e.usd = r.get("usd")
            raise e
        return {**r, "model": m.khoa}
    return DM.chay_buoc(BUOC[step], lam, so=so, ten=name)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", required=True, help="episode id -> outputs/<id>/qc/neon/")
    ap.add_argument("--name", required=True, help="tên việc, vd cham_mu, c0, chu_de, mp4")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--prompt")
    g.add_argument("--prompt-file")
    ap.add_argument("--file", action="append", default=[], help="file Neon được xem (chép vào thư mục tạm)")
    ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--json-schema", default=None)
    ap.add_argument("--no-json-tail", action="store_true")
    ap.add_argument("--model", default=None, help=f"model agy (mặc định {MODEL}); bước của luồng: " + ", ".join(
        f"{k}={model_for(k)} (${v[0]})" for k, v in STEP_MODELS.items()))
    a = ap.parse_args()
    prompt = a.prompt if a.prompt is not None else Path(a.prompt_file).read_text(encoding="utf-8")
    files = [Path(f).resolve() for f in a.file]
    for f in files:
        if not f.is_file():
            sys.exit(f"không thấy file: {f}")
    code, r = run(a.id, a.name, prompt, files, a.timeout, a.json_schema, not a.no_json_tail, a.model)
    print(f"[NEON] {a.name}: exit {code}, {r['seconds']} s -> {r['stem']}.json")
    if code == 4:
        print("[NEON] LỖI ĐĂNG NHẬP/HẠN MỨC — nguyên văn:\n" + r["meta"].get("error_verbatim", ""), file=sys.stderr)
    elif code == 5:
        print("[NEON] agy lỗi — nguyên văn:\n" + r["meta"].get("error_verbatim", ""), file=sys.stderr)
    sys.exit(code)


if __name__ == "__main__":
    main()

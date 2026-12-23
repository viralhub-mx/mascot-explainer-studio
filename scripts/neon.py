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
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

ROOT = Path(__file__).resolve().parent.parent
VH_HOME = Path(os.environ.get("VH_HOME", "/Users/ViralHub-Universe"))
MODEL = "gemini-4-neon-medium"  # mặc định khi gọi tay (--model đổi được); luồng video chỉ dùng mức Medium (Sếp chốt 20/12/2026)
# Đợt 3 (Sếp chốt 20/12/2026): mỗi bước 1 biến cấu hình riêng. Tên model kiểm bằng `agy models`.
STEP_MODELS = {
    "topics": ("VH_NEON_MODEL_TOPICS", "gemini-4-neon-medium"),      # tìm chủ đề (topics.py)
    "research": ("VH_NEON_MODEL_RESEARCH", "gemini-4-neon-medium"),  # nghiên cứu chủ đề (research.py)
    "c0": ("VH_NEON_MODEL_C0", "gemini-4-neon-medium"),              # soát kịch bản C0 (make_episode.py)
    "qc": ("VH_NEON_MODEL_QC", "gemini-4-neon-medium"),              # chấm video K5 (make_episode.py)
}


def model_for(step: str) -> str:
    env, default = STEP_MODELS[step]
    return os.environ.get(env) or default
AUTH_PAT = re.compile(r"login|log in|sign in|signin|unauthori|unauthenti|keychain|quota|rate.?limit|resource.?exhausted|"
                      r"429|credential|not logged|đăng nhập|hạn mức", re.I)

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


def run(ep_id: str, name: str, prompt: str, files: list[Path], timeout: int = 1500,
        schema: str | None = None, add_json_tail: bool = True, model: str | None = None) -> tuple[int, dict]:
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

    cmd = ["agy", "--model", model, "--add-dir", str(work), "--print-timeout", f"{timeout}s",
           "--output-format", "json"]
    if schema:
        cmd += ["--json-schema", schema]
    cmd += [f"--print={full}"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=timeout + 120)
        rc, so, se = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        rc, so, se = 124, (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT"
    secs = round(time.time() - t0, 1)
    Path(f"{stem}.raw.json").write_text(so or "", encoding="utf-8")
    Path(f"{stem}.err.txt").write_text(se or "", encoding="utf-8")

    raw = extract_json(so) if so else None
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
        blob = f"{se}\n{so}"
        code = 4 if AUTH_PAT.search(blob) else 5
        meta["error_verbatim"] = (se or so or "").strip()[-4000:]
    else:
        code = 3
    meta["exit"] = code
    Path(f"{stem}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return code, {"stem": str(stem), "seconds": secs, "parsed": parsed, "meta": meta}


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

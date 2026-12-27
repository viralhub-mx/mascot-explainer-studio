#!/usr/bin/env python3
"""
script_review.py — CỔNG SOÁT KỊCH BẢN (trước khi dựng). Người soát là worker KHÁC người viết kịch bản.

  --prompt  : in ra lời giao việc cho người soát (kịch bản từng câu + BRIEF + danh sách từ VieNeu hay đọc sai),
              ghi kèm vào episodes/<id>/_review_prompt.md
  --check   : (build_episode.py gọi) đọc episodes/<id>/script_review.json và chặn nếu
                - không có file, hoặc verdict != "QUA"
                - script_sha khác mã của lời thoại hiện tại (kịch bản đã sửa sau khi soát -> soát lại)
                - reviewer trùng writer / để trống
              Tập "internalSample": true (mẫu nội bộ, không đăng) chỉ CẢNH BÁO.

script_review.json (người soát ghi):
{
  "script_sha": "<in ra bởi --prompt>",
  "writer": "<phiên/người viết>", "reviewer": "<phiên/người soát, khác writer>",
  "date": "YYYY-MM-DD",
  "verdict": "QUA" | "KHONG_QUA",
  "sentences": [ {"n": 1, "text": "...", "ok": true, "issues": [], "sources": ["link / căn cứ cho số & khẳng định"]} ],
  "cta_promise_ok": true, "repeated_ideas": [], "vieneu_hard_words": []
}
Usage: python scripts/script_review.py episodes/<id>/episode.json --prompt | --check
       python scripts/script_review.py episodes/<id>/scripts/<ban>.txt --prompt | --check   (trước khi Sếp duyệt lời)
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from script_lint import hard_word_hits  # noqa: E402

PROMPT = """# Soát kịch bản trước khi dựng — {ep_id}

Bạn là NGƯỜI SOÁT ĐỘC LẬP (không phải người viết). Chưa có phiếu QUA thì KHÔNG được dựng.
Mã lời thoại (script_sha): `{sha}` — ghi đúng mã này vào phiếu.

## Lời thoại từng câu
{sentences}

## Tài liệu kèm (BRIEF, nguồn số liệu)
{brief}

## Soát TỪNG CÂU — câu nào lỗi ghi rõ lỗi + cách sửa
1. **Số liệu & khẳng định**: mỗi con số, mỗi khẳng định sự thật phải có nguồn (link chính thức / văn bản / tính
   toán ghi rõ). Không có nguồn -> lỗi. Số chỉ là ví dụ minh hoạ -> trên hình phải ghi "VÍ DỤ".
2. **Lập luận đúng ngoài đời**: cách nền tảng vận hành thật (vd khách mua 3 món cùng 1 shop thì sàn gộp chung
   1 đơn hay tách đơn? phí tính trên đơn hay trên món?). Lập luận sai đời thật -> lỗi, dù câu nghe xuôi.
3. **Phép tính**: mọi phép cộng/trừ/nhân/chia nói trong câu hoặc vẽ trên thẻ phải đúng số học và đúng dấu.
4. **Lời hứa CTA đúng**: kênh có làm được điều hứa không (vd "tập sau" — đã có kế hoạch tập sau chưa).
5. **Không lặp ý**: hai câu nói cùng một ý -> gộp hoặc bỏ.
6. **Từ VieNeu hay đọc sai** (docs/GIONG_DOC.md mục 7) — kịch bản này đang có:
{hard}
   Câu có từ trên -> đề xuất từ thay (trừ khi tập đã thử giọng và Whisper nghe đúng — ghi bằng chứng).
7. **So sánh cùng loại**: hai vế VS/so sánh phải cùng đơn vị, cùng điều kiện.

## Trả kết quả
Ghi `episodes/{ep_id}/script_review.json` theo mẫu trong `scripts/script_review.py` (verdict "QUA" chỉ khi
mọi câu ok). Rồi người viết sửa -> mã lời thoại đổi -> soát lại.
"""


def spoken(ep: dict) -> list[str]:
    return [ph["text"] for seg in ep["segments"] for ph in seg["phrases"]]


def script_sha(ep: dict) -> str:
    return hashlib.sha1("\n".join(spoken(ep)).encode("utf-8")).hexdigest()[:12]


def load_episode(ep_path: Path) -> tuple[dict, Path]:
    """episode.json, or a script .txt (one spoken sentence per line, before episode.json exists).
    Returns (ep-like dict, episode folder). script_sha is identical when phrases[].text keep the same lines."""
    if ep_path.suffix == ".txt":
        lines = [ln.strip() for ln in ep_path.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
        folder = ep_path.parent.parent if ep_path.parent.name == "scripts" else ep_path.parent
        return {"id": folder.name, "segments": [{"phrases": [{"text": t} for t in lines]}]}, folder
    return json.loads(ep_path.read_text(encoding="utf-8-sig")), ep_path.parent


def make_prompt(ep_path: Path) -> str:
    ep, folder = load_episode(ep_path)
    lines = spoken(ep)
    brief_p = folder / "BRIEF.md"
    brief = brief_p.read_text(encoding="utf-8")[:6000] if brief_p.exists() else "(không có BRIEF.md — số liệu nào cũng phải tự nêu nguồn)"
    hits = hard_word_hits("\n".join(lines))
    hard = "\n".join(f"   - câu {h['line']}: '{h['word']}' (máy nghe thành {', '.join(h['heard_as'])}) -> thử: {', '.join(h['use_instead'])}"
                     for h in hits) or "   - (không có)"
    return PROMPT.format(ep_id=ep["id"], sha=script_sha(ep), sentences="\n".join(f"{i}. {t}" for i, t in enumerate(lines, 1)),
                         brief=brief, hard=hard)


def check(ep_path: Path) -> tuple[bool, str]:
    """(ok_to_build, message). Internal samples only warn."""
    ep, folder = load_episode(ep_path)
    sha = script_sha(ep)
    rp = folder / "script_review.json"
    problems = []
    if not rp.exists():
        problems.append(f"no {rp.relative_to(ROOT)} (run --prompt, give it to a reviewer who did not write the script)")
    else:
        r = json.loads(rp.read_text(encoding="utf-8"))
        if r.get("verdict") != "QUA":
            problems.append(f"verdict is {r.get('verdict')!r}, not 'QUA'")
        if r.get("script_sha") != sha:
            problems.append(f"review is for script {r.get('script_sha')}, current script is {sha} (script changed -> review again)")
        if not r.get("reviewer") or r.get("reviewer") == r.get("writer"):
            problems.append("reviewer missing or same as writer")
        bad = [s.get("n") for s in r.get("sentences", []) if not s.get("ok")]
        if bad:
            problems.append(f"sentences not ok: {bad}")
    if not problems:
        return True, f"script review QUA (sha {sha})"
    msg = "; ".join(problems)
    if ep.get("internalSample"):
        return True, f"WARNING internal sample, not published — script review: {msg}"
    return False, msg


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--prompt", action="store_true")
    g.add_argument("--check", action="store_true")
    a = ap.parse_args()
    p = Path(a.episode).resolve()
    if a.prompt:
        txt = make_prompt(p)
        (load_episode(p)[1] / "_review_prompt.md").write_text(txt, encoding="utf-8")
        print(txt)
        return
    ok, msg = check(p)
    print(("[SCRIPT-REVIEW] " if ok else "[SCRIPT-REVIEW BLOCKED] ") + msg)
    sys.exit(0 if ok else 6)


if __name__ == "__main__":
    main()

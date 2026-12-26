#!/usr/bin/env python3
"""
ai_style.py — danh sách cụm hay nghe ra văn máy (config/ai_style_patterns.json). CHỈ NHẮC (Sếp chốt 26/12/2026): dùng ở lượt đọc lại cả bài
(scripts/viet_loi.py) và ghi vào trang duyệt; không chặn gì, không sửa từng câu, không đưa vào đề viết.

  python scripts/ai_style.py <file lời .txt | episode.json | narration.json>       in các cụm bắt được
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "config" / "ai_style_patterns.json"
NUM_WORDS = {"hai", "ba", "bốn", "tư", "năm", "lăm", "sáu", "bảy", "tám", "chín", "mười", "mươi", "mốt", "trăm", "nghìn",
             "ngàn", "triệu", "tỷ", "tỉ", "linh", "lẻ", "rưỡi", "phần", "nửa"}  # "một" left out: mostly an article


def load_cfg() -> dict:
    return json.loads(CFG.read_text(encoding="utf-8"))


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", s).strip()


def scan(lines: list[str], cfg: dict | None = None) -> list[dict]:
    """every pattern hit, a reminder only -> {cau (1-based), id, match, why}"""
    cfg = cfg or load_cfg()
    out = []
    for i, line in enumerate(lines, 1):
        t = _norm(line)
        head = re.sub(r"^[\s\"'“”«»\-–—…]+", "", t).lower()
        for p in cfg["patterns"]:
            kind, pat = p["kind"], p["pattern"]
            m = None
            if kind == "start":
                if head.startswith(pat.lower()) and (len(head) == len(pat) or not head[len(pat)].isalnum() or not pat[-1].isalnum()):
                    m = t[: len(pat) + (len(t) - len(head))].strip()
            elif kind == "phrase":
                mm = re.search(r"(?<!\w)" + re.escape(pat) + r"(?!\w)", t, re.IGNORECASE)
                m = mm.group(0) if mm else None
            elif kind == "regex":
                mm = re.search(pat, t, re.IGNORECASE)
                m = mm.group(0) if mm else None
            if m:
                out.append({"cau": i, "id": p["id"], "match": m, "why": p["why"]})
    return out


def numbers(s: str) -> list[str]:
    """digits + Vietnamese number words of a sentence (sorted)"""
    t = _norm(s).lower()
    digits = re.findall(r"\d+(?:[.,]\d+)*", t)
    words = [w for w in re.findall(r"\w+", t) if w in NUM_WORDS]
    return sorted(digits + words)


def main():
    p = Path(sys.argv[1]) if len(sys.argv) == 2 else None
    if not p or not p.is_file():
        sys.exit(__doc__)
    txt = p.read_text(encoding="utf-8-sig")
    if p.suffix == ".json":
        d = json.loads(txt)
        lines = [c for x in d["parts"] for c in x["cau"]] if "parts" in d else [ph["text"] for s in d["segments"] for ph in s["phrases"]]
    else:
        lines = [x for x in txt.splitlines() if x.strip()]
    print("\n".join(f"câu {h['cau']}: «{h['match']}» ({h['why']})" for h in scan(lines)) or "không có cụm nào trong danh sách")


if __name__ == "__main__":
    main()

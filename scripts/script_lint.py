#!/usr/bin/env python3
"""
script_lint.py — Vietnamese Short-Form Spoken Script Linter (Khau 2)
Checks estimated VIDEO length (45 s to under 120 s; 45-60 s is preferred, longer is only a reminder) from the MEASURED reading speed of the voice in
config/voice_profile.json mục "giong_doc" (Quoc Thinh 4.4 từ/s, số tạm; Hải Đăng 4.46 + average pause per sentence + end hold),
no greetings in the hook, sentence length (<= 12w, last one <= 14w, config/bang_so.json "loi"), one re-hook every 20-25 s,
Vietnamese AI cliches,
and WARNS on words the VieNeu voice misreads (config/vieneu_hard_words.json, docs/VIENEU_TU_KHO.md) with replacements.
Accepts a .txt/.md script or an episode.json (lints the spoken phrases).
This is only an estimate: build_episode.py / compose_scene.py measure the real length after TTS and stop
from 120 s on. All numbers: config/bang_so.json, read through scripts/ngoai_le.py.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_style  # noqa: E402
import ngoai_le as NL  # noqa: E402
from bang_so import nhip_uoc  # noqa: E402
from vi_text import dem_ai  # noqa: E402

PROFILE_PATH = Path(__file__).resolve().parent.parent / "config" / "voice_profile.json"
PROFILE = json.loads(PROFILE_PATH.read_text(encoding="utf-8")) if PROFILE_PATH.exists() else {}
HARD_PATH = Path(__file__).resolve().parent.parent / "config" / "vieneu_hard_words.json"
HARD_WORDS = json.loads(HARD_PATH.read_text(encoding="utf-8"))["words"] if HARD_PATH.exists() else []


def hard_word_hits(text: str) -> list[dict]:
    """Words VieNeu misreads (docs/VIENEU_TU_KHO.md): whole-word match, case-insensitive, with suggestions."""
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        for hw in HARD_WORDS:
            for m in re.finditer(r"(?<!\w)" + re.escape(hw["word"]) + r"(?!\w)", line, flags=re.IGNORECASE | re.UNICODE):
                if any(ex.lower() in line.lower()[max(0, m.start() - len(ex)):m.end() + len(ex)] for ex in hw.get("except", [])):
                    continue
                hits.append({"line": i, "word": m.group(0), "heard_as": hw["heard"], "use_instead": hw["use"],
                             "context": line.strip()[:90]})
    return hits

HOOK_BANNED = ["xin chào", "chào các bạn", "hello", "hôm nay mình", "hôm nay tôi", "trong video này"]
CONTRAST_MARKERS = ["nhưng", "tuy nhiên", "ngược lại", "sai lầm", "sự thật", "vậy thì", "nhưng khoan", "tại sao", "?"]


def clean_spoken_text(raw: str) -> str:
    lines = []
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith(("#", "---", ">")):
            continue
        s = re.sub(r"\[[^\]]*\]", " ", s)
        s = re.sub(r"[*_`~]", "", s)
        s = re.sub(r"\s+", " ", s).strip()
        if s:
            lines.append(s)
    return "\n".join(lines)


def moc_cau(lines: list[str], wps: float | None = None) -> list[tuple[float, float]]:
    """giây bắt đầu, kết thúc ƯỚC của từng câu, cùng tốc độ với lint_script"""
    nhip, nghi = nhip_uoc()
    wps, t, out = wps or nhip, float(PROFILE.get("lead_sec", 0.18)), []
    for c in lines:
        het = t + (len(re.findall(r"\b\w+\b", c, flags=re.UNICODE)) + dem_ai(c)) / wps
        out.append((round(t, 1), round(het, 1)))
        t = het + nghi
    return out


def lint_script(text: str, wps: float | None = None, kh: NL.Khoang = NL.CU, ep: dict | None = None) -> dict:
    """kh = ngưỡng của tập (độ dài, số từ mỗi câu); ep = tập khai giọng nào thì ước theo giọng đó;
    bỏ trống = luật chung, giọng chính"""
    nhip, pause = nhip_uoc(ep)
    wps = wps or nhip
    tail = float(PROFILE.get("tail_hold_sec", 2.5)) + float(PROFILE.get("lead_sec", 0.18))
    lo_sec, hi_sec = map(float, kh.dai)
    cleaned = clean_spoken_text(text)
    words = re.findall(r"\b\w+\b", cleaned, flags=re.UNICODE)
    total_words = len(words)
    sentences = [p.strip() for p in re.split(r"(?<=[.!?…])\s+|\n+", cleaned) if len(p.strip()) > 1]
    est_sec = round((total_words + sum(map(dem_ai, sentences))) / wps + len(sentences) * pause + tail, 1) if total_words else 0.0
    # word range that fits the allowed length with this many sentences (for the message only)
    target_min = int((lo_sec - len(sentences) * pause - tail) * wps)
    target_max = int((hi_sec - len(sentences) * pause - tail) * wps)
    sent_lens = [len(re.findall(r"\b\w+\b", s, flags=re.UNICODE)) for s in sentences]
    long_sents = [{"index": i + 1, "words": w, "text": sentences[i]} for i, w in enumerate(sent_lens)
                  if w > (kh.cuoi if i == len(sent_lens) - 1 else kh.tieng[1])]

    hook_text = sentences[0] if sentences else ""
    hook_words = sent_lens[0] if sent_lens else 0
    hook_banned_hits = [b for b in HOOK_BANNED if b in hook_text.lower()]
    ai_hits = ai_style.scan(sentences)  # danh sách chung config/ai_style_patterns.json; mức "nhac" không trừ điểm
    cliche_hits, ai_nhac = ([h for h in ai_hits if (h["muc"] == "nhac") == n] for n in (False, True))
    hard_hits = hard_word_hits(cleaned)
    rehooks = sum(1 for s in sentences[1:] if any(m in s.lower() for m in CONTRAST_MARKERS))
    expected_rehooks = max(2, int(est_sec // NL.LOI["dai"]["giu_nguoi_xem_giay"][1]))  # cứ 20–25 giây một câu giữ người xem

    score = 100
    issues = []
    if est_sec < lo_sec:
        score -= 12
        issues.append(f"Qua ngan (~{est_sec}s < {lo_sec:.0f}s; {total_words} tu, can ~{target_min}-{target_max} tu o {wps} tu/s).")
    elif not NL.trong(est_sec, kh.dai):
        score -= 12
        issues.append(f"Qua dai (~{est_sec}s, khung {NL.doan_dai(kh.dai)}s; {total_words} tu, can ~{target_min}-{target_max} tu o {wps} tu/s).")
    elif NL.nhac_dai(est_sec, kh.dai):  # chỉ nhắc, không trừ điểm
        issues.append(f"(nhac) {NL.nhac_dai(est_sec, kh.dai)}. Chi viet dai khi noi dung can, om nhieu y thi tach tap.")
    if hook_banned_hits:
        score -= 20
        issues.append(f"Mo dau rao don: {hook_banned_hits}")
    if long_sents:
        score -= min(20, len(long_sents) * 6)
        issues.append(f"Co {len(long_sents)} cau dai > {kh.tieng[1]:g} tu (cau cuoi {kh.cuoi:g}).")
    if cliche_hits:
        score -= min(25, len(cliche_hits) * 8)
        issues.append("Mui van AI: " + ", ".join(f"cau {h['cau']} «{h['match']}»" for h in cliche_hits))
    if ai_nhac:
        issues.append("Tu hay mang van AI (chi nhac, nghia thuong thi giu): " + ", ".join(f"cau {h['cau']} «{h['match']}»" for h in ai_nhac))
    if rehooks < expected_rehooks:
        score -= 10
        issues.append(f"It nhip giu chan ({rehooks} < {expected_rehooks}).")

    if hard_hits:
        issues.append(f"Tu VieNeu hay doc sai ({len(hard_hits)}): " + ", ".join(
            f"'{h['word']}' -> {' / '.join(h['use_instead'])}" for h in hard_hits[:8]) + " (xem docs/VIENEU_TU_KHO.md)")
    score = max(0, score)
    return {
        "lint_score": score,
        "verdict": "PASS" if score >= 85 and not hook_banned_hits and not NL.qua_tran(est_sec, kh.dai) else "NEEDS_FIX",
        "total_words": total_words,
        "estimated_duration_sec": est_sec,
        "words_per_sec_used": wps,
        "word_range": [target_min, target_max],
        "avg_words_per_sentence": round(sum(sent_lens) / len(sent_lens), 1) if sent_lens else 0.0,
        "hook_words": hook_words,
        "ai_cliche_hits": [h["match"] for h in cliche_hits],
        "ai_nhac": [{"cau": h["cau"], "match": h["match"]} for h in ai_nhac],
        "rehook_beats": rehooks,
        "long_sentences": long_sents,
        "vieneu_hard_words": hard_hits,
        "issues": issues,
    }


def main():
    parser = argparse.ArgumentParser(description="Lint Vietnamese short-form spoken video scripts")
    parser.add_argument("script_file", help="Path to .txt or .md script file")
    args = parser.parse_args()
    p = Path(args.script_file)
    raw = p.read_text(encoding="utf-8-sig")
    kh, ep = NL.CU, None
    if p.suffix == ".json":  # episode.json / narration.json: lint the spoken phrases
        ep = json.loads(raw)
        loi = "parts" in ep
        raw = "\n".join([c for x in ep["parts"] for c in x["cau"]] if loi else [ph["text"] for seg in ep["segments"] for ph in seg["phrases"]])
        kh = NL.khoang(ep, True if loi else None)  # narration.json không ghi khuôn; ngoại lệ chỉ khuôn v6 mới khai
    res = lint_script(raw, kh=kh, ep=ep)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    for h in res["vieneu_hard_words"]:
        print(f"[CANH BAO] dong {h['line']}: '{h['word']}' VieNeu hay doc thanh {h['heard_as']} -> thay bang: {', '.join(h['use_instead'])}")


if __name__ == "__main__":
    main()

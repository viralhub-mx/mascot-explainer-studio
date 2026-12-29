#!/usr/bin/env python3
"""
vi_text.py — Vietnamese text helpers shared by the voice pipeline and QA gates.

- normalize_words(): lowercase, strip punctuation, apply brand aliases ("sô pi" -> "shopee").
- number_variants(): every common way a Vietnamese speaker reads a digit token
  ("21%" -> "hai mươi mốt phần trăm" / "hai mốt phần trăm", "1.200" -> "một nghìn hai trăm" / "một nghìn hai").
- wer_vs_script(): word error rate of an ASR transcript against the script, trying all number
  readings and keeping the best, so "4.200" is not counted as an error for "bốn nghìn hai".
- apply_pronunciation(): rewrite hard words before TTS (config/pronunciation_vi.json).
"""
import itertools
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRON_PATH = ROOT / "config" / "pronunciation_vi.json"

DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def load_pron(ep: dict | None = None, path: Path = PRON_PATH) -> dict:
    """từ điển chung. ep: tập đang làm, "asr_alias" trong episode.json của nó ({"máy chép ra": "chữ trong lời"}) nhập vào nhóm asr_alias_theo_loi,
    nên cũng chỉ có hiệu lực ở đúng vị trí lời có chữ đó"""
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for k in ("tts_rewrite", "asr_alias", "asr_alias_theo_loi"):
        d.setdefault(k, {})
    d["asr_alias_theo_loi"] = {**d["asr_alias_theo_loi"], **((ep or {}).get("asr_alias") or {})}
    return d


def loi_asr_alias(ep: dict) -> list[str]:
    """"asr_alias" của tập khai sai dạng, hoặc trỏ tới chữ không có trong lời (gõ nhầm thì alias im lặng không chạy)"""
    a = ep.get("asr_alias")
    if a is None:
        return []
    if not isinstance(a, dict) or not all(isinstance(v, str) and tokenize(k) and tokenize(v) for k, v in a.items()):
        return ["\"asr_alias\" phải có dạng {\"máy chép ra\": \"chữ trong lời\"}"]
    from chia_cau import cau_tron
    pron = load_pron()
    cau = [chuan(c, pron) for c in cau_tron(ep)]
    return [f"\"asr_alias\": lời không có chữ «{v}» (khai cho «{k}»)" for k, v in a.items() if not any(_co(c, chuan(v, pron)) for c in cau)]


# ---------------------------------------------------------------- "AI" đọc là "ây-ai" (Sếp dặn 26/12/2026), luật DUY NHẤT cho mọi giọng, mọi khuôn
_AI = re.compile(r"(?<!\w)A\.?I(?!\w)")
DOC_AI = ("ây-ai", "ai")


def ai_mo_ho(text: str) -> bool:
    """có "AI" mà nằm trong chuỗi từ 3 chữ viết hoa liền nhau, hoặc cả câu viết hoa: không biết là trí tuệ nhân tạo hay chữ "ai" tiếng Việt"""
    ws = re.findall(r"[^\W\d_]+", nfc(text))
    if "AI" not in ws or len(ws) < 2:
        return False
    day, nhom = [], []
    for w in ws + ["x"]:
        if w.isupper():
            nhom.append(w)
        else:
            day, nhom = day + [nhom], []
    return all(w.isupper() for w in ws) or any("AI" in n and len(n) >= 3 for n in day)


def doc_ai(text: str, cach: str | None = None) -> str:
    """chữ đưa cho máy đọc: từ riêng "AI" -> "ây-ai"; "ai" tiếng Việt và tên dính liền (OpenAI) giữ nguyên. Câu mơ hồ thì để nguyên, chờ người viết khai
    "docAI" cho câu đó (cach)"""
    text = nfc(text)
    return text if not cach and ai_mo_ho(text) else _AI.sub(cach or DOC_AI[0], text)


def dem_ai(text: str) -> int:
    """số từ "AI" đọc thành hai tiếng"""
    return 0 if ai_mo_ho(text) else len(_AI.findall(nfc(text)))


def loi_doc_ai(ep: dict) -> list[str]:
    """câu viết hoa có "AI" mà chưa khai cách đọc, hoặc khai sai"""
    ra, n = [], 0
    for ph in (p for sg in ep.get("segments", []) for p in sg.get("phrases", [])):
        n += 1
        c = ph.get("docAI")
        if c is not None and c not in DOC_AI:
            ra.append(f"câu {n}: \"docAI\" phải là {' hoặc '.join(DOC_AI)}, đang là {c!r}")
        elif c is None and ai_mo_ho(ph.get("text", "")):
            ra.append(f"câu {n}: «{ph['text'][:60]}» viết hoa nên không rõ «AI» đọc là «ây-ai» hay «ai»: viết thường câu đó, hoặc khai \"docAI\": \"ây-ai\" | \"ai\" cho câu trong episode.json")
    return ra


def loi_vieneu(ph: dict, pron: dict | None = None) -> str:
    """chữ đưa cho VieNeu đọc một câu"""
    c = ph.get("docAI")
    return doc_ai(ph["ttsText"], c) if ph.get("ttsText") else apply_pronunciation(doc_ai(ph["text"], c), pron)


LEXICON_PATH = ROOT / "config" / "tts_lexicon.json"


def load_lexicon() -> list[dict]:
    """config/tts_lexicon.json entries (when: always | fallback | avoid | info)"""
    if not LEXICON_PATH.exists():
        return []
    return [e for e in json.loads(LEXICON_PATH.read_text(encoding="utf-8")).get("entries", []) if e.get("match")]


def _tts_list(e: dict) -> list[str]:
    t = e.get("tts")
    return [x for x in (t if isinstance(t, list) else [t]) if x]


def _lex_apply(text: str, entries: list[dict], pick: int = 0) -> str:
    out = text
    for e in entries:
        alts = _tts_list(e)
        if alts:
            out = re.sub(e["match"], nfc(alts[min(pick, len(alts) - 1)]), out, flags=re.IGNORECASE)
    return out


def apply_pronunciation(text: str, pron: dict | None = None) -> str:
    """Whole-word, case-insensitive rewrite of words VieNeu tends to misread (TTS input only)."""
    pron = pron or load_pron()
    out = doc_ai(text)
    for src, dst in sorted(pron.get("tts_rewrite", {}).items(), key=lambda kv: -len(kv[0])):
        if src.startswith("_"):
            continue
        out = re.sub(rf"(?<!\w){re.escape(nfc(src))}(?!\w)", nfc(dst), out, flags=re.IGNORECASE)
    return _lex_apply(out, [e for e in load_lexicon() if e.get("when") == "always"])


def lexicon_fallback(text: str, words: list[str], pron: dict | None = None, tried: set | None = None) -> str | None:
    """next TTS text to try for a sentence whose words `words` were wrong in two reads: the lexicon entries
    (when 'fallback', or 'avoid' with spellings to try) matching those words, alternative k = k-th spelling in
    "tts" (a string or a list, tried in order); None when every spelling was tried or the lexicon has nothing"""
    ws = {dau_thanh(w.lower()) for w in words}
    hit = [e for e in load_lexicon() if e.get("when") in ("fallback", "avoid") and _tts_list(e)
           and (dau_thanh(e["word"].lower()).split(" (")[0] in ws or any(w in dau_thanh(e["word"].lower()) for w in ws))
           and re.search(e["match"], nfc(text), flags=re.IGNORECASE)]
    if not hit:
        return None
    tried = tried or set()
    base = apply_pronunciation(text, pron)
    for k in range(max(len(_tts_list(e)) for e in hit)):
        alt = _lex_apply(base, hit, pick=k)
        if alt not in tried and alt != base:
            return alt
    return None


def lexicon_hits(text: str) -> list[dict]:
    """entries whose pattern occurs in a spoken line (lint: 'avoid' blocks, 'fallback' warns)"""
    return [e for e in load_lexicon() if e.get("when") in ("avoid", "fallback") and re.search(e["match"], nfc(text), flags=re.IGNORECASE)]


def _read_0_99(n: int, colloquial: bool) -> list[list[str]]:
    if n < 10:
        return [[DIGITS[n]]]
    t, u = divmod(n, 10)
    if t == 1:
        head = ["mười"]
        tail = {0: [], 1: ["một"], 5: ["lăm"]}.get(u, [DIGITS[u]])
        return [head + tail]
    head = [DIGITS[t], "mươi"]
    if u == 0:
        return [head]
    tail = {1: ["mốt"], 4: ["tư"], 5: ["lăm"]}.get(u, [DIGITS[u]])
    out = [head + tail]
    if u == 4:
        out.append(head + ["bốn"])
    if colloquial:
        out.append([DIGITS[t]] + tail)  # "hai mốt", "ba lăm"
    return out


def _read_0_999(n: int, colloquial: bool) -> list[list[str]]:
    if n < 100:
        return _read_0_99(n, colloquial)
    h, r = divmod(n, 100)
    base = [DIGITS[h], "trăm"]
    if r == 0:
        return [base]
    if r < 10:
        return [base + ["linh", DIGITS[r]], base + ["lẻ", DIGITS[r]]]
    return [base + v for v in _read_0_99(r, colloquial)]


def read_integer(n: int) -> list[list[str]]:
    """All readings of an integer (up to billions)."""
    if n == 0:
        return [["không"]]
    groups = []
    for unit in ["", "nghìn", "triệu", "tỷ"]:
        n, g = divmod(n, 1000)
        groups.append((g, unit))
        if n == 0:
            break
    groups.reverse()
    readings = [[]]
    first = True
    for i, (g, unit) in enumerate(groups):
        if g == 0:
            continue
        parts = _read_0_999(g, colloquial=True) if first else _read_0_999(g, colloquial=True) + (
            [["không", "trăm"] + v for v in _read_0_99(g, True)] if g < 100 else [])
        new = []
        for r in readings:
            for p in parts:
                new.append(r + p + ([unit] if unit else []))
        readings = new
        first = False
    # colloquial shortening: "một nghìn hai trăm" -> "một nghìn hai", "sáu nghìn sáu trăm" -> "sáu nghìn sáu"
    extra = []
    for r in readings:
        if len(r) >= 4 and r[-1] == "trăm" and r[-3] in ("nghìn", "triệu"):
            extra.append(r[:-1])
    readings += extra
    # "nghìn" <-> "ngàn"
    readings += [[("ngàn" if w == "nghìn" else w) for w in r] for r in readings if "nghìn" in r]
    uniq = []
    for r in readings:
        if r not in uniq:
            uniq.append(r)
    return uniq


def number_variants(tok: str) -> list[list[str]] | None:
    """Readings for a digit token such as '21%', '3.000', '7,5%', '20.000đ'. None if not numeric."""
    t = tok.strip()
    m = re.fullmatch(r"(\d{1,3}(?:[.\s]\d{3})+|\d+)(?:,(\d+))?\s*(%|đ|đồng|k)?", t, flags=re.IGNORECASE)
    if not m:
        return None
    ip = int(re.sub(r"[.\s]", "", m.group(1)))
    frac, suf = m.group(2), (m.group(3) or "").lower()
    out = read_integer(ip)
    if not frac:  # "8.500" = "tám nghìn rưỡi", "2.500.000" = "hai triệu rưỡi"
        for don_vi, ten in ((1_000_000, "triệu"), (1000, "nghìn")):
            if ip > don_vi and ip % don_vi == don_vi // 2 and (don_vi > 1000 or ip < 1_000_000):
                out = out + [r + [ten, "rưỡi"] for r in read_integer(ip // don_vi)]
    if frac:
        fr = [DIGITS[int(c)] for c in frac]
        dec = [r + ["phẩy"] + fr for r in out]
        if frac == "5":
            dec += [r + ["rưỡi"] for r in out]
        out = dec
    if not frac and not suf and re.fullmatch(r"(1[89]|20)\d\d", t):
        # a year read digit by digit ("2026" = "hai không hai sáu"): the scripts write years this way
        out = out + [[DIGITS[int(c)] for c in t]]
    if suf == "%":
        out = [r + ["phần", "trăm"] for r in out] + ([r + ["rưỡi"] for r in read_integer(ip)] if frac == "5" else [])
    elif suf in ("đ", "đồng"):
        out = [r + ["đồng"] for r in out] + out
    elif suf == "k":
        out = [r + ["nghìn"] for r in out] + [r + ["ca"] for r in out]
    return out


def tieng_so(text: str) -> int:
    """số viết bằng chữ số đọc lên nhiều tiếng hơn một từ ("100" = 2 tiếng, "15%" = 4 tiếng): số tiếng phải cộng thêm khi ước độ dài"""
    them = 0
    for tok in re.findall(r"\d[\d.,]*%?", text):
        tok = tok.rstrip(".,")
        v = number_variants(tok)
        them += max(0, (min(map(len, v)) if v else sum(c.isdigit() for c in tok)) - len(re.findall(r"\b\w+\b", tok)))
    return them


def tokenize(text: str) -> list[str]:
    """Lowercase tokens; digit groups like '3.000', '7,5%' kept whole. "AI" (lời hay bản máy chép) thành 2 tiếng "ây ai", nên khác "ai" tiếng Việt."""
    t = doc_ai(text).lower()
    t = re.sub(r"(\d)\s+([.,]\d)", r"\1\2", t)  # ASR spacing "6 .6" -> "6.6"

    def _scaled(m):  # "6.6 nghìn" / "6,6 nghìn" -> "6.600" (spoken "sáu nghìn sáu"); same for triệu
        whole, frac, unit = m.group(1), m.group(2), m.group(3)
        mult = 1000 if unit in ("nghìn", "ngàn") else 1_000_000
        val = int(round(float(f"{whole}.{frac}") * mult))
        return f"{val:,}".replace(",", ".") + " "

    t = re.sub(r"(\d+)[.,](\d{1,2})\s*(nghìn|ngàn|triệu)\b", _scaled, t)
    t = re.sub(r"[“”\"'«»…!?;:()\[\]{}]", " ", t)
    toks = re.findall(r"\d[\d.,]*\s?%?|\w+", t, flags=re.UNICODE)
    return [x.strip().rstrip(".,") if not x.strip().endswith("%") else x.strip() for x in toks if x.strip(" .,")]


# ---------------------------------------------------------------- cùng một cách đọc, hai cách viết (27/12/2026: cổng giọng bắt oan «mã hoá» vì máy chép «mã hóa»)
_DAU_THANH = "\u0300\u0301\u0303\u0309\u0323"
_DAU_CU = re.compile(rf"(o)([{_DAU_THANH}])([ae](?![\u0306\u0302]))|(u)([{_DAU_THANH}])(y)")


def dau_thanh(w: str) -> str:
    """chỗ đặt dấu thanh của oa, oe, uy về một kiểu: hóa -> hoá, khỏe -> khoẻ, thủy -> thuỷ. Chỉ dời dấu trong cùng một vần nên cách đọc không đổi;
    khác thanh, khác vần, khác âm đầu vẫn là hai chữ khác nhau"""
    return nfc(_DAU_CU.sub(lambda m: m[1] + m[3] + m[2] if m[1] else m[4] + m[6] + m[5], unicodedata.normalize("NFD", w)))


_DIA_CHI = re.compile(r"(?<![\w.])[a-z0-9][a-z0-9-]*(?:\.[a-z0-9][a-z0-9-]*)*\.[a-z]{2,}(?![\w])(?!\.\w)", re.I)


def dia_chi_theo_loi(script: str, hyp: str) -> str:
    """địa chỉ web: lời đọc «a chấm b», máy chép «a.b» (hoặc ngược lại) là một. Chỉ đổi khi bên kia có đúng địa chỉ đó; đọc thiếu chữ «chấm», sai tên vẫn là sai"""
    noi = lambda d: " chấm ".join(d.lower().split("."))  # noqa: E731
    co = lambda cum, t: re.search(rf"(?<!\w){re.escape(cum)}(?!\w)", re.sub(r"\s+", " ", nfc(t).lower()))  # noqa: E731
    hyp = _DIA_CHI.sub(lambda m: noi(m[0]) if co(noi(m[0]), script) else m[0], nfc(hyp))
    for d in _DIA_CHI.findall(nfc(script)):
        hyp = re.sub(rf"(?<!\w){re.escape(noi(d))}(?!\w)", d, hyp, flags=re.I)
    return hyp


def apply_alias(words: list[str], pron: dict) -> list[str]:
    s = " " + " ".join(dau_thanh(w) for w in words) + " "
    for src, dst in sorted(pron.get("asr_alias", {}).items(), key=lambda kv: -len(kv[0])):
        if src.startswith("_"):
            continue
        s = s.replace(" " + dau_thanh(src.lower()) + " ", " " + dau_thanh(dst.lower()) + " ")
    return s.split()


def chuan(text: str, pron: dict) -> list[str]:
    """chữ -> danh sách từ đã chuẩn hoá: số đọc thành chữ (cách đọc đầu tiên), alias chung"""
    return apply_alias(expand_numbers(tokenize(text))[0], pron)


def _co(ws: list[str], cum: list[str]) -> bool:
    return any(ws[i:i + len(cum)] == cum for i in range(len(ws) - len(cum) + 1))


def alias_theo_loi(ref: list[str], hyp: list[str], pron: dict) -> list[tuple[int, int, list[str]]]:
    """asr_alias_theo_loi: chỗ trong hyp được coi là đúng chữ của lời -> [(từ, tới, chữ của lời)]. Khớp hai chuỗi với ít chỗ lệch nhất, alias chỉ được dùng khi
    cách chép đó nằm ĐÚNG chỗ lời có chữ ấy; hoà nhau thì chọn cách không dùng alias. Máy chép y như vậy ở chỗ khác vẫn là đọc sai"""
    luat = [(chuan(k, pron), chuan(v, pron)) for k, v in pron.get("asr_alias_theo_loi", {}).items()]
    luat = [(s, d) for s, d in luat if s and d and s != d and _co(hyp, s) and _co(ref, d)]
    if not luat:
        return []
    # o[i][j] = (số chỗ lệch, số alias đã dùng, ô trước, luật vừa dùng) khi khớp ref[:i] với hyp[:j]
    o: list[list[tuple]] = [[(0, 0, None, None)] * (len(hyp) + 1) for _ in range(len(ref) + 1)]
    for i in range(len(ref) + 1):
        for j in range(len(hyp) + 1):
            if not i and not j:
                continue
            ung = []
            if i and j:
                ung.append((o[i - 1][j - 1][0] + (ref[i - 1] != hyp[j - 1]), o[i - 1][j - 1][1], (i - 1, j - 1), None))
            if i:
                ung.append((o[i - 1][j][0] + 1, o[i - 1][j][1], (i - 1, j), None))
            if j:
                ung.append((o[i][j - 1][0] + 1, o[i][j - 1][1], (i, j - 1), None))
            for s, d in luat:
                a, b = i - len(d), j - len(s)
                if a >= 0 and b >= 0 and ref[a:i] == d and hyp[b:j] == s:
                    ung.append((o[a][b][0], o[a][b][1] + 1, (a, b), d))
            o[i][j] = min(ung, key=lambda x: x[:2])
    ra, i, j = [], len(ref), len(hyp)
    while i or j:
        _, _, (a, b), d = o[i][j]
        if d:
            ra.append((b, j, d))
        i, j = a, b
    return ra[::-1]


def edit_distance(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        prev = cur
    return prev[-1]


def expand_numbers(words: list[str], max_combos: int = 256) -> list[list[str]]:
    slots = []
    for w in words:
        v = number_variants(w)
        slots.append(v if v else [[w]])
    combos = 1
    for s in slots:
        combos *= len(s)
    if combos > max_combos:  # keep the first reading of each number
        return [[x for s in slots for x in s[0]]]
    return [[x for part in pick for x in part] for pick in itertools.product(*slots)]


def wer_vs_script(script: str, hyp: str, pron: dict | None = None) -> tuple[float, list[str], list[str]]:
    """Returns (WER, script_words, best_hypothesis_words)."""
    pron = pron or load_pron()
    ref = apply_alias([w for x in expand_numbers(tokenize(script))[0:1] for w in x], pron)
    best = None
    for hyp_words in expand_numbers(tokenize(dia_chi_theo_loi(script, hyp))):
        h = apply_alias(hyp_words, pron)
        for a, b, chu in reversed(alias_theo_loi(ref, h, pron)):
            h[a:b] = chu
        d = edit_distance(ref, h)
        if best is None or d < best[0]:
            best = (d, h)
    d, h = best
    return (d / max(1, len(ref))), ref, h


def norm_display(text: str, pron: dict | None = None) -> list[tuple[str, list[str]]]:
    """Split a caption into display tokens (as shown on screen) + their normalized spoken words.
    Digits use their first reading; single-word ASR aliases are applied 1:1 so indices stay stable."""
    pron = pron or load_pron()
    single = {dau_thanh(k.lower()): dau_thanh(v.lower()) for k, v in pron.get("asr_alias", {}).items()
              if not k.startswith("_") and " " not in k.strip() and " " not in v.strip()}
    out = []
    for tok in nfc(text).split():
        nw: list[str] = []
        for t in tokenize(tok):
            v = number_variants(t)
            nw += v[0] if v else [t]
        out.append((tok, [single.get(w, w) for w in map(dau_thanh, nw)]))
    return out


def anchor_words(anchor: str, pron: dict | None = None) -> list[str]:
    return [w for _, ws in norm_display(anchor, pron) for w in ws]


def timed_hyp(words: list[tuple[str, float, float]], ref_words: list[str], pron: dict | None = None) -> list[tuple[str, float, float]]:
    """Expand ASR words (numbers -> spoken words, aliases merged) keeping times."""
    pron = pron or load_pron()
    ref_str = " " + " ".join(ref_words) + " "
    flat: list[tuple[str, float, float]] = []
    for w, s, e in words:
        toks = [dau_thanh(t) for t in tokenize(dia_chi_theo_loi(ref_str, w))]
        parts: list[str] = []
        for t in toks:
            vs = number_variants(t)
            if vs:
                hit = [v for v in vs if (" " + " ".join(v) + " ") in ref_str]
                parts += max(hit, key=len) if hit else vs[0]
            else:
                parts.append(t)
        if not parts:
            continue
        step = (e - s) / len(parts)
        flat += [(p, s + i * step, s + (i + 1) * step) for i, p in enumerate(parts)]
    aliases = sorted(((dau_thanh(k.lower()).split(), dau_thanh(v.lower()).split()) for k, v in pron.get("asr_alias", {}).items()
                      if not k.startswith("_")), key=lambda kv: -len(kv[0]))
    out: list[tuple[str, float, float]] = []
    i = 0
    while i < len(flat):
        for src, dst in aliases:
            n = len(src)
            if [x[0] for x in flat[i:i + n]] == src:
                s, e = flat[i][1], flat[i + n - 1][2]
                step = (e - s) / len(dst)
                out += [(d, s + j * step, s + (j + 1) * step) for j, d in enumerate(dst)]
                i += n
                break
        else:
            out.append(flat[i]); i += 1
    for a, b, chu in reversed(alias_theo_loi(ref_words, [x[0] for x in out], pron)):
        s, step = out[a][1], (out[b - 1][2] - out[a][1]) / len(chu)
        out[a:b] = [(w, s + j * step, s + (j + 1) * step) for j, w in enumerate(chu)]
    return out


def align_caption(text: str, asr_words: list[tuple[str, float, float]], total: float, pron: dict | None = None) -> tuple[list[dict], float]:
    """Give every display word of the script a start/end from the ASR words of the chosen take.
    Unmatched words are interpolated between matched neighbours. Returns (words, matched_fraction)."""
    import difflib
    pron = pron or load_pron()
    disp = norm_display(text, pron)
    ref = [w for _, ws in disp for w in ws]
    hyp = timed_hyp(asr_words, ref, pron)
    times: list[tuple[float, float] | None] = [None] * len(ref)
    sm = difflib.SequenceMatcher(None, ref, [h[0] for h in hyp], autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = (hyp[b + k][1], hyp[b + k][2])
    matched = sum(t is not None for t in times)
    i = 0
    while i < len(ref):
        if times[i] is not None:
            i += 1; continue
        j = i
        while j < len(ref) and times[j] is None:
            j += 1
        lo = times[i - 1][1] if i > 0 else (hyp[0][1] if hyp else 0.0)
        hi = times[j][0] if j < len(ref) else max(lo, (hyp[-1][2] if hyp else total))
        hi = max(hi, lo)
        step = (hi - lo) / (j - i)
        for k in range(i, j):
            times[k] = (lo + (k - i) * step, lo + (k - i + 1) * step)
        i = j
    out, k = [], 0
    for tok, ws in disp:
        if ws:
            s, e = times[k][0], times[k + len(ws) - 1][1]
            k += len(ws)
        else:
            s = e = out[-1]["end"] if out else 0.0
        out.append({"w": tok, "n": ws, "start": round(s, 3), "end": round(e, 3)})
    return out, (matched / max(1, len(ref)))


def cer_vs_script(script: str, hyp: str, pron: dict | None = None) -> float:
    """Character error rate between the normalized script and the best-matching hypothesis (tie-break for takes)."""
    _, ref, h = wer_vs_script(script, hyp, pron)
    a, b = " ".join(ref), " ".join(h)
    return edit_distance(list(a), list(b)) / max(1, len(a))


def count_words(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text, flags=re.UNICODE))


if __name__ == "__main__":
    for t in ["21%", "1.200", "3.000", "7,5%", "60.000", "15.800", "200.000"]:
        print(t, [" ".join(v) for v in number_variants(t)][:6])
    print(wer_vs_script("Món hai mươi nghìn: sáu phần trăm là một nghìn hai, cộng ba nghìn, thành bốn nghìn hai.",
                        "Món 20.000, 6% là 1.200, cộng 3.000 thành 4.200"))
    print(wer_vs_script("Tức là hai mươi mốt phần trăm giá bán bay mất", "tức là 20% ra bán bay mất"))


def wrong_words(script: str, hyp: str, pron: dict | None = None) -> dict[int, str]:
    """Script words (normalized, numbers spoken) NOT heard in hyp -> {index in the script word list: word}.
    Vòng 6: a word that BOTH ASR models get wrong at the same index is a real misread (G4 blocks it)."""
    import difflib
    _, ref, h = wer_vs_script(script, hyp, pron)
    ok = set()
    for a, _, n in difflib.SequenceMatcher(None, ref, h, autojunk=False).get_matching_blocks():
        ok.update(range(a, a + n))
    return {i: w for i, w in enumerate(ref) if i not in ok}


def both_wrong(script: str, hyp_a: str, hyp_b: str, pron: dict | None = None, accept: dict | None = None) -> list[str]:
    """words both models mis-hear (same script position); accept = {script word: [heard forms tolerated]} is applied
    by the caller through asr_alias, here only whole-word ignores ({"word": "*"})."""
    wa, wb = wrong_words(script, hyp_a, pron), wrong_words(script, hyp_b, pron)
    ign = {k for k, v in (accept or {}).items() if v == "*"}
    giong = {x["i"] for x in cung_am(script, hyp_a, hyp_b, pron)}
    return [wa[i] for i in sorted(set(wa) & set(wb)) if wa[i] not in ign and i not in giong]


def am_doc(w: str) -> str:
    """khoá so âm: r, d, gi đọc như nhau; tr, ch đọc như nhau (Sếp duyệt 24/12/2026). Vần, thanh và mọi âm đầu khác giữ nguyên ("đ" khác "d")"""
    w = nfc(w).lower()
    if w.startswith("gi"):
        sau = w[2:]
        nguyen_am = unicodedata.normalize("NFD", sau[:1])[:1] in tuple("aeiouy")
        w = "z" + ("i" + sau if unicodedata.normalize("NFD", sau[:1])[:2] == "e\u0302" else sau if nguyen_am else "i" + sau)  # giếng = d + iếng, gì = d + ì
    elif w.startswith("gì") or (len(w) > 1 and w[0] == "g" and unicodedata.normalize("NFD", w[1])[0] == "i"):
        w = "z" + w[1:]
    elif w[:1] in ("r", "d"):
        w = "z" + w[1:]
    elif w[:2] in ("tr", "ch"):
        w = "C" + w[2:]
    return w


def cung_am(script: str, hyp_a: str, hyp_b: str, pron: dict | None = None) -> list[dict]:
    """chữ mà CẢ HAI mô hình chép khác kịch bản, nhưng khác đúng ở cặp r/d/gi hoặc tr/ch: chỉ cảnh báo, không tính là đọc sai.
    Một mô hình chép ra âm khác hẳn, hoặc số chữ không khớp 1-1, thì không nằm ở đây (vẫn bị chặn như cũ).
    -> [{"i": vị trí, "chu": chữ trong lời, "nghe": [máy 1, máy 2]}]"""
    import difflib
    ra = []
    for hyp in (hyp_a, hyp_b):
        _, ref, h = wer_vs_script(script, hyp, pron)
        ra.append({i1 + k: (ref[i1 + k], h[j1 + k]) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ref, h, autojunk=False).get_opcodes()
                   if op == "replace" and i2 - i1 == j2 - j1 for k in range(i2 - i1) if am_doc(ref[i1 + k]) == am_doc(h[j1 + k])})
    return [{"i": i, "chu": ra[0][i][0], "nghe": [ra[0][i][1], ra[1][i][1]]} for i in sorted(set(ra[0]) & set(ra[1]))]

#!/usr/bin/env python3
"""
ai_style.py — LỌC VĂN PHONG AI trước khi chốt kịch bản (Sếp chốt 20/12/2026).

Chạy sau mỗi lần Opus viết / sửa lời và TRƯỚC C0 (và trước khi trình Sếp duyệt); lời chỉ khoá sau bước này.
  Lớp máy   mẫu cấm trong config/ai_style_patterns.json (thêm mẫu = thêm 1 dòng): mở câu "Bước một:", "Ví dụ:",
            "Thực tế,", "Hãy cùng", "Bạn có biết"; "Không chỉ… mà còn"; "Điều quan trọng là"; "Tóm lại"; câu định nghĩa
            "X là hệ thống/nền tảng…"; liệt kê kiểu thẻ; từ sáo; từ ra vẻ thú nhận, hé lộ (Sếp chốt 26/12/2026). Ba mức ("muc"): trống = bước lọc
            phải viết lại; "nhac" = chỉ nhắc, nghĩa thường thì giữ; "chan" = lời chưa duyệt còn cụm này thì không trình (make_episode.py).
  Lớp model (bước "viet_loi" trong config/model_buoc.json, chính là Opus 5.6 Med; không công cụ) đọc toàn kịch bản như người Việt nói chuyện
            với bạn, đánh dấu câu/từ văn AI và viết lại tự nhiên (khẩu ngữ: nhé, luôn, cỡ, tầm; xưng "bạn"), giữ nguyên ý,
            số liệu, 7–12 từ/câu (câu cuối ≤ 14). Ví dụ giọng chuẩn: mẫu trung tính trong file config.
  Máy soát lại từng câu Opus sửa: đúng số câu, độ dài, KHÔNG đổi số (chữ số + từ chỉ số), câu có "ttsText" phải kèm bản đọc
  mới, không làm file cảnh có lỗi kiểm mới (neo chữ của thẻ…) — câu nào trượt thì giữ câu cũ và ghi lý do.
  Báo cáo: <out>/LOC_VAN_PHONG.md + .json — mẫu máy bắt được, câu nào sửa (trước/sau/lý do), câu bị từ chối, mẫu còn lại.

  python scripts/ai_style.py episodes/<id>/episode.json [--scan-only] [--out outputs/<id>/_make]
  python scripts/ai_style.py outputs/<id>/PUBLISH.md          soát caption, gói đăng bài (.md, .txt): chỉ lớp máy, không sửa file
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import doi_model as DM  # noqa: E402  bảng model, tự sang dự phòng khi hết hạn mức
import ngoai_le as NL  # noqa: E402
CFG = ROOT / "config" / "ai_style_patterns.json"
OPUS_TIMEOUT = 900
NUM_WORDS = {"hai", "ba", "bốn", "tư", "năm", "lăm", "sáu", "bảy", "tám", "chín", "mười", "mươi", "mốt", "trăm", "nghìn",
             "ngàn", "triệu", "tỷ", "tỉ", "linh", "lẻ", "rưỡi", "phần", "nửa"}  # "một" left out: mostly an article


def load_cfg() -> dict:
    return json.loads(CFG.read_text(encoding="utf-8"))


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", s).strip()


def scan(lines: list[str], cfg: dict | None = None) -> list[dict]:
    """machine layer: every pattern hit -> {cau (1-based), id, match, why, muc}; muc: "sua" | "nhac" | "chan" """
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
                muc = p.get("muc", "sua")
                if muc == "chan" and re.search(p.get("tru") or r"(?!)", " ".join(map(_norm, lines[max(0, i - 2):i + 1])), re.IGNORECASE):
                    muc = "nhac"  # câu đó hoặc câu sát bên cho thấy đang nói nghĩa thường (khai thuế)
                out.append({"cau": i, "id": p["id"], "match": m.strip(" ,;:"), "why": p["why"], "muc": muc})
    return out


CACH_THU = ('đọc to từng câu rồi hỏi "ngồi cà phê kể cho bạn thì có nói y vậy không?". Từ nào làm ra vẻ thú nhận, hé lộ hay gây kịch tính mà bỏ đi câu vẫn đủ ý '
            "thì bỏ; dùng động từ thường: kể, nói, chỉ, quên.")
# điều phải hiểu nghĩa mới thấy, máy không dò từ được (Sếp chốt 26/12/2026). Lời và caption dùng chung; NGHIA_LOI chỉ có ở lời
NGHIA = ("Úp mở giả: hẹn kể sau, hay nói thiếu, quên, vấp \"một thứ\" mà không nói là gì. Nói luôn đó là việc gì.",
         "Câu chốt đối xứng quá đẹp, hai vế cân như câu đối. Nói lệch, tự nhiên như đang dặn bạn.",
         "Gượng, cố dễ thương: tả đồ vật, file, phần mềm bằng chữ trẻ con. Nói đúng việc đã xảy ra.",
         "Ném tên công cụ lạ ra trước khi nói nó làm được gì. Nói việc nó làm giúp mình trước, tên để sau.")
NGHIA_LOI = ("Câu hỏi cuối nhảy sang chuyện khác để kéo vào nhóm. Hỏi một trường hợp riêng của đúng chuyện vừa kể.",
             "Một câu nhồi hai ý. Mỗi câu một ý; đọc riêng từng câu ở mở đầu, người chưa biết gì phải hiểu đang nói việc gì.")


def _ten(p: dict) -> str:
    return p.get("hien") or p["pattern"]


def la_cau_hen(cau: str, cfg: dict | None = None) -> bool:
    """câu chỉ để hẹn kể sau hoặc giục xem tiếp (nhom "hen" trong config)"""
    cfg = cfg or load_cfg()
    return bool(scan([cau], {"patterns": [p for p in cfg["patterns"] if p.get("nhom") == "hen"]}))


def luat_viet(cfg: dict | None = None, loi: bool = False) -> str:
    """đoạn luật văn AI cho lời dặn người viết lời và caption; danh sách từ lấy thẳng từ file config. loi: thêm các ý chỉ áp cho lời đọc"""
    ps = (cfg or load_cfg())["patterns"]
    tu = lambda muc: ", ".join(f"«{_ten(p)}»" for p in ps if p.get("muc") == muc)  # noqa: E731
    return (f"CÁCH THỬ VĂN AI (Sếp chốt 26/12/2026): {CACH_THU}\nKHÔNG viết: {tu('chan')}. Tránh khi chỉ để gây kịch tính, úp mở hay cố dễ thương: {tu('nhac')}. "
            "Từ dùng đúng nghĩa thường (khai thuế, không tiết lộ mật khẩu) thì cứ viết.\nMáy không dò được, tự soát từng câu:\n" + "\n".join(f"- {x}" for x in (*NGHIA, *(NGHIA_LOI if loi else ()))))


def n_words(s: str) -> int:
    return len([w for w in re.split(r"\s+", s.strip()) if re.search(r"\w", w)])


def numbers(s: str) -> list[str]:
    """digits + Vietnamese number words of a sentence (sorted) — an edit must keep them all"""
    t = _norm(s).lower()
    digits = re.findall(r"\d+(?:[.,]\d+)*", t)
    words = [w for w in re.findall(r"\w+", t) if w in NUM_WORDS]
    return sorted(digits + words)


def check_edit(i: int, n: int, old: str, new: str, has_tts: bool, tts: str | None, kh: NL.Khoang = NL.CU) -> str | None:
    """None = ok, else the reason the edit is refused"""
    if not new.strip():
        return "câu rỗng"
    lo, hi = kh.tieng[0], (kh.cuoi if i == n else kh.tieng[1])
    wn, wo = n_words(new), n_words(old)
    if not (lo <= wn <= hi) and not (not (lo <= wo <= hi) and abs(wn - min(max(wn, lo), hi)) <= abs(wo - min(max(wo, lo), hi))):
        return f"{wn} từ (cần {lo}–{hi})"
    if numbers(old) != numbers(new):
        return f"đổi số liệu {numbers(old)} -> {numbers(new)}"
    if has_tts and not (tts or "").strip():
        return "câu có ttsText mà không kèm bản đọc mới"
    if has_tts and numbers(tts or "") != numbers(new) and numbers(tts or "") != numbers(old):
        return "ttsText mới lệch số với lời"
    return None


PROMPT = NL.dien("""Bạn là biên tập viên người Việt, chuyên sửa lời đọc video ngắn (Facebook Reels, giọng đọc máy, linh vật cú luật sư,
kênh "Kiến thức Ecom" cho người Việt bán hàng, kiếm tiền trên mạng). Đọc TOÀN BỘ kịch bản dưới đây như một người Việt đang nói chuyện với
bạn mình. Tìm câu / cụm từ nghe như "văn phong AI" (văn viết, sáo, dịch máy, liệt kê như slide, định nghĩa như từ điển, chuyển ý
kiểu bài luận) và viết lại cho tự nhiên như nói.

LUẬT BẮT BUỘC:
- Giữ nguyên Ý và mọi SỐ LIỆU (giữ đúng từng con số, cách viết số như bản cũ; không làm tròn số đã có, không thêm số mới).
- Mỗi câu <<tu>> từ (câu cuối ≤ <<cuoi>> từ). Giữ đúng số câu và thứ tự câu; chỉ sửa câu cần sửa.
- Khẩu ngữ tự nhiên: "nhé", "luôn", "cỡ", "tầm", "thôi", "đấy"; xưng "bạn". Câu ngắn, dễ đọc thành tiếng. Không chào hỏi.
- Được dùng "nhưng" ở chỗ lật ý, kể cả đầu câu; chỉ sửa khi lặp nhiều.
- Tin, luật: giữ nguyên chữ cho biết đang là đề xuất hay đã áp dụng, và từ ngày nào.
- Giữ nguyên tên riêng, tên sàn, thuật ngữ mà câu sau dùng lại; không thêm khẳng định mới.
- Cụm trong [giữ: …] là chỗ thẻ hình bám vào: câu mới PHẢI còn nguyên văn cụm đó.
- Câu nào có "ttsText" (bản viết riêng cho giọng máy đọc đúng) mà bạn sửa: phải kèm "tts" mới theo đúng kiểu viết của ttsText cũ.
- CÁCH THỬ: {cach_thu}
- Tìm cả các lỗi phải hiểu nghĩa mới thấy, sửa theo cách ghi kèm; chỉ dùng việc đã có trong kịch bản, không bịa thêm:
{nghia}
- Máy đã đánh dấu các mẫu bên dưới. Câu ghi [phải sửa]: BẮT BUỘC viết lại cho hết mẫu (trừ khi bỏ mẫu sẽ sai ý — khi đó nói rõ trong ly_do).
  Câu ghi [nhắc]: tự áp cách thử; từ mang nghĩa thường (khai thuế, không tiết lộ mật khẩu, lời trích) thì ĐỂ YÊN câu đó, nghe diễn thì viết lại.

MẪU CẤM (lớp máy, config/ai_style_patterns.json):
{patterns}

VÍ DỤ GIỌNG CHUẨN ({ex_id} — học cách nói, KHÔNG chép nội dung):
{example}

MÁY ĐÃ ĐÁNH DẤU TRONG KỊCH BẢN NÀY:
{hits}

KỊCH BẢN (số thứ tự câu · lời · [ttsText nếu có] · [giữ: cụm thẻ hình bám vào]):
{script}

Trả về DUY NHẤT một khối JSON:
{{"sua": [{{"cau": <số câu>, "truoc": "<lời cũ>", "sau": "<lời mới>", "tts": "<ttsText mới hoặc null>", "ly_do": "<≤ 15 từ: mẫu/cụm văn AI nào>"}}],
  "nhan_xet": "<1 câu về giọng cả bài>"}}
Không có câu nào cần sửa -> "sua": [].""")


def build_prompt(lines: list[str], tts: dict, hits: list[dict], cfg: dict, keep: dict | None = None) -> str:
    ex = cfg.get("good_example") or {}
    pats = "\n".join(f"- {_ten(p)}  ({p['why']}{', chỉ nhắc' if p.get('muc') == 'nhac' else ''})" for p in cfg["patterns"])
    hits_t = "\n".join(f"- [{'nhắc' if h['muc'] == 'nhac' else 'phải sửa'}] câu {h['cau']}: «{h['match']}» — {h['why']}" for h in hits) or "(không có)"
    keep = keep or {}
    script = "\n".join(f"{i}. {t}" + (f"   [ttsText: {tts[i]}]" if tts.get(i) else "")
                       + (f"   [giữ: {' | '.join(keep[i])}]" if keep.get(i) else "") for i, t in enumerate(lines, 1))
    return PROMPT.format(cach_thu=CACH_THU, nghia="\n".join(f"  + {x}" for x in (*NGHIA, *NGHIA_LOI)), patterns=pats, ex_id=ex.get("id", "-"), example="\n".join(f"{i}. {t}" for i, t in enumerate(ex.get("lines", []), 1)),
                         hits=hits_t, script=script) + humanizer_excerpt()


def humanizer_excerpt() -> str:
    """item 47 (cắt skill): bước lọc văn phong chỉ nạp TRÍCH humanizer (config/skills/humanizer_excerpt.md), không cả skill"""
    f = ROOT / "config" / "skills" / "humanizer_excerpt.md"
    return ("\n\n## Tham khảo (trích skill humanizer)\n" + f.read_text(encoding="utf-8")) if f.exists() else ""


def call_opus(prompt: str, out_dir: Path, tag: str) -> tuple[dict | None, dict]:
    """bước "viet_loi" (Opus 5.6 Med, hết hạn mức thì dự phòng), không công cụ; returns (json, info{sec, usd, turns, cache_read, cache_write, error}).
    info["dung"] = True: hết model, người gọi phải dừng chứ không được bỏ qua bước lọc"""
    (out_dir / f"opus_style{tag}.prompt.md").write_text(prompt, encoding="utf-8")
    try:
        kq = DM.chay_buoc("viet_loi", lambda m: DM.hoi(m, prompt, f"style{tag}", "_loc_van_phong", timeout=OPUS_TIMEOUT), so=DM.So(out_dir / "model_dung.jsonl"), ten=f"style{tag}")
    except DM.DungModel as e:
        return None, {"error": str(e), "dung": True}
    (out_dir / f"opus_style{tag}.out.json").write_text(kq["raw"], encoding="utf-8")
    u = kq.get("usage") or {}
    info = {"sec": round(kq["sec"]), "usd": kq["usd"], "turns": kq.get("turns"), "model": kq["id_that"], "cache_read": u.get("cache_read_input_tokens"), "cache_write": u.get("cache_creation_input_tokens")}
    return (kq["parsed"] if isinstance(kq["parsed"], dict) else None), info


def _phrases(ep: dict) -> list[dict]:
    return [ph for seg in ep["segments"] for ph in seg["phrases"]]


def anchors(phs: list[dict]) -> dict[int, list[str]]:
    """1-based sentence -> words that cards anchor on ("at", "*At"; "+N:words" = N sentences later) — must stay spoken"""
    out: dict[int, list[str]] = {}

    def walk(o, i):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and (k == "at" or k.endswith("At")) and v.strip():
                    m = re.match(r"^\+(\d+):\s*(.+)$", v)
                    j, w = (i + int(m.group(1)), m.group(2)) if m else (i, v)
                    if w.strip() not in out.setdefault(j, []):
                        out[j].append(w.strip())
                else:
                    walk(v, i)
        elif isinstance(o, list):
            for v in o:
                walk(v, i)
    for i, ph in enumerate(phs, 1):
        walk([ph.get("cards"), ph.get("addCards")], i)
    return out


def _err_key(e: str) -> str:
    """validate messages quote the sentence; compare them without the quote so an old error is not seen as new"""
    return re.sub(r"«[^»]*»", "«…»", e)


def run(ep_path: Path, out_dir: Path, validate_fn=None, scan_only: bool = False, tag: str = "", ghi_chu: str = "") -> dict:
    """filter the spoken words of episode.json in place. validate_fn() -> set of hard validate errors of the file on disk
    (make_episode passes its validate); an edit that adds an error is undone. Returns the report dict."""
    t0 = time.time()
    cfg = load_cfg()
    ep_path = Path(ep_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    phs, kh = _phrases(ep), NL.khoang(ep)
    lines = [ph["text"] for ph in phs]
    tts = {i: ph["ttsText"] for i, ph in enumerate(phs, 1) if ph.get("ttsText")}
    hits = scan(lines, cfg)
    rep = {"at": datetime.now().isoformat(timespec="seconds"), "episode": ep.get("id"), "hits_before": hits,
           "applied": [], "rejected": [], "opus": None}
    if not scan_only:
        data, info = call_opus(NL.theo(build_prompt(lines, tts, hits, cfg, anchors(phs)), kh) + ghi_chu, out_dir, tag)
        rep["opus"] = info
        if data is None:
            rep["error"] = info.get("error") or "Opus không trả JSON"
        else:
            rep["nhan_xet"] = data.get("nhan_xet")
            before_errs = {_err_key(x) for x in validate_fn()} if validate_fn else set()
            original = ep_path.read_text(encoding="utf-8")
            for e in data.get("sua") or []:
                try:
                    i = int(e.get("cau"))
                except Exception:  # noqa: BLE001
                    rep["rejected"].append({**e, "why_rejected": "thiếu số câu"})
                    continue
                if not 1 <= i <= len(phs):
                    rep["rejected"].append({**e, "why_rejected": "số câu ngoài kịch bản"})
                    continue
                old, new = phs[i - 1]["text"], _norm(str(e.get("sau") or ""))
                if new == old:
                    continue
                why = check_edit(i, len(phs), old, new, bool(phs[i - 1].get("ttsText")), e.get("tts"), kh)
                if why:
                    rep["rejected"].append({"cau": i, "truoc": old, "sau": new, "ly_do": e.get("ly_do"), "why_rejected": why})
                    continue
                keep_ph = dict(phs[i - 1])
                phs[i - 1]["text"] = new
                if phs[i - 1].get("ttsText"):
                    phs[i - 1]["ttsText"] = _norm(str(e["tts"]))
                if validate_fn:  # one edit at a time on disk: undo the ones that add a validate error (card anchors …)
                    ep_path.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
                    added = {_err_key(x) for x in validate_fn()} - before_errs
                    if added:
                        phs[i - 1].clear()
                        phs[i - 1].update(keep_ph)
                        ep_path.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
                        rep["rejected"].append({"cau": i, "truoc": old, "sau": new, "ly_do": e.get("ly_do"),
                                                "why_rejected": "làm file cảnh có lỗi mới: " + "; ".join(sorted(added))[:300]})
                        continue
                rep["applied"].append({"cau": i, "truoc": old, "sau": new, "ly_do": e.get("ly_do"),
                                       **({"tts_truoc": keep_ph.get("ttsText"), "tts_sau": phs[i - 1]["ttsText"]} if keep_ph.get("ttsText") else {})})
            if rep["applied"]:
                ep_path.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
                (out_dir / f"episode.before_style{tag}.json").write_text(original, encoding="utf-8")
    rep["hits_after"] = scan([ph["text"] for ph in phs], cfg)
    rep["sec"] = round(time.time() - t0, 1)
    write_report(rep, out_dir)
    return rep


def write_report(rep: dict, out_dir: Path):
    (out_dir / "LOC_VAN_PHONG.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    o = rep.get("opus") or {}
    L = [f"# Lọc văn phong AI — {rep.get('episode')} ({rep['at']})", "",
         f"- Lớp máy: {len(rep['hits_before'])} mẫu cấm trước, {len(rep['hits_after'])} còn lại sau sửa (config/ai_style_patterns.json)",
         f"- Lớp model: {o.get('model') or 'không model nào trả lời'} · {o.get('sec', 0)} s · ~${o.get('usd') or 0:.2f}" + (f" · LỖI: {rep['error']}" if rep.get("error") else ""),
         f"- Đã sửa {len(rep['applied'])} câu, từ chối {len(rep['rejected'])} đề xuất" + (f" · nhận xét: {rep['nhan_xet']}" if rep.get("nhan_xet") else ""),
         "", "## Câu đã sửa (trước → sau)", ""]
    L += [f"- **câu {a['cau']}** ({a.get('ly_do') or ''}): «{a['truoc']}» → «{a['sau']}»" for a in rep["applied"]] or ["- (không có)"]
    L += ["", "## Đề xuất bị từ chối (giữ câu cũ)", ""]
    L += [f"- câu {x.get('cau')}: «{x.get('truoc')}» → «{x.get('sau')}» — **{x['why_rejected']}**" for x in rep["rejected"]] or ["- (không có)"]
    L += ["", "## Mẫu máy bắt được trước khi sửa", ""] + ([f"- câu {h['cau']}: «{h['match']}» — {h['why']}" for h in rep["hits_before"]] or ["- (không có)"])
    if rep["hits_after"]:
        L += ["", "## Mẫu CÒN LẠI sau sửa (xem lại tay)", ""] + [f"- câu {h['cau']}: «{h['match']}» — {h['why']}" for h in rep["hits_after"]]
    (out_dir / "LOC_VAN_PHONG.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json", help="episode.json, hoặc file chữ .md / .txt (caption, gói đăng bài)")
    ap.add_argument("--scan-only", action="store_true", help="chỉ lớp máy, không gọi Opus, không sửa file")
    ap.add_argument("--out", help="thư mục báo cáo (mặc định outputs/<id>/_make)")
    a = ap.parse_args()
    ep_path = Path(a.episode_json).resolve()
    if ep_path.suffix in (".md", ".txt"):
        hits = scan(ep_path.read_text(encoding="utf-8-sig").splitlines())
        print("\n".join(f"[{'nhắc' if h['muc'] == 'nhac' else 'phải sửa'}] dòng {h['cau']}: «{h['match']}» — {h['why']}" for h in hits) or "không thấy từ văn AI nào")
        sys.exit(1 if any(h["muc"] != "nhac" for h in hits) else 0)
    out = Path(a.out) if a.out else vh_paths.out_root() / ep_path.parent.name / "_make"
    rep = run(ep_path, out, scan_only=a.scan_only)
    print((out / "LOC_VAN_PHONG.md").read_text(encoding="utf-8"))
    sys.exit(1 if any(h["muc"] != "nhac" for h in rep["hits_after"]) else 0)


if __name__ == "__main__":
    main()

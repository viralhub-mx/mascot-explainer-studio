#!/usr/bin/env python3
"""
narration.py — LỜI THUYẾT MINH tách trước KỊCH BẢN (item 37, Sếp chốt 20/12/2026). Phần máy thuần (không gọi AI);
make_episode.py dùng các hàm này cho bước "narration" và bước "script".

Luồng (chi tiết: docs/QUY_TRINH_CHUAN.md; cách viết: docs/VIET_LOI.md):
  1 narration  người viết nói liền một mạch (scripts/viet_loi.py), đọc lại cả bài một lượt -> C0 và đối chiếu nguồn SONG SONG (≤ 3 vòng: hỏng cách viết thì
               viết lại cả bài, sai dữ kiện thì chỉ sửa đúng chỗ) -> episodes/<id>/narration.md -> DỪNG (mã 9) chờ Sếp duyệt.
               Lời viết sẵn ở ngoài: make_episode.py --loi <file .txt>, máy không đổi chữ nào.
  2 duyệt      make_episode.py --id <id> --approve-narration --by '<tên>' -> episodes/<id>/narration.lock.json (sha của lời).
  3 script     người làm cảnh chia cảnh, gắn thẻ, ảnh từ lời đã khoá; máy so khớp chữ 100 % (bỏ qua khoảng trắng / xuống dòng), lệch là CHẶN (mã 11).
  ĐỐI CHIẾU ĐỘC LẬP (scripts/doi_chieu.py): mọi câu phải được Opus tự tra và xác nhận thì mới duyệt được.
  Sửa lời sau khi khoá (narration.md hoặc narration.json) -> khoá mất hiệu lực, quay lại bước 1 và duyệt lại.

File của tập (episodes/<id>/):
  narration.json       nguồn máy: {"id", "parts": [{"part": "hook"|"than"|"cta", "cau": [câu, …]}],
                       "nguon": [{"cau": n, "so": "...", "ma": "R3"}] (người soát ghi), "writer", "sep_viet": [câu Sếp sửa tay, máy không viết lại]}
  narration.md         bản cho Sếp đọc + SỬA (khối LOI:BAT_DAU … LOI:KET_THUC, mỗi dòng 1 câu)
  narration_review.json phiếu Neon C0 trên lời (narration_sha)
  nguoi_xem.json       người xem thử nghe một lượt (chỉ để Sếp biết)
  doi_chieu.json       kết quả Opus tự tra từng câu (scripts/doi_chieu.py)
  narration.lock.json  khoá: {"sha", "cau", "approved_by", "approved_at"}

  python scripts/narration.py episodes/<id>/narration.json            in sha, số câu, thời lượng ước tính
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

import ngoai_le as NL
from bang_so import giong_cua, giong_doc

ROOT = Path(__file__).resolve().parent.parent
PARTS = ("hook", "than", "cta")
PART_NAME = {"hook": "Hook", "than": "Thân", "cta": "Lời mời (CTA)"}
MD_BEGIN, MD_END = "<!-- LOI:BAT_DAU", "<!-- LOI:KET_THUC -->"
MISMATCH_TAG = "lời lệch bản khoá"  # validate() / script_c0(): error prefix (also a "word error" after the word lock)


# ---------------------------------------------------------------- text + sha
def norm(s: str) -> str:
    """NFC + single spaces, trimmed (what a sentence is stored as)"""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s))).strip()


def squash(s: str) -> str:
    """compare form: NFC, every whitespace (space, newline, tab, NBSP…) removed — nothing else is forgiven"""
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", str(s)))


def sentences(nar: dict) -> list[str]:
    return [norm(c) for p in nar.get("parts", []) for c in p.get("cau", []) if norm(c)]


def sha_of(lines: list[str]) -> str:
    """same formula as script_review.script_sha on the same lines (one sentence per line)"""
    return hashlib.sha1("\n".join(lines).encode("utf-8")).hexdigest()[:12]


def narration_sha(nar: dict) -> str:
    return sha_of(sentences(nar))


def co_dinh_cuoi(nar: dict) -> str:
    """câu cuối cố định của khuôn (cu_ga: câu chữ ký, máy tự đặt); khuôn khác: rỗng"""
    return norm(nar.get("chuKy") or "") if nar else ""


def bo_chu_ky(nar: dict) -> dict:
    """lời không kèm câu chữ ký: phần đưa cho người viết"""
    ky = co_dinh_cuoi(nar)
    return {**nar, "parts": [{**p, "cau": [c for c in p["cau"] if norm(c) != ky]} for p in nar.get("parts", [])]} if ky else nar


def gan_chu_ky(nar: dict, ky: str) -> dict:
    """đặt câu chữ ký làm câu cuối cùng của lời mời, đúng một lần (gọi lại bao nhiêu lượt cũng ra một kết quả)"""
    n = bo_chu_ky(bo_chu_ky(nar) | {"chuKy": norm(ky)})
    return {**n, "parts": [{**p, "cau": [*p["cau"], norm(ky)]} if p.get("part") == "cta" else p for p in n["parts"]]}


def clean(nar: dict) -> dict:
    """normalise what a writer returned: known parts in order, sentences trimmed, empty ones dropped"""
    parts = []
    for p in nar.get("parts") or []:
        name = str(p.get("part", "")).strip().lower().replace("â", "a")
        name = {"thân": "than", "body": "than", "loi_moi": "cta"}.get(name, name)
        cau = [norm(c) for c in (p.get("cau") or []) if norm(c)]
        if cau:
            parts.append({"part": name, "cau": cau})
    out = dict(nar)
    out["parts"] = parts
    out["nguon"] = [x for x in (nar.get("nguon") or []) if isinstance(x, dict)]
    return out


# ---------------------------------------------------------------- files
def paths(ep_dir: Path) -> dict[str, Path]:
    return {"json": ep_dir / "narration.json", "md": ep_dir / "narration.md", "review": ep_dir / "narration_review.json",
            "lock": ep_dir / "narration.lock.json", "txt": ep_dir / "scripts" / "narration.txt"}


def load(ep_dir: Path) -> dict | None:
    p = paths(ep_dir)["json"]
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def save(ep_dir: Path, nar: dict):
    p = paths(ep_dir)
    p["json"].write_text(json.dumps(nar, ensure_ascii=False, indent=1), encoding="utf-8")
    p["txt"].parent.mkdir(parents=True, exist_ok=True)  # one sentence per line: script_review.py C0 input
    p["txt"].write_text("\n".join(sentences(nar)) + "\n", encoding="utf-8")


def load_lock(ep_dir: Path) -> dict | None:
    p = paths(ep_dir)["lock"]
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def lock_valid(ep_dir: Path) -> dict | None:
    """the lock when it still matches the current narration.json, else None"""
    lk, nar = load_lock(ep_dir), load(ep_dir)
    if not lk or not nar:
        return None
    return lk if lk.get("sha") == narration_sha(nar) else None


def void_lock(ep_dir: Path) -> Path | None:
    """narration changed after the lock: keep the old lock beside it (no rm), the narration must be approved again"""
    p = paths(ep_dir)["lock"]
    if not p.exists():
        return None
    dst = p.with_name(f"narration.lock.void-{datetime.now():%Y%m%d-%H%M%S}.json")
    p.rename(dst)
    return dst


def review_ok(ep_dir: Path, nar: dict) -> dict | None:
    """Neon C0 phiếu QUA for exactly this narration, else None"""
    p = paths(ep_dir)["review"]
    if not p.exists():
        return None
    rv = json.loads(p.read_text(encoding="utf-8"))
    return rv if rv.get("verdict") == "QUA" and narration_sha(nar) == rv.get("narration_sha") else None


def approve(ep_dir: Path, by: str) -> tuple[bool, str]:
    """write narration.lock.json. Refused when: no narration, narration.md edited by hand and not re-checked, no
    Neon C0 QUA for this exact text, or a sentence the independent check (doi_chieu.py) has not confirmed."""
    import doi_chieu
    nar = load(ep_dir)
    if not nar:
        return False, f"chưa có {paths(ep_dir)['json']} — chạy bước lời trước (make_episode.py --topic … --id …)"
    md = paths(ep_dir)["md"]
    if md.exists() and md_edited(md.read_text(encoding="utf-8")):
        return False, ("narration.md đã được sửa tay sau lần soát — chạy lại `make_episode.py --id <id> --resume` để lời mới qua "
                       "C0 + đối chiếu, rồi mới duyệt")
    lk = load_lock(ep_dir)
    sha = narration_sha(nar)
    if lk and lk.get("sha") == sha:
        return True, f"lời đã khoá từ trước (sha {sha}, {lk.get('approved_by')}, {lk.get('approved_at')})"
    if not review_ok(ep_dir, nar):
        return False, "lời hiện tại chưa có phiếu C0 QUA (narration_review.json) — chạy --resume cho tới khi C0 QUA rồi duyệt"
    con = doi_chieu.chua_dat(ep_dir, nar)
    if con:
        return False, "còn câu chưa được đối chiếu độc lập xác nhận (doi_chieu.json) — chạy --resume rồi duyệt: " + "; ".join(con[:3])
    if lk:
        void_lock(ep_dir)
    save(ep_dir, nar)
    if md.exists():  # khối lời trong narration.md phải là đúng bản vừa khoá (phần còn lại được ghi lại ở lần --resume)
        t = md.read_text(encoding="utf-8")
        t = re.sub(re.escape(MD_BEGIN) + r".*?" + re.escape(MD_END), lambda _: "\n".join([f"{MD_BEGIN} sha={sha} -->", *_block(nar), MD_END]), t, count=1, flags=re.S)
        md.write_text(t, encoding="utf-8")
    lock = {"sha": sha, "cau": sentences(nar), "approved_by": by, "approved_at": datetime.now().isoformat(timespec="seconds"),
            "review": str(paths(ep_dir)["review"].name)}
    paths(ep_dir)["lock"].write_text(json.dumps(lock, ensure_ascii=False, indent=1), encoding="utf-8")
    return True, f"đã khoá lời sha {sha} ({len(lock['cau'])} câu) — người duyệt: {by}"


def da_duyet(ep_dir: Path, nar: dict) -> list[int]:
    """số thứ tự các câu máy không được viết lại: còn y nguyên như bản Sếp đã duyệt (khoá hiện tại, hoặc khoá gần nhất vừa mất hiệu lực vì
    sửa chỗ khác), hoặc Sếp vừa sửa tay trong narration.md"""
    lk = load_lock(ep_dir)
    if not lk:
        cu = sorted(Path(ep_dir).glob("narration.lock.void-*.json"))
        lk = json.loads(cu[-1].read_text(encoding="utf-8")) if cu else {}
    duyet = {norm(c) for c in [*(lk.get("cau") or []), *(nar.get("sep_viet") or [])]}
    return [i for i, c in enumerate(sentences(nar), 1) if c in duyet]


# ---------------------------------------------------------------- match (script step)
def mismatch(locked: list[str], lines: list[str]) -> str | None:
    """None when the spoken lines of episode.json are the locked narration letter for letter (whitespace / line breaks
    ignored); else a short message pointing at the first difference (which episode sentence, what each side has)"""
    a, b = squash("".join(locked)), squash("".join(lines))
    if a == b:
        return None
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    # which episode line holds character i of the squashed text
    pos, line_no = 0, len(lines)
    for n, t in enumerate(lines, 1):
        pos += len(squash(t))
        if pos > i:
            line_no = n
            break
    def ctx(src: list[str]) -> str:
        """context around squashed index i, shown with the real spaces"""
        t = unicodedata.normalize("NFC", " ".join(norm(x) for x in src))
        idx = [k for k, ch in enumerate(t) if not ch.isspace()]
        if i >= len(idx):
            return t[-25:] + "⟦hết⟧"
        k = idx[i]
        return t[max(0, k - 25):k] + "⟦" + t[k:k + 25] + "⟧"
    return (f"{MISMATCH_TAG} (so khớp chữ 100 %, bỏ qua khoảng trắng): khác từ ký tự {i + 1}, quanh câu {line_no} của "
            f"episode.json — lời khoá «…{ctx(locked)}…» / episode «…{ctx(lines)}…». Chép NGUYÊN VĂN lời khoá vào phrases[].text "
            "(chỉ được tách/gộp chỗ xuống câu; đổi chữ hay dấu là sai). Lời muốn đổi -> quay lại bước lời, Sếp duyệt lại.")


# ---------------------------------------------------------------- narration.md (for Sếp: read + edit)
def _block(nar: dict) -> list[str]:
    out = []
    for p in nar.get("parts", []):
        out.append(f"[{p['part']}]")
        out += [norm(c) for c in p["cau"]]
    return out


def parse_md(text: str) -> tuple[list[dict] | None, str | None]:
    """(parts, sha written in the BAT_DAU marker) from the edit block of narration.md; (None, None) if no block"""
    m = re.search(re.escape(MD_BEGIN) + r"(?:\s+sha=(\w+))?\s*-->(.*?)" + re.escape(MD_END), text, re.S)
    if not m:
        return None, None
    parts, cur = [], None
    for ln in m.group(2).splitlines():
        t = norm(ln)
        if not t:
            continue
        tag = re.fullmatch(r"\[(\w+)\]", t)
        if tag:
            cur = {"part": tag.group(1).lower(), "cau": []}
            parts.append(cur)
            continue
        t = re.sub(r"^\d+[.)]\s+", "", t)  # a numbered line still counts as the sentence
        if cur is None:
            cur = {"part": "than", "cau": []}
            parts.append(cur)
        cur["cau"].append(t)
    return [p for p in parts if p["cau"]], m.group(1)


def md_edited(text: str) -> bool:
    """True when the edit block no longer matches the sha the machine wrote into it (Sếp / someone edited by hand)"""
    parts, sha = parse_md(text)
    if parts is None or not sha:
        return False
    return sha_of([c for p in parts for c in p["cau"]]) != sha


def adopt_md(ep_dir: Path, nar: dict) -> tuple[dict, bool]:
    """hand edits in narration.md -> narration.json (sources kept, flagged for re-check). Returns (narration, changed)"""
    md = paths(ep_dir)["md"]
    if not md.exists():
        return nar, False
    text = md.read_text(encoding="utf-8")
    if not md_edited(text):
        return nar, False
    parts, _ = parse_md(text)
    if not parts:
        return nar, False
    new, cu, moi = dict(nar), sentences(nar), sentences({"parts": parts})
    new["parts"] = parts
    new["sep_viet"] = [c for c in moi if c not in cu or c in (nar.get("sep_viet") or [])]
    new.setdefault("edits", []).append({"at": datetime.now().isoformat(timespec="seconds"), "from": "narration.md",
                                        "before_sha": narration_sha(nar), "after_sha": sha_of([c for p in parts for c in p["cau"]])})
    return new, True


def to_md(nar: dict, info: dict) -> str:
    """info: status, est_sec, words, review (dict|None), style (str), cost (str), errors (list), lock (dict|None), cmd_* (str)"""
    lines = sentences(nar)
    sha = narration_sha(nar)
    rv = info.get("review") or {}
    lk = info.get("lock")
    kh = NL.khoang(nar, bool(info.get("v6")))
    L = [f"# Lời thuyết minh — {nar.get('id')}", ""]
    if nar.get("topic"):
        L.append(f"- **Chủ đề:** {nar['topic']}")
    L.append(f"- **Trạng thái:** {info.get('status', '')}")
    if lk:
        L.append(f"- **Đã khoá:** sha `{lk['sha']}` · {lk.get('approved_by')} · {lk.get('approved_at')}")
    L.append(f"- **Lời:** sha `{sha}` · {len(lines)} câu · {info.get('words', 0)} từ · **ước tính {info.get('est_sec', '?')} s** "
             f"(giọng {giong_doc(giong_cua())['ten']}, tốc độ ở config/voice_profile.json; độ dài thật đo lại sau khi đọc)")
    if nar.get("keGon") and nar["keGon"] > float(info.get("est_sec") or 0):
        L.append(f"- **Đã kể lại gọn một lần:** bản đầu ước {nar['keGon']} s, bản này đã soát và tra nguồn lại")
    if kh.khai:
        cp = nar[NL.KHOA]["choPhep"]
        L.append(f"- **⚠ NGOẠI LỆ CỦA TẬP:** lời ước **{info.get('est_sec', '?')} s**; video {NL.doan_dai(kh.dai)} s. "
                 f"Đã được phép: {cp.get('nguoi')}, {cp.get('ngay')}: «{cp.get('nguyenVan')}»")
    elif NL.nhac_dai(float(info.get("est_sec") or 0)):
        L.append(f"- **Dài hơn mức ưu tiên {NL.doan(NL.UU_TIEN)} s:** lời ước **{info['est_sec']} s**, {len(lines)} câu. Vẫn được (trần: dưới {NL.TRAN} s); nếu ôm nhiều ý thì nên tách tập")
    elif not lk and (ngan := NL.nhac_ngan(float(info.get("est_sec") or 0))):
        L.append(f"- **⚠ Dễ bị ngắn quá:** lời ước {ngan}")
    if rv:
        L.append(f"- **Soát lời (C0, {rv.get('reviewer', '?')}):** {rv.get('verdict')}" + (f" · {rv['summary']}" if rv.get("summary") else ""))
        L += [f"  - **CHẶN** câu {', '.join(map(str, x.get('cau') or [])) or '(cả bài)'}: {x.get('ly_do')}" for x in rv.get("loi") or []]
        L += [f"  - để Sếp biết, không chặn: {x}" for x in rv.get("nhac") or []]
    if info.get("y_chinh"):
        y, gon = info["y_chinh"], lambda ds: "; ".join(x if len(x) <= 80 else x[:80].rsplit(" ", 1)[0] + "…" for x in ds) or "(không có)"  # noqa: E731
        L.append(f"- **Ý chính đưa cho người viết ({len(y['dung'])}/{len(y['dung']) + len(y['de_lai'])} sự thật):** {gon(y['dung'])}")
        L.append(f"  - để lại: {gon(y['de_lai'])}")
    if info.get("doi_chieu") is not None:
        dc = info["doi_chieu"]
        L.append(f"- **Đối chiếu độc lập (Opus tự tra nguồn gốc, không xem kết luận của Neon):** {'ĐẠT' if not dc['chua_dat'] else 'CHƯA ĐẠT'} · "
                 f"{sum(x['ket_qua'] == 'dung' for x in dc['dong'])} điều đúng nguồn" + (f" · còn {len(dc['chua_dat'])} câu chưa xác nhận" if dc["chua_dat"] else ""))
    if info.get("nguoi_xem"):
        x = info["nguoi_xem"]
        L.append(f"- **Người xem thử (nghe một lượt, chỉ để Sếp biết, {x.get('ai', '?')}):** nhớ được «{x['nho_gi']}»" + ("" if x["kho_hieu"] or x.get("chu_la") or x["muon_luot"] else " · không vướng chỗ nào"))
        L += [f"  - {ten} ở câu {y['cau']}: {y['vi_sao']}" for k, ten in (("kho_hieu", "khó hiểu"), ("chu_la", "chữ không ai nói ngoài đời"), ("muon_luot", "muốn lướt")) for y in x.get(k) or []]
    if info.get("cum_nhac"):
        L.append(f"- **Cụm hay nghe ra văn máy (chỉ nhắc, ổn thì giữ):** {', '.join(info['cum_nhac'])}")
    if info.get("cost"):
        L.append(f"- **Chi phí / thời gian bước lời:** {info['cost']}")
    if info.get("errors"):
        L += ["", "## Lỗi máy còn lại (phải hết mới duyệt được)", ""] + [f"- {e}" for e in info["errors"]]
    L += ["", "## Đọc liền", ""]
    for p in nar.get("parts", []):
        L += [f"**{PART_NAME.get(p['part'], p['part'])}.** " + " ".join(norm(c) for c in p["cau"]), ""]
    L += ["## Lời từng câu — SỬA Ở ĐÂY", "",
          f"Mỗi dòng 1 câu, dài ngắn tuỳ ý; giữ các dòng `[hook]` `[than]` `[cta]`. Câu sửa tay máy giữ nguyên. Sửa xong chạy lại "
          f"`{info.get('cmd_resume', '')}`: lời mới qua C0 + đối chiếu rồi Sếp duyệt lại.", "",
          "```text", f"{MD_BEGIN} sha={sha} -->", *_block(nar), MD_END, "```", ""]
    L += ["## Nguồn từng số liệu / khẳng định", "", "| Câu | Số / khẳng định | Mã nguồn (research.json) |", "|---:|---|---|"]
    L += [f"| {x.get('cau', '')} | {str(x.get('so', '')).replace('|', '/')} | {x.get('ma', '')} |"
          for x in nar.get("nguon", [])] or ["| | (không có số liệu) | |"]
    if info.get("doi_chieu") is not None:
        o = lambda x: str(x or "").replace("|", "/").replace("\n", " ")  # noqa: E731
        L += ["", "## Đối chiếu độc lập từng câu", "", "C3 = câu 3 của lời.", "", "| Câu | Điều được tra | Kết quả | Nguồn gốc nói gì | Link |", "|---|---|---|---|---|"]
        L += [f"| {o(x['ma'])} | {o(x.get('khang_dinh'))} | {o(info['doi_chieu']['ten'].get(x['ket_qua'], x['ket_qua']))} | {o(x.get('thuc_te'))} | {o(x.get('link'))} |"
              for x in info["doi_chieu"]["dong"]] or ["| | (không có câu nào chứa điều phải tra) | | | |"]
    L += ["", "## Duyệt", ""]
    if lk:
        L.append("Lời đã khoá. Bước kịch bản (chia cảnh, thẻ, ảnh) chạy tự động rồi đi thẳng sang giọng, ảnh, render, chấm.")
    else:
        L += ["Sếp đồng ý lời này thì chạy (khoá sha, rồi luồng chạy tiếp tự động tới video):", "", "```bash",
              info.get("cmd_approve", ""), info.get("cmd_resume", ""), "```"]
    return "\n".join(L) + "\n"


def main():
    sys.path.insert(0, str(ROOT / "scripts"))
    from script_lint import lint_script
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not p or not p.exists():
        sys.exit(__doc__)
    nar = json.loads(p.read_text(encoding="utf-8"))
    lines = sentences(nar)
    est = lint_script("\n".join(lines)).get("estimated_duration_sec")
    lk = lock_valid(p.parent)
    print(f"sha {narration_sha(nar)} · {len(lines)} câu · ước tính {est} s · " + (f"ĐÃ KHOÁ ({lk.get('approved_by')})" if lk else "chưa khoá"))


if __name__ == "__main__":
    main()
